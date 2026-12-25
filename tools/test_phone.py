# Regulile de interfață pe telefon (.scratch/redesign-telefon/spec.md): la 320 px (Display Zoom), 360, 375 și 393 px, cu zonele sigure simulate.
# Toate ecranele: fără derulare orizontală, bara cu patru tab-uri în ecran. Azi, Exersează, Progres, Setări: mărimea textului, ținte, o singură acțiune principală.
# Sesiunile (grile cu și fără cod, simulare, carduri orale, întrebări deschise, rezultate): aceleași reguli, tab-urile ascunse, „×”, „Pe larg”, butonul fix de jos.
# Plus: tot ce pornea din vechile Plan, Grile, Oral, Jarvis pornește din cel mult două atingeri; cutiile 6–8 apar.
import asyncio, pathlib
from playwright.async_api import async_playwright
from nav import tab, tap
ROOT = pathlib.Path(__file__).resolve().parent.parent
PAGE = (ROOT / "dist" / "app" / "index.html").as_uri()
SCREENS = ["plan", "ex", "quiz", "oral", "jarvis", "study", "progress", "set"]
RULED = ["plan", "ex", "quiz", "oral", "progress", "set"]
fails = []
def check(name, ok, extra=""):
    print(("PASS " if ok else "FAIL ") + name + (" " + str(extra) if extra and not ok else ""))
    if not ok: fails.append(name)

RULES = """() => {
  const out = { small: [], read: [], target: [], input: [], upper: [], primary: 0 };
  const vis = e => { const r = e.getBoundingClientRect(); return r.width > 0 && r.height > 0; };
  const roots = [document.querySelector('#main'), document.querySelector('.tabs')], id = e => (e.className || e.tagName) + ' „' + e.textContent.trim().slice(0, 30) + '”';
  for (const root of roots) {
    const w = document.createTreeWalker(root, NodeFilter.SHOW_TEXT);
    while (w.nextNode()) {
      const e = w.currentNode.parentElement; if (!w.currentNode.data.trim() || !vis(e) || e.closest('pre, code, svg, option')) continue;
      const cs = getComputedStyle(e), px = parseFloat(cs.fontSize);
      if (px < 13) out.small.push(px + ' ' + id(e));
      if (cs.textTransform === 'uppercase') out.upper.push(id(e));
      if (e.closest('p:not(.xs)') && !e.closest('.xs') && px < 16) out.read.push(px + ' ' + id(e));
    }
    root.querySelectorAll('button, select, summary, a, input, textarea').forEach(e => {
      if (!vis(e) || e.classList.contains('term')) return;
      const r = e.getBoundingClientRect(); if (r.height < 43.5 || r.width < 43.5) out.target.push(Math.round(r.width) + 'x' + Math.round(r.height) + ' ' + id(e));
      if (/INPUT|SELECT|TEXTAREA/.test(e.tagName) && parseFloat(getComputedStyle(e).fontSize) < 16) out.input.push(e.id);
    });
  }
  out.primary = [...document.querySelectorAll('#main .cta')].filter(vis).length;
  return out; }"""

async def ruled(pg, tag):
    r = await pg.evaluate(RULES)
    for k, what in (("small", "nothing under 13 px"), ("read", "paragraphs at least 16 px"), ("target", "targets at least 44 px"), ("input", "fields at least 16 px"), ("upper", "no uppercase labels")):
        check(f"{tag}: {what}", not r[k], r[k][:6])
    check(f"{tag}: at most one main action", r["primary"] <= 1, r["primary"])

async def new_page(b, w, h):
    ctx = await b.new_context(viewport={"width": w, "height": h}, has_touch=True, is_mobile=True)
    pg = await ctx.new_page(); pg.errs = []; pg.set_default_timeout(6000)
    pg.on("pageerror", lambda e: pg.errs.append(str(e)))
    await pg.route("**/fonts.*", lambda r: r.abort())
    cdp = await ctx.new_cdp_session(pg)
    await cdp.send("Emulation.setSafeAreaInsetsOverride", {"insets": {"top": 59, "bottom": 34, "left": 0, "right": 0}})
    await pg.goto(PAGE); await pg.wait_for_timeout(300)
    return ctx, pg

# Câteva răspunsuri, ca Progresul să aibă module slabe, goluri, cutii mari și greșeli.
SEED = """() => { const T = window.__prep, P = window.PREP;
  P.mcq.slice(0, 40).forEach((q, i) => T.updQ(q.id, i % 3 > 0));
  const s = T.state(), t = Date.now() - 864e5 * 90;
  P.oral.slice(0, 3).forEach((c, i) => { s.o[c.id] = { b: 6 + i, n: 7, c: 7, l: 1, t, k: c.k.length, mc: i ? {} : { 0: 2 }, m: i ? [] : [0] }; });
  s.h = [{ id: 'h1', ts: t, kind: 'mcq', mode: 'smart', title: 'Mix inteligent', n: 15, c: 9, dur: 600 }, { id: 'h2', ts: t + 9e6, kind: 'mcq', mode: 'smart', title: 'GIL & threads + asyncio + pytest avansat', n: 15, c: 12, dur: 600 }];
  T.setState(s); }"""

async def one(b, w, h):
    ctx, pg = await new_page(b, w, h)
    tabs = await pg.evaluate("(w) => [...document.querySelectorAll('.tab')].map(t => { const r = t.getBoundingClientRect(); return [t.textContent.trim(), r.left >= 0 && r.right <= w && r.height >= 44]; })", w)
    check(f"{w}px: the bar has Azi, Exersează, Studiu, Progres, all on the screen", tabs == [["Azi", True], ["Exersează", True], ["Studiu", True], ["Progres", True]], tabs)
    for state in ("gol", "cu progres"):
        if state == "cu progres": await pg.evaluate(SEED)
        for t in SCREENS:
            await tab(pg, t)
            if t == "progress" and state == "cu progres": await pg.click('[data-a="prog-all"]')
            sw = await pg.evaluate("document.documentElement.scrollWidth")
            check(f"{w}px {t} ({state}): no horizontal scroll", sw <= w, sw)
            if t in RULED: await ruled(pg, f"{w}px {t} ({state})")
            if t == "progress" and state == "cu progres": await pg.click('[data-a="prog-all"]')
    await tab(pg, "study"); await pg.evaluate("scrollTo(0, 400)"); await pg.wait_for_timeout(100)
    top = await pg.evaluate("(() => { const s = document.querySelector('.sbar').getBoundingClientRect(); return s.top === 0 && s.height === 59; })()")
    check(f"{w}px: the status bar area stays covered when scrolled", top)
    check(f"{w}px: no page errors", not pg.errs, pg.errs)
    await ctx.close()

# (eticheta, atingerile de după „Exersează”, ce trebuie să fie pe ecran)
RUN = "(() => { const r = window.__prep.ui().run; return r ? r.kind + ':' + (r.mode || r.title) : ''; })()"
STARTS = [("Mix inteligent", ['[data-a="mcq"][data-mode="smart"]'], "mcq:smart"), ("Test diagnostic", ['[data-tab="quiz"]', '[data-mode="diag"]'], "mcq:diag"),
          ("De repetat, grile", ['[data-tab="quiz"]', '[data-mode="due"]'], "mcq:due"), ("Simulare", ['[data-a="mcq"][data-mode="mock"]'], "mcq:mock"),
          ("Greșelile mele", ['[data-a="mcq"][data-mode="mistakes"]'], "mcq:mistakes"), ("grile pe un modul", ['[data-tab="quiz"]', '[data-a="mcq-mod"][data-m="gil"]'], "mcq:module"),
          ("orale scadente", ['[data-tab="oral"]', '[data-a="oral"][data-f="due"]'], "oral:De repetat"), ("orale recomandate", ['[data-tab="oral"]', '[data-a="oral"][data-f="smart"]'], "oral:Recomandate"),
          ("orale pe un modul", ['[data-tab="oral"]', '[data-a="oral-mod"][data-m="gil"]'], "oral:"), ("Întrebări deschise", ['[data-a="open"]'], "open:")]
async def starts(b):
    ctx, pg = await new_page(b, 320, 693); await pg.evaluate(SEED)
    await pg.evaluate("() => { const T = window.__prep, s = T.state(); Object.values(s.q).forEach(e => { e.t -= 864e5 * 90; }); T.setState(s); }")   # tot ce s-a răspuns e scadent
    for name, taps, want in STARTS:
        if name == "orale scadente": await pg.evaluate("() => { const T = window.__prep, s = T.state(); s.q = {}; T.setState(s); }")   # altfel grilele restante ocupă tot plafonul zilei
        await pg.evaluate("() => { const u = window.__prep.ui(); u.run = null; u.result = null; u.tab = 'plan'; }")
        await tap(pg, "ex")
        for s in taps: await pg.click("#main " + s)
        got = await pg.evaluate(RUN); check(f"Exersează: {name} starts in {len(taps)} tap(s)", got.startswith(want), got)
    # din sesiune se poate ieși doar cu „×” sau în fișa modulului; de acolo, Exersează redeschide sesiunea
    await pg.click(".x"); await pg.click(".x"); await tab(pg, "quiz"); await pg.click('[data-a="mcq-mod"][data-m="docker"]'); at = await pg.inner_text(".q-id")
    await pg.click('.ctx [data-a="open-sheet"]'); check("the module sheet opens from a session, with the tabs back", await pg.locator(".tabs").is_visible())
    await pg.click('.tab[data-tab="ex"]'); check("the running session reopens from the tab, on the same question", await pg.inner_text(".q-id") == at)
    await pg.click(".x"); await pg.click(".x"); check("× closes it", await pg.evaluate("window.__prep.ui().run") is None)
    await pg.evaluate("() => { window.__prep.ui().run = null; }")
    for name, sel, probe in [("Jarvis", '[data-tab="jarvis"]', "#jv-build"), ("Live coding", '[data-seg="katas"]', '[data-a="kata"]'), ("Schelete", '[data-seg="skel"]', '[data-a="skel"]')]:
        await pg.click('.tab[data-tab="study"]'); await pg.click('.tab[data-tab="ex"]'); await pg.click("#main " + sel)
        check(f"Exersează: {name} opens in one tap", await pg.locator(probe).count() > 0)
    await pg.click('.tab[data-tab="ex"]'); await pg.click('#main [data-a="cert"]')
    check("Certificare answers in one tap (fără server cere AI)", "Certificarea" in await pg.inner_text("#toast"))
    await tab(pg, "progress"); check("no sync problem, no badge on the Setări row", not await pg.locator("#set-warn").is_visible())
    for t, back in (("quiz", "ex"), ("oral", "ex"), ("jarvis", "ex"), ("set", "progress")):
        await tab(pg, t); await pg.click("#main .back"); check(f"{t}: the back row leads to {back}", await pg.evaluate("window.__prep.ui().tab") == back)
    for t in ("progress", "oral"):
        await tab(pg, t); n = await pg.evaluate("[...document.querySelector('.boxes').querySelectorAll('.v')].map(e => +e.textContent)")
        check(f"{t}: oral boxes go up to 8, with the cards in 6, 7 and 8", len(n) == 9 and n[6:] == [1, 1, 1], n)
    check("no page errors", not pg.errs, pg.errs)
    await ctx.close()

# ---------- sesiunile ----------
# Cadrul: fără tab-uri, „×” rămâne sus la derulare, butonul fix stă deasupra zonei sigure și nu acoperă sfârșitul textului.
FRAME = """() => { const vis = e => !!e && e.getBoundingClientRect().height > 0, q = s => document.querySelector(s);
  scrollTo(0, 1e6); const d = q('#main .dock'), x = q('#main .x').getBoundingClientRect();
  const texts = [...document.querySelectorAll('#main > *:not(.dock)')].filter(vis), last = Math.max(...texts.map(e => e.getBoundingClientRect().bottom));
  const b = d && [...d.querySelectorAll('button')].map(e => e.getBoundingClientRect().bottom);
  const out = { tabs: vis(q('.tabs')), x: x.top >= 59 && x.bottom < 140, over: d ? last - d.getBoundingClientRect().top : 0, safe: d ? innerHeight - Math.max(...b) : 34, sw: document.documentElement.scrollWidth };
  scrollTo(0, 0); return out; }"""
async def framed(pg, tag, w, dock):
    f = await pg.evaluate(FRAME)
    check(f"{tag}: the tabs are hidden", not f["tabs"]); check(f"{tag}: × stays on screen when scrolled", f["x"], f)
    check(f"{tag}: " + ("the fixed button" if dock else "no fixed button"), (await pg.locator("#main .dock").count() == 1) == dock)
    check(f"{tag}: the button doesn't cover the text and respects the safe area", f["over"] <= 0 and f["safe"] >= 34, f)
    check(f"{tag}: no horizontal scroll", f["sw"] <= w, f["sw"])
    await ruled(pg, tag)

async def show(pg, qid):                         # deschide grila `qid` din sesiunea pe modulul ei
    await pg.evaluate("() => { const u = window.__prep.ui(); u.run = null; u.result = null; u.tab = 'plan'; }")
    await tab(pg, "quiz"); await pg.click('[data-a="mcq-mod"][data-m="%s"]' % await pg.evaluate("id => window.PREP.mcq.find(q => q.id === id).m", qid))
    await pg.evaluate("id => { const r = window.__prep.ui().run; r.i = r.items.findIndex(i => i.id === id); }", qid); await pg.keyboard.press("c")
async def choose(pg, qid, right):
    await pg.evaluate("([id, right]) => { const r = window.__prep.ui().run, ord = r.items[r.i].ord; document.querySelectorAll('.opt')[ord.findIndex(o => (o === 0) === right)].click(); }", [qid, right])
    await pg.wait_for_timeout(350)
# Câmpurile explicației care nu se văd în #fb (după începutul textului lor); `gr` = variantele greșite
MISSING = """id => { const x = window.PREP.expl[id], n = t => String(t).replace(/[^\\p{L}\\p{N}]/gu, '').toLowerCase(), have = n(document.querySelector('#fb').textContent), out = [];
  const add = (k, t) => { if (t && !have.includes(n(String(t).split('\\n').find(l => n(l) && !l.startsWith('```'))).slice(0, 24))) out.push(k); };
  ['scurt', 'scop', 'mec', 'pas', 'apl', 'p', 'an', 'ex', 'leg', 'lim', 'intv', 'ver', 'verR'].forEach(k => add(k, x[k]));
  Object.entries(x.gr).forEach(([i, t]) => { if (+i) add('gr' + i, t); }); (x.voc || []).forEach(v => { add('voc', v.t); add('voc', v.d); }); (x.steps || []).forEach(s => add('steps', s)); (x.read || []).forEach(r => add('read', r.t));
  return out; }"""

async def sessions(b, w, h):
    ctx, pg = await new_page(b, w, h)
    ids = await pg.evaluate("""() => { const P = window.PREP, f = (n, c) => P.mcq.find(q => P.expl[q.id] && !!P.expl[q.id].p === n && !!q.code === c && P.expl[q.id].ver).id; return { 'old form': f(false, false), 'old form, code': f(false, true), 'new form': f(true, false), 'new form, code': f(true, true) }; }""")
    for name, qid in ids.items():
        tag = f"{w}px {name} {qid}"
        await show(pg, qid); await framed(pg, tag + " (ask)", w, False)
        await choose(pg, qid, False); await framed(pg, tag + " (answered)", w, True)
        n = await pg.evaluate("[...document.querySelectorAll('#fb .xp-h')].map(e => e.textContent)")
        check(f"{tag}: after a wrong answer, the main idea and the chosen option only", len(n) == 1 and n[0].startswith("De ce nu „") and await pg.locator("#fb .xp-lead").count() == 1, n)
        check(f"{tag}: the button says Mai departe", "Mai departe" in await pg.inner_text(".dock .cta"))
        await pg.click('#fb >> text="Pe larg"')
        for a in ("xp-intv", "xp-ver"): await pg.click(f'[data-a="{a}"]')
        miss = await pg.evaluate(MISSING, qid); check(f"{tag}: „Pe larg” has every field of the explanation", not miss, miss)
        await framed(pg, tag + " (pe larg)", w, True)
        await show(pg, qid); await choose(pg, qid, True)
        check(f"{tag}: after a right answer, only the main idea", await pg.locator("#fb .xp-h").count() == 0 and await pg.locator("#fb .xp-lead").count() == 1)
    await pg.click(".x"); await pg.wait_for_timeout(50); await framed(pg, f"{w}px × asked", w, True); await pg.click(".x")
    check(f"{w}px: × twice ends the session, tabs come back", await pg.locator(".score").count() == 1 and await pg.locator(".tabs").is_visible()); await ruled(pg, f"{w}px quiz result")
    await pg.click('[data-a="close-result"]'); check(f"{w}px: closing the result goes back where the session started", await pg.evaluate("window.__prep.ui().tab") == "quiz")
    # simularea: navigarea între întrebări e strânsă
    await tab(pg, "ex"); await pg.click('[data-a="mcq"][data-mode="mock"]'); await framed(pg, f"{w}px mock", w, True)
    await pg.click("#main summary"); await framed(pg, f"{w}px mock, all questions", w, True)
    await pg.click('[data-a="jump"][data-i="4"]'); check(f"{w}px mock: jumps to question 5", await pg.evaluate("window.__prep.ui().run.i") == 4)
    await pg.click(".x"); await pg.click(".x"); check(f"{w}px: × without an answer goes back to Exersează", await pg.evaluate("window.__prep.ui().tab") == "ex")
    # întrebare deschisă
    await pg.click('[data-a="open"]'); await framed(pg, f"{w}px open (ask)", w, True)
    await pg.click('[data-a="open-reveal"]'); await pg.wait_for_timeout(350); await framed(pg, f"{w}px open (review)", w, True)
    check(f"{w}px open: the grades are in the fixed bar", await pg.locator('.dock [data-a="open-grade"]').count() == 3)
    await pg.click('[data-g="1"]'); await pg.click(".x"); await pg.click(".x"); await ruled(pg, f"{w}px open result")
    # card oral, fără AI și cu cod
    for m in ("gil", "fedebug"):
        await tab(pg, "ex"); await tab(pg, "oral"); await pg.click(f'[data-a="oral-mod"][data-m="{m}"]'); await framed(pg, f"{w}px oral {m} (ask)", w, False)
        await pg.click('[data-a="oral-reveal"]'); await framed(pg, f"{w}px oral {m} (review)", w, True)
        check(f"{w}px oral {m}: the points have visible checkboxes", await pg.evaluate("[...document.querySelectorAll('.kp-i .check')].every(e => parseFloat(getComputedStyle(e).borderTopWidth) >= 1.5)"))
        await pg.click('[data-a="oral-save"]'); await pg.click(".x"); await pg.click(".x"); await ruled(pg, f"{w}px oral {m} result")
    check(f"{w}px sessions: no page errors", not pg.errs, pg.errs)
    await ctx.close()

async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        await asyncio.gather(*(one(b, w, h) for w, h in [(320, 693), (360, 760), (375, 667), (393, 852)]), starts(b), *(sessions(b, w, h) for w, h in [(320, 693), (393, 852)]))
        await b.close()
    print("\nALL OK" if not fails else "\nFAILED: " + str(fails))
    raise SystemExit(1 if fails else 0)
asyncio.run(main())
