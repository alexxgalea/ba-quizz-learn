# Pașii „doar cu serverul”

Se fac când rularea are adresa serverului și secretul livrării; altfel se sar și PR-ul spune „fără server”. Toate cererile poartă `Authorization: Bearer <secretul livrării>` (îl pune proxy-ul mediului taskului, ca credențial de rețea pentru adresa serverului; nu se scrie în fișiere, în comenzi vizibile în PR sau în mesaje, și nu-l ceri nimănui; un `401` de la server înseamnă că credențialul lipsește sau e greșit, iar rularea e eșec) și corp JSON. Contractul complet: `server/README.md`. Ce există azi și ce vine:

| Pas | Endpoint | Stare |
|---|---|---|
| Comutatorul (pasul 1) | `GET /delivery` → `{ "on": true, "last_batch": "AAAA-LL-ZZ" \| null, "pending": { "date", "pr", "left", "total", "reminders" } \| null }` | există (tichetele 07 și 09) |
| Lotul în așteptare, amintirea (pasul 2) | `POST /delivery/reminder` (fără corp) | există (tichetul 09) |
| Lista „de refăcut” (pasul 4) | `GET /delivery/redo` → `{ "items": [{ "id", "fel", "date", "reason" }] }`; `POST /delivery/redo/clear` cu `{ "ids": [...] }` | există (tichetul 08) |
| Trimiterea lotului (pasul 13) | `POST /delivery/batch` cu `{ "date", "pr", "items": [{ "id", "fel", "text", "old"?, "files" }] }` | există (tichetul 08) |
| Eșecul | `POST /delivery/failure` cu `{ "message": "<un rând>" }` | există (tichetul 08) |
| „Nimic de făcut” și oprirea (pasul 4) | `POST /delivery/nothing` cu `{ "reason": "<motivul din comandă>" }` | există (tichetul 09) |

## Lotul în așteptare: amintirea (pasul 2)

Cât un lot n-a primit răspuns, nu faci altul: `POST /delivery/reminder`, fără corp. Serverul hotărăște singur ce trimite (cel mult un mesaj pe zi, ora României; la a treia amintire oprește livrarea), tu doar citești răspunsul:

- `200 { "sent": true, "reminders": n, "stopped": false | true }`: amintirea a plecat. **Ieși** (fără ramură, commit sau PR); dacă `stopped` e `true`, livrarea s-a oprit, iar rularea următoare iese la pasul 1.
- `200 { "sent": false, "reason": "already_today" }`: lotul a primit deja azi un mesaj (lotul însuși sau o amintire). **Ieși** (același lucru).
- `200 { "sent": false, "reason": "delivery_off" }`: livrarea s-a oprit între timp. **Ieși**.
- `200 { "sent": false, "reason": "no_batch" }`: niciun lot nu așteaptă (Alex l-a hotărât între timp, sau a rămas doar o stare veche după un crash). **Continui** cu pasul 3; nu cere nimic altceva.
- `502 telegram_unreachable`: reîncerci o dată; dacă pică iar, ieși fără lot nou (e eșec: `POST /delivery/failure`, care probabil pică și el; ultimul rând al răspunsului e atunci mesajul de eșec). `503 delivery_not_configured`: eșec, spui asta.

`GET /delivery` arată și `pending` (lotul deschis, cu `left` itemi nehotărâți și `reminders`), dar nu e nevoie de el aici: amintirea răspunde `no_batch` când nu așteaptă nimic. Un `POST /delivery/batch` cu un lot deschis răspunde oricum `409 batch_pending`: ieși, fără lot nou (plasă de siguranță, nu calea normală).

## „Nimic de făcut” (pasul 4)

Când `node tools/livrare.mjs` arată „Nimic de făcut: <motiv>”: `POST /delivery/nothing` cu `{ "reason": "<motivul, fără punct la final>" }`. Serverul trimite lui Alex „Nimic de făcut: <motiv>” și **oprește livrarea**; el o pornește din aplicație sau cu `/porneste`, după ce adaugă teme. `502 telegram_unreachable`: livrarea rămâne pornită și rularea de mâine încearcă iar (reîncerci o dată acum). Nu creezi ramură, commit sau PR.

## Lista „de refăcut” (pasul 4)

La pornire (după comutator) citești `GET /delivery/redo`: fiecare intrare e un item respins de Alex, cu `id`, `fel` (`grila`, `rescriere` sau `legare`), `date` (lotul respins) și `reason` (motivul scris de Alex, sau `null` dacă n-a scris). Dai id-urile lui `node tools/livrare.mjs --refacut id,id` (un id `legare-<modul>` dă modulul din nume). Itemii refăcuți îi tratezi astfel:

- **`grila`** respinsă (fișierul ei a fost șters din PR, deci grila n-a intrat în date; id-ul rămâne în registru): se scrie **o grilă nouă cu id nou** (`tools/lotids.mjs`) pe același modul, ținând cont de motiv (alt unghi, altă formulare; un motiv de tipul „varianta B e și ea corectă” cere variante fără ambiguitatea aceea). Id-ul vechi nu se refolosește.
- **`rescriere`** respinsă: apelul `profesor` pe același id, cu motivul în apel; fișierul nou stă în lotul de azi.
- **`legare`** respinsă: legarea modulului se scrie din nou (pasul 5), cu motivul în vedere.

Fără motiv (`reason: null`), refaci oricum, cu aceeași grijă. După ce itemul refăcut a trecut ambele porți și a intrat în lot, îl scoți de pe listă: `POST /delivery/redo/clear` cu `{ "ids": ["<id-ul respins>"] }` (pasul 13, după ce serverul a primit lotul, ca un eșec între timp să nu piardă motivele). Un item refăcut care pică poarta rămâne pe listă pentru rularea următoare.

## Trimiterea lotului (pasul 13)

Un item per fișier din dosarul lotului, în ordinea: legare, rescrieri, grile noi. Câmpurile:

- `id`: id-ul grilei sau al rescrierii; la legare, `legare-<modul>`. Doar litere, cifre, `.`, `_`, `-`; unic în lot.
- `fel`: `grila` (grilă nouă), `rescriere` sau `legare`.
- `files`: calea față de rădăcina repo-ului a fiecărui fișier al itemului (cel mult 5), în forma `src/loturi/<data>/<fișier>.md`, cu data lotului. Serverul le șterge de pe ramura PR-ului dacă Alex respinge itemul, și refuză (422) orice altă cale. `src/loturi/registru.json` nu intră niciodată: id-ul grilei rămâne în registru și după respingere.
- `old` (doar la `rescriere`): explicația veche, așa cum o arată `node tools/dumpmod.mjs <modul>` (sau, dacă o rescrie un lot mai vechi, textul din fișierul acelui lot); serverul o pune sub spoiler.
- `text`: **textul pentru Telegram**, text simplu (fără Markdown; blocurile de cod între ``` sunt cod). Serverul îl scapă și îl formatează: nu pune HTML.
  - **`grila`**: întrebarea; contextul (dacă există); codul, într-un bloc ```; variantele, în ordinea din fișier, cu litere (`A ✓ …` este cea corectă, indexul 0; `B …`, `C …`, `D …`); apoi explicația în forma ei scrisă (secțiunile fișierului, fără `Întrebare:` / `Variante:`).
  - **`rescriere`**: o linie cu întrebarea grilei (din date), apoi explicația nouă, în forma ei scrisă; răspunsul corect îl vede Alex din explicație.
  - **`legare`**: lista legării, un rând pe item (`oop-12 → 1, 3`).
  - Cel mult 30 000 de caractere pe `text` și pe `old`. Un text peste limita unui mesaj Telegram (4096) îl împarte serverul, pe blocuri; butoanele sunt pe ultimul mesaj al itemului.

`pr` e numărul PR-ului din pasul 12. Răspunsuri: `200 { "ok": true, "items": n }`; `409 batch_pending` (alt lot așteaptă răspuns: nu faci nimic, ieși; amintirea de la pasul 2 ar fi trebuit să te oprească înainte); `422` (corp invalid sau PR-ul nu e deschis: `pr_not_open`, un fișier din afara dosarului lotului, `file_not_on_pr` = un fișier din `files` nu e pe ramura PR-ului: verifici căile și că ai făcut push); `502 telegram_unreachable` / `github_unreachable` (reîncerci o dată, apoi e eșec); `503 delivery_not_configured` (serverul n-are botul sau tokenul GitHub: eșec, spui asta). Serverul trimite apoi un mesaj pe item, cu ✓ / ✗, și la final „Acceptă tot ce a rămas”; ce hotărăște Alex nu se mai întoarce la job: ✓ face merge când toți itemii sunt hotărâți, ✗ șterge fișierele itemului din PR și pune itemul pe lista „de refăcut”.

## Eșecul

La orice eșec trimiți un singur rând: `POST /delivery/failure` cu `{ "message": "Livrarea <data> a căzut la pasul <n> (<numele>): <motiv>." }` (cel mult 500 de caractere; serverul îl strânge într-un rând). Dacă și această cerere pică, mesajul de eșec rămâne ultimul rând al răspunsului tău, ca fără server.
