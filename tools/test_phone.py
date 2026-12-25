# Regulile de interfață pe telefon (.scratch/redesign-telefon/spec.md): la 320 px (Display Zoom), 360, 375 și 393 px, cu zonele sigure simulate.
# Toate ecranele: fără derulare orizontală, bara cu patru tab-uri în ecran. Azi, Exersează, Progres, Setări: mărimea textului, ținte, o singură acțiune principală.
# Plus: tot ce pornea din vechile Plan, Grile, Oral, Jarvis pornește din cel mult două atingeri; cutiile 6–8 apar.
import asyncio, pathlib
from playwright.async_api import async_playwright
from nav import tab
ROOT = pathlib.Path(__file__).resolve().parent.parent
PAGE = (ROOT / "dist" / "app" / "index.html").as_uri()
SCREENS = ["plan", "ex", "quiz", "oral", "jarvis", "study", "progress", "set"]
RULED = ["plan", "ex", "progress", "set"]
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

async def new_page(b, w, h):
    ctx = await b.new_context(viewport={"width": w, "height": h}, has_touch=True, is_mobile=True)
    pg = await ctx.new_page(); pg.errs = []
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
            if t in RULED:
                r = await pg.evaluate(RULES)
                for k, what in (("small", "nothing under 13 px"), ("read", "paragraphs at least 16 px"), ("target", "targets at least 44 px"), ("input", "fields at least 16 px"), ("upper", "no uppercase labels")):
                    check(f"{w}px {t} ({state}): {what}", not r[k], r[k][:6])
                check(f"{w}px {t} ({state}): at most one main action", r["primary"] <= 1, r["primary"])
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
        await pg.click('.tab[data-tab="ex"]')
        for s in taps: await pg.click("#main " + s)
        got = await pg.evaluate(RUN); check(f"Exersează: {name} starts in {len(taps)} tap(s)", got.startswith(want), got)
    # sesiunea în curs: din alt tab, Exersează o redeschide; încă o atingere duce la listă, cu „Continuă” ca acțiune principală
    await pg.click('.tab[data-tab="study"]'); await pg.click('.tab[data-tab="ex"]')
    check("the running session reopens from the tab", await pg.locator('[data-a="open-reveal"]').count() == 1)
    await pg.click('.tab[data-tab="ex"]'); check("tapping the tab again shows the list, with Continuă", "Continuă" in await pg.inner_text("#main .cta"))
    await pg.click("#main .cta"); check("Continuă goes back to the session", await pg.locator('[data-a="open-reveal"]').count() == 1)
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

async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        await asyncio.gather(*(one(b, w, h) for w, h in [(320, 693), (360, 760), (375, 667), (393, 852)]), starts(b))
        await b.close()
    print("\nALL OK" if not fails else "\nFAILED: " + str(fails))
    raise SystemExit(1 if fails else 0)
asyncio.run(main())
