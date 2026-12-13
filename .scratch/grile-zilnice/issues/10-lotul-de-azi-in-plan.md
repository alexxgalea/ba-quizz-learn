# 10: „Lotul de azi” în plan

**What to build:** în planul de întreținere apare sarcina „Lotul de azi” doar când cel mai nou lot din date are itemi (grile noi sau grile cu explicația rescrisă) la care Alex n-a răspuns de la data lotului. Sarcina pornește un quiz doar cu itemii acelui lot; după ce i-a lucrat pe toți, sarcina nu mai apare (spec › Aplicația). Nu depinde de server.

**Blocked by:** 04 (lotul ca dosar).

**Status:** ready-for-agent

- [ ] Un test de ecran (cu „azi” fixat, ca testele de plan) cu un lot de probă: sarcina apare, pornește quiz-ul cu exact itemii lotului și dispare după ce sunt lucrați; fără lot, sau cu lotul lucrat, sarcina lipsește.
- [ ] Bifa și minutele sarcinii intră în plan și în istoric ca la celelalte sarcini.
- [ ] README › Planul descrie sarcina.
