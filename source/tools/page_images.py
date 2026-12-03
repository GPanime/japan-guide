"""List the large images (600 px wide or more) on web pages, to find a card photo on a shop's site, a blog or a guide.

    python3 source/tools/page_images.py <url> [<url> ...]

Prints the image links and their sizes. Some sites block automated browsers (Tabelog in some cases, rurikoin, 4travel):
don't try to get around a block; use another source or ask the user.
"""
import sys
from playwright.sync_api import sync_playwright
with sync_playwright() as pw:
    b = pw.chromium.launch()
    for u in sys.argv[1:]:
        ctx = b.new_context(); pg = ctx.new_page()
        try:
            pg.goto(u, wait_until="domcontentloaded", timeout=45000); pg.wait_for_timeout(2500)
            for _ in range(5): pg.mouse.wheel(0, 2000); pg.wait_for_timeout(300)
            ims = pg.evaluate("()=>[...new Set([...document.images].filter(i=>i.naturalWidth>=600).map(i=>(i.currentSrc||i.src)+' '+i.naturalWidth+'x'+i.naturalHeight))]")
            print("#", u, pg.title()[:60]); [print(" ", x) for x in ims[:12]]
        except Exception as e: print("#", u, "ERR", str(e)[:80])
        ctx.close()
    b.close()
