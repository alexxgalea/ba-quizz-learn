# 01: Progresul pe grile care nu mai există nu strică nimic

**What to build:** Alex deschide aplicația cu progres (cutii, istoric, întrebări deschise, sarcini de plan, evenimente în jurnal) pe id-uri de grile care nu mai există în date, cum se întâmplă după retragerea unui lot. Aplicația pornește și merge normal: scorul de pregătire, Progres, planul, „Mix inteligent”, scadențele, sincronizarea, exportul și brief-ul ignoră id-urile necunoscute, fără erori în consolă și fără numere greșite. E pregătirea pentru retragerea loturilor (spec › Lotul).

**Blocked by:** None (can start immediately).

**Status:** ready-for-agent

- [ ] Un test de ecran pornește aplicația cu o stare (și un jurnal) care conține grile, întrebări deschise și sarcini cu id-uri inexistente, trece prin Plan, Quiz, Studiu și Progres și nu vede erori de consolă (în afară de fonturile blocate).
- [ ] Scorul de pregătire, numărul de scadente și porția de azi sunt aceleași cu și fără intrările orfane.
- [ ] Exportul și importul jurnalului păstrează evenimentele orfane (nu se pierde nimic dacă lotul revine), iar sincronizarea nu pică pe ele.
- [ ] Unde codul folosea grila fără să verifice că există, e reparat; fiecare reparație are testul ei.
- [ ] Toate testele din `CLAUDE.md` › Reguli trec.
