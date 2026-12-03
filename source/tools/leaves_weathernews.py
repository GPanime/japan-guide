"""Read the Weathernews autumn leaves forecast for every spot in leaves.WN_IDS: state now, peak from, leaves falling.

    python3 source/tools/leaves_weathernews.py out.json

Copy the dates into SPOTS in leaves.py, set CHECKED, update the verdicts, then rebuild. See docs/GUIDE.md.
"""
import asyncio, json, re, sys
sys.path.insert(0, __import__("os").path.dirname(__import__("os").path.dirname(__import__("os").path.abspath(__file__))))
import leaves as LV
from playwright.async_api import async_playwright
res = {}
async def one(ctx, sem, name, sid):
    async with sem:
        pg = await ctx.new_page()
        try:
            await pg.goto(f"https://weathernews.jp/koyo/spot/{sid}/", wait_until="domcontentloaded", timeout=40000); await pg.wait_for_timeout(2500)
            t = re.sub(r"\|+\s*", "|", (await pg.inner_text("body")).replace("\n", "|"))
            st = re.search(r"見頃状況\|アイコンの説明\|([^|]+)\|(\d+月\d+日時点)", t)
            mi = re.search(r"見頃予想\|見頃\|([^|]+)\|", t); ra = re.search(r"落葉はじめ\|([^|]+)\|", t)
            res[name] = dict(status=st.group(1) if st else "", asof=st.group(2) if st else "", peak=mi.group(1) if mi else "", fall=ra.group(1) if ra else "")
        except Exception as e: res[name] = dict(err=str(e)[:80])
        await pg.close()
async def main():
    async with async_playwright() as pw:
        b = await pw.chromium.launch(); ctx = await b.new_context(locale="ja-JP"); sem = asyncio.Semaphore(6)
        await asyncio.gather(*(one(ctx, sem, n, i) for n, i in LV.WN_IDS.items())); await b.close()
asyncio.run(main())
json.dump(res, open(sys.argv[1], "w"), ensure_ascii=False, indent=1)
