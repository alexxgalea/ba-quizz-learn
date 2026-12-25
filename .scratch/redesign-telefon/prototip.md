# Redesign pentru telefon: prototipul

Status: ready-for-human

Alex folosește aplicația pe un iPhone cu 320 px lățime utilă (Display Zoom). Bug-urile de încadrare (tab-ul Progres în afara ecranului, conținut vizibil deasupra antetului) sunt reparate separat; `tools/test_phone.py` le păzește.

Întrebarea prototipului (`prototype.html`, de aruncat): ce structură face aplicația lizibilă la 320 px? Fiecare variantă are Azi, o grilă și Progres; cifrele sunt de probă.

- A, o singură acțiune: următorul pas domină ecranul; 4 tab-uri (Grile, Oral și Jarvis se strâng în „Exersează”).
- B, liste ca în iOS: rânduri mari, 5 tab-uri, setările pe ecranul lor.
- C, ecrane întregi: un pas pe ecran, fără tab-uri; „Continuă” și „Meniu” jos.

Recomandare: A, cu lista de module din Progres-ul lui B. Verdictul lui Alex: de scris aici.
