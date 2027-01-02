"""Build today's Gita dialogue reel inputs (script-only, no AI generation).

Reads a pre-written entry from data/dialogue_YYYY_MM.json, synthesises the
two voices: pre-generated clips in assets/voice/<date>/scene<i>.mp3 first
(Jan 2027, Arjun Daro, Krishna Riko, raw voice, no echo), then Gemini TTS,
then edge-tts fallback, mixes them over rotating background music with
ffmpeg, and writes Remotion props for the cloud speech-bubble render.

Daily pipeline honesty note: the ONLY external service is edge-tts
(Microsoft Edge online TTS, free, no API key) for voice synthesis.
Everything else — scripts, assets, animation, mixing, posting — is
deterministic code + files already in this repo. For a fully offline
voice, swap edge_tts_scene() for Piper (https://github.com/rhasspy/piper,
hi_IN voice models) — the rest of the pipeline is unchanged.

Outputs:
    remotion/public/assets/today-audio.m4a   mixed soundtrack
    output/remotion-props.json               props for `remotion render`
    output/today_dialogue.json               picked entry (+ fallback flag)

Usage:
    python scripts/make_dialogue_reel.py [--date YYYY-MM-DD] [--dry-run]
    DIALOGUE_DATE=2027-01-01 python scripts/make_dialogue_reel.py
    --dry-run: skip TTS/mixing, estimate durations from word count
               (for local testing where edge-tts is unreachable).
"""

import argparse
import asyncio
import base64
import urllib.request
import urllib.error
import json
import os
import subprocess
import sys
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
IST = timezone(timedelta(hours=5, minutes=30))
GAP_SEC = 0.4  # silence after each scene's voice clip

# edge-tts has one hi-IN male voice; differentiate by rate/pitch here and
# by ffmpeg processing for Krishna (pitch 0.95 + temple echo) in the mix.
VOICES = {
    "arjun": {"voice": "hi-IN-MadhurNeural", "rate": "+8%", "pitch": "+4Hz"},
    "krishna": {"voice": "hi-IN-MadhurNeural", "rate": "-12%", "pitch": "-6Hz"},
}

# Final voices picked by Sanket 1 Jan 2027 after sample rounds.
GEMINI_MODEL = os.getenv("GEMINI_TTS_MODEL", "gemini-3.8-flash-tts")
GEMINI_VOICES = {"arjun": "Daro", "krishna": "Riko"}
GEMINI_STYLE = {
    "arjun": ("Young Indian male, worried and relatable, natural Hindi/Hinglish, "
              "clear Devanagari pronunciation, no American accent, natural pace."),
    "krishna": ("Deep but soft gentle warm calm godlike male, loving, "
                "less authoritative, native Hindi and Sanskrit pronunciation, "
                "no American accent, medium natural pace between slow narration "
                "and brisk, brief comfortable pauses."),
}


def load_all_entries() -> list[dict]:
    entries: list[dict] = []
    for path in sorted((ROOT / "data").glob("dialogue_*.json")):
        entries.extend(json.loads(path.read_text(encoding="utf-8")))
    entries.sort(key=lambda e: e["date"])
    if not entries:
        sys.exit("❌ No data/dialogue_*.json files found")
    return entries


def pick_entry(target: date) -> tuple[dict, bool]:
    """Exact-date entry, else cycle all entries by day-of-year so the
    pipeline never crashes when a month file is missing (e.g. Apr 2027
    before its data is written). Returns (entry, used_fallback)."""
    entries = load_all_entries()
    for entry in entries:
        if entry["date"] == target.isoformat():
            return entry, False
    idx = (target.timetuple().tm_yday - 1) % len(entries)
    print(f"⚠️  No dialogue entry for {target}; cycling to "
          f"{entries[idx]['date']} (add data/dialogue_{target:%Y_%m}.json)")
    return entries[idx], True


async def edge_tts_scene(text: str, speaker: str, out: Path) -> None:
    import edge_tts  # imported lazily so --dry-run needs no install

    cfg = VOICES[speaker]
    communicate = edge_tts.Communicate(
        text, cfg["voice"], rate=cfg["rate"], pitch=cfg["pitch"])
    await communicate.save(str(out))


def gemini_tts_scene(text: str, speaker: str, out: Path) -> None:
    """Gemini TTS one scene. Raises on any failure; caller falls back."""
    key = os.getenv("GEMINI_API_KEY", "").strip()
    if not key:
        raise RuntimeError("GEMINI_API_KEY not set")
    voice = GEMINI_VOICES[speaker]
    url = ("https://generativelanguage.googleapis.com/v1beta/models/"
           f"{GEMINI_MODEL}:generateContent")
    # 3.8 schema: voiceConfig.voice; older prebuiltVoiceConfig as retry.
    for voice_cfg in ({"voice": voice},
                      {"prebuiltVoiceConfig": {"voiceName": voice}}):
        body = {
            "contents": [{"parts": [{
                "text": text,
                "speechMetadata": {"style": GEMINI_STYLE[speaker]},
            }]}],
            "generationConfig": {
                "responseModalities": ["AUDIO"],
                "speechConfig": {
                    "languageCode": "hi-IN",
                    "voiceConfig": voice_cfg,
                },
            },
        }
        req = urllib.request.Request(
            url, data=json.dumps(body).encode(),
            headers={"Content-Type": "application/json",
                     "x-goog-api-key": key}, method="POST")
        try:
            with urllib.request.urlopen(req, timeout=120) as r:
                data = json.loads(r.read())
            break
        except urllib.error.HTTPError as e:
            detail = e.read().decode(errors="ignore")[:300]
            if voice_cfg.get("voice") and e.code == 400:
                continue
            raise RuntimeError(f"Gemini TTS HTTP {e.code}: {detail}")
    parts = data["candidates"][0]["content"]["parts"]
    inline = next(p["inlineData"] for p in parts if "inlineData" in p)
    raw = base64.b64decode(inline["data"])
    mime = inline.get("mimeType", "")
    tmp = out.with_suffix(".gemini")
    tmp.write_bytes(raw)
    # Normalise whatever container/PCM Gemini returned to mp3 for mix.
    cmd = ["ffmpeg", "-y", "-v", "error"]
    if "L16" in mime or "pcm" in mime.lower():
        rate = "24000"
        for tok in mime.replace(";", " ").split():
            if tok.startswith("rate="):
                rate = tok.split("=", 1)[1]
        cmd += ["-f", "s16le", "-ar", rate, "-ac", "1"]
    cmd += ["-i", str(tmp), "-codec:a", "libmp3lame", "-b:a", "128k", str(out)]
    subprocess.run(cmd, check=True)
    tmp.unlink(missing_ok=True)


def pregen_clip(target: date, index: int) -> Path:
    """Pre-generated raw voice clip for a date/scene, if committed.

    January 2027 clips live at assets/voice/YYYY-MM-DD/scene<index>.mp3
    (index 0-based, matching entry["scenes"] order). Clips must be RAW
    voice with no echo/music: Krishna pitch/echo and music are applied
    later in mix_audio(), same as Gemini/edge-tts clips.
    """
    return ROOT / "assets" / "voice" / target.isoformat() / f"scene{index}.mp3"


def synth_scene(text: str, speaker: str, out: Path,
                target: date, index: int) -> None:
    pregen = pregen_clip(target, index)
    if pregen.exists() and pregen.stat().st_size > 0:
        # Normalise container/bitrate so mix sees same mp3 as TTS paths.
        subprocess.run(
            ["ffmpeg", "-y", "-v", "error", "-i", str(pregen),
             "-codec:a", "libmp3lame", "-b:a", "128k", str(out)],
            check=True)
        print(f"  🎙️ Pre-generated {pregen.relative_to(ROOT)} ({speaker})")
        return
    try:
        gemini_tts_scene(text, speaker, out)
        print(f"  🎙️ Gemini {GEMINI_VOICES[speaker]} ({speaker})")
    except Exception as e:  # never lose a day's post over TTS
        print(f"  ⚠️ Gemini TTS failed ({e}); edge-tts fallback")
        asyncio.run(edge_tts_scene(text, speaker, out))


def probe_duration(path: Path) -> float:
    out = subprocess.check_output(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "csv=p=0", str(path)], text=True)
    return float(out.strip())


def mix_audio(clips: list[Path], speakers: list[str], durations: list[float],
              target: date, out: Path) -> None:
    """Voices (Krishna: pitch 0.95 + warmth + temple echo) over rotating
    Music1-10.mp3, looped, volume 0.15, sidechain-ducked under voice."""
    total = sum(durations)
    starts = [sum(durations[:i]) for i in range(len(clips))]
    inputs: list[str] = []
    filt: list[str] = []
    for i, (clip, speaker) in enumerate(zip(clips, speakers)):
        inputs += ["-i", str(clip)]
        delay = int(starts[i] * 1000)
        if speaker == "krishna":
            filt.append(
                f"[{i}:a]rubberband=pitch=0.95,bass=g=4:f=120,"
                f"treble=g=-1:f=6000,aecho=0.8:0.55:90|160:0.22|0.12,"
                f"adelay={delay}|{delay}[a{i}]")
        else:
            filt.append(f"[{i}:a]adelay={delay}|{delay}[a{i}]")
    filt.append(
        "".join(f"[a{i}]" for i in range(len(clips)))
        + f"amix=inputs={len(clips)}:normalize=0,apad,atrim=0:{total:.3f},"
          "asplit=2[vo][sc]")

    music_n = (target.timetuple().tm_yday - 1) % 10 + 1
    music = ROOT / "assets" / "music" / f"Music{music_n}.mp3"
    if music.exists():
        print(f"🎵 Background music: assets/music/Music{music_n}.mp3")
        inputs += ["-stream_loop", "-1", "-i", str(music)]
        mi = len(clips)
        filt.append(
            f"[{mi}:a]atrim=0:{total:.3f},volume=0.15,afade=t=in:d=1.2,"
            f"afade=t=out:st={max(total - 1.8, 0):.3f}:d=1.8[mus]")
        filt.append("[mus][sc]sidechaincompress=threshold=0.02:ratio=8:"
                    "attack=60:release=500[ducked]")
        filt.append("[vo][ducked]amix=inputs=2:normalize=0,"
                    "loudnorm=I=-14:TP=-1[aout]")
    else:
        print(f"⚠️  {music} not found — rendering voice-only")
        filt.append("[vo]loudnorm=I=-14:TP=-1[aout]")

    subprocess.run(
        ["ffmpeg", "-y", "-v", "error", *inputs,
         "-filter_complex", ";".join(filt), "-map", "[aout]", str(out)],
        check=True)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--date", default=os.getenv("DIALOGUE_DATE", ""),
                        help="YYYY-MM-DD (default: today IST)")
    parser.add_argument("--dry-run", action="store_true",
                        help="skip TTS/mixing, estimate durations")
    args = parser.parse_args()

    target = (date.fromisoformat(args.date) if args.date
              else datetime.now(IST).date())
    entry, fallback = pick_entry(target)
    print(f"📖 {target} → Gita {entry['chapter']}.{entry['verse']} "
          f"({entry['topic']}, {entry['scenario']}, "
          f"Arjun {entry['arjun_expression']})")

    work = ROOT / "output" / "voice"
    work.mkdir(parents=True, exist_ok=True)
    (ROOT / "output").mkdir(exist_ok=True)

    clips, speakers, durations = [], [], []
    for i, scene in enumerate(entry["scenes"]):
        text = " ".join(scene["chunks"])
        speakers.append(scene["speaker"])
        clip = work / f"scene{i}.mp3"
        clips.append(clip)
        if args.dry_run:
            # ~2.2 Hindi words/sec + gap; only for local wiring tests.
            durations.append(round(len(text.split()) / 2.2 + GAP_SEC, 2))
        else:
            # pregen lookup by ENTRY date, so cycled fallback entries reuse their clips
            synth_scene(text, scene["speaker"], clip,
                        date.fromisoformat(entry["date"]), i)
            durations.append(round(probe_duration(clip) + GAP_SEC, 3))
        print(f"  scene {i} {scene['speaker']}: {durations[-1]:.2f}s")

    audio_rel = "assets/today-audio.m4a"
    if not args.dry_run:
        mix_audio(clips, speakers, durations, target,
                  ROOT / "remotion" / "public" / audio_rel)

    props = {
        "variant": "bubble",
        "scenario": entry["scenario"],
        "arjunExpression": entry["arjun_expression"],
        "audio": audio_rel,
        "scenes": [
            {"speaker": s["speaker"], "chunks": s["chunks"],
             "durationSec": durations[i]}
            for i, s in enumerate(entry["scenes"])
        ],
    }
    (ROOT / "output" / "remotion-props.json").write_text(
        json.dumps(props, ensure_ascii=False, indent=2), encoding="utf-8")
    (ROOT / "output" / "today_dialogue.json").write_text(
        json.dumps({**entry, "for_date": target.isoformat(),
                    "used_fallback": fallback}, ensure_ascii=False, indent=2),
        encoding="utf-8")
    print(f"✅ Props written ({sum(durations):.1f}s reel). Render with:\n"
          "   cd remotion && npx remotion render GitaReel "
          "../output/reel.mp4 --props=../output/remotion-props.json")


if __name__ == "__main__":
    main()
