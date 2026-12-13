# PROTOTIP (de aruncat): captează ecranul real de după răspuns la o grilă și pune în el formele explicației.
# python3 prototype/explicatie-grile/capture.py  → prototype/explicatie-grile/index.html
import asyncio, pathlib, json
from playwright.async_api import async_playwright
HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent.parent
PAGE = (ROOT / "dist" / "pregatire-onapsis.html").as_uri()
GRILE = [("oop", "oop-04"), ("asyncio", "aio-08")]

async def grab(pg, mod, qid):
    await pg.goto(PAGE); await pg.wait_for_timeout(300)
    await pg.click('.tab[data-tab="quiz"]'); await pg.click(f'[data-a="mcq-mod"][data-m="{mod}"]'); await pg.wait_for_timeout(100)
    for _ in range(30):
        if (await pg.inner_text('.chip.acc')).strip().lower() == qid: break
        await pg.click('[data-a="dunno"]'); await pg.click('[data-a="next"]'); await pg.wait_for_timeout(40)
    else: raise SystemExit("nu am găsit " + qid)
    pos = await pg.evaluate("""(id) => { const q = window.PREP.mcq.find(x => x.id === id);
        return [...document.querySelectorAll('.opt')].findIndex(b => b.textContent.includes(q.o[1].replace(/`/g, ''))); }""", qid)
    await pg.click(f'.opt >> nth={pos}'); await pg.wait_for_timeout(500)
    await pg.click('[data-a="xp-more"]'); await pg.wait_for_timeout(100)
    for a in ("xp-intv", "xp-ver"):
        if await pg.query_selector(f'[data-a="{a}"]'): await pg.click(f'[data-a="{a}"]'); await pg.wait_for_timeout(80)
    return await pg.evaluate("""() => ({ header: document.querySelector('header.top').outerHTML,
        main: document.querySelector('main').outerHTML, nav: document.querySelector('nav.tabs').outerHTML,
        xp: document.querySelector('.xp').outerHTML })""")

async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(); ctx = await b.new_context(viewport={"width": 360, "height": 760})
        pg = await ctx.new_page(); await pg.route("**/fonts.*", lambda r: r.abort())
        out = {}
        for mod, qid in GRILE: out[qid] = await grab(pg, mod, qid)
        await pg.goto(PAGE); await pg.wait_for_timeout(200)
        out["_css"] = await pg.evaluate("[...document.querySelectorAll('style')].map(s => s.textContent).join('\\n')")
        (HERE / "captura.json").write_text(json.dumps(out, ensure_ascii=False))
        await b.close()
asyncio.run(main())
