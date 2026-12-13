# Loturile zilnice intră în aplicație fără revizuire umană, după o poartă automată

Un task programat rulează în fiecare zi un job care „vizitează” un modul: îl leagă de puncte, rescrie explicațiile grilelor lui în formatul pentru începători și adaugă grile noi pe punctele cu cele mai puține grile. Ce produce o rulare e un **lot**: cel mult 8 itemi, marcați cu data rulării. Lotul nu trece pe la Alex înainte să intre: sesiunea deschide PR-ul în `main` și îl îmbină singură, dacă trece poarta.

La prima vedere, decizia contrazice principiul 4 din `docs/imbunatatire.md` („Modelul nu e sursă de fapte”). Revizuirea omului e înlocuită de o poartă care verifică faptele, nu doar forma:

- **Un rezolvitor orb**: un al doilea agent, independent, primește grila fără explicație și răspunde singur. Dacă nu ajunge la varianta de la indexul 0 sau găsește două variante apărabile, grila se aruncă, nu se repară.
- **Sursa primară**: fiecare afirmație de fapt din grilă și din explicație are o sursă primară (URL), notată în `research/interview-facts.md`. O afirmație fără sursă aruncă grila.
- **Rularea codului**: o grilă cu cod al cărei răspuns e o ieșire sau o excepție se rulează (Python, JS, TS strict), iar ieșirea trebuie să fie exact varianta corectă.
- **Regulile existente**: validarea, indiciile de formă, `xcheck`, `fencew`, testele de unitate și de interfață și capturile la 360 px. Dacă un singur pas pică, lotul nu intră, ramura rămâne pentru Alex, iar el primește o notificare cu motivul.

## Considered Options

- **PR zilnic, îmbinat de Alex**: poarta cea mai sigură, dar o sarcină zilnică în plus pe telefon. Recomandarea inițială a fost aceasta, pentru primele 2–3 săptămâni. Alex a ales merge-ul automat.
- **Coadă „nouă” în aplicație**: grilele intră în `main`, iar Alex le confirmă sau le marchează greșite când le lucrează. E o funcție a aplicației care cere un spec propriu și citirea jurnalului de către job.

## Consequences

- O grilă greșită poate ajunge la Alex. Plasa de siguranță e **retragerea**: fiecare grilă dintr-un lot are câmpul `lot`, iar un lot întreg se scoate dintr-o singură comandă. Butonul „Grilă greșită” din aplicație (eveniment în jurnal, citit de rularea următoare) e un spec separat, de după.
- Explicațiile rescrise schimbă textul sub grile pe care Alex le-a învățat deja. Întrebarea și variantele nu se schimbă, deci progresul (cutiile) rămâne, iar rescrierile trec prin aceeași verificare a faptelor.
- Revenirea la revizuire umană e ieftină pentru loturile viitoare (taskul deschide doar PR-ul), dar loturile deja intrate trebuie atunci reauditate. De aceea grilele și rescrierile poartă lotul.
- Jobul nu scrie fișe, puncte sau module. Temele noi le alege Alex, într-o listă; jobul le preia doar după ce au fișă și puncte.
