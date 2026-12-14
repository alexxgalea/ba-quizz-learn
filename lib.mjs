// Shared by build.mjs and validate.mjs: loads the app data and parses the explanation/glossary markdown.
import fs from "node:fs";
import vm from "node:vm";
import { createRequire } from "node:module";

// Aceeași tăiere în trepte ca în lecție (src/jarvis.js, `trepte`): validarea și aplicația nu pot diferi.
const { trepte } = createRequire(import.meta.url)("./src/jarvis.js");

export const DATA_FILES = ["data_core.js", "data_tech.js", "data_diagrams.js", "data_mcq1.js", "data_mcq2.js", "data_mcq3.js", "data_mcq4.js", "data_mcq5.js", "data_mcq6.js", "data_ctx.js", "data_oral.js", "data_oral2.js", "data_fe.js", "data_katas.js", "data_skel.js", "data_patterns.js"];

// Modulele Jarvis (Live, Audio, Call, Jarvis), cele pentru „Întreabă despre asta” (Ask, GeminiText), conexiunea la server (ServerConn, LiveToken), jurnalul de încercări (Journal) și sincronizarea lui (JournalSync): declarații globale, încărcate înaintea lui app.js. Aceleași fișiere rulează și în Node, în tools/unit.
export const LIB_FILES = ["server_conn.js", "account.js", "live_token.js", "live.js", "audio.js", "call.js", "jarvis.js", "ask.js", "gemini_text.js", "journal.js", "server_ai.js", "sync.js", "delivery.js"];

// Codul de referință din katas/: secțiunile „# === kN ===” (Python) sau „// === kN ===” (JS/TS) sunt soluțiile kata
// (sursele întâi, apoi testele lor, lipite la cod), iar „=== s-… ===” sunt referințele de schelet (fără teste).
export function loadCode(root) {
  const kataCode = {}, skelCode = {};
  const files = fs.readdirSync(new URL("./katas/", root))
    .filter(f => /\.(py|mjs|ts|tsx|sql|ya?ml|dockerfile)$/i.test(f) && !/^test_/.test(f) && !/\.test\./.test(f))
    .sort((a, b) => a.localeCompare(b));
  const kataTests = fs.readdirSync(new URL("./katas/", root)).filter(f => /\.test\.(mjs|tsx)$/.test(f)).sort();
  for (const f of files.concat(kataTests)) {
    const src = fs.readFileSync(new URL("./katas/" + f, root), "utf8");
    for (const m of src.matchAll(/^(#|\/\/|--) === (k\d+|s-[a-z0-9-]+) ===\n([\s\S]*?)^\1 === end ===/gm)) {
      const code = m[3].replace(/\s+$/, "") + "\n", id = m[2];
      if (id[0] === "s") { if (skelCode[id]) throw new Error("schelet duplicat: " + id); skelCode[id] = code; }
      else kataCode[id] = kataCode[id] ? kataCode[id] + "\n// --- test ---\n" + code : code;
    }
  }
  const ordered = {};
  for (const k of Object.keys(kataCode).sort((a, b) => a.slice(1) - b.slice(1))) ordered[k] = kataCode[k];  // k1, k2, …
  return { kataCode: ordered, skelCode };
}

// Datele de bază, apoi loturile (src/loturi, vezi „loturile” mai jos). Singurul loc prin care build-ul, validarea și utilitarele văd același conținut ca aplicația.
// `lots: false` dă doar datele de bază (testele compară cu ele).
export function loadData(root, { lots = true } = {}) {
  const ctx = { window: {} };
  vm.createContext(ctx);
  for (const f of DATA_FILES) vm.runInContext(fs.readFileSync(new URL("./src/" + f, root), "utf8"), ctx, { filename: f });
  const P = ctx.window.PREP;
  withLots(root, P, lots ? undefined : { dirs: {}, registry: null });
  return P;
}

// ---- explanations ----
// Format (one block per question):
//   ### py-01
//   Context: ...            (optional, replaces the pre-question context)
//   Pe scurt: ...  Scop: ...  Mecanism: ...  Pas cu pas: ...  Aplicare: ...  Legătură: ...
//   Limită: ...  La interviu: ...  Verificare: ...  Răspuns verificare: ...
//   Forma nouă (spec grile-zilnice; recunoscută după `Problema`): Pe scurt, Problema, Analogie, Cuvinte (rânduri „- termen: definiție”),
//   Cum merge („1. pas”), Exemplu, Legătură, Cum o spui (= La interviu, aceeași cheie `intv`), Verificare + Răspuns verificare, Citește („- [Titlu](https://…)”).
//   Varianta greșită: „text exact al variantei” — explicația      (format Perplexity)
//   Varianta greșită B: explicația                                 (B/C/D = indexul din sursă)
// A field continues on the following lines (fenced code blocks included) until the next field.
export const FIELDS = {
  "Context": "ctx", "Pe scurt": "scurt", "Scop": "scop", "Mecanism": "mec", "Pas cu pas": "pas",
  "Aplicare": "apl", "Legătură": "leg", "Limită": "lim", "La interviu": "intv",
  "Verificare": "ver", "Răspuns verificare": "verR", "Varianta greșită": "gr",
  // forma nouă; „Cum o spui” e același câmp cu „La interviu” (vIntv, askCtx și testele citesc `intv`); `steps`, nu `pas`: „Pas cu pas” (diagrama formei vechi) are deja `pas`
  "Problema": "p", "Analogie": "an", "Cuvinte": "voc", "Cum merge": "steps", "Exemplu": "ex", "Cum o spui": "intv", "Citește": "read"
};
const reEsc = s => s.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
const CITE_RE = /\s*\[(?:file|web):\d+\](?:\[(?:file|web):\d+\])*/g;
const clean = s => s.replace(CITE_RE, "").replace(/\s+$/g, "").replace(/^\s+/, "");

// Parser generic de câmpuri: titluri `head` (grupa 1 = id), câmpuri „Nume: text” care continuă pe rândurile următoare (blocurile de cod incluse) până la următorul câmp.
//   fields: { "Nume": "cheie" }   head: RegExp pe rând   letters: câmpul poate avea o literă A–D („Varianta greșită B:”)
//   multi: cheile câmpurilor care se pot repeta (se adună în cur[cheie], ca { letter, raw })   init(id): obiectul unui item   norm(id): forma id-ului din titlu, cheia itemilor
export function parseFields(md, file, { fields, head, letters = false, multi = [], init, norm = id => id }) {
  const fieldRe = new RegExp("^(" + Object.keys(fields).sort((a, b) => b.length - a.length).map(reEsc).join("|") + ")" + (letters ? "(?:\\s+([A-D]))?" : "") + ":\\s*(.*)$");
  const items = {};
  let cur = null, field = null, buf = [], fence = false;
  const flush = () => {
    if (cur && field) {
      const text = clean(buf.join("\n"));
      if (multi.includes(field.key)) cur[field.key].push({ letter: field.letter, raw: text });
      else if (cur[field.key] !== undefined) throw new Error(file + ": " + cur.id + " has field twice: " + field.key);
      else cur[field.key] = text;
    }
    field = null; buf = [];
  };
  for (const line of md.split(/\r?\n/)) {
    if (!fence) {
      const h = line.match(head);
      if (h) { const id = norm(h[1]); flush(); if (items[id]) throw new Error(file + ": duplicate " + id); cur = items[id] = init(id, file); continue; }
      if (/^#{1,3}\s/.test(line)) { flush(); cur = null; continue; }
      const f = cur && line.match(fieldRe);
      if (f) { flush(); field = { key: fields[f[1]], letter: letters ? f[2] || null : null }; buf = [letters ? f[3] : f[2]]; continue; }
    }
    if (/^\s*```/.test(line)) fence = !fence;
    if (field) buf.push(line);
  }
  flush();
  return items;
}

export function parseExpl(md, file) {
  return parseFields(md, file, { fields: FIELDS, head: /^###\s+`?([a-z]+-\d+)`?\s*$/, letters: true, multi: ["gr"], init: (id, f) => ({ id, gr: [], file: f }) });
}


// Listele din câmpurile structurate (glosar și forma nouă a grilelor): rândurile care nu respectă forma merg în `bad`.
const VOC_RE = /^-\s*([^:]+?)\s*:\s*(\S.*)$/, PAS_RE = /^(\d+)\.\s+(\S.*)$/, READ_RE = /^-\s*\[([^\]]+)\]\((\S+)\)$/;
const takeLines = (lines, re, map, bad, key) => lines.map(l => { const m = l.match(re); if (!m) (bad[key] = bad[key] || []).push(l); return m ? map(m) : null; }).filter(Boolean);

const norm = s => s.replace(/[`„”"'’«»]/g, "").replace(/\s+/g, " ").trim().toLowerCase();

// Maps the wrong-variant explanations of an item onto the option indexes of its question.
export function resolveWrong(item, q) {
  const gr = {}, errs = [];
  for (const g of item.gr) {
    let idx = -1, text = g.raw;
    if (g.letter) idx = "ABCD".indexOf(g.letter);
    else {
      const m = g.raw.match(/^„([\s\S]+?)”\s*[—–-]\s*([\s\S]*)$/);
      if (!m) { errs.push("cannot read wrong-variant line: " + g.raw.slice(0, 60)); continue; }
      const key = norm(m[1]); text = m[2].trim();
      idx = q.o.findIndex(o => norm(o) === key);
      if (idx < 0) idx = q.o.findIndex(o => norm(o).startsWith(key) || key.startsWith(norm(o)));
    }
    if (idx < 0 || idx >= q.o.length) { errs.push("wrong-variant does not match any option: " + g.raw.slice(0, 70)); continue; }
    if (idx === q.a) { errs.push("wrong-variant points at the correct option: " + g.raw.slice(0, 70)); continue; }
    if (gr[idx]) { errs.push("two explanations for option " + idx); continue; }
    gr[idx] = text;
  }
  for (let i = 0; i < q.o.length; i++) if (i !== q.a && !gr[i]) errs.push("no explanation for wrong option " + "ABCD"[i] + ": " + q.o[i].slice(0, 60));
  return { gr, errs };
}

// ---- glossary ----
//   ### termen
//   Forme: termen, termenul, ...      (how the term appears in text; used to make it tappable)
//   Definiție / Scop / Exemplu / Analogie / Limită / Vezi și   (formatul de bază)
//   Pentru începători, toate opționale (pionier: CI/CD; README › Glosar):
//   Problema / Legătură / La interviu / Verifică-te + Răspuns: text
//   Cuvinte: rânduri „- termen: definiție”   Cum merge: „1. pas”, „2. pas”…   Nu confunda: rânduri „- …”
//   Citește: rânduri „- [Titlu](https://…)”
const GFIELDS = { "Forme": "forms", "Definiție": "def", "Scop": "scop", "Exemplu": "ex", "Analogie": "an", "Limită": "lim", "Vezi și": "see",
  "Problema": "p", "Cuvinte": "voc", "Cum merge": "pas", "Nu confunda": "conf", "Legătură": "leg", "La interviu": "intv", "Verifică-te": "ver", "Răspuns": "verR", "Citește": "read" };
const GFIELD_RE = new RegExp("^(" + Object.keys(GFIELDS).map(reEsc).join("|") + "):\\s*(.*)$");
const GTEXT = ["def", "scop", "ex", "an", "lim", "p", "leg", "intv", "ver", "verR"];
const GLIST = ["voc", "pas", "conf", "read"];
// Plafoane pentru memoria de lucru: cel mult 6 cuvinte de bază și 7 pași; codul încape pe telefon (36 de coloane).
export const GLOSS_LIMITS = { voc: 6, pas: 7, cols: 36 };
export const slug = s => s.toLowerCase().normalize("NFD").replace(/[̀-ͯ]/g, "").replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "");

// Termenii, cu listele structurate: voc [{ t, d }], pas [text], conf [text], read [{ t, u }].
// Rândurile care nu respectă forma listei ajung în `bad` (cheie → rânduri), raportate de checkGloss.
export function parseGloss(md) {
  const out = [];
  let cur = null, key = null, fence = false;
  for (const line of md.split(/\r?\n/)) {
    if (!fence) {
      const h = line.match(/^###\s+(.+?)\s*$/);
      if (h) {
        const t = h[1].replace(/`/g, "");
        cur = { id: slug(t), t, forms: [], see: [], raw: {} };
        for (const k of GTEXT) cur[k] = "";
        for (const k of GLIST) cur.raw[k] = [];
        out.push(cur); key = null; continue;
      }
      const f = cur && line.match(GFIELD_RE);
      if (f) {
        key = GFIELDS[f[1]];
        const v = clean(f[2]);
        if (key === "forms" || key === "see") cur[key] = v.split(",").map(s => s.trim().replace(/`/g, "")).filter(Boolean);
        else if (GLIST.includes(key)) { if (v) cur.raw[key].push(v); }
        else cur[key] = v;
        continue;
      }
    }
    if (/^\s*```/.test(line)) fence = !fence;
    if (!cur || !key || key === "forms" || key === "see" || !line.trim()) continue;
    if (GLIST.includes(key)) cur.raw[key].push(line.trim());
    else cur[key] += "\n" + line;
  }
  for (const g of out) {
    for (const k of GTEXT) g[k] = clean(g[k]);
    const bad = {}, take = (k, re, map) => takeLines(g.raw[k], re, map, bad, k);
    g.voc = take("voc", VOC_RE, m => ({ t: m[1], d: m[2] }));
    const nums = [];
    g.pas = take("pas", PAS_RE, m => { nums.push(+m[1]); return m[2]; });
    g.conf = take("conf", /^-\s+(\S.*)$/, m => m[1]);
    g.read = take("read", READ_RE, m => ({ t: m[1], u: m[2] }));
    if (nums.some((n, i) => n !== i + 1)) (bad.pasNum = true);
    delete g.raw;
    if (Object.keys(bad).length) Object.defineProperty(g, "bad", { value: bad, enumerable: false });
  }
  return out;
}

// Regulile unui termen (în afara Formelor și a Definiției, verificate în buildExplanations). Întoarce mesaje.
export function checkGloss(g) {
  const E = [], L = GLOSS_LIMITS, bad = g.bad || {};
  const label = { voc: "Cuvinte (aștept „- termen: definiție”)", pas: "Cum merge (aștept „1. pas”)", conf: "Nu confunda (aștept „- …”)", read: "Citește (aștept „- [Titlu](https://…)”)" };
  for (const k of GLIST) for (const l of bad[k] || []) E.push(label[k] + ": rând necitibil: " + l.slice(0, 50));
  if (bad.pasNum) E.push("Cum merge: pașii se numerotează 1, 2, 3… în ordine");
  if (g.voc.length > L.voc) E.push("Cuvinte: " + g.voc.length + " termeni (maxim " + L.voc + ")");
  if (g.pas.length > L.pas) E.push("Cum merge: " + g.pas.length + " pași (maxim " + L.pas + ")");
  for (const r of g.read) if (!/^https:\/\/\S+$/.test(r.u)) E.push("Citește: linkul trebuie să fie https: " + r.u.slice(0, 50));
  if (g.ver && !g.verR) E.push("Verifică-te fără Răspuns");
  if (g.verR && !g.ver) E.push("Răspuns fără Verifică-te");
  for (const k of GTEXT) {
    const t = g[k] || "";
    if ((t.match(/```/g) || []).length % 2) E.push("bloc de cod neînchis");
    for (const m of t.matchAll(/```\w*[^\n]*\n([\s\S]*?)```/g)) m[1].replace(/\s+$/, "").split("\n").forEach(l => { if ([...l].length > L.cols) E.push("rând de cod cu " + [...l].length + " de caractere (maxim " + L.cols + ")"); });
  }
  return E;
}

// Forma nouă a explicației unei grile (spec grile-zilnice): fără limite de lungime pe cuvinte, dar codul încape pe telefon.
export const EXPL_COLS = 36;
// Câmpurile text ale formei nouă, trecute în `expl` (la care se adaugă listele voc, steps, read și `gr`).
const NEW_TEXT = ["ctx", "scurt", "p", "an", "ex", "leg", "intv", "ver", "verR"];
// Câmpurile formei vechi nu se amestecă în forma nouă: nu s-ar afișa.
const OLD_ONLY = { scop: "Scop", mec: "Mecanism", pas: "Pas cu pas", apl: "Aplicare", lim: "Limită" };
// Invers: câmpurile pe care doar forma nouă le afișează. `FIELDS` e global, deci o linie „Exemplu: …” dintr-o explicație veche devine câmp
// `ex`, pe care forma veche nu-l afișează (textul ar dispărea fără urmă): într-un item fără Problema, apariția lor e eroare de validare.
const NEW_ONLY = { an: "Analogie", voc: "Cuvinte", steps: "Cum merge", ex: "Exemplu", read: "Citește" };
// Listele unui item din forma nouă: voc [{ t, d }], steps [text], read [{ t, u }]; rândurile necitibile în `bad` (cheie → rânduri), `pasNum` dacă pașii nu merg 1, 2, 3…
export function parseExplLists(it) {
  const lines = k => String(it[k] || "").split(/\r?\n/).map(l => l.trim()).filter(Boolean), bad = {}, nums = [];
  const voc = takeLines(lines("voc"), VOC_RE, m => ({ t: m[1], d: m[2] }), bad, "voc");
  const steps = takeLines(lines("steps"), PAS_RE, m => { nums.push(+m[1]); return m[2]; }, bad, "steps");
  const read = takeLines(lines("read"), READ_RE, m => ({ t: m[1], u: m[2] }), bad, "read");
  if (nums.some((n, i) => n !== i + 1)) bad.pasNum = true;
  return { voc, steps, read, bad };
}
// Regulile formei noi pentru un item (întoarce mesaje, fără prefix): câmpuri obligatorii, liste, https, coloanele codului.
function checkExplNew(it, hasCtx, L) {
  const E = [], bad = L.bad;
  for (const [k, label] of [["scurt", "Pe scurt"], ["p", "Problema"], ["intv", "Cum o spui"]]) if (!it[k]) E.push("forma nouă: lipsește " + label);
  if (!hasCtx) E.push("forma nouă: lipsește Context (nici pe grilă, nici în explicație)");
  if (!L.steps.length && !bad.steps) E.push("forma nouă: lipsește Cum merge");
  if (!it.ver) E.push("forma nouă: lipsește Verificare");
  if (!it.read || (!L.read.length && !bad.read)) E.push("forma nouă: lipsește Citește (cel puțin o sursă)");
  if (it.verR && !it.ver) E.push("Răspuns verificare fără Verificare");
  for (const [k, label] of Object.entries(OLD_ONLY)) if (it[k] !== undefined) E.push("forma nouă nu folosește " + label + " (câmp al formei vechi)");
  const labels = { voc: "Cuvinte (aștept „- termen: definiție”)", steps: "Cum merge (aștept „1. pas”)", read: "Citește (aștept „- [Titlu](https://…)”)" };
  for (const k of Object.keys(labels)) for (const l of bad[k] || []) E.push(labels[k] + ": rând necitibil: " + l.slice(0, 50));
  if (bad.pasNum) E.push("Cum merge: pașii se numerotează 1, 2, 3… în ordine");
  for (const r of L.read) if (!/^https:\/\/\S+$/.test(r.u)) E.push("Citește: linkul trebuie să fie https: " + r.u.slice(0, 50));
  for (const k of NEW_TEXT) for (const m of String(it[k] || "").matchAll(/```\w*[^\n]*\n([\s\S]*?)```/g)) m[1].replace(/\s+$/, "").split("\n").forEach(l => { if ([...l].length > EXPL_COLS) E.push("rând de cod cu " + [...l].length + " de caractere (maxim " + EXPL_COLS + ")"); });
  return E;
}

// O explicație parsată (`it`) pentru grila `q` → obiectul din `expl`; erorile merg în `errors`, prefixate cu `f`. `onlyNew`: loturile cer forma nouă (Problema).
function explOut(f, id, it, q, P, errors, onlyNew = false) {
  const isNew = it.p !== undefined;               // forma nouă = are Problema
  if (onlyNew && !isNew) { errors.push(f + ": " + id + ": loturile cer forma nouă a explicației (câmpul Problema)"); return null; }
  if (!isNew) for (const k of ["scurt", "mec"]) if (!it[k]) errors.push(f + ": " + id + " missing " + k);
  if (!isNew) for (const [k, label] of Object.entries(NEW_ONLY)) if (it[k] !== undefined) errors.push(f + ": " + id + ": „" + label + "” e câmp al formei noi, dar explicația n-are Problema (forma veche nu-l afișează: adaugă Problema sau mută textul în alt câmp)");
  if (it.ver && !it.verR) errors.push(f + ": " + id + " has Verificare without Răspuns verificare");
  const { gr, errs } = resolveWrong(it, q);
  errs.forEach(e => errors.push(f + ": " + id + ": " + e));
  const out = { file: f, gr };
  if (isNew) {
    const L = parseExplLists(it);
    checkExplNew(it, !!(it.ctx || q.ctx || ((P.qctx || {})[id] || [])[1]), L).forEach(e => errors.push(f + ": " + id + ": " + e));
    for (const k of NEW_TEXT) if (it[k]) out[k] = it[k];
    for (const k of ["voc", "steps", "read"]) if (L[k].length) out[k] = L[k];
  } else
  for (const k of ["ctx", "scurt", "scop", "mec", "pas", "apl", "leg", "lim", "intv", "ver", "verR"]) if (it[k]) out[k] = it[k];
  for (const [k, v] of Object.entries(out)) if (typeof v === "string" && ((v.match(/```/g) || []).length % 2)) errors.push(f + ": " + id + " unbalanced code fence in " + k);
  return out;
}

// Reads every explanation file, resolves wrong variants, returns { expl, gloss, errors }.
// Apoi loturile (P.lotInfo; dacă P n-a trecut prin loadData, le aplică aici): o grilă nouă își primește explicația, o rescriere o acoperă pe cea veche (aceleași reguli ca la src/expl, dar doar forma nouă).
export function buildExplanations(root, P) {
  const dir = new URL("./src/expl/", root);
  const errors = [];
  const hadLots = !!P.lotInfo, lotInfo = P.lotInfo || withLots(root, P);
  if (!hadLots) lotInfo.errors.forEach(e => errors.push(e));
  const QBY = Object.fromEntries(P.mcq.map(q => [q.id, q]));
  const expl = {};
  const files = fs.readdirSync(dir).filter(f => f.endsWith(".md") && f !== "glosar.md").sort();
  for (const f of files) {
    const items = parseExpl(fs.readFileSync(new URL(f, dir), "utf8"), f);
    for (const [id, it] of Object.entries(items)) {
      const q = QBY[id];
      if (!q) { errors.push(f + ": unknown question " + id); continue; }
      if (expl[id]) { errors.push(f + ": " + id + " already defined in " + expl[id].file); continue; }
      expl[id] = explOut(f, id, it, q, P, errors);
    }
  }
  for (const item of lotInfo.items) {
    if (!item.ok || item.kind === "legare") continue;
    const { id, file } = item, q = QBY[id];
    if (item.kind === "grila" && expl[id]) { errors.push(file + ": " + id + ": există deja o explicație (" + expl[id].file + ")"); continue; }
    const out = q && explOut(file, id, item.it, q, P, errors, true);
    if (out) expl[id] = Object.assign(out, { lot: item.date });
  }
  const gloss = parseGloss(fs.readFileSync(new URL("glosar.md", dir), "utf8"));
  const seenForm = new Map();
  for (const g of gloss) {
    if (!g.def) errors.push("glosar: " + g.t + " missing Definiție");
    if (!g.forms.length) errors.push("glosar: " + g.t + " missing Forme");
    for (const e of checkGloss(g)) errors.push("glosar: " + g.t + ": " + e);
    for (const fm of g.forms) {
      const k = fm.toLowerCase();
      if (seenForm.has(k)) errors.push("glosar: form „" + fm + "” used by both " + seenForm.get(k) + " and " + g.t);
      seenForm.set(k, g.t);
    }
  }
  const ids = new Set(gloss.map(g => g.id));
  if (ids.size !== gloss.length) errors.push("glosar: duplicate term ids");
  for (const v of Object.values(expl)) delete v.file;
  return { expl, gloss, errors };
}

// ---- desfășurări ----
// Explicația pe larg a fiecărui punct al unei fișe + harta modulului. Un fișier pe modul: src/desf/<modul>.md.
//   ### harta                       ### 1   (numărul punctului, în ordine)
//   Problema: …                     Problema: …   Ideea: …   Exemplu: …   Analogie: …
//   Grupuri:                        În C++: …   Unde nu ține: …   Legătură: …   Greu: da
//   Tablă (opțional, lecția): rânduri „- problema: cuvânt; cuvânt”, „- schemă:” + bloc ```text; vezi parseTab
//   - 1–2: ce au în comun
// Modul complet sau absent: câte o desfășurare pentru fiecare punct, plus harta.
export const DESF_FIELDS = { "Problema": "p", "Ideea": "i", "Exemplu": "ex", "Analogie": "an", "Pas cu pas": "pas", "Tablă": "tab", "În C++": "cpp", "Unde nu ține": "nu", "Legătură": "leg", "Grupuri": "g", "Greu": "hard" };
// Cuvinte (fără blocurile de cod): erori în afara [min, max] (≤ hard la punctele marcate grele), avertisment în afara benzii 60–90.
export const DESF_LIMITS = { min: 50, max: 100, hard: 180, bandMin: 60, bandMax: 90, exLines: 8, stepLines: 8, cols: 36, tabPer: 2, tabWords: 4, tabTotal: 6, schemaLines: 8, schemaSteps: 5 };
// Modulele frontend sunt teritoriu nou pentru Alex: desfășurări mai lungi, exemplu cu ✗ / ✓ alături. Pragul de jos rămâne 50, ca fișele scrise înainte să rămână valide.
export const DESF_LIMITS_FE = { min: 50, max: 160, hard: 250, bandMin: 90, bandMax: 140, exLines: 14, stepLines: 8, cols: 36, tabPer: 2, tabWords: 4, tabTotal: 6, schemaLines: 8, schemaSteps: 5 };
// Aceeași listă ca modulele cu `fe: true` din date (validate.mjs și un test unit verifică egalitatea); aplicația citește câmpul `fe`, nu lista.
export const DESF_FE_MODULES = ["js", "ts", "react", "frontend", "fedebug"];
export const desfLimits = id => (DESF_FE_MODULES.includes(id) ? DESF_LIMITS_FE : DESF_LIMITS);
// „Întreabă” taie materialul la ASK_DZ_MAX (src/app.js); sub acest prag (cu loc pentru etichete) nu se pierde nimic din coadă.
export const DESF_ASK_BUDGET = 28500;
export const DESF_LANGS = ["python", "py", "cpp", "ts", "tsx", "js", "jsx", "text"];
const DESF_TEXT = ["p", "i", "ex", "an", "cpp", "nu", "leg"];
export const DESF_LABEL = { p: "Problema", i: "Ideea", ex: "Exemplu", an: "Analogie", pas: "Pas cu pas", tab: "Tablă", cpp: "În C++", nu: "Unde nu ține", leg: "Legătură" };
const FENCE_RE = /```(\w*)[^\n]*\n([\s\S]*?)```/g;
const GROUP_RE = /^[-*]\s*(\d+)(?:\s*[–-]\s*(\d+))?\s*:\s*(\S.*)$/;

// Tabla unui punct (câmpul `Tablă`): ce scrie Alex vede pe ecran în lecție, nu paragraful. Rânduri `- cheie: cuvânt; cuvânt` (cheile = secvențele: problema, ideea, analogie, cpp, punct) și `- schemă:` urmat de un bloc ```text.
// Întoarce { tab: { problema: [..], …, schema: "text fără garduri" }, err: [mesaje] }; mesajele ajung la checkDesf, care le prefixează cu fișierul și punctul.
export const TAB_KEYS = ["problema", "ideea", "analogie", "cpp", "punct"];
export function parseTab(raw) {
  const tab = {}, err = [], seen = new Set();
  let key = null, buf = [], fence = false;
  const flush = () => {
    if (key === "schema") {
      const text = buf.join("\n"), blocks = codeBlocks(text), rest = text.replace(FENCE_RE, "").trim();
      if (blocks.length !== 1 || rest) err.push("schema se scrie într-un singur bloc ```text, fără alt text");
      else if (blocks[0].lang !== "text") err.push("schema se scrie în bloc ```text (nu „" + (blocks[0].lang || "(fără)") + "”)");
      else tab.schema = blocks[0].code;
    }
    key = null; buf = [];
  };
  for (const line of String(raw || "").split("\n")) {
    const m = !fence && line.match(/^-\s*([\p{L}]+)\s*:\s*(.*)$/u);
    if (m) {
      flush();
      const k = m[1] === "schemă" ? "schema" : m[1];
      if (k !== "schema" && !TAB_KEYS.includes(k)) { err.push("„" + m[1] + "” nu e o cheie de tablă (" + TAB_KEYS.join(", ") + ", schemă)"); continue; }
      if (seen.has(k)) { err.push("„" + k + "” apare de două ori"); continue; }
      seen.add(k);
      if (k === "schema") { key = k; if (m[2].trim()) err.push("după „schemă:” urmează blocul ```text pe rândurile următoare"); }
      else tab[k] = m[2].split(";").map(x => x.trim()).filter(Boolean);
      continue;
    }
    if (/^\s*```/.test(line)) fence = !fence;
    if (key === "schema") buf.push(line);
    else if (line.trim()) err.push("rând necitibil (aștept „- cheie: cuvânt; cuvânt”): " + line.trim().slice(0, 40));
  }
  flush();
  return { tab, err };
}

export function parseDesf(md, file) {
  let seq = 0;
  const raw = parseFields(md, file, { fields: DESF_FIELDS, head: /^###\s+(harta|\d+)\s*$/i, init: id => ({ id, seq: seq++ }), norm: id => id.toLowerCase() });
  let map = null;
  if (raw.harta) {
    const m = raw.harta, g = [], bad = [];
    for (const l of String(m.g || "").split("\n").map(x => x.trim()).filter(Boolean)) {
      const r = l.match(GROUP_RE);
      if (r) g.push({ a: +r[1], b: r[2] ? +r[2] : +r[1], t: r[3].trim() }); else bad.push(l);
    }
    map = { p: m.p, g, bad, hasG: m.g !== undefined };
  }
  const items = Object.values(raw).filter(x => x.id !== "harta").sort((a, b) => a.seq - b.seq).map(x => {
    const out = { n: +x.id };
    for (const k of Object.keys(x)) if (k !== "id" && k !== "seq" && k !== "hard") out[k] = x[k];
    if (x.hard !== undefined) out.hard = /^da$/i.test(x.hard) ? true : x.hard;
    if (x.tab !== undefined) { const t = parseTab(x.tab); out.tab = t.tab; if (t.err.length) out.tabErr = t.err; }
    return out;
  });
  return { map, items };
}

export const codeBlocks = text => [...String(text || "").matchAll(FENCE_RE)].map(m => ({ lang: m[1], code: m[2].replace(/\s+$/, "") }));
const wordCount = text => String(text || "").replace(FENCE_RE, " ").split(/\s+/).filter(Boolean).length;

// Tabla (în afara numărului de cuvinte): cuvinte cheie pentru fiecare secvență a punctului, schemă opțională.
function checkTab(it, L, at, E) {
  const T = it.tab, p = at + "în Tablă, ";
  (it.tabErr || []).forEach(m => E(p + m));
  const need = ["problema", "ideea", ...(it.cpp ? ["cpp"] : []), ...(!it.ex && it.an ? ["analogie"] : []), "punct"];
  let total = 0;
  for (const k of need) {
    const list = T[k];
    if (list === undefined) { E(p + "lipsește „" + k + "” (cuvintele cheie ale secvenței)"); continue; }
    if (!list.length) E(p + "„" + k + "” cere cel puțin 1 cuvânt cheie");
    if (list.length > L.tabPer) E(p + "„" + k + "” are " + list.length + " cuvinte cheie (maxim " + L.tabPer + ")");
    for (const w of list) { const n = w.split(/\s+/).length; if (n > L.tabWords) E(p + "„" + w + "” are " + n + " cuvinte (maxim " + L.tabWords + ")"); }
    total += list.length;
  }
  for (const k of TAB_KEYS) if (T[k] !== undefined && !need.includes(k)) E(p + "„" + k + "” nu are secvență la acest punct");
  if (total > L.tabTotal) E(p + "punctul are " + total + " cuvinte cheie (maxim " + L.tabTotal + ")");
  if (T.schema !== undefined) {
    const rows = T.schema.split("\n");
    if (!T.schema.trim()) E(p + "schema e goală");
    if (rows.length > L.schemaLines) E(p + "schema are " + rows.length + " rânduri (maxim " + L.schemaLines + ")");
    rows.forEach((l, j) => { if ([...l].length > L.cols) E(p + "schema, rândul " + (j + 1) + " are " + [...l].length + " de caractere (maxim " + L.cols + ")"); });
    // Schema se spune în trepte (lecția, .scratch/tabla-trepte): cel puțin o săgeată `↓` și cel mult `schemaSteps` trepte.
    if (!rows.some(l => /^\s*↓/.test(l))) E(p + "schema are nevoie de cel puțin o săgeată ↓ (se spune în trepte)");
    else if (trepte(T.schema).length > L.schemaSteps) E(p + "schema are " + trepte(T.schema).length + " trepte (maxim " + L.schemaSteps + ")");
    if (it.pas !== undefined) E(p + "schema nu merge cu Pas cu pas (Pas cu pas e deja schema punctului)");
  }
}

// Regulile de conținut. Întoarce { errors, warnings }, fiecare mesaj cu numele fișierului.
export function checkDesf(parsed, sheet, file) {
  const errors = [], warnings = [], L = desfLimits(String(file).split(/[\\/]/).pop().replace(/\.md$/, ""));
  const E = m => errors.push(file + ": " + m), W = m => warnings.push(file + ": " + m);
  const N = sheet.points.length, items = parsed.items;
  if (items.length !== N) E(items.length + " desfășurări pentru " + N + " puncte (câte una pentru fiecare punct)");
  items.forEach((it, idx) => { if (it.n !== idx + 1) E("desfășurarea " + it.n + " apare pe locul " + (idx + 1) + ": ordinea trebuie să fie 1, 2, 3… ca a punctelor"); });
  items.forEach(it => {
    const at = "punctul " + it.n + ": ";
    if (!it.p) E(at + "lipsește Problema");
    if (!it.i) E(at + "lipsește Ideea");
    if (!it.ex && !it.an) E(at + "cere cel puțin unul dintre Exemplu și Analogie");
    if (it.cpp && !it.nu) E(at + "În C++ cere Unde nu ține");
    if (it.nu && !it.cpp) E(at + "Unde nu ține fără În C++");
    if (it.hard !== undefined && it.hard !== true) E(at + "Greu se scrie „Greu: da”");
    let words = 0;
    for (const k of DESF_TEXT) {
      const t = it[k]; if (!t) continue;
      words += wordCount(t);
      if ((t.match(/```/g) || []).length % 2) E(at + "bloc de cod neînchis în " + DESF_LABEL[k]);
      let lines = 0;
      for (const b of codeBlocks(t)) {
        if (!DESF_LANGS.includes(b.lang)) E(at + "limbaj necunoscut în bloc de cod: „" + (b.lang || "(fără)") + "” (python, cpp, ts, tsx sau text)");
        b.code.split("\n").forEach((l, j) => { lines++; if ([...l].length > L.cols) E(at + "în " + DESF_LABEL[k] + ", rândul " + (j + 1) + " de cod are " + [...l].length + " de caractere (maxim " + L.cols + ")"); });
      }
      if (k === "ex" && lines > L.exLines) E(at + "Exemplu are " + lines + " rânduri de cod (maxim " + L.exLines + " rânduri)");
    }
    if (it.pas !== undefined) {
      // „Pas cu pas”: urmărirea în timp, în afara numărului de cuvinte; cel mult stepLines rânduri scurte.
      const rows = it.pas.split("\n").filter(l => l.trim() && !/^\s*```/.test(l));
      if (!rows.length) E(at + "Pas cu pas e gol");
      if (rows.length > L.stepLines) E(at + "Pas cu pas are " + rows.length + " rânduri (maxim " + L.stepLines + " rânduri)");
      rows.forEach((l, j) => { if ([...l].length > L.cols) E(at + "în Pas cu pas, rândul " + (j + 1) + " are " + [...l].length + " de caractere (maxim " + L.cols + ")"); });
    }
    if (it.tab !== undefined) checkTab(it, L, at, E);
    const max = it.hard === true ? L.hard : L.max;
    if (words < L.min) E(at + "prea scurt (" + words + " cuvinte, minim " + L.min + ")");
    else if (words > max) E(at + "prea lung (" + words + " cuvinte, maxim " + max + (it.hard === true ? " la un punct greu" : "") + ")");
    else if (it.hard !== true && (words < L.bandMin || words > L.bandMax)) W(at + words + " cuvinte (de regulă " + L.bandMin + "–" + L.bandMax + ")");
  });
  const m = parsed.map;
  if (!m) E("lipsește harta modulului (### harta, cu Problema și Grupuri)");
  else {
    const H = "harta: ";
    if (!m.p) E(H + "lipsește Problema");
    if (!m.hasG) E(H + "lipsește Grupuri");
    m.bad.forEach(l => E(H + "rând de grup necitibil (aștept „- 1–2: ce au în comun”): " + l.slice(0, 50)));
    const seen = new Map();
    for (const g of m.g) {
      if (g.a > g.b) { E(H + "grupul " + g.a + "–" + g.b + " are capetele inversate"); continue; }
      if (g.a < 1 || g.b > N) { E(H + "grupul " + g.a + "–" + g.b + " iese din fișă (fișa are " + N + " puncte)"); continue; }
      for (let k = g.a; k <= g.b; k++) { if (seen.has(k)) E(H + "punctul " + k + " e în două grupuri"); else seen.set(k, 1); }
    }
    for (let k = 1; k <= N; k++) if (!seen.has(k)) E(H + "punctul " + k + " nu e în niciun grup");
  }
  return { errors, warnings };
}

export function readDesfFiles(root) {
  const dir = new URL("./src/desf/", root), out = {};
  if (!fs.existsSync(dir)) return out;
  for (const f of fs.readdirSync(dir).filter(f => f.endsWith(".md")).sort()) out[f] = fs.readFileSync(new URL(f, dir), "utf8");
  return out;
}

// files: { "<modul>.md": text }. Întoarce { desf, errors, warnings }; desf[modul] = { map: { p, g: [{ a, b, t }] }, items: [{ p, i, ex?, an?, pas?, tab?, cpp?, nu?, leg?, hard? }] } indexat ca punctele fișei.
export function buildDesf(P, files) {
  const desf = {}, errors = [], warnings = [];
  for (const [f, md] of Object.entries(files)) {
    const id = f.replace(/\.md$/, "");
    if (!P.modules.some(m => m.id === id)) { errors.push(f + ": modul necunoscut " + id); continue; }
    if (!P.sheets[id] || !P.sheets[id].points) { errors.push(f + ": modulul nu are fișă"); continue; }
    let parsed;
    try { parsed = parseDesf(md, f); } catch (e) { errors.push(e.message); continue; }
    const r = checkDesf(parsed, P.sheets[id], f);
    errors.push(...r.errors); warnings.push(...r.warnings);
    const sh = P.sheets[id], size = [sh.lead, ...sh.points, ...(sh.avoid || []), parsed.map.p, ...parsed.map.g.map(g => g.t), ...parsed.items.flatMap(it => [...DESF_TEXT, "pas"].map(k => it[k] || ""))].join(" ").length;
    if (size > DESF_ASK_BUDGET) warnings.push(f + ": materialul pentru „Întreabă” are ~" + size + " de caractere (> " + DESF_ASK_BUDGET + "): urcă ASK_DZ_MAX în src/app.js sau scurtează");
    if (r.errors.length) continue;
    desf[id] = { map: { p: parsed.map.p, g: parsed.map.g }, items: parsed.items.map(({ n, ...rest }) => rest) };
  }
  return { desf, errors, warnings };
}

// ---------- legăturile item–punct (`.scratch/fundatie-concepte/`, tichetele 04–06) ----------
// Id-ul unui punct: `<modul>:<n>`, cu n de la 1, în ordinea din `P.sheets[modul].points` (punctele nu se reordonează).
// Grile și schelete: `pt: [n, …]` (punctele modulului lor; `[]` scris explicit = de niciun punct). Carduri orale: `kp: [n | null, …]`, paralel cu `k`.
// Kata-uri (ating mai multe module): `pt: ["modul:n", …]`. Întrebările deschise moștenesc `pt` de la grila lor.
// Modulele etichetate complet: acolo, un item fără câmp e eroare, nu avertisment.
export const PT_DONE = ["asyncio"];
const PT_STOP = new Set(("si sau dar din pentru care este sunt prin intre cand cum unde doar fara daca poate pot are iar tot cat cel cea cei cele lui sale ale mai dupa acest aceasta acesta apoi pana alt alta deci mult mica mare fie era acel acea").split(" "));
const ptToks = t => new Set((String(t || "").toLowerCase().normalize("NFD").replace(/[̀-ͯ]/g, "").match(/[a-z0-9_]{3,}/g) || []).filter(w => !PT_STOP.has(w)));
// Punctele cu cuvinte comune cu `text`, cele mai multe primele (aceeași potrivire ca `relRank` din app.js): [{ n (de la 1), w (cuvinte comune) }].
export function pointRank(text, points) {
  const t = ptToks(text);
  return points.map((p, i) => { let w = 0; ptToks(p).forEach(x => { if (t.has(x)) w++; }); return { n: i + 1, w }; }).filter(o => o.w > 0).sort((a, b) => b.w - a.w || a.n - b.n);
}
// Regulile și raportul de acoperire. `done`: modulele etichetate complet. Întoarce { errors, warnings, missing: { modul: câți itemi fără câmp }, report: { modul: { points, noMcq, noProd } } }
// (raportul doar pe modulele din `done`: punctele fără nicio grilă și punctele fără nicio formă de producție: card oral, schelet, kata).
export function checkPoints(P, { done = ptDone(P) } = {}) {
  const errors = [], warnings = [], missing = {}, report = {}, used = {};
  const npts = m => ((P.sheets[m] && P.sheets[m].points) || []).length;
  const okN = (m, n) => Number.isInteger(n) && n >= 1 && n <= npts(m);
  const mark = (m, n, kind) => { const u = (used[m] = used[m] || { mcq: new Set(), prod: new Set() }); u[kind].add(n); };
  const absent = (it, m) => { if (done.includes(m)) errors.push(it.id + ": fără legătură cu punctele (modulul " + m + " e etichetat complet)"); else missing[m] = (missing[m] || 0) + 1; };
  const list = (it, m, kind) => {
    if (it.pt === undefined) return absent(it, m);
    if (!Array.isArray(it.pt)) return errors.push(it.id + ": pt trebuie să fie o listă");
    for (const n of it.pt) { if (!okN(m, n)) errors.push(it.id + ": punctul " + JSON.stringify(n) + " nu există în fișa " + m + " (1–" + npts(m) + ")"); else mark(m, n, kind); }
  };
  for (const q of P.mcq || []) list(q, q.m, "mcq");
  for (const s of P.skel || []) list(s, s.m, "prod");
  for (const c of P.oral || []) {
    if (c.kp === undefined) { absent(c, c.m); continue; }
    if (!Array.isArray(c.kp) || c.kp.length !== (c.k || []).length) { errors.push(c.id + ": kp trebuie să aibă câte o valoare pentru fiecare punct cheie (" + (c.k || []).length + ")"); continue; }
    for (const n of c.kp) { if (n === null) continue; if (!okN(c.m, n)) errors.push(c.id + ": punctul " + JSON.stringify(n) + " nu există în fișa " + c.m + " (1–" + npts(c.m) + ")"); else mark(c.m, n, "prod"); }
  }
  for (const k of P.katas || []) {
    if (k.pt === undefined) { missing.katas = (missing.katas || 0) + 1; continue; }
    if (!Array.isArray(k.pt)) { errors.push(k.id + ": pt trebuie să fie o listă"); continue; }
    for (const r of k.pt) {
      const mm = /^([a-z0-9_-]+):(\d+)$/.exec(typeof r === "string" ? r : "");
      if (!mm || !P.sheets[mm[1]] || !okN(mm[1], +mm[2])) errors.push(k.id + ": referința " + JSON.stringify(r) + " nu e un punct („modul:n”)");
      else mark(mm[1], +mm[2], "prod");
    }
  }
  const miss = Object.entries(missing).filter(([, n]) => n);
  if (miss.length) warnings.push("itemi fără legătură cu punctele: " + miss.map(([m, n]) => m + " " + n).join(", "));
  for (const m of done) {
    const u = used[m] || { mcq: new Set(), prod: new Set() }, all = Array.from({ length: npts(m) }, (_, i) => i + 1);
    report[m] = { points: all.length, noMcq: all.filter(n => !u.mcq.has(n)), noProd: all.filter(n => !u.prod.has(n)) };
  }
  return { errors, warnings, missing, report };
}
// Propunerile pentru un modul (`node tools/tagpoints.mjs <modul>`): pe fiecare grilă, schelet și punct cheie al unui card oral, cele mai apropiate cel mult 3 puncte.
// Doar propuneri: agentul citește itemul și punctul și scrie el `pt` / `kp`. `has` = ce e deja în date.
export function proposeTags(P, m) {
  const pts = (P.sheets[m] && P.sheets[m].points) || [], top = t => pointRank(t, pts).slice(0, 3).map(x => x.n);
  const out = [];
  for (const q of (P.mcq || []).filter(x => x.m === m)) out.push({ kind: "mcq", id: q.id, text: q.q, prop: top([q.q, q.o && q.o[0], q.e].join(" ")), has: q.pt });
  for (const s of (P.skel || []).filter(x => x.m === m)) out.push({ kind: "skel", id: s.id, text: s.t, prop: top([s.t, s.p, ...(s.k || [])].join(" ")), has: s.pt });
  for (const c of (P.oral || []).filter(x => x.m === m)) out.push({ kind: "oral", id: c.id, text: c.q, prop: (c.k || []).map(k => top(k)[0] || null), has: c.kp });
  return out;
}

// ---------- indiciile de formă (`.scratch/grile-fara-tipar/`, tichetul 01) ----------
// Lungimea variantelor și cuvintele absolute nu trebuie să trădeze răspunsul. Pragurile stau aici, într-un singur loc.
export const CUE = { ratio: 1.15, gap: 8, rankShare: 0.35, absPp: 10 };
export const ABS_WORDS = ["mereu", "niciodată", "întotdeauna", "doar", "numai", "orice", "oricând", "toate", "toți", "niciun", "nicio", "imposibil", "garantat", "exclusiv"];
// Lungimea vizibilă a unei variante: fără backtick-uri (codul se numără, delimitatorii nu).
export const optLen = s => [...String(s || "").replace(/`/g, "")].length;
const ABS_RE = new RegExp("(?<![\\p{L}\\p{N}_])(" + ABS_WORDS.join("|") + ")(?![\\p{L}\\p{N}_])", "giu");
// Cuvintele absolute dintr-un text (cuvânt întreg, fără să conteze literele mari), în ordinea apariției, cu litere mici.
export const absWords = s => [...String(s || "").matchAll(ABS_RE)].map(m => m[1].toLowerCase());
// Măsurile unei grile: lungimile, raportul corectă / cea mai lungă greșită, `longest` / `shortest` (strict), `viol` (regula pe grilă) și cuvintele absolute pe variantă.
export function cueGrid(q) {
  const lens = q.o.map(optLen), c = lens[q.a], wr = lens.filter((_, i) => i !== q.a);
  const maxW = Math.max(...wr), minW = Math.min(...wr);
  return {
    lens, ratio: c / maxW, longest: c > maxW, shortest: c < minW,
    viol: c * 100 > Math.round(CUE.ratio * 100) * maxW && c - maxW > CUE.gap,
    abs: q.o.map(absWords)
  };
}
// Regulile și raportul; toate sunt erori, pe toate modulele (nu mai există clichet: lista de bază a fost golită și ștearsă).
// Întoarce { errors, report: { modul: { n, longest, shortest, absCorrect, absWrong, wrongTotal, viol, k } } }.
export function checkCues(P) {
  const errors = [], report = {};
  for (const m of P.modules) report[m.id] = { n: 0, longest: 0, shortest: 0, absCorrect: 0, absWrong: 0, wrongTotal: 0, viol: 0, k: 0 };
  for (const q of P.mcq || []) {
    const r = report[q.m] || (report[q.m] = { n: 0, longest: 0, shortest: 0, absCorrect: 0, absWrong: 0, wrongTotal: 0, viol: 0, k: 0 });
    const g = cueGrid(q);
    r.n++; if (g.longest) r.longest++; if (g.shortest) r.shortest++;
    g.abs.forEach((a, i) => { if (i === q.a) { if (a.length) r.absCorrect++; } else { r.wrongTotal++; if (a.length) r.absWrong++; } });
    if (g.viol) r.viol++;
    const lens = g.lens.join("/");
    if (g.viol) errors.push(q.id + ": varianta corectă iese în evidență prin lungime (" + lens + "; corectă / cea mai lungă greșită = " + g.ratio.toFixed(2) + "); regulile: > " + CUE.ratio + "× și > " + CUE.gap + " caractere (tools/cues.mjs " + q.m + ")");
  }
  for (const [m, r] of Object.entries(report)) {
    if (!r.n) continue;
    r.k = Math.ceil(0.35 * r.n);
    if (r.longest > r.k) errors.push(m + ": corecta e cea mai lungă în " + r.longest + " din " + r.n + " grile (cel mult " + r.k + ")");
    if (r.shortest > r.k) errors.push(m + ": corecta e cea mai scurtă în " + r.shortest + " din " + r.n + " grile (cel mult " + r.k + ")");
    const pc = r.n ? r.absCorrect / r.n : 0, pw = r.wrongTotal ? r.absWrong / r.wrongTotal : 0;
    if (pw * 100 > pc * 100 + CUE.absPp + 1e-9) errors.push(m + ": cuvinte absolute în " + (pw * 100).toFixed(0) + "% din variantele greșite față de " + (pc * 100).toFixed(0) + "% din cele corecte (cel mult +" + CUE.absPp + " puncte)");
  }
  return { errors, report };
}

// ---------- loturile (spec grile-zilnice › Lotul, ADR 0007, README › Loturile) ----------
// Un lot e un dosar datat, `src/loturi/<AAAA-LL-ZZ>/`, cu un fișier `.md` pe item. Trei feluri de item, spuse în antetul fișierului (`fel`):
//   grila      grilă nouă: antet `id`, `modul`, `nivel`, `puncte`; corp: `### <id>`, `Întrebare`, `Cod` (opțional), `Variante` (prima = corectă), `Context` și explicația în forma nouă
//   rescriere  o explicație nouă pentru o grilă care există: antet `id`; corp: `### <id>` și explicația în forma nouă; o acoperă pe cea veche la build
//   legare     legarea unui modul de punctele fișei: antet `modul`; corp: `### …` și listele `Grile` (`- id: 1, 3`), `Orale` (`- id: 1, -, 3`; `-` = niciun punct), `Schelete`
// Antetul e între două rânduri `---`, câte un `cheie: valoare` pe rând (valoarea e JSON dacă începe ca JSON, altfel text). Cheile necunoscute rămân în `extra`, neatinse.
// Retragerea = ștergerea dosarului. Id-urile grilelor noi se notează în `src/loturi/registru.json` ({ "<dată>": ["oop-31", …] }), care nu se șterge: un id dat nu se mai refolosește.
export const LOTS_DIR = "src/loturi";
export const LOT_REGISTRY = "registru.json";
export const LOT_FIELDS = { ...FIELDS, "Întrebare": "q", "Cod": "code", "Variante": "opts" };
export const LOT_LINK_FIELDS = { "Grile": "mcq", "Orale": "oral", "Schelete": "skel" };
const LOT_KINDS = { grila: ["id", "modul", "nivel", "puncte"], rescriere: ["id"], legare: ["modul"] };
const LOT_DATE_RE = /^\d{4}-\d{2}-\d{2}$/, LOT_ID_RE = /^([a-z]+)-(\d+)$/;
// O dată calendaristică reală: `Date.parse("2026-02-31")` o acceptă (și o mută în martie), deci verificăm prin dus-întors.
const isRealDate = d => { const t = LOT_DATE_RE.test(d) ? Date.parse(d + "T00:00:00Z") : NaN; return !isNaN(t) && new Date(t).toISOString().slice(0, 10) === d; };

export const emptyLotPatch = () => ({ lots: [], mcq: [], pt: {}, kp: {}, spt: {}, linked: [] });

// Aplică patch-ul unui lot pe P: grilele noi, `pt` / `kp` din legări, modulele legate de loturi (P.ptLinked) și lista loturilor (P.lots, în ordinea datelor: ultimul = cel mai nou;
// { date, grile: [id], rescrieri: [id], legari: [modul] }). Autonomă (fără nimic din modul), fiindcă build.mjs îi lipește textul în pagină: aplicația și Node o rulează la fel.
export function applyLotPatch(P, L) {
  (L.mcq || []).forEach(function (q) { P.mcq.push(q); });
  [["pt", "mcq"], ["kp", "oral"], ["spt", "skel"]].forEach(function (r) {
    var by = {};
    (P[r[1]] || []).forEach(function (x) { by[x.id] = x; });
    Object.keys(L[r[0]] || {}).forEach(function (id) { if (by[id]) by[id][r[0] === "spt" ? "pt" : r[0]] = L[r[0]][id]; });
  });
  P.ptLinked = (L.linked || []).slice();
  P.lots = (L.lots || []).slice();
}

// Modulele legate de puncte: lista de bază și cele legate de loturi.
export const ptDone = P => [...PT_DONE, ...((P && P.ptLinked) || [])];

// Citește dosarul de loturi: { dirs: { "<dată>": { "<fișier>.md": text } }, registry: text | null }. Dosar absent = nimic.
export function readLotFiles(root) {
  const dir = new URL("./" + LOTS_DIR + "/", root), out = { dirs: {}, registry: null };
  if (!fs.existsSync(dir)) return out;
  for (const e of fs.readdirSync(dir, { withFileTypes: true }).sort((a, b) => a.name.localeCompare(b.name))) {
    if (e.isDirectory()) {
      const d = new URL(e.name + "/", dir);
      out.dirs[e.name] = {};
      for (const f of fs.readdirSync(d).filter(f => f.endsWith(".md")).sort()) out.dirs[e.name][f] = fs.readFileSync(new URL(f, d), "utf8");
    } else if (e.name === LOT_REGISTRY) out.registry = fs.readFileSync(new URL(e.name, dir), "utf8");
  }
  return out;
}

const headVal = raw => {
  const v = raw.trim();
  if (!/^([[{"]|-?\d+(\.\d+)?$|true$|false$|null$)/.test(v)) return v;
  try { return JSON.parse(v); } catch { throw new Error("valoare invalidă în antet (aștept JSON): " + v.slice(0, 40)); }
};
// Un fișier de lot → { kind, id | m, date, name, file, files, extra, it, errors } (doar ce se poate vedea din fișier; restul îl verifică buildLots față de date).
function parseLotItem(date, name, text) {
  const file = LOTS_DIR + "/" + date + "/" + name;
  const item = { kind: null, date, name, file, files: [file], extra: {}, it: null, errors: [], ok: false };
  const bad = m => { item.errors.push(m); return item; };
  const lines = String(text).replace(/^﻿/, "").split(/\r?\n/);
  if (lines[0].trim() !== "---") return bad("lipsește antetul (primul rând al fișierului trebuie să fie ---)");
  const end = lines.findIndex((l, i) => i > 0 && l.trim() === "---");
  if (end < 0) return bad("antetul nu se închide (al doilea rând --- lipsește)");
  const head = {};
  for (const l of lines.slice(1, end)) {
    if (!l.trim()) continue;
    const m = l.match(/^([a-zăâîșț][a-zăâîșț0-9_-]*)\s*:\s*(.*)$/);
    if (!m) { item.errors.push("rând necitibil în antet (aștept „cheie: valoare”): " + l.slice(0, 50)); continue; }
    if (m[1] in head) { item.errors.push("cheia „" + m[1] + "” apare de două ori în antet"); continue; }
    try { head[m[1]] = headVal(m[2]); } catch (e) { item.errors.push(m[1] + ": " + e.message); }
  }
  const kind = head.fel;
  if (!LOT_KINDS[kind]) return bad("antetul cere `fel: grila`, `fel: rescriere` sau `fel: legare` (nu „" + String(kind) + "”)");
  item.kind = kind;
  for (const k of LOT_KINDS[kind]) if (head[k] === undefined) item.errors.push("antetul cere `" + k + "`");
  for (const [k, v] of Object.entries(head)) if (k !== "fel" && !LOT_KINDS[kind].includes(k)) item.extra[k] = v;
  if (kind === "legare") { if (head.modul !== undefined) item.m = String(head.modul); } else { if (head.id !== undefined) item.id = String(head.id); if (head.modul !== undefined) item.m = String(head.modul); }
  item.head = head;
  const body = lines.slice(end + 1).join("\n");
  let items;
  try {
    items = kind === "legare"
      ? parseFields(body, file, { fields: LOT_LINK_FIELDS, head: /^###\s+(.+?)\s*$/, init: (id, f) => ({ id, file: f }) })
      : parseFields(body, file, { fields: LOT_FIELDS, head: /^###\s+`?([a-z]+-\d+)`?\s*$/, letters: true, multi: ["gr"], init: (id, f) => ({ id, gr: [], file: f }) });
  } catch (e) { return bad(e.message.replace(file + ": ", "")); }
  const ks = Object.keys(items);
  if (ks.length !== 1) return bad(ks.length ? "un singur item pe fișier (găsite: " + ks.join(", ") + ")" : "lipsește titlul `### " + (kind === "legare" ? "legare <modul>" : "<id>") + "` în corp");
  if (kind !== "legare" && item.id !== undefined && ks[0] !== item.id) item.errors.push("titlul `### " + ks[0] + "` nu se potrivește cu `id: " + item.id + "` din antet");
  item.it = items[ks[0]];
  return item;
}

// Lista unei legări: rânduri „- id: 1, 3”. `nullable`: „-” înseamnă niciun punct (la `kp`). Întoarce { map, errs }.
function parseLinkList(raw, nullable) {
  const map = {}, errs = [];
  for (const l of String(raw || "").split(/\r?\n/).map(x => x.trim()).filter(Boolean)) {
    const m = l.match(/^-\s*([a-z][a-z0-9-]*)\s*:\s*(.*)$/);
    if (!m) { errs.push("rând necitibil (aștept „- id: 1, 3”): " + l.slice(0, 50)); continue; }
    if (m[1] in map) { errs.push(m[1] + ": apare de două ori"); continue; }
    const toks = m[2].trim() === "[]" ? [] : m[2].split(",").map(t => t.trim());
    const vals = toks.map(t => /^\d+$/.test(t) ? +t : (nullable && (t === "-" || t === "null")) ? null : undefined);
    if (vals.some(v => v === undefined)) { errs.push(m[1] + ": aștept numere de la 1" + (nullable ? " sau „-”" : "") + ", nu „" + m[2].slice(0, 30) + "”"); continue; }
    map[m[1]] = vals;
  }
  return { map, errs };
}

// Loturile din fișiere (`files` = rezultatul lui readLotFiles) verificate față de P (datele de bază). Pură: nu citește disc și nu schimbă P.
// Întoarce { items, errors, patch, ledger, lots }: `items` = toți itemii, în ordinea (dată, fișier), fiecare cu `kind`, `id` / `m`, `date`, `file`, `files` (căi față de rădăcina repo-ului), `extra` (cheile necunoscute din antet, neatinse),
// `it` (câmpurile corpului), `errors` și `ok`; `patch` = ce aplică applyLotPatch (doar itemii fără erori); `ledger` = registrul id-urilor; `lots` = lista publică (cum ajunge în P.lots).
export function buildLots(P, files) {
  const patch = emptyLotPatch(), items = [], errors = [], res = { items, errors, patch, ledger: {}, lots: patch.lots };
  const dates = Object.keys((files && files.dirs) || {}).sort(), registry = files && files.registry != null ? files.registry : null;
  if (!dates.length && registry === null) return res;
  const mcq = P.mcq || [], oral = P.oral || [], skel = P.skel || [];
  const mods = new Map((P.modules || []).map(m => [m.id, m]));
  const npts = m => ((P.sheets && P.sheets[m] && P.sheets[m].points) || []).length;
  const baseIds = new Set([...mcq, ...oral, ...skel].map(x => x.id));
  const baseQ = new Map(mcq.map(q => [q.id, q]));
  const E = (it, m) => { it.errors.push(m); };
  // registrul id-urilor date (nu se șterge odată cu un lot retras)
  const ledgerAt = new Map();   // id → data lotului în registru
  if (registry !== null) {
    const rf = LOTS_DIR + "/" + LOT_REGISTRY;
    let r = null;
    try { r = JSON.parse(registry); } catch (e) { errors.push(rf + ": JSON invalid (" + e.message + ")"); }
    if (r !== null && (typeof r !== "object" || Array.isArray(r))) { errors.push(rf + ": aștept un obiect { \"<dată>\": [\"id\", …] }"); r = null; }
    for (const [d, ids] of Object.entries(r || {})) {
      if (!isRealDate(d)) errors.push(rf + ": cheia „" + d + "” nu e o dată AAAA-LL-ZZ");
      if (!Array.isArray(ids) || ids.some(i => typeof i !== "string" || !LOT_ID_RE.test(i))) { errors.push(rf + ": " + d + ": aștept o listă de id-uri (ca „oop-31”)"); continue; }
      res.ledger[d] = ids.slice();
      for (const id of ids) {
        if (ledgerAt.has(id)) errors.push(rf + ": " + id + " e notat de două ori (la " + ledgerAt.get(id) + " și la " + d + "): un id dat nu se mai refolosește");
        else ledgerAt.set(id, d);
        if (baseIds.has(id)) errors.push(rf + ": " + id + " (" + d + ") e deja în datele de bază");
      }
    }
  }
  // fișierele
  for (const date of dates) {
    if (!isRealDate(date)) { errors.push(LOTS_DIR + "/" + date + ": numele dosarului de lot trebuie să fie o dată AAAA-LL-ZZ"); continue; }
    for (const [name, text] of Object.entries(files.dirs[date])) items.push(parseLotItem(date, name, text));
  }
  const live = kind => items.filter(i => i.kind === kind && !i.errors.length);
  const prefixes = {};
  for (const q of mcq) { const m = LOT_ID_RE.exec(q.id); if (m) (prefixes[q.m] = prefixes[q.m] || new Set()).add(m[1]); }
  const checkPts = (it, label, m, pts) => {
    if (!Array.isArray(pts) || pts.some(n => !Number.isInteger(n))) return E(it, label + ": aștept o listă de numere");
    for (const n of pts) if (n < 1 || n > npts(m)) E(it, label + ": punctul " + n + " nu există în fișa " + m + " (1–" + npts(m) + ")");
  };
  // 1. grilele noi
  const newQ = new Map();
  for (const it of live("grila")) {
    const { id, m, head, it: f } = it;
    if (!LOT_ID_RE.test(id)) E(it, "id invalid „" + id + "” (aștept prefixul modulului și un număr, ca oop-31)");
    else if (baseIds.has(id)) E(it, "id existent: " + id + " e deja o grilă, un card oral sau un schelet din datele de bază");
    else if (newQ.has(id)) E(it, "id dat de două ori în loturi: " + id + " (și în " + newQ.get(id).file + ")");
    if (!mods.has(m)) E(it, "modul necunoscut „" + m + "” (un lot nu adaugă module)");
    else {
      const pre = (LOT_ID_RE.exec(id) || [])[1];
      if (pre && prefixes[m] && !prefixes[m].has(pre)) E(it, "id " + id + ": modulul " + m + " folosește prefixul " + [...prefixes[m]].join("/") + "-");
      if (!P.sheets || !P.sheets[m]) E(it, "modulul " + m + " nu are fișă (puncte)");
      else checkPts(it, "puncte", m, head.puncte);
    }
    if (![1, 2, 3].includes(head.nivel)) E(it, "nivel: aștept 1, 2 sau 3");
    if (!f.q) E(it, "lipsește Întrebare");
    if (!f.scurt) E(it, "lipsește Pe scurt");
    if (!f.ctx) E(it, "lipsește Context");
    const opts = String(f.opts || "").split(/\r?\n/).map(l => l.trim()).filter(Boolean).map(l => l.replace(/^-\s*/, ""));
    if (opts.length < 2 || opts.length > 4) E(it, "Variante: aștept 2–4 rânduri „- text” (prima e corectă), găsite " + opts.length);
    let code;
    if (f.code !== undefined) {
      const bl = codeBlocks(f.code);
      if (bl.length !== 1 || f.code.replace(FENCE_RE, "").trim() || !bl[0].code.trim()) E(it, "Cod: aștept un singur bloc ``` cu cod");
      else code = bl[0].code;
    }
    if (ledgerAt.get(id) === undefined) E(it, "id nenotat în " + LOTS_DIR + "/" + LOT_REGISTRY + " (la " + it.date + "); notează-l acolo ca să nu fie refolosit");
    else if (ledgerAt.get(id) !== it.date) E(it, "id notat în registru la lotul " + ledgerAt.get(id) + ", nu la " + it.date);
    if (it.errors.length) continue;
    newQ.set(id, it);
    patch.mcq.push(Object.assign({ m, id, q: f.q, o: opts, a: 0, e: f.scurt, lvl: head.nivel, ctx: f.ctx, pt: head.puncte.slice(), lot: it.date }, code !== undefined ? { code } : {}));
  }
  // 2. rescrierile
  const rewrote = new Set();
  for (const it of live("rescriere")) {
    const { id } = it, nq = newQ.get(id);
    if (!baseQ.has(id) && !(nq && nq.date < it.date)) E(it, nq && nq.date === it.date ? "rescriere pentru o grilă nouă din același lot (" + id + "): scrie explicația în fișierul grilei" : "rescriere pentru un id inexistent: " + id);
    if (rewrote.has(it.date + "/" + id)) E(it, "două rescrieri pentru " + id + " în același lot");
    rewrote.add(it.date + "/" + id);
  }
  // 3. legările
  const linkedBy = new Map();
  for (const it of live("legare")) {
    const m = it.m, f = it.it;
    if (!mods.has(m)) { E(it, "modul necunoscut „" + m + "”"); continue; }
    if (!P.sheets || !P.sheets[m]) { E(it, "modulul " + m + " nu are fișă (puncte)"); continue; }
    if (PT_DONE.includes(m)) E(it, "modulul " + m + " e deja legat de puncte în datele de bază");
    if (linkedBy.has(m)) E(it, "modulul " + m + " e legat și de " + linkedBy.get(m));
    const pick = (key, label, pool, nullable) => {
      const { map, errs } = parseLinkList(f[key], nullable);
      errs.forEach(e => E(it, label + ": " + e));
      const byId = new Map(pool.map(x => [x.id, x]));
      for (const [id, vals] of Object.entries(map)) {
        const x = byId.get(id);
        if (!x) { E(it, label + ": " + id + " nu există" + (pool === mcq ? " (grilă)" : "")); continue; }
        if (x.m !== m) { E(it, label + ": " + id + " ține de modulul " + x.m + ", nu de " + m); continue; }
        if (x[key === "oral" ? "kp" : "pt"] !== undefined) E(it, label + ": " + id + " are deja " + (key === "oral" ? "kp" : "pt"));
        if (key === "oral" && vals.length !== (x.k || []).length) E(it, label + ": " + id + " are " + (x.k || []).length + " puncte cheie, nu " + vals.length);
        for (const n of vals) if (n !== null && (n < 1 || n > npts(m))) E(it, label + ": " + id + ": punctul " + n + " nu există în fișa " + m + " (1–" + npts(m) + ")");
      }
      return map;
    };
    const allQ = [...mcq, ...patch.mcq];
    const pt = pick("mcq", "Grile", allQ, false), kp = pick("oral", "Orale", oral, true), spt = pick("skel", "Schelete", skel, false);
    if (it.errors.length) continue;
    linkedBy.set(m, it.file);
    Object.assign(patch.pt, pt); Object.assign(patch.kp, kp); Object.assign(patch.spt, spt);
    patch.linked.push(m);
  }
  // rezultat: erorile pe item, lista publică a loturilor
  for (const it of items) { it.ok = !it.errors.length; it.errors.forEach(e => errors.push(it.file + ": " + e)); }
  for (const date of dates) {
    const ok = items.filter(i => i.date === date && i.ok);
    if (ok.length) patch.lots.push({ date, grile: ok.filter(i => i.kind === "grila").map(i => i.id), rescrieri: ok.filter(i => i.kind === "rescriere").map(i => i.id), legari: ok.filter(i => i.kind === "legare").map(i => i.m) });
  }
  return res;
}

// loadLots(root, P): citește dosarul și îl verifică față de P. withLots(root, P): îl și aplică pe P și îl lasă la `P.lotInfo` (nenumărabil; îl citesc buildExplanations, validate și build).
// `files`: în loc de dosar (teste).
export const loadLots = (root, P) => buildLots(P, readLotFiles(root));
export function withLots(root, P, files = readLotFiles(root)) {
  const info = buildLots(P, files);
  applyLotPatch(P, info.patch);
  Object.defineProperty(P, "lotInfo", { value: info, enumerable: false, configurable: true, writable: true });
  return info;
}

// Id-urile următoare pentru un modul (ca să nu se refolosească unul dat vreodată): după cel mai mare număr din datele de bază, din loturi și din registru. Prefixul vine de la grilele modulului.
export function nextLotIds(P, m, n = 1) {
  const pre = (P.mcq.find(q => q.m === m) || {}).id;
  if (!pre) throw new Error("modulul " + m + " n-are grile: prefixul id-urilor nu se poate deduce");
  const prefix = LOT_ID_RE.exec(pre)[1], width = LOT_ID_RE.exec(pre)[2].length;
  let max = 0;
  const seen = id => { const r = LOT_ID_RE.exec(id); if (r && r[1] === prefix) max = Math.max(max, +r[2]); };
  P.mcq.forEach(q => seen(q.id));
  Object.values((P.lotInfo && P.lotInfo.ledger) || {}).forEach(ids => ids.forEach(seen));
  return Array.from({ length: n }, (_, i) => prefix + "-" + String(max + i + 1).padStart(width, "0"));
}
