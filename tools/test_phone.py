# Regulile de interfață pe telefon (.scratch/redesign-telefon/spec.md): la 320 px (Display Zoom), 360, 375 și 393 px, cu zonele sigure simulate.
# Toate ecranele: fără derulare orizontală, bara cu patru tab-uri în ecran. Azi, Exersează, Progres, Setări: mărimea textului, ținte, o singură acțiune principală.
# Sesiunile (grile cu și fără cod, simulare, carduri orale, întrebări deschise, rezultate): aceleași reguli, tab-urile ascunse, „×”, „Pe larg”, butonul fix de jos.
# Plus: tot ce pornea din vechile Plan, Grile, Oral, Jarvis pornește din cel mult două atingeri; cutiile 6–8 apar.
import asyncio, pathlib
from playwright.async_api import async_playwright
from nav import tab, tap, study, seg, sheet, practice
ROOT = pathlib.Path(__file__).resolve().parent.parent
PAGE = (ROOT / "dist" / "app" / "index.html").as_uri()
SCREENS = ["plan", "ex", "oral", "jarvis", "study", "progress", "set"]
RULED = ["plan", "ex", "oral", "jarvis", "study", "progress", "set"]
PAGES = ["gloss", "patterns", "design", "intv", "behav", "tactics", "gaps"]      # paginile din Studiu, plus golurile (din Progres)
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
      const r = (e.type === 'checkbox' ? e.closest('label') : e).getBoundingClientRect(); if (r.height < 43.5 || r.width < 43.5) out.target.push(Math.round(r.width) + 'x' + Math.round(r.height) + ' ' + id(e));
      if (e.type !== 'checkbox' && /INPUT|SELECT|TEXTAREA/.test(e.tagName) && parseFloat(getComputedStyle(e).fontSize) < 16) out.input.push(e.id);
    });
  }
  out.primary = [...document.querySelectorAll('#main .cta')].filter(vis).length;
  return out; }"""

async def ruled(pg, tag):
    r = await pg.evaluate(RULES)
    for k, what in (("small", "nothing under 13 px"), ("read", "paragraphs at least 16 px"), ("target", "targets at least 44 px"), ("input", "fields at least 16 px"), ("upper", "no uppercase labels")):
        check(f"{tag}: {what}", not r[k], r[k][:6])
    check(f"{tag}: at most one main action", r["primary"] <= 1, r["primary"])

async def new_page(b, w, h, fakes=False):
    ctx = await b.new_context(viewport={"width": w, "height": h}, has_touch=True, is_mobile=True)
    if fakes: await ctx.add_init_script(path=str(ROOT / "tools" / "jarvis_fakes.js"))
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
STARTS = [("Mix inteligent", ['[data-a="mcq"][data-mode="smart"]'], "mcq:smart"), ("Test diagnostic", ['[data-mode="diag"]'], "mcq:diag"),
          ("Grile de repetat", ['[data-mode="due"]'], "mcq:due"), ("Simulare", ['[data-a="mcq"][data-mode="mock"]'], "mcq:mock"),
          ("Greșelile mele", ['[data-a="mcq"][data-mode="mistakes"]'], "mcq:mistakes"), 
          ("orale scadente", ['[data-tab="oral"]', '[data-a="oral"][data-f="due"]'], "oral:De repetat"), ("orale recomandate", ['[data-tab="oral"]', '[data-a="oral"][data-f="smart"]'], "oral:Recomandate"),
          ("Întrebări deschise", ['[data-a="open"]'], "open:")]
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
    await pg.click(".x"); await pg.click(".x"); await practice(pg, "docker"); at = await pg.inner_text(".q-id")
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
    for t, back in (("oral", "ex"), ("jarvis", "ex"), ("set", "progress")):
        await tab(pg, t); await pg.click("#main .back"); check(f"{t}: the back row leads to {back}", await pg.evaluate("window.__prep.ui().tab") == back)
    for t in ("progress", "oral"):
        await tab(pg, t); n = await pg.evaluate("[...document.querySelector('.boxes').querySelectorAll('.v')].map(e => +e.textContent)")
        check(f"{t}: oral boxes go up to 8, with the cards in 6, 7 and 8", len(n) == 9 and n[6:] == [1, 1, 1], n)
    check("no page errors", not pg.errs, pg.errs)
    await ctx.close()

# ---------- Studiu ----------
# Un modul cu desfășurări: totul deschis, codul de 36 de coloane încape, blocurile nu ies din pagină.
WIDE = "() => [...document.querySelectorAll('.sheet pre.code, details.pat pre.code')].filter(e => e.scrollWidth > e.clientWidth + 1 || e.getBoundingClientRect().right > innerWidth).map(e => e.textContent.slice(0, 40))"
async def studies(b, w, h):
    ctx, pg = await new_page(b, w, h); T = f"{w}px "
    ui = lambda x: pg.evaluate("window.__prep.ui()." + x)
    # lista: toate modulele, cel mai slab primul, Bonus la urmă; referințele dedesubt
    await pg.evaluate("""() => { const T = window.__prep; T.updQ(window.PREP.mcq.find(q => q.m === 'gil').id, true); window.PREP.mcq.filter(q => q.m === 'pytest').forEach(q => T.updQ(q.id, true)); }"""); await study(pg)
    order = await pg.eval_on_selector_all('#st-list [data-a="open-sheet"]', "els => els.map(e => e.dataset.m)")
    mods = await pg.evaluate("window.PREP.modules.map(m => [m.id, m.p])"); core = [m for m, p in mods if p < 4]
    check(T + "every module is in the list, the bonus ones last", sorted(order) == sorted(m for m, _ in mods) and set(order[:len(core)]) == set(core), order)
    check(T + "weakest first: the module answered right is last among the main ones, the barely started one just before it", order[len(core) - 2:len(core)] == ["gil", "pytest"], order[len(core) - 3:len(core)])
    refs = await pg.eval_on_selector_all('#st-list [data-a="seg"]', "els => els.map(e => e.querySelector('b').textContent)")
    check(T + "Referințe, under the modules", refs == ["Glosar", "Pattern-uri", "System design", "Formulări", "Comportamental", "Tactici"], refs)
    # căutarea: după nume, după textul fișei, fără diacritice; câmpul își păstrează focusul
    async def found(q):
        await pg.fill("#st-find", ""); await pg.type("#st-find", q)
        return await pg.eval_on_selector_all("#st-list .mr", "els => els.map(e => e.dataset.m || e.dataset.seg)")
    x = await found("gil"); check(T + "search by name puts that module first", x[:1] == ["gil"], x[:4])
    x = await found("useeffect"); check(T + "search in the sheet text finds React", "react" in x and "celery" not in x, x)
    x = await found("formulari"); check(T + "search without diacritics finds a reference", x == ["intv"], x)
    check(T + "typing keeps the focus in the field", await pg.evaluate("document.activeElement.id") == "st-find")
    await found("zzzz"); check(T + "nothing found: says so", "zzzz" in await pg.inner_text("#st-list")); await ruled(pg, T + "study, nothing found")
    await pg.fill("#st-find", "")
    # pagina modulului
    for mid in ("frontend", "gil", "behav"):
        await sheet(pg, mid); await ruled(pg, T + "module " + mid)
        await pg.click('[data-a="dz-all"]'); await ruled(pg, T + f"module {mid}, all open")
        sw = await pg.evaluate("document.documentElement.scrollWidth"); check(T + f"module {mid}, all open: no horizontal scroll", sw <= w, sw)
        wide = await pg.evaluate(WIDE); check(T + f"module {mid}: every code block fits", not wide, wide)
        await pg.click('[data-a="dz-all"]')
    await sheet(pg, "gil"); await pg.click('[data-a="to-ex"]'); check(T + "'La exerciții' brings the practice part on the screen", await pg.evaluate("(() => { const r = document.querySelector('#mod-ex h2').getBoundingClientRect(); return r.top >= 59 && r.top < innerHeight - 100; })()"))
    await pg.click('[data-a="mcq-mod"]'); check(T + "the module page starts its quizzes", (await pg.evaluate(RUN)).startswith("mcq:module"))
    await pg.click(".x"); await pg.click(".x"); check(T + "× comes back to the module page", await pg.locator("#sheet-gil").count() == 1)
    await pg.click('#mod-ex [data-a="oral-mod"]'); check(T + "and its cards", (await pg.evaluate(RUN)).startswith("oral:")); await pg.click(".x"); await pg.click(".x")
    await pg.click('#mod-ex [data-a="skel-mod"]'); await pg.click("#main .back"); check(T + "from the skeletons of a module, back leads to that module", await pg.locator("#sheet-gil").count() == 1)
    # paginile și drumul înapoi
    for p in PAGES:
        if p == "gaps": await pg.evaluate(SEED)
        await seg(pg, p); await ruled(pg, T + p)
        sw = await pg.evaluate("document.documentElement.scrollWidth"); check(T + f"{p}: no horizontal scroll", sw <= w, sw)
        if p in ("patterns", "gaps", "intv"):
            await pg.evaluate("document.querySelectorAll('#main details').forEach(d => { d.open = true; })"); await pg.wait_for_timeout(50); await ruled(pg, T + p + ", open")
            wide = await pg.evaluate(WIDE); check(T + f"{p}: every code block fits", not wide, wide)
        on = await pg.evaluate("document.querySelector('.tab[aria-current=page]').dataset.tab"); want = "progress" if p == "gaps" else "study"
        await pg.click("#main .back"); check(T + f"{p}: under the tab {want}, and back leads there", on == want and await ui("tab") == want and not (want == "study" and await ui("study.seg")), on)
    # fiecare tab își ține pagina: Studiu modulul, Exersează scheletul început; atins din nou, lista
    await sheet(pg, "redis"); await tab(pg, "plan"); await pg.click('.tab[data-tab="study"]'); check(T + "Studiu reopens the page it was on", await pg.locator("#sheet-redis").count() == 1)
    await pg.click('.tab[data-tab="study"]'); check(T + "tapped again, the list", await pg.locator("#st-find").count() == 1)
    await seg(pg, "skel"); await pg.click('[data-a="skel"] >> nth=0'); await pg.fill("[data-skel-code]", "x = 1"); await study(pg); await pg.click('.tab[data-tab="ex"]')
    check(T + "Exersează reopens the skeleton in progress, with its text", await pg.input_value("[data-skel-code]") == "x = 1")
    await pg.click('.tab[data-tab="ex"]'); check(T + "tapped again, the Exersează list", await ui("tab") == "ex")
    # din Progres, înapoi în Progres
    await tab(pg, "progress"); await pg.click('[data-a="open-sheet"] >> nth=0'); await pg.click("#main .back"); check(T + "a module opened from Progres leads back to Progres", await ui("tab") == "progress")
    # lista se redeschide unde era
    await study(pg); await pg.evaluate("scrollTo(0, 700)"); await pg.click('#st-list .mr[data-m="%s"]' % order[12]); await pg.click("#main .back"); y = await pg.evaluate("scrollY"); check(T + "back to the list keeps the place", y > 300, y)
    check(T + "studies: no page errors", not pg.errs, pg.errs)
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
    await practice(pg, await pg.evaluate("id => window.PREP.mcq.find(q => q.id === id).m", qid))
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
    await pg.click('[data-a="close-result"]'); check(f"{w}px: closing the result goes back where the session started", await pg.evaluate("window.__prep.ui().tab") == "study")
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
        await practice(pg, m, "oral"); await framed(pg, f"{w}px oral {m} (ask)", w, False)
        await pg.click('[data-a="oral-reveal"]'); await framed(pg, f"{w}px oral {m} (review)", w, True)
        check(f"{w}px oral {m}: the points have visible checkboxes", await pg.evaluate("[...document.querySelectorAll('.kp-i .check')].every(e => parseFloat(getComputedStyle(e).borderTopWidth) >= 1.5)"))
        await pg.click('[data-a="oral-save"]'); await pg.click(".x"); await pg.click(".x"); await ruled(pg, f"{w}px oral {m} result")
    check(f"{w}px sessions: no page errors", not pg.errs, pg.errs)
    await ctx.close()

# ---------- Jarvis, lecția, live coding, schelete, certificare ----------
# Textul din scheme, cum ajunge pe ecran; niciunul nu iese din desen și nu se calcă cu altul.
DG = """() => { const s = document.querySelector('#main svg.dg'); if (!s) return null; const R = s.getBoundingClientRect(), T = [...s.querySelectorAll('text')], k = R.width / s.viewBox.baseVal.width, bad = [];
  const B = T.map(t => [t.textContent, t.getBoundingClientRect()]);
  B.forEach(([a, r], i) => { if (r.left < Math.max(R.left, 0) - 1 || r.right > Math.min(R.right, innerWidth) + 1) bad.push('out: ' + a);
    B.slice(i + 1).forEach(([b, q]) => { if (r.left < q.right && q.left < r.right && r.top + 2 < q.bottom - 2 && q.top + 2 < r.bottom - 2) bad.push(a + ' x ' + b); }); });
  return { px: Math.min(...T.map(t => parseFloat(getComputedStyle(t).fontSize) * k)), bad }; }"""
async def rest(b, w, h):
    ctx, pg = await new_page(b, w, h, fakes=True); T = f"{w}px "; C = "window.__jarvisFakes.ctl"
    ev = pg.evaluate; ui = lambda x: ev("window.__prep.ui()." + x)
    async def flat(tag): sw = await ev("document.documentElement.scrollWidth"); check(tag + ": no horizontal scroll", sw <= w, sw); await ruled(pg, tag)
    async def tabs(): return await pg.locator(".tabs").is_visible()
    for m in await ev("Object.keys(window.PREP.diagrams)"):
        if m == "design": await seg(pg, "design")
        else: await sheet(pg, m)
        d = await ev(DG); check(T + f"diagram {m}: the text is at least 11 px on the screen, nothing overlaps", d and d["px"] >= 11 and not d["bad"], d)
    # live coding
    await seg(pg, "katas"); await flat(T + "live coding"); await pg.click('[data-a="kata"] >> nth=0'); await flat(T + "kata")
    await pg.click('[data-a="kata-hint"]'); await ev("document.querySelectorAll('#main details').forEach(d => { d.open = true; })"); await flat(T + "kata, open")
    await pg.click("#main .back"); check(T + "kata: back leads to the list", await pg.locator('[data-a="kata"]').count() > 1)
    # schelete
    await seg(pg, "skel"); await flat(T + "skeletons"); await pg.click('[data-a="skel-due"]'); await flat(T + "skeletons due"); await pg.click('[data-a="skel-all"]')
    await pg.click('[data-a="skel"] >> nth=0'); await flat(T + "skeleton (write)"); await pg.fill("[data-skel-code]", "x = 1"); await pg.click('[data-a="skel-done"]'); await flat(T + "skeleton (grade)")
    await pg.click("#main .back"); check(T + "skeleton: back leads to the list", await pg.locator('[data-a="skel"]').count() > 1)
    # certificarea: în curs și terminată
    await ev("""() => { const u = window.__prep.ui(), P = window.PREP, q = P.mcq.slice(0, 20).map(x => x.id), o = P.oral.slice(0, 6).map(c => c.id), s = P.skel.slice(0, 2).map(k => k.id);
      u.cert = { v: 1, id: 1, t: Date.now(), step: 'q', ids: { q, o, s }, res: { q: null, o: [], s: [] } }; }"""); await tab(pg, "ex"); await pg.click('#main [data-a="cert"]'); await flat(T + "certification"); check(T + "certification: one main action", await pg.locator("#main .cta").count() == 1)
    # Jarvis: pornirea, cu și fără cheie
    await tab(pg, "jarvis"); await flat(T + "jarvis, no key"); await pg.fill("#jv-key", "TESTKEY1234"); await pg.click('[data-a="jv-key-save"]'); await flat(T + "jarvis, ready")
    check(T + "jarvis: the lesson is the main action", await pg.locator("#main .cta").get_attribute("id") == "jv-rec")
    await ev("document.querySelectorAll('#main details').forEach(d => { d.open = true; })"); await pg.wait_for_timeout(50); await flat(T + "jarvis, all open")
    # interviul vorbit
    await pg.click('[data-a="jv-start"][data-mode="train"]'); await pg.wait_for_timeout(100); await ev(f"{C}.tool('next_card').then(() => 1)"); await pg.wait_for_timeout(80); await framed(pg, T + "interview", w, True)
    await pg.click('[data-a="jv-type"]'); await framed(pg, T + "interview, typing", w, True)
    await pg.click(".x"); check(T + "interview: one tap on × only asks", await pg.locator("#jv-orb").count() == 1); await framed(pg, T + "interview, × asked", w, True)
    await pg.click(".x"); await pg.wait_for_timeout(100); check(T + "interview: the second tap ends it, the tabs come back", await pg.locator('[data-a="jv-again"]').count() == 1 and await tabs()); await flat(T + "interview result")
    await pg.click('[data-a="jv-done"]'); check(T + "Gata leads back to Exersează", await ui("tab") == "ex")
    # lecția, pornită de pe pagina modulului
    await sheet(pg, "gil"); await pg.click('[data-a="listen"]'); await pg.wait_for_timeout(100)
    if await pg.locator("#jv-lesson").count() == 0: await pg.click("#jv-rec"); await pg.wait_for_timeout(100)
    for i in range(4):
        await ev(f"{C}.tool('next_chunk').then(() => 1)"); await ev(f"{C}.sound()"); await pg.wait_for_timeout(60); await framed(pg, T + f"lesson {i + 1}", w, True)
        await ev(f"{C}.emit({{ type: 'turnComplete' }})"); await ev(f"{C}.drain()")
    await pg.click("#jv-trd > summary"); await framed(pg, T + "lesson, transcript", w, True)
    await pg.click('[data-a="jv-mute"]'); await framed(pg, T + "lesson, muted", w, True); check(T + "muted: Vorbește is in the fixed bar", await pg.locator(".dock #jv-talk").count() == 1); await pg.click('[data-a="jv-mute"]')
    await pg.click('[data-a="jv-pause"]'); await framed(pg, T + "lesson, paused", w, True); check(T + "lesson paused: Reia is the main action", "Reia" in await pg.inner_text(".dock .cta"))
    await pg.click(".x"); await pg.click(".x"); await pg.wait_for_timeout(100); check(T + "lesson: × twice ends it", await pg.locator('[data-a="jv-again"]').count() == 1 and await tabs()); await flat(T + "lesson result")
    await pg.click('[data-a="jv-done"]'); check(T + "Gata leads back to the module the lesson started from", await pg.locator("#sheet-gil").count() == 1)
    check(T + "rest: no page errors", not pg.errs, pg.errs)
    await ctx.close()

async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        await asyncio.gather(*(one(b, w, h) for w, h in [(320, 693), (360, 760), (375, 667), (393, 852)]), starts(b), *(sessions(b, w, h) for w, h in [(320, 693), (393, 852)]), *(rest(b, w, h) for w, h in [(320, 693), (393, 852)]), *(studies(b, w, h) for w, h in [(320, 693), (393, 852)]))
        await b.close()
    print("\nALL OK" if not fails else "\nFAILED: " + str(fails))
    raise SystemExit(1 if fails else 0)
asyncio.run(main())
