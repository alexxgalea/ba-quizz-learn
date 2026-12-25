# Explicația grilei în forma nouă (oop-04, aio-08) și una veche (py-01), la 360 px, în light și dark:
# ordinea secțiunilor, varianta aleasă prima, „Cum o spui” și răspunsul de la Verifică-te strânse până le atingi,
# starea păstrată peste render(), fără depășire pe lățime, review și Studiu › Formulări cu eticheta „Cum o spui”.
import asyncio, pathlib, json, sys
from nav import tab
from playwright.async_api import async_playwright
ROOT = pathlib.Path(__file__).resolve().parent.parent
PAGE = (ROOT / "dist" / "pregatire-onapsis.html").as_uri()
SHOTS = ROOT / "shots"; SHOTS.mkdir(exist_ok=True)
FAIL = []
def check(name, cond, extra=""):
    print(("ok   " if cond else "FAIL ") + name + ((" " + str(extra)) if (extra and not cond) else ""))
    if not cond: FAIL.append(name)

NEW_ORDER = ["De ce nu", "Problema", "Analogie", "Cuvintele de care ai nevoie", "Cum merge", "Exemplu", "Celelalte variante", "Legătură", "Verifică-te", "Citește mai departe"]

async def goto_q(pg, target, mod):
    await tab(pg, 'quiz')
    await pg.click(f'[data-a="mcq-mod"][data-m="{mod}"]'); await pg.wait_for_timeout(100)
    for _ in range(40):
        if (await pg.inner_text('.q-id')).strip() == target: return True
        await pg.click('[data-a="dunno"]'); await pg.click('[data-a="next"]'); await pg.wait_for_timeout(30)
    return False

async def pick(pg, qid, oi):
    """Apasă varianta cu indexul `oi` din date (0 = corecta)."""
    pos = await pg.evaluate("""([id, oi]) => { const q = window.PREP.mcq.find(x => x.id === id);
        return [...document.querySelectorAll('.opt')].findIndex(b => b.querySelector('span:nth-child(2)').textContent.trim() === q.o[oi].replace(/`/g, '').trim()
            || b.textContent.includes(q.o[oi].replace(/`/g, '').slice(0, 25))); }""", [qid, oi])
    await pg.click(f'.opt >> nth={pos}'); await pg.wait_for_timeout(500)

async def more(pg):
    await pg.click('[data-a="xp-more"]'); await pg.wait_for_timeout(100)

async def heads(pg):
    return await pg.evaluate("[...document.querySelectorAll('#fb .xp-h')].map(e => e.textContent)")

async def wide(pg):
    return await pg.evaluate("""() => ({ doc: document.documentElement.scrollWidth - document.documentElement.clientWidth,
        pre: [...document.querySelectorAll('#fb pre')].some(p => p.scrollWidth > p.clientWidth + 1),
        fb: document.querySelector('#fb').scrollWidth - document.querySelector('#fb').clientWidth })""")

async def run(p, scheme):
    b = await p.chromium.launch()
    ctx = await b.new_context(viewport={"width": 360, "height": 760}, device_scale_factor=2, color_scheme=scheme)
    pg = await ctx.new_page(); errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.on("console", lambda m: errs.append(m.text) if m.type == "error" and "font" not in m.text.lower() else None)
    await pg.route("**/fonts.*", lambda r: r.abort())
    await pg.goto(PAGE); await pg.wait_for_timeout(300)
    tag = scheme + ": "

    for qid, mod, wrong in (("oop-04", "oop", 1), ("aio-08", "asyncio", 1)):
        check(tag + qid + " found", await goto_q(pg, qid.upper(), mod))
        await pick(pg, qid, wrong)
        check(tag + qid + " before 'Pe larg': only the chosen variant", len(await heads(pg)) == 1 and (await heads(pg))[0].startswith("De ce nu „"), await heads(pg))
        await more(pg)
        h = await heads(pg)
        # ordinea secțiunilor: toate cele din forma nouă, în ordinea din spec (fără benzile glosarului)
        idx = [next((i for i, t in enumerate(h) if t.startswith(n)), -1) for n in NEW_ORDER if n != "Verifică-te"]
        check(tag + qid + " section order", all(i >= 0 for i in idx) and idx == sorted(idx), h)
        first = await pg.evaluate("[...document.querySelectorAll('#fb .xp > *')].slice(0, 2).map(e => e.className)")
        check(tag + qid + " lead, then the chosen variant", first[0] == "xp-lead" and "warn" in first[1], first)
        check(tag + qid + " no gloss bands, 'Pe larg' gone once opened", await pg.evaluate("!document.querySelector('#fb .gs-band') && !document.querySelector('[data-a=xp-more]')"))
        lists = await pg.evaluate("({ voc: document.querySelectorAll('#fb .gs-voc > div').length, steps: document.querySelectorAll('#fb .gs-steps > li').length, an: !!document.querySelector('#fb .xp-sec.gs-an') })")
        check(tag + qid + " words, numbered steps, analogy", lists["voc"] >= 4 and lists["steps"] >= 4 and lists["an"], lists)
        # strâns până la atingere: Cum o spui și răspunsul de la Verifică-te
        st = await pg.evaluate("({ intvBtn: (document.querySelector('[data-a=xp-intv]') || {}).textContent, intvOpen: !!document.querySelector('#fb .xp-sec.intv'), verBtn: !!document.querySelector('[data-a=xp-ver]'), verA: !!document.querySelector('#fb .ver-a'), ver: !!document.querySelector('#fb .xp-sec.ver') })")
        check(tag + qid + " 'Cum o spui' and the check answer start closed", st["intvBtn"] == "Cum o spui" and not st["intvOpen"] and st["verBtn"] and not st["verA"] and st["ver"], st)
        await pg.click('[data-a="xp-ver"]'); await pg.wait_for_timeout(120)
        await pg.click('[data-a="xp-intv"]'); await pg.wait_for_timeout(120)
        st2 = await pg.evaluate("({ intv: (document.querySelector('#fb .xp-sec.intv .xp-h') || {}).textContent, verA: !!document.querySelector('#fb .ver-a'), btn: !!document.querySelector('[data-a=xp-intv]') })")
        check(tag + qid + " both open after touch, and stay open after render()", st2["intv"] == "Cum o spui" and st2["verA"] and not st2["btn"], st2)
        links = await pg.evaluate("[...document.querySelectorAll('#fb .gs-read a')].map(a => [a.href.startsWith('https://'), a.target, a.rel])")
        check(tag + qid + " source link: https, _blank, noopener", len(links) >= 1 and all(l[0] and l[1] == "_blank" and "noopener" in l[2] for l in links), links)
        w = await wide(pg)
        check(tag + qid + " no overflow at 360 px", w["doc"] <= 0 and not w["pre"] and w["fb"] <= 1, w)
        # întrebarea „Întreabă despre asta” primește câmpurile formei noi
        el = await pg.query_selector('#fb')
        await el.screenshot(path=str(SHOTS / f"q-{qid}{'-dark' if scheme == 'dark' else ''}.png"))
        # răspuns corect: fără „De ce nu <varianta>”, cu „De ce nu celelalte variante”
        await pg.click('[data-a="quit"]'); await pg.click('[data-a="quit"]'); await pg.wait_for_timeout(150)
        await pg.click('[data-a="close-result"]'); await pg.wait_for_timeout(100)

    # răspuns corect pe oop-04
    await goto_q(pg, "OOP-04", "oop"); await pick(pg, "oop-04", 0); await more(pg)
    h = await heads(pg)
    check(tag + "correct answer: no chosen-variant block, all others explained", not any(t.startswith("De ce nu „") for t in h) and "De ce nu celelalte variante" in h and h[0] == "Problema", h)
    await pg.click('[data-a="quit"]'); await pg.click('[data-a="quit"]'); await pg.wait_for_timeout(150)
    await pg.click('[data-a="close-result"]'); await pg.wait_for_timeout(100)

    # explicația veche (py-01) are aceleași două trepte: ideea și varianta aleasă, apoi „Pe larg”
    check(tag + "py-01 found", await goto_q(pg, "PY-01", "python"))
    await pick(pg, "py-01", 1)
    old = await pg.evaluate("({ more: !!document.querySelector('[data-a=xp-more]'), heads: [...document.querySelectorAll('#fb .xp-h')].map(e => e.textContent), bands: !!document.querySelector('#fb .gs-band') })")
    check(tag + "old form: 'Pe larg', De ce nu, no bands", old["more"] and any(t.startswith("De ce nu „") for t in old["heads"]) and not old["bands"], old)
    await pg.click('[data-a="xp-more"]'); await pg.wait_for_timeout(120)
    btn = await pg.evaluate("(document.querySelector('[data-a=xp-intv]') || {}).textContent")
    check(tag + "old form: button says 'Cum o spui'", btn == "Cum o spui", btn)
    await pg.click('[data-a="xp-intv"]'); await pg.wait_for_timeout(100)
    check(tag + "old form: section says 'Cum o spui'", "Cum o spui" in await heads(pg) and "La interviu" not in await heads(pg), await heads(pg))
    w = await wide(pg)
    check(tag + "old form: no overflow", w["doc"] <= 0 and not w["pre"], w)

    # review: forma nouă are Cum o spui deschis și fără Verifică-te; vechea la fel
    await pg.click('[data-a="quit"]'); await pg.click('[data-a="quit"]'); await pg.wait_for_timeout(150)
    await pg.click('[data-a="close-result"]'); await pg.wait_for_timeout(100)
    await goto_q(pg, "OOP-04", "oop"); await pick(pg, "oop-04", 2)
    await pg.click('[data-a="quit"]'); await pg.click('[data-a="quit"]'); await pg.wait_for_timeout(200)
    await pg.evaluate("[...document.querySelectorAll('details.rev')].forEach(d => d.open = true)")
    rv = await pg.evaluate("""() => { const d = [...document.querySelectorAll('details.rev')].find(x => x.textContent.includes('OOP-04'));
        return d ? { heads: [...d.querySelectorAll('.xp-h')].map(e => e.textContent), ver: !!d.querySelector('.xp-sec.ver'), btn: !!d.querySelector('[data-a=xp-intv]') } : null; }""")
    check(tag + "review: new form shows 'Cum o spui' open, no 'Verifică-te'", rv and "Cum o spui" in rv["heads"] and not rv["ver"] and not rv["btn"], rv)
    await pg.screenshot(path=str(SHOTS / f"expl-new-review{'-dark' if scheme == 'dark' else ''}.png"), full_page=True)
    await pg.click('[data-a="close-result"]'); await pg.wait_for_timeout(100)

    # Studiu › Formulări: „Cum o spui”, cu oop-04 și aio-08
    await tab(pg, 'study'); await pg.click('[data-a="seg"][data-seg="intv"]'); await pg.wait_for_timeout(150)
    await pg.click('[data-a="intv-f"][data-f="all"]'); await pg.wait_for_timeout(100)
    f = await pg.evaluate("""() => ({ intro: document.querySelector('#main p.muted').textContent, ids: [...document.querySelectorAll('.intv-r > span')].map(e => e.textContent.split(' ')[0]) })""")
    check(tag + "Formulări: intro says 'Cum o spui', not the interview", "Cum o spui" in f["intro"] and "interviu, " not in f["intro"].split("Cum o spui")[0], f["intro"][:80])
    check(tag + "Formulări include OOP-04 and AIO-08", "OOP-04" in f["ids"] and "AIO-08" in f["ids"], f["ids"][:5])
    check(tag + "Formulări: no overflow", await pg.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth") <= 0)

    # întrebări deschise: oop-04 și aio-08 intră (au Verificare + Răspuns verificare)
    ids = await pg.evaluate("window.__prep.pickOpen(1000, ['oop', 'asyncio']).map(q => q.id)")
    check(tag + "open questions include oop-04 and aio-08", "oop-04" in ids and "aio-08" in ids, ids[:5])
    await tab(pg, 'oral'); await pg.click('[data-a="open"][data-f="smart"]'); await pg.wait_for_timeout(150)
    await pg.click('[data-a="open-reveal"]'); await pg.wait_for_timeout(120)
    summ = await pg.evaluate("[...document.querySelectorAll('details.model summary')].map(e => e.textContent)")
    check(tag + "open question review says 'Cum o spui'", "Cum o spui" in summ and not any("interviu" in s for s in summ), summ)

    check(tag + "no console errors", not errs, errs)
    await b.close()

async def main():
    async with async_playwright() as p:
        for scheme in ("light", "dark"): await run(p, scheme)
    print("ALL PASS" if not FAIL else "FAILED: " + ", ".join(FAIL))
    sys.exit(1 if FAIL else 0)
asyncio.run(main())
