// Data-driven scenarios: every background + Arjun expression used by
// data/dialogue_YYYY_MM.json is wired here. Assets were generated ONCE
// and live in public/assets/ — the daily pipeline is script-only, no AI.
// Add a scenario = drop a bg into public/assets/ + one entry below.

export type Expression =
  | 'worried'
  | 'questioning'
  | 'sad'
  | 'angry'
  | 'relieved'
  | 'teaching';

export interface CharacterAsset {
  src: string;
  aspect: number; // width / height of the cutout
}

export interface Scenario {
  id: string;
  background: string;
  skyTint: [string, string]; // dawn -> golden overlay colours
  characters: {
    arjun: Partial<Record<Expression, CharacterAsset>>;
    krishna: Partial<Record<Expression, CharacterAsset>>;
  };
}

// Same character set in every scenario; only the background changes.
const CHARACTERS: Scenario['characters'] = {
  arjun: {
    worried: {src: 'assets/arjun_bowing_worried.png', aspect: 409 / 1200},
    questioning: {src: 'assets/arjun_questioning.png', aspect: 620 / 1200},
    sad: {src: 'assets/arjun_sad.png', aspect: 455 / 1200},
    angry: {src: 'assets/arjun_angry.png', aspect: 591 / 1200},
    relieved: {src: 'assets/arjun_bowing_relieved.png', aspect: 424 / 1200},
  },
  krishna: {
    teaching: {src: 'assets/krishna_full.png', aspect: 509 / 1200},
  },
};

const scenario = (
  id: string,
  background: string,
  skyTint: [string, string],
): Scenario => ({id, background, skyTint, characters: CHARACTERS});

export const SCENARIOS: Record<string, Scenario> = {
  kurukshetra: scenario('kurukshetra', 'assets/bg-kurukshetra.webp', [
    'rgba(90,120,200,0.10)',
    'rgba(255,170,60,0.16)',
  ]),
  yamuna: scenario('yamuna', 'assets/bg-yamuna.webp', [
    'rgba(120,90,200,0.12)',
    'rgba(255,140,80,0.16)',
  ]),
  vrindavan: scenario('vrindavan', 'assets/bg-vrindavan.webp', [
    'rgba(90,160,120,0.08)',
    'rgba(255,190,80,0.14)',
  ]),
  temple: scenario('temple', 'assets/bg-temple.webp', [
    'rgba(200,140,60,0.10)',
    'rgba(255,170,60,0.18)',
  ]),
  night: scenario('night', 'assets/bg-night.webp', [
    'rgba(30,40,110,0.14)',
    'rgba(90,110,220,0.10)',
  ]),
};
