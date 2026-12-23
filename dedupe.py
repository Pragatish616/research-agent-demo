from __future__ import annotations

import json
from pathlib import Path

from collect import collect

BASE_DIR = Path(__file__).parent
SEEN_PATH = BASE_DIR / "seen.json"
ITEMS_PATH = BASE_DIR / "items.json"


def _load_seen() -> list[str]:
    if not SEEN_PATH.exists():
        return []
    raw = SEEN_PATH.read_text(encoding="utf-8").strip()
    if not raw:
        return []
    data = json.loads(raw)
    return [str(link) for link in data if link]


def get_items() -> list[dict[str, str]]:
    """Collect items, remove seen/duplicate links and titles, write items.json."""
    seen_links = set(_load_seen())
    seen_titles: set[str] = set()
    unique_items: list[dict[str, str]] = []

    for item in collect():
        url = (item.get("url") or "").strip()
        title_key = (item.get("title") or "").strip().lower()
        if not url or not title_key:
            continue
        if url in seen_links or title_key in seen_titles:
            continue
        seen_links.add(url)
        seen_titles.add(title_key)
        unique_items.append(item)

    ITEMS_PATH.write_text(
        json.dumps(unique_items, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    return unique_items


def mark_seen(items: list[dict[str, str]]) -> None:
    """Append the links of sent items to seen.json."""
    existing = _load_seen()
    existing_set = set(existing)
    for item in items:
        url = (item.get("url") or "").strip()
        if url and url not in existing_set:
            existing.append(url)
            existing_set.add(url)

    SEEN_PATH.write_text(
        json.dumps(existing, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )


if __name__ == "__main__":
    items = get_items()
    print(f"Collected {len(items)} new items.")
