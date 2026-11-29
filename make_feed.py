import hashlib, datetime, os, re
import requests
from bs4 import BeautifulSoup
from feedgen.feed import FeedGenerator
from zoneinfo import ZoneInfo

URL = "https://www.dream4u.ca"
OUT = "docs/feed.xml"
TZ = ZoneInfo("America/Toronto")

r = requests.get(URL, timeout=30, headers={"User-Agent": "Mozilla/5.0 (personal RSS bot)"})
r.raise_for_status()
r.encoding = r.apparent_encoding
soup = BeautifulSoup(r.text, "html.parser")

for t in soup(["script", "style", "noscript"]):
    t.decompose()

title = soup.title.get_text(strip=True) if soup.title else URL
lines = [re.sub(r"\s+", " ", x).strip()
         for x in soup.get_text("\n").split("\n")]
lines = [x for x in lines if x]
body = "\n".join(lines)
digest = hashlib.sha256(body.encode()).hexdigest()[:12]

imgs = [i.get("src") for i in soup.find_all("img") if i.get("src")]
imgs = [requests.compat.urljoin(URL, s) for s in imgs]

today = datetime.datetime.now(TZ)
html = "<br>".join(lines) + "".join(f'<br><img src="{u}">' for u in imgs[:20])

fg = FeedGenerator()
fg.id(URL); fg.title(title); fg.link(href=URL, rel="alternate")
fg.description(f"Daily snapshot of {URL}"); fg.language("zh")

# 保留旧条目
old = []
if os.path.exists(OUT):
    import feedparser
    for e in feedparser.parse(OUT).entries[:60]:
        old.append(e)

last_hash = old[0].id.split("#")[-1] if old else None
if digest != last_hash:  # 想每天都出一条,去掉这个判断
    fe = fg.add_entry()
    fe.id(f"{URL}#{digest}")
    fe.title(f"{title} - {today:%Y-%m-%d}")
    fe.link(href=URL)
    fe.published(today)
    fe.content(html, type="html")

for e in old:
    fe = fg.add_entry()
    fe.id(e.id); fe.title(e.title); fe.link(href=e.link)
    fe.published(e.published)
    fe.content(e.content[0].value, type="html")

os.makedirs("docs", exist_ok=True)
fg.rss_file(OUT)