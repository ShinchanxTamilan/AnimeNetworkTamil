from pyrogram import Client, filters

from db import db


# group=-1 runs before the other handlers and never blocks them.
# It registers every user who messages the bot, so broadcasts reach everyone who has ever interacted.
@Client.on_message(filters.private, group=-1)
async def track_user(client, message):
    if message.from_user:
        try:
            await db.add_user(message.from_user.id, message.from_user.first_name or "")
        except Exception as e:
            print(f"[track] could not save user: {e}")
