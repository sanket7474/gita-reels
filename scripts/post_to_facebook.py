"""Publish the generated reel to the Facebook Page via Graph API.

Native Page reel upload (not Accounts Centre cross-posting), same
MP4 + caption as Instagram. Runs after the Instagram step in the
workflow with continue-on-error, so a Facebook failure never blocks
or fails the Instagram post.

Required environment variables:
    IG_ACCESS_TOKEN  Long-lived user token. For Facebook it must ALSO
                     include pages_manage_posts (regenerate the token
                     with that scope; see INSTALL.md). The script
                     exchanges it for a Page access token itself.
    VIDEO_URL        Public URL of the reel MP4 (GitHub Pages dated
                     URL). Meta fetches the file from this URL.

Optional:
    FB_PAGE_ID       Facebook Page ID (default: Gita Daily Wisdom)
    VIDEO_FILE       Local MP4 fallback if Meta rejects the hosted
                     fetch (default: output/reel.mp4)
    CAPTION_FILE     Defaults to output/caption.txt
    DISCORD_WEBHOOK  Discord webhook for success/failure notifications
    ALLOW_DUPLICATE  Set to "1" to post even if today's verse is up

Upload flow (Graph API v24.0, Page video_reels edge):
    1. POST /{page-id}/video_reels  upload_phase=start
       -> {video_id, upload_url} on rupload.facebook.com
    2. POST upload_url with header "Authorization: OAuth <page-token>"
       and either "file_url: <VIDEO_URL>" (Meta fetches the hosted
       file) or the raw MP4 bytes with offset/file_size headers.
       NOTE: rupload wants the literal "OAuth" scheme, not "Bearer",
       and file_url as a header, not a form field.
    3. POST /{page-id}/video_reels  upload_phase=finish,
       video_state=PUBLISHED, description=caption
    4. Poll GET /{video-id}?fields=status until ready/published.
"""

import os
import re
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

import requests

USER_TOKEN = os.getenv("IG_ACCESS_TOKEN", "").strip()
FB_PAGE_ID = os.getenv("FB_PAGE_ID", "").strip() or "900236806515257"
VIDEO_URL = os.getenv("VIDEO_URL", "").strip()
VIDEO_FILE = Path(os.getenv("VIDEO_FILE", "output/reel.mp4"))
CAPTION_FILE = Path(os.getenv("CAPTION_FILE", "output/caption.txt"))
DISCORD_WEBHOOK = os.getenv("DISCORD_WEBHOOK", "").strip()
ALLOW_DUPLICATE = os.getenv("ALLOW_DUPLICATE", "").strip() == "1"

API_VERSION = "v24.0"
BASE_URL = f"https://graph.facebook.com/{API_VERSION}"
IST = timezone(timedelta(hours=5, minutes=30))
REQUEST_TIMEOUT = 30
UPLOAD_TIMEOUT = 300
STATUS_TIMEOUT_SECONDS = 600
STATUS_INTERVAL_SECONDS = 15

# Every token we ever hold, so scrub() can redact all of them.
_TOKENS: list[str] = [USER_TOKEN] if USER_TOKEN else []

TOKEN_HELP = (
    "Regenerate the long-lived token in Graph API Explorer with scopes "
    "instagram_basic, instagram_content_publish, pages_show_list, "
    "pages_read_engagement AND pages_manage_posts (add the permission "
    "to the Meta app first), extend it in the Access Token Debugger, "
    "and update the IG_ACCESS_TOKEN GitHub secret. See INSTALL.md."
)


def scrub(text) -> str:
    """Never let a token leak into logs or Discord messages."""
    text = str(text)
    for token in _TOKENS:
        if token:
            text = text.replace(token, "<redacted>")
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


def _is_permission_error(payload: dict) -> bool:
    error = payload.get("error", {}) if isinstance(payload, dict) else {}
    message = str(error.get("message", "")).lower()
    return (
        error.get("code") in (10, 200, 190)
        or "permission" in message
        or "pages_manage_posts" in message
    )


def graph_request(method: str, path: str, token: str, *, params=None,
                  data=None, fail_on_error: bool = True,
                  scope_hint: bool = False) -> dict:
    """Graph API call with the token in the Authorization header."""
    try:
        res = requests.request(
            method,
            f"{BASE_URL}/{path.lstrip('/')}",
            params=params,
            data=data,
            headers={"Authorization": f"Bearer {token}"},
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
        hint = f"\n👉 {TOKEN_HELP}" if scope_hint and _is_permission_error(payload) else ""
        fail(f"❌ Graph API error ({method} {path}, HTTP {res.status_code}): {payload}{hint}")
    return payload


def get_page_token() -> tuple[str, str]:
    """Exchange the user token for a Page access token.

    Page reel publishing requires a Page token; the user token alone
    fails (this is the classic reason FB posting "doesn't work").
    """
    payload = graph_request(
        "GET", FB_PAGE_ID, USER_TOKEN,
        params={"fields": "access_token,name"},
        scope_hint=True,
    )
    page_token = payload.get("access_token", "")
    if not page_token:
        fail(
            "❌ No Page access token returned for Page "
            f"{FB_PAGE_ID} — the user token probably lacks "
            f"pages_manage_posts.\n👉 {TOKEN_HELP}"
        )
    _TOKENS.append(page_token)
    page_name = payload.get("name", FB_PAGE_ID)
    print(f"✅ Page token obtained for {page_name} ({FB_PAGE_ID})")
    return page_token, page_name


def reference_line(caption: str) -> str:
    """Extract e.g. 'Bhagavad Gita 2.47' from the caption."""
    match = re.search(r"Reference:\s*Bhagavad Gita\s*([0-9]+\.[0-9]+)", caption)
    return f"Bhagavad Gita {match.group(1)}" if match else ""


def already_posted_today(page_token: str, caption: str) -> dict | None:
    """Duplicate guard: same verse already on the Page today (IST)?"""
    reference = reference_line(caption)
    if not reference:
        return None

    today_ist = datetime.now(IST).date()
    payload = graph_request(
        "GET", f"{FB_PAGE_ID}/video_reels", page_token,
        params={"fields": "id,description,created_time,permalink_url",
                "limit": 10},
        fail_on_error=False,
    )
    for item in payload.get("data", []):
        created = item.get("created_time", "")
        try:
            posted_ist = datetime.fromisoformat(
                created.replace("Z", "+00:00")
            ).astimezone(IST)
        except ValueError:
            continue
        if posted_ist.date() == today_ist and reference in item.get("description", ""):
            return item
    return None


def start_upload(page_token: str) -> tuple[str, str]:
    payload = graph_request(
        "POST", f"{FB_PAGE_ID}/video_reels", page_token,
        data={"upload_phase": "start"},
        scope_hint=True,
    )
    video_id = payload.get("video_id") or payload.get("id")
    upload_url = payload.get("upload_url", "")
    if not video_id or not upload_url:
        fail(f"❌ Upload start returned no video_id/upload_url: {payload}")
    print(f"📦 Facebook upload session started: video {video_id}")
    return str(video_id), upload_url


def _rupload(upload_url: str, page_token: str, headers: dict,
             data=None) -> dict:
    """POST to rupload.facebook.com (OAuth scheme, not Bearer)."""
    all_headers = {"Authorization": f"OAuth {page_token}", **headers}
    res = requests.post(
        upload_url, headers=all_headers, data=data, timeout=UPLOAD_TIMEOUT
    )
    try:
        payload = res.json()
    except ValueError:
        payload = {"raw": res.text[:500]}
    if res.status_code >= 400 or "error" in payload:
        raise RuntimeError(
            f"rupload HTTP {res.status_code}: {scrub(payload)}"
        )
    return payload


def upload_video(page_token: str) -> str:
    """Upload via hosted file_url; fall back to raw bytes.

    Each attempt uses a fresh upload session, since a failed transfer
    can consume the session.
    """
    if VIDEO_URL:
        video_id, upload_url = start_upload(page_token)
        try:
            _rupload(upload_url, page_token, {"file_url": VIDEO_URL})
            print(f"⬆️ Hosted upload accepted (Meta fetches {VIDEO_URL})")
            return video_id
        except (requests.RequestException, RuntimeError) as exc:
            print(f"⚠️ Hosted file_url upload failed ({scrub(exc)}); "
                  "falling back to binary upload")

    if not VIDEO_FILE.exists():
        fail(
            f"❌ No VIDEO_URL upload and local file not found: {VIDEO_FILE}"
        )
    video_id, upload_url = start_upload(page_token)
    file_bytes = VIDEO_FILE.read_bytes()
    try:
        _rupload(
            upload_url, page_token,
            {
                "offset": "0",
                "file_size": str(len(file_bytes)),
                "Content-Type": "application/octet-stream",
            },
            data=file_bytes,
        )
    except (requests.RequestException, RuntimeError) as exc:
        fail(f"❌ Binary upload to Facebook failed: {exc}")
    print(f"⬆️ Binary upload done ({len(file_bytes)} bytes)")
    return video_id


def finish_upload(page_token: str, video_id: str, caption: str) -> dict:
    title_match = re.search(r"Bhagavad Gita Chapter [0-9]+ Verse [0-9]+[^\n]*", caption)
    payload = graph_request(
        "POST", f"{FB_PAGE_ID}/video_reels", page_token,
        data={
            "upload_phase": "finish",
            "video_id": video_id,
            "video_state": "PUBLISHED",
            "description": caption,
            "title": title_match.group(0) if title_match else "Gita Daily Wisdom",
        },
        scope_hint=True,
    )
    print(f"✅ Facebook finish accepted: {scrub(payload)}")
    return payload


def wait_until_ready(page_token: str, video_id: str) -> str:
    """Poll processing status; a slow transcode is not a failure."""
    deadline = time.monotonic() + STATUS_TIMEOUT_SECONDS
    permalink = ""
    while time.monotonic() < deadline:
        payload = graph_request(
            "GET", video_id, page_token,
            params={"fields": "status,permalink_url"},
            fail_on_error=False,
        )
        permalink = payload.get("permalink_url", permalink)
        status = payload.get("status", {})
        video_status = status.get("video_status", "") if isinstance(status, dict) else ""
        print(f"⏳ Facebook video status: {video_status or status}")
        if video_status in ("ready", "published"):
            return permalink
        if video_status in ("error", "upload_failed", "expired"):
            fail(f"❌ Facebook could not process the reel: {payload}")
        time.sleep(STATUS_INTERVAL_SECONDS)
    print("⚠️ Facebook still processing after "
          f"{STATUS_TIMEOUT_SECONDS}s; finish was accepted, not failing")
    return permalink


def main() -> None:
    if not USER_TOKEN:
        fail("❌ Missing required environment variable: IG_ACCESS_TOKEN")
    if not CAPTION_FILE.exists():
        fail(f"❌ Caption file not found: {CAPTION_FILE}")
    caption = CAPTION_FILE.read_text(encoding="utf-8")
    if not caption.strip():
        fail(f"❌ Caption file is empty: {CAPTION_FILE}")
    if VIDEO_URL and not VIDEO_URL.startswith("https://"):
        fail(f"❌ VIDEO_URL must be a public https URL, got: {VIDEO_URL}")

    page_token, page_name = get_page_token()

    if not ALLOW_DUPLICATE:
        existing = already_posted_today(page_token, caption)
        if existing:
            message = (
                "⏭️ Already on Facebook Page today, skipping duplicate: "
                f"{existing.get('permalink_url', existing.get('id'))}"
            )
            print(message)
            send_discord_notification(message)
            return

    video_id = upload_video(page_token)
    finish_upload(page_token, video_id, caption)
    permalink = wait_until_ready(page_token, video_id)

    summary = (
        f"📅 **Daily Facebook Post Summary**\n"
        f"🕒 Time: {datetime.now(IST).strftime('%Y-%m-%d %H:%M:%S')} IST\n"
        f"🎬 Reel posted ✅ {page_name}\n"
        f"🔗 {permalink or video_id}\n"
        f"📖 Caption preview: {caption.strip()[:100]}...\n"
    )
    print(summary)
    send_discord_notification(summary)


if __name__ == "__main__":
    main()
