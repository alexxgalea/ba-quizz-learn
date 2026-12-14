// Pregătește rezolvitorul orb al porții de judecată (spec grile-zilnice › Poarta de judecată, tichetul 06; skill `livrare-zilnica` › poarta-de-judecata.md):
//   node tools/orb.mjs <AAAA-LL-ZZ> [id...] [--root <dir>] [--seed <text>]
// Pentru fiecare grilă nouă a lotului dă un obiect JSON { id, prompt, cheie, ordine }: `prompt` = ce primește rezolvitorul (doar întrebarea, codul și variantele,
// amestecate și cu litere A–D, fără Context, explicație sau modul), `cheie` = litera variantei corecte (de la indexul 0), `ordine` = indexul original al fiecărei litere.
// Promptul se dă subagentului; `cheie` rămâne la cine rulează poarta. Amestecul e determinist (după id și `--seed`) și varianta corectă nu rămâne mereu prima.
import path from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";
import { loadData } from "../lib.mjs";

const LETTERS = "ABCD";

function rng(seedText) {
  let h = 2166136261;
  for (const c of String(seedText)) { h ^= c.codePointAt(0); h = Math.imul(h, 16777619); }
  let s = h >>> 0;
  return () => { s = (s + 0x6D2B79F5) >>> 0; let t = s; t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
}

// Ordinea amestecată a indexurilor 0..n-1; pentru n ≥ 2 indexul 0 nu rămâne primul.
export function shuffle(n, seedText) {
  const r = rng(seedText), idx = Array.from({ length: n }, (_, i) => i);
  for (let k = 0; k < 8; k++) {
    for (let i = n - 1; i > 0; i--) { const j = Math.floor(r() * (i + 1)); [idx[i], idx[j]] = [idx[j], idx[i]]; }
    if (n < 2 || idx[0] !== 0) break;
  }
  if (n >= 2 && idx[0] === 0) idx.push(idx.shift());
  return idx;
}

// Promptul rezolvitorului: întrebarea, codul și variantele. Nimic altceva din grilă.
export function blindPrompt(q, order) {
  const lines = ["Răspunde la această întrebare cu variante, ca un inginer care știe subiectul. Ai doar întrebarea, codul și variantele; nu ai alt context și nu citești fișiere.", "", "Întrebare: " + q.q];
  if (q.code) lines.push("", "```", q.code, "```");
  lines.push("", "Variante:", ...order.map((src, i) => LETTERS[i] + ") " + q.o[src]), "",
    "Răspunde exact în trei rânduri:",
    "Răspuns: <litera variantei corecte>",
    "A doua variantă apărabilă: <nu | litera și într-o propoziție de ce s-ar putea apăra>",
    "Asumpții: <versiunea de limbaj sau de bibliotecă pe care te-ai bazat, sau „niciuna”>");
  return lines.join("\n");
}

export function orbItems(root, date, { ids = [], seed = "" } = {}) {
  const P = loadData(pathToFileURL(path.resolve(root) + path.sep));
  const lot = (P.lots || []).find(l => l.date === date);
  if (!lot) throw new Error("lotul " + date + " nu există sau n-are nicio grilă citibilă");
  const want = ids.length ? ids : lot.grile;
  const bad = want.filter(id => !lot.grile.includes(id));
  if (bad.length) throw new Error("nu sunt grile noi ale lotului " + date + ": " + bad.join(", "));
  return want.map(id => {
    const q = P.mcq.find(x => x.id === id), order = shuffle(q.o.length, id + "|" + seed);
    return { id, prompt: blindPrompt(q, order), cheie: LETTERS[order.indexOf(q.a)], ordine: order };
  });
}

function main() {
  const args = process.argv.slice(2), ids = [];
  let root = fileURLToPath(new URL("../", import.meta.url)), seed = "", date = null;
  const usage = "folosire: node tools/orb.mjs <AAAA-LL-ZZ> [id...] [--root <dir>] [--seed <text>]";
  for (let i = 0; i < args.length; i++) {
    if (args[i] === "--root") root = args[++i] || "";
    else if (args[i] === "--seed") seed = args[++i] || "";
    else if (args[i].startsWith("--")) { console.error(usage); process.exit(2); }
    else if (!date) date = args[i]; else ids.push(args[i]);
  }
  if (!/^\d{4}-\d{2}-\d{2}$/.test(date || "") || !root) { console.error(usage); process.exit(2); }
  try { console.log(JSON.stringify(orbItems(root, date, { ids, seed }), null, 2)); }
  catch (e) { console.error("orb: " + e.message); process.exit(2); }
}
if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) main();
