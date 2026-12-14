# 11: Taskul programat

**What to build:** livrarea zilnică pornește singură, în fiecare zi la 11:40, ora României (spec › Taskul programat). Secretul livrării ajunge în mediul cloud al repo-ului ca credențial de rețea pentru adresa serverului, nu în prompt și nu în repo. Taskul programat pe claude.ai pornește o sesiune nouă la fiecare rulare, iar promptul cheamă skill-ul livrării. Când livrarea e oprită, rularea iese în câteva secunde. Prima rulare programată e urmărită de la cap la coadă.

**Blocked by:** 08 (lotul în Telegram), 09 (un singur lot în așteptare).

**Status:** ready-for-human

Aprobări doar pentru Alex: credențialul din mediul cloud și crearea taskului.

- [ ] Taskul există, cu ora și fusul orar corecte, cu o sesiune nouă la fiecare rulare.
- [ ] Prima rulare programată produce un lot care ajunge pe Telegram (sau, cu livrarea oprită, iese fără lot).
- [x] README și `CLAUDE.md` descriu livrarea zilnică: unde e taskul, cum se oprește (aplicația sau Telegram, nu interfața claude.ai) și cum se retrage un lot.

## Comments

Partea de documentație e gata: README › „Livrarea zilnică: taskul programat” (taskul, cron-ul, promptul, credențialul, oprirea, retragerea, ordinea de pornire, ce vezi când a mers), o propoziție-două în `CLAUDE.md` și corectura din skill (secretul livrării nu e în prompt, ci credențial de rețea). Rămân, doar pentru Alex, cele două căsuțe nebifate, în această ordine:

1. **Proba de mână**: sesiune în mediul cloud al repo-ului, `/livrare-zilnica`. Fără credențial rulează „fără server” (alegerea modulului, porțile, testele, PR-ul).
2. **Credențialul**: în claude.ai, meniul mediului cloud (bara de titlu a unei sesiuni) › Edit › Network secrets: host = numele de gazdă al serverului (fără `https://`), antet `Authorization`, prefix `Bearer`, valoarea = `DELIVERY_SECRET`. Nu în chat, nu în prompt, nu în repo. Apoi a doua probă de mână, cu serverul: lotul trebuie să ajungă pe Telegram (confirmă și că proxy-ul pune antetul; la `401` credențialul lipsește sau e greșit).
3. **Crearea taskului** (ultima): sesiune nouă la fiecare rulare, în același mediu, cron `CRON_TZ=Europe/Bucharest 40 11 * * *`, promptul din README (cu adresa serverului în locul marcajului).
4. **Prima rulare programată**, urmărită de la cap la coadă: lot pe Telegram (✓ / ✗ pe item) și PR deschis; cu livrarea oprită, sesiunea iese în câteva secunde, fără mesaj.
