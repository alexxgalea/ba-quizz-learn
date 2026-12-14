// Partea mecanică a livrării zilnice (tools/livrare.mjs; spec grile-zilnice › Skill-ul livrării zilnice, tichetul 06): alegerea modulului, calculul „gata”,
// punctele cu cele mai puține grile, bugetul lotului și lista de teme. Date false; comanda pe datele reale doar ca probă de formă.
import test from "node:test";
import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import { fileURLToPath } from "node:url";
import { moduleStats, chooseModule, planFor, parseTeme, eligible, moduleOfId, angle, lvlOf, LOT_MAX, NEW_MAX } from "../livrare.mjs";

const REPO = fileURLToPath(new URL("../../", import.meta.url));
const ABCD = ["Corect", "Greșit unu", "Greșit doi", "Greșit trei"];
const q = (m, id, pt, lvl, extra = {}) => ({ m, id, q: "?", o: ABCD, a: 0, lvl, pt, ...extra });
const base = () => ({
  modules: [{ id: "a", p: 1 }, { id: "b", p: 1 }, { id: "c", p: 2 }, { id: "d", p: 4 }, { id: "e", p: 3 }, { id: "f", p: 2 }],
  sheets: { a: { points: ["unu", "doi", "trei"] }, b: { points: ["p1", "p2"] }, c: { points: ["x", "y"] }, d: { points: ["z"] }, e: { points: [] }, f: { points: ["f1", "f2"] } },
  mcq: [
    q("a", "a-01", [1], 1), q("a", "a-02", [1], 2, { code: "print(1)" }), q("a", "a-03", [2], 2), q("a", "a-04", [3], 1), q("a", "a-05", [3], 3),
    q("b", "b-01", undefined, 1), q("b", "b-02", undefined, 1), q("b", "b-03", undefined, 2),
    q("c", "c-01", undefined, 1), q("c", "c-02", undefined, 1),
    q("d", "d-01", undefined, 1), q("e", "e-01", undefined, 1)
  ],
  qctx: {}, lots: [], ptLinked: ["a"], lotInfo: { ledger: {} }
});
const NEWF = { p: "Problema" }, OLDF = {};
const allNew = P => Object.fromEntries(P.mcq.map(x => [x.id, NEWF]));
const stats = (P, expl) => P.modules.filter(m => eligible(P, m)).map(m => moduleStats(P, expl, m));

test("eligible: P1–P3, cu grile și cu fișă cu puncte; fără P4, fără fișă goală, fără grile", () => {
  const P = base();
  assert.deepEqual(P.modules.filter(m => eligible(P, m)).map(m => m.id), ["a", "b", "c"]);   // f n-are grile, e n-are puncte, d e P4
});

test("moduleStats: un modul legat arată grilele pe punct; sub prag = sub 2 grile sau fără nivel 2/3; gata cere și explicațiile rescrise", () => {
  const P = base(), mod = P.modules[0];
  let s = moduleStats(P, { "a-01": NEWF }, mod);
  assert.deepEqual(s.puncte.map(p => p.grile.length), [2, 1, 2]);
  assert.deepEqual(s.sub, [2], "punctul 2 are o singură grilă; punctul 1 are nivel 2, punctul 3 are 3");
  assert.equal(s.vechi.length, 4);
  assert.equal(s.gata, false);
  P.mcq.push(q("a", "a-06", [2], 3));
  s = moduleStats(P, allNew(P), mod);
  assert.deepEqual(s.sub, []);
  assert.equal(s.gata, true);
  assert.equal(s.rest, 0);
  // două grile de nivel 1 pe un punct nu ajung: lipsește nivelul 2 sau 3
  P.mcq.find(x => x.id === "a-03").lvl = 1; P.mcq.find(x => x.id === "a-06").lvl = 1;
  s = moduleStats(P, allNew(P), mod);
  assert.deepEqual(s.sub, [2]);
});

test("moduleStats: un modul nelegat nu are puncte acoperite și nu e niciodată gata, chiar cu explicațiile rescrise", () => {
  const P = base(), mod = P.modules[1];
  const s = moduleStats(P, allNew(P), mod);
  assert.equal(s.linked, false);
  assert.deepEqual(s.sub, [1, 2]);
  assert.equal(s.gata, false);
  assert.equal(s.rest, 2);
  assert.equal(s.puncte.every(p => !p.grile.length), true);
});

test("lvlOf: nivelul din grilă, apoi din qctx, apoi 2", () => {
  assert.equal(lvlOf({ qctx: { x: [3, "c"] } }, { id: "x" }), 3);
  assert.equal(lvlOf({ qctx: {} }, { id: "x" }), 2);
  assert.equal(lvlOf({}, { id: "x", lvl: 1 }), 1);
});

test("chooseModule: întâi respinsele, apoi continuarea lotului cel mai nou, apoi prioritatea și nevoia, apoi temele, apoi nimic", () => {
  const P = base(), expl = {};
  let ch = chooseModule(P, stats(P, expl), {});
  assert.equal(ch.fel, "modul");
  assert.equal(ch.modul, "a", "a: 5 explicații vechi + 1 punct sub prag = 6; b: 3 + 2 = 5; aceeași prioritate, nevoia mai mare câștigă");
  P.mcq.push(q("b", "b-04", undefined, 2), q("b", "b-05", undefined, 2));   // b ajunge la 7 de făcut
  ch = chooseModule(P, stats(P, expl), {});
  assert.equal(ch.modul, "b");
  P.lots = [{ date: "2026-12-14", grile: [], rescrieri: ["a-01"], legari: [] }];
  ch = chooseModule(P, stats(P, expl), {});
  assert.deepEqual([ch.fel, ch.modul], ["continuare", "a"], "lotul cel mai nou a lucrat pe a, care nu e gata");
  ch = chooseModule(P, stats(P, expl), { refacut: ["c-02"] });
  assert.deepEqual([ch.fel, ch.modul], ["refacut", "c"]);
  // un id respins și scos din date (rămas doar în registru) își găsește modulul după prefix
  assert.equal(moduleOfId(P, "c-09"), "c");
  assert.equal(moduleOfId(P, "zz-01"), null);
  // itemul de legare respins din Telegram (`legare-<modul>`) cere modulul din nume
  assert.equal(moduleOfId(P, "legare-b"), "b");
  assert.equal(moduleOfId(P, "legare-nu-exista"), null);
  ch = chooseModule(P, stats(P, expl), { refacut: ["legare-c"] });
  assert.deepEqual([ch.fel, ch.modul], ["refacut", "c"]);
  assert.equal(planFor(P, expl, ch, { data: "2026-12-15", refacut: ["legare-c"], ids: false }).plan.refacutNoi, 0, "o legare respinsă nu e o grilă nouă de refăcut");
});

test("chooseModule: modulele gata nu se aleg; fără module care nu-s gata vine tema; fără temă, nimic de făcut", () => {
  const P = base();
  P.ptLinked = ["a", "b", "c"];
  P.mcq.forEach(x => { x.pt = [1]; });
  const full = m => { const n = P.sheets[m].points.length; for (let i = 1; i <= n; i++) for (const lv of [2, 1]) P.mcq.push(q(m, m + "-" + i + lv + "x", [i], lv)); };
  P.mcq.length = 0; ["a", "b", "c"].forEach(full);
  const expl = allNew(P);
  assert.equal(stats(P, expl).every(s => s.gata), true);
  assert.deepEqual(chooseModule(P, stats(P, expl), {}), { fel: "nimic", modul: null, motiv: chooseModule(P, stats(P, expl), {}).motiv });
  const teme = parseTeme("- b:2 — mai multe despre p2\n", P);
  const ch = chooseModule(P, stats(P, expl), { teme });
  assert.deepEqual([ch.fel, ch.modul, ch.tema.n], ["tema", "b", 2]);
});

test("planFor: rescrierile întâi, cel mult 8 itemi, cel mult 3 grile noi, punctele cu cele mai puține grile, id-uri noi", () => {
  const P = base(), expl = {};
  const { plan, modul } = planFor(P, expl, { fel: "modul", modul: "a" }, { data: "2026-12-14" });
  assert.equal(modul.m, "a");
  assert.equal(plan.legare, false);
  assert.deepEqual(plan.rescrieri, ["a-01", "a-02", "a-03", "a-04", "a-05"]);
  assert.equal(plan.noi.length, 3, "5 rescrieri + 3 noi = 8");
  assert.equal(plan.noi[0].n, 2, "punctul 2 are o singură grilă, celelalte două");
  assert.deepEqual(plan.idNoi, ["a-06", "a-07", "a-08"]);
  assert.equal(plan.rescrieri.length + plan.noi.length <= LOT_MAX, true);
  assert.equal(plan.noi.length <= NEW_MAX, true);
});

test("planFor: peste 8 explicații vechi, rescrierile umplu lotul și rămân grile noi zero; restul pe rulările următoare", () => {
  const P = base();
  for (let i = 10; i < 22; i++) P.mcq.push(q("a", "a-" + i, [1], 2));
  const { plan } = planFor(P, {}, { fel: "modul", modul: "a" }, { data: "2026-12-14" });
  assert.equal(plan.rescrieri.length, 8);
  assert.equal(plan.noi.length, 0);
  assert.equal(plan.vechiRamase, 9);
});

test("planFor: un modul nelegat cere întâi legarea și nu propune grile noi (punctele nu se știu încă)", () => {
  const P = base();
  const { plan } = planFor(P, allNew(P), { fel: "modul", modul: "b" }, { data: "2026-12-14" });
  assert.equal(plan.legare, true);
  assert.deepEqual(plan.nelegate, { grile: 3, orale: 0, schelete: 0 });
  assert.deepEqual(plan.noi, []);
  assert.deepEqual(plan.rescrieri, []);
});

test("planFor: ce a scris deja rularea de azi se scade din buget; itemii de refăcut merg primii", () => {
  const P = base();
  P.lots = [{ date: "2026-12-14", grile: ["a-06"], rescrieri: ["a-01", "a-02"], legari: [] }];
  P.mcq.push(q("a", "a-06", [2], 2));
  const expl = { "a-01": NEWF, "a-02": NEWF };
  const { plan } = planFor(P, expl, { fel: "refacut", modul: "a" }, { data: "2026-12-14", refacut: ["a-05", "a-09"] });
  assert.deepEqual(plan.deja, { rescrieri: 2, noi: 1 });
  assert.equal(plan.buget, 5);
  assert.deepEqual(plan.rescrieri.slice(0, 1), ["a-05"], "rescrierea respinsă e prima");
  assert.equal(plan.refacutNoi, 1, "a-09 nu mai e în date: o grilă nouă de refăcut");
  assert.equal(plan.noi.length <= NEW_MAX - 1, true);
});

test("planFor: tema pe un punct îl pune primul în lista grilelor noi", () => {
  const P = base();
  const { plan } = planFor(P, allNew(P), { fel: "tema", modul: "a", tema: { m: "a", n: 1 } }, { data: "2026-12-14" });
  assert.equal(plan.noi[0].n, 1);
});

test("angle: cod față de concept, apoi nivelul care lipsește", () => {
  assert.match(angle({ grile: ["x"], niveluri: [2], cod: 0 }), /cod/);
  assert.match(angle({ grile: ["x"], niveluri: [2], cod: 1 }), /concept/);
  assert.match(angle({ grile: ["x", "y"], niveluri: [1, 2], cod: 1 }), /nivel 3/);
  assert.match(angle({ grile: [], niveluri: [], cod: 0 }), /nivel 2/);
});

test("parseTeme: doar temele cu fișă și puncte rămân deschise; cele servite ([lot …]) și rândurile de text sunt sărite", () => {
  const P = base();
  const md = [
    "# Teme", "Text liber, fără liniuță.", "- a:2 — descriptori", "- b", "- a:9 punct inexistent", "- nu_exista fără fișă", "- e fișă fără puncte", "- f fără grile",
    "- c:1 [lot 2026-12-14] deja servită", ""
  ].join("\n");
  const t = parseTeme(md, P);
  assert.deepEqual(t.open.map(x => [x.m, x.n]), [["a", 2], ["b", null]]);
  assert.equal(t.open[0].note, "descriptori");
  assert.equal(t.ignorate.length, 4);
  assert.match(t.ignorate.map(x => x.motiv).join("|"), /fișă cu puncte/);
  assert.match(t.ignorate.map(x => x.motiv).join("|"), /punctul 9/);
  assert.match(t.ignorate.map(x => x.motiv).join("|"), /n-are grile/);
});

test("comanda pe datele reale: raport JSON cu alegerea, planul și bugetul în limite", () => {
  const out = JSON.parse(execFileSync("node", ["tools/livrare.mjs", "--json", "--data", "2026-12-14"], { cwd: REPO, encoding: "utf8" }));
  assert.ok(["refacut", "continuare", "modul", "tema", "nimic"].includes(out.alegere.fel));
  if (out.alegere.modul) {
    assert.ok(out.plan.rescrieri.length + out.plan.noi.length <= LOT_MAX);
    assert.ok(out.plan.noi.length <= NEW_MAX);
    assert.equal(out.plan.idNoi.length, out.plan.noi.length);
  }
  const text = execFileSync("node", ["tools/livrare.mjs", "--toate"], { cwd: REPO, encoding: "utf8" });
  assert.match(text, /^(Modul:|Nimic de făcut)/);
});

test("comanda: argument necunoscut → ieșire 2", () => {
  assert.throws(() => execFileSync("node", ["tools/livrare.mjs", "--nu-exista"], { cwd: REPO, stdio: "pipe" }), e => e.status === 2);
});
