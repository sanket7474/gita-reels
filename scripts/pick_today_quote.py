"""Pick today's quote, with a safe fallback when no exact date exists.

The dataset currently covers 10 Jan - 31 Dec 2026. Without a fallback
the workflow would crash on 1 Jan 2027 (and on any missing date).
Fallback: cycle through every available quote by day-of-year, so the
daily reel keeps posting until a new year's dataset is added.

Set QUOTE_DATE=YYYY-MM-DD to pick a specific date (testing/backfill).
"""

import json
import os
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
OUTPUT = ROOT / "output"
OUTPUT.mkdir(exist_ok=True)

# GitHub runners use UTC -> force IST so "today" matches India.
IST = timezone(timedelta(hours=5, minutes=30))


def target_date() -> date:
    override = os.getenv("QUOTE_DATE", "").strip()
    if override:
        return date.fromisoformat(override)
    return datetime.now(IST).date()


def load_month(year: int, month: int) -> list:
    path = DATA / f"krishna_quotes_{year}_{month:02d}.json"
    if not path.exists():
        return []
    return json.loads(path.read_text(encoding="utf-8"))


def load_all_quotes() -> list:
    quotes = []
    for path in sorted(DATA.glob("krishna_quotes_*.json")):
        quotes.extend(json.loads(path.read_text(encoding="utf-8")))
    # Stable order, de-duplicated by verse reference + Sanskrit text.
    seen = set()
    unique = []
    for quote in quotes:
        key = (str(quote.get("reference", "")).strip(),
               str(quote.get("sanskrit", "")).strip())
        if key not in seen:
            seen.add(key)
            unique.append(quote)
    return unique


def pick_quote(day: date) -> tuple[dict, bool]:
    """Return (quote, used_fallback)."""
    today_str = day.isoformat()
    for quote in load_month(day.year, day.month):
        if str(quote.get("date", "")).strip() == today_str:
            return quote, False

    all_quotes = load_all_quotes()
    if not all_quotes:
        raise FileNotFoundError(f"No quote data files found in {DATA}")
    index = day.timetuple().tm_yday % len(all_quotes)
    return all_quotes[index], True


def main() -> None:
    day = target_date()
    quote, used_fallback = pick_quote(day)

    # Keep the original dataset date for reference, but record which
    # day this reel is actually for (caption seeding / duplicate guard).
    output_quote = dict(quote)
    output_quote["for_date"] = day.isoformat()
    output_quote["fallback"] = used_fallback

    out_file = OUTPUT / "today_quote.json"
    out_file.write_text(
        json.dumps(output_quote, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    print(f"✅ Picked quote for {day.isoformat()} (IST)")
    if used_fallback:
        print(
            "⚠️ No exact quote for this date in the dataset; "
            f"using fallback quote dated {quote.get('date')}. "
            "Add a new year's data file to stop cycling old quotes."
        )
    print("Topic:", quote.get("topic"))
    print("Reference:", quote.get("reference"))
    print("Saved to:", out_file)


if __name__ == "__main__":
    main()
