# Formatul unei desfășurări

Desfășurarea e explicația pe larg a unui punct de fișă, în `src/desf/<modul>.md`: prima întâlnire cu ideea (punctul rămâne recapitularea). Sintaxa câmpurilor, `Tablă` și ce verifică build-ul (`checkDesf`, `DESF_LIMITS`): `README.md` › Desfășurări. Modele: `src/desf/oop.md` (calibrat cu Alex, tichetul 02), `src/desf/asyncio.md`.

## Câmpuri și ordine

`### harta` are `Problema:` și `Grupuri:`. Fiecare `### 1`, `### 2`… are:

1. **Problema**: o situație concretă („Două obiecte cu aceleași date apar de două ori într-un `set`”), nu „când vrei să…”.
2. **Ideea**: una-două propoziții, un fapt pe propoziție.
3. **Exemplu** sau **Analogie** (cel puțin unul; analogia își spune maparea): exemplul are cel mult 8 rânduri, cu rezultatul în `# → …` lângă linia care îl produce; excepția voită se scrie `# ! Tip`. Nu repeta punctul.
4. **În C++** + **Unde nu ține** (doar împreună): apare numai unde există un echivalent real (nivel C++11/17: clase, `virtual`, RAII, smart pointers, STL, thread-uri; fără coroutine) și are mereu `Unde nu ține`, cu prietenii falși (`__del__` nu e destructor, `__init__` nu alocă obiectul). La GraphQL, Celery, Docker și design nu forța comparația. Faptele C++ le verifici în draftul standardului sau pe cppreference și le notezi în `research/interview-facts.md`.
5. **Legătură**: regula corelației din `SKILL.md`.
6. **Greu: da**: pe orice punct cu mai multe idei sau capcane, nu doar pe cel mai greu (la `oop`: 7 din 12), fără să urci plafonul.

## Lungimi

- 60–90 de cuvinte fără cod; până la ~180 la punctele `Greu: da`. Codul nu se numără.
- Rândurile de cod au cel mult 36 de caractere.
- Calibrarea cu Alex (tichetul 02, pe `oop`): lungimea, Problema, comparațiile cu C++, harta (închisă implicit), exemplele și ecranul merg. Punctele grele cer mai mult, de aceea `Greu: da`.

**Modulele frontend** (`js`, `ts`, `react`, `frontend`, `fedebug`) au limite proprii (`DESF_LIMITS_FE`, ADR 0002): 90–140 de cuvinte, până la ~250 la `Greu: da`; exemplu de cel mult 14 rânduri, cu varianta greșită (`// ✗`) și cea corectă (`// ✓`) alături; exemplele sunt TS / TSX; `js` merge cu `console.log` și `// → …`. Câmpul opțional `Pas cu pas` (cel mult 8 rânduri de cel mult 36 de caractere, în afara numărului de cuvinte) urmărește mecanismul în timp (render 1 → click → render 2). Un cuvânt greu care nu e în glosar se explică în fraza în care apare.

## Reguli

- Punctele nu se împart, nu se unesc, nu se reordonează. Doar erorile de fapt se corectează, iar corecția se anunță în mesajul de publicare.
- Un modul are toate desfășurările plus harta, sau nimic.
- Verificarea exemplelor: `node tools/desf_examples.mjs` (rulează blocurile Python și JS, trece blocurile `ts` prin `tsc --strict`; TSX-ul și C++ se verifică de mână).
