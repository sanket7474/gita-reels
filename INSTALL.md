# Gita v2 Automation — Install Guide

Flat-vector Arjun–Krishna dialogue reel with cloud speech bubbles,
two Hindi voices, Krishna pitch 0.95 + temple echo, your Music1–10
rotation ducked underneath. **Daily pipeline is script-only — no AI
generation.** Scripts and assets are pre-made files in the repo.
The only external service is **edge-tts** (Microsoft Edge online TTS,
free, no API key) for voice synthesis; everything else is
deterministic code. Fully-offline alternative: Piper TTS
(github.com/rhasspy/piper) — swap `edge_tts_scene()` in
`scripts/make_dialogue_reel.py`, rest unchanged.

## How to install

Unzip into the root of `github.com/sanket7474/gita-reels`
(it mirrors repo structure), commit, push. Your existing
`assets/music/Music1–10.mp3`, Cloudflare Worker scheduler, GitHub
secrets (`IG_USER_ID`, `IG_ACCESS_TOKEN`, `DISCORD_WEBHOOK`) and
GitHub Pages setup stay as they are — nothing new to configure.

Suggested single-line commit message:

```
(feat): dialogue bubble reel automation with remotion and script bank
```

**Push any time — v2 starts 2027-01-01.** The workflow has a date
gate (IST): before 2027-01-01 it runs the OLD format unchanged
(`pick_today_quote.py` → `make_caption.py` →
`make_reel_github_linux.py`), so 30–31 Dec 06:00 IST posts stay
exactly as before. From 2027-01-01 06:00 IST it auto-switches to
the v2 dialogue pipeline. Same Pages deploy + Instagram post steps
either way; Node/Remotion steps only run in v2 mode. Keep the old
legacy scripts and quote data in the repo until January (they are
not in this zip and nothing here deletes them).

Manual test: Actions → Daily Gita Reel → Run workflow, with
`force_mode` input — `auto` (default, date gate), `legacy`, or
`v2`. Warning: any manual run posts for real (duplicate guard
permitting); `force_mode=v2` before 1 Jan would post a cycled
January script early, so only use it if you accept that post.

Add to `.gitignore` if not present:

```
remotion/node_modules/
output/
pages/
remotion/public/assets/today-audio.m4a
```

## Files — where / what / why

### `.github/workflows/daily_reel.yml`
Where: replaces existing workflow. What: IST date gate
(legacy before 2027-01-01, v2 from 2027-01-01; manual
`force_mode` override), then either legacy scripts or Python +
Node v2 pipeline, dated mp4 to GitHub Pages (`force_orphan`),
polls until URL live, posts to Instagram.
Why: push now, switch automatically on 1 Jan; same proven
deploy/post path both modes; concurrency guard kept, no
`continue-on-error`, `cache: pip` now safe because
`requirements.txt` exists (its absence broke 29 Dec 2026 run).

### `requirements.txt`
Where: repo root. What: `edge-tts`, `requests`.
Why: voice synthesis + Instagram Graph API calls; also keys pip cache.

### `scripts/make_dialogue_reel.py`
Where: `scripts/`. What: picks today's entry from
`data/dialogue_YYYY_MM.json` (IST; `DIALOGUE_DATE`/`--date` override;
day-of-year cycle fallback), edge-tts per scene (Arjun younger/faster,
Krishna slower/deeper), ffmpeg mix — Krishna `rubberband pitch=0.95`
+ bass + `aecho` temple reverb, music `assets/music/Music{N}.mp3`
rotated by day-of-year, looped, volume 0.15, sidechain-ducked,
loudnorm — writes `remotion/public/assets/today-audio.m4a`,
`output/remotion-props.json`, `output/today_dialogue.json`.
Why: all daily decisions in one deterministic script; `--dry-run`
estimates durations for local wiring tests without TTS.

### `scripts/make_caption_v2.py`
Where: `scripts/`. What: caption from entry — SEO hook line,
shloka + reference, Hindi explanation, send CTA, Day N series line,
`Reference: Bhagavad Gita X.Y` line, ≤5 hashtags → `output/caption.txt`.
Why: caption keywords matter more than hashtags now; Reference line
is what `post_to_instagram.py`'s duplicate guard reads.

### `scripts/post_to_instagram.py`
Where: `scripts/` (unchanged fixed version). What: verifies token +
@dailywisdomgita, duplicate guard, container polling, posts reel.
Why: already proven; v2 only changes how the reel is made.

### `scripts/post_to_facebook.py`
Where: `scripts/`. What: native Facebook Page reel — exchanges the
user token for a Page token, duplicate guard (same Reference line
today IST), `video_reels` start → rupload transfer (hosted
`file_url` header, binary fallback) → finish `PUBLISHED` with the
same caption, polls processing status. Workflow runs it after
Instagram, **v2 mode only**, with `continue-on-error: true`.
Why: native upload beats Accounts Centre cross-posting (same
caption/time, logs on failure); FB failure never blocks Instagram.

### `scripts/post_to_youtube.py` + `scripts/get_youtube_refresh_token.py`
Where: `scripts/`. What: native YouTube Short — OAuth2 refresh-token
flow + Data API v3 resumable upload (`videos.insert`) of the same
mp4, title = caption SEO line + `#Shorts`, description = caption,
duplicate guard (uploads playlist, ~2 quota units), forced-private
detection. No Google client library, just `requests`. Workflow runs
it after Facebook, **v2 mode only**, `continue-on-error: true`; if
the `YT_*` secrets are unset it **skips gracefully (exit 0)** so the
package works before YouTube setup. The `get_youtube_refresh_token.py`
helper is run once locally by you to mint the refresh token.
Why: Shorts is the third native home for the same reel; YouTube
failure never blocks Instagram/Facebook.

### `data/dialogue_2027_01.json` … `_03.json` + `data/SCHEMA.md`
Where: `data/`. What: 90 pre-written dialogue scripts
(Jan–Mar 2027, theme weeks, real verses, bubble-sized chunks) and
the schema/rules for adding months.
Why: hook scripts are the product; pre-writing them keeps the daily
run AI-free and reviewable. Add Apr–Dec the same way before April;
until then fallback cycles Jan–Mar.

### `remotion/` (package.json, package-lock.json, tsconfig.json, remotion.config.ts, src/, public/)
Where: repo root `remotion/`. What: React/TypeScript video project —
`src/GitaReel.tsx` (scene + cloud speech bubble default variant),
`src/scenarios.ts` (5 backgrounds: kurukshetra/yamuna/vrindavan/
temple/night; Arjun worried/questioning/sad/angry/relieved, Krishna
bigger, Arjun bowing, full legs/feet, halo speaker, no lip overlay),
`public/assets/` (character cutouts + backgrounds + sample audio),
`public/fonts/` (Noto Sans Devanagari + Latin, no square glyphs).
Why: spring-physics animation and clean text layout PIL couldn't do;
`npm ci` in Actions installs exact locked versions (node_modules
never committed).

## Facebook Page posting (from 1 Jan, v2 mode)

Same reel + caption also posts natively to the Gita Daily Wisdom
Facebook Page. One-time setup before 1 Jan:

1. Meta app (developers.facebook.com → Gita Daily Wisdom) → add
   permission **`pages_manage_posts`** to the relevant use case
   ("Manage everything on your Page"). No app review needed for
   your own Page/account.
2. Graph API Explorer → generate a user token with scopes
   `instagram_basic`, `instagram_content_publish`, `pages_show_list`,
   `pages_read_engagement`, **`pages_manage_posts`**, limited to the
   Gita Daily Wisdom Page + @dailywisdomgita.
3. Access Token Debugger → Extend → copy the long-lived token
   yourself into GitHub secret **`IG_ACCESS_TOKEN`** (replaces the
   current one; Instagram keeps working, scopes are a superset).
   Never paste the token in chat/files.
4. Optional: GitHub secret `FB_PAGE_ID` (defaults to
   `900236806515257` in the workflow if unset).

The script exchanges the user token for a Page token itself —
posting with the user token directly is why FB posting usually
fails. FB step is `continue-on-error`: if it fails (e.g. token not
yet regenerated), Instagram still posts and the run stays green,
but the FB step shows red with the reason in its log. Test warning:
a manual `force_mode=v2` run posts to Instagram AND Facebook for
real (duplicate guards permitting).

## YouTube Shorts posting (from 1 Jan, v2 mode)

Same reel + caption also uploads natively as a YouTube Short.
Until you finish this setup the workflow step just logs
"skipping" and everything else posts normally.

### ⚠️ Read this first: the unverified-project private lock

YouTube locks uploads from **unverified API projects to private** —
the video uploads fine but stays private no matter what
`privacyStatus` the script sends, until the project passes
YouTube's **API audit / compliance review**. This is the #1 reason
"my YouTube automation uploads but nobody can see it".

To unlock public uploads: submit the **YouTube API Services audit
form** (developers.google.com/youtube/v3/guides/quota_and_compliance_audits
— "Requesting an audit" / API compliance form), describing the app:
one daily Short to your own channel, automated upload of your own
content. Review typically takes days to a few weeks. Until approved,
either set secret `YT_PRIVACY=private` (honest state, flip the video
public manually in YouTube Studio if you want it live) or leave
`public` — the script detects the forced-private result and warns
in the log/Discord either way. **Apply for the audit early**; you
can do it before 1 Jan.

### One-time setup (you do this yourself; never paste secrets in chat)

1. **Google Cloud project**: console.cloud.google.com → create
   project (e.g. `gita-daily-wisdom`) → APIs & Services → Library →
   enable **YouTube Data API v3**.
2. **OAuth consent screen**: APIs & Services → OAuth consent screen
   → External → app name/support email → add scopes
   `.../auth/youtube.upload` and `.../auth/youtube.readonly` →
   **Publish app (In production)**. Do not leave it in Testing:
   testing-mode refresh tokens expire after 7 days.
3. **OAuth client**: Credentials → Create credentials → OAuth
   client ID → **Desktop app**. Note the client ID + secret.
4. **Refresh token** (local machine):
   ```
   pip install requests
   YT_CLIENT_ID=... YT_CLIENT_SECRET=... python scripts/get_youtube_refresh_token.py
   ```
   Sign in with the Google account that owns the YouTube channel,
   approve, and copy the printed refresh token yourself.
5. **GitHub secrets** (gita-reels → Settings → Secrets → Actions):
   `YT_CLIENT_ID`, `YT_CLIENT_SECRET`, `YT_REFRESH_TOKEN`, and
   optionally `YT_PRIVACY` (`public` default / `unlisted` / `private`).
6. **Request the API audit** (above) so uploads can go public.

Quota: `videos.insert` costs ~1,600 units, default quota is
10,000 units/day ≈ 6 uploads/day — plenty for 1 Short/day
(duplicate guard adds ~2 units). Test warning: a manual
`force_mode=v2` run uploads to Instagram, Facebook AND YouTube
for real (duplicate guards permitting).

## Daily flow

Cloudflare Worker 06:00 IST → workflow → date gate →
(before 2027-01-01: legacy quote reel | from 2027-01-01: pick
dialogue script → two voices → mix with rotating music → Remotion
bubble render) → dated mp4 on GitHub Pages → poll live → post to
@dailywisdomgita → post same reel to Facebook Page → upload same
reel as YouTube Short (both v2 only, non-blocking; YouTube skips
until YT_* secrets are set).
