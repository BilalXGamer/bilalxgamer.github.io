import json,re,urllib.request,xml.etree.ElementTree as ET
from html import unescape
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
DB=ROOT/"games.json"
PSP="https://raw.githubusercontent.com/hrydgard/ppsspp-store/main/pub/index.json"
ITCH="https://itch.io/games/free/platform-android.xml"
def get(url):
 r=urllib.request.Request(url,headers={"User-Agent":"BILALXGAMER-AutoCatalog/1.0"})
 with urllib.request.urlopen(r,timeout=30) as f:return f.read()
def clean(v,n=500):return re.sub(r"\s+"," ",unescape(str(v or ""))).strip()[:n]
def psp_games():
 data=json.loads(get(PSP).decode())
 out=[]
 for e in data.get("entries",[]):
  if e.get("hidden") or e.get("license") not in ("freeware","publicdomain","opensource"):continue
  loc=e.get("en_US") or {}; name=clean(loc.get("name"),120)
  if not name:continue
  image=e.get("pic1-url") or e.get("icon-url") or ""
  if image.startswith("/"):image="https://store.ppsspp.org"+image
  page=clean(e.get("website-url"))
  if not page.startswith("https://"):page="https://www.ppsspp.org/"
  out.append({"id":"ppsspp-"+re.sub(r"[^a-z0-9]+","-",str(e.get("file") or name).lower()),"title":name,"category":"PSP","image":image,"cover":("https://store.ppsspp.org"+e.get("icon-url") if str(e.get("icon-url") or "").startswith("/") else e.get("icon-url") or image),"screenshots":[image] if image else [],"description":clean(loc.get("description"),350),"download":page,"source":"https://store.ppsspp.org/","emulator":"PPSSPP","updated":clean(e.get("last-updated") or e.get("version"))})
 return out
def android_games():
 root=ET.fromstring(get(ITCH));out=[]
 for x in root.findall(".//item"):
  name=clean(x.findtext("title"),120);link=clean(x.findtext("link"));desc=clean(x.findtext("description"),350)
  if not name or not link.startswith("https://"):continue
  image=""
  for node in x.iter():
   if node.tag.endswith(("thumbnail","content")) and node.attrib.get("url"):image=node.attrib["url"];break
  if not image:
   m=re.search(r"<img[^>]+src=['\"]([^'\"]+)",desc,re.I)
   if m:image=unescape(m.group(1))
  out.append({"id":"itch-android-"+re.sub(r"[^a-z0-9]+","-",name.lower()),"title":name,"category":"Android","image":image,"cover":image,"screenshots":[],"description":desc,"download":link,"source":"https://itch.io","emulator":"Android"})
 return out
def main():
 old=json.loads(DB.read_text(encoding="utf-8")) if DB.exists() else []
 keep=[g for g in old if g.get("category")=="PS2" and not str(g.get("title","")).startswith("Example ")]
 p,a=psp_games(),android_games();seen=set();result=[]
 for g in keep+p+a:
  k=(g.get("category"),clean(g.get("title")).lower())
  if k not in seen:seen.add(k);result.append(g)
 DB.write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
 print(f"Catalog updated: {len(p)} PSP homebrew, {len(a)} free Android, {len(keep)} saved PS2.")
if __name__=="__main__":main()
