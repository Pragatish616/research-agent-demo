# Daily Research Digest: Master Plan

Every morning: collect articles, remove repeats, pick the best, summarise, send to Telegram.

## Decisions (change them here if you both agree)
- Python, GitHub Actions for the schedule, Gemini API for summaries, Telegram for delivery
- Sources: arXiv, Hacker News, RSS feeds
- Look back 72 hours. A 24 hour window can come up empty, especially around weekends. `seen.json` stops repeats.

## Who does what
| | Member A | Member B |
|---|---|---|
| Job | Get the data | Make and send the brief |
| Branch | `dheeraj` *(template: `member-a`)* | `pragatish` *(template: `member-b`)* |
| Files | `config.yaml`, `collect.py`, `dedupe.py`, `seen.json` | `rank.py`, `summarize.py`, `send.py`, `.github/workflows/digest.yml` |

Edit only your own files. This avoids merge conflicts. If your branches have other names, use those.

## Shared setup (do this together first, on `main`)
- [x] 1. Add `requirements.txt`:
```text
requests
feedparser
pyyaml
```
- [x] 2. Add `.gitignore`:
```text
.env
__pycache__/
items.json
```
- [x] 3. Add `sample_items.json` with 5 entries in the handoff format below.
- [x] 4. Commit and push to `main`, then bring it into both branches:
*(Added on `dheeraj` after PR #1 and PR #2 merged; open a PR to `main`, then merge `main` into `pragatish`.)*
```bash
git checkout dheeraj
git merge main
git push
```
Repeat for `pragatish`:
```bash
git checkout pragatish
git merge main
git push
```

## The handoff (do not change without telling each other)
`items.json` is a list like this:
```json
[
  {
    "topic": "inference latency",
    "title": "Example title",
    "url": "https://example.com/a",
    "source": "arXiv",
    "published": "2026-12-22T06:00:00Z",
    "text": "Abstract or first paragraphs. May be empty."
  }
]
```

## Functions each side provides
| File | Function | Does |
|---|---|---|
| `dedupe.py` (A) | `get_items()` | Collects, removes repeats, returns the list |
| `dedupe.py` (A) | `mark_seen(items)` | Saves the links of sent items to `seen.json` |
| `rank.py` (B) | `rank(items)` | Returns the top 5 per topic |
| `summarize.py` (B) | `summarize(items)` | Returns the message text |
| `send.py` (B) | `send(text)` | Sends to Telegram, raises an error if it fails |

## Joining the parts: `main.py` (write together)
```python
from dedupe import get_items, mark_seen
from rank import rank
from summarize import summarize
from send import send

items = rank(get_items())

if len(items) == 0:
    send("Nothing new today.")
else:
    send(summarize(items))
    mark_seen(items)
```
Links are marked as seen only after sending works, so a failed run loses nothing.

## Schedule
| Date | Goal |
|---|---|
| Dec 23 | Shared setup |
| Dec 24 to 26 | Each builds their part |
| Dec 27 | Merge both branches into `main`, add `main.py` |
| Dec 28 | Add secrets, run the workflow by hand |
| Dec 29 | Fix problems, write README |

## Merging
Open a pull request from your branch into `main`. The other person reads it and merges it.

## Finished when
- [ ] The brief arrives on two mornings in a row
- [ ] No article repeats
- [ ] Every item has a working link
- [ ] No keys or tokens are in the code
