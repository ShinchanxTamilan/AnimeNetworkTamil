import asyncio
import os
import re
from pathlib import Path
from urllib.parse import quote_plus

from aiohttp import web

from info import CHANNEL_LINK, CHANNEL_NAME, LOG_CHANNEL, URL
from player import build_page
from theme import landing
from util.file_properties import get_hash, get_media_file_size, get_mime, get_name
from util.human_readable import humanbytes

routes = web.RouteTableDef()
CHUNK = 1024 * 1024  # Pyrogram streams in 1 MiB chunks
TRANSCODE_DIR = Path(os.environ.get("TRANSCODE_DIR", "/tmp/filebot-transcoded"))
TRANSCODE_DIR.mkdir(parents=True, exist_ok=True)
_transcode_locks = {}


def is_mkv_document(msg) -> bool:
    """Identify MKV uploads even when Telegram labels them octet-stream/audio."""
    document = getattr(msg, "document", None)
    filename = (getattr(document, "file_name", "") or get_name(msg)).lower()
    mime = (getattr(document, "mime_type", "") or get_mime(msg)).lower()
    return bool(document) and (filename.endswith(".mkv") or "matroska" in mime)


async def get_browser_mp4(request, msg_id: int, msg):
    """Download an MKV from Telegram and transcode it to browser-friendly MP4."""
    key = f"{msg_id}-{get_hash(msg)}"
    output = TRANSCODE_DIR / f"{key}.mp4"
    if output.is_file() and output.stat().st_size > 0:
        return output

    lock = _transcode_locks.setdefault(key, asyncio.Lock())
    async with lock:
        if output.is_file() and output.stat().st_size > 0:
            return output

        source = TRANSCODE_DIR / f"{key}.mkv"
        partial = TRANSCODE_DIR / f"{key}.partial.mp4"
        source.unlink(missing_ok=True)
        partial.unlink(missing_ok=True)
        client = request.app["client"]
        try:
            downloaded = await client.download_media(msg, file_name=str(source))
            if not downloaded or not source.is_file() or source.stat().st_size == 0:
                raise RuntimeError("Telegram did not return the MKV file")

            process = await asyncio.create_subprocess_exec(
                "ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
                "-i", str(source), "-map", "0:v:0", "-map", "0:a?",
                "-c:v", "libx264", "-preset", "veryfast", "-crf", "23",
                "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "128k",
                "-movflags", "+faststart", "-sn", str(partial),
                stdout=asyncio.subprocess.DEVNULL,
                stderr=asyncio.subprocess.PIPE,
            )
            _, stderr = await process.communicate()
            if process.returncode != 0 or not partial.is_file() or partial.stat().st_size == 0:
                detail = stderr.decode("utf-8", "replace")[-1200:]
                raise RuntimeError(f"FFmpeg conversion failed: {detail}")
            partial.replace(output)
            return output
        except FileNotFoundError as exc:
            raise RuntimeError("FFmpeg is not installed on the server") from exc
        finally:
            source.unlink(missing_ok=True)
            partial.unlink(missing_ok=True)


async def fetch_message(request, msg_id: int):
    client = request.app["client"]
    try:
        msg = await client.get_messages(LOG_CHANNEL, msg_id)
    except Exception:
        raise web.HTTPNotFound(text="File not found")
    if not msg or msg.empty or not get_media_file_size(msg):
        raise web.HTTPNotFound(text="File not found")
    expected_hash = get_hash(msg)
    supplied_hash = request.query.get("hash", "")
    if expected_hash != supplied_hash:
        print(
            f"[stream] hash mismatch: LOG_CHANNEL={LOG_CHANNEL}, msg_id={msg_id}, "
            f"supplied={supplied_hash!r}, expected={expected_hash!r}"
        )
        raise web.HTTPForbidden(text="Invalid hash. Check LOG_CHANNEL and regenerate the link.")
    return msg


@routes.get("/")
async def index(request):
    page = landing(CHANNEL_NAME, request.app.get("bot_username", ""), CHANNEL_LINK)
    return web.Response(text=page, content_type="text/html")


@routes.get("/health")
async def health(request):
    return web.Response(text="ok")


@routes.get(r"/watch/{id:\d+}/{name}")
async def watch(request):
    msg_id = int(request.match_info["id"])
    msg = await fetch_message(request, msg_id)
    name = get_name(msg)
    # MKV is not a dependable HTML5/browser container. Serve a transcoded
    # H.264/AAC MP4 for the in-browser player; keep the original download route.
    mkv = is_mkv_document(msg)
    if mkv:
        stream_url = f"{URL}play/{msg_id}/{quote_plus(name)}?hash={get_hash(msg)}"
    else:
        stream_url = f"{URL}{msg_id}/{quote_plus(name)}?hash={get_hash(msg)}"
    username = request.app.get("bot_username", "")
    tg_link = f"https://t.me/{username}?start=file_{msg_id}_{get_hash(msg)}" if username else ""
    page = build_page(
        name=name,
        size=humanbytes(get_media_file_size(msg)),
        mime=get_mime(msg),
        stream_url=stream_url,
        brand=CHANNEL_NAME,
        channel_link=CHANNEL_LINK,
        tg_link=tg_link,
        force_video=mkv,
        source_mime="video/mp4" if mkv else None,
    )
    return web.Response(text=page, content_type="text/html")


@routes.get(r"/play/{id:\d+}/{name}")
async def play_mkv(request):
    msg_id = int(request.match_info["id"])
    msg = await fetch_message(request, msg_id)
    if not is_mkv_document(msg):
        raise web.HTTPNotFound(text="MKV document not found")
    try:
        mp4_path = await get_browser_mp4(request, msg_id, msg)
    except RuntimeError as exc:
        print(f"[transcode] {exc}")
        raise web.HTTPServiceUnavailable(
            text="This MKV could not be prepared for browser playback. Please try downloading it or opening it in VLC."
        )
    disposition = "attachment" if request.query.get("dl") else "inline"
    return web.FileResponse(
        mp4_path,
        headers={
            "Content-Type": "video/mp4",
            "Content-Disposition": f'{disposition}; filename="{quote_plus(Path(get_name(msg)).stem + ".mp4")}"',
            "Accept-Ranges": "bytes",
        },
    )


@routes.get(r"/{id:\d+}/{name}")
async def stream(request):
    msg_id = int(request.match_info["id"])
    msg = await fetch_message(request, msg_id)
    client = request.app["client"]

    size = get_media_file_size(msg)
    start, end = 0, size - 1
    range_header = request.headers.get("Range")
    if range_header:
        m = re.match(r"bytes=(\d*)-(\d*)", range_header)
        if m:
            s, e = m.groups()
            if s == "" and e:
                start = max(size - int(e), 0)
            else:
                if s:
                    start = int(s)
                if e:
                    end = min(int(e), size - 1)
    if start > end or start >= size:
        return web.Response(status=416, headers={"Content-Range": f"bytes */{size}"})

    disposition = "attachment" if request.query.get("dl") else "inline"
    headers = {
        "Content-Type": get_mime(msg),
        "Content-Length": str(end - start + 1),
        "Accept-Ranges": "bytes",
        "Content-Disposition": f'{disposition}; filename="{quote_plus(get_name(msg))}"',
    }
    status = 200
    if range_header:
        status = 206
        headers["Content-Range"] = f"bytes {start}-{end}/{size}"

    resp = web.StreamResponse(status=status, headers=headers)
    await resp.prepare(request)

    first_chunk = start // CHUNK
    skip = start % CHUNK
    remaining = end - start + 1
    chunks_needed = end // CHUNK - first_chunk + 1
    try:
        async for chunk in client.stream_media(msg, limit=chunks_needed, offset=first_chunk):
            if skip:
                chunk = chunk[skip:]
                skip = 0
            if len(chunk) > remaining:
                chunk = chunk[:remaining]
            await resp.write(chunk)
            remaining -= len(chunk)
            if remaining <= 0:
                break
    except (ConnectionResetError, ConnectionError):
        pass
    return resp
