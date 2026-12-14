# Livrarea zilnică de grile (grile-zilnice, tichetul 07): Progres › Livrarea zilnică, cu un server fals pe https://srv.test.
# Secțiunea apare doar cu serverul configurat și contul `alex` (un alt cont, un secret refuzat sau fără server: nu apare și nu se cere
# nimic de la /delivery); arată starea, data ultimului lot (sau „încă niciunul”) și butonul „Oprește livrarea” / „Pornește livrarea”,
# care schimbă starea pe server (POST /delivery); cu un lot în așteptare (tichetul 09) arată și lotul, itemii nehotărâți și amintirile. Starea nu intră în S, în export sau în localStorage. Capturi la 360 px, light și dark.
import asyncio, json, pathlib
from playwright.async_api import async_playwright
ROOT = pathlib.Path(__file__).resolve().parent.parent
PAGE = (ROOT / "dist" / "pregatire-onapsis.html").as_uri()
SHOTS = ROOT / "shots"; SHOTS.mkdir(exist_ok=True)

SRV = "https://srv.test"
ALEX = "alex-secret-for-tests-0123456789abcdef-xyz"
IOANA = "ioana-secret-for-tests-0123456789abcdef-x"
ME = {
    ALEX: {"id": "alex", "name": "Alex", "address": "m", "profile": ""},
    IOANA: {"id": "ioana", "name": "Ioana", "address": "f", "profile": ""},
}
CORS = {"access-control-allow-origin": "*", "access-control-allow-headers": "authorization,content-type", "access-control-allow-methods": "POST,GET,OPTIONS"}

fails = []
def check(name, ok, extra=""):
    print(("PASS " if ok else "FAIL ") + name + (" " + str(extra) if extra and not ok else ""))
    if not ok: fails.append(name)

async def new_page(b, scheme="light"):
    ctx = await b.new_context(viewport={"width": 360, "height": 780}, color_scheme=scheme)
    pg = await ctx.new_page(); pg.errs = []
    pg.dlv = {"on": True, "last_batch": None, "pending": None}      # starea de pe serverul fals
    pg.reqs = []                                   # (metodă, cale, secret, corp) pentru /delivery
    pg.mode = {"v": "ok"}                          # ok | old | forbidden | down
    pg.on("pageerror", lambda e: pg.errs.append(str(e)))
    pg.on("console", lambda m: pg.errs.append(m.text) if m.type == "error" and "fonts" not in m.text and "Failed to load resource" not in m.text and "net::" not in m.text else None)
    await pg.route("**/fonts.*", lambda r: r.abort())

    async def srv(route):
        req = route.request
        if req.method == "OPTIONS":
            await route.fulfill(status=204, headers=CORS); return
        secret = (req.headers.get("authorization") or "").removeprefix("Bearer ")
        def reply(status, body): return route.fulfill(status=status, headers=CORS, content_type="application/json", body=json.dumps(body))
        if req.url.endswith("/me"):
            if secret in ME: await reply(200, ME[secret])
            else: await reply(401, {"detail": "unauthorized"})
            return
        if req.url.endswith("/delivery"):
            pg.reqs.append((req.method, secret, req.post_data))
            m = pg.mode["v"]
            if secret not in ME: await reply(401, {"detail": "unauthorized"}); return
            if m == "old": await reply(404, {"detail": "Not Found"}); return
            if m == "down": await route.abort(); return
            if m == "forbidden" or secret != ALEX: await reply(403, {"detail": "forbidden"}); return
            if req.method == "POST": pg.dlv["on"] = json.loads(req.post_data)["on"]
            await reply(200, pg.dlv); return
        await reply(404, {"detail": "Not Found"})
    await pg.route(SRV + "/**", srv)
    await pg.goto(PAGE); await pg.evaluate("localStorage.clear()"); await pg.reload(); await pg.wait_for_timeout(300)
    return ctx, pg

async def save(pg, secret):
    await pg.click('.tab[data-tab="progress"]'); await pg.wait_for_selector('#srv-url')
    await pg.fill('#srv-url', SRV); await pg.fill('#srv-secret', secret); await pg.click('[data-a="srv-save"]'); await pg.wait_for_timeout(400)

async def open_progress(pg):
    await pg.click('.tab[data-tab="plan"]'); await pg.click('.tab[data-tab="progress"]'); await pg.wait_for_timeout(350)

async def shot(pg, name):
    # Cardul, în ecranul de 360 px (derulat la el), ca să se vadă cu bara de jos și cu tema curentă.
    await pg.evaluate("document.querySelector('#dlv-card').scrollIntoView({block: 'center'})"); await pg.wait_for_timeout(150)
    await pg.screenshot(path=str(SHOTS / (name + ".png")))

async def has_card(pg): return await pg.query_selector('#dlv-card') is not None
async def state_text(pg): return (await pg.inner_text('#dlv-st')).strip()
async def button_text(pg): return (await pg.inner_text('[data-a="dlv-toggle"]')).strip()
async def overflow(pg): return await pg.evaluate("document.documentElement.scrollWidth > window.innerWidth + 1")

async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()

        # 1. Fără server: nicio secțiune, nicio cerere.
        ctx, pg = await new_page(b)
        await open_progress(pg)
        check("fără server: nu e secțiunea", not await has_card(pg))
        check("fără server: nicio cerere la /delivery", pg.reqs == [])
        text = await pg.inner_text('#main')
        check("fără server: nu apare textul livrării", "Livrarea zilnică" not in text)

        # 2. Contul alex: secțiunea apare, starea vine de la server.
        await save(pg, ALEX)
        await open_progress(pg)
        check("alex: secțiunea apare", await has_card(pg))
        check("alex: starea citită e „Pornită”", "Pornită" in await state_text(pg), await state_text(pg))
        check("alex: fără lot încă", "încă niciunul" in await pg.inner_text('#dlv-card'))
        check("alex: butonul oprește", await button_text(pg) == "Oprește livrarea", await button_text(pg))
        check("alex: GET cu secretul lui", ("GET", ALEX, None) in pg.reqs, pg.reqs)
        await shot(pg, "dlv-on-light")

        # 3. Butonul oprește: POST {"on": false}; apoi pornește.
        await pg.click('[data-a="dlv-toggle"]'); await pg.wait_for_timeout(350)
        check("oprire: POST cu on=false", any(r[0] == "POST" and json.loads(r[2]) == {"on": False} and r[1] == ALEX for r in pg.reqs), pg.reqs)
        check("oprire: starea de pe server s-a schimbat", pg.dlv["on"] is False)
        check("oprire: ecranul arată „Oprită”", "Oprită" in await state_text(pg), await state_text(pg))
        check("oprire: butonul pornește", await button_text(pg) == "Pornește livrarea", await button_text(pg))
        await shot(pg, "dlv-off-light")
        await pg.click('[data-a="dlv-toggle"]'); await pg.wait_for_timeout(350)
        check("pornire: starea de pe server", pg.dlv["on"] is True)
        check("pornire: ecranul arată „Pornită”", "Pornită" in await state_text(pg))

        # 4. O schimbare făcută din Telegram se vede la următoarea deschidere a tabului, cu data ultimului lot.
        pg.dlv.update({"on": False, "last_batch": "2026-12-14"})
        await open_progress(pg)
        check("Telegram → aplicație: oprită", "Oprită" in await state_text(pg), await state_text(pg))
        check("data ultimului lot, cu an", "14 dec 2026" in await pg.inner_text('#dlv-card'), await pg.inner_text('#dlv-card'))
        check("fără depășire pe lățime (360 px)", not await overflow(pg))

        # 4b. Un lot în așteptare (tichetul 09): apare cu data, itemii nehotărâți și numărul de amintiri; dispare când a fost hotărât.
        check("fără lot în așteptare: nu e rândul lotului", await pg.query_selector('#dlv-pending') is None)
        pg.dlv.update({"on": True, "pending": {"date": "2026-12-14", "pr": 42, "left": 2, "total": 3, "reminders": 1}})
        await open_progress(pg)
        pend = (await pg.inner_text('#dlv-pending')).strip() if await pg.query_selector('#dlv-pending') else ""
        check("lot în așteptare: rândul apare", pend.startswith("Lot în așteptare"), pend)
        check("lot în așteptare: data, itemii și amintirile", "14 dec 2026" in pend and "2 din 3 itemi" in pend and "1 din 3" in pend, pend)
        check("lot în așteptare: fără depășire pe lățime (360 px)", not await overflow(pg))
        await shot(pg, "dlv-pending-light")
        pg.dlv.update({"on": False, "pending": None})
        await open_progress(pg)
        check("lot hotărât: rândul dispare", await pg.query_selector('#dlv-pending') is None)

        # 5. Starea nu intră în S, în export sau în localStorage.
        state = await pg.evaluate("JSON.stringify(window.__prep.state())")
        check("starea livrării nu e în S", "last_batch" not in state and "dlv" not in state and "2026-12-14" not in state)
        ls = await pg.evaluate("JSON.stringify(Object.assign({}, localStorage))")
        check("starea livrării nu e în localStorage", "last_batch" not in ls and "2026-12-14" not in ls)
        check("serverul nu intră în brief/export: secretul nu e în S", ALEX not in state)

        # 6. Erori: server vechi (404), contul nu are drept (403), fără semnal la schimbare.
        pg.mode["v"] = "old"; await open_progress(pg)
        check("server vechi: mesaj clar, fără buton de comutare", "nu știe încă" in await pg.inner_text('#dlv-card') and await pg.query_selector('[data-a="dlv-toggle"]') is None)
        check("server vechi: buton de reîncercare", await pg.query_selector('[data-a="dlv-reload"]') is not None)
        pg.mode["v"] = "ok"; await pg.click('[data-a="dlv-reload"]'); await pg.wait_for_timeout(350)
        check("după reîncercare: starea apare", "Oprită" in await state_text(pg))
        pg.mode["v"] = "down"; await pg.click('[data-a="dlv-toggle"]'); await pg.wait_for_timeout(350)
        check("fără semnal la schimbare: mesaj, starea veche rămâne", "Nu am ajuns la server" in await pg.inner_text('#dlv-card') and "Oprită" in await state_text(pg))
        pg.mode["v"] = "forbidden"; await pg.click('[data-a="dlv-toggle"]'); await pg.wait_for_timeout(350)
        check("403: mesajul de drept", "Doar contul lui Alex" in await pg.inner_text('#dlv-card'))
        check("fără erori de consolă (alex)", not pg.errs, pg.errs)
        await ctx.close()

        # 7. Alt cont (Ioana): secțiunea lipsește, iar aplicația nici nu o cere.
        ctx, pg = await new_page(b)
        await save(pg, IOANA); await open_progress(pg)
        check("Ioana: nu e secțiunea", not await has_card(pg))
        check("Ioana: nicio cerere la /delivery", pg.reqs == [], pg.reqs)
        check("Ioana: fără erori de consolă", not pg.errs, pg.errs)
        # trecerea pe secretul lui Alex face secțiunea să apară, înapoi pe Ioana o ascunde
        await save(pg, ALEX); await open_progress(pg)
        check("Ioana → Alex: apare", await has_card(pg))
        await save(pg, IOANA); await open_progress(pg)
        check("Alex → Ioana: dispare", not await has_card(pg))
        await ctx.close()

        # 8. Secret refuzat de /me (cont necunoscut): fără secțiune.
        ctx, pg = await new_page(b)
        await save(pg, "wrong-secret-for-tests-0123456789abcdef-x"); await open_progress(pg)
        check("secret greșit: nu e secțiunea", not await has_card(pg))
        check("secret greșit: nicio cerere la /delivery", pg.reqs == [], pg.reqs)
        # ștergerea serverului ascunde secțiunea
        await save(pg, ALEX); await open_progress(pg)
        check("alex din nou: apare", await has_card(pg))
        await pg.click('[data-a="srv-del"]'); await pg.wait_for_timeout(300)
        check("server șters: dispare", not await has_card(pg))
        await ctx.close()

        # 9. Dark, 360 px.
        ctx, pg = await new_page(b, "dark")
        await save(pg, ALEX); await open_progress(pg)
        check("dark: secțiunea apare, fără depășire", await has_card(pg) and not await overflow(pg))
        await shot(pg, "dlv-on-dark")
        pg.dlv["on"] = False; await open_progress(pg)
        await shot(pg, "dlv-off-dark")
        pg.dlv.update({"on": False, "pending": {"date": "2026-12-14", "pr": 42, "left": 1, "total": 3, "reminders": 3}}); await open_progress(pg)
        check("dark: lot în așteptare, fără depășire", await pg.query_selector('#dlv-pending') is not None and not await overflow(pg))
        await shot(pg, "dlv-pending-dark")
        check("dark: fără erori de consolă", not pg.errs, pg.errs)
        await ctx.close(); await b.close()
    print("\n" + ("ALL PASS" if not fails else f"{len(fails)} FAIL: {fails}"))
    raise SystemExit(1 if fails else 0)

asyncio.run(main())
