# Un lot de probă pe ecran (spec grile-zilnice › Lotul, tichetul 04), la 360 px, în light și dark: grila nouă din lot și explicația ei în forma nouă,
# o grilă cu explicația rescrisă, apoi retragerea lotului (dosarul șters, registrul rămas): aplicația pornește din nou cu progresul rămas,
# fără erori, cu explicația veche și cu grila nouă dispărută din date, dar cu progresul ei păstrat în stare ca intrare orfană.
# Lotul de probă nu e în repo: tools/lot_fixture.mjs îl pune într-o copie a surselor, în director temporar, unde rulează build-ul.
import asyncio, json, pathlib, shutil, subprocess, sys, tempfile
from nav import tab
from playwright.async_api import async_playwright
ROOT = pathlib.Path(__file__).resolve().parent.parent
SHOTS = ROOT / "shots"; SHOTS.mkdir(exist_ok=True)
FAIL = []
def check(name, cond, extra=""):
    print(("ok   " if cond else "FAIL ") + name + ((" " + str(extra)[:600]) if (extra and not cond) else ""))
    if not cond: FAIL.append(name)

LOT_DATE = "2026-12-14"
NEW_PROBLEM = "Pagina de administrare cere doar un da sau nu"
REWRITE_PROBLEM = "Lista are 100 de comenzi"
OLD_SCURT = "Django aduce comenzile și clienții lor într-un singur query"   # începutul explicației vechi a lui dj-01

def node(cwd, *args):
    r = subprocess.run(["node", *args], cwd=cwd, capture_output=True, text=True)
    if r.returncode: raise SystemExit("node %s a picat în %s:\n%s%s" % (" ".join(args), cwd, r.stdout[-1500:], r.stderr[-3000:]))
    return r.stdout

def build_pages():
    """Copie a surselor + lot de probă → build cu lotul → ștergerea dosarului lotului (registrul rămâne) → build fără el."""
    tmp = pathlib.Path(tempfile.mkdtemp(prefix="lot-ui-"))
    node(ROOT, "tools/lot_fixture.mjs", str(tmp), "--lot")
    node(tmp, "validate.mjs")
    node(tmp, "build.mjs")
    with_lot = tmp / "with-lot.html"; shutil.copy(tmp / "dist" / "pregatire-onapsis.html", with_lot)
    shutil.rmtree(tmp / "src" / "loturi" / LOT_DATE)
    assert (tmp / "src" / "loturi" / "registru.json").exists()
    node(tmp, "validate.mjs")
    node(tmp, "build.mjs")
    retired = tmp / "retired.html"; shutil.copy(tmp / "dist" / "pregatire-onapsis.html", retired)
    return tmp, with_lot, retired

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
        return [...document.querySelectorAll('.opt')].findIndex(b => b.textContent.includes(q.o[oi].replace(/`/g, '').slice(0, 25))); }""", [qid, oi])
    await pg.click(f'.opt >> nth={pos}'); await pg.wait_for_timeout(400)

async def leave(pg):
    await pg.click('[data-a="quit"]'); await pg.click('[data-a="quit"]'); await pg.wait_for_timeout(150)
    await pg.click('[data-a="close-result"]'); await pg.wait_for_timeout(100)

async def more(pg): await pg.click('[data-a="xp-more"]'); await pg.wait_for_timeout(100)
async def heads(pg): return await pg.evaluate("[...document.querySelectorAll('#fb .xp-h')].map(e => e.textContent)")
async def wide(pg):
    return await pg.evaluate("""() => ({ doc: document.documentElement.scrollWidth - document.documentElement.clientWidth,
        pre: [...document.querySelectorAll('#fb pre')].some(p => p.scrollWidth > p.clientWidth + 1), fb: document.querySelector('#fb').scrollWidth - document.querySelector('#fb').clientWidth })""")

async def new_page(b, scheme, url, state=None):
    ctx = await b.new_context(viewport={"width": 360, "height": 760}, device_scale_factor=2, color_scheme=scheme)
    if state is not None:
        await ctx.add_init_script("if (!localStorage.getItem('__seeded')) { localStorage.setItem('onapsis-prep-v1', %s); localStorage.setItem('__seeded', '1'); }" % json.dumps(json.dumps(state)))
    pg = await ctx.new_page(); pg.errs = []
    pg.on("pageerror", lambda e: pg.errs.append("pageerror: " + str(e)))
    pg.on("console", lambda m: pg.errs.append(m.text) if m.type == "error" and "font" not in m.text.lower() and "Failed to load resource" not in m.text else None)
    await pg.route("**/fonts.*", lambda r: r.abort())
    await pg.goto(url); await pg.wait_for_timeout(300)
    return ctx, pg

async def run(p, scheme, with_lot, retired):
    tag = scheme + ": "
    b = await p.chromium.launch()
    suffix = "-dark" if scheme == "dark" else ""
    ctx, pg = await new_page(b, scheme, with_lot.as_uri())

    # ---- cu lotul ----
    lots = await pg.evaluate("window.PREP.lots"); linked = await pg.evaluate("window.PREP.ptLinked")
    check(tag + "P.lots: un lot, cu data, grila nouă, rescrierea și legarea", len(lots) == 1 and lots[0]["date"] == LOT_DATE and len(lots[0]["grile"]) == 1 and lots[0]["rescrieri"] == ["dj-01"] and lots[0]["legari"] == ["django"], lots)
    check(tag + "modulul legat de lot e în P.ptLinked", linked == ["django"], linked)
    new_id = lots[0]["grile"][0]
    q = await pg.evaluate("id => { const q = window.PREP.mcq.find(x => x.id === id); return q && { lot: q.lot, lvl: q.lvl, pt: q.pt, m: q.m, a: q.a, n: q.o.length }; }", new_id)
    check(tag + "grila nouă e în date, cu lotul, nivelul și punctele ei", q == {"lot": LOT_DATE, "lvl": 2, "pt": [1], "m": "django", "a": 0, "n": 4}, q)

    check(tag + new_id + " apare în quiz-ul modulului", await goto_q(pg, new_id.upper(), "django"))
    code = await pg.evaluate("document.querySelector('pre.code, .code') && document.querySelector('pre.code, .code').textContent")
    check(tag + "grila nouă își arată codul și contextul", code and "Order.objects.filter" in code and "QuerySet leneș" in await pg.inner_text("#main"), code)
    await pick(pg, new_id, 1); await more(pg)
    h = await heads(pg); txt = await pg.inner_text("#fb")
    check(tag + "explicația grilei noi e în forma nouă, cu varianta aleasă prima", h[0].startswith("De ce nu „") and NEW_PROBLEM in txt and h.index("Problema") == 1, h)
    first = await pg.evaluate("[...document.querySelectorAll('#fb .xp > *')].slice(0, 2).map(e => e.className)")
    check(tag + "pe scurt, apoi varianta aleasă", first[0] == "xp-lead" and "warn" in first[1], first)
    check(tag + "analogia, cuvintele, pașii și linkul apar", await pg.evaluate("!!document.querySelector('#fb .xp-sec.gs-an') && document.querySelectorAll('#fb .gs-voc > div').length === 2 && document.querySelectorAll('#fb .gs-steps > li').length === 3 && !!document.querySelector('#fb .gs-read a[href^=\"https://\"]')"))
    w = await wide(pg)
    check(tag + "grila nouă: fără depășire la 360 px", w["doc"] <= 0 and not w["pre"] and w["fb"] <= 1, w)
    el = await pg.query_selector('#fb'); await el.screenshot(path=str(SHOTS / f"lot-new{suffix}.png"))
    await leave(pg)

    check(tag + "dj-01 apare în quiz", await goto_q(pg, "DJ-01", "django"))
    await pick(pg, "dj-01", 1); await more(pg)
    h = await heads(pg); txt = await pg.inner_text("#fb")
    check(tag + "dj-01 are explicația rescrisă (forma nouă), nu cea veche", "Problema" in h and REWRITE_PROBLEM in txt and OLD_SCURT not in txt, h)
    lot_of = await pg.evaluate("window.PREP.expl['dj-01'].lot")
    check(tag + "rescrierea poartă lotul", lot_of == LOT_DATE, lot_of)
    w = await wide(pg)
    check(tag + "rescrierea: fără depășire la 360 px", w["doc"] <= 0 and not w["pre"] and w["fb"] <= 1, w)
    el = await pg.query_selector('#fb'); await el.screenshot(path=str(SHOTS / f"lot-rewrite{suffix}.png"))
    await leave(pg)
    # o grilă din modul care nu e în lot rămâne cu explicația ei veche
    check(tag + "dj-02 (fără rescriere) rămâne cu explicația veche", await goto_q(pg, "DJ-02", "django"))
    await pick(pg, "dj-02", 1); await more(pg)
    h = await heads(pg); check(tag + "dj-02: forma veche", "Cum funcționează" in h and "Problema" not in h, h)
    await leave(pg)
    state = await pg.evaluate("window.__prep.state()")
    check(tag + "progresul pe grila nouă și pe cea rescrisă e în stare", new_id in state["q"] and "dj-01" in state["q"] and state["q"][new_id]["n"] >= 1 and state["q"]["dj-01"]["n"] >= 1, list(state["q"]))
    check(tag + "fără erori de consolă cu lotul", not pg.errs, pg.errs)
    await ctx.close()

    # ---- după retragere: dosarul șters, progresul rămas ----
    ctx, pg = await new_page(b, scheme, retired.as_uri(), state)
    lots = await pg.evaluate("window.PREP.lots"); linked = await pg.evaluate("window.PREP.ptLinked")
    check(tag + "după retragere: fără loturi și fără module legate de loturi", lots == [] and linked == [], (lots, linked))
    gone = await pg.evaluate("id => !window.PREP.mcq.some(q => q.id === id) && !window.PREP.expl[id]", new_id)
    check(tag + "după retragere: grila nouă a dispărut din date și din explicații", gone)
    check(tag + "după retragere: dj-01 are din nou explicația veche", await pg.evaluate("window.PREP.expl['dj-01'].p === undefined && !window.PREP.expl['dj-01'].lot && !!window.PREP.expl['dj-01'].mec"))
    st = await pg.evaluate("window.__prep.state()")
    check(tag + "progresul rămas: orfanul pe grila retrasă și progresul pe grilele care au rămas, neatinse", st["q"].get(new_id) == state["q"][new_id] and st["q"].get("dj-01") == state["q"]["dj-01"], {k: st["q"].get(k) for k in (new_id, "dj-01")})
    r = await pg.evaluate("(() => { const r = window.__prep.readiness(); return [r.ready, r.cover, r.ans, r.cor]; })()")
    check(tag + "scorul e un număr, nu NaN", all(isinstance(x, (int, float)) and x == x for x in r), r)
    bad = []
    for t in ["plan", "quiz", "oral", "study", "progress", "jarvis"]:
        await tab(pg, t); await pg.wait_for_timeout(80)
        txt = await pg.inner_text("#main")
        if "Ceva n-a mers" in txt or "NaN" in txt or "undefined" in txt: bad.append(t)
    check(tag + "toate tab-urile se desenează cu progresul rămas (fără NaN / undefined)", not bad, bad)
    check(tag + "dj-01 la reluare: explicația veche, cu progresul păstrat", await goto_q(pg, "DJ-01", "django"))
    await pick(pg, "dj-01", 1); await more(pg)
    h = await heads(pg); txt = await pg.inner_text("#fb")
    check(tag + "după retragere dj-01 arată forma veche", "Cum funcționează" in h and "Problema" not in h and REWRITE_PROBLEM not in txt, h)
    w = await wide(pg)
    check(tag + "după retragere: fără depășire la 360 px", w["doc"] <= 0 and not w["pre"], w)
    await leave(pg)
    ready = await pg.evaluate("window.__prep.pickSmart(15).every(q => window.PREP.mcq.some(x => x.id === q.id))")
    check(tag + "Mix inteligent alege doar grile care există", ready)
    check(tag + "fără erori de consolă după retragere", not pg.errs, pg.errs)
    await ctx.close(); await b.close()

async def main():
    tmp, with_lot, retired = build_pages()
    try:
        async with async_playwright() as p:
            for scheme in ("light", "dark"):
                await run(p, scheme, with_lot, retired)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print("\n" + ("ALL PASS" if not FAIL else "FAILED: " + ", ".join(FAIL)))
    raise SystemExit(1 if FAIL else 0)
asyncio.run(main())
