// Lotul ca dosar (spec grile-zilnice › Lotul, tichetul 04): grila nouă cu explicația ei, rescrierea care o acoperă pe cea veche, legarea de puncte,
// regulile care fac validarea să pice, retragerea (fără dosar, conținutul de bază) și faptul că build-ul și utilitarele văd același conținut ca aplicația.
// Loturile sunt false, în directoare temporare; dosarul real src/loturi nu există.
import test, { before, after } from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import vm from "node:vm";
import { execFileSync } from "node:child_process";
import { pathToFileURL } from "node:url";
import { loadData, loadLots, withLots, buildLots, applyLotPatch, buildExplanations, checkPoints, ptDone, nextLotIds, readLotFiles, LOTS_DIR } from "../../lib.mjs";
import { REPO, copyRepo, sampleLot, writeFiles, LOT_DATE, LOT_MODULE, MARK } from "../lot_fixture.mjs";

const tmp = prefix => fs.mkdtempSync(path.join(os.tmpdir(), prefix));
const D1 = "2026-12-14", D2 = "2026-12-21";
const WRONG = "Varianta greșită B: De ce nu B.\nVarianta greșită C: De ce nu C.\nVarianta greșită D: De ce nu D.\n";
const EXPL = (over = {}) => {
  const f = { scurt: "Pe scurt: Răspunsul într-o frază.", gr: WRONG.trimEnd(), p: "Problema: Povestea concretă.", voc: "Cuvinte:\n- termen: o definiție", steps: "Cum merge:\n1. Primul pas.\n2. Al doilea pas.",
    intv: "Cum o spui: „O frază.”", ver: "Verificare: Ce se întâmplă?", verR: "Răspuns verificare: Asta.", read: "Citește:\n- [Docs](https://docs.python.org/3/)", ...over };
  return Object.values(f).filter(v => v !== null).join("\n") + "\n";
};
const head = (o) => "---\n" + Object.entries(o).map(([k, v]) => k + ": " + (typeof v === "string" ? v : JSON.stringify(v))).join("\n") + "\n---\n";
const GRILA = (id = "x-10", o = {}, body = {}) => head({ fel: "grila", id, modul: "x", nivel: 2, puncte: [1], ...o }) +
  `### ${id}\nÎntrebare: Ce e adevărat?\nVariante:\n- Corect\n- Greșit unu\n- Greșit doi\n- Greșit trei\nContext: Un context scurt.\n` + EXPL(body);
const RESCRIERE = (id = "x-01", body = {}, o = {}) => head({ fel: "rescriere", id, ...o }) + `### ${id}\n` + EXPL({ ctx: null, ...body });
const LEGARE = (m = "x", lines = "Grile:\n- x-01: 1\n- x-02: 2, 3\nOrale:\n- o-x-1: 1, -\nSchelete:\n- s-x-a: 3\n", o = {}) => head({ fel: "legare", modul: m, ...o }) + `### legare ${m}\n` + lines;
const REG = obj => JSON.stringify(obj);

const baseP = () => ({
  modules: [{ id: "x", p: 1 }, { id: "y", p: 2 }],
  sheets: { x: { points: ["unu", "doi", "trei"] }, y: { points: ["a", "b"] } },
  mcq: [
    { m: "x", id: "x-01", q: "Întrebarea unu?", o: ["Corect", "Greșit unu", "Greșit doi", "Greșit trei"], a: 0, e: "Explicația veche.", ctx: "Context.", lvl: 1 },
    { m: "x", id: "x-02", q: "Întrebarea doi?", o: ["Corect", "Greșit unu", "Greșit doi", "Greșit trei"], a: 0, e: "Explicația veche doi.", ctx: "Context.", lvl: 1 },
    { m: "y", id: "y-01", q: "Întrebarea trei?", o: ["Corect", "Greșit unu", "Greșit doi", "Greșit trei"], a: 0, e: "Explicația veche trei.", ctx: "Context.", lvl: 1 }
  ],
  oral: [{ id: "o-x-1", m: "x", k: ["a", "b"] }], skel: [{ id: "s-x-a", m: "x" }], katas: [], qctx: {}
});
const OLD = id => `### ${id}\nPe scurt: Răspuns vechi ${id}.\nMecanism: Cum merge, vechi.\n` + WRONG;

// O rădăcină temporară cu explicațiile de bază și, dacă e dat, dosarul de loturi: { "<dată>/<fișier>": text, registru: text }.
function world(lot = {}, { registry } = {}) {
  const root = tmp("lot-");
  fs.mkdirSync(path.join(root, "src", "expl"), { recursive: true });
  fs.writeFileSync(path.join(root, "src", "expl", "glosar.md"), "### termen\nForme: termen\nDefiniție: ceva.\n");
  fs.writeFileSync(path.join(root, "src", "expl", "p1_x.md"), OLD("x-01") + OLD("x-02") + OLD("y-01"));
  for (const [rel, text] of Object.entries(lot)) { const f = path.join(root, LOTS_DIR, rel); fs.mkdirSync(path.dirname(f), { recursive: true }); fs.writeFileSync(f, text); }
  if (registry) { fs.mkdirSync(path.join(root, LOTS_DIR), { recursive: true }); fs.writeFileSync(path.join(root, LOTS_DIR, "registru.json"), registry); }
  return { root: pathToFileURL(root + "/"), dir: root };
}
const run = (lot, opt) => {
  const w = world(lot, opt), P = baseP();
  const info = withLots(w.root, P), ex = buildExplanations(w.root, P);
  fs.rmSync(w.dir, { recursive: true, force: true });
  return { P, info, ex, errors: [...info.errors, ...ex.errors] };
};

test("grila nouă apare în date cu lotul, nivelul, contextul și punctele ei, și își primește explicația", () => {
  const { P, info, ex, errors } = run({ [D1 + "/x-10.md"]: GRILA() }, { registry: REG({ [D1]: ["x-10"] }) });
  assert.deepEqual(errors, []);
  const q = P.mcq.find(q => q.id === "x-10");
  assert.deepEqual({ m: q.m, a: q.a, o: q.o, lvl: q.lvl, ctx: q.ctx, pt: q.pt, lot: q.lot, e: q.e, q: q.q }, { m: "x", a: 0, o: ["Corect", "Greșit unu", "Greșit doi", "Greșit trei"], lvl: 2, ctx: "Un context scurt.", pt: [1], lot: D1, e: "Răspunsul într-o frază.", q: "Ce e adevărat?" });
  assert.equal(q.code, undefined);
  assert.deepEqual(Object.keys(ex.expl["x-10"].gr).sort(), ["1", "2", "3"]);
  assert.equal(ex.expl["x-10"].p, "Povestea concretă.");
  assert.equal(ex.expl["x-10"].lot, D1);
  assert.deepEqual(P.lots, [{ date: D1, grile: ["x-10"], rescrieri: [], legari: [] }]);
  assert.equal(info.items.length, 1);
});

test("codul grilei nouă se citește dintr-un singur bloc și rămâne text simplu", () => {
  const g = GRILA("x-10").replace("Variante:", "Cod:\n```python\nprint(1)\nprint(2)\n```\nVariante:");
  const { P, errors } = run({ [D1 + "/x-10.md"]: g }, { registry: REG({ [D1]: ["x-10"] }) });
  assert.deepEqual(errors, []);
  assert.equal(P.mcq.find(q => q.id === "x-10").code, "print(1)\nprint(2)");
  const two = run({ [D1 + "/x-10.md"]: g.replace("print(2)\n```", "print(2)\n```\ntext\n```py\nx\n```") }, { registry: REG({ [D1]: ["x-10"] }) });
  assert.ok(two.errors.some(e => /Cod: aștept un singur bloc/.test(e)), two.errors.join("\n"));
});

test("rescrierea acoperă explicația veche (cea veche rămâne în src/expl); fără dosar, explicația veche", () => {
  const withLot = run({ [D1 + "/x-01.md"]: RESCRIERE() });
  assert.deepEqual(withLot.errors, []);
  assert.equal(withLot.ex.expl["x-01"].p, "Povestea concretă.");
  assert.equal(withLot.ex.expl["x-01"].lot, D1);
  assert.equal(withLot.ex.expl["x-01"].mec, undefined);
  assert.match(withLot.ex.expl["x-02"].mec, /vechi/);              // restul rămâne cum era
  assert.deepEqual(withLot.P.lots, [{ date: D1, grile: [], rescrieri: ["x-01"], legari: [] }]);
  const none = run({});
  assert.deepEqual(none.errors, []);
  assert.equal(none.ex.expl["x-01"].scurt, "Răspuns vechi x-01.");
  assert.equal(none.ex.expl["x-01"].p, undefined);
  assert.equal(none.ex.expl["x-01"].lot, undefined);
});

test("rescrierea trece prin aceleași reguli ca forma nouă: variantă greșită lipsă, cod prea lat, Citește fără https", () => {
  const r = run({ [D1 + "/x-01.md"]: RESCRIERE("x-01", { gr: "Varianta greșită B: Doar B.", ex: "Exemplu: Cod:\n```python\n" + "x".repeat(40) + "\n```", read: "Citește:\n- [Docs](http://exemplu.ro)" }) });
  assert.ok(r.errors.some(e => /no explanation for wrong option C/.test(e)), r.errors.join("\n"));
  assert.ok(r.errors.some(e => /rând de cod cu 40 de caractere/.test(e)));
  assert.ok(r.errors.some(e => /linkul trebuie să fie https/.test(e)));
  assert.ok(r.errors.every(e => e.startsWith(LOTS_DIR + "/" + D1 + "/x-01.md: ")), "mesajele numesc fișierul lotului");
});

test("un lot cere forma nouă: o rescriere sau o grilă cu forma veche pică", () => {
  const old = head({ fel: "rescriere", id: "x-01" }) + "### x-01\nPe scurt: Nou.\nMecanism: Vechi.\n" + WRONG;
  const r = run({ [D1 + "/x-01.md"]: old });
  assert.ok(r.errors.some(e => /loturile cer forma nouă/.test(e)), r.errors.join("\n"));
});

test("legarea pune pt, kp și pt pe scheleți și adaugă modulul la cele legate; validarea cere apoi pt pe fiecare grilă", () => {
  const ok = run({ [D1 + "/legare-x.md"]: LEGARE() });
  assert.deepEqual(ok.errors, []);
  const P = ok.P;
  assert.deepEqual(P.mcq.filter(q => q.m === "x").map(q => q.pt), [[1], [2, 3]]);
  assert.deepEqual(P.oral[0].kp, [1, null]);
  assert.deepEqual(P.skel[0].pt, [3]);
  assert.equal(P.mcq.find(q => q.m === "y").pt, undefined);
  assert.deepEqual(P.ptLinked, ["x"]);
  assert.deepEqual(ptDone(P), ["asyncio", "x"]);
  assert.deepEqual(checkPoints(P).errors, []);
  assert.deepEqual(P.lots, [{ date: D1, grile: [], rescrieri: [], legari: ["x"] }]);
  // o grilă uitată: validarea (checkPoints cu modulele legate) cere pt pe ea
  const miss = run({ [D1 + "/legare-x.md"]: LEGARE("x", "Grile:\n- x-01: 1\nOrale:\n- o-x-1: 1, -\nSchelete:\n- s-x-a: 3\n") });
  assert.deepEqual(miss.info.errors, []);
  assert.ok(checkPoints(miss.P).errors.some(e => e.startsWith("x-02: fără legătură cu punctele")), checkPoints(miss.P).errors.join("\n"));
  // fără dosar nu e legat nimic: aceeași grilă lipsă e doar avertisment
  const none = run({});
  assert.deepEqual(none.P.ptLinked, []);
  assert.deepEqual(checkPoints(none.P).errors, []);
});

test("fără dosar de loturi conținutul e identic cu cel de bază", () => {
  const w = world(), a = baseP(), b = baseP();
  withLots(w.root, a);
  const J = x => JSON.parse(JSON.stringify(x));
  assert.deepEqual(a.mcq, b.mcq); assert.deepEqual(a.oral, b.oral); assert.deepEqual(a.skel, b.skel);
  assert.deepEqual(a.lots, []); assert.deepEqual(a.ptLinked, []);
  const real = loadData(REPO), base = loadData(REPO, { lots: false });
  assert.deepEqual(real.lotInfo.errors, []);
  assert.deepEqual(J(base.lots), []); assert.deepEqual(J(base.ptLinked), []);
  // Cât dosarul real de loturi nu există, datele întregi sunt cele de bază; de la primul lot real (retragerea lui = ștergerea dosarului) ele diferă, iar lotul își are testele lui.
  if (!fs.existsSync(new URL("./" + LOTS_DIR, REPO))) {
    assert.deepEqual(J(real.mcq), J(base.mcq)); assert.deepEqual(J(real.oral), J(base.oral)); assert.deepEqual(J(real.skel), J(base.skel));
    assert.deepEqual(J(real.lots), []); assert.deepEqual(J(real.ptLinked), []);
  }
});

test("un id de grilă nouă care există deja pică, cu mesaj clar (datele de bază, un card oral, un schelet, alt lot)", () => {
  const r = run({ [D1 + "/a.md"]: GRILA("x-01") }, { registry: REG({ [D1]: ["x-01"] }) });
  assert.ok(r.errors.some(e => e.includes(LOTS_DIR + "/" + D1 + "/a.md") && /id existent: x-01/.test(e)), r.errors.join("\n"));
  assert.equal(r.P.mcq.filter(q => q.id === "x-01").length, 1, "grila cu id existent nu se adaugă a doua oară");
  assert.equal(r.P.mcq.find(q => q.id === "x-01").e, "Explicația veche.");
  for (const id of ["o-x-1", "s-x-a"]) {   // id-urile cardurilor orale și ale scheletelor nu au forma unei grile (prefix-număr): nu pot intra ca grile
    const bad = run({ [D1 + "/a.md"]: GRILA(id) }, { registry: REG({ [D1]: ["x-10"] }) });
    assert.ok(bad.errors.some(e => e.includes(LOTS_DIR + "/" + D1 + "/a.md")), id + " → " + bad.errors.join("\n"));
    assert.ok(!bad.P.mcq.some(q => q.id === id));
  }
  const twice = run({ [D1 + "/a.md"]: GRILA("x-10"), [D2 + "/b.md"]: GRILA("x-10") }, { registry: REG({ [D1]: ["x-10"], [D2]: ["x-10"] }) });
  assert.ok(twice.errors.some(e => /id dat de două ori în loturi: x-10/.test(e)), twice.errors.join("\n"));
});

test("registrul: id-ul nou trebuie notat, o dată, la data lotului; id-ul unui lot retras nu se refolosește", () => {
  const miss = run({ [D1 + "/x-10.md"]: GRILA() });
  assert.ok(miss.errors.some(e => /id nenotat în src\/loturi\/registru\.json/.test(e)), miss.errors.join("\n"));
  const wrongDate = run({ [D1 + "/x-10.md"]: GRILA() }, { registry: REG({ [D2]: ["x-10"] }) });
  assert.ok(wrongDate.errors.some(e => /notat în registru la lotul 2026-12-21, nu la 2026-12-14/.test(e)), wrongDate.errors.join("\n"));
  // lotul din 14 a fost retras (dosarul șters), registrul rămâne; lotul din 21 încearcă același id
  const reuse = run({ [D2 + "/x-10.md"]: GRILA() }, { registry: REG({ [D1]: ["x-10"], [D2]: ["x-10"] }) });
  assert.ok(reuse.errors.some(e => /x-10 e notat de două ori \(la 2026-12-14 și la 2026-12-21\): un id dat nu se mai refolosește/.test(e)), reuse.errors.join("\n"));
  const bad = run({}, { registry: "{nu e json" });
  assert.ok(bad.errors.some(e => /registru\.json: JSON invalid/.test(e)));
  const inBase = run({}, { registry: REG({ [D1]: ["x-01"] }) });
  assert.ok(inBase.errors.some(e => /x-01 \(2026-12-14\) e deja în datele de bază/.test(e)));
});

test("nextLotIds dă următorul număr după datele de bază, loturi și registru (inclusiv lotul retras)", () => {
  const w = world({}, { registry: REG({ [D1]: ["x-07", "x-08"] }) }), P = baseP();
  withLots(w.root, P);
  assert.deepEqual(nextLotIds(P, "x", 2), ["x-09", "x-10"]);
  assert.deepEqual(nextLotIds(P, "y"), ["y-02"]);
  assert.throws(() => nextLotIds(P, "nu-exista"), /n-are grile/);
});

test("o rescriere pentru un id inexistent pică; la fel una pentru o grilă din același lot sau dintr-un lot mai nou, și două rescrieri în același lot", () => {
  const none = run({ [D1 + "/x-99.md"]: RESCRIERE("x-99") });
  assert.ok(none.errors.some(e => /rescriere pentru un id inexistent: x-99/.test(e)), none.errors.join("\n"));
  const same = run({ [D1 + "/x-10.md"]: GRILA("x-10"), [D1 + "/r.md"]: RESCRIERE("x-10") }, { registry: REG({ [D1]: ["x-10"] }) });
  assert.ok(same.errors.some(e => /rescriere pentru o grilă nouă din același lot \(x-10\)/.test(e)), same.errors.join("\n"));
  const later = run({ [D2 + "/x-10.md"]: GRILA("x-10"), [D1 + "/r.md"]: RESCRIERE("x-10") }, { registry: REG({ [D2]: ["x-10"] }) });
  assert.ok(later.errors.some(e => /rescriere pentru un id inexistent: x-10/.test(e)));
  const dup = run({ [D1 + "/a.md"]: RESCRIERE("x-01"), [D1 + "/b.md"]: RESCRIERE("x-01") });
  assert.ok(dup.errors.some(e => /două rescrieri pentru x-01 în același lot/.test(e)), dup.errors.join("\n"));
});

test("un lot mai nou poate rescrie o grilă dintr-un lot mai vechi, iar retragerea celui nou readuce rescrierea veche", () => {
  const both = run({ [D1 + "/x-10.md"]: GRILA("x-10"), [D2 + "/x-10.md"]: RESCRIERE("x-10", { p: "Problema: Povestea refăcută." }) }, { registry: REG({ [D1]: ["x-10"] }) });
  assert.deepEqual(both.errors, []);
  assert.equal(both.ex.expl["x-10"].p, "Povestea refăcută.");
  assert.equal(both.ex.expl["x-10"].lot, D2);
  assert.deepEqual(both.P.lots.map(l => l.date), [D1, D2], "lista loturilor e în ordinea datelor: ultimul e cel mai nou");
  const retired = run({ [D1 + "/x-10.md"]: GRILA("x-10") }, { registry: REG({ [D1]: ["x-10"] }) });
  assert.equal(retired.ex.expl["x-10"].p, "Povestea concretă.");
});

test("o legare cu indexuri invalide, cu id străin sau cu un modul deja legat pică, cu fișierul în mesaj", () => {
  const cases = [
    ["Grile:\n- x-01: 4\n", /Grile: x-01: punctul 4 nu există în fișa x \(1–3\)/],
    ["Grile:\n- x-01: 0\n", /punctul 0 nu există/],
    ["Grile:\n- x-01: 1\nOrale:\n- o-x-1: 1\n", /Orale: o-x-1 are 2 puncte cheie, nu 1/],
    ["Grile:\n- x-99: 1\n", /Grile: x-99 nu există/],
    ["Grile:\n- y-01: 1\n", /Grile: y-01 ține de modulul y, nu de x/],
    ["Grile:\n- x-01: unu\n", /aștept numere de la 1/],
    ["Grile:\n- x-01: 1\n- x-01: 2\n", /x-01: apare de două ori/],
    ["Grile:\nx-01 1\n", /rând necitibil/]
  ];
  for (const [lines, re] of cases) {
    const r = run({ [D1 + "/legare-x.md"]: LEGARE("x", lines) });
    assert.ok(r.info.errors.some(e => e.startsWith(LOTS_DIR + "/" + D1 + "/legare-x.md: ") && re.test(e)), re + " → " + r.info.errors.join(" | "));
    assert.deepEqual(r.P.ptLinked, [], "o legare cu erori nu leagă modulul");
    assert.equal(r.P.mcq[0].pt, undefined);
  }
  const two = run({ [D1 + "/legare-x.md"]: LEGARE(), [D2 + "/legare-x.md"]: LEGARE() });
  assert.ok(two.info.errors.some(e => /modulul x e legat și de src\/loturi\/2026-12-14\/legare-x\.md/.test(e)), two.info.errors.join("\n"));
  const base = baseP(); base.mcq[0].pt = [1];
  const w = world({ [D1 + "/legare-x.md"]: LEGARE() }), r2 = withLots(w.root, base);
  assert.ok(r2.errors.some(e => /Grile: x-01 are deja pt/.test(e)), r2.errors.join("\n"));
  const unk = run({ [D1 + "/legare-z.md"]: LEGARE("z") });
  assert.ok(unk.info.errors.some(e => /modul necunoscut „z”/.test(e)));
});

test("o grilă nouă cu modul necunoscut, prefix greșit, nivel sau puncte invalide, variante puține pică", () => {
  const reg = REG({ [D1]: ["x-10", "w-10"] });
  const cases = [
    [GRILA("x-10", { modul: "z" }), /modul necunoscut „z”/],
    [GRILA("w-10"), /modulul x folosește prefixul x-/],
    [GRILA("x-10", { nivel: 4 }), /nivel: aștept 1, 2 sau 3/],
    [GRILA("x-10", { puncte: [9] }), /punctul 9 nu există în fișa x \(1–3\)/],
    [GRILA("x-10", { puncte: "1" }), /aștept o listă de numere/],
    [GRILA("x-10").replace("- Greșit unu\n- Greșit doi\n- Greșit trei\n", ""), /Variante: aștept 2–4 rânduri/],
    [GRILA("x-10").replace("Context: Un context scurt.\n", ""), /lipsește Context/],
    [GRILA("x-10").replace("Întrebare: Ce e adevărat?\n", ""), /lipsește Întrebare/]
  ];
  for (const [text, re] of cases) {
    const r = run({ [D1 + "/a.md"]: text }, { registry: reg });
    assert.ok(r.info.errors.some(e => re.test(e)), re + " → " + r.info.errors.join(" | "));
    assert.ok(!r.P.mcq.some(q => q.lot), "grila cu erori nu intră în date");
  }
});

test("antetul: lipsă, nedeschis, fel necunoscut, cheie dublă, JSON stricat, titlu care nu se potrivește, dosar cu nume care nu e dată", () => {
  const r = run({
    [D1 + "/a.md"]: "### x-10\nPe scurt: …\n",
    [D1 + "/b.md"]: "---\nfel: grila\n### x-10\n",
    [D1 + "/c.md"]: head({ fel: "altceva" }) + "### x-10\n",
    [D1 + "/d.md"]: "---\nfel: rescriere\nid: x-01\nid: x-02\n---\n### x-01\n",
    [D1 + "/e.md"]: "---\nfel: grila\nid: x-10\nmodul: x\nnivel: 2\npuncte: [1,\n---\n### x-10\n",
    [D1 + "/f.md"]: RESCRIERE("x-01").replace("### x-01", "### x-02"),
    [D1 + "/g.md"]: head({ fel: "rescriere", id: "x-01" }) + "Pe scurt: fără titlu\n",
    ["lot-nou/h.md"]: RESCRIERE("x-01")
  });
  const has = re => assert.ok(r.info.errors.some(e => re.test(e)), re + " → " + r.info.errors.join("\n"));
  has(/a\.md: lipsește antetul/); has(/b\.md: antetul nu se închide/); has(/c\.md: antetul cere `fel: grila`/); has(/d\.md: cheia „id” apare de două ori/);
  has(/e\.md: puncte: valoare invalidă în antet/); has(/f\.md: titlul `### x-02` nu se potrivește cu `id: x-01`/); has(/g\.md: lipsește titlul/); has(/loturi\/lot-nou: numele dosarului de lot trebuie să fie o dată/);
});

test("numele dosarului de lot trebuie să fie o dată reală: 2026-02-31 și 2026-13-01 pică", () => {
  for (const bad of ["2026-02-31", "2026-13-01", "2026-00-10", "2025-02-29"]) {
    const r = run({ [bad + "/h.md"]: RESCRIERE("x-01") });
    assert.ok(r.info.errors.some(e => e.includes("loturi/" + bad + ": numele dosarului de lot trebuie să fie o dată")), bad + " → " + r.info.errors.join("\n"));
  }
  for (const ok of ["2026-02-28", "2028-02-29"]) assert.ok(!run({ [ok + "/h.md"]: RESCRIERE("x-01") }).info.errors.some(e => /numele dosarului/.test(e)), ok);
});

test("itemii se întorc cu felul, fișierele (căi față de repo), modulul, id-ul și cheile necunoscute neatinse", () => {
  const w = world({
    [D1 + "/x-10.md"]: GRILA("x-10", { rulabil: "python", pregatit: { de: [1, 2] }, scor: 3 }),
    [D1 + "/x-01.md"]: RESCRIERE("x-01", {}, { sursa: "https://docs.python.org/3/" }),
    [D1 + "/legare-x.md"]: LEGARE("x", undefined, { nota: "ok" })
  }, { registry: REG({ [D1]: ["x-10"] }) });
  const info = loadLots(w.root, baseP());
  assert.deepEqual(info.errors, []);
  const by = Object.fromEntries(info.items.map(i => [i.kind, i]));
  assert.deepEqual(info.items.map(i => i.kind), ["legare", "rescriere", "grila"], "ordinea (dată, fișier)");
  assert.deepEqual({ kind: by.grila.kind, id: by.grila.id, m: by.grila.m, date: by.grila.date, files: by.grila.files, extra: by.grila.extra, ok: by.grila.ok },
    { kind: "grila", id: "x-10", m: "x", date: D1, files: ["src/loturi/2026-12-14/x-10.md"], extra: { rulabil: "python", pregatit: { de: [1, 2] }, scor: 3 }, ok: true });
  assert.deepEqual({ id: by.rescriere.id, extra: by.rescriere.extra, file: by.rescriere.file }, { id: "x-01", extra: { sursa: "https://docs.python.org/3/" }, file: "src/loturi/2026-12-14/x-01.md" });
  assert.deepEqual({ m: by.legare.m, id: by.legare.id, extra: by.legare.extra }, { m: "x", id: undefined, extra: { nota: "ok" } });
  assert.ok(by.grila.it.opts.includes("Corect"), "textul grilei, variantele și explicația sunt la îndemână ca date");
  assert.equal(by.grila.it.scurt, "Răspunsul într-o frază.");
  assert.equal(by.grila.it.q, "Ce e adevărat?");
  assert.deepEqual(readLotFiles(w.root).dirs[D1] && Object.keys(readLotFiles(w.root).dirs[D1]).sort(), ["legare-x.md", "x-01.md", "x-10.md"]);
});

test("applyLotPatch e autonomă: textul ei rulează într-un context gol, ca în pagină, cu același rezultat ca în Node", () => {
  const w = world({ [D1 + "/x-10.md"]: GRILA(), [D1 + "/legare-x.md"]: LEGARE("x", "Grile:\n- x-01: 1\n") }, { registry: REG({ [D1]: ["x-10"] }) });
  const P = baseP(), info = withLots(w.root, P);
  const page = { window: { PREP: JSON.parse(JSON.stringify(Object.assign(baseP(), { mcq: baseP().mcq }))) } };
  vm.createContext(page);
  vm.runInContext("(" + applyLotPatch.toString() + ")(window.PREP, " + JSON.stringify(info.patch) + ");", page);
  assert.deepEqual(JSON.parse(JSON.stringify(P.mcq)), JSON.parse(JSON.stringify(page.window.PREP.mcq)));
  assert.deepEqual(JSON.parse(JSON.stringify(P.lots)), JSON.parse(JSON.stringify(page.window.PREP.lots)));
  assert.deepEqual(JSON.parse(JSON.stringify(P.ptLinked)), ["x"]);
  assert.equal(page.window.PREP.mcq.find(q => q.id === "x-01").pt[0], 1);
});

// ---- build-ul și utilitarele pe o copie a repo-ului cu lotul de probă ----
let copy, lotCopy, files;
before(() => {
  files = sampleLot(loadData(REPO));
  copy = copyRepo(tmp("repo-base-"));
  lotCopy = copyRepo(tmp("repo-lot-"));
  writeFiles(lotCopy, files);
});
after(() => { for (const d of [copy, lotCopy]) if (d) fs.rmSync(d, { recursive: true, force: true }); });
const node = (cwd, ...args) => execFileSync(process.execPath, args, { cwd, encoding: "utf8", stdio: ["ignore", "pipe", "pipe"] });
const newId = () => Object.keys(files).find(f => /\/dj-\d+\.md$/.test(f) && !/dj-01/.test(f)).match(/(dj-\d+)\.md$/)[1];

test("lotul de probă trece validarea întregului proiect, cu grila nouă numărată, modulul legat și rescrierea", () => {
  const out = node(lotCopy, "validate.mjs");
  assert.match(out, /loturi: 2026-12-14 \(1 grile, 1 rescrieri, 1 legări\) \| legate de loturi: django/);
  assert.match(out, /explanations: 337\/337/);
  assert.match(out, /puncte django \(5\)/, "modulul legat de lot apare în raportul punctelor");
  assert.match(out.trimEnd(), /OK$/);
  const base = node(copy, "validate.mjs");
  assert.match(base, /loturi: niciunul \| legate de loturi: –/);
  assert.match(base, /explanations: 336\/336/);
});

test("validate pică, cu mesaj clar, pe un lot cu id existent, cu rescriere pentru un id inexistent și cu legare invalidă", () => {
  const bad = copyRepo(tmp("repo-bad-"));
  try {
    writeFiles(bad, {
      [LOTS_DIR + "/" + LOT_DATE + "/dj-01.md"]: files[LOTS_DIR + "/" + LOT_DATE + "/dj-01.md"],
      [LOTS_DIR + "/" + LOT_DATE + "/dj-77.md"]: files[LOTS_DIR + "/" + LOT_DATE + "/dj-01.md"].replace(/dj-01/g, "dj-77"),
      [LOTS_DIR + "/" + LOT_DATE + "/nou.md"]: files[LOTS_DIR + "/" + LOT_DATE + "/" + newId() + ".md"].replace(new RegExp(newId(), "g"), "dj-01"),
      [LOTS_DIR + "/" + LOT_DATE + "/legare-django.md"]: files[LOTS_DIR + "/" + LOT_DATE + "/legare-django.md"].replace("- dj-01: 1", "- dj-01: 99"),
      [LOTS_DIR + "/registru.json"]: JSON.stringify({ [LOT_DATE]: ["dj-01"] })
    });
    let err = "";
    try { node(bad, "validate.mjs"); } catch (e) { err = String(e.stderr || e); }
    assert.match(err, /ERRORS:/);
    assert.match(err, /nou\.md: id existent: dj-01/);
    assert.match(err, /dj-77\.md: rescriere pentru un id inexistent: dj-77/);
    assert.match(err, /legare-django\.md: Grile: dj-01: punctul 99 nu există în fișa django \(1–5\)/);
  } finally { fs.rmSync(bad, { recursive: true, force: true }); }
});

test("build-ul pune în pagină grila nouă, explicațiile, legările și lista loturilor; după retragere pagina are doar conținutul de bază", () => {
  const dataOf = dir => {
    node(dir, "build.mjs");
    const ctx = { window: {} };
    vm.createContext(ctx);
    vm.runInContext(fs.readFileSync(path.join(dir, "dist", "bundle-check.js"), "utf8").split("(function () {\n  \"use strict\";\n  const P = window.PREP;")[0], ctx);
    return ctx.window.PREP;
  };
  const id = newId(), A = dataOf(lotCopy), B = dataOf(copy);
  assert.ok(A.mcq.some(q => q.id === id && q.lot === LOT_DATE && q.pt && q.ctx && q.lvl));
  assert.equal(A.expl[id].lot, LOT_DATE);
  assert.match(A.expl[id].p, new RegExp(MARK.newProblem));
  assert.match(A.expl["dj-01"].p, /Lista are 100 de comenzi/);
  assert.equal(A.expl["dj-01"].lot, LOT_DATE);
  const J = x => JSON.parse(JSON.stringify(x));
  assert.deepEqual(J(A.lots), [{ date: LOT_DATE, grile: [id], rescrieri: ["dj-01"], legari: ["django"] }]);
  assert.deepEqual(J(A.ptLinked), ["django"]);
  assert.ok(A.mcq.filter(q => q.m === "django").every(q => Array.isArray(q.pt)));
  assert.ok(A.skel.filter(s => s.m === "django").every(s => Array.isArray(s.pt)));
  // retragerea: dosarul dispare, conținutul revine la cel de bază
  assert.ok(!B.mcq.some(q => q.id === id));
  assert.equal(B.expl["dj-01"].p, undefined);
  assert.deepEqual(J(B.lots), []); assert.deepEqual(J(B.ptLinked), []);
  const retired = copyRepo(tmp("repo-retired-"));
  try {
    writeFiles(retired, files);
    fs.rmSync(path.join(retired, LOTS_DIR, LOT_DATE), { recursive: true });   // retragerea: se șterge dosarul lotului; registrul rămâne
    const C = dataOf(retired);
    assert.deepEqual(J(C.mcq), J(B.mcq));
    assert.deepEqual(J(C.expl), J(B.expl));
    assert.deepEqual(J(C.lots), []);
    assert.match(node(retired, "validate.mjs"), /OK\s*$/, "cu registrul rămas și fără lot, validarea trece");
  } finally { fs.rmSync(retired, { recursive: true, force: true }); }
});

test("dumpmod, xcheck, cues, tagpoints, fencew și brief-ul văd lotul ca aplicația", () => {
  const id = newId();
  assert.match(node(lotCopy, "tools/xcheck.mjs", "django"), new RegExp("### " + id + " \\[L2\\] Vrei doar să știi"));
  assert.match(node(lotCopy, "tools/xcheck.mjs", id), /Varianta greșită C|↳ `list` încarcă tot/);
  assert.doesNotMatch(node(copy, "tools/xcheck.mjs", "django"), new RegExp(id));
  assert.match(node(lotCopy, "tools/cues.mjs", "django"), new RegExp(id));
  assert.match(node(lotCopy, "tools/cues.mjs", "django"), /\(5 grile\)/);
  assert.match(node(copy, "tools/cues.mjs", "django"), /\(4 grile\)/);
  assert.match(node(lotCopy, "tools/tagpoints.mjs", "django"), new RegExp(id + ".*acum \\[1\\]|" + id));
  const wide = dir => +node(dir, "tools/fencew.mjs", "36").match(/lines > 36: (\d+)\//)[1];
  const fw = dir => node(dir, "tools/fencew.mjs", "36");
  assert.match(fw(copy), /\ndj-01\n/, "explicația veche a lui dj-01 are rânduri de cod prea late");
  assert.doesNotMatch(fw(lotCopy), /\ndj-01\n/, "fencew citește rescrierea din lot, nu explicația veche");
  assert.ok(wide(lotCopy) < wide(copy));
  // dumpmod arată doar grilele fără explicație: lotul le-o dă pe cele noi, deci nu apar acolo (ca nicio grilă explicată)
  assert.doesNotMatch(node(lotCopy, "tools/dumpmod.mjs", "django"), new RegExp(id));
  const prog = path.join(lotCopy, "progress.json"), out = path.join(lotCopy, "brief.md");
  fs.writeFileSync(prog, JSON.stringify({ v: 1, r: 0, q: {}, o: {}, x: {}, k: {}, s: {}, p: {}, l: {}, h: [], c: {} }));
  node(lotCopy, "export/make_brief.js", prog, out);
  const brief = fs.readFileSync(out, "utf8");
  assert.ok(brief.includes(id) && brief.includes("Vrei doar să știi dacă există comenzi"), "brief-ul conține grila din lot");
  node(copy, "export/make_brief.js", prog.replace(lotCopy, copy) && (fs.writeFileSync(path.join(copy, "progress.json"), fs.readFileSync(prog)), path.join(copy, "progress.json")), path.join(copy, "brief.md"));
  assert.ok(!fs.readFileSync(path.join(copy, "brief.md"), "utf8").includes(id), "fără lot, brief-ul nu are grila");
});
