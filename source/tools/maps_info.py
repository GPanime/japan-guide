"""Read Google Maps details for places, by their cid (the number in a "maps?cid=..." link or from read_gmaps_list.py).

    python3 source/tools/maps_info.py out.json <cid> [<cid> ...]

Prints and saves: name, category, address, closed status, price range, opening hours, a few photo links.
Limits learned: without signing in, Maps often shows only today's hours, so closing days usually have to come from
the shop's own site, Tabelog or a travel guide. Always give the user the source.
"""
import sys, json, re
from playwright.sync_api import sync_playwright
out={}
with sync_playwright() as pw:
    b=pw.chromium.launch(); ctx=b.new_context(locale="en-US"); pg=ctx.new_page()
    for cid in sys.argv[2:]:
        try:
            pg.goto(f"https://www.google.com/maps?cid={cid}&hl=en", wait_until="domcontentloaded", timeout=45000)
            try: pg.wait_for_selector("h1", timeout=12000)
            except: pass
            pg.wait_for_timeout(2500)
            try:
                el=pg.query_selector('[aria-label*="Show open hours for the week"], [aria-label*="open hours for the week"]')
                if el: el.click(); pg.wait_for_timeout(1200)
            except Exception: pass
            out[cid]=pg.evaluate("""()=>({h1:document.querySelector('h1')?.innerText, url:location.href.slice(0,60), cat:document.querySelector('button[jsaction*=category]')?.innerText, addr:document.querySelector('button[data-item-id=address]')?.innerText?.trim(), status:(document.body.innerText.match(/(Permanently closed|Temporarily closed)/)||[])[0], price:(document.body.innerText.match(/¥[\\d,]+[–-]¥?[\\d,]+/)||[])[0],
              hours:[...new Set([...document.querySelectorAll('[aria-label]')].map(e=>e.getAttribute('aria-label')).filter(a=>/Copy open hours/.test(a)).map(a=>a.replace(', Copy open hours','')))].concat([...document.querySelectorAll('table tr')].map(r=>r.innerText.replace(/\\s+/g,' ').trim()).filter(t=>/day/.test(t))).slice(0,14),
              imgs:[...new Set([...document.querySelectorAll('img')].map(i=>i.src).filter(s=>/googleusercontent\\.com\\/(grass-cs|p\\/|gps-cs)/.test(s)).map(s=>s.replace(/=w\\d+-h\\d+.*$/,'')))].slice(0,4)})""")
        except Exception as e: out[cid]={"err":str(e)[:80]}
        print(cid, json.dumps(out[cid],ensure_ascii=False)[:600], flush=True)
    b.close()
json.dump(out,open(sys.argv[1],"w"),ensure_ascii=False,indent=1)
