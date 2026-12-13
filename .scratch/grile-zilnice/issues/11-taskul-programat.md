# 11: Taskul programat

**What to build:** livrarea zilnică pornește singură, în fiecare zi la 11:40, ora României (spec › Taskul programat). Secretul livrării ajunge în mediul cloud al repo-ului ca credențial de rețea pentru adresa serverului, nu în prompt și nu în repo. Taskul programat pe claude.ai pornește o sesiune nouă la fiecare rulare, iar promptul cheamă skill-ul livrării. Când livrarea e oprită, rularea iese în câteva secunde. Prima rulare programată e urmărită de la cap la coadă.

**Blocked by:** 08 (lotul în Telegram), 09 (un singur lot în așteptare).

**Status:** ready-for-agent

Aprobări doar pentru Alex: credențialul din mediul cloud și crearea taskului.

- [ ] Taskul există, cu ora și fusul orar corecte, cu o sesiune nouă la fiecare rulare.
- [ ] Prima rulare programată produce un lot care ajunge pe Telegram (sau, cu livrarea oprită, iese fără lot).
- [ ] README și `CLAUDE.md` descriu livrarea zilnică: unde e taskul, cum se oprește (aplicația sau Telegram, nu interfața claude.ai) și cum se retrage un lot.
