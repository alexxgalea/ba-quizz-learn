# Serverul minim (tichetul 04 al platformei)

FastAPI pe AWS Lambda (cu Lambda Web Adapter), DynamoDB pentru evenimente. Primește evenimentele PWA-ului, le dă înapoi de la un cursor și refuză orice cerere fără secret. Deciziile: `docs/adr/0003` și `0004`; faptele AWS verificate: `research/platforma-facts.md` (secțiunea 7). Spec: `.scratch/platforma/spec.md`.

Serverul nu știe ce e un răspuns la o grilă. Cere doar un `id` pe eveniment și păstrează restul neschimbat. Cutiile, treptele și scadențele le calculează clientul.

## Endpointuri

Toate, afară de `/health`, cer antetul `Authorization: Bearer <secret>`.

| Cerere | Ce face |
|---|---|
| `POST /events` cu `{"events": [{"id": "...", ...}, ...]}` | Păstrează evenimentele noi (1–500 pe cerere, fiecare ≤ 100 KB). Un id deja păstrat se ignoră: primul câștigă. Răspuns: `{"accepted": [ids noi], "duplicates": [ids ignorate], "cursor": n, "epoch": "..."}`. |
| `GET /events?after=<cursor>&limit=<n>` | Întoarce evenimentele cu număr mai mare decât `after` (implicit 0), în ordinea sosirii, cel mult `limit` (implicit 100, maximum 500). Răspuns: `{"events": [...], "cursor": n, "more": bool, "epoch": "..."}`. Clientul repetă cu `after=cursor` cât timp `more` e `true`. |
| `POST /live-token` (fără corp) | Jeton de scurtă durată pentru Gemini Live (tichetul 08). Serverul cere la Gemini un jeton cu `uses: 1`, `expireTime` = acum + 60 de minute și `newSessionExpireTime` = acum + 2 minute. Răspuns: `{"token": "auth_tokens/…", "expireAt": "2026-11-12T19:00:00Z", "expiresIn": 3600}`. Erori: `503 {"detail": {"error": "gemini_key_missing"}}` (serverul n-are `GEMINI_API_KEY`), `502` cu `error` = `gemini_unreachable`, `gemini_error` (plus `upstream_status`) sau `gemini_bad_response`. Cheia Gemini și corpul erorii Google nu ajung niciodată la client. |
| `POST /events/purge` cu `{"confirm": "purge-all-events"}` | Șterge tot jurnalul utilizatorului: evenimentele, contorul și marcajele de idempotență (contorul zilnic al `/ai` rămâne). Fără câmpul `confirm` exact, sau cu alte câmpuri, `422` și nu se șterge nimic; fără secret, `401`. Răspuns: `{"deleted": <câte evenimente>, "epoch": "<epoca nouă>"}`. Numerele de secvență pornesc apoi din nou de la 1. Ruta e POST, nu DELETE, fiindcă CORS-ul funcției permite doar GET și POST. Nu e atomică (evenimentele și marcajele, apoi contorul, apoi epoca). Tichetul 09. |
| `GET /me` | Contul legat de secret (ADR 0006): `{"id": "ioana", "name": "Ioana", "address": "f", "profile": ""}`. Fără secret și fără partiție. Aplicația arată „Conectat ca: <nume>” și pune numele, adresarea (`m` / `f`) și profilul în prompturile AI. |
| `GET /delivery` | Comutatorul livrării zilnice de grile (grile-zilnice, tichetul 07; ADR 0007): `{"on": true, "last_batch": null, "pending": null}` (`last_batch` = data ultimului lot, `AAAA-LL-ZZ`; `pending` = lotul care așteaptă răspuns, `{"date", "pr", "left", "total", "reminders"}` cu `left` = itemii nehotărâți și `reminders` = amintirile trimise, sau `null`; tichetul 09). Îl citesc contul lui Alex (aplicația) și jobul programat, cu **secretul livrării** (`Authorization: Bearer <DELIVERY_SECRET>`). Alt cont: `403`; fără secret sau cu unul greșit: `401`. |
| `POST /delivery` cu `{"on": false}` | Pornește / oprește livrarea; răspunde cu starea nouă, ca `GET`. Îl poate scrie doar contul lui Alex: secretul livrării și alt cont primesc `403`, un corp cu alt câmp `422`. Ruta e POST, nu PUT, fiindcă CORS-ul funcției permite doar GET și POST. Starea stă într-un articol `DLV` din partiția lui Alex și **nu** se șterge la `POST /events/purge`. Repornirea (oprită → pornită, din aplicație sau cu `/porneste`) resetează numărul de amintiri al lotului deschis; un `on: true` pe o livrare deja pornită nu-l atinge. |
| `POST /delivery/batch` | Lotul unei rulări (tichetul 08), **doar cu secretul livrării** (alt secret, inclusiv al lui Alex: `403`). Corp: `{"date": "AAAA-LL-ZZ", "pr": 42, "items": [{"id": "oop-31", "fel": "grila" \| "rescriere" \| "legare", "text": "...", "old": "...", "files": ["src/loturi/<data>/oop-31.md"]}]}` (1–12 itemi; `id` unic, `[A-Za-z0-9._-]`; `text` ≤ 30 000 de caractere, text simplu cu blocuri ``` pentru cod; `old` doar la rescrieri, sub spoiler; `files` 1–5 căi exacte `src/loturi/<data>/<fișier>.md`, cu data lotului, altfel `422`). Serverul verifică PR-ul (deschis, nelipit) și că fiecare fișier din `files` există pe ramura lui, salvează lotul și trimite în Telegram câte un mesaj pe item (HTML: antet `[n/total] Grilă nouă · id`, codul în `<pre>`, explicația veche în `<tg-spoiler>`; peste 4096 de caractere se împarte pe blocuri, iar butoanele ✓ / ✗ stau pe ultimul mesaj al itemului), apoi „Acceptă tot ce a rămas”, și pune `last_batch`. Răspuns `200 {"ok": true, "items": n}`. Erori (`{"detail": "<cod>"}`): `503 delivery_not_configured` (fără botul Telegram, chat sau token GitHub), `409 batch_pending` (alt lot așteaptă hotărâri), `404 pr_not_found`, `422 pr_not_open`, `422 file_not_on_pr` (un fișier din `files` nu e pe ramura PR-ului: calea e greșită sau n-a fost împinsă), `502 telegram_unreachable` (lotul salvat se anulează, jobul poate reîncerca) sau `github_unreachable`. |
| `GET /delivery/redo` | Lista „de refăcut” (tichetul 08): `{"items": [{"id", "fel", "date", "reason"}]}`; `reason` e `null` cât Alex n-a răspuns la întrebarea „De ce?”. Cu secretul livrării sau cu contul lui Alex. |
| `POST /delivery/redo/clear` cu `{"ids": ["oop-31"]}` | Scoate de pe listă itemii refăcuți (doar jobul); răspunde cu lista rămasă. |
| `POST /delivery/reminder` (fără corp) | Amintirea pentru lotul deschis (tichetul 09), **doar cu secretul livrării**: jobul o cere în loc să facă un lot nou, cât un lot așteaptă răspuns. Trimite în Telegram cel mult un mesaj pe zi calendaristică a României (ora de vară și de iarnă, `ba_server/clock.py`); lotul însuși e mesajul zilei în care a plecat, deci prima amintire vine a doua zi. Mesajul spune lotul, câți itemi sunt nehotărâți și are „Acceptă tot ce a rămas”. Numărul amintirilor stă în articolul `DLB`. **A treia** amintire trimite un singur mesaj, de oprire, și oprește livrarea (`on: false`); repornirea îl resetează. Răspuns `200`: `{"ok": true, "sent": true, "reminders": 1, "stopped": false}`, sau `{"ok": true, "sent": false, "reason": "no_batch" \| "already_today" \| "delivery_off"}` (fără lot deschis sau cu unul hotărât între timp: jobul poate face un lot nou; `already_today` poartă și `reminders`; un `done: true` rămas după un crash nu e lot deschis). Erori: `503 delivery_not_configured`, `502 telegram_unreachable` (numărul rămâne cel de dinainte, jobul reîncearcă). |
| `POST /delivery/nothing` cu `{"reason": "..."}` (opțional, ≤ 500 de caractere) | „Nimic de făcut” (tichetul 09), doar jobul: trimite lui Alex „Nimic de făcut: <motiv>” și oprește livrarea. Dacă mesajul nu pleacă (`502 telegram_unreachable`), livrarea rămâne pornită. `503` fără bot. |
| `POST /delivery/failure` cu `{"message": "..."}` | Eșecul unei rulări: un singur rând în Telegram (`⚠ <mesaj>`, spațiile și rândurile strânse, cel mult 300 de caractere). Doar jobul. `503` fără bot, `502` dacă Telegram nu răspunde. |
| `POST /telegram/webhook` | Webhook-ul botului Telegram. Fără secretul aplicației: cere antetul `X-Telegram-Bot-Api-Secret-Token` egal cu `TELEGRAM_WEBHOOK_SECRET` (altfel `401`, fără efect) și mesaj din chat-ul `TELEGRAM_CHAT_ID` (alt chat: `200` și nimic altceva, ca Telegram să nu reîncerce). Comenzile `/opreste`, `/porneste` (schimbă comutatorul) și `/stare` (îl raportează) primesc răspuns în chat; o altă comandă primește lista lor; textul fără `/` contează doar ca **răspuns la întrebarea „De ce?”** a unui ✗ (devine motivul respingerii pe lista „de refăcut”), altfel se ignoră. Butoanele lotului (`callback_query`, tichetul 08, doar din chat-ul lui Alex): **✓** marchează itemul acceptat; **✗** șterge exact fișierele itemului de pe ramura PR-ului (GitHub, API-ul de conținut), pune itemul pe lista „de refăcut” și întreabă motivul (`force_reply`); **„Acceptă tot ce a rămas”** acceptă doar itemii nehotărâți. Când ultimul item e hotărât, serverul face merge la PR cu commit de merge (`merge_method: merge`) și spune „lotul se publică în câteva minute”, sau, dacă toți au fost respinși, închide PR-ul. Un item deja hotărât, un buton al unui lot vechi sau un alt chat nu au niciun efect (alt chat: `200`, fără nicio cerere spre Telegram sau GitHub). Eșecul trimiterii răspunsului nu schimbă `200`. Fără `TELEGRAM_WEBHOOK_SECRET` sau `TELEGRAM_CHAT_ID`, ruta refuză tot. |
| `GET /health` | `{"ok": true}`, fără secret. |
| `POST /ai` | Promptul gata făcut al clientului, textul modelului înapoi. Vezi „AI prin server” mai jos. |

Orice altceva fără secret primește `401 {"detail": "unauthorized"}`, la fel pentru secret lipsă, greșit sau neconfigurat (inclusiv cu corp stricat). Documentația automată FastAPI e oprită.

`epoch` (tichetul 09) e un șir care se schimbă la fiecare `POST /events/purge`; `"0"` cât jurnalul n-a fost șters niciodată. Un client care vede altă epocă decât cea păstrată își reia cursorul de la 0 (altfel ar sări peste evenimentele scrise după ștergere, ale căror numere reîncep de la 1). Epoca stă într-un articol `E` din partiția utilizatorului (`v`); lipsa lui înseamnă `"0"`.

Cursorul e un număr 1, 2, 3, ... fără goluri: evenimentele primesc numere în ordinea comiterii, deci un cititor care a ajuns la 6 a văzut și 5.

## Cum e făcut

```
server/
  ba_server/
    main.py        create_app(settings=None, store=None): fabrica aplicației
    config.py      Settings.from_env(): APP_SECRET, TABLE_NAME, USER_PK, LOCAL_CORS_ORIGIN
    auth.py        require_secret: hmac.compare_digest, 401 generic
    deps.py        get_settings, get_store (Depends în rutere)
    store.py       interfața EventStore + MemoryStore (falsul din teste)
    dynamo.py      DynamoStore: un tabel, contor + S#<n> + I#<id>, tranzacții de cel mult 49 de evenimente
    local.py       make_app(): rulare locală pe memorie
    delivery.py    cine citește / scrie comutatorul livrării (cont, secretul livrării), starea afișată (`full_state`, `set_on`), textele din Telegram
    clock.py       ziua calendaristică a României (amintirea: cel mult un mesaj pe zi), fără zoneinfo
    telegram.py    sendMessage, setWebhook și `python3 -m ba_server.telegram check | register`
    routers/       un modul pe temă: events.py, purge.py, health.py, ai.py, live_token.py, delivery.py, telegram.py
  tests/           pytest, fără cont AWS (moto pentru DynamoDB)
  template.yaml    SAM: funcția, adresa funcției cu CORS, tabelul, jurnalele
  deploy.sh        lansarea cu o comandă
  run.sh           pornit de Lambda Web Adapter: uvicorn --factory
```

**Rutere noi (tichetele 06 `/ai` și 08 `/live-token`).** Un fișier nou în `ba_server/routers/`, cu `router = APIRouter()`. `create_app` îl găsește singur și pune secretul pe fiecare rută a lui; un ruter public declară `PUBLIC = True` (ca `health.py`; `delivery.py` și `telegram.py` sunt publice fiindcă au secrete care nu sunt ale unui cont, deci își verifică singure fiecare rută). Codul evenimentelor nu se atinge. Un ruter își ia depozitul și setările cu `Depends(get_store)` / `Depends(get_settings)`; cheile Gemini și DeepSeek se adaugă în `Settings` (variabile de mediu ale funcției, nu Secrets Manager: costă 0,40 USD pe secret pe lună).

**Livrarea zilnică (grile-zilnice, tichetul 07).** Cinci variabile de mediu (patru de la tichetul 07, plus `DELIVERY_GITHUB_TOKEN` de la 08), toate parametri `NoEcho` ai șablonului, goale implicit: `TELEGRAM_BOT_TOKEN` (de la BotFather; fără el serverul nu trimite nimic în Telegram, dar comenzile merg), `TELEGRAM_WEBHOOK_SECRET` (A-Z a-z 0-9 `_` `-`, 16–64: doar atât acceptă Telegram), `TELEGRAM_CHAT_ID` (id-ul chat-ului privat al lui Alex cu botul; singurul care dă comenzi) și `DELIVERY_SECRET` (32–64 de caractere ASCII, doar pentru job; nu e secretul unui cont și nu deschide nicio altă rută). Un `TELEGRAM_WEBHOOK_SECRET` sau `DELIVERY_SECRET` cu formă greșită, sau un `DELIVERY_SECRET` egal cu secretul unui cont, se ignoră cu o eroare în jurnal (fără valoare). Cele cinci încap (MaxLength 50 + 64 + 20 + 64 + 100), împreună cu `ACCOUNTS`, sub limita de 4 KB a variabilelor de mediu ale unei funcții Lambda (`MaxLength` în șablon, verificat în `test_template.py`). Apelurile spre Telegram (`sendMessage`, `setWebhook`, toate POST) trec prin același client HTTP injectabil ca `/ai`; tokenul stă în adresa Telegram, deci adresa nu intră în erori sau jurnale. Jurnalele nu poartă textul mesajelor, id-ul chat-ului, tokenul sau secretele. 

`deploy.sh` cere cele cinci variabile **la fiecare lansare**, ca secretele conturilor (un parametru lipsă le golește): toate cinci sau niciuna (fără niciuna, serverul se lansează fără livrare, cu avertisment). Le validează cu `python3 -m ba_server.telegram check`, iar după lansare înregistrează webhook-ul cu `python3 -m ba_server.telegram register <adresa funcției>` (`setWebhook` cu `secret_token` și `allowed_updates: [message, callback_query]`; idempotent, deci se repetă la fiecare lansare). Pași doar pentru Alex: creezi botul la BotFather (`/newbot`), îi scrii un mesaj, afli id-ul chat-ului tău (`https://api.telegram.org/bot<token>/getUpdates`, câmpul `message.chat.id`), generezi două secrete (`make secret`, de două ori) creezi un token GitHub fine-grained pe repo-ul `alexxgalea/ba-quizz-learn` (doar acest repo; drepturi **Contents: Read and write** și **Pull requests: Read and write**, nimic altceva; `DELIVERY_GITHUB_TOKEN`) și lansezi cu `BA_SECRET=… TELEGRAM_BOT_TOKEN=… TELEGRAM_WEBHOOK_SECRET=… TELEGRAM_CHAT_ID=… DELIVERY_SECRET=… DELIVERY_GITHUB_TOKEN=… make deploy`. Verificare: `/stare` în Telegram răspunde cu starea reală.

**Lotul în Telegram (tichetul 08).** Logica stă în `ba_server/batch.py` (mesajele, butoanele, hotărârile, publicarea), apelurile GitHub în `ba_server/github.py`, cele Telegram în `ba_server/telegram.py`; toate trec prin `HttpClient`, extins cu `request_json(method, url, headers, payload, timeout)` pentru GET, PUT, PATCH și DELETE (cu corp; PATCH e necesar pentru a închide un PR). Starea stă în două articole ale partiției lui Alex, `DLB` (lotul în așteptare: data, PR-ul, itemii cu fișierele și hotărârea fiecăruia) și `DLR` (lista „de refăcut”), citite cu `doc_get` și scrise cu `doc_cas` (condiționat de o versiune: două apăsări simultane nu se strivesc, cine pierde reia de la citire); nu se șterg la `purge`. Lotul poartă și `reminders` (amintiri trimise) și `reminded` (ziua, ora României, ultimului mesaj despre el); amintirea (`batch.remind`) își rezervă mai întâi ziua și numărul cu `doc_cas`, apoi trimite mesajul și, dacă Telegram pică, le pune înapoi (două cereri simultane nu trimit două mesaje). Doar scrierea care hotărăște ultimul item publică (merge sau închidere), deci un buton apăsat de două ori nu face două merge-uri. Un ✗ întâi șterge fișierele (un fișier deja dispărut nu contează) și abia apoi marchează itemul: dacă GitHub refuză, itemul rămâne nehotărât și Alex vede o alertă. Dacă merge-ul sau închiderea pică (de ex. 405), Alex primește un mesaj cu codul și butonul „Reîncearcă publicarea” (`r:<pr>`); lotul NU se golește (rămâne cu toți itemii hotărâți, `done` redeschis, la fel în `pending` cu `left: 0`), amintirea zilnică îi cere retry-ul, iar `receive` al lotului următor reia întâi publicarea unui lot rămas `done` după o cădere (dacă nici acum nu merge, `409 batch_pending`). Un PR deja îmbinat sau închis între timp doar golește lotul. La primire, `receive` cere ca fiecare fișier din `files` să existe pe ramura PR-ului (`422 file_not_on_pr`), ca un ✗ să șteargă într-adevăr ce are de șters. Ramura PR-ului nu se șterge, nici la respingere totală. Jurnalele nu poartă textele itemilor, motivele, id-ul chat-ului, tokenul sau secretele (erorile sunt coduri fixe: `merge: refused (HTTP 405)`).

**AI prin server (tichetul 06).** `POST /ai` cu corpul `{"system": "", "user": "...", "kind": "quick" | "default", "json_mode": false, "max_tokens": null, "model": null}` (`user` obligatoriu; `max_tokens` 1–4096, implicit 500 la `quick` și 1500 la `default`; `model` = `"gemini"` sau `"deepseek"`, sursa încercată prima). Răspuns `200`: `{"text": "...", "model": "gemini" | "deepseek"}`. Gemini (`gemini-3.5-flash-lite`, `generateContent`, cheia în antetul `x-goog-api-key`) răspunde întâi; la orice eșec (HTTP, rețea, text gol, blocat) urmează DeepSeek (`deepseek-flash`, `/chat/completions`, `thinking` oprit). `json_mode` cere JSON (`responseMimeType`, respectiv `response_format: json_object`). Erorile au `{"detail": "<cod>"}`:

| Cod HTTP | `detail` | Când |
|---|---|---|
| 401 | `unauthorized` | secret lipsă sau greșit (ca la toate rutele) |
| 413 | `prompt_too_large` | `system` + `user` > `AI_MAX_PROMPT_CHARS` (nu consumă plafonul) |
| 429 | `daily_cap` | plafonul zilnic `AI_DAILY_CAP` e atins (ziua UTC; 0 oprește AI-ul) |
| 502 | `ai_unavailable` | niciun model n-a dat text, sau nu e nicio cheie |
| 422 | (lista FastAPI) | corp invalid (nu consumă plafonul) |

Clientul mapează fiecare cod la un mesaj și lasă calea fără AI (bifele proprii). Plafonul e un articol `AI#<zi>` în același tabel, cu `ADD cnt` condiționat de plafon (atomic), în spatele aceleiași interfețe de depozit (`take_ai_slot`; `MemoryStore` în teste). Fiecare cerere admisă consumă o unitate, chiar dacă modelele pică. Apelurile HTTP trec prin același client injectabil ca `/live-token` (`ba_server/http_client.py`, `Depends(get_http)`; testele pun un fals cu `app.dependency_overrides[get_http]`), deci un singur punct de injectare și un singur fals. Jurnalele spun doar sursa, motivul (`auth`, `rate`, `server`, `empty`, `network`) și mărimea; nu intră chei, secret sau textul promptului. Variabile de mediu: `GEMINI_API_KEY`, `DEEPSEEK_API_KEY` (parametri `NoEcho` ai șablonului; o cheie lipsă înseamnă sursa sărită), `AI_DAILY_CAP` (implicit 300), `AI_MAX_PROMPT_CHARS` (60000), `AI_TIMEOUT_S` (20 pe model; funcția are 60 s), `GEMINI_MODEL`, `DEEPSEEK_MODEL`.

**Conturile (ADR 0006).** Un secret pe persoană. Contul principal (Alex) vine din `APP_SECRET` + `USER_PK` (`u#alex`), ca înainte. Celelalte stau în `server/.accounts.json` (în `.gitignore`; modelul: `.accounts.example.json`), o listă `[{"id", "secret", "name", "address", "profile"}]`: `id` = 1–32 de litere mici sau cifre (partiția `u#<id>`, nu se mai schimbă), `secret` din `make secret`, `address` = `m` sau `f`, `profile` ≤ 800 de caractere (gol = fără). `deploy.sh` îl cere la **fiecare** lansare (fără el, conturile ar dispărea), îl validează cu `python3 -m ba_server.accounts` și îl trimite în base64 ca parametrul `NoEcho` `Accounts` (variabila `ACCOUNTS`). Un `ACCOUNTS` stricat se ignoră cu o eroare în jurnal: contul principal merge mai departe. `require_secret` găsește contul (compară cu toate secretele) și îl pune în `request.state.account`; `get_store` dă depozitul contului (`store.for_pk(pk)`, creat o dată pe cont). Fiecare cont are deci jurnalul, cursorul, epoca, ștergerea și plafonul zilnic `/ai` ale lui. Un cont nou: adaugi intrarea în fișier și relansezi; îi dai persoanei adresa și secretul pe un canal privat.

**Datele.** Un tabel DynamoDB, o partiție pe cont (`u#alex`, `u#<id>`), articole de felurile:

- `N`: contorul (`n` = ultimul număr folosit);
- `S#<n>` (12 cifre, cu zerouri): evenimentul, ca JSON într-un atribut `data` (fără probleme cu numerele zecimale);
- `I#<id>`: marcajul de idempotență, cu numărul evenimentului;
- `E` (doar după prima ștergere): epoca, atributul `v`. `AI#<zi>` e contorul zilnic al `/ai`.

Un lot se scrie într-o singură `TransactWriteItems`: contorul trece de la `n` la `n + k` doar dacă e încă `n`, plus câte un `S#` și un `I#` (cu `attribute_not_exists`) pe eveniment. Dacă alt scriitor a câștigat cursa, tranzacția pică pe condiție și lotul se reia de la citirea contorului. Loturile mari se împart în tranzacții de cel mult 49 de evenimente (limita e 100 de acțiuni) și ~3,5 MB. Tabelul e cu capacitate provizionată, clasa Standard (singura formă din limita gratuită: 25 RCU și 25 WCU pe cont, în regiune). Scrierile tranzacționale consumă dublu, de aceea implicit 15 WCU și 10 RCU.

**CORS.** Se configurează o singură dată, pe adresa funcției (`FunctionUrlConfig.Cors` din `template.yaml`): doar originea `https://alexxgalea.github.io` (fără cale, fără `*`), metodele GET și POST, antetele `authorization` și `content-type`. FastAPI nu pune antete CORS, altfel Lambda le dublează și browserul refuză cererea („multiple values”). `LOCAL_CORS_ORIGIN` pornește CORS în aplicație doar pentru rulare locală.

**Autentificare.** Adresa funcției e `AuthType: NONE`; secretul se verifică în aplicație. Secretul vine din variabila de mediu `APP_SECRET` a funcției (gratuit) și nu stă în repo. Nu se scriu în jurnale secretul și textul lui Alex.

## Teste

```
cd server
make install   # o dată: pip install -r requirements-dev.txt
make test      # sau: python3 -m pytest -q
```

Rulează fără cont AWS. `MemoryStore` și `DynamoStore` (peste moto) trec aceleași teste de contract: același eveniment de două ori (în lot, între loturi, din cereri simultane) se păstrează o dată; cursorul e fără goluri și paginat; reluarea la scriere concurentă; secretul lipsă sau greșit; CORS; forma șablonului SAM (originea PWA-ului, capacitatea provizionată, fără secrete în repo). Moto nu e sigur la fire de execuție, deci testele serializează fiecare apel către el (ca DynamoDB), dar lasă firele să se intercaleze între apeluri.

Rulare locală, pe memorie: `APP_SECRET=$(make -s secret) make run`, apoi `curl -H "Authorization: Bearer ..." localhost:8080/events`.

## Lansarea (pentru Alex)

Se poate face doar după tichetul 03 (contul AWS). Pași, o singură dată:

1. Instalează AWS CLI și SAM CLI și rulează `aws configure` (o cheie de acces a unui utilizator IAM, nu a contului rădăcină), cu regiunea aleasă în tichetul 03. Ai nevoie și de Python 3 cu `pip`.
2. Generează secretul și păstrează-l (managerul de parole): `make secret`. Are cel puțin 32 de caractere. Același secret îl scrii apoi în PWA, pe fiecare dispozitiv.
3. Lansează:

   ```
   cd server
   BA_SECRET='<secretul>' GEMINI_API_KEY='<cheia>' DEEPSEEK_API_KEY='<cheia>' AWS_REGION=<regiunea> make deploy
   ```

   `GEMINI_API_KEY` ajunge variabilă de mediu a funcției (nu stă în repo) și o folosesc `/live-token` (tichetul 08) și `/ai` (tichetul 06); `DEEPSEEK_API_KEY` e rezerva de la `/ai`. La fiecare lansare le dai din nou, iar una lipsă se golește (sursa respectivă se sare). Fără Gemini, `/live-token` răspunde 503 și Jarvis arată un mesaj clar; fără nicio cheie, `/ai` răspunde `502 ai_unavailable`.

   Scriptul construiește pachetul (Linux x86_64, Python 3.14), apoi rulează `sam deploy` și la sfârșit scrie adresa funcției (`https://<id>.lambda-url.<regiune>.on.aws`). Aceeași comandă actualizează serverul; dai de fiecare dată același secret (un secret diferit îl înlocuiește pe cel vechi, iar dispozitivele vechi sunt refuzate).
4. Notează adresa în `.scratch/platforma/issues/04-serverul-minim.md` și bifează „Lansat”.
5. Test de fum: `URL=<adresa> BA_SECRET='<secretul>' make smoke`. Trebuie să vezi `{"ok":true}`, apoi `401` fără secret, apoi `{"events":[],"cursor":0,"more":false}`.
6. Dacă `curl` dă 403 pe adresă, lipsește una dintre cele două permisiuni publice (`lambda:InvokeFunctionUrl` și `lambda:InvokeFunction` cu `InvokedViaFunctionUrl`). Șablonul le adaugă pe ambele; verifică în consolă, la funcție › Configuration › Permissions.

Opțional: `ReservedConcurrency=5` în `--parameter-overrides` (în `deploy.sh`) limitează numărul de cereri simultane și, la `0`, oprește funcția (comutator de urgență). Pe un cont nou rezervarea poate fi refuzată; atunci rămâne secretul lung ca singură apărare, iar schimbarea lui (alt `make deploy`) blochează dispozitivele vechi.

Tabelul are `DeletionPolicy: Retain`: dacă ștergi stiva, datele rămân. Costul așteptat e zero în limitele Always Free (Lambda: 1 milion de cereri pe lună; DynamoDB: 25 GB și 25 RCU/WCU); vezi `research/platforma-facts.md`, secțiunile 1 și 2, pentru ce se întâmplă la 6 luni.

**Netestat pe AWS real.** Șablonul și scriptul nu au fost rulate pe un cont AWS (nu exista contul). La primul deploy pot ieși mici ajustări: numărul versiunii stratului Lambda Web Adapter (`LambdaAdapterLayerX86:30`, verifică ultima versiune în README-ul proiectului `awslabs/aws-lambda-web-adapter`), proprietatea `InvokedViaFunctionUrl` a permisiunii, cota de memorie a contului nou.

Tichetul 06, tot netestat pe AWS real: apelurile către Gemini și DeepSeek (în teste sunt false), `ADD cnt` pe DynamoDB real (doar pe moto) și cele două modele la rând sub `Timeout: 60`.
