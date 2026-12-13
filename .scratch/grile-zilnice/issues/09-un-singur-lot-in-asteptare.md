# 09: Un singur lot în așteptare

**What to build:** cât un lot așteaptă răspuns, rularea zilnică nu face altul: cere serverului amintirea, iar Alex primește pe Telegram un singur mesaj pe zi despre lotul deschis (spec › Solution). La a treia amintire, serverul oprește livrarea și îi spune lui Alex asta; o pornește din nou din aplicație sau cu `/porneste`. Fără „Nimic de făcut” (niciun modul și nicio temă), rularea trimite mesajul și cere oprirea livrării.

**Blocked by:** 08 (lotul în Telegram).

**Status:** ready-for-agent

- [ ] Teste de server: amintirea trimite un mesaj; a treia oprește livrarea și trimite mesajul de oprire; un lot hotărât între timp nu mai primește amintiri; repornirea resetează numărul de amintiri.
- [ ] Skill-ul livrării iese fără lot nou cât unul e deschis și trimite „Nimic de făcut” când nu mai are ce face.
