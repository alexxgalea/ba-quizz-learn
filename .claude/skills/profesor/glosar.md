# Formatul unui termen de glosar

Termenii stau în `src/expl/glosar.md`, câte o secțiune `### Termen`. Pionierul formatului e `CI/CD`; deschide-l ca model. Un termen scris pentru cineva care n-a mai întâlnit conceptul are `Problema:` și se afișează în trei benzi. Termenii fără `Problema:` se afișează ca înainte: nu-i rescrii doar ca să le schimbi forma. Hotărârea lui Alex (27 noiembrie 2026): notițele de o frază nu se leagă în cap. Sintaxa și ce verifică build-ul: `README.md` › Glosarul pentru începători.

## Cum scrii

Pornești de la Problemă, nu de la definiție. Ordinea scrierii: Problema, apoi Definiția (fără cuvinte nedefinite), apoi Cuvintele de care depind pașii, apoi pașii.

````markdown
### CI/CD
Forme: CI/CD, CI, CD, Continuous Integration
Definiție: o frază, fără cuvinte nedefinite.
Problema: povestea concretă de dinainte de concept.
Scop: opțional.
Analogie: cu structura conceptului; maparea spusă (tava = schimbarea, controalele = testele).
Cuvinte:
- termen: definiție
Cum merge:
1. un pas, o idee
Exemplu: text, apoi cod cu rânduri ≤ 36.
Nu confunda:
- confuzia frecventă
Legătură: unde l-a văzut deja Alex.
Limită: unde se oprește.
La interviu: „o frază de spus unui coleg”
Verifică-te: întrebarea de reamintire.
Răspuns: răspunsul ei, ascuns până la atingere.
Citește:
- [Titlu](https://sursa-primară)
Vezi și: termen, termen
````

- **Forme**: formele flexionate după care aplicația găsește termenul în texte. Trebuie să fie unice în tot glosarul.
- **Definiție**: o frază. Nu folosește cuvinte nedefinite.
- **Problema**: povestea concretă. Alex trebuie să simtă lipsa înainte să primească numele.
- **Cuvinte**: cel mult 6 rânduri `- termen: definiție`: cuvintele de care depind pașii, nu tot vocabularul temei.
- **Cum merge**: cel mult 7 pași `1. …`, câte o idee pe pas, **doar** cu cuvintele din `Cuvinte` și cele din „Solid”.
- **Analogie**: își spune maparea piesă cu piesă și locul unde se oprește.
- **Exemplu**: text, apoi cod cu rânduri de cel mult 36 de caractere.
- **Nu confunda**: confuziile frecvente, câte un rând `- …`; la fel ca la grile, confuziile sunt semnal.
- **Legătură** („Unde l-ai văzut deja”): regula corelației din `SKILL.md`; aici e firesc să apară și aplicația asta, ca la CI/CD.
- **La interviu**: numele câmpului în glosar rămâne acesta (parserul glosarului nu are aliasul). Scrii fraza ca pentru un coleg sau un review.
- **Verifică-te** + **Răspuns**: se scriu împreună. Întrebarea cere o predicție într-o situație nouă.
- **Citește**: rânduri `- [Titlu](https://…)`, sursa primară.

## Reguli

- Fără definiții circulare și fără cuvinte nedefinite nici în `Definiție`, nici în pași.
- Un cuvânt greu care nu e în glosar și nu e în `Cuvinte` se explică în fraza în care apare.
- Verificarea: `python3 tools/test_gloss.py`. Faptele se verifică și se notează ca la grile (`SKILL.md` › Surse).
