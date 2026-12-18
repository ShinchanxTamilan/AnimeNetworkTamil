import asyncio
import time
from urllib.parse import quote_plus

from pyrogram import Client, filters
from pyrogram.errors import FloodWait

from db import db
from info import AUTO_CHANNELS, CAPTION_TEXT, LOG_CHANNEL, SHORT_TARGET, URL
from util.file_properties import get_hash, get_media_file_size, get_name
from util.shortener import shorten

media_filter = filters.video | filters.document | filters.audio


@Client.on_message(filters.channel & filters.chat(AUTO_CHANNELS) & media_filter)
async def channel_post(client, message):
    if message.chat.id == LOG_CHANNEL:
        return
    if message.caption and f"{CAPTION_TEXT}:" in message.caption:
        return  # already processed

    try:
        log_msg = await message.copy(LOG_CHANNEL)
        name = quote_plus(get_name(log_msg))
        h = get_hash(log_msg)
        if SHORT_TARGET == "download":
            target = f"{URL}{log_msg.id}/{name}?hash={h}&dl=1"
        else:
            target = f"{URL}watch/{log_msg.id}/{name}?hash={h}"
        link = await shorten(target)

        old = message.caption.html if message.caption else ""
        new_caption = f"{old}\n\n<b>{CAPTION_TEXT}:</b> {link}".strip()

        for _ in range(2):
            try:
                await message.edit_caption(new_caption, reply_markup=message.reply_markup)
                break
            except FloodWait as e:
                await asyncio.sleep(e.value + 1)

        try:
            await db.add_file({
                "msg_id": log_msg.id, "name": get_name(log_msg),
                "size": get_media_file_size(log_msg), "user": message.chat.id, "time": time.time(),
            })
        except Exception:
            pass
    except Exception as e:
        print(f"[channel] could not process post {message.id} in {message.chat.id}: {e}")
