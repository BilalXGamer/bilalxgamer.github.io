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
  super().__init__();self.urls=[];self.images=[];self.headings=[];self.in_h2=False;self.h2_text=""
 def handle_starttag(self,tag,attrs):
  a=dict(attrs)
  if tag=="a" and a.get("href"):
   u=a["href"]
   if u.startswith("/"):u="https://www.romspedia.com"+u
   if u.startswith("https://www.romspedia.com/roms/playstation-portable/") and not any(x in u for x in ("/page/","/download","/cheats")):
    self.urls.append(u.split("#")[0])
  if tag=="h2":self.in_h2=True;self.h2_text=""
  if tag in ("img","source"):
   for key in ("src","data-src","data-lazy-src","data-original","srcset","data-srcset"):
    value=a.get(key,"")
    if value:
     for part in value.split(","):
      u=part.strip().split(" ")[0]
      if u.startswith("//"):u="https:"+u
      if u.startswith("/") :u="https://www.romspedia.com"+u
      if "static.romspedia.com/webp/roms/" in u and not any(x in u for x in ("-340x483","-280x398","-200x284","/thumbs/")):
       self.images.append(u)
 def handle_data(self,data):
  if self.in_h2:self.h2_text+=data
 def handle_endtag(self,tag):
  if tag=="h2":
   title=clean(self.h2_text,140)
   if title:self.headings.append(title)
   self.in_h2=False
 def records(self):
  urls=list(dict.fromkeys(self.urls));images=list(dict.fromkeys(self.images))
  def tokens(value):
   words=re.findall(r"[a-z0-9]+",value.lower())
   return set(w for w in words if w not in {"psp","cover","rom","game","original","thumb","the","a","an","and","of","for","v1","v2","v3"})
  out=[];used=set()
  for i,url in enumerate(urls):
   slug=url.rstrip("/").split("/")[-1]
   title=re.sub(r"[-_]+"," ",slug)
   title=re.sub(r"\\b(game|rom|original)$","",title,flags=re.I).strip().title()
   if i<len(self.headings):
    candidate=self.headings[i]
    from difflib import SequenceMatcher
    if SequenceMatcher(None,re.sub(r"[^a-z0-9]","",candidate.lower()),re.sub(r"[^a-z0-9]","",slug.lower())).ratio()>=0.42:title=candidate
   game_tokens=tokens(slug)
   best="";best_score=0
   from difflib import SequenceMatcher
   for image in images:
    if image in used:continue
    stem=image.rsplit("/",1)[-1].rsplit(".",1)[0]
    image_tokens=tokens(stem)
    overlap=len(game_tokens & image_tokens)/max(1,len(game_tokens))
    fuzzy=SequenceMatcher(None," ".join(sorted(game_tokens))," ".join(sorted(image_tokens))).ratio()
    score=max(overlap,fuzzy*0.85)
    if score>best_score:best,best_score=image,score
   image=best if best_score>=0.48 else ""
   if image:used.add(image)
   if title and image:out.append({"title":title,"url":url,"image":image})
  return out


class DetailParser(HTMLParser):
 def __init__(self):
  super().__init__();self.in_article=False;self.in_p=False;self.in_heading=False;self.current="";self.paragraphs=[];self.headings=[];self.images=[]
 def handle_starttag(self,tag,attrs):
  a=dict(attrs)
  if tag=="article":self.in_article=True
  if self.in_article and tag in ("p","h2","h3"):
   self.current="";self.in_p=(tag=="p");self.in_heading=(tag in ("h2","h3"))
  if self.in_article and tag=="img":
   u=a.get("data-src") or a.get("src") or ""
   if u.startswith("//"):u="https:"+u
   if u.startswith("https://") and "static.romspedia.com" not in u and not any(x in u for x in ("logo","spinner")):self.images.append(u)
 def handle_data(self,data):
  if self.in_article and (self.in_p or self.in_heading):self.current+=" "+data
 def handle_endtag(self,tag):
  if tag=="p" and self.in_p:
   v=clean(self.current,1200)
   if len(v)>45:self.paragraphs.append(v)
   self.in_p=False
  if tag in ("h2","h3") and self.in_heading:
   v=clean(self.current,160)
   if v:self.headings.append(v)
   self.in_heading=False
  if tag=="article":self.in_article=False
def enrich_romspedia(g):
 url=g.get("source") or g.get("download","")
 if "romspedia.com/roms/playstation-portable/" not in url:return False
 try:
  parser=DetailParser();parser.feed(get(url).decode("utf-8","replace"))
  ps=parser.paragraphs
  if not ps:return False
  # Keep only source-written factual prose; avoid generic site boilerplate.
  useful=[p for p in ps if not any(x in p.lower() for x in ("download the rom","download the iso","free download of","on this page"))]
  if not useful:useful=ps
  intro=" ".join(useful[:2])[:480]
  if len(intro)<100:intro=" ".join(useful[:3])[:480]
  g["postIntro"]=intro
  g["description"]=" ".join(useful[:3])[:850]
  gameplay=[]
  active=False
  for heading in parser.headings:
   if "gameplay" in heading.lower():active=True
  # Article text is retained as short, source-grounded feature points.
  for p in useful:
   low=p.lower()
   if any(k in low for k in ("gameplay","player","players","combat","mission","multiplayer","mode","explore","storyline")) and len(p)>70:
    gameplay.append(p[:260])
   if len(gameplay)>=4:break
  if gameplay:g["features"]=gameplay
  text_all=" ".join(ps)
  genre_map=[("Action / Adventure",("action-adventure","action adventure")),("Action",("action genre","action-packed")),("Racing",("racing game","racing genre")),("Sports",("sports game","sports genre")),("Role-Playing",("role-playing","role playing","rpg")),("Puzzle",("puzzle game","puzzle genre")),("Platformer",("platform game","platformer"))]
  for genre,terms in genre_map:
   if any(t in text_all.lower() for t in terms):g["genre"]=genre;break
  m=re.search(r"(?:released|release(?:d)?|launch(?:ed)?|introduced)[^.\n]{0,90}?\b((?:January|February|March|April|May|June|July|August|September|October|November|December)\s+\d{4})",text_all,re.I)
  if m:g["release"]=m.group(1)
  # Romspedia's pages inspected so far do not provide gameplay screenshots in article content.
  g["detailEnriched"]=True
  g["detailSource"]=url
  return True
 except Exception as e:
  print("Romspedia detail skipped:",g.get("title"),e);return False

def enrich_pending(entries,limit=30):
 pending=[g for g in entries if g.get("catalogSource")=="Romspedia" and not g.get("detailEnriched")]
 done=0
 for g in pending[:limit]:
  if enrich_romspedia(g):done+=1
 print(f"Romspedia detail enrichment: {done} completed this run; {max(0,len(pending)-limit)} remain in queue.")

def romspedia_games():
 out=[];seen=set()
 for page in range(1,17):
  url=ROMSPEDIA if page==1 else ROMSPEDIA+"/page/"+str(page)
  try:
   parser=RomspediaParser();parser.feed(get(url).decode("utf-8","replace"))
   for item in parser.records():
    key=item["url"].lower()
    if key in seen:continue
    seen.add(key);slug=re.sub(r"[^a-z0-9]+","-",item["title"].lower()).strip("-")
    out.append({"id":"romspedia-"+slug,"title":item["title"],"category":"PSP","image":item["image"],"cover":item["image"],"screenshots":[],"description":"Explore this PlayStation Portable game on BILALXGAMER. Check the original source page for its release information and game specifications. This listing is for game information and cover artwork; use your own legally created game backup with PPSSPP.","download":item["url"],"downloadLabel":"VIEW GAME DETAILS","source":item["url"],"emulator":"PPSSPP","format":"See original game details","catalogSource":"Romspedia"})
  except Exception as e:print("Romspedia page",page,"skipped:",e)
 print("Romspedia parser found",len(out),"game listings")
 return out

def get(url):
 import time
 headers={"User-Agent":"Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/131.0 Safari/537.36","Accept":"text/html,application/json,application/xml;q=0.9,*/*;q=0.8","Accept-Language":"en-US,en;q=0.9"}
 last=None
 for attempt in range(3):
  try:
   req=urllib.request.Request(url,headers=headers)
   with urllib.request.urlopen(req,timeout=30) as response:return response.read()
  except Exception as e:
   last=e
   code=getattr(e,"code",0)
   if code not in (403,408,425,429,500,502,503,504) or attempt==2:raise
   time.sleep(2*(attempt+1))
 raise last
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
  {"id":"psp-god-of-war-chains-of-olympus","title":"God of War: Chains of Olympus","category":"PSP","image":"https://static.romspedia.com/webp/roms/god-of-war-chains-of-olympus-psp-cover.webp","cover":"https://static.romspedia.com/webp/roms/god-of-war-chains-of-olympus-psp-cover.webp","screenshots":[],"description":"God of War: Chains of Olympus is a single-player action adventure made for PlayStation Portable. Play as Kratos in a story set before the original God of War, using combat, puzzles and platforming challenges. This is an information page; use your own legally created PSP backup with PPSSPP.","download":"https://www.mobygames.com/game/33397/god-of-war-chains-of-olympus/","downloadLabel":"GAME DETAILS / LEGAL COPY","source":"https://www.readyatdawn.com/game-list/god-of-war-chains-of-olympus.html","emulator":"PPSSPP","genre":"Action / Adventure","developer":"Ready At Dawn Studios","publisher":"Sony Computer Entertainment","release":"March 4, 2008","format":"UMD / ISO","catalogSource":"Curated"},
  {"id":"psp-glitchy-psp","title":"Glitchy PSP","category":"PSP","image":"https://img.itch.zone/aW1nLzEwMzE4NTg2LnBuZw==/original/q7SMpR.png","cover":"https://img.itch.zone/aW1nLzEwMzE4NTg2LnBuZw==/original/q7SMpR.png","screenshots":["https://dlhb.gamebrew.org/psphomebrew/glitchypsp3.png","https://dlhb.gamebrew.org/psphomebrew/glitchypsp4.png","https://dlhb.gamebrew.org/psphomebrew/glitchypsp5.png","https://dlhb.gamebrew.org/psphomebrew/glitchypsp6.png","https://dlhb.gamebrew.org/psphomebrew/glitchypsp7.png","https://dlhb.gamebrew.org/psphomebrew/glitchypsp8.png"],"description":"A 2D PSP homebrew platform game. Help Glitchy escape an unfinished project, use glitch and debug powers, explore levels and overcome enemies.","download":"https://luigi2498.itch.io/glitchy-psp","downloadLabel":"DOWNLOAD ISO / CSO","source":"https://www.gamebrew.org/wiki/Glitchy_PSP","emulator":"PPSSPP","genre":"Platformer / Adventure","developer":"Andres Aguilar (luigi2498)","version":"0.10","fileSize":"CSO 10 MB / ISO 127 MB","release":"2022","format":"ISO / CSO"},
  {"id":"ps2-super-mario-war","title":"Super Mario War (PS2 Homebrew)","category":"PS2","image":"https://cdn.thegamesdb.net/images/original/boxart/front/40138-1.png","cover":"https://cdn.thegamesdb.net/images/original/boxart/front/40138-1.png","screenshots":["https://cdn.thegamesdb.net/images/medium/screenshot/40138-1.jpg","https://images.igdb.com/igdb/image/upload/t_1080p_2x/sc83k2.webp"],"description":"A fan-made multiplayer platform battle game ported to PS2. Stomp opponents to score points, play against CPU players and enjoy several game modes. The PS2 release is listed as a ready-to-run ISO homebrew build.","download":"https://www.psx-place.com/resources/super-mario-war.429/","downloadLabel":"GET PS2 ISO","source":"https://www.psx-place.com/resources/super-mario-war.429/","emulator":"AetherSX2 / PCSX2 / OPL","genre":"Action / Party","developer":"PS2 port by evilo; uploaded by kozarovv","version":"1.10r6 ISO","fileSize":"See source page","release":"2006 PS2 port","format":"ISO"}
 ]
def main():
 old=json.loads(DB.read_text(encoding="utf-8")) if DB.exists() else []
 keep=[g for g in old if (g.get("category")=="PS2" or (g.get("category")=="PSP" and not str(g.get("id","")).startswith("romspedia-") and g.get("id")!="psp-god-of-war-chains-of-olympus")) and not str(g.get("title","")).startswith("Example ")]
 try:p=psp_games()
 except Exception as e:print("PPSSPP Store feed skipped:",e);p=[]
 try:a=android_games()
 except Exception as e:print("Android feed skipped:",e);a=[]
 p.extend(curated_games());rp=romspedia_games()
 existing={(g.get("category"),clean(g.get("title")).lower()) for g in keep+p}
 added=0
 for g in rp:
  k=(g.get("category"),clean(g.get("title")).lower())
  if k not in existing and added<2:
   keep.append(g);existing.add(k);added+=1
 seen=set();result=[]
 for g in keep+p+a:
  k=(g.get("category"),clean(g.get("title")).lower())
  if k not in seen:seen.add(k);result.append(g)
 enrich_pending(result,30)
 DB.write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
 print(f"Catalog updated: {len(p)} PPSSPP/homebrew PSP, {added} new Romspedia PSP entries, {len(a)} free Android, existing catalog entries preserved.")
if __name__=="__main__":main()
