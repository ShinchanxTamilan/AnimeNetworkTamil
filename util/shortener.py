
import json
import aiohttp

from info import SHORTENER_API

API_ENDPOINT = "https://vplinks.in/api/v1/shorten/"

async def shorten(url):
    if not SHORTENER_API:
        print("[VPLINK] Missing API token")
        return url

    try:
        timeout = aiohttp.ClientTimeout(total=20)

        async with aiohttp.ClientSession(timeout=timeout) as session:
            async with session.get(
                API_ENDPOINT,
                params={
                    "api": SHORTENER_API,
                    "url": url,
                    "format": "json"
                }
            ) as response:

                result = await response.text()
                print("[VPLINK] Status:", response.status)
                print("[VPLINK] Response:", result[:500])

                data = json.loads(result)

                if data.get("status") == "success":
                    short_url = data.get("shortenedUrl")
                    if short_url and short_url.startswith("https://"):
                        return short_url

                print("[VPLINK] API Error:", data)

    except Exception as e:
        print("[VPLINK] Failed:", str(e))

    return url
