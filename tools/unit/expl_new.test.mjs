// Explicația grilei în forma nouă (spec grile-zilnice › Formatul explicației): recunoscută după `Problema`;
// „Cum o spui” = „La interviu” (aceeași cheie `intv`); explicațiile vechi merg ca înainte.
import { test } from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { pathToFileURL } from "node:url";
import { parseExpl, parseExplLists, buildExplanations, loadData, EXPL_COLS } from "../../lib.mjs";

const Q = { id: "x-01", m: "x", q: "Ce se întâmplă?", o: ["Corect", "Prima greșită", "A doua greșită", "A treia greșită"], a: 0, ctx: "Un context scurt." };
const GLOS = "### termen\nForme: termen\nDefiniție: ceva.\n";

// Un director cu src/expl/glosar.md și un fișier de explicații; întoarce erorile de la build și explicațiile.
function build(md, q = Q, extra = {}) {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), "expl-"));
  fs.mkdirSync(path.join(dir, "src", "expl"), { recursive: true });
  fs.writeFileSync(path.join(dir, "src", "expl", "glosar.md"), GLOS);
  fs.writeFileSync(path.join(dir, "src", "expl", "p1_x.md"), md);
  try { return buildExplanations(pathToFileURL(dir + "/"), { mcq: [q], qctx: {}, ...extra }); }
  finally { fs.rmSync(dir, { recursive: true, force: true }); }
}

const WRONG = "Varianta greșită B: De ce nu B.\nVarianta greșită C: De ce nu C.\nVarianta greșită D: De ce nu D.\n";
const NEW = (over = {}) => {
  const f = {
    scurt: "Pe scurt: Răspunsul într-o frază.",
    p: "Problema: Programul se oprește pe rândul care construiește setul.",
    an: "Analogie: O garderobă cu numere.\nEcusonul = câmpurile, numărul cuierului = hash-ul.",
    voc: "Cuvinte:\n- hash: un număr calculat din obiect\n- `__eq__`: metoda pentru `a == b`",
    steps: "Cum merge:\n1. Primul pas.\n2. Al doilea pas.",
    ex: "Exemplu: Varianta reparată:\n```python\nx = 1\n```",
    leg: "Legătură: La fel ca în Django.",
    intv: "Cum o spui: „O frază precisă.”",
    ver: "Verificare: Ce se întâmplă dacă…?",
    verR: "Răspuns verificare: Se întâmplă asta.",
    read: "Citește:\n- [Python docs](https://docs.python.org/3/)",
    ...over
  };
  return "### x-01\n" + Object.values(f).filter(v => v !== null).join("\n") + "\n" + (over.gr === null ? "" : WRONG);
};
const OLD = "### x-01\nPe scurt: Răspuns.\nMecanism: Cum merge.\nLa interviu: „Formularea veche.”\n" + WRONG;

test("forma nouă e recunoscută după Problema, cu listele structurate", () => {
  const { expl, errors } = build(NEW());
  assert.deepEqual(errors, []);
  const x = expl["x-01"];
  assert.equal(x.p, "Programul se oprește pe rândul care construiește setul.");
  assert.match(x.an, /^O garderobă cu numere\.\nEcusonul/);
  assert.deepEqual(x.voc, [{ t: "hash", d: "un număr calculat din obiect" }, { t: "`__eq__`", d: "metoda pentru `a == b`" }]);
  assert.deepEqual(x.steps, ["Primul pas.", "Al doilea pas."]);
  assert.match(x.ex, /^Varianta reparată:\n```python\nx = 1\n```$/);
  assert.equal(x.leg, "La fel ca în Django.");
  assert.deepEqual(x.read, [{ t: "Python docs", u: "https://docs.python.org/3/" }]);
  assert.equal(x.ver, "Ce se întâmplă dacă…?");
  assert.equal(x.verR, "Se întâmplă asta.");
  assert.deepEqual(Object.keys(x.gr).sort(), ["1", "2", "3"]);
  assert.equal(x.mec, undefined);
});

test("„Cum o spui” și „La interviu” sunt același câmp (cheia intv)", () => {
  assert.equal(build(NEW()).expl["x-01"].intv, "„O frază precisă.”");
  const alias = build(NEW({ intv: "La interviu: „O frază precisă.”" }));
  assert.deepEqual(alias.errors, []);
  assert.equal(alias.expl["x-01"].intv, "„O frază precisă.”");
  assert.equal(parseExpl("### x-01\nCum o spui: a\n", "x.md")["x-01"].intv, "a");
  assert.equal(parseExpl("### x-01\nLa interviu: a\n", "x.md")["x-01"].intv, "a");
  assert.throws(() => parseExpl("### x-01\nCum o spui: a\nLa interviu: b\n", "x.md"), /twice.*intv/);
});

test("explicația veche se citește și se construiește ca înainte", () => {
  const { expl, errors } = build(OLD);
  assert.deepEqual(errors, []);
  const x = expl["x-01"];
  assert.equal(x.p, undefined);
  assert.equal(x.mec, "Cum merge.");
  assert.equal(x.intv, "„Formularea veche.”");
  assert.equal(x.voc, undefined);
  // vechea formă cere în continuare Mecanism
  assert.match(build(OLD.replace("Mecanism: Cum merge.\n", "")).errors.join("\n"), /missing mec/);
});

test("forma nouă nu cere Mecanism, dar cere Pe scurt", () => {
  assert.match(build(NEW({ scurt: null })).errors.join("\n"), /lipsește Pe scurt/);
  assert.deepEqual(build(NEW()).errors, []);
});

test("câmpurile obligatorii lipsă dau erori clare", () => {
  const need = (over, re) => assert.match(build(NEW(over)).errors.join("\n"), re);
  need({ steps: null }, /x-01.*Cum merge/);
  need({ intv: null }, /x-01.*Cum o spui/);
  need({ ver: null, verR: null }, /x-01.*Verificare/);
  need({ ver: null }, /x-01.*Răspuns verificare fără Verificare|Verificare/);
  need({ verR: null }, /x-01.*Verificare without Răspuns verificare/);
  need({ read: null }, /x-01.*Citește/);
  assert.match(build(NEW({ gr: null }).replace(/Varianta greșită C:.*\n/, "")).errors.join("\n"), /no explanation for wrong option C/);
});

test("Context: obligatoriu pe grilă, din date, din qctx sau din explicație", () => {
  const noCtx = { ...Q, ctx: undefined };
  assert.match(build(NEW(), noCtx).errors.join("\n"), /x-01.*Context/);
  assert.deepEqual(build(NEW({ scurt: "Context: Din explicație.\nPe scurt: r." }), noCtx).errors, []);
  assert.deepEqual(build(NEW(), noCtx, { qctx: { "x-01": [2, "Din qctx."] } }).errors, []);
});

test("Citește cere linkuri https; Cuvinte cer „termen: definiție”; pașii se numerotează", () => {
  const need = (over, re) => assert.match(build(NEW(over)).errors.join("\n"), re);
  need({ read: "Citește:\n- [Doc](http://nesigur.ro)" }, /Citește.*https/);
  need({ read: "Citește:\n- doar text" }, /Citește.*necitibil/);
  need({ voc: "Cuvinte:\n- fără două puncte" }, /Cuvinte.*necitibil/);
  need({ steps: "Cum merge:\n1. unu\n3. trei" }, /Cum merge.*1, 2, 3/);
  need({ steps: "Cum merge:\ntext fără număr" }, /Cum merge.*necitibil/);
});

test("fără limite de lungime pe cuvinte; coloanele codului rămân", () => {
  const lung = "cuvânt ".repeat(400).trim();
  assert.deepEqual(build(NEW({ p: "Problema: " + lung, an: "Analogie: " + lung })).errors, []);
  const wide = "Exemplu:\n```python\n" + "x".repeat(EXPL_COLS + 1) + "\n```";
  assert.match(build(NEW({ ex: wide })).errors.join("\n"), new RegExp("x-01.*" + EXPL_COLS));
  assert.deepEqual(build(NEW({ ex: "Exemplu:\n```python\n" + "x".repeat(EXPL_COLS) + "\n```" })).errors, []);
});

test("câmpurile formei vechi nu se amestecă în forma nouă", () => {
  assert.match(build(NEW({ scop: "Scop: ceva." })).errors.join("\n"), /x-01.*Scop.*forma nouă|forma nouă.*Scop/);
  assert.match(build(NEW({ mec: "Mecanism: ceva." })).errors.join("\n"), /Mecanism/);
});

test("câmpurile formei noi într-o explicație veche (fără Problema) sunt eroare, nu text pierdut", () => {
  // un rând „Exemplu:” într-o explicație veche ar deveni câmp al formei noi, pe care forma veche nu-l afișează: textul ar dispărea
  for (const [label, line] of [["Exemplu", "Exemplu: cum arată în practică."], ["Analogie", "Analogie: ca o garderobă."], ["Cuvinte", "Cuvinte: hash"],
    ["Cum merge", "Cum merge: în doi pași."], ["Citește", "Citește: documentația."]]) {
    const { errors } = build(OLD.replace("Mecanism: Cum merge.\n", "Mecanism: Cum merge.\n" + line + "\n"));
    assert.ok(errors.some(e => e.includes("x-01") && e.includes(label) && /forma veche|fără Problema/.test(e)), label + ": " + errors.join(" | "));
  }
  // forma nouă și forma veche curată rămân fără erori
  assert.deepEqual(build(NEW()).errors, []);
  assert.deepEqual(build(OLD).errors, []);
});

test("parseExplLists: rândurile necitibile sunt raportate, nu pierdute", () => {
  const l = parseExplLists({ voc: "- a: b\nrău", steps: "1. unu\n2. doi", read: "- [t](https://x.ro)" });
  assert.deepEqual(l.voc, [{ t: "a", d: "b" }]);
  assert.deepEqual(l.steps, ["unu", "doi"]);
  assert.deepEqual(l.read, [{ t: "t", u: "https://x.ro" }]);
  assert.deepEqual(l.bad.voc, ["rău"]);
});

test("datele reale: oop-04 și aio-08 sunt în forma nouă, restul rămân vechi", () => {
  const root = new URL("../../", import.meta.url);
  const P = loadData(root);
  const { expl, errors } = buildExplanations(root, P);
  assert.deepEqual(errors, []);
  for (const id of ["oop-04", "aio-08"]) {
    const x = expl[id];
    assert.ok(x.p && x.an && x.voc.length && x.steps.length && x.read.length && x.intv && x.ver && x.verR, id);
    assert.equal(x.mec, undefined, id);
  }
  assert.equal(expl["oop-01"].p, undefined);
  assert.ok(expl["oop-01"].mec);
});
