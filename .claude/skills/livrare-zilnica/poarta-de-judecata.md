# Poarta de judecată

Verifică ce nu se poate verifica mecanic: că grila are un singur răspuns bun și că faptele sunt adevărate. Se rulează înaintea porții mecanice, pe fiecare item al lotului. Un item care pică se **șterge** (fișierul lui; id-ul unei grile rămâne în registru) și apare în raport cu motivul; nu se repară.

## 1. Rezolvitorul orb (grilele noi)

Rescrierile nu trec pe aici: întrebarea și variantele lor nu se schimbă.

1. `node tools/orb.mjs <data>` dă, pe fiecare grilă nouă, `prompt` (întrebarea, codul și variantele amestecate, cu litere; nimic altceva) și `cheie` (litera corectă). Tu păstrezi `cheie`; subagentului îi dai **doar** `prompt`, copiat întreg.
2. Un subagent **separat** pe grilă, fără acces la depozit (nu citește fișiere, nu vede lotul, nu primește alt text). Poți porni mai multe în paralel: sunt independente. Răspunde în trei rânduri: `Răspuns:`, `A doua variantă apărabilă:`, `Asumpții:`.
3. Itemul **trece** dacă `Răspuns` e egal cu `cheie` și `A doua variantă apărabilă` e „nu”. Se aruncă dacă răspunsul diferă (motiv: „rezolvitorul orb a ales <litera>, nu <cheie>”) sau dacă numește o a doua variantă apărabilă (motiv: litera și argumentul lui). O asumpție despre versiune (de ex. Python 3.12 față de 3.14) care schimbă răspunsul aruncă itemul; una care nu-l schimbă se trece în PR.

## 2. Sursele (grilele noi și rescrierile)

1. Listează fiecare **afirmație de fapt** din item: întrebare, variante (și cea corectă, și cele greșite: o variantă greșită spune și ea un fapt), explicație, `Cum o spui`, `Verificare`. O frază despre ce face codul se verifică rulând codul (Python, `node`, `tsc`), nu doar citind.
2. Pentru fiecare, găsește **sursa primară** (documentația oficială: docs.python.org, docs.pytest.org, react.dev, MDN, fastapi.tiangolo.com, docs.djangoproject.com, standardul sau sursa proiectului) și citește pasajul. Ce ține de starea actuală a lumii (versiuni, produse) se caută pe web înainte să-l scrii. Faptele despre Onapsis: doar site-ul și documentația lor publice.
3. Notează în `research/interview-facts.md` o secțiune nouă, cu următorul număr liber (`grep -o '^## [0-9]*\.' research/interview-facts.md | sort -t' ' -k2 -n | tail -1`), titlu `## <N>. Lot <data>: <modul> (livrarea zilnică; verificat <data>)`. Pe fiecare fapt un rând în forma secțiunilor de acolo: `✅` / `⚠️` / `❌`, afirmația, linkul și citatul sau rezultatul rulat. Faptele deja verificate în alte secțiuni le reiei prin trimitere (`secțiunea 22`) și le verifici din nou doar dacă depind de versiune.
4. O afirmație **fără sursă** sau un fapt `❌` în variantele sau întrebarea unui item aruncă itemul (motiv: afirmația și ce lipsește). Un `❌` doar în textul explicației se corectează la scriere și rămâne notat.

## 3. Raportul porții

Strângi pe item: `trecut` sau `aruncat: <motiv>`, de la orb și de la surse. Se duce în PR (pr.md). Dacă fiecare item e aruncat, rularea cade cu „poarta a respins tot” (SKILL.md › Eșecul).
