# 05: Poarta mecanică

**What to build:** o singură comandă primește un lot și rulează tot ce se poate verifica fără judecată (spec › Poarta mecanică): codul grilelor marcate ca rulabile (Python, JavaScript ca modul ESM, TypeScript strict), comparând ieșirea sau tipul excepției cu varianta de la indexul 0, după convenția exemplelor din desfășurări; validarea proiectului cu lotul inclus; indiciile de formă pe grilele lotului; fiecare variantă greșită lângă explicația ei; limita de coloane la cod. Raportul e pe item (trecut sau aruncat, cu motivul), iar comanda iese cu eroare dacă un item pică. Rularea zilnică și un agent de mână o rulează la fel.

**Blocked by:** 04 (lotul ca dosar).

**Status:** ready-for-agent

- [ ] Teste de unitate pe loturi false: o grilă rulabilă corectă trece; una cu ieșirea greșită pică; o excepție așteptată trece; o grilă rulabilă pe care runner-ul nu o poate rula pică; o grilă cu indiciu de formă pică; o variantă greșită fără explicație pică; un rând de cod prea lung pică.
- [ ] Raportul numește itemul și motivul într-un rând, citibil și de om, și de skill-ul livrării.
- [ ] Marcarea „rulabilă” e documentată (README și skill-ul `profesor`, la formatul grilei).
- [ ] Comanda e în `CLAUDE.md` › Utilitare.
