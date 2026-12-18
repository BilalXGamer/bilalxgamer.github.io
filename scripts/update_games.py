#!/usr/bin/env python3
"""Fetch legally free PSP homebrew and Android games into games.json.

PSP source: PPSSPP's public homebrew store catalog (freeware/homebrew).
Android source: itch.io's public RSS feed for free Android games.
No commercial/copyrighted console ROM sites or ROM download links are scraped.
"""
import json
import re
import urllib.request
import xml.etree.ElementTree as ET
from html import unescape
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DB = ROOT / "games.json"
PSP_CATALOG = "https://raw.githubusercontent.com/hrydgard/ppsspp-store/main/pub/index.json"
ANDROID_FEED = "https://itch.io/games/free/platform-android.xml"
STORE_BASE = "https://store.ppsspp.org"

def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "BILALXGAMER-AutoCatalog/1.0"})
    with urllib.request.urlopen(req, timeout=30) as response:
        return response.read()

def clean(value, limit=500):
    return re.sub(r"\\s+", " ", unescape(str(value or ""))).strip()[:limit]

def fetch_psp():
    data = json.loads(get(PSP_CATALOG).decode("utf-8"))
    items = []
    for entry in data.get("entries", []):
        if entry.get("hidden"):
            continue
        locale = entry.get("en_US") or {}
        title = clean(locale.get("name"), 120)
        if not title or not entry.get("file"):
            continue
        image_path = entry.get("pic1-url") or entry.get("icon-url") or ""
        image = STORE_BASE + image_path if image_path.startswith("/") else image_path
        file_id = str(entry["file"])
        items.append({
            "id": "ppsspp-" + file_id.lower(),
            "title": title,
            "category": "PSP",
            "image": image,
            "description": clean(locale.get("description"), 350),
            "download": STORE_BASE + "/files/" + file_id + ".zip",
            "source": STORE_BASE,
            "emulator": "PPSSPP",
            "updated": clean(entry.get("last-updated") or entry.get("version") or "")
        })
    return items

def tag_text(node, name):
    child = node.find(name)
    return clean(child.text if child is not None else "")

def fetch_android():
    root = ET.fromstring(get(ANDROID_FEED))
    items = []
    for node in root.findall(".//item"):
        title = tag_text(node, "title")
        link = tag_text(node, "link")
        desc = tag_text(node, "description")
        if not title or not link.startswith("https://"):
            continue
        image = ""
        for child in node.iter():
            if child.tag.endswith("thumbnail") or child.tag.endswith("content"):
                image = child.attrib.get("url", "")
                if image:
                    break
        if not image:
            match = re.search(r'<img[^>]+src=["\\']([^"\\']+)', desc, re.I)
            if match:
                image = unescape(match.group(1))
        items.append({
            "id": "itch-android-" + re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-"),
            "title": title[:120],
            "category": "Android",
            "image": image,
            "description": re.sub(r"<[^>]+>", " ", desc)[:350],
            "download": link,
            "source": "https://itch.io",
            "emulator": "Android"
        })
    return items

def main():
    old = json.loads(DB.read_text(encoding="utf-8")) if DB.exists() else []
    # Preserve manually curated entries (e.g. PS2), but discard initial demo placeholders.
    preserved = [g for g in old if g.get("category") == "PS2" and not str(g.get("title", "")).startswith("Example ")]
    psp = fetch_psp()
    android = fetch_android()
    merged = preserved + psp + android
    seen = set()
    result = []
    for game in merged:
        key = (game.get("category"), clean(game.get("title")).lower())
        if key in seen:
            continue
        seen.add(key)
        result.append(game)
    DB.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\\n", encoding="utf-8")
    print(f"Updated games.json: {len(psp)} PSP homebrew, {len(android)} free Android games, {len(preserved)} preserved PS2 entries; total {len(result)}.")

if __name__ == "__main__":
    main()
