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