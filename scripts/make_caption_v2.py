"""Instagram caption for the dialogue reel, from output/today_dialogue.json.

Format: SEO hook line, Hindi explanation, send CTA, Day N series line,
Reference line (post_to_instagram.py's duplicate guard reads it), and
at most 5 hashtags (Instagram cap since Dec 2025).
Writes output/caption.txt.
"""

import json
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SERIES_START = date(2027, 1, 1)  # Day 1 of the dialogue series

HASHTAGS = ["#BhagavadGita", "#Krishna", "#GitaWisdom",
            "#HindiQuotes", "#DailyWisdom"]


def build_caption(entry: dict) -> str:
    for_date = date.fromisoformat(entry.get("for_date", entry["date"]))
    day_n = max((for_date - SERIES_START).days + 1, 1)
    lines = [
        f"🕉️ {entry['caption_hook']}",
        "",
        f"{entry['sanskrit']}",
        f"— {entry['reference']}",
        "",
        entry["caption_body"],
        "",
        f"📩 {entry['cta']}",
        "राधे राधे 🙏",
        "",
        f"Day {day_n} · Gita Daily Wisdom",
        f"Reference: Bhagavad Gita {entry['chapter']}.{entry['verse']}",
        "",
        " ".join(HASHTAGS[:5]),
    ]
    caption = "\n".join(lines)
    if len(caption) > 2200:  # Instagram caption limit
        caption = caption[:2197] + "..."
    return caption


def main() -> None:
    src = ROOT / "output" / "today_dialogue.json"
    if not src.exists():
        sys.exit("❌ output/today_dialogue.json missing — "
                 "run scripts/make_dialogue_reel.py first")
    entry = json.loads(src.read_text(encoding="utf-8"))
    caption = build_caption(entry)
    (ROOT / "output" / "caption.txt").write_text(caption, encoding="utf-8")
    print(caption)


if __name__ == "__main__":
    main()
