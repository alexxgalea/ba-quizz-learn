# Temele lui Alex pentru livrarea zilnică

Lista pe care livrarea o citește când toate modulele P1–P3 sunt gata (`node tools/livrare.mjs`). O temă e un modul care are deja fișă și puncte, cu un punct opțional: livrarea nu scrie fișe, puncte sau module noi, deci o temă fără fișă e ignorată și raportată.

```text
- <modul>          o temă pe tot modulul (grile pe punctele cu cele mai puține grile)
- <modul>:<punct>  o temă pe un punct al fișei (numărul de la 1), urmat de o notă liberă
```

Rularea care servește o temă adaugă pe rândul ei ` [lot AAAA-LL-ZZ]` în același PR cu lotul; un rând cu acest semn nu mai e deschis (dacă PR-ul se închide fără nimic acceptat, semnul dispare și tema rămâne deschisă). Se citesc doar rândurile care încep cu `- `.

## Teme deschise

