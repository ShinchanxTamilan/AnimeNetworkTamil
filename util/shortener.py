"""VPlink URL shortener integration.

For vplink.in the API endpoint used by the service is /api (not the
/api/v1/shorten/ endpoint belonging to the separate vplinks.in domain).
The vplink.in API shape is currently documented only by third-party examples,
so keep the endpoint isolated here and fail safely to the original URL.
"""

import json
from urllib.parse import urlparse

import aiohttp

from info import SHORTENER_API, SHORTENER_URL


DEFAULT_VPLINK_HOST = "vplink.in"


def _api_endpoint():
    """Build the vplink.in API endpoint, accepting a domain or full URL."""
    configured = (SHORTENER_URL or DEFAULT_VPLINK_HOST).strip()
    if not configured:
        configured = DEFAULT_VPLINK_HOST
    if "://" not in configured:
        configured = "https://" + configured

    parsed = urlparse(configured)
    host = parsed.netloc or parsed.path.split("/", 1)[0]
    if not host:
        host = DEFAULT_VPLINK_HOST

    # vplink.in uses /api. Ignore any old/wrong path such as /api/v1/shorten/.
    return f"https://{host}/api"


def _extract_short_url(data):
    if not isinstance(data, dict):
        return None
    if str(data.get("status", "")).lower() not in ("success", "ok"):
        return None
    for key in ("shortenedUrl", "shortened_url", "short_url", "shortUrl", "url"):
        value = data.get(key)
        if isinstance(value, str) and value.startswith(("https://", "http://")):
            return value
    return None


async def shorten(url):
    """Return a VPlink short URL; preserve the original URL on any failure."""
    token = (SHORTENER_API or "").strip()
    if not token:
        print("[VPLINK] skipped: SHORTENER_API is not configured")
        return url

    parsed_target = urlparse(url)
    if parsed_target.hostname in ("localhost", "127.0.0.1", "0.0.0.0"):
        print("[VPLINK] skipped: destination URL is not public")
        return url

    endpoint = _api_endpoint()
    timeout = aiohttp.ClientTimeout(total=15)
    try:
        async with aiohttp.ClientSession(timeout=timeout) as session:
            async with session.get(
                endpoint,
                params={"api": token, "url": url},
                headers={"Accept": "application/json"},
            ) as response:
                body = await response.text()
                if response.status != 200:
                    # Never print the request URL or token: both may be sensitive.
                    print(f"[VPLINK] HTTP {response.status}: {body[:300]}")
                    return url

        try:
            data = json.loads(body)
        except (TypeError, ValueError):
            print(f"[VPLINK] API returned non-JSON response: {body[:200]}")
            return url

        short_url = _extract_short_url(data)
        if short_url:
            print("[VPLINK] Short link created successfully")
            return short_url

        # Error messages are safe to show; the token is never included.
        message = data.get("message", "Unknown API response") if isinstance(data, dict) else "Unexpected API response"
        print(f"[VPLINK] API error: {str(message)[:200]}")
    except (aiohttp.ClientError, TimeoutError) as exc:
        print(f"[VPLINK] request failed: {type(exc).__name__}")
    except Exception as exc:
        print(f"[VPLINK] unexpected error: {type(exc).__name__}: {exc}")

    return url
