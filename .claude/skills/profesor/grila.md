# Formatul unei grile

Scrii explicația de sub o grilă, în `src/expl/<fișier>.md`, într-o secțiune `### <id>`. Întrebarea, codul și variantele rămân neatinse: varianta corectă e la indexul 0, iar `Varianta greșită B`, `C`, `D` sunt indexurile 1–3 (`CLAUDE.md` › Reguli). Dacă variantele au o greșeală de fapt, o spui în răspuns și o corectezi doar la cererea ei. Sintaxa câmpurilor și ce verifică build-ul: `README.md` › Formatul explicațiilor › Forma nouă a explicației. Modele: `oop-04`, `aio-08`.

Forma nouă se recunoaște după `Problema`. Explicațiile vechi (cu `Scop`, `Mecanism`, `Pas cu pas`) rămân valide și se afișează ca înainte: le rescrii când ți se cere sau când ai o grilă în lucru, nu doar ca să le schimbi forma.

## Câmpurile, în ordinea de pe ecran

````markdown
### oop-13
Pe scurt: …
Problema: …
Analogie: …
Cuvinte:
- termen: definiție
Cum merge:
1. …
Exemplu: …
Varianta greșită B: …
Varianta greșită C: …
Varianta greșită D: …
Legătură: …
Cum o spui: „…”
Verificare: …
Răspuns verificare: …
Citește:
- [Titlu](https://sursa-primară)
````

- **Pe scurt**: răspunsul, o frază. Doar răspunsul; explicația vine în câmpurile de după.
- **Problema**: povestea concretă din grilă, dinainte de concept. La o grilă cu cod, ce se vede pe rândul care rulează sau pe cel care cade. Nu „când vrei să…”.
- **Analogie** (opțional): cu maparea spusă și cu locul unde se oprește.
- **Cuvinte** (cât trebuie): termenii de care depind pașii, câte un rând `- termen: definiție`. Definiția folosește doar cuvinte pe care Alex le știe. Un termen din glosar se poate lăsa afară dacă Alex îl are deja acolo.
- **Cum merge**: pași numerotați 1, 2, 3…, câte o idee pe pas, doar cu cuvintele de mai sus. Fiecare pas e un fapt pe care îl poți verifica. Se încheie cu reparația, dacă grila are una.
- **Exemplu** (opțional): o propoziție, apoi cod, cu rânduri de cel mult 36 de caractere. Rezultatul în `# → …` lângă linia care îl produce. Limbajul blocului: `python`, `ts`, `tsx` sau `js`, după modul. Nu repeta codul din grilă; arată varianta reparată sau cazul vecin.
- **Varianta greșită B / C / D**: câte una pe fiecare variantă greșită (altfel `xcheck` și build-ul pică). Explică de ce e greșită **acea** variantă: ce crede cine o alege și unde se rupe raționamentul. Nu repeta răspunsul corect. Aplicația o arată prima pe cea aleasă de Alex, imediat după `Pe scurt`, așa că fiecare se citește de sine stătătoare.
- **Legătură** (opțional): regula corelației din `SKILL.md`. Corelațiile cu alte grile se scriu ca CEL-07, PG-02. Aplicația arată câmpul ca un singur paragraf, deci cel mult trei corelații, fiecare în două-trei propoziții: mecanismul comun și `Unde nu ține`.
- **Cum o spui**: o frază precisă, pe care Alex o spune unui coleg, într-un review sau la un interviu. Termenii corecți, un mecanism. Aplicația o ține strânsă până o atinge Alex.
- **Verificare** + **Răspuns verificare**: întrebarea de reamintire și răspunsul ei, scurt. O situație nouă, nu textul grilei. Întrebările deschise din tab-ul Oral folosesc exact aceste câmpuri.
- **Citește**: cel puțin o sursă primară, link `https`, cu titlul paginii și, în paranteză, secțiunea.
- **Context**: stă pe grilă (`ctx` în date sau `data_ctx.js`). Dacă lipsește, îl scrii într-un câmp `Context:` la începutul secțiunii.

## Reguli

- Fără limite de lungime pe cuvinte: cât trebuie ca să se înțeleagă. Limitele rămân la rândurile de cod (≤ 36 de caractere) și la indiciile de formă.
- Fără câmpurile vechi (`Scop`, `Mecanism`, `Pas cu pas`, `Aplicare`, `Limită`): sunt eroare în forma nouă.
- `Cum o spui` e numele de acum; parserul acceptă și `La interviu` pentru același câmp, dar nu pe amândouă.
- Citește variantele ca un cititor care nu știe ideea. Dacă varianta corectă e mai lungă decât celelalte sau doar cele greșite au un cuvânt absolut („mereu”, „niciodată”), nu repari variantele: raportezi grila (`node tools/cues.mjs <modul> --viol`).
- La rescrierea unei explicații vechi păstrezi faptele, nu doar le reformulezi: le verifici din nou. Ce pierzi din vechiul `Limită` sau `Mecanism` și e un fapt care ajută, intră în `Cuvinte`, `Cum merge` sau `Legătură`.
- La o explicație veche pe care o editezi fără s-o rescrii în forma nouă, diagramele din `Pas cu pas` au rânduri de cel mult ~36 de caractere și nu se bazează pe aliniere cu spații.

## Grila dintr-un lot: antetul și marcarea „rulabil”

O grilă nouă din livrarea zilnică stă într-un fișier de lot (`src/loturi/<dată>/<id>.md`, formatul în `README.md` › Loturile): antet între două rânduri `---`, apoi corpul cu `### <id>`, `Întrebare`, `Cod` (opțional), `Variante` (prima e cea corectă), `Context` și câmpurile de mai sus. Dacă răspunsul corect al grilei e **ce afișează codul** sau **tipul excepției** cu care se oprește, marchezi grila în antet, ca poarta mecanică (`node tools/gate.mjs <dată>`) s-o ruleze:

````markdown
---
fel: grila
id: py-81
modul: python
nivel: 2
puncte: [3]
rulabil: python
---
### py-81
Întrebare: Ce afișează codul?
Cod:
```python
x = [1, 2]
y = x
y.append(3)
print(x)
```
Variante:
- `[1, 2, 3]`
- `[1, 2]`
…
````

- `rulabil: python`, `js` sau `ts`. Fără cheie, grila nu se rulează (întrebările de concept, codul cu bibliotecă, rețea sau timp).
- Codul își spune rezultatul prin `print` / `console.log`; nu pui comentarii `# →` (le-ar vedea Alex). O expresie goală la final nu se afișează.
- Varianta 0 e ieșirea scrisă ca în terminal (`[1, 2, 3]`, backtick-urile și spațiile în plus nu contează; mai multe rânduri afișate = valorile unite cu un spațiu) sau numele excepției (`ValueError`, începutul variantei, fără alt tip după el). La `ts`, o eroare de compilare e răspunsul: varianta 0 începe cu codul ei (`TS2322`).
- Codul rulează `python3 -I`, ca modul ESM (JavaScript) sau prin `tsc --strict` (TypeScript), cu timeout de 10 s. O grilă marcată pe care poarta nu o poate rula pică poarta.

## Rescrierea dintr-un lot

Când livrarea zilnică îți dă un id și un fișier țintă `src/loturi/<dată>/<id>.md`, scrii acolo, nu în `src/expl/`: explicația veche rămâne neatinsă și lotul o acoperă la build. Fișierul are antetul `fel: rescriere` și `id: <id>`, apoi `### <id>` și explicația în forma nouă (aceleași câmpuri ca mai sus; `Context` rămâne pe grilă, deci nu-l scrii). Pe o rescriere nu pui `rulabil`. Întrebarea și variantele nu se schimbă: dacă au o greșeală de fapt, o spui în răspuns, iar rularea livrării aruncă itemul.

La o **grilă nouă** din lot, fișierul are deja antetul, `Întrebare`, `Cod`, `Variante` și `Context`: completezi doar câmpurile explicației, în același fișier.
