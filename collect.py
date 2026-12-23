from __future__ import annotations

import html
import re
import time
from calendar import timegm
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any
from urllib.parse import quote_plus

import feedparser
import requests
import yaml

CONFIG_PATH = Path(__file__).parent / "config.yaml"
ARXIV_WAIT_SECONDS = 3.0
REQUEST_TIMEOUT = 15
_last_arxiv_request = 0.0


def _load_config() -> dict[str, Any]:
    with CONFIG_PATH.open("r", encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


def _clean_text(raw: str | None) -> str:
    if not raw:
        return ""
    unescaped = html.unescape(raw)
    without_tags = re.sub(r"<[^>]+>", " ", unescaped)
    cleaned = re.sub(r"\s+", " ", without_tags).strip()
    cleaned = re.sub(
        r"(?:Article URL:\s*\S+\s+)?Comments URL:\s*\S+\s+Points:\s*\d+\s+#\s*Comments:\s*\d+",
        "",
        cleaned,
    )
    return re.sub(r"\s+", " ", cleaned).strip()


def _format_utc(dt: datetime) -> str:
    return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _parse_datetime(value: Any) -> datetime | None:
    if isinstance(value, time.struct_time):
        return datetime.fromtimestamp(timegm(value), tz=timezone.utc)
    if not isinstance(value, str) or not value.strip():
        return None
    text = value.strip()
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    try:
        dt = datetime.fromisoformat(text)
    except ValueError:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def _all_words_match(text: str, topic: str) -> bool:
    text_lower = text.lower()
    words = topic.lower().split()
    return bool(words) and all(
        re.search(rf"\b{re.escape(word)}s?\b", text_lower) for word in words
    )


def _match_topic(title: str, topics: list[str]) -> str | None:
    title_lower = title.lower()
    for topic in topics:
        if topic.lower() in title_lower:
            return topic
    for topic in topics:
        if _all_words_match(title_lower, topic):
            return topic
    return None


def _rss_source_name(feed_url: str, feed_title: str | None) -> str:
    if "hnrss.org" in feed_url.lower() or "hacker news" in (feed_title or "").lower():
        return "Hacker News RSS"
    return "RSS"


def _parse_feed_url(url: str) -> feedparser.FeedParserDict:
    response = requests.get(
        url,
        headers={"User-Agent": "research-agent-demo/1.0"},
        timeout=REQUEST_TIMEOUT,
    )
    response.raise_for_status()
    return feedparser.parse(response.content)


def from_arxiv(topic: str) -> list[dict[str, str]]:
    """Fetch recent arXiv entries matching a topic, waiting 3s between calls."""
    global _last_arxiv_request
    elapsed = time.monotonic() - _last_arxiv_request
    if _last_arxiv_request > 0 and elapsed < ARXIV_WAIT_SECONDS:
        time.sleep(ARXIV_WAIT_SECONDS - elapsed)

    query = quote_plus(f'"{topic}"')
    url = (
        f"https://export.arxiv.org/api/query"
        f"?search_query=all:{query}"
        f"&sortBy=submittedDate&sortOrder=descending&max_results=20"
    )
    try:
        feed = _parse_feed_url(url)
    finally:
        _last_arxiv_request = time.monotonic()

    items: list[dict[str, str]] = []
    for entry in feed.entries:
        published_dt = _parse_datetime(
            entry.get("published_parsed") or entry.get("published")
        )
        if published_dt is None:
            continue
        title = _clean_text(entry.get("title"))
        link = (entry.get("link") or "").strip()
        if not title or not link:
            continue
        items.append(
            {
                "topic": topic,
                "title": title,
                "url": link,
                "source": "arXiv",
                "published": _format_utc(published_dt),
                "text": _clean_text(entry.get("summary")),
            }
        )
    return items


def from_hackernews(topic: str) -> list[dict[str, str]]:
    """Fetch recent Hacker News stories matching a topic via Algolia API."""
    url = "https://hn.algolia.com/api/v1/search_by_date"
    response = requests.get(
        url,
        params={"query": topic, "tags": "story"},
        timeout=REQUEST_TIMEOUT,
    )
    response.raise_for_status()
    data = response.json()

    items: list[dict[str, str]] = []
    for hit in data.get("hits", []):
        published_dt = _parse_datetime(hit.get("created_at"))
        if published_dt is None:
            continue
        title = _clean_text(hit.get("title"))
        link = (hit.get("url") or "").strip()
        if not link and hit.get("objectID"):
            link = f"https://news.ycombinator.com/item?id={hit['objectID']}"
        if not title or not link:
            continue
        text = _clean_text(hit.get("story_text"))
        if not _all_words_match(f"{title} {text}", topic):
            continue
        items.append(
            {
                "topic": topic,
                "title": title,
                "url": link,
                "source": "Hacker News",
                "published": _format_utc(published_dt),
                "text": text,
            }
        )
    return items


def from_rss(feed_url: str) -> list[dict[str, str]]:
    """Fetch RSS entries and assign the matching topic from config.yaml."""
    topics: list[str] = _load_config().get("topics", [])
    feed = _parse_feed_url(feed_url)
    if getattr(feed, "bozo", False) and not feed.entries:
        raise ValueError(f"Failed to parse RSS feed: {feed_url}")
    source_name = _rss_source_name(feed_url, _clean_text(feed.feed.get("title")))

    items: list[dict[str, str]] = []
    for entry in feed.entries:
        title = _clean_text(entry.get("title"))
        link = (entry.get("link") or "").strip()
        if not title or not link:
            continue
        topic = _match_topic(title, topics)
        if topic is None:
            continue
        published_dt = _parse_datetime(
            entry.get("published_parsed")
            or entry.get("updated_parsed")
            or entry.get("published")
            or entry.get("updated")
        )
        if published_dt is None:
            continue
        items.append(
            {
                "topic": topic,
                "title": title,
                "url": link,
                "source": source_name,
                "published": _format_utc(published_dt),
                "text": _clean_text(entry.get("summary") or entry.get("description")),
            }
        )
    return items


def collect() -> list[dict[str, str]]:
    """Collect items from all configured sources within the last `hours`."""
    config = _load_config()
    hours = float(config.get("hours", 72))
    topics: list[str] = config.get("topics", [])
    feeds: list[str] = config.get("feeds", [])
    cutoff = datetime.now(timezone.utc) - timedelta(hours=hours)

    raw_items: list[dict[str, str]] = []

    for topic in topics:
        try:
            raw_items.extend(from_arxiv(topic))
        except Exception as exc:
            print(f"[arXiv] Failed for topic {topic!r}: {exc}")

        try:
            raw_items.extend(from_hackernews(topic))
        except Exception as exc:
            print(f"[Hacker News] Failed for topic {topic!r}: {exc}")

    for feed_url in feeds:
        try:
            raw_items.extend(from_rss(feed_url))
        except Exception as exc:
            print(f"[RSS] Failed for feed {feed_url!r}: {exc}")

    recent_items: list[dict[str, str]] = []
    for item in raw_items:
        published_dt = _parse_datetime(item.get("published"))
        if published_dt is not None and published_dt >= cutoff:
            recent_items.append(item)

    return recent_items
