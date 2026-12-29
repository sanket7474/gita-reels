# Gita Reel — Remotion project

Flat-vector Arjun–Krishna dialogue reel (cloud speech bubble default).
Krishna bigger, Arjun bowing, full-body characters, halo speaker
indicator, soft clouds/particles/rays, dawn→golden sky shift.

## Local preview

```bash
npm ci
npm run studio          # visual editor, default props = sample dialogue
```

## Render (what automation does)

```bash
# Python first: writes ../output/remotion-props.json + today-audio.m4a
python ../scripts/make_dialogue_reel.py
npx remotion render GitaReel ../output/reel.mp4 --props=../output/remotion-props.json
```

Props: `{variant:"bubble", scenario, arjunExpression, audio,
scenes:[{speaker, chunks, durationSec}]}`. Final scene auto-swaps
Arjun to relieved. Scenarios/expressions are wired in
`src/scenarios.ts`; assets in `public/assets/`, fonts in
`public/fonts/`. No AI at render time — deterministic React.
