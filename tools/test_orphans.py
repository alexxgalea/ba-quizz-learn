# Progresul pe id-uri care nu mai există în date (grile dintr-un lot retras, întrebări deschise, carduri orale, schelete, kata-uri, sarcini de plan, lecții, istoric),
# spec grile-zilnice › Lotul › retragerea, tichetul 01. Aplicația pornește cu o stare plină de orfani și trebuie să arate aceleași numere și aceleași ecrane
# ca pe aceeași stare fără ei: scorul, acoperirea, scadențele, porția de azi, planul, Mix inteligent, Progres, Studiu. Trece prin Plan, Quiz, Oral, Studiu, Progres,
# fără erori în consolă (în afară de fonturile blocate). Ambele moduri ale planului (interviu și întreținere). Apoi o sesiune de grile cu reluarea greșelilor,
# starea unei certificări rămase cu id-uri orfane, și (PWA, IndexedDB) importul și exportul unui jurnal cu evenimente orfane, plus sincronizarea cu un server fals.
import asyncio, json, pathlib, sys, tempfile, threading, functools
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from urllib.parse import urlparse, parse_qs
from playwright.async_api import async_playwright
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from fixed_day import pin, pinned_time

ROOT = pathlib.Path(__file__).resolve().parent.parent
ART = (ROOT / "dist" / "pregatire-onapsis.html").as_uri()
PWA_DIR = ROOT / "dist" / "app"

fails = []
def check(name, ok, extra=""):
    print(("PASS " if ok else "FAIL ") + name + (" " + str(extra)[:700] if extra and not ok else ""))
    if not ok: fails.append(name)

T = int(pinned_time().timestamp() * 1000)            # „azi”, înghețat (tools/fixed_day.py)
DAY = 86400000
TODAY = pinned_time().date().isoformat()
def midnight(t): return int(pinned_time().replace(hour=0, minute=0, second=0).timestamp() * 1000)
def ent(b=3, t=None, **k): return dict({"b": b, "n": 3, "c": 2, "l": 1, "t": T - 3 * DAY if t is None else t}, **k)

# itemii care există în date și progresul lor
REAL = {
  "q": {"gil-01": ent(2), "gil-02": ent(1, l=0, c=0, n=1, t=T - 2 * DAY), "aio-01": ent(4, t=T - 40 * DAY), "oop-01": ent(2, t=T - 3600000, rd=midnight(T))},
  "o": {"o-gil-1": ent(2, s=60, m=[1], mc={"1": 2}), "o-gil-2": ent(3, s=80, t=T - 20 * DAY)},
  "x": {"gil-01": ent(2, l=2)},
  "k": {"k1": {"s": "solo", "t": T - DAY}},
  "s": {"s-gil-bq": ent(2, s=70)},
  "p": {"g%s-sheet-gil" % TODAY: {"d": 1, "t": T - 1000}},
  "l": {"gil": {"n": 2, "t": T - DAY}},
}
# itemii unui lot retras: nu mai există în date
ORPH = {
  "q": {"zz-99": ent(1, l=0, c=1, n=2, rd=midnight(T)), "aio-77": ent(4, t=T - 40 * DAY), "oop-99": ent(2, t=T - 5 * DAY), "zz-98": ent(5, t=T - 90 * DAY)},
  "o": {"o-zz-9": ent(3, s=50, t=T - 30 * DAY, m=[0], mc={"2": 3}, w=["afirmație greșită"], a="ultima versiune bună", rd=midnight(T))},
  "x": {"zz-88": ent(1, l=0, t=T - 10 * DAY, rd=midnight(T))},
  "k": {"k99": {"s": "redo", "t": T - DAY}},
  "s": {"s-zz-nope": ent(3, s=40, t=T - 30 * DAY)},
  "p": {"g%s-kata-k99" % TODAY: {"d": 1, "t": T - 1000}, "g%s-sheet-nomod" % TODAY: {"d": 1, "t": T - 1000}, "g%s-lot-2026-12-01" % TODAY: {"d": 1, "t": T - 1000},
        "g2026-11-02-kata-k98": {"d": 1, "t": T - 4 * DAY}},
  "l": {"nomod": {"n": 3, "t": T - DAY}},
}
HIST = [{"id": "h1", "ts": T - DAY, "kind": "mcq", "mode": "smart", "title": "Mix inteligent", "n": 5, "c": 3, "dur": 300},
        {"id": "h2", "ts": T - 2 * DAY, "kind": "mcq", "mode": "ids", "title": "Lotul din 1 decembrie", "n": 2, "c": 1, "dur": 60, "ids": ["zz-99", "aio-77"]},
        {"id": "h3", "ts": T - 2 * DAY, "kind": "oral", "mode": "oral", "title": "Oral", "n": 1, "c": 1, "dur": 60}]
def state(orphans, maint, kind="mixed"):
    """kind: mixed = itemi reali + (orfani); empty = doar orfanii, față de o stare goală; calm = ca mixed, dar nimic scadent."""
    s = {"v": 1, "r": 0, "h": HIST if kind == "mixed" else [], "c": {"d": "", "h": 2, "m": 45, "t": T - DAY} if maint else {"d": "2026-11-10", "h": 2, "t": T - DAY}}
    for k in "qoxkspl":
        s[k] = {} if kind == "empty" else dict(REAL[k])
        if kind == "calm":
            s[k] = {i: dict(e, b=5, t=T - 60000) if k in "qoxs" else e for i, e in s[k].items()}
        if orphans:
            add = dict(ORPH[k])
            if kind == "calm" and k in "qoxs": add = {i: dict(e, b=5, t=T - 60000) for i, e in add.items()}
            s[k].update(add)
    return s

async def new_page(b, st, extra_init=""):
    ctx = await b.new_context(viewport={"width": 360, "height": 740})
    await pin(ctx)
    await ctx.add_init_script("if (!localStorage.getItem('__seeded')) { localStorage.setItem('onapsis-prep-v1', %s); localStorage.setItem('__seeded', '1'); }\n%s" % (json.dumps(json.dumps(st)), extra_init))
    pg = await ctx.new_page(); pg.errs = []
    pg.on("pageerror", lambda e: pg.errs.append("pageerror: " + str(e)))
    pg.on("console", lambda m: pg.errs.append("console." + m.type + ": " + m.text) if m.type == "error" and "fonts" not in m.text and "Failed to load resource" not in m.text else None)
    await pg.route("**/fonts.*", lambda r: r.abort())
    return ctx, pg

async def compare(label, maint, A, C):
    check("[%s] planul e în modul așteptat" % label, A["prep"]["mode"] == ("maint" if maint else "interview") == C["prep"]["mode"], (A["prep"]["mode"], C["prep"]["mode"]))
    check("[%s] fără erori de consolă cu orfani (Plan, Quiz, Oral, Studiu, Progres, Jarvis)" % label, not A["errs"] and not A["bad"], (A["errs"], A["bad"]))
    check("[%s] aceeași stare fără orfani: tot fără erori" % label, not C["errs"] and not C["bad"], (C["errs"], C["bad"]))
    pa, pc = A["prep"], C["prep"]
    for k in ("ready", "cover", "ans", "cor"):
        check("[%s] scorul: %s e același cu și fără orfani" % (label, k), pa[k] == pc[k], (pa[k], pc[k]))
    check("[%s] scorul e un număr, nu NaN" % label, all(isinstance(pa[k], (int, float)) and pa[k] == pa[k] for k in ("ready", "cover", "ans", "cor")), pa)
    check("[%s] scadențele și porția de azi sunt aceleași (grile, orale, deschise, restanța rămasă, consumul, minutele)" % label, pa["due"] == pc["due"], (pa["due"], pc["due"]))
    check("[%s] scadențele nu conțin orfani" % label, not any(i.startswith(("zz-", "o-zz", "aio-77", "oop-99")) for f in "qox" for i in pa["due"][f]), pa["due"])
    check("[%s] „De repetat acum” e același" % label, pa["dueQ"] == pc["dueQ"], (pa["dueQ"], pc["dueQ"]))
    check("[%s] planul zilei e același (sarcini, minute, texte)" % label, pa["plan"] == pc["plan"], (pa["plan"], pc["plan"]))
    check("[%s] sarcinile bifate cu id orfan nu intră în plan" % label, not any(("k99" in t or "nomod" in t or "lot-2026-12-01" in t) for d in pa["plan"] for t in d["tasks"]), pa["plan"][0])
    check("[%s] statisticile modulelor sunt aceleași" % label, pa["mods"] == pc["mods"])
    for k in ("smart", "open", "diag", "mock", "gaps"):
        check("[%s] pick %s: aceeași dimensiune" % (label, k), pa[k] == pc[k] and isinstance(pa[k], int), (pa[k], pc[k]))
    same = [k for k in A["screens"] if A["screens"][k] == C["screens"][k]]
    diff = [k for k in A["screens"] if A["screens"][k] != C["screens"][k]]
    check("[%s] fiecare ecran (tab-uri și secțiunile din Studiu) arată la fel cu și fără orfani" % label, not diff, diff)
    check("[%s] ecranele de numere (Plan, Quiz, Oral, Progres) n-au NaN și undefined" % label, not any(("NaN" in t or "undefined" in t) for k, t in A["screens"].items() if k in ("tab plan", "tab quiz", "tab oral", "tab progress")), [k for k, t in A["screens"].items() if "NaN" in t or "undefined" in t])

TABS = ["plan", "quiz", "oral", "study", "progress", "jarvis"]
SEGS = ["sheets", "gaps", "intv", "gloss", "katas", "skel", "design", "patterns"]
async def broken(pg): return "Ceva n-a mers" in await pg.inner_text("#main")
async def screens(pg):
    """Textul fiecărui ecran, ca să se poată compara cu și fără orfani; îl și verifică să nu fi picat desenarea."""
    out, bad = {}, []
    for t in TABS:
        await pg.click('.tab[data-tab="%s"]' % t); await pg.wait_for_timeout(60)
        out["tab " + t] = await pg.inner_text("#main")
        if await broken(pg): bad.append(t)
    await pg.click('.tab[data-tab="study"]')
    for s in SEGS:
        await pg.click('button[data-a="seg"][data-seg="%s"]' % s); await pg.wait_for_timeout(40)
        out["seg " + s] = await pg.inner_text("#main")
        if await broken(pg): bad.append(s)
    return out, bad

PREP = """() => { const w = window.__prep, f = fn => { try { return fn(); } catch (e) { return 'ERR ' + e; } };
  const r = w.readiness(), d = w.dueToday(), ids = a => a.map(x => x.id);
  return { ready: r.ready, cover: r.cover, ans: r.ans, cor: r.cor,
    due: { q: ids(d.q), o: ids(d.o), x: ids(d.x), left: d.left, used: d.used, min: d.min },
    dueQ: f(() => ids(w.pickDue(20))),
    plan: f(() => w.genPlan().map(x => ({ id: x.id, when: x.when, tasks: x.tasks.map(t => t.id + '|' + t.min + '|' + t.text) }))),
    mods: f(() => window.PREP.modules.map(m => [m.id, w.modStats(m.id)])),
    smart: f(() => w.pickSmart(15).length), open: f(() => w.pickOpen(8).length), diag: f(() => w.pickDiag().length), mock: f(() => w.pickMock(25).length),
    gaps: f(() => w.gapList().length), mode: w.planMode() } }"""

async def sweep(b, st):
    ctx, pg = await new_page(b, st)
    await pg.goto(ART); await pg.wait_for_timeout(400)
    res = {"prep": await pg.evaluate(PREP)}
    res["screens"], res["bad"] = await screens(pg)
    res["errs"] = pg.errs
    res["pg"], res["ctx"] = pg, ctx
    return res

async def go_tasks(pg):
    """Atinge „Start” pe fiecare sarcină a zilei; nimic nu aruncă, ecranul nu pică."""
    n = await pg.evaluate("window.__prep.genPlan()[0].tasks.filter(t => t.go).length")
    bad = []
    for i in range(n):
        await pg.evaluate("() => { const u = window.__prep.ui(); u.run = null; u.tab = 'plan'; }")
        await pg.click('.tab[data-tab="plan"]'); await pg.wait_for_timeout(50)
        ids = await pg.evaluate("window.__prep.genPlan()[0].tasks.filter(t => t.go).map(t => t.id)")
        await pg.click('[data-a="go"][data-id="%s"]' % ids[i]); await pg.wait_for_timeout(120)
        if await broken(pg): bad.append(ids[i])
        # o sesiune pornită are doar itemi din catalog
        ok = await pg.evaluate("""() => { const u = window.__prep.ui(), P = window.PREP; if (!u.run) return true;
          const by = u.run.kind === 'mcq' || u.run.kind === 'open' ? P.mcq : P.oral; return u.run.items.every(it => by.some(q => q.id === (it.id || it))); }""")
        if not ok: bad.append(ids[i] + " (itemi necunoscuți în sesiune)")
    await pg.evaluate("() => { const u = window.__prep.ui(); u.run = null; u.tab = 'plan'; }")
    return n, bad

async def finish_session(pg):
    """Smart quiz, toate răspunsurile greșite, rezultat, „Reia greșelile”."""
    await pg.evaluate("() => { const u = window.__prep.ui(); u.run = null; u.result = null; u.tab = 'quiz'; }")
    await pg.click('.tab[data-tab="quiz"]'); await pg.wait_for_timeout(60)
    await pg.click('[data-a="mcq"][data-mode="smart"]'); await pg.wait_for_timeout(100)
    total = await pg.evaluate("window.__prep.ui().run.items.length")
    for i in range(total):
        pos = await pg.evaluate("""() => { const run = window.__prep.ui().run, it = run.items[run.i], q = window.PREP.mcq.find(x => x.id === it.id); return (it.ord.indexOf(q.a) + 1) % it.ord.length; }""")
        await pg.click('[data-a="ans"][data-pos="%d"]' % pos)
        await pg.click('[data-a="next"]')
    await pg.wait_for_timeout(150)
    res = await pg.evaluate("() => { const u = window.__prep.ui(); return u.result ? { wrong: u.result.wrong.length, n: u.result.items ? u.result.items.length : null } : null; }")
    redo = pg.locator('[data-a="redo-wrong"]')
    started = None
    if await redo.count():
        await redo.click(); await pg.wait_for_timeout(120)
        started = await pg.evaluate("() => { const r = window.__prep.ui().run; return r ? { n: r.items.length, ok: r.items.every(it => window.PREP.mcq.some(q => q.id === it.id)), title: r.title } : null; }")
    return total, res, started

async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        for maint in (False, True):
            label = "întreținere" if maint else "interviu"
            for kind in ("empty", "calm", "mixed"):
                lb = "%s/%s" % (label, kind)
                A = await sweep(b, state(True, maint, kind)); C = await sweep(b, state(False, maint, kind))
                await compare(lb, maint, A, C)
                if kind == "mixed": break
                await A["ctx"].close(); await C["ctx"].close()
            # sarcinile planului și o sesiune întreagă, în pagina cu orfani
            pg = A["pg"]
            n, bad = await go_tasks(pg)
            check("[%s] „Start” pe fiecare sarcină (%d) merge, cu itemi doar din catalog" % (label, n), n > 0 and not bad, bad)
            total, res, started = await finish_session(pg)
            check("[%s] o sesiune de Mix inteligent se termină cu rezultat" % label, total > 0 and res is not None, (total, res))
            check("[%s] „Reia greșelile” pornește doar cu grile din catalog, câte au fost greșite" % label, started is not None and started["ok"] and started["n"] == res["wrong"], (started, res))
            check("[%s] fără erori după sesiune" % label, not pg.errs, pg.errs)
            await pg.evaluate("() => { const u = window.__prep.ui(); u.run = null; u.result = null; }")
            await pg.click('.tab[data-tab="progress"]'); await pg.wait_for_timeout(100)
            check("[%s] Progres după sesiune: fără NaN" % label, "NaN" not in await pg.inner_text("#main"))
            if not maint: await state_cases(b, A["pg"])
            await A["ctx"].close(); await C["ctx"].close()

        # ---- certificarea rămasă cu id-uri orfane (starea ei stă în localStorage, nu în S) ----
        await seen_cases(b)
        await cert_cases(b)
        await pwa_cases(b)
        await b.close()
    print("\n%s" % ("ALL PASS" if not fails else "FAILED: " + ", ".join(fails)))
    raise SystemExit(1 if fails else 0)

async def state_cases(b, pg):
    """normalize, mergeState, prune și exportul / importul vechi al stării (textul din Progres) păstrează orfanii și nu strică restul."""
    orph_keys = ["zz-99", "aio-77", "oop-99", "zz-98"]
    r = await pg.evaluate("""([S, C]) => { const w = window.__prep, n = w.normalize(S), m = w.mergeState(w.normalize(S), w.normalize(C)), z = w.prune(Object.assign(w.normalize(S), { r: Date.now() + 1000 }));
      return { nq: Object.keys(n.q).sort(), mq: Object.keys(m.state.q).sort(), mp: Object.keys(m.state.p).length, pq: Object.keys(z.q).length + Object.keys(z.p).length + z.h.length, nh: n.h.length, mh: m.state.h.length }; }""", [state(True, False), state(False, False)])
    check("[stare] normalize păstrează intrările orfane (starea unui lot retras nu se pierde)", set(orph_keys) <= set(r["nq"]), r["nq"])
    check("[stare] mergeState păstrează orfanii și nu duplică istoricul", set(orph_keys) <= set(r["mq"]) and r["mh"] == r["nh"], r)
    check("[stare] un reset (r mai nou) curăță orfanii ca pe orice alt item", r["pq"] == 0, r)
    await pg.evaluate("() => { const u = window.__prep.ui(); u.run = null; u.result = null; }")
    await pg.click('.tab[data-tab="progress"]'); await pg.wait_for_timeout(100)
    await pg.click('[data-a="exp"]'); await pg.wait_for_timeout(100)
    exported = await pg.input_value("#exp-t") if await pg.locator("#exp-t").count() else await pg.inner_text("#exp-t")
    check("[stare] exportul progresului (textul) conține orfanii", all(i in exported for i in ("zz-99", "o-zz-9", "s-zz-nope", "k99")))
    ctx, d2 = await new_page(b, {"v": 1, "r": 0, "q": {}, "o": {}, "x": {}, "k": {}, "s": {}, "p": {}, "l": {}, "h": []})
    await d2.goto(ART); await d2.wait_for_timeout(300)
    await d2.click('.tab[data-tab="progress"]'); await d2.click('[data-a="imp"]'); await d2.fill("#imp-t", exported); await d2.click('[data-a="do-imp"]'); await d2.wait_for_timeout(300)
    got = await d2.evaluate("() => { const s = window.__prep.state(), r = window.__prep.readiness(); return { q: Object.keys(s.q).sort(), ans: r.ans, ready: r.ready }; }")
    ref = await pg.evaluate("() => { const r = window.__prep.readiness(); return { ans: r.ans, ready: r.ready }; }")
    check("[stare] importul textului aduce orfanii și aceleași numere", set(orph_keys) <= set(got["q"]) and got["ans"] == ref["ans"] and got["ready"] == ref["ready"], (got, ref))
    check("[stare] fără erori (stare)", not pg.errs and not d2.errs, pg.errs + d2.errs)
    await ctx.close()

async def seen_cases(b):
    """Butonul „Întrebări deschise” din Oral arată câte întrebări deschise ai văzut: doar cele care există (nu cele ale unui lot retras)."""
    base = {"v": 1, "r": 0, "q": {}, "o": {}, "x": {}, "k": {}, "s": {}, "p": {}, "l": {}, "h": [], "c": {"d": "", "h": 2, "m": 45, "t": T - DAY}}
    fresh_x = lambda **k: {"b": 5, "n": 3, "c": 3, "l": 2, "t": T - 60000, **k}      # răspuns de acum un minut, în cutia 5: nu e scadent
    withx = lambda x: {**base, "x": x}
    texts = {}
    for name, st in (("goală", withx({})), ("doar orfani", withx({"zz-88": fresh_x(), "zz-87": fresh_x()})), ("una reală", withx({"gil-01": fresh_x()})), ("una reală + orfani", withx({"gil-01": fresh_x(), "zz-88": fresh_x()}))):
        ctx, pg = await new_page(b, st)
        await pg.goto(ART); await pg.wait_for_timeout(300)
        await pg.click('.tab[data-tab="oral"]'); await pg.wait_for_timeout(80)
        texts[name] = " ".join((await pg.locator('[data-a="open"][data-f="smart"]').inner_text()).split())
        check("[văzute] (%s) fără erori" % name, not pg.errs and not await broken(pg), pg.errs)
        await ctx.close()
    check("[văzute] doar orfani: același buton ca pe o stare goală, fără „văzute”", texts["doar orfani"] == texts["goală"] and "văzute" not in texts["doar orfani"], texts)
    check("[văzute] o întrebare reală văzută se numără (1 văzute)", "1 văzute" in texts["una reală"], texts)
    check("[văzute] orfanii de lângă ea nu se adaugă", texts["una reală + orfani"] == texts["una reală"], texts)

def cert_state(**over):
    c = {"v": 1, "step": "q", "t0": T - 600000, "ids": {"q": ["zz-99", "aio-77"], "o": ["o-zz-9"], "s": ["s-zz-nope"]}, "res": {"q": None, "o": [], "s": []}, "done": 0}
    c.update(over); return c

async def cert_cases(b):
    sample = "window.claude = { use: async name => (name === 'sample' ? (async () => ({ text: '{}', truncated: false })) : null) };"
    async def open_cert(c):
        ctx, pg = await new_page(b, state(True, False), sample + "\nif (!localStorage.getItem('__c')) { localStorage.setItem('onapsis-cert-v1', %s); localStorage.setItem('__c', '1'); }" % json.dumps(json.dumps(c)))
        await pg.goto(ART); await pg.wait_for_timeout(400)
        await pg.click('.tab[data-tab="plan"]'); await pg.wait_for_timeout(100)
        return ctx, pg
    # 1) o certificare la pasul grilelor, ale cărei grile au dispărut: se completează cu grile din catalog, nu rămâne blocată
    ctx, pg = await open_cert(cert_state())
    check("[cert] o certificare cu grile dispărute se deschide fără erori", not pg.errs and not await broken(pg), pg.errs)
    await pg.evaluate("window.__prep.ui().tab = 'cert'; document.querySelector('.tab[data-tab=\"plan\"]').click();")
    await pg.click('[data-a="cert"]'); await pg.wait_for_timeout(150)
    ids = await pg.evaluate("window.__prep.ui().cert.ids")
    check("[cert] id-urile care nu mai există sunt scoase din certificarea în curs", not any(i.startswith(("zz-", "aio-77", "o-zz", "s-zz")) for k in ids for i in ids[k]), ids)
    cat = set(await pg.evaluate("window.PREP.mcq.map(q => q.id)"))
    check("[cert] grilele lipsă sunt înlocuite cu grile din catalog", len(ids["q"]) > 0 and all(i in cat for i in ids["q"]), ids)
    await pg.click('[data-a="cert-go"]'); await pg.wait_for_timeout(150)
    run = await pg.evaluate("() => { const r = window.__prep.ui().run; return r ? { kind: r.kind, n: r.items.length, cert: !!r.cert } : null; }")
    check("[cert] „Începe cu grilele” pornește secțiunea", run is not None and run["kind"] == "mcq" and run["cert"] and run["n"] == len(ids["q"]), (run, ids))
    check("[cert] fără erori", not pg.errs, pg.errs)
    await ctx.close()
    # 2) secțiunile orală și de cod: numărătoarea „n/total” nu include carduri care nu mai există
    real_o = ["o-gil-1", "o-gil-2"]
    c2 = cert_state(step="o", ids={"q": ["gil-01"], "o": real_o + ["o-zz-9"], "s": ["s-gil-bq", "s-zz-nope"]},
                    res={"q": {"n": 1, "c": 1, "per": {"gil": {"c": 1, "n": 1}}, "wrong": ["zz-99", "gil-02"]}, "o": [{"id": "o-gil-1", "p": 0.9}, {"id": "o-gil-2", "p": 0.9}], "s": []})
    ctx, pg = await open_cert(c2)
    await pg.click('[data-a="cert"]'); await pg.wait_for_timeout(150)
    st = await pg.inner_text('.cert-sec[data-s="o"] .cert-st')
    check("[cert] secțiunea orală: toate cardurile care există sunt făcute, deci nu mai e „în curs” (%s)" % st.strip(), "%" in st and "în curs" not in st, st)
    sc = await pg.evaluate("window.__prep.certScore(window.__prep.ui().cert.res)")
    check("[cert] scorul orfanilor din rezultate nu intră în module și goluri", all(not g["id"].startswith(("zz-", "o-zz", "s-zz")) for g in sc["gaps"]), sc["gaps"])
    check("[cert] fără erori (pas oral)", not pg.errs and not await broken(pg), pg.errs)
    await ctx.close()
    # 3) certificarea terminată, cu o greșeală la o grilă care nu mai există
    done = cert_state(step="done", done=T - 1000, ids={"q": ["gil-02", "zz-99"], "o": ["o-gil-1"], "s": ["s-gil-bq"]},
                      res={"q": {"n": 2, "c": 0, "per": {"gil": {"c": 0, "n": 1}}, "wrong": ["gil-02", "zz-99"]}, "o": [{"id": "o-gil-1", "p": 0.5}, {"id": "o-zz-9", "p": 0.1}], "s": [{"id": "s-gil-bq", "p": 0.5}, {"id": "s-zz-nope", "p": 0.1}]})
    ctx, pg = await open_cert(done)
    await pg.click('[data-a="cert"]'); await pg.wait_for_timeout(150)
    txt = await pg.inner_text("#main")
    check("[cert] rezultatul nu arată goluri pe id-uri care nu mai există", "zz-99" not in txt and "o-zz" not in txt and not await broken(pg) and "NaN" not in txt, txt[:300])
    btn = await pg.locator('[data-a="cert-redo-q"]').inner_text() if await pg.locator('[data-a="cert-redo-q"]').count() else ""
    check("[cert] „Reia grilele greșite” numără doar grilele care există (1)", "1 grile" in btn or "cele 1" in btn, btn)
    await pg.click('[data-a="cert-redo-q"]'); await pg.wait_for_timeout(150)
    n = await pg.evaluate("window.__prep.ui().run.items.length")
    check("[cert] și pornește exact cu ele", n == 1, n)
    check("[cert] fără erori (rezultat)", not pg.errs, pg.errs)
    await ctx.close()

# ---------------- PWA: IndexedDB real, jurnal cu evenimente orfane ----------------
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *a): pass

def serve():
    srv = ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=str(PWA_DIR)))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv

URL = "https://fake.test"; SECRET = "s3cret-" + "x" * 30
CORS = {"access-control-allow-origin": "*", "access-control-allow-headers": "authorization,content-type", "access-control-allow-methods": "GET,POST,OPTIONS"}
class FakeServer:
    """Contractul din server/ba_server/routers/events.py, în memorie (POST /events, GET /events)."""
    def __init__(self): self.events = []; self.ids = set(); self.codes = []
    async def handle(self, route):
        req = route.request
        if req.method == "OPTIONS": return await route.fulfill(status=204, headers=CORS)
        def ok(body, status=200):
            self.codes.append(status); return route.fulfill(status=status, headers=CORS, content_type="application/json", body=json.dumps(body))
        if req.headers.get("authorization") != "Bearer " + SECRET: return await ok({"detail": "unauthorized"}, 401)
        u = urlparse(req.url)
        if req.method == "POST" and u.path == "/events":
            acc, dup = [], []
            for e in json.loads(req.post_data)["events"]:
                if e["id"] in self.ids: dup.append(e["id"]); continue
                self.ids.add(e["id"]); self.events.append(e); acc.append(e["id"])
            return await ok({"accepted": acc, "duplicates": dup, "cursor": len(self.events), "epoch": "0"})
        if req.method == "GET" and u.path == "/events":
            q = parse_qs(u.query); after = int(q.get("after", ["0"])[0]); limit = int(q.get("limit", ["100"])[0])
            page = self.events[after:after + limit]
            return await ok({"events": page, "cursor": after + len(page), "more": after + len(page) < len(self.events), "epoch": "0"})
        return await route.fulfill(status=404, headers=CORS, body="{}")

ORPH_EVENTS = """async () => {
  const j = window.__prep.journal(), A = e => j.append(e);
  for (const id of ['zz-99', 'aio-77', 'oop-99']) { A({ type: 'answer', form: 'q', item: id, result: { ok: true }, points: ['zz:3'] }); A({ type: 'answer', form: 'q', item: id, result: { ok: false, pick: 2 }, points: ['zz:1'] }); }
  A({ type: 'answer', form: 'x', item: 'zz-88', result: { g: 2 } });
  A({ type: 'answer', form: 'o', item: 'o-zz-9', result: { p: 0.6, missed: [1], k: 3 }, text: 'card orfan' });
  A({ type: 'answer', form: 's', item: 's-zz-nope', result: { p: 0.5 } });
  A({ type: 'answer', form: 'k', item: 'k99', result: { s: 'solo' } });
  A({ type: 'guess', form: 'q', item: 'zz-99' });
  A({ type: 'plan', item: 'g2026-11-05-kata-k99', done: true });
  A({ type: 'plan', item: 'g2026-11-05-sheet-nomod', done: true });
  A({ type: 'lesson', item: 'nomod', n: 2 });
}"""
# o sesiune a lotului retras e istoric: rămâne (și cele 60 de secunde de azi se numără la buget), deci o pun și la dispozitivul de reper
REAL_EVENTS = """async () => { const w = window.__prep; w.updQ('gil-01', true); w.updQ('gil-01', true); w.updQ('gil-02', false);
  w.journal().append({ type: 'hist', row: { id: 'h-orph', ts: Date.now(), kind: 'mcq', mode: 'ids', title: 'Lot retras', n: 2, c: 1, dur: 60, ids: ['zz-99'] } }); }"""

async def pwa_cases(b):
    srv = serve(); base = "http://127.0.0.1:%d/" % srv.server_address[1]
    tmp = pathlib.Path(tempfile.mkdtemp(prefix="orph-")); fake = FakeServer()
    async def device():
        ctx = await b.new_context(viewport={"width": 360, "height": 740}, accept_downloads=True)
        await pin(ctx)
        await ctx.route(URL + "/**", fake.handle)
        pg = await ctx.new_page(); pg.errs = []
        pg.on("pageerror", lambda e: pg.errs.append("pageerror: " + str(e)))
        pg.on("console", lambda m: pg.errs.append(m.text) if m.type == "error" and "fonts" not in m.text and "Failed to load resource" not in m.text and "fake.test" not in m.text and "ERR_" not in m.text else None)
        await pg.route("**/fonts.*", lambda r: r.abort())
        await pg.goto(base); await pg.wait_for_timeout(500)
        return ctx, pg
    SUMMARY = "() => { const w = window.__prep, r = w.readiness(), s = w.state(), d = w.dueToday(); return { ready: r.ready, cover: r.cover, ans: r.ans, cor: r.cor, due: [d.q.length, d.o.length, d.x.length, d.left, d.used], q: Object.keys(s.q).sort(), plan: w.genPlan().map(x => x.tasks.map(t => t.id)) }; }"
    # dispozitiv cu doar itemi reali, ca reper
    ctxR, R = await device()
    await R.evaluate(REAL_EVENTS); await R.wait_for_timeout(200)
    ref = await R.evaluate(SUMMARY)
    # dispozitivul A: aceleași răspunsuri reale + evenimente orfane
    ctxA, A = await device()
    await A.evaluate(REAL_EVENTS); await A.evaluate(ORPH_EVENTS); await A.wait_for_timeout(300)
    sa = await A.evaluate(SUMMARY)
    check("[pwa] evenimentele orfane nu schimbă scorul, scadențele, porția și planul", all(sa[k] == ref[k] for k in ("ready", "cover", "ans", "cor", "due", "plan")), {k: ([(i, x, y) for i, (x, y) in enumerate(zip(sa[k], ref[k])) if x != y] if k == "plan" else (sa[k], ref[k])) for k in ("ready", "cover", "ans", "cor", "due", "plan") if sa[k] != ref[k]})
    check("[pwa] progresul orfanilor e în stare (revine dacă lotul revine)", {"zz-99", "aio-77", "oop-99"} <= set(sa["q"]), sa["q"])
    for t in TABS:
        await A.click('.tab[data-tab="%s"]' % t); await A.wait_for_timeout(80)
        if await broken(A): check("[pwa] ecranul %s se desenează" % t, False, await A.inner_text("#main"))
    await A.click('.tab[data-tab="study"]')
    for s in SEGS:
        await A.click('button[data-a="seg"][data-seg="%s"]' % s); await A.wait_for_timeout(50)
        if await broken(A): check("[pwa] secțiunea %s se desenează" % s, False)
    # export
    await A.click('.tab[data-tab="progress"]'); await A.wait_for_timeout(100)
    async with A.expect_download() as dl:
        await A.click('[data-a="jexp"]')
    path = tmp / "orph.json"; await (await dl.value).save_as(str(path))
    doc = json.loads(path.read_text(encoding="utf-8"))
    items = {e.get("item") for e in doc["events"]}
    check("[pwa] exportul păstrează evenimentele orfane (14 orfane + 3 reale + 1 sesiune)", {"zz-99", "aio-77", "oop-99", "o-zz-9", "s-zz-nope", "k99", "zz-88", "nomod", "g2026-11-05-kata-k99", "g2026-11-05-sheet-nomod"} <= items and doc["count"] == len(doc["events"]) == 18, (doc["count"], sorted(i for i in items if i)))
    n_export = doc["count"]
    msg = await A.inner_text("#jio-msg")
    check("[pwa] mesajul de export numără toate evenimentele", ("exportat: %d evenimente" % n_export) in msg, msg)
    # import pe un dispozitiv curat
    ctxB, B = await device()
    await B.click('.tab[data-tab="progress"]'); await B.wait_for_timeout(100)
    await B.set_input_files("#jimp-f", str(path)); await B.wait_for_timeout(600)
    msg = await B.inner_text("#jio-msg")
    check("[pwa] importul aduce toate evenimentele, orfane inclusiv", ("Importat: %d evenimente noi" % n_export) in msg, msg)
    sb = await B.evaluate(SUMMARY)
    check("[pwa] după import: aceeași stare, aceleași numere", sb == sa, (sb, sa))
    await B.set_input_files("#jimp-f", str(path)); await B.wait_for_timeout(400)
    check("[pwa] a doua oară nu adaugă nimic", ("Importat: 0 evenimente noi, %d erau deja aici" % n_export) in await B.inner_text("#jio-msg"), await B.inner_text("#jio-msg"))
    # sincronizare: A trimite, C primește
    async def connect(pg):
        await pg.click('.tab[data-tab="progress"]'); await pg.wait_for_timeout(100)
        await pg.fill("#srv-url", URL); await pg.fill("#srv-secret", SECRET)
        await pg.click('[data-a="srv-save"]'); await pg.wait_for_timeout(1200)
    await connect(A)
    check("[pwa] sincronizarea cu evenimente orfane ajunge la „La zi”", "La zi." in await A.inner_text("#jsync-l"), await A.inner_text("#jsync-l"))
    check("[pwa] serverul a primit toate evenimentele, fără refuz", len(fake.events) == n_export and all(c == 200 for c in fake.codes), (len(fake.events), fake.codes))
    ctxC, C = await device()
    await connect(C)
    sc = await C.evaluate(SUMMARY)
    check("[pwa] al doilea dispozitiv primește tot și are aceleași numere", sc == sa and "La zi." in await C.inner_text("#jsync-l"), (sc, sa))
    for pg_, nm in ((A, "A"), (B, "B"), (C, "C"), (R, "R")):
        check("[pwa] fără erori de consolă (%s)" % nm, not pg_.errs, pg_.errs)
    for c in (ctxR, ctxA, ctxB, ctxC): await c.close()
    srv.shutdown()

asyncio.run(main())
