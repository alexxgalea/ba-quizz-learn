// Poarta mecanică (spec grile-zilnice › Poarta mecanică, tichetul 05): ce raportează `tools/gate.mjs` pe loturi false.
// Fiecare test pune un lot într-o copie a repo-ului (aceeași pentru toate: tools/lot_fixture.mjs › copyRepo) și citește raportul pe item; câteva rulează comanda ca proces.
// Precedent: tools/unit/desf_examples.test.mjs (verificatorul exemplelor din desfășurări).
import test, { before, after } from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { spawnSync } from "node:child_process";
import { fileURLToPath } from "node:url";
import { loadData, nextLotIds } from "../../lib.mjs";
import { REPO, copyRepo, sampleLot, writeFiles } from "../lot_fixture.mjs";
import { runGate, formatReport, resolveLot, namesException } from "../gate.mjs";

const DATE = "2026-12-14", DIR = "src/loturi";
const GATE = fileURLToPath(new URL("../gate.mjs", import.meta.url));
let root, ids;

before(() => {
  root = copyRepo(fs.mkdtempSync(path.join(os.tmpdir(), "gate-")));
  ids = nextLotIds(loadData(REPO), "django", 8);
});
after(() => { if (root) fs.rmSync(root, { recursive: true, force: true }); });

const ant = o => "---\n" + Object.entries(o).filter(([, v]) => v !== undefined).map(([k, v]) => k + ": " + (typeof v === "string" ? v : JSON.stringify(v))).join("\n") + "\n---\n";

// Un fișier de grilă nouă (modulul django, explicația completă). `variants`: corecta prima; `wrong`: explicațiile B, C, D (null = lipsește); `ex`: câmpul Exemplu.
function grila(id, { rulabil, lang = "python", code, variants = ["`[1, 2, 3]`", "`[1, 2]`", "`[3]`", "`[1, 2, 3, 3]`"], wrong = ["B", "C", "D"], ex = "", head = {} } = {}) {
  const w = wrong.map((t, i) => t === null ? "" : "Varianta greșită " + "BCD"[i] + ": " + (t === "B" || t === "C" || t === "D" ? "Nu e " + t + ", pentru că nu așa merge." : t) + "\n").join("");
  return ant({ fel: "grila", id, modul: "django", nivel: 2, puncte: [1], rulabil, ...head }) + `### ${id}
Întrebare: Ce afișează codul?
` + (code === undefined ? "" : "Cod:\n```" + lang + "\n" + code + "\n```\n") + `Variante:
${variants.map(v => "- " + v).join("\n")}
Context: Un context scurt, pus de lot.
Pe scurt: Răspunsul într-o frază.
${w}Problema: Un cod scurt care pare să facă altceva decât face.
Cuvinte:
- alias: două nume pentru același obiect
Cum merge:
1. Prima linie construiește obiectul.
2. A doua linie îl numește a doua oară.
${ex}Cum o spui: „Două nume, același obiect.”
Verificare: Ce se întâmplă dacă copiezi lista?
Răspuns verificare: Obiectul nou nu mai e legat de cel vechi.
Citește:
- [Python, datele](https://docs.python.org/3/reference/datamodel.html)
`;
}
const PY_OK = "x = [1, 2]\ny = x\ny.append(3)\nprint(x)";

// Pune lotul (fișiere { "<nume>.md": text }) în copie; registrul notează id-urile grilelor noi. Întoarce raportul porții.
function gate(files, { registry, opts } = {}) {
  fs.rmSync(path.join(root, DIR), { recursive: true, force: true });
  const f = {};
  for (const [n, t] of Object.entries(files)) f[DIR + "/" + DATE + "/" + n] = t;
  f[DIR + "/registru.json"] = JSON.stringify({ [DATE]: registry || Object.keys(files).map(n => n.replace(/\.md$/, "")).filter(n => /^dj-\d+$/.test(n) && n !== "dj-01") });
  writeFiles(root, f);
  return runGate(root, DATE, opts);
}
const item = (r, id) => r.items.find(i => i.id === id);
const why = it => it.reasons.map(x => x.step + ": " + x.text).join("\n");
const passes = (r, id) => assert.ok(item(r, id).ok, "ar trebui să treacă, dar: " + why(item(r, id)) + "\nproiect: " + r.project.reasons.join("\n"));
const fails = (r, id, step, re) => {
  const it = item(r, id);
  assert.ok(!it.ok, id + " ar trebui să pice");
  assert.ok(it.reasons.some(x => x.step === step && re.test(x.text)), "aștept " + step + " ~ " + re + ", am:\n" + why(it));
  assert.equal(r.ok, false);
};

test("o grilă rulabilă corectă trece (Python: ce afișează print)", () => {
  const r = gate({ [ids[0] + ".md"]: grila(ids[0], { rulabil: "python", code: PY_OK }) });
  passes(r, ids[0]);
  assert.equal(item(r, ids[0]).rulabil, "python");
  assert.deepEqual(r.project, { ok: true, validate: true, reasons: [] });
  assert.equal(r.ok, true);
  assert.deepEqual(r.counts, { total: 1, trecut: 1, aruncat: 0 });
});

test("o grilă rulabilă cu ieșirea greșită pică, cu ce afișează codul și ce spune varianta 0", () => {
  const r = gate({ [ids[0] + ".md"]: grila(ids[0], { rulabil: "python", code: PY_OK.replace("y.append(3)", "y = y + [3]") }) });
  fails(r, ids[0], "rulabil", /afișează „\[1, 2\]”, dar varianta 0 e „\[1, 2, 3\]”/);
  assert.equal(item(r, ids[0]).reasons.length, 1, "doar rulabil pică: restul pașilor trec");
});

test("o excepție așteptată trece; altă excepție sau lipsa ei pică", () => {
  const ve = ["`ValueError`", "`AttributeError`", "`KeyError`", "`IndexError`"];
  const bad = 'n = int("abc")\nprint(n)';
  const ok = gate({ [ids[0] + ".md"]: grila(ids[0], { rulabil: "python", code: bad, variants: ve }) });
  passes(ok, ids[0]);
  const other = gate({ [ids[0] + ".md"]: grila(ids[0], { rulabil: "python", code: 'd = {}\nprint(d["a"])', variants: ve }) });
  fails(other, ids[0], "rulabil", /codul se oprește cu KeyError, dar varianta 0 e „ValueError”/);
  const none = gate({ [ids[0] + ".md"]: grila(ids[0], { rulabil: "python", code: "print(int('7'))", variants: ve }) });
  fails(none, ids[0], "rulabil", /codul afișează „7”, dar varianta 0 e „ValueError”/);
});

test("varianta 0 numește excepția: tipul întreg, cu text după el, fără a numi alt tip", () => {
  assert.ok(namesException("`ValueError`", "ValueError"));
  assert.ok(namesException("`ValueError`: valoare invalidă", "ValueError"));
  assert.ok(!namesException("`ValueErrors`", "ValueError"));
  assert.ok(!namesException("`TypeError` sau `ValueError`", "TypeError"));
  assert.ok(!namesException("`KeyError`", "ValueError"));
});

test("JavaScript rulează ca modul ESM: ieșirea din console.log și tipul excepției", () => {
  const out = ["`object`", "`null`", "`undefined`", "`number`"];
  passes(gate({ [ids[0] + ".md"]: grila(ids[0], { rulabil: "js", lang: "js", code: "console.log(typeof null);", variants: out }) }), ids[0]);
  const bad = gate({ [ids[0] + ".md"]: grila(ids[0], { rulabil: "js", lang: "js", code: "console.log(typeof undefined);", variants: out }) });
  fails(bad, ids[0], "rulabil", /codul afișează „undefined”, dar varianta 0 e „object”/);
  const esm = gate({ [ids[0] + ".md"]: grila(ids[0], { rulabil: "js", lang: "js", code: "const v = await Promise.resolve(3);\nconsole.log(v);", variants: ["`3`", "`undefined`", "`Promise`", "`NaN`"] }) });
  passes(esm, ids[0]);
  const exc = ["`TypeError`", "`ReferenceError`", "`RangeError`", "`SyntaxError`"];
  passes(gate({ [ids[0] + ".md"]: grila(ids[0], { rulabil: "js", lang: "js", code: "const o = null;\nconsole.log(o.x);", variants: exc }) }), ids[0]);
});

test("TypeScript strict: eroarea de compilare e răspunsul; codul curat se rulează", () => {
  const codes = ["`TS2322`", "`TS2345`", "`TS2304`", "`TS2551`"];
  passes(gate({ [ids[0] + ".md"]: grila(ids[0], { rulabil: "ts", lang: "ts", code: 'const n: number = "x";\nconsole.log(n);', variants: codes }) }), ids[0]);
  const wrong = gate({ [ids[0] + ".md"]: grila(ids[0], { rulabil: "ts", lang: "ts", code: "const n: number = undefined_name;", variants: codes }) });
  fails(wrong, ids[0], "rulabil", /codul nu compilează \(TS2304, rândul 1\), dar varianta 0 e „TS2322”/);
  const run = gate({ [ids[0] + ".md"]: grila(ids[0], { rulabil: "ts", lang: "ts", code: "const xs: number[] = [3, 1, 2];\nconsole.log(xs.sort().join(\"\"));", variants: ["`123`", "`321`", "`312`", "`132`"] }) });
  passes(run, ids[0]);
  const loose = gate({ [ids[0] + ".md"]: grila(ids[0], { rulabil: "ts", lang: "ts", code: "function f(x) { return x; }\nconsole.log(f(1));", variants: ["`1`", "`2`", "`3`", "`4`"] }) });
  fails(loose, ids[0], "rulabil", /codul nu compilează \(TS7006/);
});

test("o grilă rulabilă pe care runner-ul nu o poate rula pică: limbaj necunoscut, fără cod, sintaxă, timeout, marcare pe altceva decât o grilă", () => {
  const f = (o) => gate({ [ids[0] + ".md"]: grila(ids[0], o) });
  fails(f({ rulabil: "ruby", code: "puts 1" }), ids[0], "rulabil", /nu e un limbaj pe care poarta îl rulează/);
  fails(f({ rulabil: true, code: "print(1)" }), ids[0], "rulabil", /nu e un limbaj pe care poarta îl rulează/);
  fails(f({ rulabil: "python" }), ids[0], "rulabil", /n-are cod/);
  fails(f({ rulabil: "python", code: "print(" }), ids[0], "rulabil", /codul nu rulează: eroare de sintaxă/);
  fails(gate({ [ids[0] + ".md"]: grila(ids[0], { rulabil: "python", code: "while True:\n    pass" }) }, { opts: { timeout: 1500 } }), ids[0], "rulabil", /depășit timpul/);
  const rew = sampleLot(loadData(REPO))[DIR + "/" + DATE + "/dj-01.md"].replace("fel: rescriere", "fel: rescriere\nrulabil: python");
  fails(gate({ "dj-01.md": rew }), "dj-01", "rulabil", /doar pe o grilă nouă/);
});

test("o grilă fără marcare nu se rulează și trece; `rulabil: false` e la fel", () => {
  const r = gate({ [ids[0] + ".md"]: grila(ids[0], { code: "print('nu se rulează')" }), [ids[1] + ".md"]: grila(ids[1], { rulabil: false, code: "boom(" }) });
  passes(r, ids[0]); passes(r, ids[1]);
  assert.equal(item(r, ids[0]).rulabil, null);
});

test("un indiciu de formă pică: varianta corectă iese în evidență prin lungime", () => {
  const long = "`" + "x".repeat(34) + "`";
  const r = gate({ [ids[0] + ".md"]: grila(ids[0], { variants: [long, "`a`", "`b`", "`c`"] }) });
  fails(r, ids[0], "indicii", /varianta corectă iese în evidență prin lungime/);
  assert.ok(!item(r, ids[0]).reasons.some(x => x.step === "validare" && /iese în evidență/.test(x.text)), "nu se repetă la validare");
});

test("o variantă greșită fără explicația ei pică, cu litera variantei", () => {
  const r = gate({ [ids[0] + ".md"]: grila(ids[0], { wrong: ["B", null, "D"] }) });
  fails(r, ids[0], "variante", /lipsește explicația variantei greșite C \(„\[3\]”\)/);
  assert.ok(!item(r, ids[0]).reasons.some(x => x.step === "validare" && /no explanation/.test(x.text)));
});

test("un rând de cod prea lung în explicație pică", () => {
  const ex = "Exemplu: Un rând prea lat:\n```python\n" + "x = " + "1 + ".repeat(12) + "1\n```\n";
  const r = gate({ [ids[0] + ".md"]: grila(ids[0], { ex }) });
  fails(r, ids[0], "cod", /rând de cod cu \d+ de caractere \(maxim 36\)/);
});

test("raportul are un rând pe item, trecut sau ARUNCAT, cu motivul; proiectul pe rândul lui", () => {
  const r = gate({
    [ids[0] + ".md"]: grila(ids[0], { rulabil: "python", code: PY_OK }),
    [ids[1] + ".md"]: grila(ids[1], { rulabil: "python", code: PY_OK.replace("print(x)", "print(y[0])") })
  });
  const txt = formatReport(r).split("\n");
  assert.match(txt[0], /^Poarta mecanică, lotul 2026-12-14 \(2 itemi\)$/);
  assert.ok(txt.includes("  trecut   " + ids[0] + " (grila, rulabil python)"), txt.join("\n"));
  assert.ok(txt.some(l => l.startsWith("  ARUNCAT  " + ids[1] + " (grila, rulabil python): rulabil: codul afișează „1”, dar varianta 0 e „[1, 2, 3]”")), txt.join("\n"));
  assert.ok(txt.includes("  proiect  validate.mjs trecut"));
  assert.match(txt.at(-1), /^Poarta PICĂ: 1 trecuți, 1 aruncați\.$/);
  const bad = formatReport(gate({ [ids[0] + ".md"]: grila(ids[0], { wrong: ["B", null, "D"] }) }));
  assert.match(bad, /  proiect  validate.mjs a picat; erorile sunt la itemii de mai sus/);
});

test("lotul de probă (grilă nouă, rescriere, legare) trece poarta, fără nicio marcare rulabil", () => {
  fs.rmSync(path.join(root, DIR), { recursive: true, force: true });
  writeFiles(root, sampleLot(loadData(REPO)));
  const r = runGate(root, "2026-12-14");
  assert.deepEqual(r.items.map(i => [i.kind, i.ok]).sort(), [["grila", true], ["legare", true], ["rescriere", true]], r.items.map(why).join("\n") + r.project.reasons.join("\n"));
  assert.equal(r.ok, true);
});

test("un fișier cu antet stricat pică la „format”, iar un rând al proiectului fără item pică poarta", () => {
  const r = gate({ [ids[0] + ".md"]: grila(ids[0]).replace("fel: grila", "fel: ceva") });
  fails(r, ids[0], "format", /antetul cere `fel: grila`/);
  fs.rmSync(path.join(root, DIR), { recursive: true, force: true });
  const f = {};
  f[DIR + "/" + DATE + "/" + ids[0] + ".md"] = grila(ids[0], { code: "print(1)" });
  f[DIR + "/registru.json"] = JSON.stringify({ [DATE]: [ids[0]], "mâine": [] });   // o cheie care nu e dată: o eroare de proiect, fără item
  writeFiles(root, f);
  const p = runGate(root, DATE);
  assert.equal(p.ok, false);
  assert.equal(p.project.ok, false);
  assert.ok(p.project.reasons.some(l => /nu e o dată AAAA-LL-ZZ/.test(l)), p.project.reasons.join("\n"));
});

test("comanda: ieșire 0 la un lot bun, 1 la un item aruncat, 2 la un lot inexistent; --json și calea dosarului", () => {
  const good = { [ids[0] + ".md"]: grila(ids[0], { rulabil: "python", code: PY_OK }) };
  gate(good);
  const run = (...a) => spawnSync(process.execPath, [GATE, ...a], { encoding: "utf8" });
  const ok = run(DATE, "--root", root);
  assert.equal(ok.status, 0, ok.stdout + ok.stderr);
  assert.match(ok.stdout, /trecut {3}dj-\d+ \(grila, rulabil python\)/);
  assert.match(ok.stdout, /Poarta trece: 1 din 1 trecuți\./);
  const byPath = run(path.join(root, DIR, DATE));
  assert.equal(byPath.status, 0, byPath.stdout + byPath.stderr);
  const js = JSON.parse(run(DATE, "--root", root, "--json").stdout);
  assert.equal(js.ok, true); assert.equal(js.items[0].id, ids[0]); assert.equal(js.items[0].rulabil, "python");
  gate({ [ids[0] + ".md"]: grila(ids[0], { rulabil: "python", code: "print(0)" }) });
  const bad = run(DATE, "--root", root);
  assert.equal(bad.status, 1);
  assert.match(bad.stdout, /ARUNCAT {2}dj-\d+ \(grila, rulabil python\): rulabil: codul afișează „0”/);
  const none = run("2030-01-01", "--root", root);
  assert.equal(none.status, 2);
  assert.match(none.stderr, /nu există/);
  assert.equal(run().status, 2);
});

test("argumentul lotului: o dată, calea dosarului, altceva e o eroare", () => {
  assert.deepEqual(resolveLot("2026-12-14", "/x"), { root: path.resolve("/x"), date: "2026-12-14" });
  assert.deepEqual(resolveLot("/r/src/loturi/2026-12-14"), { root: "/r", date: "2026-12-14" });
  assert.throws(() => resolveLot("loturi/2026-12-14"), /nu e nici o dată/);
  assert.throws(() => resolveLot("mâine"), /nu e nici o dată/);
});
