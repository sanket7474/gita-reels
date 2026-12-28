"""Publish the generated reel to Instagram via the Facebook Login Graph API.

Required environment variables:
    IG_USER_ID       Instagram professional account ID
    IG_ACCESS_TOKEN  Long-lived user token (instagram_basic +
                     instagram_content_publish + pages_show_list +
                     pages_read_engagement)
    VIDEO_URL        Public URL of the reel MP4

Optional:
    CAPTION_FILE     Defaults to output/caption.txt
    DISCORD_WEBHOOK  Discord webhook for success/failure notifications
    ALLOW_DUPLICATE  Set to "1" to post even if today's verse is already up
"""

import os
import re
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

import requests

IG_USER_ID = os.getenv("IG_USER_ID", "").strip()
ACCESS_TOKEN = os.getenv("IG_ACCESS_TOKEN", "").strip()
VIDEO_URL = os.getenv("VIDEO_URL", "").strip()
CAPTION_FILE = Path(os.getenv("CAPTION_FILE", "output/caption.txt"))
DISCORD_WEBHOOK = os.getenv("DISCORD_WEBHOOK", "").strip()
ALLOW_DUPLICATE = os.getenv("ALLOW_DUPLICATE", "").strip() == "1"

API_VERSION = "v24.0"
BASE_URL = f"https://graph.facebook.com/{API_VERSION}"
IST = timezone(timedelta(hours=5, minutes=30))
REQUEST_TIMEOUT = 30
STATUS_TIMEOUT_SECONDS = 600
STATUS_INTERVAL_SECONDS = 10


def scrub(text) -> str:
    """Never let the token leak into logs or Discord messages."""
    text = str(text)
    if ACCESS_TOKEN:
        text = text.replace(ACCESS_TOKEN, "<redacted>")
    return text


def fail(message: str) -> None:
    message = scrub(message)
    print(message, file=sys.stderr)
    send_discord_notification(message)
    sys.exit(1)


def send_discord_notification(message: str) -> None:
    if not DISCORD_WEBHOOK:
        return
    try:
        res = requests.post(
            DISCORD_WEBHOOK,
            json={"content": scrub(message)[:1900]},
            timeout=REQUEST_TIMEOUT,
        )
        if res.status_code not in (200, 204):
            print(f"Discord notification failed: HTTP {res.status_code}")
    except requests.RequestException as exc:
        print(f"Discord notification error: {scrub(exc)}")


def graph_request(method: str, path: str, *, params=None, data=None,
                  fail_on_error: bool = True) -> dict:
    """Call the Graph API with the token in the Authorization header.

    Keeping the token out of the URL/query string keeps it out of logs.
    """
    try:
        res = requests.request(
            method,
            f"{BASE_URL}/{path.lstrip('/')}",
            params=params,
            data=data,
            headers={"Authorization": f"Bearer {ACCESS_TOKEN}"},
            timeout=REQUEST_TIMEOUT,
        )
    except requests.RequestException as exc:
        if not fail_on_error:
            print(f"⚠️ Graph API request failed ({method} {path}): {scrub(exc)}")
            return {}
        fail(f"❌ Graph API request failed ({method} {path}): {exc}")

    try:
        payload = res.json()
    except ValueError:
        if not fail_on_error:
            return {}
        fail(f"❌ Graph API returned non-JSON (HTTP {res.status_code}): {res.text[:500]}")

    if res.status_code >= 400 or "error" in payload:
        if not fail_on_error:
            print(f"⚠️ Graph API error ({method} {path}): {scrub(payload)}")
            return {}
        fail(f"❌ Graph API error ({method} {path}, HTTP {res.status_code}): {payload}")
    return payload


def check_environment(caption: str) -> None:
    missing = [
        name
        for name, value in (
            ("IG_USER_ID", IG_USER_ID),
            ("IG_ACCESS_TOKEN", ACCESS_TOKEN),
            ("VIDEO_URL", VIDEO_URL),
        )
        if not value
    ]
    if missing:
        fail(f"❌ Missing required environment variable(s): {', '.join(missing)}")
    if not VIDEO_URL.startswith("https://"):
        fail(f"❌ VIDEO_URL must be a public https URL, got: {VIDEO_URL}")
    if not caption.strip():
        fail(f"❌ Caption file is empty: {CAPTION_FILE}")


def validate_token_and_account() -> str:
    """Verify the token works AND belongs to the expected IG account.

    The old script only called /me, which passes even when the token has
    no Instagram permissions or points at the wrong account.
    """
    me = graph_request("GET", "me", params={"fields": "id,name"})
    account = graph_request(
        "GET", IG_USER_ID, params={"fields": "id,username"}
    )
    username = account.get("username", "")
    print(
        f"✅ Token valid for {me.get('name', 'unknown user')}; "
        f"Instagram account @{username} ({account.get('id')})"
    )
    return username


def reference_line(caption: str) -> str:
    """Extract e.g. 'Reference: Bhagavad Gita 2.47' from the caption."""
    match = re.search(r"Reference:\s*Bhagavad Gita\s*([0-9]+\.[0-9]+)", caption)
    return f"Bhagavad Gita {match.group(1)}" if match else ""


def already_posted_today(caption: str) -> dict | None:
    """Duplicate guard: same verse already published today (IST)?

    Without this, re-running the workflow posts the same reel again.
    """
    reference = reference_line(caption)
    if not reference:
        return None

    today_ist = datetime.now(IST).date()
    media = graph_request(
        "GET",
        f"{IG_USER_ID}/media",
        params={"fields": "id,caption,timestamp,permalink", "limit": 10},
    )
    for item in media.get("data", []):
        timestamp = item.get("timestamp", "")
        try:
            posted_ist = datetime.fromisoformat(
                timestamp.replace("Z", "+00:00")
            ).astimezone(IST)
        except ValueError:
            continue
        if posted_ist.date() == today_ist and reference in item.get("caption", ""):
            return item
    return None


def create_media(caption: str) -> str:
    payload = graph_request(
        "POST",
        f"{IG_USER_ID}/media",
        data={
            "media_type": "REELS",
            "video_url": VIDEO_URL,
            "caption": caption,
            "share_to_feed": "true",
        },
    )
    container_id = payload.get("id")
    if not container_id:
        fail(f"❌ Media container created without an id: {payload}")
    print(f"📦 Media container created: {container_id}")
    return container_id


def wait_until_ready(container_id: str) -> None:
    deadline = time.monotonic() + STATUS_TIMEOUT_SECONDS
    while time.monotonic() < deadline:
        payload = graph_request(
            "GET", container_id, params={"fields": "status_code,status"}
        )
        status = payload.get("status_code")
        print(f"⏳ Container status: {status}")
        if status == "FINISHED":
            return
        if status in ("ERROR", "EXPIRED"):
            fail(f"❌ Instagram could not process the reel: {payload}")
        time.sleep(STATUS_INTERVAL_SECONDS)
    fail(
        f"❌ Timed out after {STATUS_TIMEOUT_SECONDS}s waiting for "
        f"Instagram to process container {container_id}"
    )


def publish_media(container_id: str) -> dict:
    payload = graph_request(
        "POST",
        f"{IG_USER_ID}/media_publish",
        data={"creation_id": container_id},
    )
    published_id = payload.get("id")
    if not published_id:
        fail(f"❌ Publish returned no media id: {payload}")

    # The reel is published; a permalink lookup failure must not
    # turn a successful post into a failed workflow run.
    details = graph_request(
        "GET", published_id, params={"fields": "permalink"},
        fail_on_error=False,
    )
    permalink = details.get("permalink", "")

    print(f"✅ Reel published: {published_id} {permalink}".strip())
    return {"id": published_id, "permalink": permalink}


def main() -> None:
    if not CAPTION_FILE.exists():
        fail(f"❌ Caption file not found: {CAPTION_FILE}")
    caption = CAPTION_FILE.read_text(encoding="utf-8")

    check_environment(caption)
    username = validate_token_and_account()

    if not ALLOW_DUPLICATE:
        existing = already_posted_today(caption)
        if existing:
            message = (
                f"⏭️ Already posted today, skipping duplicate: "
                f"{existing.get('permalink', existing.get('id'))}"
            )
            print(message)
            send_discord_notification(message)
            return

    container_id = create_media(caption)
    wait_until_ready(container_id)
    published = publish_media(container_id)

    summary = (
        f"📅 **Daily Instagram Post Summary**\n"
        f"🕒 Time: {datetime.now(IST).strftime('%Y-%m-%d %H:%M:%S')} IST\n"
        f"🎬 Reel posted ✅ @{username}\n"
        f"🔗 {published['permalink'] or published['id']}\n"
        f"📖 Caption preview: {caption.strip()[:100]}...\n"
        f"🌐 Video URL: {VIDEO_URL}\n"
    )
    send_discord_notification(summary)


if __name__ == "__main__":
    main()
