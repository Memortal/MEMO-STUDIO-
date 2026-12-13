"""Deterministic, conservative sitemap maintenance; no external dependencies."""
from pathlib import Path
from html.parser import HTMLParser
from urllib.parse import quote
import xml.etree.ElementTree as ET
import subprocess
BASE="https://memortal.github.io/MEMO-STUDIO-/"
ROOT=Path(__file__).resolve().parent.parent
NS="http://www.sitemaps.org/schemas/sitemap/0.9"
class Meta(HTMLParser):
    def __init__(self):
        super().__init__(); self.canonical=[]; self.noindex=False
    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        if tag=="link" and "canonical" in (a.get("rel") or "").lower().split(): self.canonical.append(a.get("href"))
        if tag=="meta" and a.get("name","").lower() in ("robots","googlebot") and "noindex" in a.get("content","").lower(): self.noindex=True
def discover():
    urls=set()
    for name in subprocess.check_output(["git","ls-files","-z"],cwd=ROOT).decode().split("\0"):
        if not name.endswith(".html") or name.startswith((".", "growth-engine/")): continue
        p=ROOT/name
        if not p.is_file(): continue
        m=Meta(); m.feed(p.read_text(encoding="utf-8"))
        url=BASE+quote(name.removesuffix("index.html") if name.endswith("/index.html") or name=="index.html" else name,safe="/")
        if m.canonical==[url] and not m.noindex: urls.add(url)
    return urls
def main():
    p=ROOT/"sitemap.xml"; old=p.read_bytes()
    root=ET.fromstring(old)
    existing={e.text.strip() for e in root.findall("{"+NS+"}url/{"+NS+"}loc")}
    found=discover()
    # Never silently remove existing URLs; validator catches stale entries.
    if existing-found: raise SystemExit("Existing sitemap entries need review: "+str(existing-found))
    new=found-existing
    if not new: print("No justified sitemap change"); return
    ET.register_namespace("",NS)
    for url in sorted(new):
        ET.SubElement(ET.SubElement(root,"{"+NS+"}url"),"{"+NS+"}loc").text=url
    ET.indent(root,space="  ")
    try:
        p.write_bytes(ET.tostring(root,encoding="utf-8",xml_declaration=True)+b"\n")
        subprocess.run(["python3","growth-engine/validate.py"],cwd=ROOT,check=True)
    except BaseException:
        p.write_bytes(old); raise
    print("Added:",sorted(new))
if __name__=="__main__": main()
