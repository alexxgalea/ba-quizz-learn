# 04: Lotul ca dosar

**What to build:** un lot e un dosar datat cu un fișier pe item (spec › Lotul). Build-ul, validarea și toate utilitarele care citesc grile și explicații îl încarcă după datele de bază, prin același loc. Trei feluri de item: grilă nouă (datele ei, cu `lot`, `pt` și un id nou, unic pe modul, și explicația ei), rescriere (o explicație care o acoperă la build pe cea veche, lăsată neatinsă) și legare de puncte (`pt` pe grilele unui modul și marcarea modulului ca legat). Ștergerea dosarului retrage lotul: grilele lui dispar, iar explicațiile rescrise revin la cele vechi. Un lot de probă apare în aplicație; fără el, conținutul e cel de bază.

**Blocked by:** 01 (progres pe grile necunoscute), 02 (forma nouă a explicației).

**Status:** ready-for-agent

- [ ] Teste de unitate pe loturi false: grila nouă apare cu explicația ei; rescrierea acoperă explicația veche; legarea pune `pt` și adaugă modulul la cele legate (validarea cere atunci `pt` pe fiecare grilă a modulului); fără dosar, conținutul e identic cu cel de bază.
- [ ] Un id de grilă nouă care există deja, o rescriere pentru un id inexistent sau o legare cu indexuri invalide fac validarea să pice, cu mesaj clar.
- [ ] `dumpmod`, `xcheck`, `cues`, `tagpoints`, brief-ul și build-ul văd același conținut ca aplicația.
- [ ] Un test de ecran cu un lot de probă (în afara datelor reale) arată grila nouă și explicația rescrisă; după retragere, aplicația merge cu progresul rămas (tichetul 01).
- [ ] README descrie lotul și retragerea; testele din `CLAUDE.md` › Reguli trec.
