# Member A: Get the Data

Branch: `dheeraj` *(template: `member-a`)*. Read [MASTER_PLAN.md](./MASTER_PLAN.md) first.

Your files: `config.yaml`, `collect.py`, `dedupe.py`, `seen.json`

## Setup
```bash
git checkout dheeraj
pip install -r requirements.txt
```

## Tasks in order

### 0. Prerequisite: Shared setup on `main`
- [x] Add `requirements.txt` (`requests`, `feedparser`, `pyyaml`)
- [x] Add `.gitignore` (`.env`, `__pycache__/`, `items.json`)
- [x] Add `sample_items.json` with 5 entries in the handoff format
- [x] Commit & push to `dheeraj` (ready to PR into `main`, then Member B merges `main` into `pragatish`)
- [x] Install `requests`, `feedparser`, `pyyaml` (run `pip install -r requirements.txt` once shared setup is merged from `main`)

### 1. `config.yaml`
- [x] Create `config.yaml`:
```yaml
hours: 72
topics:
  - inference latency
  - LLM serving
feeds:
  - https://hnrss.org/newest?q=LLM
```

### 2. `collect.py`
Write one function per source. Each returns a list in the handoff format.
- [x] `from_arxiv(topic)`: read with `feedparser`
  `https://export.arxiv.org/api/query?search_query=all:%22inference+latency%22&sortBy=submittedDate&sortOrder=descending&max_results=20`
  Wait 3 seconds between arXiv requests.
- [x] `from_hackernews(topic)`: read with `requests`
  `https://hn.algolia.com/api/v1/search_by_date?query=inference&tags=story`
  Text is often missing, so use an empty string.
- [x] `from_rss(feed_url)`: read with `feedparser`. Set the topic by checking which topic words appear in the title. Skip the entry if none do.
- [x] `collect()`: call all three and join the lists. Use `try` and `except` so one broken source does not stop the run.
- [x] Keep only items newer than `hours`.

Replace the example search words with the topic from the config.

### 3. `dedupe.py`
- [x] Start `seen.json` as `[]`
- [x] `get_items()`: call `collect()`, drop links already in `seen.json`, drop repeated links or titles, write `items.json`, return the list
- [x] `mark_seen(items)`: add their links to `seen.json`

### 4. Test
- [x] Add a few lines at the bottom of `dedupe.py` that run `get_items()` and print the count
- [x] Run:
```bash
python dedupe.py
```

## Done when
- [x] `items.json` has real items with every field
- [x] A wrong feed address does not crash the run
- [x] After `mark_seen`, those items do not come back
