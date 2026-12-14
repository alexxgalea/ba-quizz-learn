# 02: Forma nouă a explicației, pe două grile reale

**What to build:** sub o grilă cu explicația în forma nouă, Alex vede, la 360 px: răspunsul într-o frază, imediat de ce e greșită varianta pe care a ales-o, apoi problema concretă, analogia cu maparea spusă, cuvintele de care depind pașii, pașii numerotați, exemplul (opțional), celelalte variante, corelațiile (opțional), „Cum o spui” și Verifică-te cu răspunsurile strânse și sursa primară. Forma e cea C a prototipului cu analogia din B (ramura `prototype/explicatie-grile`; spec › Formatul explicației). Explicațiile vechi se afișează neschimbat. „La interviu” se numește peste tot „Cum o spui”, iar Formulări și întrebările deschise merg la fel pe forma nouă. `oop-04` și `aio-08` sunt rescrise în forma nouă, după textul din prototip, cu faptele verificate.

**Blocked by:** None (can start immediately).

**Status:** done

- [x] Forma nouă e recunoscută după câmpul `Problema`; parserul acceptă „La interviu” și „Cum o spui” ca același câmp; testele de unitate acoperă ambele forme și erorile clare pentru câmpurile obligatorii lipsă (`Context` pe grilă, `Verificare` + `Răspuns verificare`, „Cum o spui”, câte o `Varianta greșită` pe variantă, `Citește` cu link https, cuvinte ca `termen: definiție`, pași numerotați).
- [x] Fără limite de lungime pe cuvinte; limita de coloane la cod și regulile despre indiciile de formă rămân.
- [x] Ecranul de după răspuns arată secțiunile în ordinea din spec, varianta aleasă prima, iar „Cum o spui” și răspunsul la Verifică-te se deschid la atingere; refolosește componentele formatului pentru începători din glosar (listă de cuvinte, pași, răspuns ascuns, sursă), fără cele trei benzi.
- [x] Studiu › Formulări și review-ul spun „Cum o spui”; Formulări și întrebările deschise includ `oop-04` și `aio-08`.
- [x] Un test de ecran acoperă forma nouă și una veche; capturile `oop-04` și `aio-08` la 360 px, light și dark, nu au depășire pe lățime.
- [x] README › Formatul explicațiilor descrie forma nouă; validarea, build-ul și testele din `CLAUDE.md` › Reguli trec.

## Comments

Făcut pe ramura de lucru a agentului (`worktree-agent-a3d84def8b49c146d`). Decizii și abateri pentru tichetele următoare:

- Cheia internă a pașilor e `steps`; „Cum o spui” e aliasul lui „La interviu” în parser (`intv`, aceeași cheie), iar un item nu le poate avea pe amândouă. Forma nouă = are `Problema`.
- Obligatorii în forma nouă: `Pe scurt`, `Problema`, `Cum merge`, `Cum o spui`, `Verificare` + `Răspuns verificare`, `Citește` (cel puțin o sursă https), `Context` pe grilă, câte o `Varianta greșită`. `Analogie`, `Cuvinte`, `Exemplu` și `Legătură` sunt opționale. Câmpurile formei vechi (`Scop`, `Mecanism`, `Pas cu pas`, `Aplicare`, `Limită`) în forma nouă sunt eroare. `Pe scurt` în forma nouă nu începe cu „Corect:” (prototipul o făcea): titlul „Greșit · răspunsul corect e A” spune deja asta, iar `scurt` se mai folosește în „Ideea din spate” și în „Întreabă”.
- „Cum o spui” înlocuiește „La interviu” și la explicațiile vechi, în aplicație (buton, secțiune, review, întrebări deschise, „Întreabă”, intro-ul din Formulări); glosarul, pattern-urile și lecția păstrează „La interviu” (nu sunt explicații de grile).
- `Citește` și `Cuvinte` sunt liste; se afișează cu `vVoc` / `vSteps` / `vRead`, scoase din `vGlossLong` (glosarul rămâne identic).
- Pentru tichetul 04 (loturi): rescrierile trec prin `buildExplanations`, deci o explicație în forma nouă dintr-un lot trebuie să treacă aceleași reguli (`checkExplNew`); `Context` se verifică pe grila cu `ctx` / `qctx` (în lot, `lvl` + `ctx` inline).
- Pentru tichetul 03 (profesor): secțiunea „grilă” a skill-ului descrie forma din README › Forma nouă a explicației; pașii se scriu cu doar cuvintele din `Cuvinte`; analogia își spune maparea și unde se oprește.
- Vechea `Limită` a lui `oop-04` (`unsafe_hash=True`) n-are loc în forma nouă și a fost lăsată doar în `research/interview-facts.md` § 4.

