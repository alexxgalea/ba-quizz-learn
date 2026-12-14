# 07: Comutatorul livrării: server, Telegram, aplicație

**What to build:** Alex pornește și oprește livrarea zilnică din aplicație (Progres › Livrarea zilnică) sau din Telegram (`/opreste`, `/porneste`, `/stare`), iar starea e una singură, pe server (spec › Serverul, › Aplicația). Serverul primește webhook-ul botului, cu secretul webhook-ului verificat în antet și doar de la chat-ul lui Alex; un chat străin sau un secret greșit e refuzat fără efect. Starea se citește de contul `alex` și cu secretul livrării (folosit de job) și se scrie doar de contul `alex` și din Telegram. Configurarea nouă vine din mediu (tokenul botului, secretul webhook-ului, id-ul chat-ului, secretul livrării; tokenul GitHub vine în tichetul 08), cerută de scriptul de lansare ca secretele conturilor, iar webhook-ul se înregistrează la lansare. În aplicație, secțiunea apare doar cu serverul configurat și contul `alex`; arată starea, data ultimului lot (sau „încă niciunul”) și butonul, și nu intră în starea aplicației, în export sau în brief.

**Blocked by:** None (can start immediately).

**Status:** ready-for-human

Pas doar pentru Alex: creează botul la BotFather, dă tokenul și id-ul chat-ului la lansare (un `/wizard` poate ghida pașii).

- [x] Teste de server cu aplicația creată în test și cu un Telegram fals prin clientul HTTP injectabil: comenzile schimbă și raportează starea; chat străin și secret greșit refuzate; secretul livrării doar citește; alt cont nu poate scrie.
- [x] Un test de ecran cu un server fals: secțiunea apare doar pentru contul `alex`, butonul schimbă starea, iar fără server secțiunea lipsește.
- [x] Contractul endpointurilor e în README-ul serverului; secretele nu apar în repo, în loguri sau în răspunsuri.
- [ ] Lansat: `/stare` din Telegram răspunde cu starea reală, iar butonul din aplicație o schimbă.

## Comments

Făcut (13 decembrie 2026): serverul (`GET` / `POST /delivery`, `/telegram/webhook`, starea `DLV` în partiția lui Alex, configurarea din mediu și `deploy.sh`), clientul (`src/delivery.js`) și Progres › Livrarea zilnică. Teste: `server/tests/test_delivery.py` (+ contractul în `test_store_contract.py`, șablonul în `test_template.py`), `tools/unit/delivery.test.mjs`, `tools/test_delivery.py`.

Hotărâri de implementare:
- Comutatorul e `POST /delivery` (nu PUT), fiindcă CORS-ul funcției permite doar GET și POST.
- Starea (`on`, `last_batch`) stă într-un articol `DLV`; nu se șterge la `POST /events/purge` (e starea livrării, nu jurnal). `last_batch` îl scrie tichetul 08 (`store.delivery_update({"last_batch": ...})`); `on` implicit e pornit.
- Alt chat Telegram primește 200 fără efect (un non-2xx l-ar face pe Telegram să reîncerce); secretul greșit al webhook-ului primește 401.
- `deploy.sh` cere cele patru variabile toate sau niciuna: fără niciuna se lansează cu avertisment (serverul merge, livrarea nu), cu doar unele se oprește. Cerința „ca secretele conturilor” e deci respectată doar când livrarea e pornită, ca să nu blocheze lansările de până la crearea botului.
- `HttpClient` n-a trebuit extins: `sendMessage` și `setWebhook` sunt POST. GET / PUT / DELETE pentru GitHub rămân pentru tichetul 08.

Rămâne pentru Alex (pasul „Lansat”):
1. La BotFather: `/newbot`, notează tokenul. Scrie-i botului un mesaj și ia id-ul chat-ului din `https://api.telegram.org/bot<token>/getUpdates` (`message.chat.id`).
2. Generează două secrete noi (`make secret`, de două ori): unul pentru webhook (`TELEGRAM_WEBHOOK_SECRET`), unul pentru job (`DELIVERY_SECRET`).
3. Lansează: `BA_SECRET=… TELEGRAM_BOT_TOKEN=… TELEGRAM_WEBHOOK_SECRET=… TELEGRAM_CHAT_ID=… DELIVERY_SECRET=… make deploy`; scriptul înregistrează singur webhook-ul. Dă din nou, la fiecare lansare, și conturile și cheile AI.
4. Verifică: `/stare` în Telegram răspunde cu starea reală, iar butonul din aplicație (după „Publică”) o schimbă. `DELIVERY_SECRET` merge apoi, ca credențial de rețea, în mediul taskului programat (tichetul 11).
