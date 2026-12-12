#!/usr/bin/env python3
"""Free, read-only technical audit of the published MEMO Studio site."""
import json, datetime, urllib.request, urllib.parse, xml.etree.ElementTree as ET
from html.parser import HTMLParser
BASE = "https://memortal.github.io/MEMO-STUDIO-/"
class Page(HTMLParser):
    def __init__(self):
        super().__init__(); self.canonical=[]; self.links=[]; self.noindex=False; self.title=False; self.description=False
    def handle_starttag(self, tag, attrs):
        a=dict(attrs)
        if tag=="title": self.title=True
        if tag=="link" and "canonical" in a.get("rel","").lower().split(): self.canonical.append(a.get("href",""))
        if tag=="a" and a.get("href"): self.links.append(a["href"])
        if tag=="meta":
            if a.get("name","").lower()=="description" and a.get("content","").strip(): self.description=True
            if a.get("name","").lower() in ("robots","googlebot") and "noindex" in a.get("content","").lower(): self.noindex=True
def fetch(url):
    with urllib.request.urlopen(urllib.request.Request(url,headers={"User-Agent":"MEMO-Studio-Technical-Audit/1.0"}),timeout=15) as r:
        return r.geturl(),r.headers,r.read(2000000)
def audit():
    out={"timestamp":datetime.datetime.now(datetime.timezone.utc).isoformat(),"site":BASE,"pages":[],"errors":[],"sitemap_valid":False}
    try:
        final,headers,body=fetch(BASE+"sitemap.xml")
        root=ET.fromstring(body); ns="{http://www.sitemaps.org/schemas/sitemap/0.9}"
        urls=[x.text.strip() for x in root.findall(ns+"url/"+ns+"loc") if x.text]
        if root.tag!=ns+"urlset" or not urls or len(urls)!=len(set(urls)) or any(not u.startswith(BASE) for u in urls): raise ValueError("Unexpected sitemap scope or structure")
        out["sitemap_valid"]=True
    except Exception as e:
        out["errors"].append(str(e)); return out
    for url in urls:
        try:
            final,h,b=fetch(url); p=Page(); p.feed(b.decode("utf-8",errors="replace"))
            row={"url":url,"final_url":final,"html":h.get_content_type()=="text/html","canonical":p.canonical,"noindex":p.noindex or "noindex" in h.get("X-Robots-Tag","").lower(),"title":p.title,"description":p.description,"internal_links":sorted(set(urllib.parse.urldefrag(urllib.parse.urljoin(url,x))[0] for x in p.links if urllib.parse.urljoin(url,x).startswith(BASE)))}
            out["pages"].append(row)
        except Exception as e: out["errors"].append({"url":url,"error":str(e)})
    out["sitemap_entries"]=len(urls)
    out["accessible_canonical_html"]=sum(p["html"] and not p["noindex"] and p["canonical"]==[p["url"]] and p["final_url"]==p["url"] for p in out["pages"])
    out["coverage_note"]="Sitemap-listed pages only; not Google indexing or a full robots-aware crawl."
    return out
if __name__=="__main__":
    print(json.dumps(audit(),indent=2))
