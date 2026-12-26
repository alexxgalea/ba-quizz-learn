# Apprep (repo: ba-quizz-learn)

Aplicație de pregătire pentru interviul tehnic de la Onapsis (Software Engineer – Python, echipa Defend). Conține grile cu explicații, carduri pentru răspunsuri orale, întrebări deschise, exerciții de live coding și un plan pe zile generat din progres. Totul se construiește într-un singur fișier HTML, fără dependențe, publicat ca artifact Claude, cu progresul sincronizat între dispozitive.

## Ce conține

- **329 de grile** în 30 de module, pe trei niveluri (bază, practic, avansat). Fiecare are context înainte de întrebare, butonul „Nu știu încă” și „Am ghicit”, care trimite grila înapoi la repetat.
- **Explicații pe două niveluri.** Imediat după răspuns: ideea principală și de ce e greșită varianta aleasă. Sub „Pe larg”: restul explicației (cum funcționează, pașii, exemplul, celelalte variante, legătura, „Cum o spui”, o întrebare de verificare).
- **Glosar** de 87 de termeni, legați automat în texte: atingi termenul subliniat și se deschide definiția.
- **106 carduri orale** (dintre care 24 de snippet-uri de cod și 6 scenarii de design), **16 exerciții de live coding** cu soluții testate cu pytest și fișe pe module.
- **Întrebări deschise**: cele 310 întrebări „Verificare” din explicații (fără modulul bonus), fără variante. Răspunzi cu voce tare, dezvălui răspunsul, te notezi (știu / parțial / nu); intră în aceleași cutii Leitner.
- **Schelete** (Exersează › Schelete): forma minimă a fiecărui concept, scrisă din memorie în 2–5 minute (o coadă sigură între thread-uri, un proces pornit corect, un fixture cu `yield`). Scrii codul, te notezi pe 3–5 puncte esențiale, iar scheletul intră în cutiile Leitner. Vezi „Schelete”.
- **Formulări** (Studiu › Formulări): liniile „Cum o spui” (fostul „La interviu”) din toate explicațiile, pe o pagină, filtrate P1 / greșite / toate.
- **Diagnostic adaptiv** și **repetiție spațiată** cu scadențe reale: cutiile 1–8 (`Journal.BOX_MAX`): cutia 1 revine după 20 de minute, cutia 2 după 4 ore, iar cutiile 3–8 după 1, 3, 7, 16, 35 și 75 de zile calendaristice (`BOX_IV`; cutia de sus revine și ea). În modul interviu, cu mai puțin de 14 zile rămase, intervalele în zile sunt cel mult jumătate din zilele rămase (`ivWindowDays`). „De repetat acum” adună grilele, cardurile și întrebările deschise scadente; „Mix inteligent” ia întâi scadentele.
- **Plan generat din progres**, în două moduri (`planMode`; `.scratch/fundatie-concepte/`). **Interviu** (o dată de azi încolo): planul pe zile până la interviu; data și orele pe seară se setează în Progres › Setări › Planul. Fiecare seară are aceeași rețetă (scadențe → fișă + grile pe modulele cu cea mai mare nevoie → oral → kata → greșeli), ultima seară se încheie cu formulările, iar dimineața interviului are doar încălzire. Sarcinile bifate azi rămân în listă; restul se recalculează din timpul rămas. **Întreținere** (fără dată, cu data trecută sau după „Fără dată”): doar ziua de azi, în minutele pe zi alese (implicit 45, `cfg().m`): scadențele, fișa și grilele modulului cu nevoia cea mai mare (sau mixul inteligent), o sarcină de cod (schelete, altfel un kata) și golurile (`genMaint`). Tot în întreținere, după „Scadențe”: **„Lotul de azi”** (`lot-<dată>`, grile-zilnice, tichetul 10): apare doar când cel mai nou lot din `P.lots` are itemi (grile noi sau cu explicația rescrisă) la care nu s-a răspuns de la data lotului (`S.q[id].t` ≥ miezul nopții datei lui; un răspuns greșit sau „Nu știu” tot e lucrat, iar răspunsurile dinaintea lotului nu contează, deci o rescriere se reface). Limitare cunoscută: lotul se publică după hotărârea din Telegram (de la 11:40 încolo), dar datele lui nu poartă ora publicării, așa că pragul e miezul nopții datei lotului; o rescriere răspunsă în aceeași zi, înainte de publicare (cu explicația veche), nu mai apare în „Lotul de azi”. O corecție ar cere un timestamp de publicare în `P.lots`, pe care build-ul nu-l are; costul nu merită pentru o grilă răspunsă o dată în plus. Start pornește un quiz „Lotul de azi” (`startMcq("ids")`, amestecat) doar cu itemii rămași (toți, cât timp nu ai lucrat niciunul); 5–15 minute (1,5 min pe item). Când toți sunt lucrați, sarcina dispare, afară de cazul în care ai bifat-o azi (rămâne ca orice sarcină bifată). Nu apare în modul interviu (interviul a trecut) și nu depinde de serverul de livrare; fără lot sau cu lotul lucrat lipsește. Sesiunea intră în istoric ca orice quiz (`kind: "mcq"`, `dur`), deci o numără `spentMin`. În ambele moduri, **plafonul zilnic de repetat** (implicit 25 de minute, `cfg().r`, `dueToday`) lasă să intre din restanță (scadentele cu ultimul răspuns dinainte de azi) doar cât încape, în ordinea prioritate × întârziere relativă (grilă 0,7 min, întrebare deschisă 1,5, card oral 3); ce ai greșit azi revine peste plafon, iar restul rămâne scadent pe zilele următoare. Consumul de azi se citește din proiecție: `rd` pe intrare = ziua în care itemul a fost repetat din restanță. Setările trec prin evenimentul `cfg` (`{ d, h, m, r }`; `d: ""` = fără dată).
- **Verificare AI la cardurile orale** (opțională): scrii sau dictezi răspunsul, iar Claude (în artifact) sau DeepSeek (în afara lui, cu cheie) îl compară cu punctele cheie și pre-bifează ce ai acoperit, cu feedback scurt. Vezi secțiunea „Verificare AI”.
- **Intervievator** (în artifact): la un card oral, „Răspunde intervievatorului” transformă cardul într-un dialog scris. Claude pune cel mult 2 întrebări de continuare, apoi dă verdictul pe tot dialogul. Vezi „Intervievator”.

## Structura

```text
build.mjs          construiește dist/pregatire-onapsis.html (rămâne ca bază a testelor de interfață; artifactul e retras) și dist/app (PWA, publicat)
lib.mjs            încarcă datele și parsează explicațiile (Markdown)
validate.mjs       verifică datele, explicațiile și glosarul
package.json       scripturi (validate, build, teste)
src/
  shell.html       scheletul paginii
  app.js, app.css  aplicația, fără dependențe externe
  server_conn.js   adresa și secretul serverului (`onapsis-server-v1`), un singur loc de citit
  live_token.js    cere serverului un jeton de scurtă durată pentru Gemini Live (`POST /live-token`)
  live.js          Jarvis: serverul vocal (Gemini Live), protocolul, jetonul și reluarea
  audio.js         Jarvis: microfon și difuzor în browser
  call.js          Jarvis: apelul vocal (stări, întrerupere, pauză, poarta microfonului, „Nu te aud”)
  jarvis.js        Jarvis: sesiunea (funcții oferite modelului, scor, setări, modul Lecție)
  ask.js           „Întreabă despre asta”: prompt, limite și verdict „în temă”
  gemini_text.js   un apel de text către Gemini (REST), pentru PWA
  journal.js       jurnalul de încercări: forma evenimentului, proiecția în `S`, importul unui `S` vechi, îmbinarea (reuniune după id), depozitul IndexedDB cu coada netrimisă (vezi „Jurnal de încercări”)
  pwa/             iconița, service worker-ul
  data_*.js        module, grile, context, carduri orale, fișe, exerciții, schelete (data_skel.js), setări (data interviului, ore pe seară)
  expl/*.md        explicațiile grilelor, pe module (p1_*, p2_*, p3_*, perplexity.md)
  expl/glosar.md   glosarul
  desf/<modul>.md  harta modulului și desfășurarea fiecărui punct al fișei (un fișier pe modul; vezi „Desfășurări”)
  loturi/<dată>/   loturile livrării zilnice: un fișier pe item (grilă nouă, rescriere, legare) + registru.json; dosarul nu există până la primul lot real (vezi „Loturile”)
katas/             exercițiile de live coding și testele lor: katas.py + k13_api.py (pytest; k13 cere fastapi și httpx),
                   katas_js.mjs (node:test), k15_alerts.tsx + test (React 19, vitest);
                   skel_<modul>.py + test_skel_<modul>.py: referințele scheletelor și testele lor (pytest);
                   skel_js.mjs + skel_js.test.mjs (node:test), skel_ts.ts + skel_react_*.tsx (React) + skel_tsx_*.tsx (TypeScript în React), fiecare cu .test.ts / .test.tsx (tsc + vitest); referința ESM e într-un comentariu bloc din skel_js.mjs, iar cea a testului RTL stă în skel_react_rtl.test.tsx;
                   fișierele de config (skel_docker.Dockerfile, skel_docker_compose.yml, skel_ops_gitlab_ci.yml) sunt verificate structural, nu rulate;
                   requirements-skel-ops.txt: pachetele de dev (PyYAML, Django, SQLAlchemy, strawberry-graphql); testele se sar fără ele
katas/package.json dependențele de dev pentru TypeScript / TSX (tsc, vitest, jsdom, Testing Library, React);
                   doar aici: aplicația și rădăcina rămân fără dependențe, iar katas/node_modules nu se publică
tools/             teste de interfață (Playwright), teste de unitate în tools/unit (Node) și utilitare (desf_examples.mjs + desf_run.py + desf_run.mjs + desf_comments.mjs: check-ul exemplelor din desfășurări)
docs/              spec-ul Jarvis (docs/superpowers/specs), probele de aruncat (prototype-jarvis-probe.html, probe-lectie-metrou.html) și PWA-ul publicat pe Pages (docs/app)
.scratch/          spec-urile și tichetele locale (de exemplu .scratch/lectie-live)
export/            generatorul brief-ului trimis la Perplexity
```

## Comenzi

```bash
node validate.mjs            # verifică tot; trebuie să se termine cu „OK”
node build.mjs               # produce dist/pregatire-onapsis.html
node --check dist/bundle-check.js
node tools/lotids.mjs oop 3        # următoarele id-uri libere pentru grile noi dintr-un lot (vezi „Loturile”)
node tools/livrare.mjs --toate     # modulul și planul rulării zilnice de azi (vezi „Loturile › Livrarea zilnică, rulată de mână”)
node tools/orb.mjs 2026-12-14      # promptul rezolvitorului orb și cheia, pe grilele noi ale unui lot
python3 tools/test_lot.py          # un lot de probă pe ecran și retragerea lui (copie temporară a surselor; nu atinge src/loturi)
python3 tools/test_lot_plan.py     # „Lotul de azi” în planul de întreținere, cu „azi” fixat (același lot de probă, copie temporară)
python3 tools/test_phone.py        # regulile de interfață pe iPhone (320, 360, 375, 393 px, cu zone sigure): tab-urile încap, fără derulare orizontală, mărimea textului, ținte ≥ 44 px, tot ce se pornește din Exersează, cadrul sesiunilor („×”, „Pe larg”, butonul fix de jos)
node tools/tagpoints.mjs asyncio   # propune legăturile item–punct pentru un modul (doar propuneri; vezi „Legăturile cu punctele”)
pip install -r katas/requirements-skel-ops.txt   # opțional: pachetele testelor de schelete (docker, ops, graphql, django)
python3 -m pip install -r katas/requirements-dev.txt   # pytest, celery, PyJWT (doar pentru teste)
python3 -m pytest -q katas   # testele exercițiilor Python (k13 și scheletele cu pachete lipsă sunt sărite)
node --test katas/katas_js.test.mjs katas/skel_js.test.mjs   # exercițiile și scheletele JavaScript
npm run test:ts              # `npm install` în katas/, apoi tsc --strict --noEmit și vitest (k15 și scheletele TS / TSX)
python3 tools/check.py       # teste de interfață (Playwright + Chromium)
python3 tools/test_teach.py
python3 tools/test_expl.py
python3 tools/test_terms.py
python3 tools/test_ai.py     # verificarea AI la carduri orale (Claude/sample și DeepSeek simulate)
python3 tools/test_gaps.py       # goluri (mc, w), teoria pe ce ai ratat, Progres › Ratate la oral
python3 tools/test_interview.py  # intervievatorul: dialog, scor 1/0,5, memorie, rescriere, erori (sample simulat)
python3 tools/test_iv_server.py  # intervievatorul, interviul tehnic simulat și Certificarea pe sursa de pe server (server simulat)
python3 tools/test_plan.py   # planul generat, scadențele, întrebările deschise, formulările, setările
node --test "tools/unit/*.test.mjs"   # Jarvis: Live, Audio (partea pură), Call, Jarvis, peste adaptoare false
python3 tools/test_audio.py      # BrowserAudio în Chromium cu microfon fals
python3 tools/test_prepapp.py    # PrepApp: record dă aceleași urme ca oralSave, next, theory, summary, log
python3 tools/test_jarvis.py     # ecranul Jarvis la 360 px, light și dark, cu Live și Audio false
python3 tools/test_lesson.py     # Lecție: poziția și recomandarea în aplicație, butoanele, vederea lecției (360 px, light și dark)
python3 tools/test_pwa.py        # manifest, iconițe, service worker, offline
python3 tools/test_ask.py        # „Întreabă despre asta”: grilă, fișă, gol; sample, Gemini, DeepSeek
python3 tools/test_desf.py       # Fișe: harta, „Pe larg ›”, „Deschide tot”, numerele, „Întreabă” cu desfășurări (360 px, light și dark)
node tools/desf_examples.mjs     # rulează blocurile Python și JS din desfășurări (`# → …`, `// → …`) și trece blocurile ts prin tsc --strict (npm run test:desf)
```

Pe scurt: `npm run build`, `npm run test:katas`, `npm run test:unit`, `npm run test:ui`, iar `npm run pages` copiază PWA-ul în `docs/app`.

Data implicită a interviului și orele pe seară stau în `P.cfg` (`src/data_core.js`); `P.planTpl` are sarcinile din dimineața interviului și ordinea exercițiilor în plan. Utilizatorul le poate schimba din aplicație (se salvează în progres, cheia `c`).

## Legăturile cu punctele

Fiecare item știe ce puncte ale fișei atinge (Val 0.1, `.scratch/fundatie-concepte/`). Id-ul unui punct e `<modul>:<n>`, cu `n` de la 1, în ordinea din `P.sheets[modul].points` (aceeași cu desfășurările; punctele nu se reordonează).

- **Grile și schelete**: `pt: [n, …]`, punctele modulului lor. `pt: []` scris explicit înseamnă „nu se leagă de niciun punct” (un grup de asemenea itemi arată un punct care lipsește din fișă; la `asyncio`: `s-asyncio-agen`, generatorii async).
- **Carduri orale**: `kp: [n | null, …]`, câte o valoare pentru fiecare punct cheie din `k`.
- **Kata-uri**: `pt: ["modul:n", …]`, fiindcă ating mai multe module.
- **Întrebările deschise** moștenesc `pt` de la grila lor.
- **Etichetarea**: `node tools/tagpoints.mjs <modul>` propune punctele după cuvintele comune (ca la goluri); agentul citește fiecare item și punctul și scrie el câmpul. Propunerile greșesc tocmai unde contează (la `s-asyncio-sem` propune `gather`, nu semaforul), deci nu se acceptă orbește.
- **Validarea** (`checkPoints` în `lib.mjs`, chemată de `validate.mjs`): eroare la un index inexistent, la un `kp` de altă lungime decât `k` și la o referință de kata greșită; avertisment, pe modul, la itemii fără câmp, iar pe modulele etichetate complet (`PT_DONE`: `asyncio`) eroare. Pentru acestea, raportul spune punctele fără nicio grilă și pe cele fără nicio formă de producție (card oral, schelet, kata).
- **Jurnalul**: fiecare eveniment `answer` poartă `points` (`["asyncio:3", …]`), calculat în `add` din câmpul itemului (`ptsOf`); la cardul oral, punctele din `kp`.

## Indicii de formă

O grilă trebuie să măsoare ce știi, nu cât de bine citești forma variantelor (`.scratch/grile-fara-tipar/`). Ordinea variantelor e deja amestecată la afișare, deci contează textul lor. `checkCues` (`lib.mjs`, chemată de `validate.mjs`) urmărește două indicii; pragurile stau în `CUE`.

- **Lungimea** (`optLen`: caractere vizibile, fără backtick-uri). Regula pe grilă: varianta corectă nu e cu mai mult de 1,15× și 8 caractere peste cea mai lungă greșită.
- **Cuvintele absolute** (`ABS_WORDS`: mereu, niciodată, doar, orice…; cuvânt întreg, cu diacritice).
- **Regulile pe modul**, cu `k = ceil(0,35 × n)`: corecta e strict cea mai lungă în cel mult `k` grile și strict cea mai scurtă în cel mult `k` (altfel „alege-o pe cea mai scurtă” devine tiparul); proporția variantelor greșite cu absolut ≤ proporția celor corecte + 10 puncte.
- **Toate regulile sunt erori, pe toate modulele.** Clichetul din timpul refacerii (lista `tools/cue_baseline.json` și `CUE_DONE`) a dispărut: toate cele 29 de module cu grile au trecut regulile. O grilă nouă sau schimbată care încalcă o regulă oprește `validate.mjs`, cu cifrele. La o grilă nouă: întrebarea, ordinea și `a: 0` rămân; justificarea trece în explicație („Pe scurt” / „Mecanism”), iar variantele greșite capătă un detaliu concret, plauzibil și fals, nu umplutură și nu cuvinte absolute.
- **Utilitar**: `node tools/cues.mjs <modul…>` (`--viol`, `--all`); test: `tools/unit/cues.test.mjs`.

## Formatul explicațiilor

Fiecare grilă are o secțiune în `src/expl/*.md`, cu id-ul ei. Există două forme: cea veche (de mai jos) și forma nouă (mai jos, după reguli), recunoscută după câmpul `Problema:`. Explicațiile vechi rămân valide și se afișează neschimbat.

Forma veche:

````markdown
### cel-04
Pe scurt: o frază cu răspunsul.
Scop: de ce contează.
Mecanism: cum funcționează.
Pas cu pas:
```text
diagramă scurtă
```
Aplicare: cum arată în cod (blocuri ```python, ```sql etc. permise).
Legătură: legătura cu ce știi deja sau cu altă grilă (de ex. CEL-07).
Limită: unde se oprește regula.
La interviu: „formularea de spus cu voce tare”
Verificare: o întrebare scurtă.
Răspuns verificare: răspunsul ei.
Varianta greșită B: de ce e greșită varianta B.
Varianta greșită C: ...
Varianta greșită D: ...
````

Reguli:

- Literele B, C și D se referă la ordinea variantelor din sursă (`o[1]`–`o[3]` din `src/data_*.js`). Varianta A (`o[0]`) e răspunsul corect; aplicația amestecă variantele la afișare.
- `Pe scurt` și `Mecanism` sunt obligatorii, iar `Verificare` cere și `Răspuns verificare`. Un câmp `Context:` opțional înlocuiește contextul din `data_ctx.js`.
- Pe telefon, rândurile lungi din blocurile de cod trec pe rândul următor, așa că diagramele text rămân sub ~36 de caractere pe rând.
- `validate.mjs` semnalează erorile (id-uri necunoscute, litere greșite, blocuri de cod neînchise) și avertizează la câmpurile prea lungi.
- `La interviu:` se numește acum „Cum o spui” și în aplicație (ecranul de după răspuns, review, Studiu › Formulări, întrebările deschise, „Întreabă”). În fișiere, parserul acceptă ambele nume pentru același câmp (cheia internă rămâne `intv`: `vIntv`, `askCtx` și testele o citesc); un item nu le poate avea pe amândouă. Explicațiile vechi nu se rescriu doar pentru nume.

### Forma nouă a explicației (grile-zilnice, tichetul 02)

Pentru un începător: răspunsul într-o frază, imediat de ce e greșită varianta aleasă, problema concretă, analogia cu maparea spusă, cuvintele de care depind pașii, pașii, apoi restul. Fără limite de lungime pe cuvinte („cât trebuie ca să se înțeleagă”). Prototipul și verdictul: ramura `prototype/explicatie-grile` (forma C, cu analogia din forma B). Câmpurile, în ordinea de pe ecran:

````markdown
### oop-04
Pe scurt: răspunsul, o frază.
Problema: povestea concretă de dinainte de concept.
Analogie: cu maparea spusă (piesa analogiei = piesa reală) și unde se oprește. Opțional.
Cuvinte:
- termen: definiție, în cuvinte pe care le știe deja
Cum merge:
1. un pas, o idee, doar cu cuvintele de mai sus
Exemplu: opțional; text, apoi cod cu rânduri ≤ 36 de caractere.
Varianta greșită B: de ce nu B. (câte una pe variantă greșită; cea aleasă apare prima pe ecran)
Legătură: corelații cu același mecanism și unde nu mai țin; lipsește dacă nu există. Opțional.
Cum o spui: „o frază precisă, pentru un coleg, un review sau un interviu”
Verificare: întrebarea de reamintire.
Răspuns verificare: răspunsul ei.
Citește:
- [Titlu](https://sursa-primară)
````

- **Ecranul** (`vExplNew` în `src/app.js`; test: `tools/test_expl_new.py`; vizual: `python3 tools/shot_q.py <modul> <ID> [dark]`): răspunsul (`Pe scurt`) → de ce nu varianta aleasă (la un răspuns greșit) → Problema → Analogie → Cuvinte → Cum merge → Exemplu → celelalte variante → Legătură → Cum o spui → Verifică-te → Citește mai departe. Listele, analogia și sursa refolosesc componentele glosarului (`vVoc`, `vSteps`, `vRead`), fără cele trei benzi. „Cum o spui” și răspunsul de la Verifică-te sunt strânse până le atingi (butoanele `xp-intv` / `xp-ver`, cu starea în flagurile itemului, fiindcă `render()` rescrie tot ecranul); în review, „Cum o spui” e deschis și „Verifică-te” lipsește, ca la forma veche.
- **Obligatorii** (`checkExplNew` în `lib.mjs`, din `buildExplanations`, deci din `validate.mjs` și `build.mjs`): `Pe scurt`, `Problema`, `Cum merge` (pași numerotați 1, 2, 3…), `Cum o spui`, `Verificare` + `Răspuns verificare`, `Citește` (cel puțin o sursă, link https), `Context` pe grilă (din date, din `data_ctx.js` sau din explicație) și câte o `Varianta greșită` pentru fiecare variantă greșită. `Analogie`, `Cuvinte`, `Exemplu` și `Legătură` sunt opționale. `Cuvinte` cer rânduri `- termen: definiție`.
- **Fără** câmpurile formei vechi (`Scop`, `Mecanism`, `Pas cu pas`, `Aplicare`, `Limită`): n-ar avea unde să se afișeze, deci sunt eroare. Cheia pașilor e `steps`, nu `pas` (`pas` e diagrama „Pas cu pas” a formei vechi și lista pașilor glosarului). Limitele de lungime ale formei vechi (avertismentele din `validate.mjs`) nu se aplică; rândurile de cod rămân ≤ 36 de caractere (`EXPL_COLS`), iar indiciile de formă (`cues`) și variantele greșite lângă explicația lor (`xcheck`) se verifică la fel.
- „Întreabă despre asta” primește și câmpurile noi (`Problema`, `Analogie`, `Cuvinte`, `Cum merge`, `Exemplu`), cu plafonul mărit la 7000 de caractere. Întrebările deschise (`ver` / `verR`) și Studiu › Formulări (`intv`) merg neschimbate.
- Test de unitate: `tools/unit/expl_new.test.mjs` (ambele forme, aliasul, erorile clare, datele reale).

Glosarul (`src/expl/glosar.md`) are câte o secțiune `### Termen`, cu câmpurile `Forme:` (formele flexionate după care termenul e găsit în texte; trebuie să fie unice), `Definiție:`, `Scop:`, `Exemplu:`, `Analogie:`, `Limită:` și `Vezi și:`.

### Loturile (grile-zilnice, tichetul 04)

Un **lot** e conținutul unei rulări a livrării zilnice (CONTEXT.md › Lot): un dosar datat, `src/loturi/<AAAA-LL-ZZ>/`, cu un fișier `.md` pe item. Dosarul real nu există până la primul lot acceptat; fără el, conținutul e cel de bază. Loturile nu se consolidează în `src/data_*.js` sau `src/expl/`: rămân dosare, ca să poată fi retrase.

**Fișierul unui item** are un antet între două rânduri `---` (câte un `cheie: valoare`; valoarea e JSON dacă începe ca JSON, altfel text) și un corp cu câmpurile din „Formatul explicațiilor”. Cheile necunoscute din antet rămân neatinse în `extra`; poarta mecanică își citește de acolo marcarea `rulabil` (vezi „Poarta mecanică”). `fel` alege tipul:

- **`fel: grila`**, grilă nouă. Antet: `id`, `modul`, `nivel` (1–3), `puncte` (lista `pt`, poate fi `[]`). Corp: `### <id>`, apoi `Întrebare:`, `Cod:` (opțional, un singur bloc ```), `Variante:` (rânduri `- text`, 2–4, **prima e cea corectă**, adică indexul 0; `Varianta greșită B/C/D` urmează ordinea lor), `Context:` și explicația în forma nouă (`Pe scurt` devine `q.e`). Grila intră în `P.mcq` cu `a: 0`, `lvl`, `ctx`, `pt` și `lot` (data).
- **`fel: rescriere`**, o explicație pentru o grilă care există. Antet: `id`. Corp: `### <id>` și explicația în forma nouă. Acoperă la build explicația veche (`src/expl` rămâne neatins) și poartă `lot` în `P.expl`. O rescriere poate viza o grilă din datele de bază sau dintr-un lot **mai vechi**; un lot mai nou rescrie peste unul mai vechi, iar retragerea celui nou readuce rescrierea veche.
- **`fel: legare`**, legarea unui modul de punctele fișei. Antet: `modul`. Corp: `### legare <modul>` și listele `Grile:` (`- id: 1, 3`), `Orale:` (`- id: 1, -, 3`, paralel cu `k`; `-` = niciun punct) și `Schelete:` (`- id: 2`). Pune `pt` / `kp` pe itemii numiți și adaugă modulul la `P.ptLinked`: `ptDone(P)` = `PT_DONE` + modulele legate de loturi, iar `checkPoints` cere atunci câmpul pe **toate** grilele, cardurile orale și scheletele modulului. O legare nu poate atinge un item care are deja `pt` / `kp` și nu poate lega un modul legat deja.

**Id-ul unei grile noi** are forma `<prefix>-<număr>` cu prefixul grilelor modulului (`oop-31`), unic în toate datele, și nu se refolosește niciodată, nici după retragere. Un dosar șters nu mai arată id-urile lui, deci ele se țin în `src/loturi/registru.json` (`{ "<dată>": ["oop-31", …] }`), care **nu se șterge** odată cu lotul. Validarea cere ca fiecare grilă nouă să fie notată în registru la data lotului ei și ca niciun id să apară de două ori în el. Ca să nu alegi greșit: `node tools/lotids.mjs <modul> [n]` dă următoarele id-uri libere (după datele de bază, loturi și registru).

**Retragerea** = ștergerea dosarului `src/loturi/<dată>/` (registrul rămâne). Grilele lui dispar, explicațiile rescrise revin la cele vechi, un modul legat de lot se dezleagă. Progresul pe grilele retrase rămâne în stare ca intrare orfană și aplicația îl ignoră (spec › Lotul; test: `tools/test_orphans.py`).

**Încărcarea** e într-un singur loc, `lib.mjs`: `loadData(root)` citește datele de bază și aplică loturile (`withLots`), iar `buildExplanations(root, P)` adaugă explicațiile din lot. De aceea `build.mjs`, `validate.mjs`, `dumpmod`, `xcheck`, `cues`, `tagpoints`, `fencew`, `lotids` și `export/make_brief.js` (care nu mai are o listă proprie de fișiere de date) văd același conținut ca aplicația. Piesele, pentru tichetele următoare:

- `readLotFiles(root)` citește dosarul (`root` = rădăcina repo-ului, ca la celelalte; absent = nimic); `buildLots(P, files)` e pură și întoarce `items`, `errors`, `patch`, `ledger`, `lots`; `loadLots(root, P)` le leagă. Fiecare item are `kind`, `id` (grile, rescrieri) sau `m` (modulul), `date`, `file` și `files` (căi față de rădăcina repo-ului), `extra`, `it` (câmpurile corpului: textul grilei, variantele, codul, explicația, ca date), `errors` și `ok`. Doar itemii fără erori ajung în `patch`.
- `applyLotPatch(P, patch)` aplică patch-ul: grilele noi, `pt` / `kp`, `P.ptLinked` și `P.lots`. E autonomă: `build.mjs` îi lipește textul în pagină, după fișierele de date, așa că aplicația și Node o rulează la fel.
- **`P.lots`** e lista loturilor, în ordinea datelor (**ultimul = cel mai nou**): `{ date, grile: [id], rescrieri: [id], legari: [modul] }`. De aici își ia „Lotul de azi” itemii (tichetul 10).
- Erorile (`P.lotInfo.errors` și cele din `buildExplanations`) poartă calea fișierului: id existent, id nenotat sau refolosit, rescriere pentru un id inexistent, legare cu indexuri invalide, antet lipsă, forma veche într-un lot. `validate.mjs` și `build.mjs` pică pe ele.

Teste: `tools/unit/lots.test.mjs` (loturi false în directoare temporare, build-ul și utilitarele pe o copie a repo-ului) și `tools/test_lot.py` (ecranul, light și dark la 360 px, cu retragerea). Lotul de probă stă în `tools/lot_fixture.mjs` și nu se comite în `src/loturi`; `node tools/lot_fixture.mjs <dosar> --lot` face o copie a surselor cu el.

**Poarta mecanică** (grile-zilnice, tichetul 05; `tools/gate.mjs`, teste în `tools/unit/gate.test.mjs`): o singură comandă care rulează tot ce se poate verifica fără judecată pe un lot. Poarta de judecată (rezolvitorul orb, sursele) nu e aici, ci în skill-ul livrării.

```text
node tools/gate.mjs <AAAA-LL-ZZ | src/loturi/AAAA-LL-ZZ> [--json] [--root <dir>] [--timeout <ms>]
```

Lotul se dă ca dată sau ca dosar. `--root` e rădăcina unei alte copii a repo-ului (testele o folosesc), `--timeout` limitează o rulare de cod (implicit 10 000 ms), `--json` dă raportul ca date (`{ lot, ok, counts, items: [{ kind, id, file, ok, rulabil, reasons: [{ step, text }] }], project: { ok, validate, reasons } }`). Ieșire 0 = trece, 1 = un item sau proiectul pică, 2 = lotul nu există sau argumentele sunt greșite. Pașii, în ordine, pe fiecare item:

1. **format**: fișierul se citește (antet, câmpuri, id-uri, puncte, registru), adică erorile din `P.lotInfo`.
2. **rulabil**: doar pe grilele marcate (vezi mai jos).
3. **validare**: `node validate.mjs` pe întregul proiect, cu lotul inclus. Liniile care numesc fișierul sau id-ul unui item îi aparțin; cele care nu numesc niciun item sunt ale proiectului (`PROIECT` în raport) și pică poarta. Ce spun deja pașii următori nu se repetă aici.
4. **indicii**: indiciile de formă (`tools/cues.mjs`, regula pe grilă) pe grilele noi.
5. **variante**: fiecare variantă greșită are explicația ei (`tools/xcheck.mjs`), pe grile și pe rescrieri.
6. **cod**: rândurile de cod din explicații, cel mult 36 de caractere (`tools/fencew.mjs`).

Raportul are un rând pe item, `trecut` sau `ARUNCAT`, cu primul motiv pe același rând (`<pas>: <motiv>`) și câte un rând `+ <pas>: <motiv>` pentru fiecare alt motiv; apoi rândul proiectului și rezultatul. Un item aruncat nu se repară în aceeași rulare (spec › Poarta de judecată).

**Marcarea „rulabil”** e cheia `rulabil` din antetul unei grile noi (`rulabil: python`, `js` sau `ts`; și `py`, `javascript`, `typescript`). Fără cheie (sau `rulabil: false`) grila nu se rulează. O grilă e rulabilă când are `Cod:` și răspunsul ei corect (varianta de la indexul 0) e **ce afișează codul** sau **tipul excepției** cu care se oprește. Codul grilei nu poartă comentarii `# →`: ieșirea vine din `print` / `console.log`, deci o expresie goală la final nu se numără. Rularea e cea a exemplelor din desfășurări (`tools/desf_examples.mjs`): Python într-un proces `python3 -I` în director gol, JavaScript ca modul ESM (`await` la nivel de modul merge), TypeScript prin `tsc --strict`.

- **Ieșirea**: rândurile afișate, unite cu un spațiu, se compară cu varianta 0 fără backtick-uri și cu spațiile strânse (`[1, 2, 3]` pentru `print([1, 2, 3])`; `1 2` pentru două rânduri `1` și `2`).
- **Excepția**: dacă codul se oprește cu o excepție, varianta 0 trebuie să înceapă cu numele tipului întreg (`ValueError`, `TypeError`) și să nu numească alt tip (`TypeError sau ValueError` pică). Ce afișează codul înainte de excepție nu contează.
- **TypeScript**: dacă `tsc --strict` dă o eroare, ea e răspunsul: varianta 0 începe cu codul ei (`TS2322`), iar codul trebuie să dea un singur cod de eroare. Dacă se compilează curat, JavaScript-ul scos de `tsc` se rulează ca la JS și se compară ieșirea sau excepția.
- **O grilă rulabilă pe care poarta nu o poate rula pică**: limbaj necunoscut sau `rulabil: true` fără limbaj, grilă fără `Cod:`, eroare de sintaxă, depășirea timpului, `python3` sau `tsc` care nu pornesc (`npm install --prefix katas`), `rulabil` pe o rescriere sau o legare. Ce nu se poate verifica prin rulare (un cod cu bibliotecă, cu rețea, cu timp) nu se marchează rulabil.


### Livrarea zilnică, rulată de mână (grile-zilnice, tichetul 06)

Skill-ul `livrare-zilnica` (`.claude/skills/livrare-zilnica/`) face o rulare: alege un modul, îl leagă de puncte, rescrie explicații cu `profesor` (un apel pe explicație), scrie până la 3 grile noi, trece lotul prin poarta de judecată și cea mecanică, rulează testele și deschide PR-ul în `main`. Alex îl cheamă și de mână (`livrarea zilnică`, `lotul de azi`); taskul programat (tichetul 11) îl cheamă singur. Pașii care cer serverul sunt marcați în skill „doar cu serverul” și se sar cât serverul nu e configurat.

Partea mecanică stă în două comenzi, ca skill-ul să nu recalculeze nimic:

```text
node tools/livrare.mjs [--json] [--toate] [--root <dir>] [--data AAAA-LL-ZZ] [--teme <fișier>] [--refacut id,id]
node tools/orb.mjs <AAAA-LL-ZZ> [id...] [--root <dir>] [--seed <text>]
```

**Alegerea modulului** (`tools/livrare.mjs`, teste: `tools/unit/livrare.test.mjs`). Un modul e **gata** când e legat de puncte, toate explicațiile lui sunt în forma nouă (au `Problema`) și fiecare punct are cel puțin 2 grile, dintre care una de nivel 2 sau 3 (`MIN_GRILE`; nivelul lipsă vine din `P.qctx`, ca în aplicație). Se aleg doar modulele P1–P3 cu grile și cu fișă cu puncte (fără Bonus, P4). Ordinea:

1. **`refacut`**: modulul primului id din `--refacut` (itemii respinși cu motiv; lista vine de la server, tichetul 08).
2. **`continuare`**: modulul lotului cel mai nou (`P.lots`), cât nu e gata, ca un modul să se termine înainte să treacă livrarea mai departe (și ca după ce legarea e scrisă în dosar, rularea următoare a comenzii să rămână pe același modul).
3. **`modul`**: primul modul care nu e gata după prioritate (P1, apoi P2, apoi P3), apoi după nevoie (cât mai e de făcut: explicații vechi plus puncte sub prag; un modul nelegat are toate punctele de acoperit), apoi după ordinea din date. Livrarea nu vede progresul lui Alex, deci „nevoia” e a conținutului, nu a lui.
4. **`tema`**: lista lui Alex, `.scratch/grile-zilnice/teme.md` (rânduri `- <modul>` sau `- <modul>:<punct>`; doar teme cu fișă și puncte, restul se raportează ca ignorate; un rând cu ` [lot AAAA-LL-ZZ]` e servit).
5. **`nimic`**: „Nimic de făcut”.

**Planul** al modulului ales (`plan` în `--json`): `legare` (modulul n-are `pt`; `nelegate` numără itemii fără `pt` / `kp`), `rescrieri` (explicațiile vechi, întâi cele de refăcut), `noi` (punctele cu cele mai puține grile, cu unghiul care lipsește: cod față de concept, nivelul 2 sau 3) și `idNoi` (de la `nextLotIds`). Bugetul: cel mult 8 itemi (`LOT_MAX`: rescrieri plus grile noi; legarea nu se numără) și cel mult 3 grile noi (`NEW_MAX`), rescrierile primele. Ce a scris deja rularea de azi (dosarul `src/loturi/<data>` din `--root`) se scade din buget, deci comanda se poate rula din nou după fiecare pas.

**Poarta de judecată** (rezolvitorul orb, sursele) e în skill (`poarta-de-judecata.md`), nu în cod. `tools/orb.mjs` pregătește doar rezolvitorul: pe fiecare grilă nouă, promptul (întrebarea, codul și variantele amestecate cu litere, fără explicație, context sau modul) și cheia (litera corectă); promptul se dă unui subagent fără acces la depozit, iar cheia rămâne la cine rulează poarta.

**Publicarea.** Un PR de lot nu atinge `docs/app`: după merge, PWA-ul se reconstruiește și se publică de un workflow GitHub Actions (README › Publicarea automată a PWA-ului), nu de server (Lambda nu rulează node).

**Acceptarea în Telegram** (tichetul 08; `server/README.md` › Lotul în Telegram). După poarta mecanică și PR, jobul trimite lotul la server (`POST /delivery/batch`: numărul PR-ului și, pe item, felul, textul pentru Telegram și fișierele lui; contractul pe câmpuri în `.claude/skills/livrare-zilnica/server.md`). Alex primește un mesaj pe item, cu ✓ / ✗, și la final „Acceptă tot ce a rămas”. Un ✗ șterge fișierele itemului de pe ramura PR-ului (GitHub) și întreabă motivul (răspuns la mesaj; fără răspuns, respingerea rămâne fără motiv); itemul intră pe lista „de refăcut” (`GET /delivery/redo`), pe care rularea următoare o citește și o golește pentru itemii refăcuți. Când toți itemii sunt hotărâți, serverul face merge la PR cu commit de merge, sau închide PR-ul dacă n-a rămas niciun item, și spune „lotul se publică în câteva minute”. Dacă GitHub refuză merge-ul sau închiderea, lotul rămâne cu butonul „Reîncearcă publicarea” (și amintirea zilnică îl cere), nu dispare. Doar chat-ul lui Alex poate hotărî; eșecurile rulării ajung tot pe Telegram, într-un rând (`POST /delivery/failure`).

**Un singur lot în așteptare** (tichetul 09). Cât un lot n-a primit răspuns, rularea zilnică nu face altul: cere amintirea (`POST /delivery/reminder`) și iese. Serverul trimite cel mult un mesaj pe zi calendaristică a României despre lotul deschis (lotul însuși e mesajul zilei lui, deci prima amintire vine a doua zi), cu „Acceptă tot ce a rămas”; **a treia** amintire e mesajul de oprire și pune livrarea pe `on: false`. Repornirea (butonul din aplicație sau `/porneste`) resetează numărul de amintiri; un lot hotărât între timp nu mai primește. Fără modul și fără temă, rularea trimite „Nimic de făcut” (`POST /delivery/nothing`) și livrarea se oprește singură. Progres › Setări › Livrarea zilnică arată „Lot în așteptare: data, n din m itemi nehotărâți, amintiri x din 3” (`GET /delivery` › `pending`), iar `/stare` îl spune și el.

### Livrarea zilnică: taskul programat și ceasul (grile-zilnice, tichetul 11; ADR 0008)

Livrarea pornește singură din două piese: **ceasul**, pe server, și **taskul**, pe claude.ai, pe care ceasul îl pornește doar când e nevoie. Restul lanțului (skill-ul, serverul, Telegram, amintirea, „Nimic de făcut”, publicarea) e descris mai sus și în `server/README.md`. Taskul nu e în repo: se creează pe claude.ai și se creează **ultimul**, după ce lanțul a mers de mână. Aici sunt doar ce trebuie știut despre ele.

- **Ceasul** (`TickFunction` în `server/template.yaml`, codul în `server/ba_server/tick.py`): o funcție Lambda pornită de EventBridge Scheduler zilnic la 11:40, ora României (`cron(40 11 * * ? *)` cu fusul `Europe/Bucharest`, deci ora de vară și de iarnă se schimbă singure). Cu livrarea oprită nu face nimic, deci nu pornește nicio sesiune și nu consumă abonamentul. Cu un lot în așteptare trimite ea amintirea (cel mult una pe zi; a treia oprește livrarea), fără Claude. Altfel pornește taskul prin triggerul lui API, cel mult o dată pe zi. Dacă pornirea pică, vine în Telegram un rând `⚠ Ceasul livrării n-a putut porni rularea…`, cu indiciul (taskul pe pauză sau șters, tokenul expirat).
- **Taskul**: un task programat pe claude.ai (în claude.ai: taskuri programate, „routines”, claude.ai/code/routines), cu **sesiune nouă la fiecare rulare**, în **mediul cloud al acestui repo** (același mediu în care ai rulat proba de mână), **fără program** și cu un singur trigger, **API**. Din dialogul de editare al taskului: Trigger › „+” › API › „Generate token”; copiezi „Fire URL” și tokenul (se arată o singură dată) și le dai lui `deploy.sh` ca `ROUTINE_FIRE_URL` și `ROUTINE_TOKEN` (`server/README.md` › Ceasul livrării). Rularea pornită așa consumă abonamentul claude.ai, ca orice task programat, nu API plătit per token. Alex îl poate crea din interfața claude.ai sau cerându-l unei sesiuni Claude Code din acest repo, care îl creează doar cu aprobarea lui; triggerul API și tokenul se fac doar din interfața web.
- **Repo-ul atașat**: taskul trebuie să aibă repo-ul `alexxgalea/ba-quizz-learn` (ramura `main`) la setările lui (Edit › repository), nu doar mediul cloud. Mediul nu aduce codul: fără repo atașat, rularea pornește fără `.claude/skills/` și raportează „skill-ul `livrare-zilnica` nu există” (întâmplat la prima probă, 21 decembrie 2026). `get_trigger` arată `folders: []` chiar și cu repo-ul atașat, deci verifici din rularea însăși.
- **Promptul** (scurt; adresa serverului o scrie Alex în locul marcajului și **nu intră în repo**, la fel ca în aplicație):

  ```text
  Rulează livrarea zilnică de grile: cheamă skill-ul `livrare-zilnica` și urmează-l pas cu pas.
  Serverul livrării e la <adresa serverului>.
  Secretul livrării nu e în acest prompt: mediul îl adaugă singur cererilor către adresa de mai sus.
  ```

  Skill-ul face restul: citește comutatorul (`GET /delivery`), iese dacă livrarea e oprită sau dacă un lot așteaptă răspuns, altfel face lotul, deschide PR-ul și îl trimite la server (`.claude/skills/livrare-zilnica/server.md`).
- **Secretul livrării** (`DELIVERY_SECRET`, cel dat lui `deploy.sh`) ajunge în mediul cloud ca **credențial de rețea** pentru adresa serverului: nu în prompt, nu în repo, nu într-o variabilă de mediu. Pașii lui Alex (doar el îi poate face): în claude.ai, meniul mediului cloud din bara de titlu a unei sesiuni › Edit › **Network secrets** (în aplicațiile neactualizate: „API credentials”) › adaugă un secret cu **host** = numele de gazdă al serverului (fără `https://` și fără cale), **antet** `Authorization`, **prefix** `Bearer` și **valoarea** = `DELIVERY_SECRET`. Proxy-ul mediului îl pune apoi în cererile către acel host; nu adăuga hostul și la „allowed hosts” (credențialul îl permite singur). O sesiune nouă îl preia, iar proxy-ul poate avea nevoie de un minut. Nu pune secretul în chat. Dacă primul apel spre server dă `401`, secretul nu e (încă) acolo sau nu e cel bun; rularea e atunci eșec, nu cere secretul.
- **Cum se oprește**: din aplicație (Progres › Setări › Livrarea zilnică › „Oprește livrarea”) sau cu `/opreste` în Telegram; `/porneste` și `/stare` merg la fel. Cu livrarea oprită, ceasul nu mai pornește taskul: nicio sesiune, niciun consum. **Nu** pune taskul pe pauză în claude.ai: ceasul l-ar porni degeaba, iar a doua zi ai primi în Telegram eșecul pornirii (400). Livrarea se oprește singură și la a treia amintire fără răspuns sau la „Nimic de făcut”. Pașii 1 și 2 ai skill-ului (comutatorul și amintirea) rămân în rulare ca plasă de siguranță, pentru rularea de mână.
- **Cum se retrage un lot**: ștergi dosarul `src/loturi/<dată>/` într-un PR (README › Loturile); `src/loturi/registru.json` rămâne, ca id-urile grilelor retrase să nu se refolosească. Progresul pe grilele retrase rămâne în stare ca intrare orfană, ignorată de aplicație (tichetul 01; `tools/test_orphans.py`). Taskul nu se schimbă la o retragere.
- **Ordinea de pornire** (Alex):
  1. **Proba de mână**: într-o sesiune din mediul cloud al repo-ului, `/livrare-zilnica`. Fără credențial rularea merge „fără server” (pașii serverului se sar): verifică alegerea modulului, porțile, testele și PR-ul.
  2. **Credențialul** (pașii de mai sus), apoi o a doua probă de mână, acum cu serverul: lotul trebuie să ajungă pe Telegram. Aici se confirmă și că proxy-ul pune antetul pe cererile către server.
  3. **Crearea taskului**, cu promptul de mai sus, fără program și cu triggerul API; apoi **relansarea serverului** cu `ROUTINE_FIRE_URL` și `ROUTINE_TOKEN` (ultima, după ce 1 și 2 au mers). Un task creat înainte, cu program, își pierde programul acum, altfel ar rula de două ori pe zi.
  4. **Proba ceasului**: `aws lambda invoke --function-name <TickFunctionName din ieșirea lansării> /dev/stdout` (cu livrarea pornită și fără lot în așteptare pornește o rulare reală; rezultatul spune `fired` sau motivul).
  5. **Prima rulare programată**, urmărită de la cap la coadă (sesiunea ei, PR-ul, Telegram).
- **Ce vezi când a mers**: pe Telegram vine câte un mesaj pe item, cu ✓ / ✗, și „Acceptă tot ce a rămas”, iar un PR nou din `livrare/<dată>` (sau ramura sesiunii) în `main` listează itemii; după ce hotărăști ultimul, serverul face merge și lotul apare în aplicație („Lotul de azi”) în câteva minute, după build-ul automat. Cu livrarea oprită nu vine nimic (ceasul n-a pornit nicio sesiune). Cu un lot în așteptare vine, cel mult o dată pe zi, amintirea. Un eșec vine ca un singur rând `⚠ Livrarea <data> a căzut la pasul …`; „Nimic de făcut: <motiv>” oprește livrarea până adaugi teme.

### Glosarul pentru începători (pionier: CI/CD)

Un termen scris pentru cineva care n-a mai întâlnit conceptul are, pe lângă câmpurile de bază, `Problema:`. Atunci fișa termenului (`vGlossLong` în `src/app.js`) se afișează în trei benzi, iar în Studiu › Glosar termenul are eticheta „pe larg”. Câmpurile, în ordinea de pe ecran:

1. **Ideea**: `Definiție:` (o frază, fără cuvinte nedefinite), `Problema:` (povestea concretă de dinainte de concept), `Scop:` (opțional), `Analogie:` (cu structura conceptului: fiecare piesă a analogiei corespunde unei piese reale, iar maparea e spusă explicit).
2. **Cum funcționează**: `Cuvinte:` (cel mult 6 rânduri `- termen: definiție`, cuvintele de care depind pașii), `Cum merge:` (cel mult 7 pași `1. …`, câte o idee pe pas, folosind doar cuvintele de mai sus), `Exemplu:` (text, apoi cod cu rânduri ≤ 36).
3. **Ca să nu greșești**: `Nu confunda:` (rânduri `- …`, confuziile frecvente), `Legătură:` („Unde l-ai văzut deja”: experiența persoanei sau aplicația asta), `Limită:` („Atenție”), `La interviu:` (o frază de spus), `Verifică-te:` + `Răspuns:` (întrebare de reamintire; răspunsul e ascuns până la atingere), `Citește:` (rânduri `- [Titlu](https://…)`, sursa primară).

Regulile (`checkGloss` în `lib.mjs`, din `validate.mjs`; test: `tools/unit/gloss.test.mjs`, ecranul: `tools/test_gloss.py`): formele listelor, numerotarea pașilor, plafoanele `GLOSS_LIMITS`, `Verifică-te` și `Răspuns` împreună, linkuri https, cod ≤ 36 de coloane. Termenii fără `Problema:` se afișează ca înainte.

## Intervievator

Unde există o sursă pentru dialog: serverul propriu (PWA) sau `sample` (artifact), în această ordine. Fără niciuna butonul nu apare, iar fluxul „Verifică cu AI” rămâne ca înainte.

1. Scrii răspunsul, apoi „Răspunde intervievatorului”. Un apel `quick` întoarce JSON `{"act":"followup","say":…}` sau `{"act":"done"}`. Intervievatorul are ton neutru, nu dă termenul răspunsului și cunoaște profilul tău (doar ca să formuleze concret). La cardurile BEH cere ce lipsește din STAR.
2. Cel mult `IV_MAX` = 2 întrebări de continuare. „Nu știu” se trimite ca răspuns, iar „Încheie, vreau verdictul” funcționează oricând. „Done” sau un format greșit la întrebare duc direct la verdict.
3. Verdictul (`default`) judecă tot dialogul: `covered[i]` e `spontan` (1 punct), `dupa` (acoperit abia după o întrebare, 0,5) sau `nu`. Bifele vin pre-completate, cu eticheta „după întrebare”; scorul trece prin `updO` ca înainte, din bifele tale (`tickSum`).
4. Memorie pe card, în `S.o[id]`: `m` = indexurile punctelor neacoperite întreg (data viitoare intervievatorul le vizează primele) și `a` = ultima ta versiune bună. După verdict vezi „față de data trecută”. Cheile se scriu doar pe carduri făcute cu dialog (sau care le au deja), iar `mergeState` le păstrează ca pe restul itemului.
5. „Rescrie-l” e opțional, după verdict și model. Reverificarea folosește verificatorul simplu, nu schimbă scorul și, la cel puțin 80% din puncte, salvează textul ca `a` (maximum 800 de caractere).

6. **Interviu simulat** (Oral › Interviu simulat): 4 carduri din cel puțin 3 module, alese cu ponderile din „Recomandate” (`pickIvMock`). Salutul, tranzițiile și încheierea sunt text fix, fără apeluri în plus. Între carduri nu vezi modelul de răspuns și nu există rescriere; fiecare card trece prin `updO`, iar la final vezi ecranul de rezultat cu scorul pe card. Sarcina „oral” din plan recomandă intervievatorul, iar dimineața interviului are o încălzire de 2 carduri (`m-iv`, `go: { t: "ivmock", n: 2 }`). Fără server și fără `sample` modul nu apare, iar planul păstrează textul vechi.

Fiecare apel are `cache: false` și primește tot dialogul în prompt (`sample` nu ține minte nimic). Nu există timer în pagină: ai „Se gândește…” și „Oprește”. Erorile folosesc `AI_MSG`; nu există reîncercare automată, „Continuă” reia pasul (după o eroare la verdict nu mai întreabă nimic: `iv.final`), iar „Fără AI: bifez eu punctele” lasă dialogul și trece cardul la bifele proprii. Cu serverul, un apel poate dura până la 50 s (limita clientului, `ServerAi`), iar „Oprește” îl întrerupe. Funcțiile pure (`parseTurn`, `parseIvVerdict`, `ivScore`, `ivTurnPrompt`, `ivVerdictPrompt`) sunt în `window.__prep`. Test: `python3 tools/test_interview.py`.

## Desfășurări

Fiecare punct al unei fișe are o **desfășurare**: explicația pe larg, în stilul refactoring.guru, deschisă de pe pagina modulului (Studiu › modulul) cu „Pe larg ›” sub punct. Fișa primește și **harta modulului**, sub ideea principală. Punctele rămân recapitularea, neschimbate (în afară de erorile de fapt). Vocabularul e în `CONTEXT.md`; spec-ul și tichetele, în `.scratch/desfasurari/`.

- **Sursa**: `src/desf/<modul>.md`, un fișier pe modul, separat de `src/expl/` (acolo id-urile sunt ale grilelor). `### harta` are `Problema:` și `Grupuri:` (rânduri `- 1–2: ce au în comun`); `### 1`, `### 2`… au câmpurile `Problema`, `Ideea`, `Exemplu`, `Analogie`, `Pas cu pas`, `Tablă` (opțional, vezi mai jos), `În C++`, `Unde nu ține`, `Legătură` și, la punctele cu mai multe idei sau capcane, `Greu: da`. Un modul are toate desfășurările plus harta sau nimic.
- **Parsarea** (`lib.mjs`): `parseFields` e parserul generic de câmpuri (titlul și câmpurile se dau ca parametri); `parseExpl` îl folosește pentru grile, neschimbat, iar `parseDesf` pentru desfășurări. `buildDesf` le verifică și le pune la build în `window.PREP.desf[modul] = { map: { p, g: [{ a, b, t }] }, items: [{ p, i, ex, an, pas, tab, cpp, nu, leg, hard }] }`, indexat ca punctele.
- **Regulile** (`checkDesf`, rulate de `validate.mjs` și `build.mjs`, limitele în `DESF_LIMITS`): câte o desfășurare pentru fiecare punct, în ordine; Problema și Ideea obligatorii; cel puțin unul dintre Exemplu și Analogie; `În C++` și `Unde nu ține` doar împreună; 50–100 de cuvinte fără cod (avertisment în afara benzii 60–90; până la 180 la punctele grele); Exemplu de cel mult 8 rânduri de cod; rânduri de cod de cel mult 36 de caractere; limbaje `python`, `cpp`, `ts`, `tsx`, `js`, `jsx`, `text`; harta cu Problema și grupuri care acoperă fiecare punct o singură dată. **Modulele frontend** (`js`, `ts`, `react`, `frontend`, `fedebug`; `DESF_FE_MODULES`, în acord cu `fe: true` din date) au limite proprii în `DESF_LIMITS_FE`, fiindcă sunt teritoriu nou: bandă de 90–140 de cuvinte (avertisment; eroare sub 50 sau peste 160), până la 250 la punctele grele, Exemplu de cel mult 14 rânduri, cu varianta greșită (`// ✗`) și cea corectă (`// ✓`) alături. Câmpul opțional `Pas cu pas` urmărește mecanismul în timp (cel mult 8 rânduri de cel mult 36 de caractere, în afara numărului de cuvinte); la toate modulele, nu doar la cele de frontend. `desfLimits(modul)` alege setul după numele fișierului.
- **Tabla** (`Tablă`, opțional; lecția pe tablă, `.scratch/lectia-tabla/`): ce scrie un profesor la tablă, nu paragraful. Un punct cu `Tablă` dă în lecție secvențe cu `continut = { cuvinte, schema?, cod? }` (`lessonSequences`, `boardSequences` în `src/jarvis.js`; `jvBoard` le desenează: cuvintele cheie ca rânduri scurte, schema în bloc monospace, codul ca la cartonașul de azi), iar modelul primește cuvintele și schema, nu paragraful, cu instrucțiunea să povestească în jurul lor. **Schema se spune în trepte** (`.scratch/tabla-trepte/`; `trepte(schema)` în `src/jarvis.js`, pur): prima treaptă e ce stă înainte de prima săgeată `↓`, iar fiecare rând care începe cu `↓` deschide o treaptă și ia rândurile fără săgeată de după el (o săgeată goală, două săgeți la rând și o săgeată la final sunt tot trepte). Secvența `ideea` devine una pe treaptă (`k / of` le numără): cartonașul are schema întreagă și `treapta` (indexul, de la 0), iar modelul primește `deja` (treptele de până acum, ca context) și `acum` (treapta curentă), niciodată pe următoarea și niciodată schema întreagă; prima treaptă poartă și cuvintele cheie ale ideii. Validarea cere cel puțin o săgeată și cel mult 5 trepte. Punctele fără `Tablă` merg ca înainte. Câmpul stă în afara numărului de cuvinte, nu apare în Studiu și nu intră în „Întreabă”. Formatul (rândurile încep cu `- `, cheile sunt secvențele punctului, cuvintele cheie se despart cu `;`, schema e un bloc ```text sub `- schemă:`):

  ````text
  Tablă:
  - problema: 1.000 de conexiuni; un thread pe conexiune
  - ideea: un singur thread; await cedează bucla
  - schemă:
  ```text
  A rulează
  ↓ await
  A se suspendă
  ↓ bucla alege B
  ```
  - cpp: epoll_wait
  - punct: concurență cooperativă
  ````

  Regulile (`checkTab`, limitele `tabPer`, `tabWords`, `tabTotal`, `schemaLines` în `DESF_LIMITS`): câte o cheie pentru fiecare secvență a punctului (`problema`, `ideea` și `punct` mereu; `cpp` doar cu `În C++`; `analogie` doar fără `Exemplu`), 1–2 cuvinte cheie pe cheie, cel mult 4 cuvinte fiecare și cel mult 6 pe punct; schema (la secvența `ideea`) de cel mult 8 rânduri de cel mult 36 de caractere, în bloc ```text, și nu împreună cu `Pas cu pas` (care e deja schema punctului). Codul rămâne în `Exemplu` (la secvența `exemplu` devine `cod`), iar `Pas cu pas` devine `schema` la secvența `pas`. Au tablă toate punctele modulelor P1, P2 și P3 (tichetele 06–17 din `.scratch/tabla-trepte/`); nu au `behav` și Bonus (`dbmodels`, `aws`, `django`, fără desfășurări).
- **Exemplele** rulează înainte de publicare (`node tools/desf_examples.mjs`). Python: fiecare bloc într-un proces `python3 -I`, într-un director gol, cu timeout. Ce afișează se compară în ordine cu comentariile `# → …` (o expresie simplă se verifică prin `repr`, ca în REPL). O excepție așteptată se marchează `# ! Tip`: blocul trebuie să se oprească exact cu acel tip, pe acea instrucțiune. Un bloc Python care nu rulează nu e permis; pseudo-codul se scrie ` ```text `. **JavaScript** (` ```js `): blocul se importă ca modul ESM (`tools/desf_run.mjs`, deci `await` la nivel de modul merge, iar timerele se termină înainte de verdict); ce afișează `console.log` (formatat ca în Node) se compară în ordine cu `// → …` din comentarii adevărate (nu din șiruri sau șabloane; `tools/desf_comments.mjs`), iar `// ! Tip` cere ca blocul să se oprească cu excepția al cărei constructor se numește `Tip`, trecând prin acel rând (aruncarea sau apelul). **TypeScript** (` ```ts `): toate blocurile unui fișier trec odată prin `tsc --strict --noEmit` (`katas/node_modules/.bin/tsc`, după `npm install --prefix katas`), fiecare ca modul separat; o eroare voită se marchează `// ! TS2322` pe rândul care o dă, iar o eroare nemarcată sau o marcă fără eroare pică. TSX / JSX și C++ nu se rulează (TSX-ul se verifică de mână, într-un test vitest temporar).
- **Ecranul** (`vModule`, `vPoints`, `vDz`, `vDzMap`, `dzAct`): „Deschide tot” / „Închide tot” sus, „Harta modulului ›” sub ideea principală, numere și „Pe larg ›” la puncte, doar la modulele cu desfășurări (celelalte arată ca înainte). Totul e închis implicit; starea stă în `ui.dz`, nu în `S` (nu se salvează, nu se sincronizează, nu intră în export sau în brief). Textul trece prin `rich`: cod colorat doar pentru Python, termeni din glosar legați după aceleași reguli ca în punct.
- **„Întreabă despre asta”** pe o fișă cu desfășurări primește, după punctele de azi, harta și desfășurările (`askCtx`; plafonul materialului urcă de la 3500 la `ASK_DZ_MAX` caractere doar pentru aceste fișe; `validate.mjs` avertizează când materialul trece de `DESF_ASK_BUDGET`). Contextul grilelor, al golurilor și al fișelor fără desfășurări e neschimbat. Teoria de la goluri și brief-ul rămân pe puncte.
- **Lecția** (Jarvis) le primește de la `PrepApp.sheet`, care la un modul cu desfășurări adaugă `map` și `desf` (copii ale lui `P.desf[modul]`, `desf[i]` e a punctului `i`); la un modul fără ele fișa arată ca înainte. Bucata `n` ajunge la model cu câmpul `desf` (`problema`, `ideea`, `exemplu`, `analogie`, `pas_cu_pas`, `in_cpp`, `unde_nu_tine`, `legatura`, doar cele care există) și cu o instrucțiune care cere exemplul din desfășurare, nu unul inventat, și codul povestit, nu citit caracter cu caracter. Prima bucată se deschide cu `intro.harta` (problema modulului și grupurile de puncte) în loc de ideea principală. Numărul bucăților, poziția lecției și încheierea (capcanele, recapitularea) nu se schimbă. Teste: `tools/unit/lesson.test.mjs` (secțiunea „desfășurările”) și `unfoldings` din `tools/test_lesson.py`.
- **Fapte**: cele C++ (C++11/17) sunt în `research/interview-facts.md`, secțiunile 19–41 (câte una pe modul; `design` nu are C++, secțiunea 26 are faptele Python, Postgres și surse de design), verificate în draftul standardului și prin compilare cu `g++` și `clang++` (cppreference răspunde 403 din mediul de lucru).
- Teste: `tools/unit/desf.test.mjs` (parsare și reguli, câte un caz care pică pe regulă), `tools/unit/desf_examples.test.mjs` (verificatorul Python, JS și TS, dovedit pe rezultat greșit, pe excepție greșită și pe un TS care nu compilează), `tools/test_desf.py` (ecranul).

## Schelete

Un **schelet** e codul minim, canonic, al unui concept, pe care îl scrii din memorie; un **kata** e o problemă de ~20 de minute (vezi `CONTEXT.md`). Spec-ul și tichetele: `.scratch/schelete/`.

- **Date**: `src/data_skel.js` (`window.PREP.skel`): `id` (`s-<modul>-<nume>`), `m`, `t` (titlul), `p` (cerința), `k` (3–5 puncte esențiale), `lang`, opțional `v` („3.11+”), `st` („verificat structural”) și `g` (grupa, doar la `frontend`: `react` / `js` / `ts`).
- **Referința** nu stă în date: e secțiunea `=== <id> ===` dintr-un fișier `katas/skel_*`, testată (`katas/test_skel_*`). `loadCode` din `lib.mjs` o extrage (la build în `window.PREP.skelCode`, la validare ca s-o verifice). `validate.mjs` cere cerință, 3–5 puncte, referință existentă și rânduri de cel mult **42** de caractere: referința se afișează fără împachetare, la 11 px, și atât încape la 360 px. Fișierele de referință: `skel_<modul>.py` (pytest), `skel_js.mjs` (`node --test`), `skel_ts.ts` / `.tsx` (`tsc --strict --noEmit` + vitest). Marcajele de secțiune folosesc prefixul fișierului (`#` în Python, `//` în JS / TS, `--` în SQL), iar `export`-urile stau după `// === end ===`, ca să nu încarce codul de scris. O eroare de tip așteptată se verifică în teste cu `// @ts-expect-error` (tsc se plânge dacă eroarea dispare).
- **Lista** (`vSkelList`): grupată pe modul, cu P1 primele; la `frontend` e împărțită pe grupe (React, JavaScript, TypeScript, în ordinea asta; grupele fără schelete nu apar). Referințele non-Python nu primesc colorarea de Python (`codeBlock(…, plain)` cu `lang !== "py"`), iar `lang` intră în prompt ca „Limbaj: …”.
- **Ecranul** (`vSkel`): scrii în câmpul de cod (Tab = 4 spații; ciorna stă în `localStorage`, `onapsis-skel-draft-v1`, și nu intră în `S`, în export sau în brief), apoi „Gata, mă notez” arată punctele ca bife și referința. „Arată referința” înainte de încercare notează încercarea cu 0; marcajul rămâne pe schelet (în `ui`, nu în `S`) până la salvare, deci ieșirea și revenirea nu îl șterg, iar câmpul rămâne editabil.
- **Starea**: `S.s[id]` = `{ b, n, s, t }`, cu pragurile de la cardurile orale (`updS` și `updO` folosesc același `leitnerStep`: ≥ 80% urcă o cutie, 50–80% rămâne, < 50% cutia 1) și scadențele obișnuite. Se îmbină, se curăță și se resetează ca restul stării; nu intră în scorul de pregătire.
- **Verificarea AI** („Verifică cu AI”, doar când există o sursă: Claude prin `sample`, altfel Gemini cu cheia Jarvis, altfel DeepSeek, adică `AskModel`, ca la „Întreabă despre asta”). Cererea (`skelPrompt`) are cerința, punctele numerotate de la 0 și codul ca date între `<<<` și `>>>`, curățat de delimitatori și tăiat la 6000 de caractere; cere română, termeni tehnici în engleză și doar greșeli certe (codul nu se rulează). Răspunsul JSON (`parseSkelVerdict`, și într-un bloc ```) are `covered`, `errors`, `missing`: indexurile invalide se ignoră, listele au cel mult 4 elemente de 300 de caractere, iar un răspuns fără `covered` ca listă e format invalid. Verdictul pre-bifează exact punctele din `covered` și deschide faza de notare; greșelile și ce lipsește apar sub cod, iar o nouă verificare (după ce modifici codul) înlocuiește rezultatul și bifele. Sub 20 de caractere (`SKEL_MIN`) nu se trimite nimic. Erorile folosesc mesajele lui „Întreabă” și permit reîncercarea. Scorul vine tot din bifele confirmate de tine, iar referința văzută înainte de încercare dă tot 0. Rezultatul stă în `ui` (nu în `S`).
- **Repetarea în ritmul serii**: în listă, „Scadente (N)” (`dueS`, ordinea cutiei, ca `dueQ` / `dueO`) arată doar scheletele scadente; după „Salvează” lista rămâne deschisă pe scadente, iar „Toate scheletele” (sau atingerea segmentului) o închide. Planul are sarcina `sch` (după `oral`): „Schelete: N scadente + K noi” (K ≤ 3, din modulele cu `modNeed` cel mai mare, `newS`), 15–20 de minute luate din același buget flexibil ca mixul inteligent, nu din kata; deschide primul schelet scadent sau nou, iar bifa rămâne după regenerare. Salvarea scrie în istoric o intrare `kind: "skel"` (`n` = puncte, `c` = puncte notate, `dur` plafonat la 15 minute), pe care `spentMin` o numără. Progres are cardul „Schelete: X știute (cutia ≥ 3) · Y de repetat · Z neîncepute”, fișa unui modul cu schelete are „Schelete (N)”, iar brief-ul (`export/make_brief.js`) primește numărătoarea pe modul și scheletele cu ultimul scor sub 50%.
- Teste de interfață: `tools/test_skel.py`, `tools/test_skel_ai.py` (model fals cu coadă de răspunsuri și jurnal de apeluri).

## Proba tehnică: snippet-uri, design, interviu simulat

După interviul cu managerul, prioritățile urmează ce a semnalat: P1 = `gil` (threading), `asyncio`, `python` (generatori), `oop`, `pytest`, `asgi` (FastAPI), `design`; NoSQL (`dbmodels`) e Bonus. Sesiunea tehnică din 10 noiembrie (mutată de pe 3 noiembrie) are un inginer de backend și unul de frontend, cu live coding pe CoderPad, deci și `frontend` (React/TS) e P1, iar `graphql` a urcat la P3 (anunțul cere REST și GraphQL).

- **Snippet-uri orale** (`src/data_oral2.js`, câmpul `code`): vezi codul sub întrebare, spui ce e greșit, ce se întâmplă sub încărcare, cum ai repara și cum ai testa. Codul intră în promptul intervievatorului și al verificării. Rânduri de cel mult 38 de caractere (verificat de `validate.mjs`), cod la 11 px pe card.
- **Scenarii de design** (modulul `design`): intervievatorul cere clarificări, trade-off-uri, puncte de eșec și scalare și pune până la 3 întrebări de continuare. Verdictul tratează punctele cheie ca criterii de raționament.
- `ivRules(card)` e singurul loc unde se decid regulile pe tip de card.
- **Interviu tehnic simulat** (Oral): 7 carduri, câte unul pe slot, în ordinea probei: threading/asyncio, OOP, testing/generatori, FastAPI, frontend (React/TS), un snippet, un scenariu de design (`pickTechMock`, cu ponderile `wO`). Persoana anunță snippet-ul și designul.
- Faptele verificate pe surse primare: `research/interview-facts.md`.

## Certificare (testul integral)

Un test de ~60 de minute, pornit din Exersează › Certificare, în trei secțiuni, în ordinea probei. Cu serverul propriu (PWA) sau cu `sample` (artifact); fără niciuna, butonul explică ce lipsește. Rezultatul intră în istoric (`kind: "cert"`) și în PWA, prin jurnal.

- **Alegerea** (`pickCert`): 20 de grile (câte una din fiecare modul P1 și P2, două din module P3 diferite, fără Bonus), 6 carduri orale (3 sloturi de backend: `gil`/`asyncio`, `oop`/`python`/`pytest`, `asgi`; 3 de frontend: `react`, `js`/`ts`/`frontend`, un snippet `fedebug` cu `code`) și 2 schelete (Python dintr-un modul P1 de backend, TS / TSX din `frontend`). În fiecare modul sau slot alegerea e la întâmplare, ca scorul să măsoare; ce ai făcut în ultimele 20 de minute vine mai rar (`recentF`).
- **Secțiunile** folosesc ecranele existente: grilele ca simulare (`mode: "mock"`, 15 minute, `run.cert`), cardurile orale cu intervievatorul (`mock: true`, `cert: true`), scheletele în Studiu, cu „← Certificare” în locul listei. Răspunsurile se notează ca în orice sesiune (Leitner, goluri, istoric).
- **Starea** e în `ui.cert` (`{ v, step: q|o|s|done, ids, res, t0, done }`), salvată în `localStorage` (`onapsis-cert-v1`) după fiecare secțiune, card oral și schelet, deci o reîncărcare reia de unde ai rămas. „×” dintr-o secțiune te întoarce la certificare; cardurile și scheletele deja notate rămân.
- **Scorul** (`certScore`): grile 20%, explică 50%, cod 30% (`CERT_W`); trecut cu cel puțin 70% în total și 60% la fiecare secțiune. Modulele adună grilele, cardurile și scheletele lor. Golurile (cel mult 5, sub 80%): oral și cod cântăresc ×3 față de o grilă, apoi prioritatea modulului.
- **Rezultatul** intră în `S.h` ca `kind: "cert"` (fără `dur`, ca `spentMin` să nu numere timpul de două ori) și apare în Plan și în istoric. Ecranul final are golurile cu acțiuni (cardul, scheletul, fișa), modulele sub 100% și un rezumat în text, de copiat pentru Claude.
- Test: `python3 tools/test_cert.py`.

## Pattern-uri

Studiu › Pattern-uri (`vPatterns`, date în `src/data_patterns.js`, `P.extra.patterns`): un tabel „Cum alegi” (problema ta → pattern-ul), 15 pattern-uri pe larg (Factory, Builder, Singleton, Adapter, Facade, Decorator, Proxy, Strategy, Template Method, Observer, Command, Iterator, Chain of Responsibility, Dependency Injection, Repository + Unit of Work), fiecare cu Problema, De ce, Când, Când nu, un exemplu Python (≤ 36 de caractere pe rând, verificat de `validate.mjs`), echivalentul din React/TS, Legătura cu experiența ta și fraza pentru interviu, plus „Ce se confundă” (Adapter / Facade / Decorator / Proxy, Factory / Builder, Strategy / Template Method, Observer / pub/sub, DI / Singleton, Repository / Active Record). Butonul „Exersează cu voce tare” pornește cele 5 carduri orale `o-pat-*` (modulul `oop`), cu intervievatorul unde există `sample`. Deschis / închis: `ui.study.gapOpen` (`pat:<slug>`). Test: `python3 tools/test_patterns.py`.

## Goluri și teorie

Ce ratezi la oral se înregistrează pe fiecare card, în `S.o[id]`: `mc` (index punct → de câte ori l-ai ratat; +1 la un punct neacoperit întreg, −1 la unul acoperit întreg, maximum 9), `m` (punctele ratate ultima dată), `w` (cel mult 3 afirmații marcate greșite de verdict). Se actualizează la fiecare „Salvează”, cu sau fără intervievator; la cardurile vechi, `m` valorează 1 per punct. `mergeState` le îmbină ca pe restul itemului.

- **Pe ecranul de verdict**: „Teorie pe ce ai ratat (N)” arată, pentru punctele neacoperite întreg (din bifele de acum), ce ai spus greșit și, pentru fiecare punct, propoziția din răspunsul model și punctele din fișa modulului cu cele mai multe cuvinte comune cu el (`relRank`, fără cuvinte de legătură și fără diacritice), plus grilele greșite din modul. Nu repetă aceeași propoziție la puncte diferite. În interviul simulat nu apare.
- **Progres › Ratate la oral**: golurile de pe toate cardurile, cele mai grele primele (ratări × prioritatea modulului, `gapList`), cu „Exersează cardul”.
- **Doar cu `sample`** (în artifact), la fiecare gol: „Explică-mi pe înțelesul meu” (`default`, fără cache; pornește din ce ai scris sau, în Studiu, din afirmațiile greșite păstrate; trei părți: Ideea, Unde s-a rupt gândirea ta, Spune-l la interviu) și „Verifică-te pe acest punct” (o întrebare nouă, într-un scenariu, `quick`; răspunsul e judecat cu `default`, `{"covered", "feedback"}`). Dacă acoperi punctul, golul e reparat: `mc` revine la 0 și punctul iese din `m`, fără să schimbe cutia cardului. În review reparația se aplică la „Salvează” (`run.fixed`); în Studiu, imediat, cu `gt` (timestamp de îmbinare pentru goluri: `itemT = max(t, gt)` în `mergeState` și `prune`), ca scadența Leitner să rămână pe `t`. Stările explicațiilor și ale întrebărilor stau în `ui.les` / `ui.chk` (nu se salvează în progres).
- **Alegerea cardurilor**: `wO` înmulțește cu `gapF` (până la ×2; fiecare ratare numără, cel mult 3 per punct), deci „Recomandate”, interviul simulat și planul favorizează cardurile cu goluri.
- **Plan**: sarcina `gap` pe seară („Ratate la oral: N goluri…”, 10 min) și `m-gap` în dimineața interviului, doar când există goluri.
- Test: `python3 tools/test_gaps.py`.

## Verificare AI

La un card oral poți scrie răspunsul sau îl poți dicta cu butonul „Dictează” (Web Speech, `ro-RO`, dacă browserul îl are). „Verifică cu Claude” (sau „cu DeepSeek”) trimite întrebarea, punctele cheie, răspunsul model și răspunsul tău, iar sursa verdictului se alege automat:

1. **Claude, prin capabilitatea `sample`** (în artifact): fără cheie, pe contul tău Claude, cu cerere de permisiune la prima folosire. E singura variantă care merge în artifact, pentru că CSP-ul paginii blochează orice `fetch` către alt host.
2. **DeepSeek**, doar dacă `sample` lipsește (aplicația rulată în afara artifactului): `https://api.deepseek.com/chat/completions`, model `deepseek-flash`, mod JSON, fără thinking, cu cheia din Progres › Setări. Verdictul (`covered[]`, `missing`, `wrong`, `feedback`) pre-bifează punctele; le poți schimba, iar scorul și cutiile Leitner se calculează ca înainte din bife. „Fără AI” păstrează bifatul manual.

- Cheia DeepSeek (doar în afara artifactului) se introduce în Progres › Setări › Verificare AI și stă doar în `localStorage` (`onapsis-deepseek-v1`), separat de progres: nu se sincronizează, nu intră în export sau în brief. Pe fiecare dispozitiv o introduci separat.
- Apelul DeepSeek pleacă direct din browser; DeepSeek răspunde la preflight CORS pentru orice origin. În artifact `fetch` e blocat de CSP, de aceea acolo se folosește `sample`. Cardurile rămân oricum utilizabile manual.
- Răspunsul tău nu se salvează în progres; stă doar în sesiunea curentă.
- Test: `python3 tools/test_ai.py` (DeepSeek, `sample` și microfonul simulate, nimic nu iese din mașină).

## Jurnal de încercări

Fiecare răspuns al lui Alex (și fiecare schimbare de setări, bifă de plan, poziție de lecție, reset) e un eveniment care nu se mai schimbă, într-un jurnal (`src/journal.js`, ADR 0003). `S` e proiecția jurnalului: o funcție pură (`Journal.project`) care dă exact ce dădeau `updQ` / `updO` / `updX` / `recordOral` peste starea veche. Aplicația citește `S` ca până acum; `updQ`, `updO`, `updX`, `updS`, kata-urile, golurile, planul, lecția, setările și resetul doar adaugă evenimente, iar proiecția se actualizează pe loc, nu din tot jurnalul.

- Forma evenimentului și tipurile (`answer`, `guess`, `gap`, `cfg`, `plan`, `lesson`, `hist`, `state`, `reset`) sunt descrise în capul lui `src/journal.js`. Ordinea e după timp, apoi după id; îmbinarea a două liste e reuniunea după id; un `reset` ascunde tot ce e mai vechi.
- În PWA (fără `window.claude`) jurnalul stă în IndexedDB (`onapsis-journal`: evenimente, coada netrimisă, instantaneul proiecției). O oglindă în `localStorage` (`onapsis-journal-v1`: proiecția + evenimentele încă neconfirmate de IndexedDB) face prima desenare sincronă; pornirea citește doar evenimentele de după instantaneu. Starea veche din `onapsis-prep-v1` se importă o dată, ca evenimente sintetice marcate `imported`. Sincronizarea veche prin `window.claude` nu rulează aici.
- În artifact (`window.claude`) nimic nu se schimbă: aceleași reguli (proiecția), dar `S` se păstrează în `onapsis-prep-v1` și se sincronizează ca până acum; nu există IndexedDB.
- Progres › Setări › Importă adaugă ce diferă ca evenimente sintetice (`Journal.importState`); id-urile sunt deterministe, deci același export importat de două ori nu dublează nimic.
- Teste: `node --test tools/unit/journal.test.mjs` (proiecție, import, reset, doi dispozitive, goluri, depozit, repornire fără reluare) și `python3 tools/test_journal.py` (IndexedDB real, oglinda, migrarea, artifactul).

### Sincronizarea

În PWA, jurnalul se sincronizează cu serverul propriu (`server/`, README-ul lui; tichetul 05). Alex introduce adresa și secretul o dată pe dispozitiv, în Progres › Setări › Serverul (cardul `vServerCard`, același pentru AI, Jarvis și sincronizare); Progres › Setări › Sincronizare arată doar starea și butonul „Sincronizează acum”. Perechea stă doar în `localStorage` (`onapsis-server-v1`, JSON `{ url, secret }`, singurul accesor `ServerConn` din `src/server_conn.js`, care ține și regulile de validare: `ServerConn.normUrl`, `validSecret`, `conn.valid()`; sincronizarea își ia legătura din `Conn.valid()`, iar `srvSave` / `srv-del` o repornesc prin `srvChanged`), nu în `S`, în jurnal, în export sau în brief. Fără ea aplicația merge ca înainte.

- `src/sync.js` (`JournalSync.create`, cod pur: `fetch`, cronometrele și `link` se injectează). Un ciclu trimite evenimentele netrimise în loturi de cel mult 500 (`POST /events`, antet `Authorization: Bearer <secret>`), le scoate din coadă doar după ce serverul le-a confirmat (`accepted` sau `duplicates`), apoi cere ce e nou după cursor (`GET /events?after=&limit=`) și îmbină cu `merge(events, { remote: true })`, până când `more` e fals. Cursorul stă lângă jurnal (`getAux("sync")`, legat de adresa serverului) și avansează abia după îmbinare. Nimic nu se pierde la o cădere în mijlocul unui lot: ce nu e confirmat rămâne în coadă, iar trimiterea repetată e idempotentă după id.
- Rulează la pornire, la `online`, la revenirea în prim-plan (`visibilitychange`) și după fiecare răspuns (cu 1,5 s de așteptare, ca mai multe răspunsuri să plece într-un singur lot). Eșecurile de rețea sau 5xx se reîncearcă cu pauze tot mai mari (2 s, 4 s, … până la 5 min); un secret greșit (401) oprește reîncercările și apare în stare; un eveniment refuzat de server (4xx) nu le blochează pe celelalte.
- Linia de stare din Setări (rândul „Setări” din Progres poartă un semn doar la o problemă: secret greșit, evenimente refuzate, jurnal șters de pe server): „La zi.” / „N netrimise.” / „Fără semnal · N netrimise.” / „Secret greșit.”, plus „Sincronizează acum”. Starea nu blochează nimic.
- Starea veche din `onapsis-prep-v1`, importată la prima pornire, intră în coadă (serverul nu o are); id-urile sunt deterministe, deci o copie de pe alt dispozitiv se ignoră.
- Teste: `node --test tools/unit/sync.test.mjs` (server fals în memorie, `tools/unit/fake_server.mjs`: un răspuns apare pe celălalt dispozitiv, răspunsuri date offline pe două dispozitive, reset, același eveniment de două ori, secret greșit, cădere în mijlocul unui lot, paginare și cursor) și `python3 tools/test_sync.py` (două dispozitive reale, server fals prin rutele Playwright).

### Conturile

ADR 0006: un secret pe persoană, deci un cont pe secret (glosarul: `CONTEXT.md` › Conturi). Serverul alege după secret partiția (`u#<id>`): fiecare cont are jurnalul, cursorul, epoca, ștergerea și plafonul zilnic `/ai` ale lui. Contul lui Alex e cel de dinainte (`APP_SECRET`, `u#alex`); celelalte stau în `server/.accounts.json` (vezi `server/README.md` › Conturile). Clientul nu are formular nou: persoana își pune adresa și secretul ei în Progres › Setări › Serverul, pe dispozitivul ei.

- `src/account.js` (`ServerAccount.create({ conn, storage, fetch })`, în `LIB_FILES`; în `app.js`: `Acct`, `acctRefresh`): `GET /me` → `{ id, name, address, profile }`, în cache în `localStorage` (`onapsis-account-v1`), legat de adresă și de o amprentă a secretului (alt secret = cont necunoscut). Nu intră în `S`, în jurnal, în export sau în brief. Se cere după „Salvează” (`srvChanged`), la pornire dacă nu e în cache și la „Testează AI”; „Șterge” îl uită. Un server fără `/me` (404, încă nerelansat) lasă totul ca înainte.
- Fără cont cunoscut, valorile sunt ale lui Alex (`ServerAccount.DEFAULT`), deci prompturile lui rămân identice. Cardul arată „Conectat ca: <nume>”.
- Prompturile: `ivProfile()` (`ServerAccount.profileLine`: profilul, gol = fără linie) și `addrNote()` (`addressLine`: la `f`, cere acordurile la feminin) intră în intervievator (`ivHead`, `ivTurnPrompt`, `ivVerdictPrompt`), goluri (`gapLessonPrompt`, `gapAskPrompt`) și „Întreabă” (`Ask.create({ note })`). Jarvis le primește prin `PrepApp.summary()` (`name`, `address`, `addressLine`, `profile`): `forName` înlocuiește „Alex” cu numele persoanei în instrucțiuni, în descrierile funcțiilor, în `instruction` / `message` din răspunsurile lor și în mesajele aplicației (`call.say` / `interrupt`), dar nu în conținut (punctele, desfășurările), unde „Alex” e chiar Alex.
- Teste: `node --test tools/unit/account.test.mjs`, testele de cont din `tools/unit/jarvis.test.mjs`, `python3 tools/test_account.py` și `cd server && python3 -m pytest tests/test_accounts.py`.

### Livrarea zilnică (comutatorul)

Grile-zilnice, tichetul 07 (ADR 0007, spec în `.scratch/grile-zilnice/`): un job programat pregătește zilnic un lot de grile, iar Alex îl acceptă din Telegram. Comutatorul care oprește sau pornește livrarea stă pe server, în partiția contului `alex`; ceasul de pe server (ADR 0008) îl citește înainte să pornească taskul, deci cu livrarea oprită nu pornește nicio sesiune.

- **Server** (`server/README.md` › „Livrarea zilnică”): `GET /delivery` → `{ "on": true, "last_batch": null }` (îl citesc contul `alex` și jobul, cu secretul livrării); `POST /delivery` cu `{ "on": false }` (doar contul `alex`; alt cont sau secretul livrării: 403); webhook-ul Telegram `/telegram/webhook` (secretul din antetul `X-Telegram-Bot-Api-Secret-Token`, chat-ul lui Alex) cu `/opreste`, `/porneste` și `/stare`. Starea nu se șterge la `POST /events/purge`.
- **Aplicație** (`src/delivery.js`, `ServerDelivery.create({ conn, fetch })`, în `LIB_FILES`; în `app.js`: `Dlv`, `vDelivery`, `dlvEnsure`): Progres › Setări › Livrarea zilnică arată starea („Pornită” / „Oprită”), data ultimului lot (sau „încă niciunul”) și butonul „Oprește livrarea” / „Pornește livrarea”. Apare doar cu serverul configurat și contul `alex` cunoscut (`Conn.configured() && Acct.known() && Acct.get().id === "alex"`; nu în artifact). Starea se citește de la server la fiecare deschidere a tabului Progres (o schimbare din Telegram se vede acolo), stă în `ui.dlv` și nu intră în `S`, jurnal, export sau brief.
- **Lansare**: `deploy.sh` cere `TELEGRAM_BOT_TOKEN`, `TELEGRAM_WEBHOOK_SECRET`, `TELEGRAM_CHAT_ID` și `DELIVERY_SECRET` toate patru (sau niciuna) și înregistrează webhook-ul după lansare. Pașii pentru Alex (BotFather, id-ul chat-ului, cele două secrete) sunt în `server/README.md`.
- Teste: `node --test tools/unit/delivery.test.mjs`, `python3 tools/test_delivery.py` și `cd server && python3 -m pytest tests/test_delivery.py`.

### Exportul și ștergerea jurnalului

Tichetul 09 (povestea 7 a specului „platforma”): datele rămân ale lui Alex. Doar în PWA (cu IndexedDB); artifactul păstrează vechiul „Exportă progresul” / „Importă” (text `S`), care merge neschimbat.

- **Progres › Setări › Salvare**: „Exportă jurnalul” descarcă `jurnal-apprep-AAAA-LL-ZZ.json`, iar „Importă jurnalul” încarcă un astfel de fișier. Exportul vechi (textul `S`, „Exportă progresul” / „Importă”) rămâne; un fișier de jurnal lipit în caseta „Importă” e recunoscut după `format` și intră pe aceeași cale ca fișierul.
- **Formatul fișierului** (`Journal.exportDoc`): `{ format: "ba-journal", version: 1, exportedAt, device, devices, count, events }`. `events` e tot jurnalul, în ordinea (t, id), cu textul lui Alex; `devices` are toate `dev` din evenimente plus dispozitivul care exportă. Nu conține adresa sau secretul serverului (funcția primește doar evenimente, iar testele verifică). Un `version` mai mare decât cel cunoscut e refuzat cu „actualizează aplicația”.
- **Importul** (`Journal.parseExport` + `J.merge`): reuniune după id, deci același fișier importat de două ori nu adaugă nimic și nu dublează. Merge fără semnal. Fișierul se validează întreg înainte: un eveniment fără id, timp sau tip refuză tot fișierul („Nu s-a importat nimic”); mesajele sunt în română (gol, nu e JSON, nu e jurnal, e export `S`, versiune mai nouă, evenimente stricate). Ce lipsea local intră în coada obișnuită de trimis, ca orice eveniment: serverul păstrează ce nu are și ignoră ce are (după id); ce exista deja aici nu se pune în coadă.
- **Ștergerea de pe server** (Progres › Setări › Sincronizare, doar cu serverul configurat): „Șterge jurnalul de pe server” deschide un panou, iar panoul cere cuvântul „sterge” (cu sau fără diacritice) și apoi „Șterge definitiv de pe server”. Un singur click nu șterge nimic. Trimite `POST /events/purge { "confirm": "purge-all-events" }`; copia locală nu se atinge (povestea 8). Ce nu ajunsese încă pe server (coada netrimisă) se trimite în continuare, fiindcă serverul nu-l avea.
- **Epoca serverului** (cea mai simplă variantă sigură): după o ștergere numerele de secvență pornesc din nou de la 1, deci cursorul păstrat de alt dispozitiv n-ar mai însemna nimic (ar sări peste evenimentele noi). De aceea fiecare răspuns de la `GET` / `POST /events` poartă `epoch`, un șir care se schimbă la fiecare ștergere (`"0"` cât serverul n-a fost șters niciodată). `JournalSync` o ține lângă cursor (`getAux("sync")` = `{ url, after, epoch }`). La o epocă diferită de cea păstrată: cursorul se reia de la 0 și epoca nouă se păstrează, iar ecranul arată „Jurnalul de pe server a fost șters…”. Atât: datele locale rămân, iar ce era deja trimis NU se retrimite singur (Alex tocmai a șters serverul). Prima epocă văzută doar se reține; un server fără `epoch` (mai vechi) nu schimbă nimic.
- **„Retrimite jurnalul local”** e singura cale de a pune tot jurnalul înapoi pe server: pune toate evenimentele locale în coada de trimis (`J.resendAll`, `store.markUnsent`), iar sincronizarea le trimite (serverul ignoră după id ce are deja; repetat, nu schimbă nimic). Importul unui fișier pe un dispozitiv care nu are evenimentele face același lucru pentru ce îi lipsea.
- **Brief**: `node export/make_brief.js <jurnal.json | progress.json> <out.md>` citește exportul de jurnal (`S` se calculează cu aceeași proiecție) sau exportul vechi `S`; același progres dă același brief pe amândouă.
- Teste: `node --test tools/unit/export.test.mjs` (formatul, textul și lipsa secretului, validarea, importul fără dubluri și offline, export → ștergere → import = aceeași proiecție, epoca pe două dispozitive, „Retrimite”, brief), `python3 tools/test_export.py` (butoanele, fișierul descărcat, confirmarea în doi pași, al doilea dispozitiv), `cd server && python3 -m pytest` (`tests/test_purge.py`, pe memorie și moto).
- **Neverificat pe serverul real (AWS)**: `POST /events/purge` pe DynamoDB real (testat doar pe moto), permisiunea IAM `dynamodb:BatchWriteItem` adăugată în `template.yaml` (nu s-a lansat), CORS pentru POST către `/events/purge` din browser (metodele GET și POST sunt deja permise) și o ștergere pe un jurnal mare (timpul funcției). Ștergerea nu e atomică (evenimentele și marcajele, apoi contorul, apoi epoca); în uz obișnuit, cu un singur utilizator, nu contează.

## Publicarea automată a PWA-ului

`docs/app` e un build comis (`npm run pages`), servit de GitHub Pages din `main`. Un lot acceptat din Telegram schimbă doar `src/loturi/` pe `main` (merge făcut de server), iar serverul nu poate construi PWA-ul, așa că workflow-ul `.github/workflows/pages.yml` face pasul care lipsea: la push în `main` cu modificări în `src/**`, `lib.mjs`, `build.mjs` sau `katas/**` (nu `docs/app/**`) rulează `node validate.mjs`, `node build.mjs`, `node --check dist/bundle-check.js` și `npm run pages`, iar dacă `docs/app` s-a schimbat face un commit cu `github-actions[bot]` direct în `main` (`"Publică PWA-ul (build automat)"`, fără trailer; permisiuni `contents: write`; un singur build o dată, prin `concurrency`). Nu se buclează: un commit făcut cu `GITHUB_TOKEN` nu pornește alte workflow-uri, iar `paths` nu cuprinde `docs/app/**`. Se poate porni și de mână (`workflow_dispatch`). Dacă `main` are protecție de ramură care interzice push direct, botul nu poate scrie: permite-i push-ul (sau lasă `npm run pages` manual). **Decizie nouă, de confirmat de Alex la îmbinarea PR-ului care adaugă workflow-ul** (e primul fișier din `.github/`).

## Publicare

Aplicația e publicată ca artifact Claude privat: https://claude.ai/artifact/PNwBxGppDYNrt1CYGpM7HT

Progresul stă în baza de date a artefactului, într-un document per utilizator (`data/users/<uid>/progress`), plus o copie locală în browser. Republicarea la același link păstrează progresul. Cheile stării: `q` grile, `o` carduri orale, `x` întrebări deschise, `k` exerciții, `p` sarcini bifate, `l` poziția lecției pe modul, `h` istoric, `c` setări. Dintr-o sesiune Claude: rulezi build-ul, apoi publici `dist/pregatire-onapsis.html` cu `url` setat la link-ul de mai sus.

## Jarvis (interviu vorbit)

Exersează › Jarvis e un dialog vocal cu un intervievator AI (Gemini Live, nivelul gratuit). Merge doar în aplicația PWA (https://alexxgalea.github.io/ba-quizz-learn/docs/app/; GitHub Pages servește rădăcina ramurii `main`): în artifact nu există microfon, iar CSP-ul blochează conexiunile, deci tab-ul trimite la PWA. Cheia Gemini (doar ca rezervă, cât nu e configurat un server) stă în `localStorage` (`onapsis-gemini-v1`); adresa și secretul serverului în `onapsis-server-v1`. Niciuna nu intră în starea aplicației, în export sau în brief.

Designul, deciziile și rezultatele probei de pe telefon: `docs/superpowers/specs/2026-10-22-jarvis-voice-interviewer-design.md`. Pe scurt:

- **Trei cusături**: `Live` (GeminiLive | FakeLive), `Audio` (BrowserAudio | FakeAudio), `PrepApp` (app.js | stub). `Call` și `Jarvis` stau peste ele. Fiecare fișier merge în pagină (declarații globale) și în Node (`module.exports`), fără importuri între ele.
- **Jetonul de la server** (platforma, tichetul 08; `server/README.md` are contractul `POST /live-token`). Cu serverul configurat (adresă + secret, introduse în Progres › Setări › Serverul (același card apare și în Jarvis) și păstrate în `localStorage`, cheia `onapsis-server-v1`, JSON `{url, secret}`), Jarvis nu mai are câmp pentru cheia Gemini: la pornire cere un jeton (`LiveToken`, înainte de microfon, deci fără semnal vezi „Fără conexiune la server” și nu apare nicio cerere de permisiune), iar `GeminiLive` deschide `BidiGenerateContentConstrained?access_token=` pe v1beta. `cfg.getToken()` se cheamă la pornire, la reconectare când jetonul ține mai puțin de `renewMs` (12 minute: o conexiune ține ~10 minute, deci cu un prag de 5 jetonul ar putea expira între două reconectări) și o singură dată când Gemini refuză jetonul curent. Reconectările la `goAway` merg cu același jeton și cu handle-ul de reluare. Cu un jeton NOU handle-ul vechi nu e documentat: dacă e refuzat, sesiunea repornește curat și anunță `restarted`; Jarvis retrimite contextul (lecția: următoarea bucată vine cu `recap` de la ultima bucată auzită, cu `continuare: true`; antrenamentul: modelul e trimis la `next_card`). La fel după o redeschidere (`reopened`). Proba pe API-ul real: `docs/probe-jeton-live.html`. Fără server configurat rămâne, ca rezervă veche, câmpul pentru cheia Gemini (`onapsis-gemini-v1`); după prima sesiune pornită cu serverul cheia veche se șterge din browser.
- **PrepApp** (`window.PrepApp`, în `app.js`): `next`, `record` (aceeași logică ca `oralSave`, prin `recordOral`), `theory`, `summary`, `log`, iar pentru Lecție `sheet`, `lessonHeard`, `lessonDone`, `lessonRec`. Rândurile din istoric au `kind: "jarvis"`; cele de lecție au și `lesson: true`.
- **Teste**: `tools/unit` (Node, câte un fișier pe modul), `tools/test_audio.py`, `tools/test_prepapp.py`, `tools/test_jarvis.py` (înlocuitorii din `tools/jarvis_fakes.js` se injectează prin `window.__jarvisFakes`).
- **Publicare PWA**: `npm run build && npm run pages`, apoi commit și push (sau, pentru un merge în `main` care atinge sursele, automat: README › Publicarea automată a PWA-ului). GitHub Pages servește `docs/app` din ramură (Settings › Pages › Deploy from a branch › `/docs`).

## Lecție (Jarvis explică o fișă)

În Exersează › Jarvis, „Ascultă lecția recomandată” (și lista tuturor modulelor) pornește o lecție: Jarvis explică fișa modulului cu voce tare, **bucată** cu bucată, iar Alex doar ascultă. Pe fiecare fișă din Studiu apare butonul „Ascultă”. Ambele există doar în PWA. Vocabularul (Lecție, Bucată, Poziția lecției, Fereastra de ascultare, Pauză, Mut, Vorbește) e în `CONTEXT.md`, decizia „live, nu audio pregenerat” în `docs/adr/0001-lectie-live-nu-audio-pregenerat.md`, iar spec-ul și tichetele în `.scratch/lectie-live/` și, pentru secvențe și cartonașe, în `.scratch/lectie-sincronizata/`. În vocabular intră și Secvență și Cartonaș.

- **Bucăți și secvențe**: sursa e fișa (`PrepApp.sheet`). O bucată e un punct și se împarte în **secvențe**, câte una pe câmp al desfășurării: `problema` → `ideea` → `exemplu` (sau `analogie`) → `pas` → `cpp` (cu „Unde nu ține”) → `punct`; câmpurile care lipsesc se sar, iar „Legătură” nu are secvență. Un modul fără desfășurări (`dbmodels`, `aws`, `django`) are o singură secvență, `punct`: Jarvis nu inventează exemple. Secvențele le face aplicația (`lessonSequences`, funcție pură în `src/jarvis.js`), nu modelul. `next_chunk` întoarce **o singură** secvență, `{ kind, n, total, module, k, of, tip, continut, instruction }` (modelul nu o vede pe următoare), iar `repeat_chunk` o reia pe prima a bucății curente; instrucțiunea cere: spune doar ce e pe cartonaș, în 10–15 secunde, cu o singură idee, rar și în propoziții scurte (regula „o idee, nu enumera” e doar la secvențele cu o singură idee și la cele de tablă; harta, capcanele, recapitularea și punctul-paragraf al modulelor fără desfășurări păstrează ritmul lent, fără limită de timp și fără „nu enumera”, fiindcă ele enumeră). Aplicația cere secvența următoare după `spoken` și o pauză de `SEQ_GAP_MS` (4 s; între două trepte ale aceleiași scheme, `STEP_GAP_MS`, 2 s; constante în `src/jarvis.js`; Repetă, Pauză, Sari, Vorbește și o întrebare o anulează; după o pauză scurtă, Reia cere secvența următoare, nu reia bucata); fereastra de ascultare se deschide doar după ultima secvență a bucății. Lecția se deschide cu harta modulului (fără hartă, ideea principală), apoi vin bucățile; la final, `capcane` (formulările de evitat) și `recap` (grupurile din hartă, fără hartă ideea principală; text scris de aplicație, din care Jarvis recapitulează), apoi rămas-bun. Punctele, harta și desfășurările nu intră în instrucțiunile de sistem (`buildLessonSystem`): vin pe rând, prin `next_chunk`. Funcțiile lecției: `next_chunk`, `repeat_chunk`, `pause_session`, `end_session`.
- **Ecranul lecției**: tab-urile sunt ascunse, iar lecția se încheie cu „×” (două atingeri). Repetă, Pauză și Sari stau fix jos; pe „Mut”, deasupra lor apare Vorbește. Mut, Reset și transcrierea sunt sub cartonaș. Un cartonaș nou se vede de la început, iar pagina se derulează dacă e lung. La final, „Gata” te întoarce la modulul de unde ai pornit.
- **Cartonașul**: ecranul arată, pentru fiecare secvență, tabla (la punctele cu `Tablă`, vezi Desfășurări) sau, la celelalte, textul ori codul din care vorbește Jarvis. Tipurile: `harta` (problema și grupurile), `problema`, `ideea`, `exemplu` (cod colorat, întreg), `pas` (rânduri), `analogie`, `cpp`, `punct`, `capcane`, `recap` și `intrebare`. Starea lecției expune `lessonView().card` (`{ tip, continut }`, plus `eticheta` la „Mai simplu” și „Alt exemplu”), `.sub` și `.mode`; ecranul le randează cu `jvCard` / `jvSub`. **Cartonașul se schimbă la sunet**: la `deliver` cel nou stă în așteptare (`lz.pend`), iar `showPending` îl pune pe ecran (`lz.shown`) abia când `Call` trece în `speaking`; o pauză sau o întrerupere aruncă ce n-a început să sune. **Cuvintele cheie ale tablei apar când sunt spuse**: cartonașul unui punct cu `Tablă` începe fără cuvinte (schema și codul vin întregi, odată cu secvența), iar `revealWords` adaugă un cuvânt când rădăcina lui (litere mici, fără diacritice, fără ultimele 3 litere, cel puțin 4 rămân; cuvintele de cel mult 4 litere, ca „for”, „set”, „task”, se potrivesc întregi, cu terminații de plural sau de articol, nu ca prefix; toate cuvintele lui de cel puțin 3 litere, fără cifre) e în transcrierea modelului; la `spoken` apar toate cele rămase, în ordinea din fișă (`lessonView().card.continut.cuvinte` are doar ce s-a arătat). **Ecranul treptelor** (`jvBoard`): schema se vede întreagă, treapta curentă (`card.continut.treapta`) are fundal `--accent-soft` și bordură `--accent`, cele trecute sunt normale, cele care urmează estompate (~40%), săgeata în accent și cauza în `--muted`; fără `treapta` schema arată ca înainte. **Robotul și laserul** (`jvRobot`, `jvLaserEl`, `jvLaser`; varianta B din `docs/prototip-tabla.html`): în lecția cu ecran, robotul (SVG inline, `#jv-bot`) ia locul bulei din bara de stare; fața urmează `st.phase` (`--ok` vorbește și gura se mișcă, `--warn` se gândește și ochii privesc în sus, `--line-strong` pauză sau conectare cu ochii închiși, `--accent` altfel, iar antena e verde când ascultă), iar nivelul vocii (`--lv`) intră ca strălucire. „Doar audio” și ecranul Jarvis din afara lecției păstrează bula (`#jv-orb`). Pe o schemă cu trepte, laserul (`#jv-laser`) stă pe marginea dreaptă a schemei, la mijlocul treptei curente: redesenarea îl pune întâi unde a fost (`ui.jv.laser`), iar `jvLaser` îl mută după randare, ca tranziția (.5 s) să se vadă; se estompează la pauză și când ascultă, iar fără schemă cu trepte nu apare. Fără animații la `prefers-reduced-motion`. Cuvintele ideii rămân pe toate treptele (la `showPending` se mută de la treapta dinainte, ca deja arătate, iar cartonașul de treaptă are `cuvinte: []`). Cuvântul spus acum (`card.continut.curent`, indexul în lista arătată; `revealWords` îl ia pe ultimul apărut) e evidențiat, cele de dinainte sunt estompate (~50%); la `spoken` niciunul nu e curent. Contează doar replicile turei curente: un apel de funcție (`tool`) fixează `oldMax`, iar replicile mai vechi, și continuarea lor întârziată, nu mai au efect. Nici răspunsul la o întrebare liberă nu dezvăluie cuvinte: replicile din timpul întrebării nu contează, iar `spoken` de după răspuns lasă tabla cum era. În „Doar audio” nu există potrivire. **Subtitrarea vie** (`jvSub`, `lz.subId`) e **oprită implicit**; comutatorul „Subtitrare” din setările Jarvis (`subs` în `onapsis-jarvis-v1`, citit la pornirea lecției, expus ca `lessonView().subs`) o arată sub cartonaș, cu ultimele două rânduri din transcrierea modelului, golită la fiecare schimbare de cartonaș; blocul „Transcriere” rămâne ca istoric. Orice spune Jarvis are cartonaș: la o întrebare liberă a lui Alex apare `intrebare` (doar întrebarea lui, dacă transcrierea intrării a ajuns; răspunsul apare doar ca subtitrare, deci doar cu subtitrarea pornită), la „mai simplu” și „exemplu” cartonașul bucății rămâne, cu eticheta „Mai simplu” sau „Alt exemplu” (recunoscute din transcrierea intrării, cereri de cel mult 8 cuvinte), iar când Jarvis revine la lecție revine și cartonașul bucății.
- **„Cu ecran” și „Doar audio”**: la pornire, în `vLessonHome`, Alex alege cum ascultă; alegerea stă în `onapsis-jarvis-v1` (`mode`: `ecran` sau `audio`), nu în starea de progres. Pe „Cu ecran”, Jarvis poate trimite la ce e pe ecran (instrucțiunile `SEQ_INSTR`). Pe „Doar audio”, secvențele și ritmul sunt aceleași, dar instrucțiunile (`SEQ_INSTR_A`, și cele de sistem) nu trimit niciodată la ecran, iar codul se povestește în cuvinte; ecranul arată doar Pauză, Repetă, Sari și Vorbește, fără cartonaș și fără subtitrare. Mut-ul nu depinde de mod (patru combinații).
- **Bucata întreruptă se reia de la prima secvență**: „Repetă”, reluarea după o pauză lungă sau după semnal pierdut și repornirea sesiunii (`fresh`) nu intră în mijlocul unui exemplu, ci reiau bucata de la prima ei secvență; `lessonHeard` se scrie doar după ultima secvență auzită până la capăt.
- **Fereastra de ascultare**: după ce o bucată s-a redat toată (`spoken` din `Call`), aplicația redă un sunet scurt (`audio.beep("window")`) și deschide microfonul 3 s (`clock.after`). Tăcere → `Bucata următoare`; voce → trecerea automată se anulează până răspunde Jarvis, apoi se deschide o fereastră nouă. Ceasul îl ține aplicația, nu modelul. Cât vorbește Jarvis, microfonul nu ajunge la server (`halfDuplex` forțat în lecție).
- **Mut și Vorbește**: pe Mut nu există fereastră, bucățile curg una după alta, iar microfonul ajunge la server doar cât e ținut apăsat „Vorbește” (apăsarea oprește redarea; eliberarea trimite `audioStreamEnd`). Mut-ul se ține minte în `onapsis-jarvis-v1` (setările Jarvis), nu în starea de progres. Poarta microfonului stă în `Call` (`mic`, `talk`).
- **Pauză**: `audio.pause()` îngheață contextul, deci coada rămâne; sub ~10 minute redarea continuă din aceeași secundă, altfel (sau după o conexiune pierdută) bucata se reia de la prima secvență. Pauza vine din buton sau prin voce.
- **Semnal pierdut**: în lecție reîncercările durează ~60 s (`retryMs`); după reconectare Jarvis spune „Reiau de unde am rămas” și reia bucata. Dacă nu revine, `Call` (cu `survive`) rămâne pe pauză, `audio.beep("warn")` avertizează, iar „Reia” redeschide sesiunea.
- **Poziția lecției**: `S.l[modul] = { n, d, t }` (bucata ascultată cel mai departe, data ultimei terminări, timestamp), îmbinată pe modul după `t`; un reset o șterge. Avansează doar când o bucată s-a redat toată (nu la Sari, nu la o bucată întreruptă). Recomandarea (`PrepApp.lessonRec`): lecția începută, altfel modulul cu cea mai mare nevoie dintre cele neterminate în ultimele 2 zile, fără Bonus și fără „Comportamental”. **Resetarea** (`PrepApp.lessonReset`, butonul „Resetează lecția” sub butonul recomandat și „Resetează” în lista modulelor, doar pentru lecțiile începute) pune poziția pe zero fără să șteargă data ultimei terminări și fără să pornească lecția; `t` nou, deci câștigă la îmbinare. În lecția în curs, butonul „Reset” (în rândul Pauză, Repetă, Sari; a doua atingere confirmă, „Sigur?”) face `Jarvis.restart()`: poziția pe zero și modelul reia de la ideea principală. Ecranul Jarvis arată jos „Versiune <hash>” (generat la build), ca să se vadă dacă telefonul rulează varianta nouă.
- **Ce nu face**: nu scrie în scor, cutiile Leitner, goluri sau întrebările deschise; rândul din istoric (`lesson: true`) nu scade din bugetul serii; întrebările libere nu se salvează nicăieri.
- **Neterminat, în așteptarea probei din metrou** (`docs/probe-lectie-metrou.html`, tichetul 01): ecranul stins (tichetul 10) și butoanele căștilor prin Media Session (tichetul 11). Până atunci ecranul stins rămâne pauză, iar controlul se face din butoanele de pe ecran și din voce.
- **Teste**: `tools/unit/lesson.test.mjs` (Jarvis peste `Call` real), `call.test.mjs`, `audio.test.mjs`, `live.test.mjs`, `tools/test_lesson.py` (aplicația și ecranele), `tools/test_audio.py` (pauza și sunetele într-un Chromium real).

## Întreabă despre asta

Sub explicația unei grile, într-o fișă din Studiu și la fiecare gol din Progres › Ratate la oral (inclusiv în review-ul unui card oral) apare butonul „Întreabă despre asta”: o conversație scurtă cu modelul, limitată la tema zonei de teorie.

- **Limitare**: `src/ask.js` pune materialul zonei în instrucțiuni și cere răspuns JSON `{on_topic, answer}`. Dacă `on_topic` e fals, ecranul arată o frază fixă („Aici răspund doar despre …”), niciodată textul modelului. Întrebarea intră ca date între `<<<` și `>>>`, fără acești markeri, cu cel mult 400 de caractere; cel mult 6 schimburi pe context, iar „Întrebare nouă” resetează.
- **Context** (`askCtx` în `app.js`): `mcq:<id>` (grila, variantele, explicația, ce ai ales), `sheet:<modul>` (fișa) și `gap:<card>:<punct>` (cardul, punctul ratat, răspunsul model, afirmațiile marcate greșite).
- **Sursă**: `sample` în artifact (Claude), altfel Gemini cu cheia de la Jarvis (`gemini-3.8-flash`, REST), altfel DeepSeek. Fără nicio cheie, blocul spune ce să adaugi.
- **Nu se salvează**: conversația stă în `ui.ask`, nu în progres, export sau sincronizare.
