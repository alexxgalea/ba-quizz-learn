// Poarta mecanică a livrării zilnice (spec grile-zilnice › Poarta mecanică, tichetul 05; README › Loturile › Poarta mecanică).
//   node tools/gate.mjs <AAAA-LL-ZZ | src/loturi/AAAA-LL-ZZ> [--json] [--root <dir>] [--timeout <ms>]
// Primește un lot și rulează tot ce se poate verifica fără judecată, pe fiecare item, în ordine:
//   format     fișierul se citește (antet, câmpuri, id-uri, puncte, registru)
//   rulabil    grila marcată `rulabil: python | js | ts` în antet: codul rulează (Python `-I`, JavaScript ca modul ESM, TypeScript prin tsc --strict, apoi
//              transpilat și rulat), iar ieșirea sau tipul excepției se compară cu varianta de la indexul 0
//   validare   `node validate.mjs` pe întregul proiect, cu lotul inclus; liniile care numesc itemul (fișierul sau id-ul) îi aparțin, restul sunt ale proiectului
//   indicii    indiciile de formă (`tools/cues.mjs`) pe grilele noi
//   variante   fiecare variantă greșită are explicația ei (`tools/xcheck.mjs`)
//   cod        limita de coloane la codul din explicații (`tools/fencew.mjs`)
// Raport pe item: trecut sau ARUNCAT, cu motivul într-un rând. Iese cu 1 dacă un item sau proiectul pică, cu 2 dacă lotul nu se poate citi.
// Poarta de judecată (rezolvitorul orb, sursele) nu e aici: e în skill-ul livrării.
import fs from "node:fs";
import path from "node:path";
import { spawnSync } from "node:child_process";
import { fileURLToPath, pathToFileURL } from "node:url";
import { loadData, buildExplanations, checkCues, LOTS_DIR, EXPL_COLS } from "../lib.mjs";
import { runBlock, tscBlocks } from "./desf_examples.mjs";

const REPO_DIR = fileURLToPath(new URL("../", import.meta.url));
export const STEPS = ["format", "rulabil", "validare", "indicii", "variante", "cod"];
export const GATE_TIMEOUT = 10000;
const LANGS = { python: "python", py: "python", js: "js", javascript: "js", ts: "ts", typescript: "ts" };
const DATE_RE = /^\d{4}-\d{2}-\d{2}$/;

const clean = s => String(s == null ? "" : s).replace(/`/g, "").replace(/\s+/g, " ").trim();
const cut = (s, n = 60) => { const t = clean(s); return [...t].length > n ? [...t].slice(0, n - 1).join("") + "…" : t; };
const letter = i => "ABCD"[i] || String(i);

// Varianta 0 numește excepția `type`: începe cu numele ei (întreg) și nu mai numește alta (`…Error` / `…Exception`).
export function namesException(variant, type) {
  const v = clean(variant);
  if (!type || !v.startsWith(type) || /[\w$.]/.test(v[type.length] || "")) return false;
  return !/\b\w*(Error|Exception)\b/.test(v.slice(type.length));
}

// Rezultatul unei rulări ({ output: [rând], exc: { type } | null }) față de varianta 0. Întoarce motivele (gol = trece).
export function compareRun(res, expected) {
  const want = clean(expected);
  if (res.exc) return namesException(want, res.exc.type) ? [] : ["codul se oprește cu " + res.exc.type + ", dar varianta 0 e „" + cut(want) + "”"];
  if (!res.output.length) return ["codul nu afișează nimic (folosește print / console.log) și nu se oprește cu excepție; varianta 0 e „" + cut(want) + "”"];
  const got = clean(res.output.join(" "));
  return got === want ? [] : ["codul afișează „" + cut(got) + "”, dar varianta 0 e „" + cut(want) + "”"];
}

function runCode(code, lang, expected, { timeout }) {
  const r = runBlock(code, { timeout, lang });
  if (r.error) return ["nu pot rula codul: " + r.error];
  if (r.res.syntax) return ["codul nu rulează: eroare de sintaxă, " + r.res.syntax];
  return compareRun(r.res, expected);
}

// Codul unei grile rulabile → motivele pentru care pică (gol = trece). TypeScript: tsc --strict; o eroare de compilare e „răspunsul” (varianta 0 = codul TS…),
// altfel JavaScript-ul scos de tsc se rulează ca modul ESM.
export function runGrid(code, lang, expected, { timeout = GATE_TIMEOUT } = {}) {
  if (lang !== "ts") return runCode(code, lang, expected, { timeout });
  const t = tscBlocks([code], { timeout: Math.max(timeout, 60000), emit: true });
  if (t.error) return ["nu pot rula codul: " + t.error];
  if (t.stray.length) return ["nu pot rula codul: tsc: " + t.stray[0].slice(0, 160)];
  const errs = t.got[0];
  if (errs.length) {
    const codes = [...new Set(errs.map(e => e.code))], first = errs[0];
    if (codes.length > 1) return ["codul nu compilează și tsc dă mai multe coduri (" + codes.join(", ") + "): grila nu are un răspuns unic"];
    const v = clean(expected);
    return v.startsWith(first.code) && !/[\w]/.test(v[first.code.length] || "") ? [] : ["codul nu compilează (" + first.code + ", rândul " + first.line + "), dar varianta 0 e „" + cut(v) + "”"];
  }
  const js = t.js[0];
  if (js == null) return ["nu pot rula codul: tsc n-a scos JavaScript"];
  return runCode(js, "js", expected, { timeout });
}

// Pasul „rulabil” al unui item. Întoarce { lang, reasons }: lang = null când itemul nu e marcat.
function stepRunnable(item, q, opts) {
  const mark = item.extra.rulabil;
  if (mark === undefined || mark === false) return { lang: null, reasons: [] };
  if (item.kind !== "grila") return { lang: null, reasons: ["`rulabil` se pune doar pe o grilă nouă, nu pe o " + item.kind] };
  const lang = typeof mark === "string" ? LANGS[mark.trim().toLowerCase()] : undefined;
  if (!lang) return { lang: null, reasons: ["marcarea rulabil: " + JSON.stringify(mark) + " nu e un limbaj pe care poarta îl rulează (python, js, ts)"] };
  if (!q || !String(q.code || "").trim()) return { lang, reasons: ["grila e marcată rulabil: " + lang + ", dar n-are cod (Cod:), deci nu are ce rula"] };
  return { lang, reasons: runGrid(q.code, lang, q.o[q.a], opts) };
}

// `node validate.mjs` în rădăcina dată → { ok, lines } (liniile de sub „ERRORS:”).
function runValidate(rootDir) {
  const r = spawnSync(process.execPath, [path.join(rootDir, "validate.mjs")], { cwd: rootDir, encoding: "utf8", timeout: 120000, maxBuffer: 1 << 24 });
  if (r.error) return { ok: false, lines: ["validate.mjs nu a putut rula: " + r.error.message] };
  if (r.status === 0) return { ok: true, lines: [] };
  const err = String(r.stderr || ""), at = err.indexOf("ERRORS:");
  const lines = (at >= 0 ? err.slice(at + 7) : err).split(/\r?\n/).map(l => l.trimEnd()).filter(Boolean);
  return { ok: false, lines: at >= 0 ? lines : ["validate.mjs a ieșit cu codul " + r.status + ": " + lines.slice(-3).join(" / ")] };
}

// Liniile validate care țin de un item: numesc fișierul lui sau id-ul (cuvânt întreg).
const reEsc = s => s.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
const mentions = (line, it) => line.includes(it.file) || (it.id !== undefined && new RegExp("(^|[\\s:`(])" + reEsc(it.id) + "(?=[:\\s`),.]|$)").test(line));
// Ce pașii proprii (indicii, variante, cod) spun deja: nu se repetă la „validare”.
const OWN = [/varianta corectă iese în evidență/, /no explanation for wrong option/, /rând de cod cu \d+ de caractere/];

function stepVariants(q, x) {
  if (!x) return ["nu are explicație (forma nouă) în lot"];
  return q.o.map((o, i) => i !== q.a && !String((x.gr || {})[i] || "").trim() ? "lipsește explicația variantei greșite " + letter(i) + " („" + cut(o, 40) + "”)" : null).filter(Boolean);
}
function stepCode(x, cols) {
  const out = [];
  if (!x) return out;
  for (const [k, v] of Object.entries(x)) {
    if (typeof v !== "string") continue;
    for (const m of v.matchAll(/```(\w*)\n([\s\S]*?)```/g)) for (const line of m[2].split("\n")) if ([...line].length > cols) out.push(k + ": rând de cod cu " + [...line].length + " de caractere (maxim " + cols + "): " + cut(line, 30));
  }
  return out;
}

// Rulează poarta pe lotul `date` din rădăcina `root` (cale). Întoarce raportul:
// { lot, root, ok, counts: { total, trecut, aruncat }, items: [{ kind, id, file, ok, rulabil, reasons: [{ step, text }] }], project: { ok, validate, reasons: [text] } }
// `project.reasons` = liniile validate care nu numesc niciun item; `project.validate` = validate.mjs a trecut.
export function runGate(root, date, { timeout = GATE_TIMEOUT, cols = EXPL_COLS } = {}) {
  const rootDir = path.resolve(root), rootURL = pathToFileURL(rootDir + path.sep);
  if (!fs.existsSync(path.join(rootDir, LOTS_DIR, date))) throw new Error("lotul " + date + " nu există (" + path.join(LOTS_DIR, date) + ")");
  const P = loadData(rootURL), ex = buildExplanations(rootURL, P), info = P.lotInfo;
  const QBY = new Map(P.mcq.map(q => [q.id, q]));
  const lotItems = info.items.filter(i => i.date === date);
  if (!lotItems.length) throw new Error("lotul " + date + " nu are niciun fișier .md");
  const val = runValidate(rootDir);
  const cues = checkCues(P).errors;
  const claimed = new Set();
  const items = lotItems.map(it => {
    const reasons = [], add = (step, list) => list.forEach(text => reasons.push({ step, text }));
    const r = { kind: it.kind, id: it.kind === "legare" ? "legare " + it.m : it.id !== undefined ? it.id : path.basename(it.file, ".md"), file: it.file, ok: false, rulabil: null, reasons };
    add("format", it.errors);
    const q = it.kind === "legare" ? null : QBY.get(it.id), x = it.kind === "legare" ? null : ex.expl[it.id];
    if (it.ok) {
      const run = stepRunnable(it, q, { timeout });
      r.rulabil = run.lang; add("rulabil", run.reasons);
    }
    const own = val.lines.filter(l => mentions(l, it));
    own.forEach(l => claimed.add(l));
    const text = l => l.replace(it.file + ": ", "");
    add("validare", own.filter(l => !OWN.some(re => re.test(l)) && !it.errors.includes(text(l))).map(text));
    if (it.ok && it.kind === "grila") add("indicii", cues.filter(e => e.startsWith(it.id + ": ")).map(e => e.slice(it.id.length + 2)));
    if (it.ok && it.kind !== "legare" && q) { add("variante", stepVariants(q, x)); add("cod", stepCode(x, cols)); }
    r.ok = !reasons.length;
    return r;
  });
  let rest = val.lines.filter(l => !claimed.has(l));
  if (!val.ok && !rest.length && items.every(i => i.ok)) rest = ["validate.mjs a picat, dar niciun mesaj nu numește un item", ...val.lines];
  const project = { ok: !rest.length, validate: val.ok, reasons: rest };
  const bad = items.filter(i => !i.ok).length;
  return { lot: date, root: rootDir, ok: !bad && project.ok, counts: { total: items.length, trecut: items.length - bad, aruncat: bad }, items, project };
}

// Raportul pentru om (și pentru skill): un rând pe item, motivele pe rânduri proprii sub el, apoi proiectul și rezultatul.
export function formatReport(r) {
  const out = ["Poarta mecanică, lotul " + r.lot + " (" + r.counts.total + (r.counts.total === 1 ? " item" : " itemi") + ")"];
  for (const it of r.items) {
    const tag = (it.kind || "fel necunoscut") + (it.rulabil ? ", rulabil " + it.rulabil : "");
    if (it.ok) { out.push("  trecut   " + it.id + " (" + tag + ")"); continue; }
    out.push("  ARUNCAT  " + it.id + " (" + tag + "): " + it.reasons[0].step + ": " + it.reasons[0].text);
    for (const x of it.reasons.slice(1)) out.push("           + " + x.step + ": " + x.text);
  }
  if (r.project.reasons.length) {
    out.push("  PROIECT  validare: " + r.project.reasons[0]);
    for (const l of r.project.reasons.slice(1, 10)) out.push("           + " + l);
    if (r.project.reasons.length > 10) out.push("           + (încă " + (r.project.reasons.length - 10) + ")");
  } else out.push(r.project.validate ? "  proiect  validate.mjs trecut" : "  proiect  validate.mjs a picat; erorile sunt la itemii de mai sus");
  out.push(r.ok ? "Poarta trece: " + r.counts.trecut + " din " + r.counts.total + " trecuți." : "Poarta PICĂ: " + r.counts.trecut + " trecuți, " + r.counts.aruncat + " aruncați" + (r.project.ok ? "" : ", proiectul nu validează") + ".");
  return out.join("\n");
}

// Argumentul lotului: o dată (AAAA-LL-ZZ) sau calea dosarului `src/loturi/<dată>`; rădăcina vine din `--root`, din cale sau din repo-ul scriptului.
export function resolveLot(arg, root) {
  if (DATE_RE.test(arg || "")) return { root: path.resolve(root || REPO_DIR), date: arg };
  if (!arg) throw new Error("lipsește lotul");
  const p = path.resolve(arg), loturi = path.dirname(p), date = path.basename(p);
  if (!DATE_RE.test(date) || path.basename(loturi) !== "loturi" || path.basename(path.dirname(loturi)) !== "src") throw new Error("„" + arg + "” nu e nici o dată AAAA-LL-ZZ, nici un dosar src/loturi/<dată>");
  return { root: path.resolve(root || path.dirname(path.dirname(loturi))), date };
}

function main() {
  const args = process.argv.slice(2), opt = { json: false, root: null, timeout: GATE_TIMEOUT }, pos = [];
  for (let i = 0; i < args.length; i++) {
    if (args[i] === "--json") opt.json = true;
    else if (args[i] === "--root") opt.root = args[++i];
    else if (args[i] === "--timeout") opt.timeout = +args[++i];
    else pos.push(args[i]);
  }
  const usage = "folosire: node tools/gate.mjs <AAAA-LL-ZZ | src/loturi/AAAA-LL-ZZ> [--json] [--root <dir>] [--timeout <ms>]";
  if (pos.length !== 1 || !(opt.timeout > 0)) { console.error(usage); process.exit(2); }
  let rep;
  try { const { root, date } = resolveLot(pos[0], opt.root); rep = runGate(root, date, { timeout: opt.timeout }); }
  catch (e) { console.error("poarta: " + e.message + "\n" + usage); process.exit(2); }
  console.log(opt.json ? JSON.stringify(rep, null, 2) : formatReport(rep));
  process.exit(rep.ok ? 0 : 1);
}
if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) main();
