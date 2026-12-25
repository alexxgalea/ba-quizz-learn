# 02: Bara cu patru tab-uri, Azi și Progres

**Parent:** `.scratch/redesign-telefon/spec.md`

**What to build:** bara Azi / Exersează / Studiu / Progres, fără antet. Azi: pasul următor pe toată lățimea, apoi sarcinile zilei (modul interviu păstrează zilele, pliate). Progres: procentul, întrebări văzute, răspunsuri corecte, „Cele mai slabe acum”, toate modulele ca listă, istoricul și rândul „Setări”. Exersează e o primă listă care duce la ecranele existente de grile, oral și Jarvis.

**Blocked by:** 01

**Status:** done

- [x] Tot ce se putea porni din Plan, Grile, Oral și Jarvis se poate porni în cel mult două atingeri.
- [x] Setările stau pe ecranul lor; semnul de pe rând apare doar la o problemă de sincronizare.
- [x] Cutiile de repetare arată și cutiile 6–8 (azi lipsesc din Progres și Oral).
- [x] `test_phone.py` verifică regulile de interfață pe Azi, Exersează, Progres și Setări.

## Note

- „Cel mult două atingeri” se numără de pe ecranul Exersează.
- „Grile pe module” e un rând temporar în Exersează, până când pagina modulului (04) pornește grilele. Live coding și Scheletele se deschid încă în Studiu.
- În timpul unei sesiuni tab-urile rămân vizibile până la 03.
