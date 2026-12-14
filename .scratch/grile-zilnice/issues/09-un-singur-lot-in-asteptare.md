# 09: Un singur lot în așteptare

**What to build:** cât un lot așteaptă răspuns, rularea zilnică nu face altul: cere serverului amintirea, iar Alex primește pe Telegram un singur mesaj pe zi despre lotul deschis (spec › Solution). La a treia amintire, serverul oprește livrarea și îi spune lui Alex asta; o pornește din nou din aplicație sau cu `/porneste`. Fără „Nimic de făcut” (niciun modul și nicio temă), rularea trimite mesajul și cere oprirea livrării.

**Blocked by:** 08 (lotul în Telegram).

**Status:** done

- [x] Teste de server: amintirea trimite un mesaj; a treia oprește livrarea și trimite mesajul de oprire; un lot hotărât între timp nu mai primește amintiri; repornirea resetează numărul de amintiri.
- [x] Skill-ul livrării iese fără lot nou cât unul e deschis și trimite „Nimic de făcut” când nu mai are ce face.

## Comments

Făcut pe server (`ba_server/batch.py`: `remind`, `nothing_to_do`, `pending_summary`, `reset_reminders`; `clock.py`; `routers/delivery.py`: `POST /delivery/reminder`, `POST /delivery/nothing`, `pending` în `GET /delivery`; `delivery.set_on` resetează amintirile la repornire, din aplicație și din `/porneste`). Numărul de amintiri și ziua ultimului mesaj stau în `DLB` (`reminders`, `reminded`); lotul însuși e mesajul zilei lui, deci prima amintire vine a doua zi, iar a treia oprește livrarea. Teste: `server/tests/test_reminder.py`. Aplicația arată „Lot în așteptare” în Progres › Livrarea zilnică (`tools/unit/delivery.test.mjs`, `tools/test_delivery.py`). Skill-ul (`SKILL.md`, `server.md`) iese după amintire și trimite „Nimic de făcut” prin `/delivery/nothing`.

Pentru Alex: doar relansarea serverului (`make deploy`, cu aceleași variabile), ca endpointurile noi să existe; până atunci skill-ul primește 404 la `/delivery/reminder` și `/delivery/nothing`.
