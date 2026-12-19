import json

import aiohttp

from info import SHORTENER_API, SHORTENER_URL


def _extract(text):
    """Pull the short link out of a shortener API reply (JSON or plain text)."""
    text = (text or "").strip()
    try:
        data = json.loads(text)
    except Exception:
        data = None
    if isinstance(data, dict):
        for key in ("shortenedUrl", "shortened_url", "short_url", "shortUrl", "result_url"):
            value = data.get(key)
            if isinstance(value, str) and value.startswith("http"):
                return value
    if text.startswith("http"):
        return text
    return None


async def shorten(url):
    """Return a shortened link, or the original URL if the shortener is not set up or fails."""
    if not (SHORTENER_URL and SHORTENER_API):
        return url
    # A public shortener cannot shorten a localhost-only address.
    from urllib.parse import urlparse
    parsed = urlparse(url)
    if parsed.hostname in ("localhost", "127.0.0.1", "0.0.0.0"):
        print("[shortener] skipped: configure URL with your public HTTPS domain first")
        return url
    host = SHORTENER_URL.replace("https://", "").replace("http://", "").strip("/")
    try:
        timeout = aiohttp.ClientTimeout(total=10)
        async with aiohttp.ClientSession(timeout=timeout) as session:
            async with session.get(f"https://{host}/api", params={"api": SHORTENER_API, "url": url}) as resp:
                text = await resp.text()
        short = _extract(text)
        if short:
            return short
        print(f"[shortener] unexpected reply: {text[:200]}")
    except Exception as e:
        print(f"[shortener] failed: {e}")
    return url
