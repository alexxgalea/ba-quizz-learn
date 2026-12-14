# 06: Livrarea, rulată de mână

**What to build:** skill-ul livrării zilnice (spec › Skill-ul livrării zilnice), rulat întâi de mână, fără server. O rulare alege modulul (întâi P1, apoi P2 și P3, după prioritate și nevoie, fără Bonus și P4; după ultimul modul, lista de teme a lui Alex, doar teme cu fișă și puncte), îl leagă de puncte dacă nu e legat, rescrie explicații cu profesorul, apoi scrie până la 3 grile noi pe punctele cu cele mai puține grile, din unghiuri noi, în total cel mult 8 itemi, ca lot. Rulează poarta de judecată (rezolvitorul orb pe fiecare grilă, sursa primară pentru fiecare fapt; un item care pică se aruncă), apoi poarta mecanică, apoi testele de unitate și de interfață și capturile la 360 px, apoi deschide PR-ul în `main`. Un modul e gata când toate explicațiile lui sunt rescrise și fiecare punct are cel puțin 2 grile, dintre care una de nivel 2 sau 3. Lista de teme a lui Alex există, goală. Pașii cu serverul (comutator, lot, amintire) sunt marcați în skill ca „doar cu serverul” și se sar cât serverul nu e configurat. Primul lot real, pe un modul P1, îl acceptă Alex făcând merge pe GitHub.

**Blocked by:** 03 (skill-ul `profesor`), 05 (poarta mecanică).

**Status:** ready-for-human

- [x] Skill-ul e scris după `/writing-for-agents` și cheamă profesorul pentru fiecare explicație.
- [x] Rezolvitorul orb primește doar întrebarea, codul și variantele, amestecate; un item fără răspunsul corect sau cu două variante apărabile e aruncat și apare în raportul rulării.
- [x] Nicio rulare nu scrie fișe, puncte sau module; despre Onapsis, doar surse publice.
- [ ] O rulare de mână produce un lot care trece ambele porți și toate testele, cu un PR care listează itemii, porțile trecute și itemii aruncați.
- [ ] Alex a citit lotul; ce a acceptat e în `main`, iar observațiile lui sunt aplicate în skill sau notate aici, la Comments.

## Comments

**Implementat (agent, 14 decembrie 2026).** Skill-ul `livrare-zilnica` (`.claude/skills/livrare-zilnica/`: `SKILL.md` cu pașii și criteriile de gata, `grile-noi.md`, `poarta-de-judecata.md`, `pr.md`, `server.md`); utilitarele `tools/livrare.mjs` (alegerea modulului, „gata”, planul și bugetul) și `tools/orb.mjs` (promptul rezolvitorului orb și cheia), cu teste în `tools/unit/livrare.test.mjs` și `tools/unit/orb.test.mjs`; lista de teme goală, `.scratch/grile-zilnice/teme.md`; README › Loturile › Livrarea zilnică, rulată de mână; `CLAUDE.md` › Utilitare; „Rescrierea dintr-un lot” în `profesor/grila.md`.

**Proba (copie aruncabilă în scratchpad, nimic comis în `src/loturi`):** pe datele reale, `node tools/livrare.mjs` alege **pytest** (P1, nelegat, 24 de explicații vechi, 19 puncte sub prag; la aceeași prioritate câștigă nevoia cea mai mare). O legare (propunerile `tagpoints`, top 1, doar ca probă de mecanică) a trecut `validate.mjs`, iar rularea următoare a comenzii a ales aceeași `continuare`. Un lot fals de 3 itemi (legare, rescrierea lui `pt-01`, o grilă nouă `pt-25` marcată `rulabil: python`) a trecut `node tools/gate.mjs`, iar capturile la 360 px (light și dark) n-au depășire. O grilă cu variantele duplicate a fost aruncată de poartă. Rezolvitorul orb și scrierea reală a unui lot nu s-au făcut aici.

**Rămâne pentru Alex:**
- [ ] O rulare de mână produce un lot care trece ambele porți și toate testele, cu un PR care listează itemii, porțile trecute și itemii aruncați: prima rulare reală (modul P1; azi iese pytest, cu legare + 8 rescrieri, fără grile noi, fiindcă rescrierile umplu lotul) o pornești tu, cu `/livrare-zilnica`.
- [ ] Alex a citit lotul; ce a acceptat e în `main`, iar observațiile lui sunt aplicate în skill sau notate aici.

**Pentru tichetele următoare:**
- 08: la merge, nimic nu reconstruiește `docs/app` (nu există acțiune GitHub; `npm run pages` e manual). Un lot îmbinat din Telegram nu ajunge pe Pages fără un pas de build; tichetul 08 trebuie să hotărască cine îl face (acțiune GitHub sau serverul), altfel „se publică în câteva minute” nu e adevărat. Până atunci skill-ul spune că PR-ul de lot nu atinge `docs/app`.
- 08 și 09: `server.md` din skill are tabelul endpointurilor „doar cu serverul” (doar `GET /delivery` există); completează-l când adaugi lotul, amintirea, lista „de refăcut” și mesajele de eșec. Lista „de refăcut” intră în plan prin `--refacut id,id`.
- Abateri minore de la spec: legarea de puncte nu se numără în cei 8 itemi; modulul lotului cel mai nou continuă înaintea alegerii după prioritate (ca un modul să se termine și ca legarea scrisă în dosar să nu schimbe alegerea); o temă servită se marchează în același PR cu ` [lot AAAA-LL-ZZ]`.
