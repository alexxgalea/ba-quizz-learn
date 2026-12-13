# 02: Forma nouă a explicației, pe două grile reale

**What to build:** sub o grilă cu explicația în forma nouă, Alex vede, la 360 px: răspunsul într-o frază, imediat de ce e greșită varianta pe care a ales-o, apoi problema concretă, analogia cu maparea spusă, cuvintele de care depind pașii, pașii numerotați, exemplul (opțional), celelalte variante, corelațiile (opțional), „Cum o spui” și Verifică-te cu răspunsurile strânse și sursa primară. Forma e cea C a prototipului cu analogia din B (ramura `prototype/explicatie-grile`; spec › Formatul explicației). Explicațiile vechi se afișează neschimbat. „La interviu” se numește peste tot „Cum o spui”, iar Formulări și întrebările deschise merg la fel pe forma nouă. `oop-04` și `aio-08` sunt rescrise în forma nouă, după textul din prototip, cu faptele verificate.

**Blocked by:** None (can start immediately).

**Status:** ready-for-agent

- [ ] Forma nouă e recunoscută după câmpul `Problema`; parserul acceptă „La interviu” și „Cum o spui” ca același câmp; testele de unitate acoperă ambele forme și erorile clare pentru câmpurile obligatorii lipsă (`Context` pe grilă, `Verificare` + `Răspuns verificare`, „Cum o spui”, câte o `Varianta greșită` pe variantă, `Citește` cu link https, cuvinte ca `termen: definiție`, pași numerotați).
- [ ] Fără limite de lungime pe cuvinte; limita de coloane la cod și regulile despre indiciile de formă rămân.
- [ ] Ecranul de după răspuns arată secțiunile în ordinea din spec, varianta aleasă prima, iar „Cum o spui” și răspunsul la Verifică-te se deschid la atingere; refolosește componentele formatului pentru începători din glosar (listă de cuvinte, pași, răspuns ascuns, sursă), fără cele trei benzi.
- [ ] Studiu › Formulări și review-ul spun „Cum o spui”; Formulări și întrebările deschise includ `oop-04` și `aio-08`.
- [ ] Un test de ecran acoperă forma nouă și una veche; capturile `oop-04` și `aio-08` la 360 px, light și dark, nu au depășire pe lățime.
- [ ] README › Formatul explicațiilor descrie forma nouă; validarea, build-ul și testele din `CLAUDE.md` › Reguli trec.
