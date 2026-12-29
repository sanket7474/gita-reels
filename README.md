<div align="center">

# Gita Daily Wisdom 🕉️

**One Bhagavad Gita verse. One real-life question. Every day.**

Arjun asks what we all ask — *result ki chinta, gussa, overthinking, comparison* — and Krishna answers with the shloka, its meaning in simple Hindi, and one thing to do today.

[![Daily Reel](https://github.com/sanket7474/gita-reels/actions/workflows/daily_reel.yml/badge.svg)](https://github.com/sanket7474/gita-reels/actions/workflows/daily_reel.yml)
![Remotion](https://img.shields.io/badge/Remotion-React%20video-0B84F3?logo=remotion&logoColor=white)
![Python](https://img.shields.io/badge/Python-automation-3776AB?logo=python&logoColor=white)
![TypeScript](https://img.shields.io/badge/TypeScript-strict-3178C6?logo=typescript&logoColor=white)
![Daily](https://img.shields.io/badge/posts-daily%206%20AM%20IST-F59E0B)

📿 **Instagram:** [@dailywisdomgita](https://www.instagram.com/dailywisdomgita) · **Facebook:** [Gita Daily Wisdom](https://www.facebook.com/profile.php?id=900236806515257) · **YouTube:** [@dailywisdomgita](https://www.youtube.com/@dailywisdomgita)

</div>

---

## What is this?

Every morning at **6 AM IST**, this repo wakes up on its own, picks the day's verse, voices a short Arjun–Krishna dialogue in Hindi, renders an animated reel, and posts it natively to Instagram, Facebook, and YouTube Shorts. No manual editing, no daily uploads — a fully scripted pipeline from shloka to published reel in about 25 seconds of video.

It is not a static quote card. Each reel is a small conversation:

1. **Arjun** voices a problem you actually have — exam pressure, anger, comparison, phone addiction, grief.
2. **Krishna** speaks the real shloka, with chapter and verse.
3. **Krishna** explains it in simple, spoken Hindi.
4. **Krishna** gives one small action for today — and a reason to send it to a friend who needs it.

## A day in the life — Day 1 · Chapter 2, Verse 47

> **अर्जुन:** केशव, result सोच-सोचकर मैं थक गया हूँ। मन शांत नहीं होता।
>
> **श्रीकृष्ण:** कर्मण्येवाधिकारस्ते मा फलेषु कदाचन। *(अध्याय 2 · श्लोक 47)*
>
> **श्रीकृष्ण:** पार्थ, तुम्हारा अधिकार सिर्फ़ कर्म पर है। फल पर कभी नहीं।
>
> **श्रीकृष्ण:** आज सिर्फ़ अपना काम करो। उसे भेजो जो result से डरता है। राधे राधे 🙏

Real verses only, genuine Sanskrit, no fabricated shlokas — every script is written and validated ahead of time.

## Features

- 🎭 **Arjun–Krishna dialogue format** — a relatable modern problem answered by a real verse, in ~25 seconds
- 🗣️ **Two Hindi voices** — a younger, faster Arjun and a deep, resonant Krishna with a gentle temple echo
- 💬 **Cloud speech bubbles** — dialogue pops in chunk by chunk, synced to the voice, tail pointing to the speaker
- 🏞️ **5 scenarios** — Kurukshetra dawn, Yamuna dusk, Vrindavan morning, temple dawn, Kurukshetra night
- 😟 **5 Arjun expressions** — worried, questioning, sad, angry, and relieved for the closing scene
- 🎵 **Rotating background music** — a different track each day, kept low and ducked under the voices
- ✨ **Living scene** — drifting clouds and particles, rotating rays behind Krishna, dawn-to-golden sky, progress bar
- 📝 **SEO captions** — searchable first line, shloka, meaning, a send-to-a-friend call to action, at most 5 hashtags
- 📲 **Native posting to Instagram + Facebook + YouTube Shorts** — the same reel uploaded directly to all three, never a cross-posted link
- 🛡️ **Duplicate guard** — the pipeline checks before posting, so a day never goes out twice
- 📅 **90-day script bank** — January to March 2027 fully written, one dialogue per day, no verse repeated
- 🤖 **Zero-touch daily automation** — scheduled, rendered, and published by scripts alone; no manual step in the loop

## How a reel is made

```mermaid
flowchart LR
    A["⏰ Cloudflare cron<br/>6:00 AM IST daily"] --> B["⚙️ GitHub Actions"]
    B --> C["📜 Pick today's<br/>dialogue script"]
    C --> D["🗣️ Hindi voices<br/>Arjun + Krishna"]
    D --> E["🎬 Remotion render<br/>1080×1920 animated reel"]
    E --> F["🌐 Published to<br/>GitHub Pages"]
    F --> G["📸 Instagram<br/>@dailywisdomgita"]
    F --> H["📘 Facebook<br/>Gita Daily Wisdom"]
    E --> I["▶️ YouTube Shorts<br/>same reel, native upload"]
```

Python runs the pipeline — choosing the script, generating the voices, mixing music, writing the caption, and posting. Remotion (React + TypeScript) does one job: turning the dialogue, characters, and audio into the animated video. The characters, backgrounds, and scripts are reusable assets, so each day's reel is assembled fresh without any manual work.

## Tech stack

| Layer | Technology | Role |
| --- | --- | --- |
| Scheduling | Cloudflare Worker cron | Fires the daily run at 6:00 AM IST, on time |
| Automation | GitHub Actions | Runs the whole pipeline end to end |
| Pipeline | Python | Script selection, voice generation, audio mix, captions, posting |
| Voices | Edge TTS (Hindi) + FFmpeg | Two character voices, temple echo, music ducking, loudness |
| Video | Remotion · React · TypeScript | Animated 1080×1920 reel — bubbles, motion, scenes |
| Hosting | GitHub Pages | Serves the rendered reel for the platforms to fetch |
| Publishing | Instagram Graph API · Facebook Graph API · YouTube Data API v3 | Native upload to all three platforms |

## Verse & theme coverage

Scripts are organised in weekly themes, so the wisdom builds day over day:

| Month | Themes |
| --- | --- |
| **January 2027** | Anxiety · Karma · Anger · Grief · Focus |
| **February 2027** | Relationships · Money & contentment · Discipline · Self-doubt |
| **March 2027** | Fear & death · Devotion · Senses & phone addiction · Equanimity · New beginnings |

90 dialogues, 90 distinct verses across the Gita's 18 chapters — each one paired with a problem from modern life: interviews, overthinking, comparison, anger at work, money stress, scrolling at 2 AM.

## Repo structure

```
gita-reels/
├── .github/workflows/
│   └── daily_reel.yml        # the daily pipeline
├── data/
│   ├── dialogue_2027_01.json # January scripts
│   ├── dialogue_2027_02.json # February scripts
│   ├── dialogue_2027_03.json # March scripts
│   └── SCHEMA.md             # dialogue format & rules
├── remotion/
│   ├── src/                  # reel composition (React + TypeScript)
│   └── public/               # characters, backgrounds, fonts
├── scripts/
│   ├── make_dialogue_reel.py # voices, audio mix, render props
│   ├── make_caption_v2.py    # SEO caption builder
│   ├── post_to_instagram.py  # native Instagram publishing
│   ├── post_to_facebook.py   # native Facebook Page publishing
│   └── post_to_youtube.py    # native YouTube Shorts publishing
├── docs/
│   ├── preview.jpg           # a frame from a reel
│   └── PRIVACY.md            # privacy policy & terms
└── INSTALL.md                # setup & operations
```

## Roadmap

- 📚 **April–June 2027 script bank** — the next 90 dialogues, same format, new themes
- 📊 **Insights loop** — weekly look at saves, sends, and watch time to sharpen hooks
- 🎨 **More scenarios & expressions** — new settings for new kinds of questions
- 🪔 **Festival specials** — Janmashtami, Gita Jayanti, and other days that deserve their own reel

---

<div align="center">

> कर्मण्येवाधिकारस्ते मा फलेषु कदाचन।
>
> *Your right is to the action alone, never to its fruits.*
> — Bhagavad Gita 2.47

**राधे राधे 🙏**

Follow the daily verse: [@dailywisdomgita](https://www.instagram.com/dailywisdomgita)

[Privacy Policy & Terms](docs/PRIVACY.md)

</div>
