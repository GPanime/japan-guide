"""List the photo links of places on Google Maps (to look for a dish or the inside), by cid.

    python3 source/tools/maps_photos.py out.json <cid> [<cid> ...]

Saves up to 24 photo links per place and a screenshot of the first place (out.json.png). Pick one, download it, then
prepare it with add_photo.py and credit it ("Photo: Google Maps" plus the place link) like any web photo.
"""
import sys, json, re
from playwright.sync_api import sync_playwright
out={}
pat=re.compile(r'googleusercontent\.com/(grass-cs|p/|gps-cs)')
with sync_playwright() as pw:
    b=pw.chromium.launch(); pg=b.new_context(locale="en-US", viewport={"width":1200,"height":900}).new_page()
    for cid in sys.argv[2:]:
        urls=[]
        try:
            pg.goto(f"https://www.google.com/maps?cid={cid}&hl=en", wait_until="domcontentloaded", timeout=45000)
            try: pg.wait_for_selector("h1", timeout=12000)
            except: pass
            pg.wait_for_timeout(2000)
            btn=pg.query_selector('button[aria-label^="Photo of"], button[jsaction*="heroHeaderImage"]')
            if btn: btn.click(); pg.wait_for_timeout(3000)
            for tab in ["Food & drink","Food","Vibe","Menu"]:
                pass
            for k in range(16):
                srcs=pg.evaluate("""()=>[...document.querySelectorAll('img, [style*="background-image"]')].map(e=>e.src||(e.style.backgroundImage||'').replace(/^url\\(["']?|["']?\\)$/g,''))""")
                for s in srcs:
                    if s and pat.search(s):
                        s=re.sub(r'=[wsh]\d+.*$','',s)
                        if s not in urls: urls.append(s)
                pg.mouse.move(600,450); pg.keyboard.press('ArrowRight'); pg.wait_for_timeout(1300)
            if cid==sys.argv[2]: pg.screenshot(path=sys.argv[1]+".png")
        except Exception as e: print(cid,"err",str(e)[:80])
        out[cid]=urls[:24]; print(cid, len(urls), flush=True)
    b.close()
json.dump(out,open(sys.argv[1],"w"),indent=1)
