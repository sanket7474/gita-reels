# Gita Dialogue Data — Schema

New data format for the flat-vector Arjun–Krishna speech-bubble reel.
Replaces the old quote JSON (long meanings don't fit speech bubbles).
One file per month: `data/dialogue_YYYY_MM.json`, a JSON array with one
entry per day. Scripts are pre-written and reviewed once; the daily
pipeline only reads them (no AI in the daily run).

## Entry fields

| Field | Type | Notes |
|---|---|---|
| `date` | string | `YYYY-MM-DD` (IST posting date), unique, sequential |
| `day` | int | Day of month, matches `date` |
| `theme` | string | Theme week, e.g. `anxiety`, `karma`, `anger`, `grief`, `focus` |
| `topic` | string | Short Hindi topic label |
| `chapter` / `verse` | int | Real Bhagavad Gita chapter/verse. No repeats within a month |
| `reference` | string | `अध्याय X · श्लोक Y` — spoken/shown in scene 2 |
| `sanskrit` | string | Genuine text of that verse (short half-verse OK). Never fabricated |
| `arjun_expression` | enum | Opening expression: `worried` \| `questioning` \| `sad` \| `angry` \| `relieved`. Renderer swaps Arjun to relieved in the final scene automatically |
| `scenario` | enum | Background: `kurukshetra` \| `yamuna` \| `vrindavan` \| `temple` \| `night`. Rotate for freshness |
| `scenes` | array(4) | Dialogue, see below |
| `caption_hook` | string | Instagram caption line 1 (SEO): `Bhagavad Gita Chapter X Verse Y meaning in Hindi` |
| `caption_body` | string | 2–3 line Hindi/English explanation + real-life example |
| `cta` | string | Same text as `scenes[3].chunks[1]`, reused in caption |

## Scenes (always exactly 4, in this order)

1. **Arjun hook** — relatable modern problem (job, overthinking, anger,
   comparison, fear, laziness, grief, money, relationships, phone/focus),
   simple Hindi/Hinglish, 2–3 chunks, ~5 s spoken.
2. **Krishna shloka** — chunks are exactly `[sanskrit, reference]`.
3. **Krishna meaning** — simple spoken Hindi, 2–3 chunks, may address
   Arjun as पार्थ/अर्जुन/कौन्तेय/धनञ्जय.
4. **Krishna application** — chunks are exactly
   `[one doable action today, send-to-friend CTA, "राधे राधे"]`.

## Chunk rules (speech-bubble fit)

- Every chunk **≤ 7 words** (validator enforces this).
- 2–3 chunks per scene; total spoken 41–50 words ≈ 22–27 s reel.
- One idea per chunk; chunks pop one by one in the bubble.
- Mixed Hindi/English is fine (Hinglish words like `result`, `phone`,
  `overthinking` render with Latin fallback font).

## How Python consumes it

1. Pick entry by today's IST date from `data/dialogue_YYYY_MM.json`
   (fallback: cycle by day-of-year if month file missing).
2. For each scene, join chunks with spaces → one edge-tts call per scene
   (Arjun: young Hindi voice; Krishna: deep Hindi voice, then ffmpeg
   pitch 0.95 + temple echo). Scene duration = clip duration + 0.4 s gap.
3. Mix voices over rotating background music (ducked), write mixed audio.
4. Build Remotion props JSON:
   `{variant:"bubble", scenario, arjunExpression, audio, scenes:[{speaker, durationSec, chunks}]}`.
5. `npx remotion render GitaReel out.mp4 --props=props.json`.
6. Caption = `caption_hook` + `caption_body` + `cta` + ≤5 hashtags;
   post via existing `post_to_instagram.py`.

## Adding a month

1. Copy the structure; write one entry per day, theme weeks first.
2. Real verses only — check chapter/verse and Sanskrit against a
   standard Gita text; no verse repeats within the month.
3. Keep chunk limits; run the validator (dates sequential, 4 scenes,
   speaker order, chunk ≤7 words, shloka/CTA consistency) before commit.
4. New `scenario`/`arjun_expression` values need matching assets in the
   Remotion project first (background image / character cutout + config
   entry in `scenarios.ts`).
