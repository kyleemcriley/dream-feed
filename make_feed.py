import hashlib
import datetime
import os
import re
from zoneinfo import ZoneInfo
from urllib.parse import urljoin

import requests
import feedparser
from bs4 import BeautifulSoup
from feedgen.feed import FeedGenerator

URL = "https://www.dream4u.ca"
OUT = "docs/feed.xml"
TZ = ZoneInfo("America/Toronto")
MAX_OLD = 60

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                  "(KHTML, like Gecko) Chrome/124.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml",
    "Accept-Language": "en-CA,en;q=0.9",
}

# 1. 抓取页面
r = requests.get(URL, timeout=30, headers=HEADERS)
print("status:", r.status_code, "len:", len(r.text))
r.raise_for_status()
r.encoding = r.apparent_encoding
soup = BeautifulSoup(r.text, "html.parser")

for t in soup(["script", "style", "noscript"]):
    t.decompose()

# 2. 提取文字和图片
title = soup.title.get_text(strip=True) if soup.title else URL
lines = [re.sub(r"\s+", " ", x).strip() for x in soup.get_text("\n").split("\n")]
lines = [x for x in lines if x]
body = "\n".join(lines)
digest = hashlib.sha256(body.encode()).hexdigest()[:12]

imgs = [urljoin(URL, i.get("src")) for i in soup.find_all("img") if i.get("src")]

today = datetime.datetime.now(TZ)
html = "<br>".join(lines) + "".join(f'<br><img src="{u}">' for u in imgs[:20])

# 3. 读取旧条目
old = []
if os.path.exists(OUT):
    old = feedparser.parse(OUT).entries[:MAX_OLD]

last_hash = old[0].id.split("#")[-1] if old else None

# 4. 生成 feed
fg = FeedGenerator()
fg.id(URL)
fg.title(title)
fg.link(href=URL, rel="alternate")
fg.description(f"Daily snapshot of {URL}")
fg.language("zh")

# feedgen 会把后加入的条目放在前面,所以先加旧条目,再加新条目
for e in reversed(old):
    fe = fg.add_entry()
    fe.id(e.id)
    fe.title(e.get("title", "Snapshot"))
    fe.link(href=e.get("link", URL))
    fe.published(e.get("published", today.isoformat()))
    content = e.content[0].value if e.get("content") else e.get("summary", "")
    fe.content(content, type="html")

if digest != last_hash:
