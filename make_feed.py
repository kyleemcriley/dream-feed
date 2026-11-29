import hashlib, datetime, os, re
from zoneinfo import ZoneInfo
from urllib.parse import urljoin

import requests, feedparser
from bs4 import BeautifulSoup
from feedgen.feed import FeedGenerator

URL = "https://www.dream4u.ca"
OUT = "docs/feed.xml"
TZ = ZoneInfo("America/Toronto")
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36",
    "Accept-Language": "en-CA,en;q=0.9",
}

r = requests.get(URL, timeout=30, headers=HEADERS)
print("status:", r.status_code, "len:", len(r.text))
r.raise_for_status()
r.encoding = r.apparent_encoding
soup = BeautifulSoup(r.text, "html.parser")
for t in soup(["script", "style", "noscript"]):
    t.decompose()

title = soup.title.get_text(strip=True) if soup.title else URL
lines = [re.sub(r"\s+", " ", x).strip() for x in soup.get_text("\n").split("\n")]
lines = [x for x in lines if x]
digest = hashlib.sha256("\n".join(lines).encode()).hexdigest()[:12]
imgs = [urljoin(URL, i["src"]) for i in soup.find_all("img", src=True)]
today = datetime.datetime.now(TZ)
html = "<br>".join(lines) + "".join('<br><img src="%s">' % u for u in imgs[:20])

old = feedparser.parse(OUT).entries[:60] if os.path.exists(OUT) else []
last_hash = old[0].id.split("#")[-1] if old else None
changed = digest != last_hash

fg = FeedGenerator()
fg.id(URL)
fg.title(title)
fg.link(href=URL, rel="alternate")
fg.description("Daily snapshot of " + URL)
fg.language("zh")

for e in reversed(old):
    fe = fg.add_entry()
    fe.id(e.id)
    fe.title(e.get("title", "Snapshot"))
    fe.link(href=e.get("link", URL))
    fe.published(e.get("published", today.isoformat()))
    fe.content(e.content[0].value if e.get("content") else e.get("summary", ""), type="html")

if changed:
    fe = fg.add_entry()
    fe.id(URL + "#" + digest)
    fe.title("%s - %s" % (title, today.strftime("%Y-%m-%d")))
    fe.link(href=URL)
    fe.published(today)
    fe.content(html, type="html")
    print("new entry added", digest)
else:
    print("no change, skipped")

os.makedirs("docs", exist_ok=True)
fg.rss_file(OUT)
print("wrote", OUT)
