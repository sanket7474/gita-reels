import React from 'react';
import {
  AbsoluteFill,
  Audio,
  Img,
  interpolate,
  spring,
  staticFile,
  useCurrentFrame,
  useVideoConfig,
} from 'remotion';
import {SCENARIOS, CharacterAsset, Expression} from './scenarios';

export interface Scene {
  speaker: 'arjun' | 'krishna';
  chunks: string[];
  durationSec: number;
  arjunExpression?: Expression;
}

export type Variant = 'pill' | 'bubble' | 'scroll' | 'karaoke';

export interface GitaReelProps {
  scenario: string;
  audio: string;
  scenes: Scene[];
  variant?: Variant;
  // Opening Arjun expression from dialogue data; final scene auto-swaps
  // to 'relieved'. Per-scene arjunExpression still overrides.
  arjunExpression?: Expression;
}

export const DEFAULT_PROPS: GitaReelProps = {
  scenario: 'kurukshetra',
  audio: 'assets/sample-audio.m4a',
  variant: 'bubble',
  arjunExpression: 'worried',
  scenes: [
    {
      speaker: 'arjun',
      durationSec: 5.12,
      arjunExpression: 'worried',
      chunks: ['केशव, काम का फल सोच-सोचकर', 'मैं थक गया हूँ।', 'मन शांत ही नहीं होता।'],
    },
    {
      speaker: 'krishna',
      durationSec: 3.62,
      arjunExpression: 'worried',
      chunks: ['मयि सर्वाणि कर्माणि संन्यस्य।', 'अध्याय 3 · श्लोक 30'],
    },
    {
      speaker: 'krishna',
      durationSec: 7.56,
      arjunExpression: 'worried',
      chunks: ['पार्थ, हर काम मुझे अर्पण करके करो।', 'फल की चिंता छोड़ दो,', 'वही काम पूजा बन जाएगा।'],
    },
    {
      speaker: 'krishna',
      durationSec: 9.12,
      arjunExpression: 'relieved',
      chunks: [
        'आज एक काम बिना चिंता के करके देखो।',
        'उस दोस्त को भेजो जो overthinking में फंसा है।',
        'राधे राधे',
      ],
    },
  ],
};

const FONT = "'Noto Sans Devanagari', 'Noto Sans', sans-serif";

// Deterministic pseudo-random for particles/clouds (no Math.random at render).
const seeded = (i: number) => {
  const x = Math.sin(i * 127.1 + 311.7) * 43758.5453;
  return x - Math.floor(x);
};


const BASELINE = 1630; // feet ground line (y from top)
const Character: React.FC<{
  asset: CharacterAsset;
  side: 'left' | 'right';
  speaking: boolean;
  frame: number;
  fps: number;
  t: number;
}> = ({asset, side, speaking, frame, fps, t}) => {
  // Krishna clearly bigger; Arjun smaller, bowing. Hierarchy holds even
  // when Arjun speaks (speaker scale is only +-1.5%).
  const height = side === 'right' ? 1120 : 880;
  const width = height * asset.aspect;
  const centerX = side === 'left' ? 275 : 800;
  const intro = spring({frame, fps, config: {damping: 16, stiffness: 70, mass: 0.9}});
  const slideX = interpolate(intro, [0, 1], [side === 'left' ? -380 : 380, 0]);
  const bob = Math.sin(t * 2.1 + (side === 'left' ? 0 : 1.6)) * 4;
  const breathe = 1 + Math.sin(t * 1.7 + (side === 'left' ? 0 : 2)) * 0.006;
  const targetScale = speaking ? 1.015 : 0.99;
  const scale = targetScale * breathe;
  return (
    <div
      style={{
        position: 'absolute',
        bottom: 1920 - BASELINE,
        left: centerX - width / 2,
        width,
        height,
        transform: `translateX(${slideX}px) translateY(${bob}px) scale(${scale})`,
        transformOrigin: '50% 100%',
        filter: speaking ? 'none' : 'brightness(0.78) saturate(0.85)',
        transition: 'filter 0.4s',
      }}
    >
      {/* Soft golden halo behind the speaker (no fake lip overlay) */}
      <div
        style={{
          position: 'absolute',
          left: '50%',
          top: '38%',
          width: width * 1.25,
          height: width * 1.25,
          transform: 'translate(-50%, -50%)',
          borderRadius: '50%',
          background:
            'radial-gradient(circle, rgba(255,205,100,0.55) 0%, rgba(255,180,70,0.22) 45%, rgba(255,180,70,0) 70%)',
          opacity: speaking ? 0.85 + Math.sin(t * 2.4) * 0.15 : 0,
          filter: 'blur(10px)',
        }}
      />
      <Img src={staticFile(asset.src)} style={{width, height, position: 'relative'}} />
    </div>
  );
};

const Clouds: React.FC<{t: number}> = ({t}) => (
  <>
    {[0, 1, 2, 3, 4].map((i) => {
      const speed = 9 + seeded(i) * 14;
      const x = ((seeded(i + 10) * 1400 + speed * t) % 1500) - 260;
      const y = 60 + seeded(i + 20) * 330;
      const w = 300 + seeded(i + 30) * 260;
      return (
        <div
          key={i}
          style={{
            position: 'absolute',
            left: x,
            top: y,
            width: w,
            height: w * 0.3,
            borderRadius: '50%',
            background: 'rgba(255,255,255,0.5)',
            filter: 'blur(28px)',
            opacity: 0.55,
          }}
        />
      );
    })}
  </>
);

const Particles: React.FC<{t: number}> = ({t}) => (
  <>
    {Array.from({length: 55}).map((_, i) => {
      const x = seeded(i + 40) * 1080 + Math.sin(t * 0.8 + i) * 22;
      const y = 1920 - ((seeded(i + 90) * 1920 + t * (14 + seeded(i) * 26)) % 1920);
      const r = 2.5 + seeded(i + 140) * 4.5;
      const a = 0.35 + 0.4 * Math.abs(Math.sin(t * 2 + i * 1.7));
      return (
        <div
          key={i}
          style={{
            position: 'absolute',
            left: x,
            top: y,
            width: r * 2,
            height: r * 2,
            borderRadius: '50%',
            background: `rgba(255,220,140,${a})`,
            filter: 'blur(1.5px)',
          }}
        />
      );
    })}
  </>
);

// Ground: soft shadow ellipses under feet + subtle grass tufts at baseline.
// No rail/foreground covering legs — full legs and feet stay visible.
const Ground: React.FC = () => (
  <svg width={1080} height={1920} viewBox="0 0 1080 1920"
    style={{position: 'absolute', inset: 0}}>
    <ellipse cx={275} cy={BASELINE + 16} rx={190} ry={30} fill="rgba(20,30,10,0.20)" />
    <ellipse cx={800} cy={BASELINE + 18} rx={250} ry={36} fill="rgba(20,30,10,0.22)" />
  </svg>
);

interface CaptionProps {
  speaker: 'arjun' | 'krishna';
  text: string;
  pop: number; // 0..1 spring
  chunkProgress: number; // 0..1 within chunk (karaoke)
  isLastChunk: boolean;
}

const speakerName = (s: 'arjun' | 'krishna') => (s === 'arjun' ? 'अर्जुन' : 'श्रीकृष्ण');

const PillCaption: React.FC<CaptionProps> = ({text, pop}) => (
  <div style={{position: 'absolute', bottom: 96, left: 0, right: 0, display: 'flex', justifyContent: 'center'}}>
    <div style={{
      maxWidth: 950, padding: '24px 46px', borderRadius: 44,
      background: 'rgba(16,18,52,0.90)', border: '4px solid #ffc85a',
      color: '#fff4d6', fontSize: 58, fontWeight: 700, textAlign: 'center', lineHeight: 1.25,
      opacity: pop,
      transform: `translateY(${interpolate(pop, [0, 1], [34, 0])}px) scale(${interpolate(pop, [0, 1], [0.94, 1])})`,
    }}>{text}</div>
  </div>
);

// Comic speech bubble: ONE continuous SVG cloud outline (scalloped
// perimeter generated as a single path) with the tail integrated into
// the same path — no separate puffs, no outline intersections.
// Arjun head ~ (330,880) bubble upper-left; Krishna head ~ (800,640)
// bubble upper-right. Faces stay uncovered.
const cloudBubblePath = (isArjun: boolean): string => {
  const cx = 340, cy = 172, rx = 308, ry = 148;
  const tip = isArjun ? {x: 298, y: 458} : {x: 382, y: 402};
  const tailHalf = 0.20; // radians either side of straight-down
  type Pt = {x: number; y: number};
  const pts: Pt[] = [];
  const N = 96;
  for (let i = 0; i < N; i++) {
    const th = -Math.PI / 2 + (i / N) * Math.PI * 2;
    // distance from bottom direction (pi/2), normalised to -pi..pi
    let d = th - Math.PI / 2;
    while (d > Math.PI) d -= Math.PI * 2;
    while (d < -Math.PI) d += Math.PI * 2;
    if (Math.abs(d) < tailHalf) continue; // gap where tail attaches
    const bump = 1 + 0.042 * Math.sin(th * 9 + 0.6);
    pts.push({x: cx + rx * Math.cos(th) * bump, y: cy + ry * Math.sin(th) * bump});
  }
  // Smooth closed path through points (quadratic via midpoints),
  // with straight lines out to the tail tip at the bottom gap.
  const mid = (a: Pt, b: Pt): Pt => ({x: (a.x + b.x) / 2, y: (a.y + b.y) / 2});
  // find index where traversal crosses the bottom (largest y jump region):
  // pts are ordered clockwise from top, so bottom gap is between the
  // point just before angle pi/2-tailHalf and just after pi/2+tailHalf.
  let gapIdx = 0;
  for (let i = 0; i < pts.length; i++) {
    const a = pts[i], b = pts[(i + 1) % pts.length];
    if (a.x > cx && b.x < cx && a.y > cy && b.y > cy) { gapIdx = i; break; }
  }
  const ordered = [...pts.slice(gapIdx + 1), ...pts.slice(0, gapIdx + 1)];
  // ordered[0] is just past the tail (bottom-left), ordered[last] just
  // before it (bottom-right). Start at midpoint of tail-left edge.
  let d = `M ${ordered[0].x.toFixed(1)} ${ordered[0].y.toFixed(1)}`;
  for (let i = 1; i < ordered.length; i++) {
    const p = ordered[i];
    const m = mid(p, ordered[(i + 1) % ordered.length]);
    if (i === ordered.length - 1) {
      d += ` Q ${p.x.toFixed(1)} ${p.y.toFixed(1)} ${p.x.toFixed(1)} ${p.y.toFixed(1)}`;
    } else {
      d += ` Q ${p.x.toFixed(1)} ${p.y.toFixed(1)} ${m.x.toFixed(1)} ${m.y.toFixed(1)}`;
    }
  }
  const last = ordered[ordered.length - 1];
  d += ` L ${tip.x} ${tip.y} L ${ordered[0].x.toFixed(1)} ${ordered[0].y.toFixed(1)} Z`;
  void last;
  return d;
};

const BubbleCaption: React.FC<CaptionProps> = ({speaker, text, pop}) => {
  const isArjun = speaker === 'arjun';
  return (
    <div style={{
      position: 'absolute', top: isArjun ? 130 : 96,
      left: isArjun ? 20 : undefined, right: isArjun ? undefined : 20,
      width: 680, height: 470,
      transform: `scale(${interpolate(pop, [0, 1], [0.55, 1])}) rotate(${isArjun ? -1.2 : 1.2}deg)`,
      transformOrigin: isArjun ? '44% 97%' : '56% 90%',
      opacity: pop,
    }}>
      <svg width={680} height={470} viewBox="0 0 680 470"
        style={{position: 'absolute', inset: 0, overflow: 'visible',
          filter: 'drop-shadow(0 16px 28px rgba(0,0,0,0.30))'}}>
        <path d={cloudBubblePath(isArjun)} fill="#fffaf0"
          stroke="#3a2c1c" strokeWidth={5} strokeLinejoin="round" />
      </svg>
      <div style={{
        position: 'absolute', left: 78, right: 78, top: 46, height: 252,
        display: 'flex', flexDirection: 'column', justifyContent: 'center',
        textAlign: 'center',
      }}>
        <div style={{fontSize: 34, fontWeight: 700, letterSpacing: 2,
          color: isArjun ? '#d2691e' : '#1d4e9e', marginBottom: 8}}>
          {speakerName(speaker)}
        </div>
        <div style={{fontSize: 54, fontWeight: 700, color: '#2b1d10', lineHeight: 1.28}}>{text}</div>
      </div>
    </div>
  );
};

// Divine parchment scroll banner with rolled ends.
const ScrollCaption: React.FC<CaptionProps> = ({speaker, text, pop}) => (
  <div style={{
    position: 'absolute', bottom: 34, left: 54, right: 54,
    opacity: pop,
    transform: `translateY(${interpolate(pop, [0, 1], [40, 0])}px) scaleX(${interpolate(pop, [0, 1], [0.82, 1])})`,
  }}>
    <div style={{
      position: 'relative',
      background: 'linear-gradient(180deg,#fdf3d8 0%,#f7e3ae 55%,#eed49a 100%)',
      border: '4px solid #b8860b', borderRadius: 18,
      padding: '18px 92px 22px', textAlign: 'center',
      boxShadow: '0 20px 44px rgba(0,0,0,0.42), inset 0 0 60px rgba(184,134,11,0.25)',
    }}>
      {/* rolled ends */}
      {(['left', 'right'] as const).map((side) => (
        <div key={side} style={{
          position: 'absolute', top: -16, bottom: -16, [side]: -8, width: 52,
          borderRadius: 26,
          background: 'linear-gradient(90deg,#8a5a10,#e8c468 35%,#fff0c0 52%,#c99a34 78%,#7a4e0c)',
          border: '3px solid #8a5a10',
          boxShadow: '0 10px 24px rgba(0,0,0,0.35)',
        }} />
      ))}
      <div style={{fontSize: 36, fontWeight: 700, color: '#9a6a08', letterSpacing: 3}}>
        ॐ &nbsp;{speakerName(speaker)}&nbsp; ॐ
      </div>
      <div style={{fontSize: 52, fontWeight: 700, color: '#4a2c07', lineHeight: 1.28, marginTop: 6}}>
        {text}
      </div>
    </div>
  </div>
);

// Modern reels karaoke: words light up gold one by one.
const KaraokeCaption: React.FC<CaptionProps> = ({speaker, text, pop, chunkProgress}) => {
  const words = text.split(' ');
  const active = Math.min(words.length - 1, Math.floor(chunkProgress * words.length));
  const tagColor = speaker === 'arjun' ? '#ff8c2e' : '#2e7bff';
  return (
    <div style={{position: 'absolute', bottom: 82, left: 40, right: 40, textAlign: 'center'}}>
      <div style={{
        display: 'inline-block', padding: '8px 30px', borderRadius: 999,
        background: tagColor, color: '#fff', fontSize: 38, fontWeight: 700,
        marginBottom: 22, boxShadow: '0 8px 22px rgba(0,0,0,0.4)',
        transform: `scale(${interpolate(pop, [0, 1], [0.7, 1])})`, opacity: pop,
      }}>{speakerName(speaker)}</div>
      <div style={{
        fontSize: 66, fontWeight: 800, lineHeight: 1.3,
        textShadow: '0 4px 0 rgba(0,0,0,0.55), 0 10px 30px rgba(0,0,0,0.6)',
      }}>
        {words.map((w, i) => {
          const isActive = i === active;
          const spoken = i < active;
          return (
            <span key={i} style={{
              display: 'inline-block', margin: '0 9px',
              color: isActive ? '#ffd23e' : spoken ? '#ffffff' : 'rgba(255,255,255,0.55)',
              transform: isActive ? 'scale(1.14) translateY(-4px)' : 'scale(1)',
              background: isActive ? 'rgba(20,16,60,0.65)' : 'transparent',
              borderRadius: 16, padding: '0 10px',
            }}>{w}</span>
          );
        })}
      </div>
    </div>
  );
};

export const GitaReel: React.FC<GitaReelProps> = ({scenario, audio, scenes, variant = 'bubble', arjunExpression = 'worried'}) => {
  const frame = useCurrentFrame();
  const {fps, durationInFrames} = useVideoConfig();
  const t = frame / fps;
  const sc = SCENARIOS[scenario] ?? SCENARIOS.kurukshetra;

  const starts: number[] = [];
  scenes.reduce((acc, s) => {
    starts.push(acc);
    return acc + s.durationSec;
  }, 0);
  let sceneIdx = scenes.length - 1;
  for (let i = 0; i < scenes.length; i++) {
    if (t < starts[i] + scenes[i].durationSec) {
      sceneIdx = i;
      break;
    }
  }
  const scene = scenes[sceneIdx];
  const local = t - starts[sceneIdx];
  const chunkIdx = Math.min(
    scene.chunks.length - 1,
    Math.floor((local / scene.durationSec) * scene.chunks.length),
  );
  const chunkStart = (chunkIdx * scene.durationSec) / scene.chunks.length;
  const chunkFrame = Math.max(0, Math.round((local - chunkStart) * fps));
  const chunkSpring = spring({
    frame: chunkFrame,
    fps,
    config: {damping: 15, stiffness: 160, mass: 0.7},
  });
  const tagSpring = spring({
    frame: Math.max(0, Math.round(local * fps)),
    fps,
    config: {damping: 13, stiffness: 150},
  });
  const bgPan = interpolate(t, [0, durationInFrames / fps], [0, -46], {
    extrapolateRight: 'clamp',
  });
  const skyMix = interpolate(t, [0, durationInFrames / fps], [0, 1]);
  const openingExpression =
    sceneIdx === scenes.length - 1 ? 'relieved' : arjunExpression;
  const arjunAsset =
    sc.characters.arjun[scene.arjunExpression ?? openingExpression] ??
    sc.characters.arjun.worried!;
  const krishnaAsset = sc.characters.krishna.teaching!;
  const isLastChunk =
    sceneIdx === scenes.length - 1 && chunkIdx === scene.chunks.length - 1;

  return (
    <AbsoluteFill style={{backgroundColor: '#1a2340', fontFamily: FONT, overflow: 'hidden'}}>
      <style>{`
        @font-face { font-family: 'Noto Sans Devanagari'; font-weight: 400;
          src: url(${staticFile('fonts/NotoSansDevanagari-Regular.ttf')}); }
        @font-face { font-family: 'Noto Sans Devanagari'; font-weight: 700;
          src: url(${staticFile('fonts/NotoSansDevanagari-Bold.ttf')}); }
        @font-face { font-family: 'Noto Sans'; font-weight: 400;
          src: url(${staticFile('fonts/NotoSans-Regular.ttf')}); }
        @font-face { font-family: 'Noto Sans'; font-weight: 700;
          src: url(${staticFile('fonts/NotoSans-Bold.ttf')}); }
      `}</style>
      <Audio src={staticFile(audio)} />
      {/* Background with slow parallax pan + dawn->golden sky tint */}
      <Img
        src={staticFile(sc.background)}
        style={{
          position: 'absolute',
          width: 1180,
          height: 2098,
          left: -50 + bgPan,
          top: -90,
          objectFit: 'cover',
        }}
      />
      <div
        style={{
          position: 'absolute',
          inset: 0,
          background: `linear-gradient(180deg, ${
            skyMix < 0.5 ? sc.skyTint[0] : sc.skyTint[1]
          }, rgba(0,0,0,0) 55%)`,
          opacity: 0.35 + skyMix * 0.65,
        }}
      />
      <Clouds t={t} />
      {/* Sun rays behind Krishna while he speaks */}
      {scene.speaker === 'krishna' && (
        <div
          style={{
            position: 'absolute',
            left: 800 - 330,
            top: 800 - 330,
            width: 660,
            height: 660,
            borderRadius: '50%',
            background:
              'repeating-conic-gradient(from 0deg, rgba(255,214,110,0.20) 0deg 7deg, rgba(255,214,110,0) 7deg 30deg)',
            transform: `rotate(${t * 9}deg)`,
            filter: 'blur(6px)',
            maskImage: 'radial-gradient(circle, black 0%, transparent 68%)',
            WebkitMaskImage: 'radial-gradient(circle, black 0%, transparent 68%)',
          }}
        />
      )}
      <Ground />
      <Character
        asset={arjunAsset}
        side="left"
        speaking={scene.speaker === 'arjun'}
        frame={frame}
        fps={fps}
        t={t}
      />
      <Character
        asset={krishnaAsset}
        side="right"
        speaking={scene.speaker === 'krishna'}
        frame={frame}
        fps={fps}
        t={t}
      />
      <Particles t={t} />
      {/* Name tag (pill variant only; others carry their own) */}
      {variant === 'pill' && (
      <div
        key={`tag-${sceneIdx}`}
        style={{
          position: 'absolute',
          top: scene.speaker === 'arjun' ? 618 : 378,
          left: scene.speaker === 'arjun' ? 150 : 668,
          padding: '14px 34px',
          borderRadius: 999,
          background: 'rgba(16,18,52,0.88)',
          border: '4px solid #ffc85a',
          color: '#ffe8af',
          fontSize: 46,
          fontWeight: 700,
          transform: `scale(${interpolate(tagSpring, [0, 1], [0.6, 1])})`,
          opacity: tagSpring,
        }}
      >
        {scene.speaker === 'arjun' ? 'अर्जुन' : 'श्रीकृष्ण'}
      </div>
      )}
      {variant === 'pill' && (
        <PillCaption speaker={scene.speaker} text={scene.chunks[chunkIdx]} pop={chunkSpring}
          chunkProgress={0} isLastChunk={isLastChunk} />
      )}
      {variant === 'bubble' && (
        <BubbleCaption key={`bub-${sceneIdx}-${chunkIdx}`} speaker={scene.speaker}
          text={scene.chunks[chunkIdx]} pop={chunkSpring} chunkProgress={0} isLastChunk={isLastChunk} />
      )}
      {variant === 'scroll' && (
        <ScrollCaption speaker={scene.speaker} text={scene.chunks[chunkIdx]} pop={chunkSpring}
          chunkProgress={0} isLastChunk={isLastChunk} />
      )}
      {variant === 'karaoke' && (
        <KaraokeCaption speaker={scene.speaker} text={scene.chunks[chunkIdx]} pop={chunkSpring}
          chunkProgress={Math.min(1, Math.max(0, (local - chunkStart) / (scene.durationSec / scene.chunks.length)))}
          isLastChunk={isLastChunk} />
      )}
      {isLastChunk && (
        <div
          style={{
            position: 'absolute',
            bottom: 34,
            left: 0,
            right: 0,
            textAlign: 'center',
            color: 'rgba(255,255,255,0.95)',
            fontSize: 40,
            fontWeight: 700,
            textShadow: '0 2px 10px rgba(0,0,0,0.6)',
          }}
        >
          @dailywisdomgita
        </div>
      )}
      {/* Progress bar */}
      <div
        style={{
          position: 'absolute',
          bottom: 0,
          left: 0,
          height: 12,
          width: `${(frame / durationInFrames) * 100}%`,
          background: '#ffc85a',
        }}
      />
    </AbsoluteFill>
  );
};
