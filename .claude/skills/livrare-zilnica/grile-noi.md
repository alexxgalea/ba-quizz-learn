# Grilele noi

Pentru fiecare intrare din `plan.noi` (punctul `n`, cu cele mai puține grile) și id-ul din `plan.idNoi` (de la `node tools/lotids.mjs <modul> <n>`, niciodată altul). Cel mult 3, câte una pe punct, în ordinea planului.

1. **Citește ce există pe punct.** Punctul din fișă (`P.sheets[<modul>].points[n-1]`), desfășurarea lui din `src/desf/<modul>.md` și grilele lui de acum (`node tools/dumpmod.mjs <modul>`). Gata când poți spune ce testează fiecare grilă existentă.
2. **Alege unghiul.** `plan.noi[].sugestie` spune ce lipsește: **cod față de concept** (o grilă cu cod dacă cele de acum sunt de concept, și invers) și **alt nivel** (2 sau 3, cel care nu apare încă). Grila nouă verifică **ideea**, nu a doua oară aceeași grilă: un răspuns corect înseamnă că Alex știe ideea.
3. **Scrie întrebarea, codul și variantele** în fișierul `src/loturi/<data>/<id>.md`. Varianta corectă e prima (indexul 0). Cele greșite sunt greșelile pe care le face cineva care a înțeles pe jumătate: raționamentul lor trebuie să se poată spune într-o propoziție. Un fapt din întrebare sau din variante are sursă primară (pasul 8). `Context:` pune situația dinainte de întrebare.
4. **Fără indicii de formă** (README › Indicii de formă, `node tools/cues.mjs <modul>`): varianta corectă nu e mai lungă decât celelalte, cuvintele absolute („mereu”, „niciodată”) nu apar doar în cele greșite, variantele greșite nu se exclud singure prin formă.
5. **`rulabil`.** Răspunsul corect e ce afișează codul sau tipul excepției cu care se oprește? Pui `rulabil: python | js | ts` în antet și codul spune rezultatul prin `print` / `console.log` (regulile: `profesor/grila.md` › Grila dintr-un lot). Altfel nu pui cheia. Cod cu bibliotecă, rețea sau timp nu se marchează.
6. **Registrul.** Adaugi id-ul la data lotului în `src/loturi/registru.json` (`{ "<data>": ["id", …] }`; creezi fișierul dacă lipsește; intrările vechi rămân).
7. **Explicația:** un apel `profesor` pe id, care completează același fișier (câmpurile din forma nouă, fără întrebarea și variantele). Gata când fișierul trece `node validate.mjs`.

Un modul nou al aplicației sau o fișă nouă nu se creează niciodată aici.
