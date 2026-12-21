# Ceasul livrării zilnice stă pe server, iar taskul de pe claude.ai pornește doar prin API

ADR 0007 a pus ceasul pe taskul programat de pe claude.ai, iar oprirea pe un comutator de pe server: cu livrarea oprită, rularea pornea oricum în fiecare zi, citea comutatorul și ieșea. Fiecare astfel de zi consuma o sesiune din abonament fără niciun rezultat, iar `/opreste` nu oprea de fapt nimic. Taskul nu are API de pauză, dar are un **trigger API**: `POST https://api.anthropic.com/v1/claude_code/routines/<trig_…>/fire`, cu un token per task generat în claude.ai/code/routines. Rularea pornită așa consumă tot abonamentul claude.ai, nu API plătit per token (platform.claude.com/docs/en/api/claude-code/routines-fire › tabelul de comparație, citit pe 21 decembrie 2026).

Hotărârea (21 decembrie 2026, cu Alex): taskul rămâne doar cu triggerul API, fără ceas propriu, iar ceasul trece pe server. O funcție Lambda separată (`TickFunction`, `ba_server/tick.py`), pornită de EventBridge Scheduler la 11:40, ora României, citește comutatorul. Cu livrarea oprită nu face nimic. Dacă un lot așteaptă răspuns, trimite ea amintirea, fără Claude. Altfel pornește taskul, o singură dată pe zi. Comutatorul din aplicație și `/opreste` / `/porneste` decid acum direct dacă pornește o sesiune.

## Considered Options

- **Taskul se pune singur pe pauză** (`update_trigger` cu `enabled=false` când vede livrarea oprită): o singură rulare irosită, dar `/porneste` nu l-ar mai putea reporni, deci livrarea ar rămâne oprită fără ca Alex să știe.
- **GitHub Actions cu `claude-code-action`**: workflow-ul se poate dezactiva prin API, dar rularea ar ieși din mediul cloud al repo-ului (credențialul de rețea, proxy-ul), iar skill-ul ar trebui rescris.
- **Ceasul pe server, taskul doar cu trigger API**: ales. O funcție mică în plus, gratuită (EventBridge Scheduler are 14 milioane de invocări gratuite pe lună); skill-ul rămâne aproape neschimbat.

## Consequences

- Taskul de pe claude.ai nu mai are ceas: Alex îi scoate programul și îi adaugă triggerul API. Adresa „Fire URL” și tokenul (`ROUTINE_FIRE_URL`, `ROUTINE_TOKEN`) le cere `deploy.sh`, amândouă sau niciuna, doar cu livrarea configurată; fără ele funcția ceasului nu se creează. Nu intră în repo.
- Amintirea pentru lotul în așteptare o trimite ceasul (`batch.remind`), nu rularea: zilele cu lot neacceptat nu mai pornesc nicio sesiune. Pașii 1 și 2 ai skill-ului rămân ca plasă de siguranță, pentru rularea de mână.
- Scheduler-ul livrează „cel puțin o dată” și reîncearcă de două ori; endpointul „fire” n-are cheie de idempotență. Ziua pornirii stă în documentul `tick` (`DLT`), luată înainte de apel și dată înapoi la eșec, deci nu pornesc două sesiuni în aceeași zi.
- Un eșec al pornirii (taskul pe pauză sau șters: 400; tokenul expirat: 401 / 403) îi ajunge lui Alex în Telegram, într-un rând, cu indiciul.
- Triggerul API e în research preview: forma lui se poate schimba. Dacă se schimbă, ceasul raportează eșecul în Telegram, iar livrarea se poate porni de mână („Run now” în claude.ai) până la reparație.
- ADR 0007 rămâne valabil, cu excepția consecinței „Taskul programat nu se poate opri din afara claude.ai”, înlocuită de aceasta.
