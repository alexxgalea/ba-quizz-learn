# 01: Progresul pe grile care nu mai există nu strică nimic

**What to build:** Alex deschide aplicația cu progres (cutii, istoric, întrebări deschise, sarcini de plan, evenimente în jurnal) pe id-uri de grile care nu mai există în date, cum se întâmplă după retragerea unui lot. Aplicația pornește și merge normal: scorul de pregătire, Progres, planul, „Mix inteligent”, scadențele, sincronizarea, exportul și brief-ul ignoră id-urile necunoscute, fără erori în consolă și fără numere greșite. E pregătirea pentru retragerea loturilor (spec › Lotul).

**Blocked by:** None (can start immediately).

**Status:** done

- [x] Un test de ecran pornește aplicația cu o stare (și un jurnal) care conține grile, întrebări deschise și sarcini cu id-uri inexistente, trece prin Plan, Quiz, Studiu și Progres și nu vede erori de consolă (în afară de fonturile blocate).
- [x] Scorul de pregătire, numărul de scadente și porția de azi sunt aceleași cu și fără intrările orfane.
- [x] Exportul și importul jurnalului păstrează evenimentele orfane (nu se pierde nimic dacă lotul revine), iar sincronizarea nu pică pe ele.
- [x] Unde codul folosea grila fără să verifice că există, e reparat; fiecare reparație are testul ei.
- [x] Toate testele din `CLAUDE.md` › Reguli trec.

## Comments

Livrat: `tools/test_orphans.py` (ecran, build artifact + PWA cu IndexedDB) și `tools/unit/orphans.test.mjs` (jurnal, export / import, sincronizare, brief). Intră în `npm run test:ui` și în lista din `CLAUDE.md`.

- Testul de ecran compară aplicația cu și fără intrările orfane, pe trei stări (doar orfani față de o stare goală; „calm”, fără nimic scadent; mixtă, cu itemi reali), în ambele moduri ale planului. Compară scorul, scadențele și porția de azi (grile, orale, deschise, restanța rămasă, consumul, minutele), planul și textul fiecărui ecran din Plan, Quiz, Oral, Studiu (toate secțiunile), Progres și Jarvis. Apoi apasă „Start” pe fiecare sarcină din plan, rulează un Mix inteligent până la rezultat și „Reia greșelile”.
- Două căi greșeau cu id-uri necunoscute; amândouă reparate, fiecare cu testul ei (roșu înainte, verde după):
  - Oral › „Întrebări deschise” arăta „· N văzute” numărând toate cheile din `S.x`, deci și întrebările unui lot retras (`vOralHome`, `xSeen`); acum numără doar întrebările din catalog.
  - Certificarea rămasă în `localStorage` (`onapsis-cert-v1`) cu grile, carduri sau schelete dispărute: secțiunea grilelor rămânea blocată („Nu am găsit întrebări”, nicio grilă de dat), iar secțiunile orală și de cod arătau „2/3 · în curs” fără să mai poată ajunge la 3. Acum `certClean` scoate id-urile necunoscute la pornire (și completează grilele dacă n-a rămas niciuna, înainte de primul răspuns); o certificare terminată își păstrează rezultatele.
- `startMcq("ids")` nu pierde nimic în practică: ids vin din rezultatul unei sesiuni (itemi din catalog) sau din certificare, iar butonul „Reia cele N grile” numără deja doar grilele care există. `goTask` / `taskById` și `keepDone` ignoră sarcinile orfane (`mkTask` întoarce `null`). `prune`, `normalize` și `mergeState` păstrează orfanii (un reset îi curăță ca pe orice alt item). Istoricul păstrează sesiunile unui lot retras și minutele lor de azi se numără la buget, ca la orice sesiune. Brief-ul filtrează deja pe catalog (verificat pe export de jurnal și pe export de stare).
- Serverul nu cunoaște forma evenimentului (`routers/events.py`), deci nu s-a schimbat; sincronizarea e acoperită în Node cu `fake_server.mjs` și în pagină cu un server fals.
