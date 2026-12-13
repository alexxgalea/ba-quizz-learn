# 04: Lotul ca dosar

**What to build:** un lot e un dosar datat cu un fișier pe item (spec › Lotul). Build-ul, validarea și toate utilitarele care citesc grile și explicații îl încarcă după datele de bază, prin același loc. Trei feluri de item: grilă nouă (datele ei, cu `lot`, `pt` și un id nou, unic pe modul, și explicația ei), rescriere (o explicație care o acoperă la build pe cea veche, lăsată neatinsă) și legare de puncte (`pt` pe grilele unui modul și marcarea modulului ca legat). Ștergerea dosarului retrage lotul: grilele lui dispar, iar explicațiile rescrise revin la cele vechi. Un lot de probă apare în aplicație; fără el, conținutul e cel de bază.

**Blocked by:** 01 (progres pe grile necunoscute), 02 (forma nouă a explicației).

**Status:** done

- [x] Teste de unitate pe loturi false: grila nouă apare cu explicația ei; rescrierea acoperă explicația veche; legarea pune `pt` și adaugă modulul la cele legate (validarea cere atunci `pt` pe fiecare grilă a modulului); fără dosar, conținutul e identic cu cel de bază.
- [x] Un id de grilă nouă care există deja, o rescriere pentru un id inexistent sau o legare cu indexuri invalide fac validarea să pice, cu mesaj clar.
- [x] `dumpmod`, `xcheck`, `cues`, `tagpoints`, brief-ul și build-ul văd același conținut ca aplicația.
- [x] Un test de ecran cu un lot de probă (în afara datelor reale) arată grila nouă și explicația rescrisă; după retragere, aplicația merge cu progresul rămas (tichetul 01).
- [x] README descrie lotul și retragerea; testele din `CLAUDE.md` › Reguli trec.

## Comments

Făcut în worktree-ul agentului, fără push. Alegeri (README › Loturile): dosarul e `src/loturi/<AAAA-LL-ZZ>/`, un fișier `.md` pe item cu antet `---` (`fel: grila | rescriere | legare`, cheile necunoscute rămân în `extra`) și corp în formatul explicațiilor; `src/loturi/registru.json` ține id-urile date (`{ "<dată>": [id, …] }`) și nu se șterge la retragere, deci un id nu se refolosește (validarea cere id-ul notat la data lotului și nu-l lasă notat de două ori); `node tools/lotids.mjs <modul> [n]` dă următoarele id-uri libere. Pentru tichetele următoare: `P.lots` (ultimul = cel mai nou, `{ date, grile, rescrieri, legari }`) e în pagină; `P.lotInfo.items` (în Node) are pe fiecare item `kind`, `id`/`m`, `date`, `files`, `extra`, `it` (textul grilei, variantele, codul și explicația ca date) și `errors`; poarta mecanică (05) poate citi `extra` din antet pentru „rulabil”. Lotul de probă: `tools/lot_fixture.mjs` (nu se comite în `src/loturi`, care nu există).
