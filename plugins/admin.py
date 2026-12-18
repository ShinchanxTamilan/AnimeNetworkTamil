import asyncio

from pyrogram import Client, filters

from broadcast import broadcast, progress
from db import db
from info import ADMIN_PASSWORD, ADMINS, FORCE_SUB, URL
from util.premium import fmt_date, grant
from util.shortener import shorten

admin_only = filters.private & filters.user(ADMINS)
_tasks = set()


@Client.on_message(filters.command("admin") & admin_only)
async def admin_help(client, message):
    dash = f"{URL}admin" if ADMIN_PASSWORD else "disabled (set ADMIN_PASSWORD)"
    await message.reply_text(
        "<b>Admin panel</b>\n\n"
        "/stats - bot statistics\n"
        "/broadcast - reply to a message to send it to all users\n"
        "/ban <code>user_id</code> - ban a user\n"
        "/unban <code>user_id</code> - unban a user\n"
        "/addpremium <code>user_id [days]</code> - grant premium (default 30 days)\n"
        "/removepremium <code>user_id</code> - revoke premium\n"
        "/premiumusers - list active premium users\n"
        "/shorten <code>[url]</code> - test the link shortener\n\n"
        f"Web dashboard: {dash}"
    )


@Client.on_message(filters.command("stats") & admin_only)
async def stats(client, message):
    await message.reply_text(
        "<b>Bot statistics</b>\n\n"
        f"Users: <b>{await db.total_users()}</b>\n"
        f"Files linked: <b>{await db.total_files()}</b>\n"
        f"Banned: <b>{await db.banned_count()}</b>\n"
        f"Premium users: <b>{await db.premium_count()}</b>\n"
        f"Force-sub channels: <b>{len(FORCE_SUB)}</b>"
    )


@Client.on_message(filters.command("broadcast") & admin_only)
async def bcast(client, message):
    source = message.reply_to_message
    if not source:
        return await message.reply_text("Reply to the message you want to broadcast with /broadcast.")
    if progress["running"]:
        return await message.reply_text("A broadcast is already running.")
    status = await message.reply_text("Broadcast started...")

    async def job():
        res = await broadcast(client, db, source=source)
        text = (
            "<b>Broadcast finished</b>\n\n"
            f"Total: {res['total']}\nDelivered: {res['success']}\n"
            f"Blocked/removed: {res['blocked']}\nFailed: {res['failed']}"
        )
        if res["error"]:
            text += f"\n\n<b>Error:</b> <code>{res['error']}</code>"
        elif res["total"] == 0:
            text += "\n\nNo users in the database yet. Users are added when they message the bot."
        elif res["last_error"]:
            text += f"\n\nLast failure: <code>{res['last_error']}</code>"
        try:
            await status.edit_text(text)
        except Exception:
            pass

    task = asyncio.create_task(job())
    _tasks.add(task)
    task.add_done_callback(_tasks.discard)


async def _moderate(message, ban):
    if len(message.command) < 2 or not message.command[1].lstrip("-").isdigit():
        return await message.reply_text(f"Usage: /{'ban' if ban else 'unban'} user_id")
    uid = int(message.command[1])
    await (db.ban(uid) if ban else db.unban(uid))
    await message.reply_text(f"User <code>{uid}</code> {'banned' if ban else 'unbanned'}.")


@Client.on_message(filters.command("ban") & admin_only)
async def ban(client, message):
    await _moderate(message, True)


@Client.on_message(filters.command("unban") & admin_only)
async def unban(client, message):
    await _moderate(message, False)


@Client.on_message(filters.command("addpremium") & admin_only)
async def add_premium(client, message):
    args = message.command[1:]
    if not args or not args[0].isdigit() or (len(args) > 1 and not args[1].isdigit()):
        return await message.reply_text("Usage: /addpremium user_id [days]")
    uid, days = int(args[0]), int(args[1]) if len(args) > 1 else 30
    if not 1 <= days <= 3650:
        return await message.reply_text("Days must be between 1 and 3650.")
    expires = await grant(db, uid, days)
    await message.reply_text(f"Premium granted to <code>{uid}</code> until <b>{fmt_date(expires)}</b>.")
    try:
        await client.send_message(uid, f"Your Premium is active until <b>{fmt_date(expires)}</b>. Thank you!")
    except Exception:
        pass


@Client.on_message(filters.command("removepremium") & admin_only)
async def remove_premium(client, message):
    if len(message.command) < 2 or not message.command[1].isdigit():
        return await message.reply_text("Usage: /removepremium user_id")
    uid = int(message.command[1])
    await db.remove_premium(uid)
    await message.reply_text(f"Premium removed from <code>{uid}</code>.")


@Client.on_message(filters.command("premiumusers") & admin_only)
async def premium_users(client, message):
    rows = await db.premium_list(30)
    if not rows:
        return await message.reply_text("No active premium users.")
    lines = [f"<code>{r['id']}</code> - until {fmt_date(r['expires'])}" for r in rows]
    await message.reply_text("<b>Active premium users</b>\n\n" + "\n".join(lines))


@Client.on_message(filters.command("shorten") & admin_only)
async def shorten_test(client, message):
    target = message.command[1] if len(message.command) > 1 else URL
    result = await shorten(target)
    note = "" if result != target else "\n\nNot shortened: set SHORTENER_URL and SHORTENER_API, or check the Render logs."
    await message.reply_text(f"<code>{result}</code>{note}")
