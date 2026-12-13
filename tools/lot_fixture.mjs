// Un lot de probă, în afara datelor reale (spec grile-zilnice › Lotul, tichetul 04): conținutul lui și o copie a repo-ului în care poate fi pus.
//   node tools/lot_fixture.mjs <dosar> [--lot]   copiază sursele necesare build-ului în <dosar> (fără src/loturi); cu --lot adaugă și lotul de probă
// Importat de testele de unitate (tools/unit/lots.test.mjs) și de tools/test_lot.py. Dosarul real de loturi (src/loturi) rămâne gol: lotul de probă nu se comite.
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";
import { loadData, nextLotIds } from "../lib.mjs";

export const REPO = new URL("../", import.meta.url);
export const LOT_DATE = "2026-12-14";
export const LOT_MODULE = "django";   // 4 grile, un schelet, fără carduri orale: cel mai mic modul nelegat
// Frazele pe care testele de ecran le caută.
export const MARK = { newProblem: "Pagina de administrare cere doar un da sau nu", rewriteProblem: "Lista are 100 de comenzi, iar fiecare `order.customer.name` face încă un query" };

const COPY = ["lib.mjs", "build.mjs", "validate.mjs", "package.json", "src", "katas", "tools", "export"];
const SKIP = new Set(["node_modules", "__pycache__", ".pytest_cache", "shots", "unit"]);

// Copiază în `dest` ce trebuie ca build.mjs, validate.mjs și utilitarele să ruleze acolo; fără src/loturi (lotul real, dacă ar exista, nu se copiază).
export function copyRepo(dest) {
  const from = fileURLToPath(REPO);
  const cp = (a, b) => {
    const st = fs.statSync(a);
    if (st.isDirectory()) { fs.mkdirSync(b, { recursive: true }); for (const f of fs.readdirSync(a)) if (!SKIP.has(f)) cp(path.join(a, f), path.join(b, f)); }
    else fs.copyFileSync(a, b);
  };
  for (const n of COPY) cp(path.join(from, n), path.join(dest, n));
  fs.rmSync(path.join(dest, "src", "loturi"), { recursive: true, force: true });
  return dest;
}

const ant = (o) => "---\n" + Object.entries(o).map(([k, v]) => k + ": " + (typeof v === "string" ? v : JSON.stringify(v))).join("\n") + "\n---\n";

// Conținutul lotului de probă, ca { "<cale față de rădăcină>": text }: o grilă nouă, o rescriere (dj-01), o legare (modulul întreg) și registrul.
export function sampleLot(P) {
  const [newId] = nextLotIds(P, LOT_MODULE, 1);
  const dir = "src/loturi/" + LOT_DATE + "/";
  const sheet = P.sheets[LOT_MODULE];
  const files = {};
  files[dir + newId + ".md"] = ant({ fel: "grila", id: newId, modul: LOT_MODULE, nivel: 2, puncte: [1], rulabil: "python" }) + `### ${newId}
Întrebare: Vrei doar să știi dacă există comenzi cu \`status="new"\`. Ce scrii?
Cod:
\`\`\`python
orders = Order.objects.filter(
    status="new")
\`\`\`
Variante:
- \`orders.exists()\`
- \`len(orders) > 0\`
- \`bool(list(orders))\`
- \`orders.count() == 100\`
Context: \`filter\` nu rulează nimic: întoarce un QuerySet leneș. Query-ul pleacă abia când ceri rezultatul.
Pe scurt: \`exists()\` cere bazei doar un rând, nu toate rândurile.
Varianta greșită B: \`len\` încarcă toate rândurile în memorie ca să le numere.
Varianta greșită C: \`list\` încarcă tot, ca să vadă dacă lista e goală.
Varianta greșită D: \`count\` numără rândurile și compară cu o valoare arbitrară, deci nu răspunde la întrebare.
Problema: ${MARK.newProblem}. Codul încarcă 50.000 de rânduri ca să afle asta.
Analogie: Un bibliotecar care întreabă „avem măcar o carte?” nu scoate tot raftul. Raftul = tabela, privirea = \`exists()\`.
Cuvinte:
- QuerySet: o interogare încă nerulată
- \`LIMIT 1\`: cere bazei cel mult un rând
Cum merge:
1. \`filter\` construiește QuerySet-ul, fără query.
2. \`exists()\` trimite un query cu \`LIMIT 1\`.
3. Baza întoarce un rând sau nimic.
Exemplu: Verificarea corectă într-un \`if\`:
\`\`\`python
if orders.exists():
    notify_admin()  # → un SELECT 1
\`\`\`
Legătură: Același reflex ca la \`select_related\`: ceri bazei exact cât ai nevoie.
Cum o spui: „\`exists()\` aduce un singur rând, nu tot setul.”
Verificare: Ce face \`bool(queryset)\` pe un set cu un milion de rânduri?
Răspuns verificare: Încarcă tot setul în memorie, apoi verifică dacă e gol.
Citește:
- [Django, QuerySet.exists()](https://docs.djangoproject.com/en/stable/ref/models/querysets/#exists)
`;
  files[dir + "dj-01.md"] = ant({ fel: "rescriere", id: "dj-01" }) + `### dj-01
Pe scurt: \`select_related("customer")\` aduce clientul în același query, cu JOIN.
Varianta greșită B: \`only("id")\` aduce mai puține coloane, dar \`order.customer\` rămâne un query separat.
Varianta greșită C: \`values()\` evită obiectele, nu query-urile; pierzi metodele modelului.
Varianta greșită D: Indexul grăbește fiecare query, dar numărul lor rămâne 101.
Problema: ${MARK.rewriteProblem}: 101 query-uri în total.
Cuvinte:
- N+1: un query pentru listă și încă unul pentru fiecare rând
- JOIN: baza lipește două tabele într-un singur răspuns
Cum merge:
1. \`all()\` aduce cele 100 de comenzi.
2. Fără \`select_related\`, \`order.customer\` cere clientul separat.
3. Cu \`select_related\`, clientul vine prin JOIN în primul query.
Exemplu: Varianta reparată:
\`\`\`python
qs = Order.objects.select_related(
    "customer")  # → 1 query
\`\`\`
Cum o spui: „\`select_related\` rezolvă N+1 prin JOIN pentru relațiile FK.”
Verificare: Ce folosești pentru relații many-to-many?
Răspuns verificare: \`prefetch_related\`, cu un query separat.
Citește:
- [Django, select_related](https://docs.djangoproject.com/en/stable/ref/models/querysets/#select-related)
`;
  const mcq = P.mcq.filter(q => q.m === LOT_MODULE && q.id !== newId), skel = (P.skel || []).filter(s => s.m === LOT_MODULE), oral = P.oral.filter(c => c.m === LOT_MODULE);
  const n = sheet.points.length, pt = i => (i % n) + 1;
  files[dir + "legare-" + LOT_MODULE + ".md"] = ant({ fel: "legare", modul: LOT_MODULE }) + `### legare ${LOT_MODULE}
Grile:
${mcq.map((q, i) => "- " + q.id + ": " + pt(i)).join("\n")}
` + (oral.length ? "Orale:\n" + oral.map(c => "- " + c.id + ": " + c.k.map((_, i) => (i % 2 ? "-" : pt(i))).join(", ")).join("\n") + "\n" : "") + (skel.length ? "Schelete:\n" + skel.map((s, i) => "- " + s.id + ": " + pt(i) + ", " + pt(i + 2)).join("\n") + "\n" : "");
  files["src/loturi/registru.json"] = JSON.stringify({ [LOT_DATE]: [newId] }, null, 2) + "\n";
  return files;
}

// Scrie fișierele lotului sub `dest`.
export function writeFiles(dest, files) {
  for (const [rel, text] of Object.entries(files)) { const f = path.join(dest, rel); fs.mkdirSync(path.dirname(f), { recursive: true }); fs.writeFileSync(f, text); }
}

if (process.argv[1] && pathToFileURL(process.argv[1]).href === import.meta.url) {
  const dest = process.argv[2];
  if (!dest) { console.error("folosire: node tools/lot_fixture.mjs <dosar> [--lot]"); process.exit(1); }
  copyRepo(path.resolve(dest));
  if (process.argv.includes("--lot")) writeFiles(path.resolve(dest), sampleLot(loadData(REPO)));
  console.log("gata:", path.resolve(dest));
}
