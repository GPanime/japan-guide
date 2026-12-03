"""Read the tenki.jp autumn leaves forecast (今年の見頃予想) and current state (現在の紅葉) for each spot.

    python3 source/tools/leaves_tenki.py out.json

The spot pages are tenki.jp/kouyou/6/<pref>/<id>.html; M below maps our spot names to "<pref>/<id>".
Copy the periods into SPOTS in leaves.py as they are (they're turned into dates at build time). See docs/GUIDE.md.
"""
import json, re, sys
from playwright.sync_api import sync_playwright
M = {"Eigen-ji":"28/36553","Enryaku-ji, Mount Hiei":"28/36565","Koto Sanzan (Hyakusai-ji)":"28/36548","Keisokuji":"28/36546","Genkyū-en, Hikone Castle":"28/30240",
"Hiyoshi Taisha, Sakamoto":"28/36554","Arashiyama":"29/36562","Eikandō":"29/36558","Kiyomizu-dera":"29/36567","Enkōji":"29/30777","Kōshō-ji, Uji":"29/36556",
"Tōfuku-ji":"29/36560","Osaka Castle Park":"30/36600","Katsuo-ji, Minoh":"30/36602","Minoo Park":"30/30350","Expo '70 Commemorative Park":"30/30352",
"Nara Park":"32/36574","Hase-dera":"32/30360","Shōryaku-ji":"32/36592","Chōgaku-ji":"32/36595","Murō-ji":"32/30363","Koyasan":"33/36609",
"Kozagawa gorge":"33/36610","Momijidani garden, Wakayama Castle":"33/36608","Byōdō-in, Uji":"29/30842","Jōjakkō-ji":"29/36549","Ōhara Sanzen-in":"29/36559",
"Shimogamo Shrine":"29/36570","Ryōan-ji":"29/30780"}
out = {}
with sync_playwright() as pw:
    b = pw.chromium.launch(); pg = b.new_page(locale="ja-JP")
    for n, h in M.items():
        try:
            pg.goto(f"https://tenki.jp/kouyou/6/{h}.html", wait_until="domcontentloaded", timeout=40000); pg.wait_for_timeout(500)
            t = pg.inner_text("body")
            pred = re.search(r"今年の見頃予想\s*\n?\s*(\S+)", t); now = re.search(r"現在の紅葉\s*\n?\s*(\S+)", t)
            out[n] = {"pred": pred.group(1) if pred else "", "now": now.group(1) if now else ""}
        except Exception as e: out[n] = {"err": str(e)[:60]}
    b.close()
json.dump(out, open(sys.argv[1], "w"), ensure_ascii=False, indent=1)
