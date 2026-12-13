# 07: Comutatorul livrării: server, Telegram, aplicație

**What to build:** Alex pornește și oprește livrarea zilnică din aplicație (Progres › Livrarea zilnică) sau din Telegram (`/opreste`, `/porneste`, `/stare`), iar starea e una singură, pe server (spec › Serverul, › Aplicația). Serverul primește webhook-ul botului, cu secretul webhook-ului verificat în antet și doar de la chat-ul lui Alex; un chat străin sau un secret greșit e refuzat fără efect. Starea se citește de contul `alex` și cu secretul livrării (folosit de job) și se scrie doar de contul `alex` și din Telegram. Configurarea nouă vine din mediu (tokenul botului, secretul webhook-ului, id-ul chat-ului, secretul livrării; tokenul GitHub vine în tichetul 08), cerută de scriptul de lansare ca secretele conturilor, iar webhook-ul se înregistrează la lansare. În aplicație, secțiunea apare doar cu serverul configurat și contul `alex`; arată starea, data ultimului lot (sau „încă niciunul”) și butonul, și nu intră în starea aplicației, în export sau în brief.

**Blocked by:** None (can start immediately).

**Status:** ready-for-agent

Pas doar pentru Alex: creează botul la BotFather, dă tokenul și id-ul chat-ului la lansare (un `/wizard` poate ghida pașii).

- [ ] Teste de server cu aplicația creată în test și cu un Telegram fals prin clientul HTTP injectabil: comenzile schimbă și raportează starea; chat străin și secret greșit refuzate; secretul livrării doar citește; alt cont nu poate scrie.
- [ ] Un test de ecran cu un server fals: secțiunea apare doar pentru contul `alex`, butonul schimbă starea, iar fără server secțiunea lipsește.
- [ ] Contractul endpointurilor e în README-ul serverului; secretele nu apar în repo, în loguri sau în răspunsuri.
- [ ] Lansat: `/stare` din Telegram răspunde cu starea reală, iar butonul din aplicație o schimbă.
