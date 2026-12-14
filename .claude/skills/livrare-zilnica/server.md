# Pașii „doar cu serverul”

Se fac când rularea are adresa serverului și secretul livrării; altfel se sar și PR-ul spune „fără server”. Secretul nu se scrie în fișiere, în comenzi vizibile în PR sau în mesaje. Contractul endpointurilor e în `server/README.md`; ce există azi și ce vine:

| Pas | Endpoint | Stare |
|---|---|---|
| Comutatorul (pasul 1) | `GET /delivery` → `{ "on": true, "last_batch": "AAAA-LL-ZZ" \| null }`, cu `Authorization: Bearer <secretul livrării>` | există (tichetul 07) |
| Lotul în așteptare, amintirea (pasul 2) | amintirea și starea lotului | vin cu tichetele 08 și 09 |
| Lista „de refăcut” (pasul 4) | lista cu id-ul și motivul fiecărui item respins | vine cu tichetul 08 |
| Trimiterea lotului (pasul 13) | numărul PR-ului și, pe item: felul, textul pentru Telegram și fișierele lui | vine cu tichetul 08 |
| „Nimic de făcut” și eșecul | un mesaj de un rând (+ cererea de oprire la „Nimic de făcut”) | vin cu tichetele 08 și 09 |

Până la tichetele 08 și 09 sunt valabili doar pașii existenți: citești comutatorul și, dacă e `on: false`, ieși. Pentru ceilalți, contractul îl scrie tichetul care îi adaugă; aici îl completezi atunci, nu înainte.

**Textul pentru Telegram** al unui item: întrebarea, codul, variantele cu cea corectă marcată (și litera ei), explicația în forma ei scrisă; la o rescriere, și explicația veche (din `src/expl/`), pentru spoiler. Un mesaj mai lung decât limita Telegram îl împarte serverul.

**Lista „de refăcut”**: o grilă respinsă și scoasă se refă ca grilă nouă cu id nou, pe același modul, ținând cont de motiv; o rescriere respinsă se rescrie din nou cu motivul în apelul `profesor`. Planul le pune primele (`--refacut`). Serverul golește lista pentru itemii refăcuți.
