# Navigarea din testele de interfață. Bara are patru tab-uri (plan = Azi, ex = Exersează, study, progress); ecranele quiz, oral, jarvis se deschid din
# Exersează, iar set (Setări) din ultimul rând al Progresului. `tab(pg, ecran)` face atingerile pe care le-ar face Alex.
VIA = {"quiz": "ex", "oral": "ex", "jarvis": "ex", "set": "progress"}
# În timpul unei sesiuni tab-urile sunt ascunse (ieșirea e „×”): testele care sar din sesiune trimit atingerea direct tab-ului ascuns.
async def tap(pg, name):
    sel = '.tab[data-tab="%s"]' % name
    if await pg.evaluate("document.body.hasAttribute('data-run')"): await pg.evaluate("s => document.querySelector(s).click()", sel)
    else: await pg.click(sel)
async def tab(pg, name):
    await tap(pg, VIA.get(name, name))
    if name in VIA and await pg.evaluate("window.__prep.ui().tab") != name:      # o sesiune în curs se redeschide direct din tab
        if name in ("quiz", "oral", "jarvis") and await pg.evaluate("window.__prep.ui().tab") != "ex": await tap(pg, "ex")   # altă sesiune e deschisă: încă o atingere duce la listă
        if name == "quiz": return      # fără o sesiune de grile: lista Exersează, de unde pornesc „Mix inteligent”, diagnosticul, simularea
        await pg.click('#main [data-a="tab"][data-tab="%s"]' % name)

# ---------- Studiu ----------
# Lista modulelor și a referințelor (dacă tab-ul redeschide pagina la care ai rămas, încă o atingere duce la listă).
async def study(pg):
    await tap(pg, "study")
    if await pg.evaluate("window.__prep.ui().tab !== 'study' || !!window.__prep.ui().study.seg"): await tap(pg, "study")
# Pagina unui modul: fișa, grilele, cardurile, scheletele.
async def sheet(pg, mid):
    await study(pg); await pg.click('#st-list [data-a="open-sheet"][data-m="%s"]' % mid); await pg.wait_for_selector("#sheet-" + mid)
# Grilele sau cardurile unui modul pornesc de pe pagina lui. Tab-ul Exersează atins de două ori lasă deoparte sesiunea în curs.
async def practice(pg, mid, kind="mcq"):
    await sheet(pg, mid); await pg.click('#mod-ex [data-a="%s-mod"]' % kind)
# O pagină de referință, kata-urile, scheletele (din Exersează) sau golurile (din Progres; fără goluri rândul lipsește, deci pagina se deschide direct).
async def seg(pg, name):
    if name in ("katas", "skel"):
        await tap(pg, "ex")
        if await pg.evaluate("window.__prep.ui().tab") != "ex": await tap(pg, "ex")
    elif name == "gaps": await tap(pg, "progress")
    else: await study(pg)
    if name == "gaps" and not await pg.locator('#main [data-seg="gaps"]').count():
        await pg.evaluate("() => { const b = document.createElement('button'); b.dataset.a = 'seg'; b.dataset.seg = 'gaps'; document.querySelector('#main').append(b); b.click(); }"); return
    await pg.click('#main [data-a="seg"][data-seg="%s"]' % name)
