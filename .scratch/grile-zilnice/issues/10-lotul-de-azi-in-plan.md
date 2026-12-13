# 10: „Lotul de azi” în plan

**What to build:** în planul de întreținere apare sarcina „Lotul de azi” doar când cel mai nou lot din date are itemi (grile noi sau grile cu explicația rescrisă) la care Alex n-a răspuns de la data lotului. Sarcina pornește un quiz doar cu itemii acelui lot; după ce i-a lucrat pe toți, sarcina nu mai apare (spec › Aplicația). Nu depinde de server.

**Blocked by:** 04 (lotul ca dosar).

**Status:** done

- [x] Un test de ecran (cu „azi” fixat, ca testele de plan) cu un lot de probă: sarcina apare, pornește quiz-ul cu exact itemii lotului și dispare după ce sunt lucrați; fără lot, sau cu lotul lucrat, sarcina lipsește.
- [x] Bifa și minutele sarcinii intră în plan și în istoric ca la celelalte sarcini.
- [x] README › Planul descrie sarcina.

## Comments

Hotărâri: sarcina apare doar în întreținere (`genMaint`), nu în modul interviu (interviul a trecut). „N-a răspuns de la data lotului” = `S.q[id].t` mai vechi decât miezul nopții datei lotului (orice răspuns, și greșit, și „Nu știu”, contează ca lucrat). Quiz-ul are itemii rămași (toți, cât timp niciunul nu e lucrat), amestecați; sarcina bifată azi rămâne în listă. Minute: 1,5 pe item, între 5 și 15. Test: `tools/test_lot_plan.py` (`fixed_day.pin(ctx, when)`).
