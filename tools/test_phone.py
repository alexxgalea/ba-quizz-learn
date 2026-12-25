# Încadrarea pe iPhone: la 320 px (Display Zoom), 360, 375 și 393 px, cu zonele sigure simulate, toate tab-urile din bara de jos încap în ecran,
# se pot atinge (≥ 44 px înălțime) și niciun tab nu are derulare orizontală; antetul lipit acoperă zona barei de stare.
import asyncio, pathlib
from playwright.async_api import async_playwright
ROOT = pathlib.Path(__file__).resolve().parent.parent
PAGE = (ROOT / "dist" / "app" / "index.html").as_uri()
TABS = ["plan", "quiz", "oral", "jarvis", "study", "progress"]
fails = []
def check(name, ok, extra=""):
    print(("PASS " if ok else "FAIL ") + name + (" " + str(extra) if extra and not ok else ""))
    if not ok: fails.append(name)

async def one(b, w, h):
    ctx = await b.new_context(viewport={"width": w, "height": h}, has_touch=True, is_mobile=True)
    pg = await ctx.new_page()
    await pg.route("**/fonts.*", lambda r: r.abort())
    cdp = await ctx.new_cdp_session(pg)
    await cdp.send("Emulation.setSafeAreaInsetsOverride", {"insets": {"top": 59, "bottom": 34, "left": 0, "right": 0}})
    await pg.goto(PAGE); await pg.wait_for_timeout(300)
    out = await pg.evaluate("""(w) => [...document.querySelectorAll('.tab')].map(t => { const r = t.getBoundingClientRect(); return { t: t.dataset.tab, l: Math.round(r.left), r: Math.round(r.right), h: r.height }; }).filter(x => x.l < 0 || x.r > w || x.h < 44)""", w)
    check(f"{w}px: all six tabs fit on the screen", not out, out)
    for t in TABS:
        await pg.evaluate("(t) => document.querySelector(`.tab[data-tab=\"${t}\"]`).click()", t)
        sw = await pg.evaluate("document.documentElement.scrollWidth")
        check(f"{w}px {t}: no horizontal scroll", sw <= w, sw)
    await pg.evaluate("scrollTo(0, 400)"); await pg.wait_for_timeout(100)
    top = await pg.evaluate("(() => { const e = document.elementFromPoint(innerWidth / 2, 20); return !!(e && e.closest('.top')); })()")
    check(f"{w}px: the header covers the status bar area when scrolled", top)
    await ctx.close()

async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        await asyncio.gather(*(one(b, w, h) for w, h in [(320, 693), (360, 760), (375, 667), (393, 852)]))
        await b.close()
    print("\nALL OK" if not fails else "\nFAILED: " + str(fails))
    raise SystemExit(1 if fails else 0)
asyncio.run(main())
