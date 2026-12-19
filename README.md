# AnimeNetworkTamil File-to-Link Bot

## Required hosting environment variables

Set `PORT` to the port supplied by your host (GetVoroa reports 3000 in your logs).
Set `URL` to the app's actual public HTTPS address, including the trailing slash, for example `https://your-real-app-domain/`. Do not use localhost.

Set `API_ID`, `API_HASH`, `BOT_TOKEN`, and `LOG_CHANNEL` correctly. The bot must be an administrator in `LOG_CHANNEL` and able to read messages there.

## Shortener

Initially leave `SHORTENER_URL` and `SHORTENER_API` empty. Confirm that normal public watch/download links work first. Configure the shortener only after that.

## Runtime fix

`bot.py` uses an asyncio event wait instead of Pyrogram's `idle()` signal registration, which can fail on some hosted runtimes.

## Invalid hash diagnosis

The server logs the supplied and expected hash, message ID, and `LOG_CHANNEL` when a hash mismatch occurs. Confirm the log channel ID and generate a fresh link after deployment.
