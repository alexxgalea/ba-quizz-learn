// Partea mecanică a livrării zilnice (spec grile-zilnice › Skill-ul livrării zilnice, tichetul 06; README › Loturile › Alegerea modulului):
//   node tools/livrare.mjs [--json] [--root <dir>] [--data AAAA-LL-ZZ] [--teme <fișier>] [--refacut id,id] [--toate]
// Citește datele și loturile din `--root` (implicit repo-ul), alege modulul rulării, spune ce lipsește la el și cât are voie lotul să aibă:
//   alegere   refacut (itemii respinși cu motiv) → continuare (modulul lotului cel mai nou, cât nu e gata) → modul (primul negata după prioritate, apoi nevoie)
//             → tema (lista de teme a lui Alex) → nimic („Nimic de făcut”)
//   plan      legare (modulul nu e legat de puncte), rescrieri (explicațiile vechi, întâi cele de refăcut), grile noi (punctele cu cele mai puține grile, cu unghiul lipsă), id-uri noi
// „Gata” = modulul e legat de puncte, toate explicațiile lui sunt în forma nouă și fiecare punct are cel puțin 2 grile, dintre care una de nivel 2 sau 3.
// Nu scrie nimic. Ce nu e mecanic (ce grile scrii, cum le judeci) e în skill-ul `livrare-zilnica`.
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";
import { loadData, buildExplanations, nextLotIds, ptDone } from "../lib.mjs";

export const LOT_MAX = 8;       // itemi într-un lot: rescrieri + grile noi (legarea nu se numără: nu e o grilă pentru Alex)
export const NEW_MAX = 3;       // grile noi într-un lot
export const MIN_GRILE = 2;     // grile pe punct ca modulul să fie gata
export const MAX_PRIO = 3;      // fără P4 (Bonus)
const MARK_RE = /\[lot \d{4}-\d{2}-\d{2}\]/;
const clip = (s, n = 70) => { const t = String(s || "").replace(/\s+/g, " ").trim(); return [...t].length > n ? [...t].slice(0, n - 1).join("") + "…" : t; };

// Nivelul unei grile, ca în aplicație și în validare: câmpul `lvl`, apoi nivelul din `P.qctx`, apoi 2.
export const lvlOf = (P, q) => q.lvl || ((P.qctx || {})[q.id] || [])[0] || 2;
const idPrefix = id => (/^([a-z0-9_]+)-\d+$/.exec(id) || [])[1];

// Modulele din care se alege: P1–P3, cu grile și cu fișă (fără puncte nu se poate lega nimic).
export function eligible(P, m) {
  const sheet = (P.sheets || {})[m.id];
  return m.p <= MAX_PRIO && !!sheet && (sheet.points || []).length > 0 && (P.mcq || []).some(q => q.m === m.id);
}

// Starea unui modul: legat, explicații vechi, pe fiecare punct grilele lui, punctele sub prag, `gata` și `rest` (cât mai e de făcut).
export function moduleStats(P, expl, m) {
  const qs = P.mcq.filter(q => q.m === m.id);
  const npts = ((P.sheets[m.id] || {}).points || []).length;
  const linked = ptDone(P).includes(m.id);
  const old = qs.filter(q => !(expl[q.id] && expl[q.id].p !== undefined)).map(q => q.id);
  const points = Array.from({ length: npts }, (_, i) => ({ n: i + 1, text: P.sheets[m.id].points[i], grile: [], niveluri: [], cod: 0 }));
  if (linked) for (const q of qs) for (const n of q.pt || []) {
    const p = points[n - 1];
    if (!p) continue;
    p.grile.push(q.id); p.niveluri.push(lvlOf(P, q)); if (q.code) p.cod++;
  }
  // Fără legare nu se știe nimic despre puncte: toate rămân de acoperit.
  const sub = points.filter(p => !linked || p.grile.length < MIN_GRILE || !p.niveluri.some(l => l >= 2)).map(p => p.n);
  return { m: m.id, p: m.p, linked, grile: qs.length, vechi: old, puncte: points, sub, gata: linked && !old.length && !sub.length, rest: old.length + sub.length };
}

// Modulul unui id: o grilă din date sau din loturi, ori una respinsă și scoasă (id-ul rămâne în registru, prefixul îl dă modulul).
// `legare-<modul>` e itemul de legare din Telegram (lista „de refăcut”): modulul e cel din nume.
export function moduleOfId(P, id) {
  const lg = /^legare-(.+)$/.exec(id);
  if (lg) return P.modules.some(x => x.id === lg[1]) ? lg[1] : null;
  const q = P.mcq.find(x => x.id === id);
  if (q) return q.m;
  const pre = idPrefix(id);
  const q2 = pre && P.mcq.find(x => idPrefix(x.id) === pre);
  return q2 ? q2.m : null;
}

// Lista de teme a lui Alex: rânduri `- modul` sau `- modul:punct`, apoi o notă liberă. Un rând cu `[lot AAAA-LL-ZZ]` e deja servit.
// Doar temele cu fișă și puncte (modul cunoscut, cu grile, punct în fișă) rămân deschise; restul se raportează la `ignorate`.
export function parseTeme(md, P) {
  const open = [], ignorate = [];
  for (const raw of String(md || "").split(/\r?\n/)) {
    const mm = /^\s*[-*]\s+([a-z0-9_]+)(?::(\d+))?(?=\s|$)(.*)$/.exec(raw);
    if (!mm) continue;
    const [, id, n, note] = mm, line = raw.trim();
    if (MARK_RE.test(raw)) continue;
    const mod = (P.modules || []).find(x => x.id === id);
    const pts = mod && ((P.sheets || {})[id] || {}).points;
    if (!mod || !pts || !pts.length) { ignorate.push({ line, motiv: "nu există o fișă cu puncte pentru „" + id + "” (livrarea nu scrie fișe)" }); continue; }
    if (!(P.mcq || []).some(q => q.m === id)) { ignorate.push({ line, motiv: "modulul " + id + " n-are grile: prefixul id-urilor nu se poate deduce" }); continue; }
    if (n !== undefined && (+n < 1 || +n > pts.length)) { ignorate.push({ line, motiv: "punctul " + n + " nu există în fișa " + id + " (1–" + pts.length + ")" }); continue; }
    open.push({ m: id, n: n === undefined ? null : +n, note: note.replace(/^[\s—–-]+/, "").trim(), line });
  }
  return { open, ignorate };
}

// Alege modulul rulării. `refacut`: id-urile de pe lista „de refăcut” (doar cu serverul), `teme`: rezultatul lui parseTeme, `stats`: moduleStats pe fiecare modul eligibil.
export function chooseModule(P, stats, { refacut = [], teme = { open: [] } } = {}) {
  const by = Object.fromEntries(stats.map(s => [s.m, s]));
  for (const id of refacut) {
    const m = moduleOfId(P, id);
    if (m) return { fel: "refacut", modul: m, motiv: "itemul " + id + " a fost respins cu motiv: se refac întâi itemii respinși" };
  }
  const lots = P.lots || [], last = lots[lots.length - 1];
  if (last) {
    const mods = [...(last.grile || []), ...(last.rescrieri || [])].map(id => moduleOfId(P, id)).concat(last.legari || []).filter(Boolean);
    const m = mods.find(x => by[x] && !by[x].gata);
    if (m) return { fel: "continuare", modul: m, motiv: "lotul " + last.date + " a lucrat pe " + m + ", iar modulul nu e gata: un modul se termină înainte să treacă livrarea mai departe" };
  }
  const next = stats.filter(s => !s.gata).sort((a, b) => a.p - b.p || b.rest - a.rest || P.modules.findIndex(x => x.id === a.m) - P.modules.findIndex(x => x.id === b.m))[0];
  if (next) return { fel: "modul", modul: next.m, motiv: "primul modul care nu e gata, după prioritate (P" + next.p + ") și nevoie (" + next.rest + " de făcut)" };
  const t = (teme.open || [])[0];
  if (t) return { fel: "tema", modul: t.m, tema: t, motiv: "toate modulele P1–P3 sunt gata; tema din lista lui Alex: " + t.line };
  return { fel: "nimic", modul: null, motiv: "toate modulele P1–P3 sunt gata și lista de teme n-are nicio temă deschisă" };
}

// Ce are voie și ce trebuie să conțină lotul pe modulul ales.
//   deja: ce a pus rularea de azi în dosarul lotului (dacă a început) = { rescrieri, noi }
//   refacut: id-urile respinse; cele care mai există (rescrieri) merg primele, cele scoase (grile noi respinse) cer o grilă nouă
export function planFor(P, expl, alegere, { data, refacut = [], ids = true } = {}) {
  const m = alegere.modul, mod = P.modules.find(x => x.id === m), st = moduleStats(P, expl, mod);
  const today = (P.lots || []).find(l => l.date === data);
  const deja = { rescrieri: today ? (today.rescrieri || []).length : 0, noi: today ? (today.grile || []).length : 0 };
  const left = Math.max(0, LOT_MAX - deja.rescrieri - deja.noi);
  const mine = refacut.filter(id => moduleOfId(P, id) === m);
  const rescrieri = [...mine.filter(id => st.vechi.includes(id)), ...st.vechi.filter(id => !mine.includes(id))].slice(0, left);
  const refacutNoi = mine.filter(id => !/^legare-/.test(id) && !P.mcq.some(q => q.id === id)).length;
  const noiMax = Math.max(0, Math.min(NEW_MAX - deja.noi, left - rescrieri.length));
  const plan = { legare: !st.linked, deja, buget: left, rescrieri, refacutNoi, noi: [], idNoi: [], vechiRamase: Math.max(0, st.vechi.length - rescrieri.length) };
  // Ce rămâne de pus în legare: itemii modulului fără `pt` / `kp` (o legare nu poate atinge un item care are deja câmpul).
  if (!st.linked) plan.nelegate = { grile: P.mcq.filter(x => x.m === m && x.pt === undefined).length, orale: (P.oral || []).filter(x => x.m === m && x.kp === undefined).length, schelete: (P.skel || []).filter(x => x.m === m && x.pt === undefined).length };
  if (st.linked) {
    const tn = alegere.tema && alegere.tema.n;
    const rank = st.puncte.map(p => ({ ...p, lipsa: p.niveluri.some(l => l >= 2) ? 0 : 1 }))
      .sort((a, b) => (b.n === tn) - (a.n === tn) || a.grile.length - b.grile.length || b.lipsa - a.lipsa || a.n - b.n);
    plan.noi = rank.slice(0, noiMax).map(p => ({ n: p.n, text: clip(p.text, 90), grile: p.grile.length, niveluri: [...p.niveluri].sort(), cod: p.cod, concept: p.grile.length - p.cod, sugestie: angle(p) }));
    if (ids && plan.noi.length) plan.idNoi = nextLotIds(P, m, plan.noi.length);
  }
  return { modul: st, plan };
}

// Unghiul care lipsește pe un punct: cod față de concept, apoi nivelul (2 sau 3) care nu apare încă.
export function angle(p) {
  const out = [];
  if (!p.grile.length) out.push("orice unghi, începe cu nivel 2");
  else {
    if (!p.cod) out.push("cod (grilele de acum sunt de concept)");
    else if (p.cod === p.grile.length) out.push("concept (grilele de acum au toate cod)");
    const lv = new Set(p.niveluri);
    if (!lv.has(2)) out.push("nivel 2"); else if (!lv.has(3)) out.push("nivel 3");
  }
  return out.join(", ") || "alt unghi decât cele de acum";
}

// Tot raportul: starea fiecărui modul, alegerea și planul.
export function livrare(root, { data, temeMd = "", refacut = [] } = {}) {
  const rootURL = root instanceof URL ? root : pathToFileURL(path.resolve(root) + path.sep);
  const P = loadData(rootURL);
  const { expl } = buildExplanations(rootURL, P);
  const stats = P.modules.filter(m => eligible(P, m)).map(m => moduleStats(P, expl, m));
  const teme = parseTeme(temeMd, P);
  const alegere = chooseModule(P, stats, { refacut, teme });
  const out = { data, alegere, module: stats.map(s => ({ m: s.m, p: s.p, legat: s.linked, grile: s.grile, vechi: s.vechi.length, sub: s.sub.length, gata: s.gata, rest: s.rest })), teme };
  if (alegere.modul) Object.assign(out, planFor(P, expl, alegere, { data, refacut }));
  return out;
}

export function render(r, { toate = false } = {}) {
  const L = [];
  const a = r.alegere;
  if (a.fel === "nimic") { L.push("Nimic de făcut: " + a.motiv); }
  else {
    L.push("Modul: " + a.modul + " (" + a.fel + "). " + a.motiv);
    const s = r.modul, p = r.plan;
    L.push("Stare: " + (s.linked ? "legat de puncte" : "NELEGAT de puncte") + "; " + s.vechi.length + " explicații vechi din " + s.grile + " grile; " + s.sub.length + " puncte sub prag din " + s.puncte.length + (s.gata ? "; GATA" : ""));
    L.push("Azi în lot: " + p.deja.rescrieri + " rescrieri și " + p.deja.noi + " grile noi deja scrise; mai încap " + p.buget + " (cel mult " + LOT_MAX + " în total, " + NEW_MAX + " grile noi).");
    if (p.legare) L.push("1. Legare (fără `pt` / `kp`: " + p.nelegate.grile + " grile, " + p.nelegate.orale + " carduri orale, " + p.nelegate.schelete + " schelete). Scrie întâi fișierul `fel: legare`, apoi rulează din nou comanda (vede lotul din dosar și afișează punctele).");
    if (p.rescrieri.length) L.push((p.legare ? "2" : "1") + ". Rescrieri (" + p.rescrieri.length + (p.vechiRamase ? ", încă " + p.vechiRamase + " rămân pe rulările următoare" : "") + "): " + p.rescrieri.join(", "));
    if (p.refacutNoi) L.push("De refăcut: " + p.refacutNoi + " grilă/grile noi respinse (id-uri noi, motivul de pe listă).");
    if (p.noi.length) {
      L.push("Grile noi (" + p.noi.length + "), pe punctele cu cele mai puține grile:");
      p.noi.forEach((x, i) => L.push("  " + (p.idNoi[i] || "?") + "  punctul " + x.n + " (" + x.grile + " grile, niveluri " + (x.niveluri.join(",") || "-") + "; " + x.cod + " cu cod): " + x.text + " | unghi: " + x.sugestie));
    } else if (!p.legare) L.push("Grile noi: niciuna" + (p.rescrieri.length >= p.buget ? " (rescrierile umplu lotul)" : "") + ".");
  }
  if (toate) {
    L.push("", "modul         p  legat  grile  vechi  sub  gata");
    r.module.forEach(x => L.push(x.m.padEnd(13) + " " + x.p + "  " + (x.legat ? "da " : "nu ").padEnd(6) + String(x.grile).padStart(5) + String(x.vechi).padStart(7) + String(x.sub).padStart(5) + "  " + (x.gata ? "da" : "nu")));
  }
  r.teme.ignorate.forEach(t => L.push("Temă ignorată: " + t.line + " (" + t.motiv + ")"));
  return L.join("\n");
}

function main() {
  const args = process.argv.slice(2), opt = { json: false, root: null, data: null, teme: null, refacut: [], toate: false };
  const usage = "folosire: node tools/livrare.mjs [--json] [--toate] [--root <dir>] [--data AAAA-LL-ZZ] [--teme <fișier>] [--refacut id,id]";
  for (let i = 0; i < args.length; i++) {
    const a = args[i];
    if (a === "--json") opt.json = true;
    else if (a === "--toate") opt.toate = true;
    else if (a === "--root" || a === "--data" || a === "--teme" || a === "--refacut") {
      const v = args[++i];
      if (!v) { console.error(usage); process.exit(2); }
      if (a === "--refacut") opt.refacut = v.split(",").map(s => s.trim()).filter(Boolean); else opt[a.slice(2)] = v;
    } else { console.error(usage); process.exit(2); }
  }
  const root = opt.root ? path.resolve(opt.root) : fileURLToPath(new URL("../", import.meta.url));
  const d = new Date(), data = opt.data || d.getFullYear() + "-" + String(d.getMonth() + 1).padStart(2, "0") + "-" + String(d.getDate()).padStart(2, "0");
  if (!/^\d{4}-\d{2}-\d{2}$/.test(data)) { console.error("data trebuie să fie AAAA-LL-ZZ\n" + usage); process.exit(2); }
  const temeFile = opt.teme || path.join(root, ".scratch", "grile-zilnice", "teme.md");
  let temeMd = "";
  try { temeMd = fs.readFileSync(temeFile, "utf8"); } catch { if (opt.teme) { console.error("nu pot citi " + temeFile); process.exit(2); } }
  const r = livrare(root, { data, temeMd, refacut: opt.refacut });
  console.log(opt.json ? JSON.stringify(r, null, 2) : render(r, { toate: opt.toate }));
}
if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) main();
