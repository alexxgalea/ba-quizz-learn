# Commit-ul și PR-ul

1. **Commit în română, scurt**, din ramura sesiunii: dosarul lotului, `src/loturi/registru.json`, `research/interview-facts.md` și, dacă e cazul, `.scratch/grile-zilnice/teme.md`. Exemplu: `Lot 2026-12-14: pytest (legare, 8 rescrieri)`. Fără trailer `Co-Authored-By`. Nu atingi `docs/app` și nu rulezi `npm run pages`: publicarea PWA-ului e un pas separat, după merge (`CLAUDE.md` › Reguli).
2. **Push** pe ramura sesiunii: `git push -u origin <ramura>`.
3. **PR din ramura sesiunii în `main`**, cu `gh api` REST (GraphQL e refuzat în mediul cloud, deci nu `gh pr create`):

```bash
gh api repos/<owner>/<repo>/pulls -f title="Lot <data>: <modul>" -f head="<ramura>" -f base=main -f body="$(cat corp.md)"
```

`<owner>/<repo>` vin din `git remote get-url origin`. Numărul PR-ului din răspuns se păstrează pentru pasul 13.

## Corpul PR-ului

Fără trailer `Co-Authored-By`. În română, cu secțiunile:

- **Modulul și motivul:** ce a ales `tools/livrare.mjs` (`refacut`, `continuare`, `modul` sau `tema`) și de ce.
- **Itemii:** un rând pe item: id, felul (`legare`, `rescriere`, `grilă nouă`), punctele, nivelul și unghiul (la grile noi), `rulabil` dacă e cazul.
- **Poarta de judecată:** pe fiecare item `trecut`, cu rezolvitorul orb (litera aleasă) și secțiunea din `research/interview-facts.md` cu sursele.
- **Poarta mecanică:** ieșirea `node tools/gate.mjs <data>` (rândurile pe item).
- **Teste:** comenzile rulate și rezultatul; eșecurile care apar și pe `main`, notate ca atare. Capturile la 360 px, light și dark, verificate pe item.
- **Aruncați:** `id: motiv` pentru fiecare item aruncat, de oricare poartă (sau „niciunul”).
- **Presupuneri:** ce a presupus `profesor` și ce a presupus rularea (sau „niciuna”).
- **Erori de fapt în grile existente:** variante sau întrebări greșite găsite (sau „niciuna”); nu le corectezi în lot.
- **Fără server:** dacă pașii „doar cu serverul” au fost săriți.

Alex acceptă lotul făcând merge (cu commit de merge, ca la PR-urile de până acum) sau îl respinge închizând PR-ul; un lot acceptat greșit se retrage ștergând dosarul `src/loturi/<data>/` (registrul rămâne).
