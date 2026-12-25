# Redesign pentru telefon (varianta A, „o singură acțiune”)

**Status:** ready-for-agent

## Problema

Alex folosește aplicația, de acum numită **Apprep**, pe un iPhone cu 320 px lățime utilă (Display Zoom). Fiecare ecran pornește cu paragrafe explicative, etichete de 10–12 px și multe carduri la fel de importante, deci nu se vede ce e de făcut.

## Soluția

Structura A din `prototype.html` (`prototip.md`): următorul pas domină ecranul, patru tab-uri, text mare. Se schimbă doar interfața: jurnalul, `S`, Leitner, planul, scorul, textele de conținut și cheile din `localStorage` rămân.

## Hotărâri (Alex, 25 decembrie 2026)

1. **Tab-uri:** Azi, Exersează, Studiu, Progres.
2. **Exersează:** butonul mare „Mix inteligent”, apoi Voce tare, Jarvis, Întrebări deschise, Simulare, Greșelile mele, Certificare, Live coding, Schelete. Exersarea pe un modul pornește din pagina modulului.
3. **Studiu:** modulele de la cel mai slab, cu căutare; pagina modulului are fișa, grilele, cardurile și scheletele lui. Sub module, „Referințe”: Glosar, Pattern-uri, System design, Formulări, Comportamental, Tactici. Golurile („Pentru tine”) trec în Progres, la „Cele mai slabe acum”.
4. **Setări:** ecran separat, deschis din ultimul rând al Progresului (planul, serverul, sincronizarea, exportul, livrarea zilnică, cheile). Rândul poartă un semn doar când sincronizarea are o problemă.
5. **Antetul** dispare; procentul de pregătire rămâne în Progres.
6. **Grila:** după răspuns se văd ideea principală și explicația variantei alese; restul stă sub „Pe larg”. „Mai departe” e fix jos. Textele explicațiilor nu se schimbă.
7. **Livrare pe bucăți:** fiecare tichet e un PR pe care Alex îl vede pe telefon înaintea următorului.
8. **Numele:** Apprep. Repo-ul, adresa și cheile de stocare rămân (altfel s-ar pierde datele).
9. **Fără numele firmei:** aplicația nu numește firma sau produsele ei; `validate.mjs` păzește regula. Făcut în tichetul 01.

## Reguli de interfață

- Referința e 320 px, light și dark; se verifică și 360 și 393 px. Fără derulare orizontală, în afară de blocurile de cod.
- Textul de citit are cel puțin 16 px; nimic sub 13 px, în afară de cod și diagrame.
- Ținte de atingere de cel puțin 44 px. Câmpurile au 16 px (altfel iOS face zoom).
- O singură acțiune principală pe ecran. Fără paragrafe introductive despre cum funcționează algoritmul.
- Fără etichete monospațiate cu majuscule. Zonele sigure le ține `main`, după ce dispare antetul.
- În timpul unei sesiuni (grile, carduri, lecție), tab-urile sunt ascunse, iar ieșirea e „×”.

## Teste

`tools/test_phone.py` crește cu fiecare tichet: 320 px, toate ecranele atinse, mărimea textului și ținte. Testele existente care navighează prin tab-urile vechi se mută pe cele noi, fără să piardă verificări. Funcțiile din `window.__prep` rămân.

## În afara scopului

Conținutul, algoritmii, serverul, redenumirea repo-ului și a adresei.
