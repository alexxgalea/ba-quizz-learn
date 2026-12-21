# Loturile zilnice trec printr-o poartă automată, apoi le acceptă Alex din Telegram

Un task programat rulează în fiecare zi un job care „vizitează” un modul: îl leagă de puncte, rescrie explicațiile grilelor lui în formatul pentru începători și adaugă grile noi pe punctele cu cele mai puține grile. Ce produce o rulare e un **lot**: cel mult 8 itemi, marcați cu data rulării. Lotul trece întâi printr-o poartă automată, apoi ajunge la Alex pe Telegram, unde îl acceptă sau nu. Intră în aplicație doar ce a acceptat.

Poarta automată verifică faptele, nu doar forma, ca Alex să citească doar loturi care au trecut deja de ea:

- **Un rezolvitor orb**: un al doilea agent, independent, primește grila fără explicație și răspunde singur. Dacă nu ajunge la varianta de la indexul 0 sau găsește două variante apărabile, grila se aruncă, nu se repară.
- **Sursa primară**: fiecare afirmație de fapt din grilă și din explicație are o sursă primară (URL), notată în `research/interview-facts.md`. O afirmație fără sursă aruncă grila.
- **Rularea codului**: o grilă cu cod al cărei răspuns e o ieșire sau o excepție se rulează (Python, JS, TS strict), iar ieșirea trebuie să fie exact varianta corectă.
- **Regulile existente**: validarea, indiciile de formă, `xcheck`, `fencew`, testele de unitate și de interfață și capturile la 360 px.

## Considered Options

- **Merge automat după poartă, fără om**: ales întâi în grilling-ul din 1–13 decembrie 2026 și inversat în aceeași sesiune, când Telegram a făcut acceptarea ieftină. Ar fi contrazis principiul 4 din `docs/imbunatatire.md` („Modelul nu e sursă de fapte”).
- **Fereastră de veto** (lotul intră singur seara, dacă nu e respins): nu blochează nimic, dar un lot necitit tot ar intra.
- **PR pe GitHub, îmbinat de Alex**: aceeași poartă umană, dar fiecare lot se citește în interfața GitHub, pe telefon.
- **Canalele Claude Code pentru Telegram**: merg doar cât rulează o sesiune locală, iar sesiunile din cloud și cele programate nu le pot folosi (docs › Channels, verificat pe 13 decembrie 2026). Botul stă deci pe serverul propriu (ADR 0004).

## Consequences

- Serverul primește webhook-ul botului Telegram și ține tokenul botului și un token GitHub. Doar contul lui Alex poate accepta loturi, fiindcă un lot schimbă conținutul tuturor conturilor.
- Un lot pe care Alex nu-l citește nu intră. Ce se întâmplă cu loturile neprimite și cu cele respinse e în spec (`.scratch/grile-zilnice/`).
- Taskul programat nu se poate opri din afara claude.ai (nu există API de pauză, docs › Routines). De aceea, livrarea zilnică se dezactivează dintr-un buton în aplicație, care schimbă un comutator pe server. Jobul îl citește la pornire și iese imediat dacă livrarea e oprită. (Înlocuit de ADR 0008: ceasul stă pe server și nu mai pornește taskul cu livrarea oprită.)
- Explicațiile rescrise schimbă textul sub grile pe care Alex le-a învățat deja. Întrebarea și variantele nu se schimbă, deci progresul (cutiile) rămâne.
- Fiecare grilă și fiecare rescriere poartă lotul, ca un lot acceptat greșit să poată fi retras întreg.
- Jobul nu scrie fișe, puncte sau module. Temele noi le alege Alex, într-o listă; jobul le preia doar după ce au fișă și puncte.
