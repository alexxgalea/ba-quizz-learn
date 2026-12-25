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
        await pg.click('#main [data-a="tab"][data-tab="%s"]' % name)
