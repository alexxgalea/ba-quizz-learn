# 03: Skill-ul `profesor`

**What to build:** o skill de proiect, `profesor`, pe care o cheamă și modelul, și Alex (pe un id de grilă, un termen de glosar sau un punct de fișă), care scrie explicații ca un profesor care nu pune întrebări: dacă îi lipsește ceva, își spune presupunerea. Conține într-un singur loc (spec › Skill-ul `profesor`): principiile luate de la `/teach` și din pionierul glosarului (misiunea, sursele înaintea memoriei modelului, fără termeni nedefiniți, zona proximă din profil, confuziile ca semnal, reamintirea, analogia cu structura conceptului și maparea spusă), regula corelației (același mecanism, unde nu mai ține, niciuna dacă nu există; ordinea experiența lui Alex → munca de la Onapsis, doar public → alte grile și puncte → C++), regula „despre Onapsis doar ce e public”, câte o secțiune de format pentru grilă (forma din tichetul 02), termen de glosar (pionierul) și desfășurare (formatul de acum) și verificările de rulat după scriere. Citește misiunea și profilul de cunoștințe. `CLAUDE.md` › „Stilul explicațiilor” devine o trimitere la skill (comenzile de verificare rămân în `CLAUDE.md`). Proba: profesorul rescrie încă 2–3 grile `oop`, iar Alex le citește pe telefon.

**Blocked by:** 02 (forma nouă a explicației).

**Status:** ready-for-human

- [x] Skill-ul e scris după `/writing-for-agents`: descrierea spune când se cheamă, corpul e scurt, iar formatele lungi stau în fișiere de referință alături.
- [x] Nicio regulă de explicare nu mai e dublată între `CLAUDE.md` și skill.
- [x] Rescrierile de probă trec validarea, `cues`, `xcheck` și limita de coloane; fiecare fapt nou are sursa în fișierul cu faptele verificate.
- [ ] Alex a citit rescrierile de probă; observațiile lui sunt fie aplicate în skill, fie notate aici, la Comments.

## Comments

**13 decembrie 2026 (implementare).**
- Skill-ul: `.claude/skills/profesor/` = `SKILL.md` (pașii, principiile, regula corelației, sursele, verificările; model-invocat, descrierea are trei ramuri: grilă, termen, punct) + `grila.md`, `glosar.md`, `desfasurare.md` (formatele). Scris după `writing-for-agents`.
- Mutat din `CLAUDE.md` › Stilul explicațiilor în skill: toate regulile de explicare (propoziții scurte, `Legătură`, `Varianta greșită`, surse și `interview-facts.md`, diagrame ≤ 36, tot paragraful Desfășurări cu limitele ei și cu calibrarea, `În C++` / `Unde nu ține`, glosarul pentru începători). Au rămas în `CLAUDE.md`: trimiterea la skill și linia cu comenzile `cues` / `xcheck` / `fencew` (comenzile; descrierile lor sunt la Utilitare). Limitele tehnice de desfășurări (`DESF_LIMITS`) au trecut în `desfasurare.md`, fiindcă cine scrie are nevoie de ele; le verifică `validate.mjs`. Regula „despre Onapsis doar ce e public” rămâne în `CLAUDE.md` (sus, e a repo-ului); skill-ul trimite la ea.
- Probă: `oop-05` (L3, `super()` / MRO), `oop-10` (valoarea implicită mutabilă din dataclass) și `oop-13` (`__init__` uitat). Alese fiindcă `oop-05` e cea mai grea grilă din `oop` (L3, cu o formulare de evitat în fișă: „`super()` cheamă mereu clasa părinte directă”), iar `oop-10` și `oop-13` sunt capcane din lista „de evitat” / cu prieten fals din C++ (în C++ inițializatorul de membru se evaluează per obiect, iar constructorul bazei rulează singur). Nu există date de progres pe care să le fi citit: alegerea e după nivel, formulări de evitat și prieteni falși.
- Fapte noi: `research/interview-facts.md` § 59. O eroare de fapt corectată: `ctx` și `e` ale lui `oop-10` spuneau că dataclass-ul verifică `list`, `dict`, `set`; de la 3.11 verifică „nehashable”.
- Rămâne pentru Alex: **citește pe telefon `OOP-05`, `OOP-10` și `OOP-13`** (Studiu › grile `oop`, răspunde greșit ca să vezi tot) și notează aici observațiile; cele de format se aplică în skill.
