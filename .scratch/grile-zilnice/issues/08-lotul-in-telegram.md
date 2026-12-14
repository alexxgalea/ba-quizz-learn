# 08: Lotul în Telegram: acceptă / respinge

**What to build:** după poartă, livrarea trimite lotul la server (numărul PR-ului și, pe item, felul, textul pentru Telegram și fișierele lui), iar Alex primește un mesaj pe item, cu tot textul (întrebarea, codul, variantele cu cea corectă marcată, explicația; la rescrieri, explicația veche sub spoiler), cu ✓ / ✗, și la final „Acceptă tot ce a rămas” (spec › Telegram, › GitHub). Un ✗ șterge fișierele itemului de pe ramura PR-ului și întreabă motivul; un răspuns devine motivul și ajunge pe lista „de refăcut”, iar fără răspuns respingerea rămâne fără motiv. Când toți itemii sunt hotărâți, serverul face merge la PR (commit de merge) și spune că lotul se publică în câteva minute; dacă nu a rămas niciun item, închide PR-ul. Eșecurile unei rulări ajung tot pe Telegram, într-un rând. Rularea următoare citește lista „de refăcut” și o golește pentru itemii refăcuți. Un text peste limita unui mesaj se împarte.

**Blocked by:** 06 (livrarea rulată de mână), 07 (comutatorul livrării).

**Status:** ready-for-human

- [x] Clientul HTTP al serverului face și GET, PUT, PATCH și DELETE (`request_json`); tokenul GitHub vine din mediu (`DELIVERY_GITHUB_TOKEN`), cu drept doar pe acest repo.
- [x] Teste de server cu Telegram și GitHub false: lotul primit trimite un mesaj pe item; ✗ șterge exact fișierele itemului; motivul ajunge pe lista „de refăcut”; ultimul item hotărât face merge; tot respins închide PR-ul; „Acceptă tot ce a rămas” acceptă doar itemii nehotărâți; un mesaj prea lung se împarte; un chat străin nu poate hotărî nimic.
- [x] Skill-ul livrării trimite lotul și eșecurile la server și citește lista „de refăcut” la pornire.
- [ ] Probă reală: un lot rulat de mână ajunge pe Telegram; Alex respinge un item cu motiv și acceptă restul; PR-ul se îmbină fără itemul respins, iar Pages servește build-ul nou.


## Comments

Făcut (14 decembrie 2026), pe ramura worktree-ului: serverul (`ba_server/batch.py`, `github.py`, `routers/delivery.py`, `callback_query` în `routers/telegram.py`, `store.doc_get` / `doc_cas` + `DynamoStore`), `DELIVERY_GITHUB_TOKEN` în `config.py`, `template.yaml`, `deploy.sh` și `telegram check` (a cincea variabilă), skill-ul livrării (`server.md`, `SKILL.md` pașii 4 și 13), contractul în `server/README.md`, faptele în `research/platforma-facts.md` (secțiunile 12 și 13), publicarea automată (`.github/workflows/pages.yml`, README › Publicarea automată a PWA-ului, `CLAUDE.md`). Teste: `server/tests/test_batch.py` (50+ de cazuri, inclusiv un flux întreg pe DynamoDB/moto), `test_http_client.py`, contractul de stocare, șablonul (limita de 4 KB, IAM); `tools/unit/livrare.test.mjs` pentru `legare-<modul>` în `--refacut`.

Hotărâri de implementare:
- `HttpClient` a primit `request_json(method, ...)` (nu trei metode): GET, PUT, DELETE (cu corp, cum cere GitHub la conținut) și **PATCH**, necesar pentru a închide un PR (tichetul nu-l numea).
- Starea lotului și lista „de refăcut” sunt două articole separate, `DLB` și `DLR`, cu scriere condiționată de versiune: motivul poate sosi și după ce lotul s-a publicat, iar două apăsări simultane nu fac două merge-uri. `GET /delivery` rămâne neschimbat.
- La ✗, fișierele se șterg **înainte** de a marca itemul; dacă GitHub refuză, itemul rămâne nehotărât (alertă în Telegram), ca un merge să nu includă vreodată fișierele unui item respins. Fișierele acceptate de serverul de la job sunt doar `src/loturi/<data>/<fișier>.md` cu data lotului (`registru.json` nu intră niciodată).
- Un al doilea lot cât unul așteaptă primește `409 batch_pending` (tichetul 09 adaugă amintirea). Lotul se salvează înainte de trimitere și se anulează dacă Telegram pică (jobul reîncearcă); `last_batch` se pune la primire.
- Dacă merge-ul pică (405 etc.), Alex primește un mesaj cu codul și îmbină de mână; lotul se închide oricum. Ramura PR-ului nu se șterge, nici la respingere totală.
- Textul pentru Telegram e text simplu (blocurile ``` sunt cod); serverul îl scapă și îl pune în HTML (`<pre>`, `<tg-spoiler>`), împărțit sub 4096 de caractere pe blocuri.
- `legare` e și ea item (id `legare-<modul>`, mesajul și butoanele lui); `tools/livrare.mjs` știe acum `legare-<modul>` în `--refacut`.
- **Publicarea: decizie nouă de confirmat.** `docs/app` e un build comis, deci un lot îmbinat nu ajunge pe Pages fără build, iar Lambda nu rulează node. `.github/workflows/pages.yml` (push în `main` pe `src/**`, `lib.mjs`, `build.mjs`, `katas/**`) rulează `validate`, `build`, `npm run pages` și face commit cu `github-actions[bot]` în `main` dacă `docs/app` s-a schimbat. Nu se buclează (commit cu `GITHUB_TOKEN` nu pornește workflow-uri; `docs/app/**` nu e în `paths`). Cere ca protecția ramurii `main` (dacă există) să lase botul să facă push.

Rămâne pentru Alex (pasul „Probă reală” și lansarea):
1. Creează un token GitHub **fine-grained**, doar pe `alexxgalea/ba-quizz-learn`, cu **Contents: Read and write** și **Pull requests: Read and write** (nimic altceva). Permisiunile exacte nu apar în documentația citită: dacă un ✗ sau merge-ul dă 403, ele lipsesc.
2. Relansează serverul cu toate cinci: `BA_SECRET=… TELEGRAM_BOT_TOKEN=… TELEGRAM_WEBHOOK_SECRET=… TELEGRAM_CHAT_ID=… DELIVERY_SECRET=… DELIVERY_GITHUB_TOKEN=… make deploy` (și conturile, și cheile AI, ca de obicei).
3. Confirmă workflow-ul `pages.yml` la îmbinarea PR-ului (și că `main` primește push de la `github-actions[bot]`).
4. Probă reală: rulează livrarea de mână cu serverul configurat; un lot ajunge pe Telegram; respingi un item cu motiv și accepți restul; PR-ul se îmbină fără itemul respins, iar Pages servește build-ul nou (verifică `BUILD` în `docs/app/index.html` de pe adresa live). La proba reală se confirmă și formele Telegram încă neconfirmate din documentație: `<tg-spoiler>`, `answerCallbackQuery`, `editMessageReplyMarkup` (`research/platforma-facts.md` § 12).
