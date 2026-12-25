# Navigarea din testele de interfață. Bara are patru tab-uri (plan = Azi, ex = Exersează, study, progress); ecranele quiz, oral, jarvis se deschid din
# Exersează, iar set (Setări) din ultimul rând al Progresului. `tab(pg, ecran)` face atingerile pe care le-ar face Alex.
VIA = {"quiz": "ex", "oral": "ex", "jarvis": "ex", "set": "progress"}
async def tab(pg, name):
    await pg.click('.tab[data-tab="%s"]' % VIA.get(name, name))
    if name in VIA and await pg.evaluate("window.__prep.ui().tab") != name:      # o sesiune în curs se redeschide direct din tab
        if name in ("quiz", "oral", "jarvis") and await pg.evaluate("window.__prep.ui().tab") != "ex": await pg.click('.tab[data-tab="ex"]')   # altă sesiune e deschisă: încă o atingere duce la listă
        await pg.click('#main [data-a="tab"][data-tab="%s"]' % name)
