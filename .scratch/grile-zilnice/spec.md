Status: ready-for-agent

# Livrarea zilnică de grile, cu profesorul și acceptarea din Telegram

Hotărât în sesiunea de grilling din 1–13 decembrie 2026, cu prototipul formatului pe ramura `prototype/explicatie-grile`. Decizia de arhitectură e ADR 0007; vocabularul (Grilă, Explicație, Lot, Livrarea zilnică, Corelație, Misiunea, Profil de cunoștințe) e în `CONTEXT.md`; hotărârile, în `docs/imbunatatire.md` › Hotărâri.

## Problem Statement

Grilele sunt forma cu care Alex învață cel mai mult, dar au trei probleme.

1. **Explicațiile presupun ce Alex nu știe încă.** Încep cu răspunsul („Pe scurt”), folosesc cuvinte nedefinite, iar pașii nu se leagă în cap. Alex nu e convins de formatul de acum. A rezolvat aceeași problemă la glosar (pionierul CI/CD, 27 noiembrie), dar sub grile nu.
2. **Conținutul crește doar când Alex stă la o sesiune.** Fiecare grilă nouă și fiecare explicație rescrisă cere o seară cu un agent. Grilele de acum le recunoaște după formă, iar multe puncte ale fișelor au o singură grilă sau niciuna. Doar `asyncio` are grilele legate de puncte, deci nimic nu arată unde sunt găurile.
3. **Misiunea s-a schimbat.** Interviul a trecut, iar Alex lucrează acum la Onapsis, pe backend Python și frontend React/TS. Explicațiile vorbesc încă despre interviu („La interviu”), iar corelațiile sunt scrise de la caz la caz, uneori forțate.

## Solution

**Livrarea zilnică.** În fiecare zi la 11:40 (ora României), un task programat pe claude.ai rulează un job care „vizitează” un modul, P1 întâi, apoi P2 și P3:

1. Întâi leagă grilele modulului de punctele fișei, dacă nu sunt legate.
2. Apoi rescrie explicațiile grilelor existente în formatul nou, cu skill-ul **profesor**.
3. La urmă scrie grile noi pe punctele cu cele mai puține grile, din unghiuri noi.

Ce produce o rulare e un **lot** de cel mult 8 itemi: întâi rescrierile, apoi până la 3 grile noi.

**Poarta.** Lotul trece întâi printr-o poartă automată:
- un rezolvitor orb, care răspunde la grilă fără să-i vadă explicația;
- o sursă primară pentru fiecare fapt;
- codul grilelor rulat de verdat;
- toate verificările proiectului.

Un item care pică se aruncă, nu se repară.

**Acceptarea din Telegram.** Lotul ajunge la Alex pe Telegram, un mesaj pe item, cu ✓ / ✗ și cu „Acceptă tot ce a rămas”. Ce acceptă intră în `main`, iar Pages îl publică. Ce respinge nu intră; dacă scrie și motivul, itemul trece pe lista „de refăcut” a rulării următoare.

**Un singur lot în așteptare.** Cât un lot n-a primit răspuns, rularea zilnică nu face altul: doar amintește o dată pe zi, iar după 3 zile oprește singură livrarea.

**În aplicație:**
- Sarcina „Lotul de azi” din plan pornește un quiz cu itemii lotului.
- Progres › Livrarea zilnică arată starea și are butonul „Oprește” / „Pornește”. Același comutator merge și din Telegram, cu `/opreste` și `/porneste`.

**Formatul nou al explicației** (forma C a prototipului, cu analogia din forma B, fără limite de lungime):
- Varianta aleasă e explicată imediat după răspuns.
- Urmează problema concretă și o analogie cu maparea spusă.
- Apoi cuvintele de care depind pașii și pașii, câte o idee pe pas.
- La final: celelalte variante, corelațiile cu sens, „Cum o spui”, Verifică-te și sursa.

**Skill-ul `profesor`** scrie toate explicațiile, după ce face `/teach` să explice bine:
- pornește de la misiune și de la profilul de cunoștințe;
- pune sursele înaintea memoriei modelului;
- nu folosește termeni nedefiniți;
- tratează confuziile ca semnal;
- sprijină reamintirea.

Nu pune întrebări: e un profesor care scrie.

## User Stories

### Explicația nouă

1. Ca Alex, vreau ca explicația unei grile să-mi spună imediat de ce e greșită varianta pe care am ales-o, ca să nu caut prin text răspunsul la greșeala mea.
2. Ca Alex, vreau ca explicația să pornească de la o problemă concretă („programul se oprește pe rândul care construiește setul”), nu de la o definiție, ca să știu de ce contează ideea.
3. Ca Alex, vreau ca fiecare cuvânt de care depind pașii să fie definit înainte de pași, în cuvinte pe care le știu deja, ca pașii să se lege în cap.
4. Ca Alex, vreau pași numerotați, câte o idee pe pas, care folosesc doar cuvintele definite, ca să pot urmări mecanismul fără să țin multe lucruri în minte.
5. Ca Alex, vreau o analogie care își spune maparea (ecusonul = câmpurile, numărul cuierului = hash-ul), ca să știu ce piesă a analogiei corespunde cărei piese reale și unde se oprește.
6. Ca Alex, vreau ca explicația să fie cât de lungă trebuie ca să se înțeleagă, nu tăiată la un număr de cuvinte, fiindcă înțelegerea contează mai mult decât lungimea.
7. Ca Alex, vreau corelații doar cu lucruri care au același mecanism, nu doar aceeași temă, și să mi se spună unde nu mai țin, ca o comparație să mă ajute, nu să mă încurce.
8. Ca Alex, vreau ca o explicație fără o corelație reală să nu aibă niciuna, ca să nu citesc legături forțate.
9. Ca Alex, vreau corelațiile întâi cu experiența mea (Django/DRF, React, Celery, Elasticsearch, Docker Swarm, Keycloak, computer vision), apoi cu munca de la Onapsis, apoi cu alte grile și puncte, apoi cu C++, în ordinea în care îmi folosesc.
10. Ca Alex, vreau ca „La interviu” să devină „Cum o spui”: o frază precisă pe care o spun unui coleg, într-un review sau la un interviu, fiindcă acum lucrez, nu mă pregătesc de interviu.
11. Ca Alex, vreau ca „Cum o spui” și răspunsul de la „Verifică-te” să fie strânse până le ating, ca să încerc întâi singur.
12. Ca Alex, vreau ca fiecare explicație să numească o sursă primară pe care o pot citi, ca să pot verifica și aprofunda.
13. Ca Alex, vreau ca explicațiile vechi, nerescrise încă, să se afișeze ca până acum, ca aplicația să meargă în timpul trecerii.
14. Ca Alex, vreau ca Studiu › Formulări și întrebările deschise să meargă la fel pe explicațiile rescrise, fiindcă depind de „Cum o spui” și de Verifică-te.
15. Ca Alex, vreau ca explicația nouă să se citească bine pe telefon, la 360 px, în light și dark, fiindcă acolo învăț.

### Profesorul

16. Ca Alex, vreau ca toate explicațiile scrise de acum (grile, termeni din glosar, desfășurări) să urmeze aceleași principii, dintr-un singur loc, ca să nu primesc stiluri diferite în ecrane diferite.
17. Ca Alex, vreau ca profesorul să știe de ce învăț acum (misiunea) și ce știu deja (profilul), ca să nu-mi explice ce știu și să lege ideile noi de ce cunosc.
18. Ca Alex, vreau ca profesorul să pună faptele pe surse primare, nu pe memoria modelului, ca să nu învăț ceva fals.
19. Ca Alex, vreau ca profesorul să scrie despre Onapsis doar ce e public, fiindcă repo-ul e public și n-am voie să public nimic din interiorul firmei.
20. Ca Alex, vreau să pot chema profesorul și de mână, pe o singură grilă, ca să rescriu o explicație care nu m-a ajutat.
21. Ca Alex, vreau ca profesorul să nu-mi pună întrebări: dacă îi lipsește ceva, își spune presupunerea și scrie mai departe.

### Rularea zilnică

22. Ca Alex, vreau ca în fiecare zi să primesc un lot nou, fără să pornesc eu nimic, ca aplicația să crească și când n-am timp de sesiuni.
23. Ca Alex, vreau ca o rulare să lucreze pe un singur modul, ca lotul să fie coerent și să-l pot citi ca pe o temă.
24. Ca Alex, vreau ca modulele să vină în ordinea priorității (P1, apoi P2, apoi P3), fără Bonus și P4, ca să întăresc întâi ce folosesc cel mai mult.
25. Ca Alex, vreau ca un modul nelegat de puncte să fie legat la prima vizită, ca rapoartele „fără grilă” să arate găurile reale.
26. Ca Alex, vreau ca explicațiile existente ale unui modul să fie rescrise înaintea grilelor noi, fiindcă le lucrez deja.
27. Ca Alex, vreau ca grilele noi să fie pe punctele cu cele mai puține grile și din alt unghi decât cele existente (cod față de concept, alt nivel), ca un răspuns corect să însemne că știu ideea, nu grila.
28. Ca Alex, vreau ca un lot să aibă cel mult 8 itemi, ca „Lotul de azi” să fie o sarcină de seară, nu o seară întreagă.
29. Ca Alex, vreau ca un modul să fie „gata” când toate explicațiile lui sunt rescrise și fiecare punct are cel puțin 2 grile, dintre care una de nivel 2 sau 3, ca livrarea să treacă mai departe.
30. Ca Alex, vreau ca după ultimul modul livrarea să ia temele din lista mea și, fără teme, să-mi spună „Nimic de făcut” și să se oprească singură.
31. Ca Alex, vreau ca livrarea să nu scrie niciodată fișe, puncte sau module noi, fiindcă ce învăț hotărăsc eu, într-o sesiune cu un agent.
32. Ca Alex, vreau ca itemii pe care i-am respins cu motiv să fie refăcuți primii la rularea următoare, ca motivul meu să conteze.
33. Ca Alex, vreau ca grilele noi să nu aibă indicii de formă (varianta corectă mai lungă, cuvinte absolute doar în cele greșite), ca regulile de acum să țină și pentru ele.

### Poarta

34. Ca Alex, vreau ca o grilă pe care un al doilea agent n-o poate rezolva orb (fără explicație) la varianta corectă, sau la care găsește două variante apărabile, să fie aruncată înainte să ajungă la mine.
35. Ca Alex, vreau ca o grilă cu cod al cărei răspuns e o ieșire sau o excepție să fie rulată, iar rezultatul să fie exact varianta corectă, ca să nu învăț o ieșire greșită.
36. Ca Alex, vreau ca fiecare fapt dintr-o grilă sau explicație să aibă o sursă primară, notată unde se notează faptele verificate, ca să pot verifica oricând.
37. Ca Alex, vreau ca un lot să treacă de toate verificările proiectului (validarea, indiciile de formă, variantele greșite lângă explicația lor, rândurile de cod, testele, capturile la 360 px) înainte să-l văd.
38. Ca Alex, vreau ca o rulare a cărei poartă a respins tot, sau ale cărei verificări au picat, să-mi trimită pe Telegram motivul într-un rând, iar ramura să rămână, ca să știu ce s-a întâmplat.

### Telegram

39. Ca Alex, vreau ca fiecare item al lotului să-mi vină pe Telegram ca mesaj separat, cu tot textul (întrebarea, codul, variantele cu varianta corectă marcată, explicația), ca să hotărăsc fără să deschid altceva.
40. Ca Alex, vreau ca la o explicație rescrisă să văd și explicația veche, ascunsă sub un spoiler, ca să compar.
41. Ca Alex, vreau ✓ / ✗ sub fiecare item și „Acceptă tot ce a rămas” la final, ca un lot bun să mă coste o atingere.
42. Ca Alex, vreau să pot scrie un motiv când resping un item, opțional, ca rularea următoare să-l refacă ținând cont de el.
43. Ca Alex, vreau ca după ce am hotărât toți itemii, cei acceptați să intre în aplicație fără alt pas, iar Telegram să-mi spună că lotul se publică.
44. Ca Alex, vreau ca un lot complet respins să nu lase nimic în urmă, ca respingerea să fie curată.
45. Ca Alex, vreau ca doar chat-ul meu de Telegram să poată accepta, respinge sau opri livrarea, fiindcă un lot schimbă conținutul tuturor conturilor.
46. Ca Alex, vreau `/opreste`, `/porneste` și `/stare` în Telegram, ca să controlez livrarea fără să deschid aplicația.
47. Ca Alex, vreau ca un lot fără răspuns să-mi fie amintit o dată pe zi, nu repetat ca lot nou, ca să nu se adune mesaje necitite.
48. Ca Alex, vreau ca după 3 zile fără răspuns livrarea să se oprească singură și să-mi spună asta, ca jobul să nu ruleze degeaba.

### Aplicația

49. Ca Alex, vreau în planul zilei o sarcină „Lotul de azi” în zilele cu lot nou, care pornește un quiz doar cu itemii lotului (grile noi și grile cu explicația rescrisă), ca să lucrez ce a intrat fără să caut.
50. Ca Alex, vreau în Progres › Livrarea zilnică starea livrării (pornită, oprită, lot în așteptare), data ultimului lot și butonul „Oprește” / „Pornește”, ca să o controlez din aplicație.
51. Ca Alex, vreau ca doar contul meu să vadă și să folosească butonul, fiindcă celelalte conturi doar primesc conținutul.
52. Ca altă persoană cu cont, vreau ca grilele și explicațiile acceptate să-mi apară ca oricare altele, fiindcă și eu învăț din ele.
53. Ca Alex, vreau ca progresul meu pe o grilă cu explicația rescrisă să rămână (cutia, istoricul), fiindcă întrebarea și variantele nu se schimbă.
54. Ca Alex, vreau ca un lot acceptat greșit să poată fi retras întreg, iar explicațiile rescrise să revină singure la cele vechi, ca o greșeală să fie ieftină.
55. Ca Alex, vreau ca după retragerea unui lot aplicația să meargă normal, chiar dacă am răspuns deja la grilele lui.

### Întreținerea

56. Ca agent care lucrează în repo, vreau ca regulile de explicare să fie într-un singur loc (skill-ul profesor), iar `CLAUDE.md` să trimită la el, ca să nu urmez două versiuni.
57. Ca agent, vreau ca lotul să fie un dosar cu un fișier pe item, ca respingerea, retragerea și conflictele cu sesiunile interactive să fie simple.
58. Ca agent, vreau ca poarta mecanică să fie o singură comandă pe un lot, ca rularea zilnică și eu să o rulăm la fel.

## Implementation Decisions

### Formatul explicației

- Forma nouă e recunoscută după câmpul `Problema` (ca la glosar, unde termenii fără `Problema` se afișează ca înainte). Explicațiile vechi rămân valide și se afișează neschimbat.
- Câmpurile formei noi, în ordinea de pe ecran:
  1. `Pe scurt`: răspunsul, o frază.
  2. Varianta aleasă: `Varianta greșită B/C/D`, cea aleasă de Alex, imediat sub răspuns.
  3. `Problema`: povestea concretă.
  4. `Analogie`: cu maparea spusă.
  5. `Cuvinte`: listă `termen: definiție`, câte trebuie.
  6. `Cum merge`: pași numerotați, câte o idee pe pas, câți trebuie.
  7. `Exemplu`: opțional, cod cu rânduri de cel mult 36 de caractere.
  8. Celelalte variante greșite.
  9. `Legătură`: corelațiile, opțional.
  10. `Cum o spui`: strâns.
  11. `Verificare` + `Răspuns verificare`: răspunsul strâns.
  12. `Citește`: sursa primară, link https.
- Rămân obligatorii câmpurile de care depind alte ecrane: `Context` (pe grilă), `Verificare` + `Răspuns verificare` (întrebările deschise), `Cum o spui` (Formulări) și câte o `Varianta greșită` pentru fiecare variantă greșită (`xcheck`, `cues`).
- Fără limite de lungime pe cuvinte (hotărârea lui Alex). Rămân limitele de coloane la cod și regulile despre indiciile de formă.
- **„La interviu” devine „Cum o spui”.** Parserul acceptă ambele nume pentru același câmp. Etichetele din aplicație (review, Formulări) spun „Cum o spui”. Explicațiile vechi nu se rescriu doar pentru nume.
- Afișarea formei noi refolosește componentele formatului pentru începători din glosar: lista de cuvinte, pașii numerotați, răspunsul ascuns până la atingere, sursa. Nu folosește cele trei benzi ale glosarului: ordinea de mai sus e forma C a prototipului.

### Lotul

- Un lot e un dosar datat (data rulării), cu un fișier pe item. Sunt trei feluri de item:
  - **Grilă nouă:** datele grilei (cu `lot`, `pt` și id nou, unic pe modul, niciodată refolosit) și explicația ei.
  - **Rescriere:** o explicație pentru un id existent, care la build o acoperă pe cea veche, lăsată neatinsă.
  - **Legare de puncte:** câmpurile `pt` pentru grilele unui modul și marcarea modulului ca legat, ambele aplicate la build peste datele existente.
- Build-ul, validarea și toate utilitarele care citesc grile și explicații încarcă loturile după datele de bază, prin același loc (încărcarea datelor și construirea explicațiilor din biblioteca de build). Așa văd toate același conținut.
- Lista modulelor legate de puncte se formează din lista de bază plus modulele marcate de loturi.
- **Retragerea** înseamnă ștergerea dosarului lotului. Progresul pe grilele unui lot retras rămâne în stare ca intrare orfană. Aplicația trebuie să ignore id-urile necunoscute peste tot (scor, Progres, plan, sincronizare); asta se verifică și, unde e nevoie, se repară.
- Loturile nu se consolidează în fișierele de bază. Rămân dosare, ca retragerea să meargă oricând.

### Poarta mecanică

- O singură comandă primește un lot și rulează, în ordine:
  - codul grilelor marcate ca rulabile (Python, JavaScript ca modul ESM, TypeScript strict), comparând ieșirea sau tipul excepției cu varianta de la indexul 0, după aceeași convenție ca exemplele din desfășurări;
  - validarea întregului proiect cu lotul inclus;
  - indiciile de formă pe grilele lotului;
  - verificarea că fiecare variantă greșită are explicația ei;
  - limita de coloane la cod.
- Raportul e pe item: trecut sau aruncat, cu motivul. Comanda iese cu eroare dacă un item pică.
- **Rulabilă** e o grilă cu `code` al cărei răspuns corect e o ieșire sau o excepție; jobul o marchează explicit. O grilă rulabilă pe care runner-ul nu o poate rula pică poarta.

### Poarta de judecată (în skill-ul livrării)

- **Rezolvitorul orb:** un subagent primește doar întrebarea, codul și variantele, amestecate, fără explicație. Răspunde și spune dacă vede o a doua variantă apărabilă. Dacă nu ajunge la varianta corectă sau găsește două variante apărabile, itemul se aruncă.
- **Sursele:** fiecare afirmație de fapt are o sursă primară, notată în fișierul cu faptele verificate. O afirmație fără sursă aruncă itemul. Faptele despre Onapsis vin doar din surse publice.
- Un item aruncat nu se repară în aceeași rulare.

### Skill-ul `profesor`

- O skill de proiect, chemată de model și de om (pe un id de grilă, un termen sau un punct). Nu pune întrebări: își spune presupunerile.
- Conține, într-un singur loc:
  - principiile luate de la `/teach` și din pionierul glosarului: misiunea, sursele înaintea memoriei modelului, fără termeni nedefiniți, zona proximă (din profil), confuziile ca semnal, reamintirea, analogia care are structura conceptului și își spune maparea;
  - regula corelației (același mecanism, unde nu mai ține, niciuna dacă nu există) și ordinea: experiența lui Alex → munca de la Onapsis (doar public) → alte grile și puncte → C++ (cu regulile de acum pentru `În C++` / `Unde nu ține`);
  - câte o secțiune de format pentru grilă (forma nouă), termen de glosar (pionierul) și desfășurare (formatul de acum);
  - verificările de rulat după scriere.
- Citește misiunea și profilul de cunoștințe din `docs/`.
- `CLAUDE.md` › „Stilul explicațiilor” se scurtează la o trimitere către skill. Regulile de verificare (comenzile) rămân în `CLAUDE.md`.

### Skill-ul livrării zilnice

- O skill de proiect pe care taskul programat o cheamă. Pașii unei rulări:
  1. Citește starea livrării de pe server. Dacă e oprită, iese.
  2. Dacă un lot așteaptă răspuns, cere serverului amintirea (după 3 zile, oprirea) și iese.
  3. Alege modulul: întâi itemii „de refăcut”, apoi primul modul care nu e gata, după prioritate și nevoie; fără Bonus și P4; apoi lista de teme a lui Alex, doar teme cu fișă și puncte.
  4. Leagă modulul de puncte dacă nu e legat.
  5. Rescrie explicații cu profesorul, apoi scrie până la 3 grile noi, în total cel mult 8 itemi.
  6. Rulează poarta de judecată, apoi poarta mecanică, apoi testele de unitate și de interfață și capturile la 360 px în light și dark.
  7. Deschide PR-ul din ramura sesiunii în `main`.
  8. Trimite lotul la server: numărul PR-ului și, pentru fiecare item, felul, textul pentru Telegram și fișierele lui.
- La orice eșec trimite serverului un mesaj de eșec într-un rând. Fără „Nimic de făcut”, trimite asta și cere oprirea livrării.
- Lista de teme a lui Alex stă în dosarul spec-ului.

### Serverul

- **Configurare nouă din mediu, cerută de scriptul de lansare ca secretele conturilor:**
  - tokenul botului Telegram;
  - secretul webhook-ului Telegram, verificat în antetul pe care Telegram îl trimite;
  - id-ul chat-ului lui Alex;
  - un token GitHub cu drept de scriere pe conținut și pe PR-uri, doar pentru acest repo;
  - un secret al livrării, folosit doar de job.
- **Endpointuri noi:**
  - Starea livrării: citire de către job și de contul `alex`, scriere doar de contul `alex`.
  - Lotul: primit de la job, cu secretul livrării; trimite mesajele în Telegram.
  - Amintirea și eșecul: de la job, cu secretul livrării; trimit un mesaj și, la a treia amintire, opresc livrarea.
  - Webhook-ul Telegram: fără secretul aplicației, dar cu secretul webhook-ului și cu chat-ul verificat.
- **Telegram:**
  - Un mesaj pe item, cu text formatat și butoane ✓ / ✗. La rescrieri, explicația veche apare sub spoiler.
  - Un text peste limita unui mesaj se împarte în mai multe.
  - Un ✗ deschide o întrebare pentru motiv; un răspuns la ea devine motivul, iar fără răspuns respingerea rămâne fără motiv.
  - Comenzile `/opreste`, `/porneste` și `/stare`.
- **GitHub:**
  - La ✗, serverul șterge fișierele itemului de pe ramura PR-ului.
  - Când toți itemii sunt hotărâți (sau la „Acceptă tot ce a rămas”), face merge la PR. Dacă nu a rămas niciun item, închide PR-ul.
  - Merge-ul e cu commit de merge, ca la PR-urile de până acum.
  - Mesajul de după merge spune că lotul se publică în câteva minute.
- **Starea** stă în partiția contului `alex`: comutatorul, lotul în așteptare (data, PR-ul, itemii, hotărârile), numărul de amintiri și lista „de refăcut” cu motivele. Jobul citește lista la pornire și o golește pentru itemii pe care i-a refăcut.
- Apelurile către Telegram și GitHub trec prin clientul HTTP injectabil al serverului, extins cu ce mai trebuie (GET, PUT, DELETE).

### Aplicația

- **„Lotul de azi”:** o sarcină nouă în planul de întreținere. Apare doar când cel mai nou lot din date are itemi la care Alex n-a răspuns de la data lotului. Pornește un quiz cu grilele noi și cu grilele cu explicația rescrisă din acel lot.
- **Progres › Livrarea zilnică:**
  - apare doar cu serverul configurat și cu contul `alex`;
  - arată starea, data ultimului lot și butonul „Oprește” / „Pornește”;
  - folosește conexiunea la server existentă;
  - nu intră în starea aplicației, în export sau în brief.
- Notificările push din Q12 nu se mai fac: canalul e Telegram.

### Taskul programat

- Un task programat pe claude.ai, cu sesiune nouă la fiecare rulare, în mediul cloud al repo-ului. Rulează zilnic la 11:40, ora României. Promptul cheamă skill-ul livrării.
- Secretul livrării se dă mediului cloud ca credențial de rețea pentru adresa serverului, nu în prompt și nu în repo.
- Taskul nu se poate opri din afara claude.ai (nu există API de pauză). Când livrarea e oprită, rularea iese în câteva secunde.
- Se creează ultimul, după ce restul lanțului a mers de mână.

### Ordinea construcției

1. Formatul nou în build și în aplicație.
2. Skill-ul `profesor`.
3. Lotul (încărcare, acoperire, retragere).
4. Poarta mecanică.
5. Skill-ul livrării, rulat de mână, cu acceptarea prin merge pe GitHub.
6. Serverul cu Telegram.
7. „Lotul de azi” și butonul din aplicație.
8. Taskul programat.

## Testing Decisions

- Un test bun verifică ce se vede din afară:
  - ce afișează ecranul;
  - ce întoarce un endpoint și ce apeluri pleacă spre Telegram și GitHub;
  - ce raportează o comandă pe un lot.

  Nu verifică funcțiile interne. Testele se scriu înaintea codului, câte o felie odată.
- **Build-ul conținutului** (teste de unitate în Node, pe fișiere false):
  - parsarea formei noi și a celor două nume ale câmpului;
  - câmpurile obligatorii și erorile clare când lipsesc;
  - acoperirea unei explicații vechi de un lot;
  - grila nouă din lot și legarea de puncte din lot;
  - retragerea (fără lot, conținutul e cel de bază).

  Precedent: testele glosarului, ale desfășurărilor și ale punctelor. Pe datele reale rulează validarea proiectului.
- **Poarta mecanică** (teste de unitate pe loturi false):
  - o grilă rulabilă corectă trece;
  - una cu ieșirea greșită pică;
  - o excepție așteptată trece;
  - o grilă cu indiciu de formă pică;
  - o variantă greșită fără explicație pică.

  Precedent: testele exemplelor din desfășurări.
- **Ecranul** (Playwright pe build, la 360 px, light și dark):
  - explicația nouă: ordinea secțiunilor, varianta aleasă primă, răspunsurile strânse, fără depășire pe lățime;
  - eticheta „Cum o spui” în review și în Formulări;
  - „Lotul de azi”: apare doar cu lot nou, pornește quiz-ul cu itemii lotului;
  - Progres › Livrarea zilnică, cu un server fals: vizibilă doar pentru contul `alex`, butonul schimbă starea;
  - aplicația cu progres pe id-uri necunoscute.

  Precedent: testele glosarului, ale sincronizării și ale contului.
- **Serverul** (pytest cu aplicația creată în test și cu falși pentru Telegram și GitHub):
  - lotul primit trimite un mesaj pe item;
  - ✗ șterge fișierele itemului, iar motivul ajunge pe lista „de refăcut”;
  - ultimul item hotărât face merge, iar tot respins închide PR-ul;
  - un chat străin sau un secret de webhook greșit e refuzat fără efect;
  - comutatorul îl schimbă doar contul `alex` și secretul livrării îl poate doar citi;
  - a treia amintire oprește livrarea;
  - un mesaj prea lung se împarte.

  Precedent: testele jetonului Live și ale `/ai` (fals HTTP injectat), testele contractului de stocare și ale conturilor.
- **Skill-urile** nu au test automat. Prima rulare de mână a livrării, pe un modul P1, e proba lor: lotul trece poarta și Alex îl citește.

## Out of Scope

- Butonul „Grilă greșită” din aplicație și citirea jurnalului lui Alex de către job (pentru profil sau pentru a ținti greșelile). Amândouă vin într-un spec separat, fiindcă cer acces la server din job pentru jurnal.
- Repararea imediată a unui item respins, printr-o rulare pornită de server. Lista „de refăcut” așteaptă rularea următoare.
- O discuție liberă despre concepte în Telegram. Rămâne „Întreabă despre asta” din aplicație.
- Fișe, puncte și module noi scrise de job.
- Rescrierea termenilor din glosar și a desfășurărilor existente. Profesorul le acoperă de acum înainte, dar nu se rescriu din cauza acestui spec.
- Consolidarea loturilor în fișierele de bază.
- Reordonarea priorităților modulelor după stack-ul echipei lui Alex (nu e cunoscut încă).
- Notificările push și emailul.
- NoSQL (în afara misiunii).

## Further Notes

- **Fapte verificate pe 13 decembrie 2026:**
  - Canalele Claude Code pentru Telegram merg doar cât rulează o sesiune locală, deci nu din sesiuni cloud sau programate. Botul stă de aceea pe serverul propriu.
  - Taskurile programate de pe claude.ai nu au API de pauză sau dezactivare; au doar un endpoint experimental de pornire cu text. Comutatorul e de aceea pe server.
  - Repo-ul e public, fiindcă GitHub Pages îl servește gratuit doar așa.
- **Prototipul** formatului e pe ramura `prototype/explicatie-grile` (`oop-04` și `aio-08`, în trei forme). Verdictul e în commit-ul care l-a scos de pe ramura de lucru.
- **Starea de acum:**
  - 363 de grile, toate cu `Verificare` + `Răspuns verificare`;
  - doar `asyncio` e legat de puncte;
  - `main` nu e protejat, iar auto-merge-ul GitHub e dezactivat.
- **Planul vechi.** Valurile din `docs/imbunatatire.md` care generează întrebări în aplicație (transfer, `expected`) rămân. Loturile sunt conținut verificat o dată, comun tuturor conturilor; întrebările generate sunt probe de unică folosință.
- **Misiunea** (`docs/misiune.md`) și **profilul** (`docs/profil-cunostinte.md`) sunt scrise ca plan de învățare public. Confuziile corectate se adaugă în profil pe măsură ce apar.
