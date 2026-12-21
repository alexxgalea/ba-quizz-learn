# „Lotul de azi” în plan (spec grile-zilnice › Aplicația, tichetul 10), la 360 px, în light și dark, cu „azi” fixat (tools/fixed_day.py) după data interviului,
# deci în planul de întreținere. Lotul de probă (tools/lot_fixture.mjs: o grilă nouă + dj-01 rescrisă) nu e în repo: rulează într-o copie temporară a surselor.
#   - sarcina `lot-<dată>` apare după „Scadențe”, înaintea fișei, doar cât timp lotul are itemi la care n-ai răspuns de la data lotului (S.q[id].t ≥ miezul nopții lotului);
#   - Start pornește un quiz „Lotul de azi” doar cu acei itemi; după ce sunt lucrați, sarcina dispare (dacă n-a fost bifată); bifa, minutele și istoricul merg ca la celelalte sarcini;
#   - fără lot (build-ul real), sau în modul interviu (o dată de azi încolo), sarcina lipsește.
import asyncio, datetime, json, pathlib, shutil, subprocess, tempfile
from playwright.async_api import async_playwright
from fixed_day import pin
ROOT = pathlib.Path(__file__).resolve().parent.parent
SHOTS = ROOT / "shots"; SHOTS.mkdir(exist_ok=True)
FAIL = []
def check(name, cond, extra=""):
    print(("ok   " if cond else "FAIL ") + name + ((" " + str(extra)[:700]) if (extra and not cond) else ""))
    if not cond: FAIL.append(name)

LOT_DATE = "2026-12-14"
LOT_KEY = "lot-" + LOT_DATE
TASK_ID = "g" + LOT_DATE + "-" + LOT_KEY
NOON = datetime.datetime(2026, 12, 14, 12, 0, 0)
BEFORE_MS = int(datetime.datetime(2026, 12, 13, 12, 0, 0).timestamp() * 1000)   # ora locală a browserului = a procesului (fără fus forțat)

def node(cwd, *args):
    r = subprocess.run(["node", *args], cwd=cwd, capture_output=True, text=True)
    if r.returncode: raise SystemExit("node %s a picat în %s:\n%s%s" % (" ".join(args), cwd, r.stdout[-1500:], r.stderr[-3000:]))
    return r.stdout

def build_with_lot():
    tmp = pathlib.Path(tempfile.mkdtemp(prefix="lot-plan-"))
    node(ROOT, "tools/lot_fixture.mjs", str(tmp), "--lot")
    node(tmp, "validate.mjs"); node(tmp, "build.mjs")
    page = tmp / "with-lot.html"; shutil.copy(tmp / "dist" / "pregatire-onapsis.html", page)
    return tmp, page

async def new_page(b, scheme, url):
    ctx = await b.new_context(viewport={"width": 360, "height": 760}, device_scale_factor=2, color_scheme=scheme)
    await pin(ctx, NOON)
    pg = await ctx.new_page(); pg.errs = []
    pg.on("pageerror", lambda e: pg.errs.append("pageerror: " + str(e)))
    pg.on("console", lambda m: pg.errs.append(m.text) if m.type == "error" and "font" not in m.text.lower() and "Failed to load resource" not in m.text else None)
    await pg.route("**/fonts.*", lambda r: r.abort())
    await pg.goto(url); await pg.wait_for_timeout(300)
    return ctx, pg

KEYS = "window.__prep.genPlan().flatMap(d => d.tasks.map(t => t.key || ''))"
async def keys(pg): return await pg.evaluate(KEYS)
async def lot_task(pg): return await pg.evaluate("window.__prep.genPlan().flatMap(d => d.tasks).find(t => t.key.indexOf('lot-') === 0) || null")
async def reset(pg, mut=None):
    """Stare curată (cu „azi” fix), apoi `mut` (JS: funcție care primește starea) și înapoi pe Plan."""
    await pg.evaluate("""(mut) => { const S = window.__prep.state(); const fresh = { v: S.v, r: S.r, q: {}, o: {}, x: {}, k: {}, s: {}, p: {}, l: {}, h: [], c: {} };
        if (mut) (new Function('S', mut))(fresh); window.__prep.setState(fresh); }""", mut)
    await pg.click('.tab[data-tab="quiz"]'); await pg.click('.tab[data-tab="plan"]'); await pg.wait_for_timeout(100)
async def wide(pg): return await pg.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth")
async def run_ids(pg): return await pg.evaluate("(() => { const r = window.__prep.ui().run; return r ? { kind: r.kind, title: r.title, tab: window.__prep.ui().tab, ids: r.items.map(i => i.id).sort() } : null; })()")
async def answer_current(pg):
    await pg.click(".opt >> nth=0"); await pg.wait_for_timeout(250)
async def nxt(pg): await pg.click('[data-a="next"]'); await pg.wait_for_timeout(150)
async def close_result(pg):
    await pg.click('[data-a="close-result"]'); await pg.wait_for_timeout(100)

async def run(p, scheme, page, new_id):
    tag = scheme + ": "; suffix = "-dark" if scheme == "dark" else ""
    b = await p.chromium.launch()
    ctx, pg = await new_page(b, scheme, page.as_uri())
    lot_ids = sorted([new_id, "dj-01"])
    check(tag + "azi e după data interviului: planul de întreținere", await pg.evaluate("window.__prep.planMode()") == "maint")
    await reset(pg)

    # ---- sarcina apare, în ordine, cu minutele ei ----
    ks = await keys(pg)
    later = [i for i, k in enumerate(ks) if k.startswith("sheet-") or k in ("smart", "sch", "gap") or k.startswith("kata-")]
    check(tag + "sarcina apare în plan, după „Scadențe” și înaintea fișei și a restului", LOT_KEY in ks and ks.index("due") < ks.index(LOT_KEY) and later and all(ks.index(LOT_KEY) < i for i in later), ks)
    t = await lot_task(pg)
    check(tag + "sarcina are id stabil, minute și text cu numărul de itemi", t and t["id"] == TASK_ID and 5 <= t["min"] <= 15 and "Lotul de azi" in t["text"] and "2 grile" in t["text"] and t["go"]["t"] == "lot", t)
    row = await pg.inner_text(f'.task:has([data-id="{TASK_ID}"])')
    check(tag + "pe ecranul Plan, sarcina are textul și minutele", "Lotul de azi" in row and "min" in row, row)
    check(tag + "„Următorul pas” e lotul (nimic scadent încă)", await pg.evaluate(f"(document.querySelector('.card.next [data-a=go]') || {{}}).dataset && document.querySelector('.card.next [data-a=go]').dataset.id === '{TASK_ID}'"))
    check(tag + "planul: fără depășire la 360 px", await wide(pg) <= 0, await wide(pg))
    await pg.screenshot(path=str(SHOTS / f"lot-plan{suffix}.png"), full_page=True)

    # ---- Start: quiz doar cu itemii lotului ----
    await pg.click(f'.task [data-a="go"][data-id="{TASK_ID}"]'); await pg.wait_for_timeout(200)
    r = await run_ids(pg)
    check(tag + "Start pornește un quiz „Lotul de azi” doar cu grila nouă și cu cea rescrisă", r == {"kind": "mcq", "title": "Lotul de azi", "tab": "quiz", "ids": lot_ids}, r)
    check(tag + "quiz-ul: fără depășire la 360 px", await wide(pg) <= 0)
    await pg.screenshot(path=str(SHOTS / f"lot-plan-quiz{suffix}.png"))

    # ---- un item lucrat: rămâne celălalt ----
    await answer_current(pg)
    await pg.click('[data-a="quit"]'); await pg.click('[data-a="quit"]'); await pg.wait_for_timeout(150)
    check(tag + "ieșirea după un răspuns încheie sesiunea cu rezultat", await pg.evaluate("!!window.__prep.ui().result"))
    await close_result(pg); await pg.click('.tab[data-tab="plan"]'); await pg.wait_for_timeout(100)
    t = await lot_task(pg)
    check(tag + "cu un item lucrat, sarcina rămâne cu 1 grilă", t and "1 grilă" in t["text"] and "2 grile" not in t["text"], t)
    await pg.click(f'.task [data-a="go"][data-id="{TASK_ID}"]'); await pg.wait_for_timeout(200)
    r = await run_ids(pg)
    check(tag + "al doilea Start are doar itemul rămas", r and len(r["ids"]) == 1 and r["ids"][0] in lot_ids, r)

    # ---- ultimul item, cu 7 minute trecute: sarcina dispare, istoricul și minutele ----
    await ctx.clock.set_fixed_time(NOON + datetime.timedelta(minutes=7))
    await answer_current(pg); await nxt(pg)
    check(tag + "după ultimul item apare rezultatul", await pg.evaluate("!!window.__prep.ui().result && window.__prep.ui().result.n === 1"))
    h = await pg.evaluate("window.__prep.state().h")
    check(tag + "istoricul are sesiunea „Lotul de azi”, cu durata", len(h) == 2 and h[-1]["title"] == "Lotul de azi" and h[-1]["kind"] == "mcq" and h[-1]["dur"] == 420, h)
    await close_result(pg); await pg.click('.tab[data-tab="plan"]'); await pg.wait_for_timeout(100)
    ks = await keys(pg)
    check(tag + "după ce i-a lucrat pe toți, sarcina nu mai apare", not any(k.startswith("lot-") for k in ks), ks)
    when = await pg.evaluate("(() => { const d = window.__prep.genPlan()[0]; return [d.when, d.tasks.reduce((a, t) => a + t.min, 0)]; })()")
    check(tag + "minutele petrecute intră în totalul zilei", when[0] == "azi · ~" + str(when[1] + 7) + " min", when)
    check(tag + "fără sarcina lotului, planul nu are rest de text „Lotul de azi”", "Lotul de azi" not in await pg.inner_text("#day-g" + LOT_DATE) )

    # ---- „n-a răspuns de la data lotului”: după data lotului, nu doar „vreodată” ----
    await reset(pg, f"S.q['dj-01'] = {{ b: 3, n: 4, c: 4, l: 1, t: {BEFORE_MS} }}; S.q['{new_id}'] = {{ b: 2, n: 1, c: 1, l: 1, t: {BEFORE_MS} }};")
    t = await lot_task(pg)
    check(tag + "răspunsurile dinaintea lotului nu contează (rescrierea trebuie refăcută)", t and "2 grile" in t["text"], t)
    day0 = "new Date(2026, 11, 14).getTime()"
    await reset(pg, f"S.q['dj-01'] = {{ b: 3, n: 5, c: 5, l: 1, t: {day0} }}; S.q['{new_id}'] = {{ b: 2, n: 1, c: 1, l: 1, t: {BEFORE_MS} }};")
    t = await lot_task(pg)
    check(tag + "rescrierea lucrată la data lotului nu mai e de făcut; rămâne grila nouă", t and "1 grilă" in t["text"], t)
    await reset(pg, f"S.q['dj-01'] = {{ b: 3, n: 5, c: 5, l: 1, t: {day0} }}; S.q['{new_id}'] = {{ b: 1, n: 1, c: 0, l: 0, t: {day0} + 3600000 }};")
    check(tag + "lot lucrat (și un răspuns greșit e lucrat): sarcina lipsește", not any(k.startswith("lot-") for k in await keys(pg)), await keys(pg))

    # ---- bifa ----
    await reset(pg)
    await pg.click(f'.task [data-a="plan-toggle"][data-id="{TASK_ID}"]'); await pg.wait_for_timeout(100)
    check(tag + "bifa se salvează ca la celelalte sarcini", await pg.evaluate(f"!!(window.__prep.state().p['{TASK_ID}'] || {{}}).d"))
    kp = await pg.inner_text(".kpis")
    check(tag + "bifa intră în „sarcini din plan bifate”", "1/" in kp, kp)
    await pg.evaluate(f"(() => {{ window.__prep.updQ('dj-01', true); window.__prep.updQ('{new_id}', true); }})()")
    check(tag + "sarcina bifată rămâne azi, chiar dacă lotul e lucrat", LOT_KEY in await keys(pg), await keys(pg))
    await pg.click('.tab[data-tab="quiz"]'); await pg.click('.tab[data-tab="plan"]'); await pg.wait_for_timeout(100)
    await pg.click(f'.task [data-a="plan-toggle"][data-id="{TASK_ID}"]'); await pg.wait_for_timeout(100)
    check(tag + "debifată și lucrată: sarcina dispare", LOT_KEY not in await keys(pg), await keys(pg))

    # ---- modul interviu: fără sarcină ----
    await reset(pg, "S.c = { d: '2026-12-20', h: 2, t: 1 };")
    check(tag + "cu o dată de interviu în viitor, planul pe zile nu are sarcina lotului", await pg.evaluate("window.__prep.planMode()") == "interview" and not any(k.startswith("lot-") for k in await keys(pg)), await keys(pg))
    check(tag + "fără erori de consolă", not pg.errs, pg.errs)
    await ctx.close(); await b.close()

async def run_no_lot(p):
    b = await p.chromium.launch()
    ctx, pg = await new_page(b, "light", (ROOT / "dist" / "pregatire-onapsis.html").as_uri())
    if await pg.evaluate("window.PREP.lots") == []:
        check("fără lot în date (build-ul real): P.lots gol", True)
        check("fără lot: sarcina lipsește din plan", not any(k.startswith("lot-") for k in await keys(pg)), await keys(pg))
    else:   # de la primul lot real, build-ul real nu mai e „fără lot”: cazul rămâne acoperit de rulările cu lotul de probă
        print("SKIP build-ul real are deja loturi: cazul „fără lot” nu se mai poate verifica pe el")
    check("fără lot: fără erori de consolă", not pg.errs, pg.errs)
    await ctx.close(); await b.close()

async def main():
    tmp, page = build_with_lot()
    try:
        data = json.loads(subprocess.run(["node", "-e", "import('./tools/lot_fixture.mjs').then(async m => { const {loadData} = await import('./lib.mjs'); const {nextLotIds} = await import('./lib.mjs'); console.log(JSON.stringify(nextLotIds(loadData(m.REPO), m.LOT_MODULE, 1))); })"], cwd=ROOT, capture_output=True, text=True, check=True).stdout)
        new_id = data[0]
        async with async_playwright() as p:
            for scheme in ("light", "dark"):
                await run(p, scheme, page, new_id)
            await run_no_lot(p)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print("\n" + ("ALL PASS" if not FAIL else "FAILED: " + ", ".join(FAIL)))
    raise SystemExit(1 if FAIL else 0)
asyncio.run(main())
