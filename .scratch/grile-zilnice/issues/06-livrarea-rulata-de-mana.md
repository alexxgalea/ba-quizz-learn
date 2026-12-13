# 06: Livrarea, rulată de mână

**What to build:** skill-ul livrării zilnice (spec › Skill-ul livrării zilnice), rulat întâi de mână, fără server. O rulare alege modulul (întâi P1, apoi P2 și P3, după prioritate și nevoie, fără Bonus și P4; după ultimul modul, lista de teme a lui Alex, doar teme cu fișă și puncte), îl leagă de puncte dacă nu e legat, rescrie explicații cu profesorul, apoi scrie până la 3 grile noi pe punctele cu cele mai puține grile, din unghiuri noi, în total cel mult 8 itemi, ca lot. Rulează poarta de judecată (rezolvitorul orb pe fiecare grilă, sursa primară pentru fiecare fapt; un item care pică se aruncă), apoi poarta mecanică, apoi testele de unitate și de interfață și capturile la 360 px, apoi deschide PR-ul în `main`. Un modul e gata când toate explicațiile lui sunt rescrise și fiecare punct are cel puțin 2 grile, dintre care una de nivel 2 sau 3. Lista de teme a lui Alex există, goală. Pașii cu serverul (comutator, lot, amintire) sunt marcați în skill ca „doar cu serverul” și se sar cât serverul nu e configurat. Primul lot real, pe un modul P1, îl acceptă Alex făcând merge pe GitHub.

**Blocked by:** 03 (skill-ul `profesor`), 05 (poarta mecanică).

**Status:** ready-for-agent

- [ ] Skill-ul e scris după `/writing-for-agents` și cheamă profesorul pentru fiecare explicație.
- [ ] Rezolvitorul orb primește doar întrebarea, codul și variantele, amestecate; un item fără răspunsul corect sau cu două variante apărabile e aruncat și apare în raportul rulării.
- [ ] Nicio rulare nu scrie fișe, puncte sau module; despre Onapsis, doar surse publice.
- [ ] O rulare de mână produce un lot care trece ambele porți și toate testele, cu un PR care listează itemii, porțile trecute și itemii aruncați.
- [ ] Alex a citit lotul; ce a acceptat e în `main`, iar observațiile lui sunt aplicate în skill sau notate aici, la Comments.
