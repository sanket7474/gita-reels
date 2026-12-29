"""Publish the generated reel to YouTube Shorts via Data API v3.

Native upload (same MP4 + caption as Instagram/Facebook), runs after
the Facebook step in the workflow, v2 mode only, with
continue-on-error — a YouTube failure never blocks Instagram.

No Google client library: plain `requests` + OAuth2 refresh-token
flow + resumable upload (videos.insert, uploadType=resumable).

Required environment variables (GitHub secrets, see INSTALL.md):
    YT_CLIENT_ID      OAuth2 client ID (Desktop app)
    YT_CLIENT_SECRET  OAuth2 client secret
    YT_REFRESH_TOKEN  Long-lived refresh token for the channel

If any of the three is missing the script SKIPS gracefully (exit 0)
so the package works before YouTube is set up.

Optional:
    YT_PRIVACY        public (default) | unlisted | private
    VIDEO_FILE        Local MP4 (default: output/reel.mp4)
    CAPTION_FILE      Defaults to output/caption.txt
    DISCORD_WEBHOOK   Discord webhook for notifications
    ALLOW_DUPLICATE   Set to "1" to post even if today's verse is up

⚠️ Unverified-project lock: until the Google Cloud project passes
YouTube's API audit / compliance review, uploads from it are forced
PRIVATE no matter what privacyStatus we send. See INSTALL.md.
"""

import os
import re
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import requests

CLIENT_ID = os.getenv("YT_CLIENT_ID", "").strip()
CLIENT_SECRET = os.getenv("YT_CLIENT_SECRET", "").strip()
REFRESH_TOKEN = os.getenv("YT_REFRESH_TOKEN", "").strip()
PRIVACY = (os.getenv("YT_PRIVACY", "public").strip().lower() or "public")
VIDEO_FILE = Path(os.getenv("VIDEO_FILE", "output/reel.mp4"))
CAPTION_FILE = Path(os.getenv("CAPTION_FILE", "output/caption.txt"))
DISCORD_WEBHOOK = os.getenv("DISCORD_WEBHOOK", "").strip()
ALLOW_DUPLICATE = os.getenv("ALLOW_DUPLICATE", "").strip() == "1"

TOKEN_URL = "https://oauth2.googleapis.com/token"
API_BASE = "https://www.googleapis.com/youtube/v3"
UPLOAD_URL = ("https://www.googleapis.com/upload/youtube/v3/videos"
              "?uploadType=resumable&part=snippet,status")
IST = timezone(timedelta(hours=5, minutes=30))
REQUEST_TIMEOUT = 30
UPLOAD_TIMEOUT = 600
CATEGORY_EDUCATION = "27"
TAGS = ["Bhagavad Gita", "Krishna", "Gita Wisdom", "Hindi",
        "Daily Wisdom", "Shorts", "Radhe Radhe"]

_SECRETS: list[str] = [s for s in (CLIENT_SECRET, REFRESH_TOKEN) if s]


def scrub(text) -> str:
    """Never let a secret/token leak into logs or Discord."""
    text = str(text)
    for secret in _SECRETS:
        if secret:
            text = text.replace(secret, "<redacted>")
    return text


def send_discord(message: str) -> None:
    if not DISCORD_WEBHOOK:
        return
    try:
        requests.post(DISCORD_WEBHOOK,
                      json={"content": scrub(message)[:1900]},
                      timeout=REQUEST_TIMEOUT)
    except requests.RequestException as exc:
        print(f"Discord notification error: {scrub(exc)}")


def fail(message: str) -> None:
    message = scrub(message)
    print(message, file=sys.stderr)
    send_discord(message)
    sys.exit(1)


def api_error_hint(status: int, body: str) -> str:
    low = body.lower()
    if "quota" in low:
        return ("YouTube API quota exceeded (videos.insert ≈1600 "
                "units; default quota 10,000/day). Wait for the "
                "midnight PT reset or request more quota.")
    if "uploadlimitexceeded" in low or "upload limit" in low:
        return "Channel daily upload limit reached; try tomorrow."
    if status in (401, 403) and ("invalid_grant" in low
                                  or "unauthorized" in low):
        return ("Refresh token rejected — it may be revoked/expired "
                "(testing-mode consent screens expire refresh tokens "
                "after 7 days; publish the consent screen). Re-run "
                "scripts/get_youtube_refresh_token.py and update "
                "the YT_REFRESH_TOKEN secret. See INSTALL.md.")
    return ""


def refresh_access_token() -> str:
    try:
        res = requests.post(TOKEN_URL, data={
            "client_id": CLIENT_ID,
            "client_secret": CLIENT_SECRET,
            "refresh_token": REFRESH_TOKEN,
            "grant_type": "refresh_token",
        }, timeout=REQUEST_TIMEOUT)
    except requests.RequestException as exc:
        fail(f"❌ YouTube token refresh request failed: {scrub(exc)}")
    if res.status_code != 200:
        hint = api_error_hint(res.status_code, res.text)
        fail(f"❌ YouTube token refresh failed HTTP {res.status_code}: "
             f"{scrub(res.text[:500])}" + (f"\n{hint}" if hint else ""))
    token = res.json().get("access_token", "")
    if not token:
        fail("❌ YouTube token refresh returned no access_token")
    _SECRETS.append(token)
    return token


def build_title(caption: str) -> str:
    """First caption line (SEO hook) + #Shorts, ≤100 chars."""
    first = ""
    for line in caption.splitlines():
        line = line.strip().strip("🕉️").strip()
        if line:
            first = line
            break
    if not first:
        first = "Bhagavad Gita Daily Wisdom"
    if "#shorts" not in first.lower():
        first = f"{first} #Shorts"
    if len(first) > 100:
        first = first[:92].rstrip() + " #Shorts"
    return first[:100]


def reference_line(caption: str) -> str:
    match = re.search(r"Reference:\s*Bhagavad Gita\s*[\d.]+", caption)
    return match.group(0) if match else ""


def already_uploaded_today(access_token: str, caption: str) -> bool:
    """Duplicate guard, quota-cheap: channels.list (1 unit) +
    playlistItems.list on the uploads playlist (1 unit). Needs the
    youtube.readonly scope; if unavailable, warn and continue
    (upload itself is ~1600 units, guard is negligible)."""
    ref = reference_line(caption)
    if not ref or ALLOW_DUPLICATE:
        return False
    headers = {"Authorization": f"Bearer {access_token}"}
    try:
        res = requests.get(f"{API_BASE}/channels", headers=headers,
                           params={"part": "contentDetails",
                                   "mine": "true"},
                           timeout=REQUEST_TIMEOUT)
        res.raise_for_status()
        items = res.json().get("items", [])
        uploads = (items[0]["contentDetails"]["relatedPlaylists"]
                   ["uploads"]) if items else ""
        if not uploads:
            print("⚠️ Duplicate guard: no uploads playlist found, "
                  "continuing")
            return False
        res = requests.get(f"{API_BASE}/playlistItems",
                           headers=headers,
                           params={"part": "snippet",
                                   "playlistId": uploads,
                                   "maxResults": 10},
                           timeout=REQUEST_TIMEOUT)
        res.raise_for_status()
        today_ist = datetime.now(IST).date()
        for item in res.json().get("items", []):
            snippet = item.get("snippet", {})
            if ref not in snippet.get("description", ""):
                continue
            published = snippet.get("publishedAt", "")
            try:
                pub_date = (datetime.fromisoformat(
                    published.replace("Z", "+00:00"))
                    .astimezone(IST).date())
            except ValueError:
                continue
            if pub_date == today_ist:
                video_id = (snippet.get("resourceId", {})
                            .get("videoId", ""))
                print(f"⏭️ Duplicate guard: '{ref}' already on "
                      f"YouTube today (video {video_id}), skipping")
                return True
    except (requests.RequestException, KeyError, IndexError) as exc:
        print(f"⚠️ Duplicate guard check failed ({scrub(exc)}), "
              "continuing with upload")
    return False


def upload(access_token: str, caption: str) -> dict:
    size = VIDEO_FILE.stat().st_size
    metadata = {
        "snippet": {
            "title": build_title(caption),
            "description": caption[:5000],
            "tags": TAGS,
            "categoryId": CATEGORY_EDUCATION,
            "defaultLanguage": "hi",
        },
        "status": {
            "privacyStatus": PRIVACY,
            "madeForKids": False,
            "selfDeclaredMadeForKids": False,
        },
    }
    headers = {
        "Authorization": f"Bearer {access_token}",
        "Content-Type": "application/json; charset=UTF-8",
        "X-Upload-Content-Type": "video/mp4",
        "X-Upload-Content-Length": str(size),
    }
    try:
        res = requests.post(UPLOAD_URL, headers=headers,
                            json=metadata, timeout=REQUEST_TIMEOUT)
    except requests.RequestException as exc:
        fail(f"❌ YouTube resumable init failed: {scrub(exc)}")
    if res.status_code not in (200, 201):
        hint = api_error_hint(res.status_code, res.text)
        fail(f"❌ YouTube resumable init HTTP {res.status_code}: "
             f"{scrub(res.text[:500])}" + (f"\n{hint}" if hint else ""))
    session_url = res.headers.get("Location", "")
    if not session_url:
        fail("❌ YouTube resumable init returned no session URL")

    data = VIDEO_FILE.read_bytes()
    offset = 0
    while True:
        chunk = data[offset:]
        put_headers = {"Content-Type": "video/mp4"}
        if offset:
            put_headers["Content-Range"] = (
                f"bytes {offset}-{size - 1}/{size}")
        try:
            res = requests.put(session_url, headers=put_headers,
                               data=chunk, timeout=UPLOAD_TIMEOUT)
        except requests.RequestException as exc:
            fail(f"❌ YouTube upload PUT failed: {scrub(exc)}")
        if res.status_code in (200, 201):
            return res.json()
        if res.status_code == 308:  # Resume Incomplete
            range_header = res.headers.get("Range", "")
            match = re.search(r"bytes=0-(\d+)", range_header)
            new_offset = int(match.group(1)) + 1 if match else offset
            if new_offset <= offset:
                fail("❌ YouTube upload stalled (308 with no progress)")
            offset = new_offset
            print(f"↻ Resuming upload at byte {offset}/{size}")
            continue
        hint = api_error_hint(res.status_code, res.text)
        fail(f"❌ YouTube upload HTTP {res.status_code}: "
             f"{scrub(res.text[:500])}" + (f"\n{hint}" if hint else ""))


def main() -> None:
    missing = [name for name, value in (
        ("YT_CLIENT_ID", CLIENT_ID),
        ("YT_CLIENT_SECRET", CLIENT_SECRET),
        ("YT_REFRESH_TOKEN", REFRESH_TOKEN)) if not value]
    if missing:
        print(f"⏭️ YouTube not set up yet (missing secrets: "
              f"{', '.join(missing)}) — skipping Shorts upload. "
              "See INSTALL.md 'YouTube Shorts posting'.")
        return
    if PRIVACY not in ("public", "unlisted", "private"):
        fail(f"❌ YT_PRIVACY must be public|unlisted|private, "
             f"got '{PRIVACY}'")
    if not VIDEO_FILE.exists():
        fail(f"❌ {VIDEO_FILE} missing — render step must run first")
    if not CAPTION_FILE.exists():
        fail(f"❌ {CAPTION_FILE} missing — caption step must run first")
    caption = CAPTION_FILE.read_text(encoding="utf-8").strip()

    access_token = refresh_access_token()
    if already_uploaded_today(access_token, caption):
        return
    result = upload(access_token, caption)
    video_id = result.get("id", "")
    actual_privacy = (result.get("status", {})
                      .get("privacyStatus", "unknown"))
    url = f"https://youtube.com/shorts/{video_id}" if video_id else ""
    message = (f"✅ YouTube Short uploaded: {url} "
               f"(privacy: {actual_privacy})")
    if PRIVACY == "public" and actual_privacy == "private":
        message += ("\n⚠️ Requested public but YouTube forced it "
                    "PRIVATE — this is the unverified-project lock. "
                    "Request the YouTube API audit/compliance review "
                    "(INSTALL.md) to unlock public uploads; until "
                    "then make videos public manually in YouTube "
                    "Studio or keep YT_PRIVACY=private.")
    print(message)
    send_discord(message)


if __name__ == "__main__":
    main()
