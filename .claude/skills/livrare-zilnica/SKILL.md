---
name: livrare-zilnica
description: Rulează livrarea zilnică de grile pentru Alex: alege un modul, îl leagă de puncte, rescrie explicații cu `profesor`, scrie până la 3 grile noi, trece lotul prin porți și deschide PR-ul. Chemat de taskul programat sau de mână, la „livrarea zilnică”, „lotul de azi”, „rulează livrarea”.
---

# Livrarea zilnică

O rulare lucrează pe **un singur modul** și produce un **lot**: un dosar `src/loturi/<data>/` cu un fișier pe item, întâi rescrierile explicațiilor, apoi până la 3 grile noi, **cel mult 8 itemi** (legarea de puncte nu se numără). `<data>` = `date +%F`. Vocabularul (Lot, Livrarea zilnică, Corelație): `CONTEXT.md`; formatul fișierelor: `README.md` › Loturile și [profesor/grila.md](../profesor/grila.md).

Rularea nu are cu cine vorbi. Îi lipsește ceva? Alege varianta cea mai probabilă, o scrii la `Presupuneri` în PR și mergi mai departe. Un fapt fără sursă nu se presupune: itemul se aruncă.

## Limite

- Nicio rulare nu scrie fișe, puncte sau module noi; o temă fără fișă și puncte se ignoră.
- Despre Onapsis scrii doar ce e public (site, documentație, produse), cu link. Repo-ul e public: niciun secret, token sau id de chat în fișiere sau în mesaje.
- Un item aruncat de o poartă **se șterge, nu se repară** în aceeași rulare.
- Fără trailer `Co-Authored-By` în commit-uri și în PR (`CLAUDE.md`).

## Pașii

Rularea programată o pornește ceasul serverului (ADR 0008) doar cu livrarea pornită și fără lot în așteptare, deci pașii 1 și 2 sunt acolo plasă de siguranță; la rularea de mână contează. Pașii cu **[doar cu serverul]** se fac când promptul rulării dă adresa serverului; secretul livrării nu e în prompt, ci credențial de rețea al mediului, pe care proxy-ul îl pune în cererile către acea adresă (README › Livrarea zilnică: taskul programat). Fără adresă, pașii se sar, iar PR-ul spune „fără server”. Contractul endpointurilor: `server/README.md`; detaliile pașilor: [server.md](server.md).

1. **[doar cu serverul] Comutatorul.** `GET /delivery`. Gata când știi `on`. Dacă e `false`, ieși: „Livrarea e oprită”.
2. **[doar cu serverul] Lotul în așteptare.** `POST /delivery/reminder` ([server.md](server.md)). Cât un lot așteaptă răspuns nu faci altul: serverul trimite amintirea (cel mult una pe zi; a treia oprește livrarea) și tu ieși, fără ramură, commit sau PR. Gata când ai ieșit sau serverul a răspuns `no_batch` (nu așteaptă niciun lot).
3. **Pregătirea.** Ești pe ramura sesiunii (nu pe `main`; dacă ești pe `main`: `git switch -c livrare/<data>`). `node build.mjs`; `npm install --prefix katas` (poarta rulează TypeScript). Gata când `node validate.mjs` se termină cu „OK” pe baza curată.
4. **Modulul.** [doar cu serverul] citești lista „de refăcut” (`GET /delivery/redo`, [server.md](server.md)) și o dai ca `--refacut id,id`; motivele lui Alex le ții în vedere la refacere. Rulezi `node tools/livrare.mjs [--refacut …] --toate`. Alegerea o face comanda (itemii de refăcut, apoi modulul lotului cel mai nou dacă nu e gata, apoi primul modul care nu e gata după prioritate și nevoie, fără Bonus și P4, apoi lista de teme `.scratch/grile-zilnice/teme.md`); „gata” și bugetul tot ea le calculează (README › Loturile › Alegerea modulului). Gata când poți spune modulul, motivul și ce cere planul. La **Nimic de făcut** [doar cu serverul] `POST /delivery/nothing` ([server.md](server.md)): serverul trimite mesajul „Nimic de făcut” și oprește livrarea; oricum, nu creezi ramură, commit sau PR.
5. **Legarea**, dacă `plan.legare`. Un fișier `legare-<modul>.md` (`fel: legare`) cu `Grile:`, `Orale:`, `Schelete:` doar pentru itemii fără `pt` / `kp` (numărul lor: `plan.nelegate`; `tagpoints` îi arată cu „acum –”; un item care are deja câmpul nu se atinge). `node tools/tagpoints.mjs <modul>` dă propuneri; citești fiecare item și fiecare punct înainte să scrii numărul. Gata când `node validate.mjs` trece și `node tools/livrare.mjs` arată modulul „legat de puncte”.
6. **Rescrierile.** Pentru fiecare id din `plan.rescrieri`, în ordine: **un apel `profesor`**, pe acel id, cu fișierul țintă `src/loturi/<data>/<id>.md` (antet `fel: rescriere`, `id`; vezi „Rescrierea dintr-un lot” în `profesor/grila.md`). Apelurile merg unul după altul: toate scriu în `research/interview-facts.md`. Gata când fiecare id are fișierul lui și notează `Presupunere:` ce a presupus profesorul (le strângi pentru PR). Erorile de fapt din variantele sau întrebarea unei grile existente nu se corectează aici: le raportezi în PR și arunci itemul.
7. **Grilele noi**, doar dacă `plan.noi` nu e gol: [grile-noi.md](grile-noi.md). Gata când fiecare grilă are fișierul ei, id-ul în `src/loturi/registru.json` și explicația scrisă de `profesor`.
8. **Poarta de judecată**: [poarta-de-judecata.md](poarta-de-judecata.md). Gata când fiecare item e „trecut” sau „aruncat” cu motiv, iar fiecare fapt are sursă în `research/interview-facts.md`.
9. **Poarta mecanică.** `node tools/gate.mjs <data> --json`. Ștergi fișierul fiecărui item `ARUNCAT` (id-ul unei grile rămâne în registru) și rulezi din nou, până iese cu 0. Dacă pică **legarea**, arunci tot lotul (restul depinde de ea). Dacă pică **proiectul** (`PROIECT`), te oprești: eșec. Gata când poarta iese cu 0 și a rămas cel puțin un item; dacă n-a rămas niciunul: eșec „poarta a respins tot”.
10. **Testele.** Toate verificările din `CLAUDE.md` › Reguli: `node build.mjs`, `node --check dist/bundle-check.js`, `npm run test:unit`, testele de interfață din `tools/` și `node tools/desf_examples.mjs`, câte unul, apoi capturile `python3 tools/shot_q.py <modul> <ID> [dark]` (ID cu majuscule, ca pe chip: `PT-25`; 360 px, light și dark) pentru fiecare item rămas, pe care le deschizi și le citești. Gata când totul trece și capturile n-au depășire pe lățime. Un eșec care apare și pe `main` (de ex. pachete Python lipsă la `desf_examples`) se notează în PR; unul din datele sau ecranele lotului te oprește: eșec.
11. **Tema servită.** Dacă modulul a venit din lista de teme, pui ` [lot <data>]` pe rândul temei în `.scratch/grile-zilnice/teme.md`.
12. **PR.** [pr.md](pr.md). Gata când PR-ul din ramura sesiunii în `main` există și listează itemii, porțile trecute și itemii aruncați.
13. **[doar cu serverul] Trimiterea lotului** la server (`POST /delivery/batch`): numărul PR-ului și, pe item, felul, textul pentru Telegram și fișierele lui ([server.md](server.md)); apoi golești de pe lista „de refăcut” itemii refăcuți (`POST /delivery/redo/clear`). Gata când serverul a răspuns `200` și lista nu mai poartă itemii refăcuți. Alex hotărăște din Telegram; merge-ul îl face serverul, nu tu.

## Eșecul

La orice eșec (poarta a respins tot, `validate` sau testele au picat, PR-ul nu s-a deschis): te oprești, **ramura rămâne** cu ce ai scris, iar mesajul de eșec are un rând: `Livrarea <data> a căzut la pasul <n> (<numele>): <motiv>.` [doar cu serverul] îl trimiți la server (`POST /delivery/failure`, [server.md](server.md)); fără server, e ultimul rând al răspunsului tău.
