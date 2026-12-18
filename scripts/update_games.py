import json,re,urllib.request,xml.etree.ElementTree as ET
from html import unescape
from html.parser import HTMLParser
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
DB=ROOT/"games.json"
PSP="https://raw.githubusercontent.com/hrydgard/ppsspp-store/main/pub/index.json"
ITCH="https://itch.io/games/free/platform-android.xml"

ROMSPEDIA="https://www.romspedia.com/roms/playstation-portable"
class RomspediaParser(HTMLParser):
 def __init__(self):
  super().__init__();self.anchor=None;self.items=[]
 def handle_starttag(self,tag,attrs):
  a=dict(attrs)
  if tag=="a" and a.get("href"):self.anchor={"url":a["href"],"text":"","image":"","alt":""}
  elif tag=="img" and self.anchor is not None:
   self.anchor["image"]=a.get("src") or a.get("data-src") or a.get("data-lazy-src") or ""
   self.anchor["alt"]=a.get("alt") or a.get("title") or ""
  elif tag=="source" and self.anchor is not None and not self.anchor.get("image"):
   self.anchor["image"]=a.get("src") or a.get("data-src") or ""
 def handle_data(self,data):
  if self.anchor is not None:self.anchor["text"]+=data
 def handle_endtag(self,tag):
  if tag=="a" and self.anchor is not None:
   item=self.anchor;self.anchor=None;url=item.get("url","")
   if "/roms/playstation-portable/" in url and "/page/" not in url and "/download" not in url:
    if url.startswith("/"):url="https://www.romspedia.com"+url
    title=clean(item.get("text") or item.get("alt"),140);image=item.get("image","")
    if title and image:
     if image.startswith("//"):image="https:"+image
     elif image.startswith("/"):image="https://www.romspedia.com"+image
     self.items.append({"title":title,"url":url,"image":image})
def romspedia_games():
 out=[];seen=set()
 for page in range(1,17):
  url=ROMSPEDIA if page==1 else ROMSPEDIA+"/page/"+str(page)
  try:
   parser=RomspediaParser();parser.feed(get(url).decode("utf-8","replace"))
   for item in parser.items:
    key=item["url"].lower()
    if key in seen:continue
    seen.add(key);slug=re.sub(r"[^a-z0-9]+","-",item["title"].lower()).strip("-")
    out.append({"id":"romspedia-"+slug,"title":item["title"],"category":"PSP","image":item["image"],"cover":item["image"],"screenshots":[],"description":"Explore this PlayStation Portable game on BILALXGAMER. View the original game details for release information and available specifications.","download":item["url"],"downloadLabel":"VIEW GAME DETAILS","source":item["url"],"emulator":"PPSSPP","format":"See original game details","catalogSource":"Romspedia"})
  except Exception as e:print("Romspedia page",page,"skipped:",e)
 return out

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
def curated_games():
 return [
  {"id":"psp-opensupaplex","title":"OpenSupaplex PSP","category":"PSP","image":"https://raw.githubusercontent.com/Speedy-away/whatsite/86d5e810db6b7f9240cf434f17c76514bb70b77e/assets/images/psp-more/opensupaplex.png","cover":"https://raw.githubusercontent.com/Speedy-away/whatsite/86d5e810db6b7f9240cf434f17c76514bb70b77e/assets/images/psp-more/opensupaplex.png","screenshots":[],"description":"Controller-friendly PSP homebrew recreation of the classic Supaplex puzzle game. Keep the included game data with the executable.","download":"https://raw.githubusercontent.com/Speedy-away/whatsite/86d5e810db6b7f9240cf434f17c76514bb70b77e/downloads/psp-more/opensupaplex/v7.2.2/OpenSupaplex-psp.zip","downloadLabel":"DOWNLOAD PSP PACKAGE","source":"https://whatwhatboy.com/console/psp/games.html","emulator":"PPSSPP (homebrew-enabled PSP format)","genre":"Puzzle","developer":"sergiou87","version":"7.2.2","fileSize":"4.80 MiB ZIP","format":"ZIP / EBOOT.PBP"},
  {"id":"psp-ccleste","title":"Ccleste (Celeste Classic PSP)","category":"PSP","image":"https://raw.githubusercontent.com/Speedy-away/whatsite/86d5e810db6b7f9240cf434f17c76514bb70b77e/assets/images/merged-categories/optimized/asset-849a4b5f1d2707d5-960.jpg","cover":"https://raw.githubusercontent.com/Speedy-away/whatsite/86d5e810db6b7f9240cf434f17c76514bb70b77e/assets/images/merged-categories/optimized/asset-849a4b5f1d2707d5-960.jpg","screenshots":[],"description":"Native C port of Celeste Classic packaged for PSP. Extract the archive and copy the folder containing EBOOT.PBP and its resources into PSP/GAME.","download":"https://raw.githubusercontent.com/Speedy-away/whatsite/86d5e810db6b7f9240cf434f17c76514bb70b77e/downloads/psp-more/ccleste/v1.0.4/ccleste_psp-v1.0.4.tar.gz","downloadLabel":"DOWNLOAD PSP PACKAGE","source":"https://whatwhatboy.com/console/psp/games.html","emulator":"PPSSPP (homebrew-enabled PSP format)","genre":"Platformer","developer":"Celeste Classic authors; PSP port by fjtrujy","version":"1.0.4","fileSize":"2.54 MiB TAR.GZ","format":"TAR.GZ / EBOOT.PBP"},
  {"id":"psp-nazi-zombies-portable","title":"Nazi Zombies: Portable","category":"PSP","image":"https://raw.githubusercontent.com/Speedy-away/whatsite/86d5e810db6b7f9240cf434f17c76514bb70b77e/assets/images/psp-more/nzportable.png","cover":"https://raw.githubusercontent.com/Speedy-away/whatsite/86d5e810db6b7f9240cf434f17c76514bb70b77e/assets/images/psp-more/nzportable.png","screenshots":[],"description":"Quake-derived standalone zombie survival homebrew for PSP. Extract the ZIP into PSP/GAME and preserve the included maps and data files.","download":"https://github.com/nzp-team/nzportable/releases/download/nightly/nzportable-psp.zip","downloadLabel":"DOWNLOAD PSP PACKAGE","source":"https://whatwhatboy.com/console/psp/games.html","emulator":"PPSSPP (homebrew-enabled PSP format)","genre":"Action / Survival","developer":"NZ:P team","version":"2.0.0-indev nightly snapshot","fileSize":"61.69 MiB ZIP (archived build)","format":"ZIP / EBOOT.PBP"},
  {"id":"psp-wagic","title":"Wagic, the Homebrew","category":"PSP","image":"https://raw.githubusercontent.com/Speedy-away/whatsite/86d5e810db6b7f9240cf434f17c76514bb70b77e/assets/images/merged-categories/optimized/asset-4e78e7c2eee59f52-960-v2.png","cover":"https://raw.githubusercontent.com/Speedy-away/whatsite/86d5e810db6b7f9240cf434f17c76514bb70b77e/assets/images/merged-categories/optimized/asset-4e78e7c2eee59f52-960-v2.png","screenshots":[],"description":"A customizable collectible card game engine with computer opponents. The PSP package includes the WTH/Res game resources; keep the WTH folder intact.","download":"https://github.com/WagicProject/wagic/releases/download/wagic-v0.25.5/WagicPSP-0255.zip","downloadLabel":"DOWNLOAD PSP PACKAGE","source":"https://whatwhatboy.com/console/psp/games.html","emulator":"PPSSPP (homebrew-enabled PSP format)","genre":"Card / Strategy","developer":"WagicProject contributors","version":"0.25.5","fileSize":"27.61 MiB ZIP","format":"ZIP / EBOOT.PBP"},
  {"id":"psp-crosscraft-classic","title":"CrossCraft Classic","category":"PSP","image":"https://raw.githubusercontent.com/Speedy-away/whatsite/86d5e810db6b7f9240cf434f17c76514bb70b77e/assets/images/merged-categories/optimized/asset-4a254e3ad60b9d52-960.jpg","cover":"https://raw.githubusercontent.com/Speedy-away/whatsite/86d5e810db6b7f9240cf434f17c76514bb70b77e/assets/images/merged-categories/optimized/asset-4a254e3ad60b9d52-960.jpg","screenshots":["https://dlhb.gamebrew.org/psphomebrew/crosscraftpsp3.png","https://dlhb.gamebrew.org/psphomebrew/crosscraftpsp4.png"],"description":"An independent implementation of Minecraft Classic creative building for PSP. Extract all included files into PSP/GAME/CrossCraft and preserve default.zip.","download":"https://github.com/CrossCraft/CrossCraft-Classic/releases/download/v1.3/CrossCraft-PSP.zip","downloadLabel":"DOWNLOAD PSP PACKAGE","source":"https://whatwhatboy.com/console/psp/games.html","emulator":"PPSSPP (homebrew-enabled PSP format)","genre":"Sandbox / Simulation","developer":"Cross Craft Team","version":"1.3","fileSize":"11.31 MiB ZIP","format":"ZIP / EBOOT.PBP","language":"English","release":"2022","postIntro":"Build a small block world wherever you take your PSP. CrossCraft Classic brings a recreation of Minecraft Classic v0.30 to the handheld, with a focus on creative building, saved worlds and multiplayer. It is an independent project and is not affiliated with Mojang or Microsoft.","features":["Explore procedurally generated classic-style worlds","Place and break blocks to shape your own builds","Save your worlds and return to your creations","Join supported multiplayer servers","Use customizable controls and the options menu"],"howToPlay":"Start by creating or opening a world. Move around the landscape, collect a view of the area, then place or break blocks to build your own structures. Save your world before leaving the game.","installSteps":["Download the CrossCraft PSP ZIP package from the official project release","Extract the ZIP file using ZArchiver","Keep the extracted game folder and its EBOOT.PBP together","Copy the folder into PSP/GAME on your device","Open PPSSPP and launch CrossCraft from the Games list"]},
  {"id":"psp-glitchy-psp","title":"Glitchy PSP","category":"PSP","image":"https://img.itch.zone/aW1nLzEwMzE4NTg2LnBuZw==/original/q7SMpR.png","cover":"https://img.itch.zone/aW1nLzEwMzE4NTg2LnBuZw==/original/q7SMpR.png","screenshots":["https://dlhb.gamebrew.org/psphomebrew/glitchypsp3.png","https://dlhb.gamebrew.org/psphomebrew/glitchypsp4.png","https://dlhb.gamebrew.org/psphomebrew/glitchypsp5.png","https://dlhb.gamebrew.org/psphomebrew/glitchypsp6.png","https://dlhb.gamebrew.org/psphomebrew/glitchypsp7.png","https://dlhb.gamebrew.org/psphomebrew/glitchypsp8.png"],"description":"A 2D PSP homebrew platform game. Help Glitchy escape an unfinished project, use glitch and debug powers, explore levels and overcome enemies.","download":"https://luigi2498.itch.io/glitchy-psp","downloadLabel":"DOWNLOAD ISO / CSO","source":"https://www.gamebrew.org/wiki/Glitchy_PSP","emulator":"PPSSPP","genre":"Platformer / Adventure","developer":"Andres Aguilar (luigi2498)","version":"0.10","fileSize":"CSO 10 MB / ISO 127 MB","release":"2022","format":"ISO / CSO"},
  {"id":"ps2-super-mario-war","title":"Super Mario War (PS2 Homebrew)","category":"PS2","image":"https://cdn.thegamesdb.net/images/original/boxart/front/40138-1.png","cover":"https://cdn.thegamesdb.net/images/original/boxart/front/40138-1.png","screenshots":["https://cdn.thegamesdb.net/images/medium/screenshot/40138-1.jpg","https://images.igdb.com/igdb/image/upload/t_1080p_2x/sc83k2.webp"],"description":"A fan-made multiplayer platform battle game ported to PS2. Stomp opponents to score points, play against CPU players and enjoy several game modes. The PS2 release is listed as a ready-to-run ISO homebrew build.","download":"https://www.psx-place.com/resources/super-mario-war.429/","downloadLabel":"GET PS2 ISO","source":"https://www.psx-place.com/resources/super-mario-war.429/","emulator":"AetherSX2 / PCSX2 / OPL","genre":"Action / Party","developer":"PS2 port by evilo; uploaded by kozarovv","version":"1.10r6 ISO","fileSize":"See source page","release":"2006 PS2 port","format":"ISO"}
 ]
def main():
 old=json.loads(DB.read_text(encoding="utf-8")) if DB.exists() else []
 keep=[g for g in old if (g.get("category")=="PS2" or (g.get("category")=="PSP" and not str(g.get("id","")).startswith("romspedia-"))) and not str(g.get("title","")).startswith("Example ")]
 p,a=psp_games(),android_games();p.extend(curated_games());rp=romspedia_games()
 existing={(g.get("category"),clean(g.get("title")).lower()) for g in keep+p}
 added=0
 for g in rp:
  k=(g.get("category"),clean(g.get("title")).lower())
  if k not in existing:keep.append(g);existing.add(k);added+=1
 seen=set();result=[]
 for g in keep+p+a:
  k=(g.get("category"),clean(g.get("title")).lower())
  if k not in seen:seen.add(k);result.append(g)
 DB.write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
 print(f"Catalog updated: {len(p)} PPSSPP/homebrew PSP, {added} new Romspedia PSP entries, {len(a)} free Android, existing catalog entries preserved.")
if __name__=="__main__":main()
