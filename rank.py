import re

TOP_N = 5


def _words(text):
    return set(re.findall(r"[a-z0-9]+", (text or "").lower()))


def _score(item):
    found = _words(item["title"]) | _words(item.get("text"))
    return len(_words(item["topic"]) & found)


def rank(items):
    """Return the top 5 items of each topic: best score first, newest first on a tie."""
    ordered = sorted(
        items,
        key=lambda i: (_score(i), i.get("published") or ""),
        reverse=True,
    )
    by_topic = {}
    for item in ordered:
        group = by_topic.setdefault(item["topic"], [])
        if len(group) < TOP_N:
            group.append(item)
    return [item for group in by_topic.values() for item in group]