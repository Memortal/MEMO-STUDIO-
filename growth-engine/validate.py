from pathlib import Path
from html.parser import HTMLParser
from urllib.parse import urljoin, urlsplit, unquote
import xml.etree.ElementTree as ET
import json
BASE="https://memortal.github.io/MEMO-STUDIO-/"
ROOT=Path(__file__).resolve().parent.parent
NS="{http://www.sitemaps.org/schemas/sitemap/0.9}"
class Page(HTMLParser):
    def __init__(self):
        super().__init__(); self.canon=[]; self.links=[]; self.title=False; self.desc=False; self.noindex=False
    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        if tag=="title": self.title=True
        if tag=="link" and "canonical" in (a.get("rel") or "").lower().split(): self.canon.append(a.get("href"))
        if tag=="meta":
            if a.get("name","").lower()=="description": self.desc=bool(a.get("content","").strip())
            if a.get("name","").lower() in ("robots","googlebot") and "noindex" in a.get("content","").lower(): self.noindex=True
        if tag in ("a","link","script","img"):
            v=a.get("href") or a.get("src")
            if v: self.links.append(v)
def local(url):
    path=unquote(urlsplit(url).path[len(urlsplit(BASE).path):])
    p=(ROOT/path).resolve()
    if not p.is_relative_to(ROOT): raise ValueError(url)
    return p/"index.html" if p.is_dir() else p
root=ET.parse(ROOT/"sitemap.xml").getroot()
assert root.tag==NS+"urlset"
urls=[x.text.strip() for x in root.findall(NS+"url/"+NS+"loc")]
assert urls and len(urls)==len(set(urls))
errors=[]
for url in urls:
    assert url.startswith(BASE)
    p=local(url)
    if not p.is_file(): errors.append("Missing "+url); continue
    page=Page(); page.feed(p.read_text(encoding="utf-8"))
    if page.canon!=[url] or not page.title or not page.desc or page.noindex: errors.append("Metadata "+url)
    for link in page.links:
        target=urljoin(url,link)
        if target.startswith(BASE) and not local(target).is_file(): errors.append("Broken "+url+" -> "+target)
print(json.dumps({"sitemap_entries":len(urls),"errors":errors},indent=2))
if errors: raise SystemExit(1)
