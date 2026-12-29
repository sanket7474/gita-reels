"""One-time helper: get a YouTube refresh token (run locally).

Usage (on your own machine, never in CI/chat):
    pip install requests
    YT_CLIENT_ID=... YT_CLIENT_SECRET=... \
        python scripts/get_youtube_refresh_token.py

Opens Google consent in your browser (sign in with the channel's
Google account), catches the redirect on http://localhost:8080,
exchanges the code, and prints the refresh token IN YOUR TERMINAL
ONLY. Copy it yourself into the GitHub secret YT_REFRESH_TOKEN.
Never paste it in chat or commit it.

Prereqs (INSTALL.md): Google Cloud project with YouTube Data API v3
enabled, OAuth consent screen published (In production — Testing
mode refresh tokens expire in 7 days), Desktop OAuth client with
http://localhost:8080 as an authorized redirect URI if asked.
"""

import os
import sys
import urllib.parse
import webbrowser
from http.server import BaseHTTPRequestHandler, HTTPServer

import requests

CLIENT_ID = os.getenv("YT_CLIENT_ID", "").strip()
CLIENT_SECRET = os.getenv("YT_CLIENT_SECRET", "").strip()
REDIRECT_URI = "http://localhost:8080"
SCOPES = ("https://www.googleapis.com/auth/youtube.upload "
          "https://www.googleapis.com/auth/youtube.readonly")

_code: dict[str, str] = {}


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):  # noqa: N802 (stdlib name)
        params = urllib.parse.parse_qs(
            urllib.parse.urlparse(self.path).query)
        _code["code"] = params.get("code", [""])[0]
        _code["error"] = params.get("error", [""])[0]
        self.send_response(200)
        self.send_header("Content-Type", "text/html")
        self.end_headers()
        self.wfile.write(b"<h2>Done - return to your terminal.</h2>")

    def log_message(self, *args):  # keep terminal clean
        pass


def main() -> None:
    if not CLIENT_ID or not CLIENT_SECRET:
        sys.exit("Set YT_CLIENT_ID and YT_CLIENT_SECRET env vars "
                 "first (from your Desktop OAuth client).")
    auth_url = "https://accounts.google.com/o/oauth2/v2/auth?" + \
        urllib.parse.urlencode({
            "client_id": CLIENT_ID,
            "redirect_uri": REDIRECT_URI,
            "response_type": "code",
            "scope": SCOPES,
            "access_type": "offline",   # <-- gets a refresh token
            "prompt": "consent",        # <-- forces re-issue
        })
    print("Opening Google consent in your browser...")
    print("If it does not open, paste this URL manually:\n", auth_url)
    webbrowser.open(auth_url)
    HTTPServer(("localhost", 8080), Handler).handle_request()
    if _code.get("error") or not _code.get("code"):
        sys.exit(f"Consent failed: {_code.get('error') or 'no code'}")
    res = requests.post("https://oauth2.googleapis.com/token", data={
        "client_id": CLIENT_ID,
        "client_secret": CLIENT_SECRET,
        "code": _code["code"],
        "grant_type": "authorization_code",
        "redirect_uri": REDIRECT_URI,
    }, timeout=30)
    if res.status_code != 200:
        sys.exit(f"Token exchange failed HTTP {res.status_code}: "
                 f"{res.text[:500]}")
    refresh = res.json().get("refresh_token", "")
    if not refresh:
        sys.exit("No refresh_token returned — revoke access at "
                 "myaccount.google.com/permissions and retry "
                 "(prompt=consent should force a fresh one).")
    print("\nYour refresh token (copy into GitHub secret "
          "YT_REFRESH_TOKEN yourself, never paste in chat):\n")
    print(refresh)


if __name__ == "__main__":
    main()
