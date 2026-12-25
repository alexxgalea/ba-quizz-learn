<!-- Desfășurările fișei `domain` (11 puncte). Format și reguli: lib.mjs (checkDesf), .scratch/desfasurari/spec.md. Faptele: research/interview-facts.md, secțiunea 39 (SAP, SOC, CVE-uri), plus 20 și 22 la exemplele Python. Fără C++: modulul nu are echivalent real. Aplicația nu numește firma sau produsele ei. -->

### harta
Problema: O companie mare își ține facturile, salariile și stocurile într-un sistem SAP, deci o compromitere îi oprește business-ul. Un SIEM generic primește logurile lui, dar nu înțelege contextul SAP și nu știe care rând e un atac. Modulul răspunde la cinci întrebări: de ce se apără SAP la nivel de aplicație, cum funcționează detecția, ce s-a întâmplat în cazurile reale, ce vocabular trebuie să știi și ce ai construi tu în jurul detecției.
Grupuri:
- 1–2: de ce la nivel de aplicație și ce nevoi are clientul
- 3–5: cum funcționează detecția (monitorizare, reguli, alerte în SIEM, pre-patch protection)
- 6–7: cazuri reale (RECON, ICMAD, OVERPASS)
- 8: AI în livrare
- 9–10: vocabularul (SAP, ERP, ABAP, apoi SOC)
- 11: cum arată pipeline-ul pe care l-ai construi

### 1
Problema: O companie mare își ține facturile, salariile și stocurile într-un sistem SAP. Antivirusul și firewall-ul nu văd în aplicație. Dacă e compromis, se oprește business-ul.
Ideea: SAP și Oracle sunt aplicații business-critical: pe ele rulează procesele de bază ale companiei. De aceea se apără la nivel de aplicație. Contează ce face un user în sistem, nu doar ce trafic trece prin rețea.
Analogie: Paznicul unei bănci știe ce înseamnă ușa seifului deschisă noaptea. Cel dintr-un bloc de birouri vede doar o ușă. Seiful e aplicația SAP, iar al doilea paznic e firewall-ul.
Legătură: Cardul oral o-dom-1 cere prezentarea.
Tablă:
- problema: SAP business-critical
- ideea: nivel de aplicație
- schemă:
```text
firewall-ul vede rețeaua
↓ nu vede în aplicație
SAP rămâne neprotejat
↓ monitorizezi aplicația
vezi ce face userul în SAP
```
- analogie: paznicul unei bănci
- punct: aplicații, nu rețea

### 2
Problema: „Threat Detection & Response”, „Vulnerability Management” și „Compliance” sună la fel pentru cineva din afară, iar când vorbești despre un produs de securitate le amesteci.
Ideea: Fiecare zonă răspunde la altă nevoie a clientului. Detecția prinde un atac în desfășurare. Managementul vulnerabilităților găsește și prioritizează găurile deschise. Compliance-ul dă auditorului dovezi că regulile se respectă.
Exemplu:
```text
„Cineva exploatează o breșă acum”
  → detecție
„Lipsește un patch pe 40 de sisteme”
  → vulnerabilități
„Auditorul cere dovezi SOX”
  → compliance
```
Legătură: DOM-01 cere să recunoști prima nevoie.
Tablă:
- problema: trei zone, același sunet
- ideea: detecție; vulnerabilități
- schemă:
```text
atac în desfășurare
↓ îl prinde
detecție
↓ breșă deschisă sau audit
vulnerabilități, compliance
```
- punct: trei nevoi, trei zone

### 3
Problema: La 2 noaptea cineva își dă un rol de administrator în sistemul SAP al companiei. Nimeni nu se uită la loguri până la următorul audit.
Ideea: Un produs de detecție monitorizează continuu sistemul SAP. E un „early warning system” pentru schimbări neautorizate, abuz sau atacuri. O alertă bună vine cu severitate, cauză și pași de remediere. Exemplul compară rolurile de ieri cu cele de azi, în mic.
Exemplu:
```python
old = {"ana": {"citire"}}
new = {"ana": {"citire", "admin"}}
for u, r in new.items():
    if "admin" in r - old[u]:
        print(u)  # → ana
```
Legătură: DOM-01.
Tablă:
- problema: admin la 2 noaptea
- ideea: monitorizare continuă
- schemă:
```text
loguri SAP, non-stop
↓ compari cu normalul
vede rolul nou de admin
↓ alertă
severitate, cauză, remediere
```
- punct: early warning

### 4
Greu: da
Problema: Un sistem SAP scrie evenimente non-stop, iar un analist nu le poate citi rând cu rând. Un login ciudat arată ca oricare altul până când o regulă îl recunoaște.
Ideea: Peste evenimentele sistemului SAP rulează reguli de detecție. O regulă e o condiție pe un eveniment, iar exemplul încearcă două. Evenimentele vin din mai multe componente: ABAP, Java, HANA și SAProuter, plus cloud-ul, cu RISE și BTP. O regulă prinde doar ce descrie condiția ei. Pentru restul există scorul de anomalie: cât de mult diferă comportamentul de cel obișnuit.
Exemplu:
```python
def brute(e): return e["fail"] > 4
def adm(e): return e["adm"]
e = {"fail": 7, "adm": False}
for r in (brute, adm):
    if r(e):
        print(r.__name__)  # → brute
```
Legătură: Kata k12 (motorul de reguli de detecție) și DOM-03.
Tablă:
- problema: evenimente fără sfârșit
- ideea: reguli de detecție
- schemă:
```text
evenimentele sistemului SAP
↓ reguli de detecție
condiție pe eveniment
↓ potrivire
alertă
```
- punct: regulă = condiție

### 5
Greu: da
Problema: SAP publică un patch, dar clientul îl aplică abia după testare și o fereastră de mentenanță. Între timp vulnerabilitatea e publică, iar SOC-ul nu știe dacă o exploatează cineva.
Ideea: Alertele ajung în SIEM-ul clientului, de exemplu Splunk, Microsoft Sentinel sau IBM QRadar. Formatele obișnuite sunt LEEF, CEF și JSON, prin syslog. „Pre-patch protection” înseamnă că monitorizezi exploatarea cât timp patch-ul lipsește: nu există încă (zero-day) sau nu e aplicat.
Analogie: Broasca ușii e defectă, iar lăcătușul vine peste două luni. Între timp pui o cameră pe ușă. Nu repari broasca, dar afli dacă cineva o încearcă.
Legătură: DOM-05 și DOM-08.
Tablă:
- problema: patch aplicat târziu
- ideea: SIEM; pre-patch protection
- schemă:
```text
patch publicat, neaplicat
↓ pre-patch protection
regula vede tentativele
↓ alertă în SIEM
SOC-ul reacționează
```
- analogie: cameră pe ușă
- punct: monitorizezi, nu repari

### 6
Greu: da
Problema: Spui că vulnerabilitățile SAP sunt grave, iar colegul cere un exemplu. Fără un caz concret, afirmația rămâne generală.
Ideea: Ții minte două cazuri. RECON (CVE-2020-6287, CVSS 10) e din NetWeaver AS Java, cu patch în iulie 2020. Numele înseamnă Remotely Exploitable Code On NetWeaver. ICMAD, din februarie 2022, include CVE-2022-22536, tot CVSS 10, plus două defecte mai mici. CVSS e scorul de gravitate al unei vulnerabilități, iar 10 e maximul.
Exemplu:
```text
„RECON, din 2020, avea CVSS 10
 și era în NetWeaver Java.
 ICMAD, din 2022, la fel de grav.”
```
Legătură: OVERPASS (punctul 7) e al treilea caz.
Tablă:
- problema: afirmație fără exemplu
- ideea: RECON; ICMAD
- schemă:
```text
RECON, 2020
↓ NetWeaver AS Java
CVSS 10
↓ doi ani mai târziu
ICMAD, tot CVSS 10
```
- punct: două cazuri concrete

### 7
Greu: da
Problema: În septembrie 2026 apare un defect cu scor maxim în kernelul SAP, exploatabil de la distanță și fără parolă. Clientul trebuie să testeze patch-ul înainte să-l pună în producție. Până atunci sistemul rămâne expus.
Ideea: OVERPASS (CVE-2026-44756) e un defect în procesarea Extended Passport (EPP), structura SAP de tracing atașată cererilor. Are CVSS 10.0. Patch-ul e Security Note 3747649, din Patch Day-ul din septembrie 2026. Până îl aplici, o regulă de detecție îți spune dacă încearcă cineva să exploateze defectul.
Exemplu:
```text
cercetătorii găsesc defectul
→ îl raportează la SAP
→ Patch Day: Note 3747649
→ clientul testează patch-ul
   (regula urmărește tentativele)
→ clientul aplică patch-ul
```
Legătură: E exemplul tău pentru pre-patch protection (DOM-08).
Tablă:
- problema: scor maxim în kernel
- ideea: OVERPASS; CVSS 10
- schemă:
```text
defect raportat la SAP
↓ Patch Day, Note 3747649
clientul testează patch-ul
↓ regula urmărește tentativele
clientul aplică patch-ul
```
- punct: pre-patch protection

### 8
Problema: Un coleg te întreabă cum folosești AI în lucru. „Îl folosesc pentru cod” nu spune nici ce ai livrat, nici cum știi că e corect.
Ideea: Uneltele ca Cursor, GitHub Copilot și Claude Code scriu cod repede, dar pot greși convingător. Un răspuns bun are trei părți: unealta, ce ai livrat mai repede și ce ai verificat tu. Verificarea vine din teste, review și surse primare, nu din tonul sigur al modelului.
Exemplu:
```text
1. unealta: Cursor, Claude Code…
2. ce ai livrat mai repede
3. ce ai verificat tu
```
Legătură: Cardul o-beh-5 cere un exemplu concret cu AI în livrare.
Tablă:
- problema: cum folosești AI
- ideea: unealtă; verificare
- schemă:
```text
unealta: Cursor, Claude Code
↓ ce ai livrat mai repede
cod de verificat
↓ teste, review, surse
ce ai verificat tu
```
- punct: exemplu concret

### 9
Greu: da
Problema: Colegii și grilele spun „SAP”, „ERP”, „ABAP” și „S/4HANA”. Dacă le amesteci, spui că ABAP e o bază de date sau că S/4HANA e un limbaj.
Ideea: SAP e firma, iar produsul ei de bază e un ERP. Un ERP ține procesele de bază ale unei companii: finanțe, contabilitate, HR, logistică. ABAP e limbajul propriu SAP pentru aplicații de business. HANA e baza de date în memorie. S/4HANA e „next-generation ERP” al SAP și rulează doar pe HANA.
Exemplu:
```text
„ABAP e o bază de date.”
  → nu: e limbajul, baza e HANA
„S/4HANA e un limbaj.”
  → nu: e ERP-ul, pe HANA
```
Legătură: DOM-02 întreabă ce e SAP; explicația lui pomenește ERP, ABAP și S/4HANA.
Tablă:
- problema: ABAP sau HANA?
- ideea: ABAP limbaj; HANA bază
- schemă:
```text
SAP: firma
↓ produsul de bază
ERP: procesele companiei
↓ ABAP și HANA
limbajul, baza de date
```
- punct: S/4HANA e ERP

### 10
Greu: da
Problema: Intervievatorul întreabă: „Cum scazi MTTD fără să crească alert fatigue?” Dacă nu știi termenii, nu poți răspunde, chiar dacă știi tehnic.
Ideea: După fișă, SIEM adună și corelează evenimentele de securitate (NIST SP 800-92 spune doar „centralized logging”). IoC e un artefact observabil care sugerează un atac sau o compromitere (NIST). MITRE ATT&CK e o bază de cunoștințe cu tacticile și tehnicile atacatorilor. Fals-pozitivul e o alertă pe ceva legitim. Prea multe duc la alert fatigue: analiștii încep să le ignore. MTTD e timpul mediu până la detecție. La MTTR, R poate fi repair, recovery, respond sau resolve, deci întrebi ce înseamnă la ei.
Exemplu:
```python
from statistics import mean
# (început atac, alertă), în minute
ev = [(10, 14), (20, 21)]
mttd = mean(d - a for a, d in ev)
print(mttd)  # → 2.5
```
Legătură: DOM-04, DOM-05 și DOM-06.
Tablă:
- problema: MTTD și alert fatigue
- ideea: SIEM; MITRE ATT&CK
- schemă:
```text
prea multe fals-pozitive
↓ analiștii le ignoră
alert fatigue
↓ atacul trece neobservat
MTTD crește
```
- punct: ce înseamnă R

### 11
Greu: da
Problema: Un worker pică și coada retrimite evenimentele. Clientul primește aceeași alertă de două ori, iar SOC-ul o investighează de două ori.
Ideea: Fluxul e: ingestie de loguri, normalizare, reguli, alerte, integrare cu SIEM. Ordinea contează per sistem, deci partiționezi după `system_id`. Idempotența înseamnă că aceeași alertă trimisă de două ori are efectul uneia. O ții cu o cheie. Multi-tenant înseamnă mai mulți clienți în același sistem, deci cheia îi separă. Regulile le testezi pe loguri reale, anonimizate.
Exemplu:
```python
seen = set()
def send(tenant, system, ts):
    k = (tenant, system, ts)
    if k in seen: return False
    seen.add(k); return True
print(send("A", "P1", 5))  # → True
print(send("A", "P1", 5))  # → False
print(send("B", "P1", 5))  # → True
```
Legătură: Kata k2 (deduplicare de alerte), DOM-07 și fișa celery, punctul 3.
Tablă:
- problema: alertă dublă
- ideea: idempotență; cheie
- schemă:
```text
ingestie de loguri
↓ normalizare, reguli
alertă pentru un sistem
↓ retrimisă de coadă
cheia respinge dublura
```
- punct: partiție după system_id
