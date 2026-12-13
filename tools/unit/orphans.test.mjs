// Progresul pe id-uri care nu mai există în date (grile dintr-un lot retras, carduri, schelete, kata-uri; spec grile-zilnice › Lotul › retragerea, tichetul 01).
// Jurnalul nu cunoaște catalogul: un eveniment pe un id orfan se păstrează cu totul (dacă lotul revine, progresul e la locul lui), nu schimbă nimic la itemii reali,
// trece prin export / import și prin sincronizare ca orice eveniment. Ce ține de catalog (scor, scadențe, plan, ecrane) e în `tools/test_orphans.py`.
import test from "node:test";
import assert from "node:assert/strict";
import { createRequire } from "node:module";
import { execFileSync } from "node:child_process";
import { mkdtempSync, writeFileSync, readFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { fakeServer } from "./fake_server.mjs";

const require_ = createRequire(import.meta.url);
const Journal = require_("../../src/journal.js"), JournalSync = require_("../../src/sync.js");
const ROOT = new URL("../../", import.meta.url).pathname;

const DAY = 86400000, T0 = 1_800_000_000_000;
const REAL = { q: "gil-01", q2: "gil-02", o: "o-gil-1", s: "s-gil-bq", k: "k1" };
const clockOf = (start = T0) => { const c = { t: start, now: () => c.t, tick(ms = 1000) { c.t += ms; return c.t; } }; return c; };
async function device(name, srv, clock = clockOf()) {
  const j = Journal.create({ device: name, clock: clock.now, store: Journal.memStore() });
  const sync = JournalSync.create({ journal: j, fetch: srv.fetch, link: () => ({ url: "https://fake.test", secret: srv.secret }), random: () => 0 });
  await j.load();
  return { name, clock, j, sync };
}
const ev = (d, e) => { d.clock.tick(); return d.j.append(e); };
const proj = d => JSON.parse(JSON.stringify(d.j.state()));

// Evenimentele itemilor reali: două răspunsuri la o grilă, una greșită, un card oral, un schelet, un kata, o sarcină bifată, o lecție, un rând de istoric.
function real(d) {
  ev(d, { type: "answer", form: "q", item: REAL.q, result: { ok: true } });
  ev(d, { type: "answer", form: "q", item: REAL.q, result: { ok: true } });
  ev(d, { type: "answer", form: "q", item: REAL.q2, result: { ok: false, pick: 2 } });
  ev(d, { type: "answer", form: "o", item: REAL.o, result: { p: 0.6, missed: [1], k: 3 }, text: "Un thread pool refolosește workerii." });
  ev(d, { type: "answer", form: "s", item: REAL.s, result: { p: 0.9 } });
  ev(d, { type: "answer", form: "k", item: REAL.k, result: { s: "solo" } });
  ev(d, { type: "plan", item: "g2026-12-14-sheet-gil", done: true });
  ev(d, { type: "lesson", item: "gil", n: 2 });
  ev(d, { type: "hist", row: { id: "h-real", ts: d.clock.t, kind: "mcq", mode: "smart", title: "Mix inteligent", n: 5, c: 3, dur: 300 } });
}
// Evenimentele unui lot retras: grile noi, un card, o întrebare deschisă, un schelet, un kata, sarcini de plan, o lecție, o ghicire, o reparație de gol, o sesiune de istoric.
function orphans(d) {
  for (const id of ["zz-99", "aio-77", "oop-99"]) {
    ev(d, { type: "answer", form: "q", item: id, result: { ok: true }, points: ["gil:1", "zz:3"] });
    ev(d, { type: "answer", form: "q", item: id, result: { ok: false, pick: 2 }, points: ["zz:1"] });
  }
  ev(d, { type: "answer", form: "x", item: "zz-88", result: { g: 2 } });
  ev(d, { type: "answer", form: "o", item: "o-zz-9", result: { p: 0.6, missed: [1], k: 3 }, text: "card orfan" });
  ev(d, { type: "answer", form: "s", item: "s-zz-nope", result: { p: 0.5 } });
  ev(d, { type: "answer", form: "k", item: "k99", result: { s: "redo" } });
  ev(d, { type: "guess", form: "q", item: "zz-99" });
  ev(d, { type: "gap", op: "fix", item: "o-zz-9", point: 0 });
  ev(d, { type: "plan", item: "g2026-12-14-kata-k99", done: true });
  ev(d, { type: "plan", item: "g2026-12-14-sheet-nomod", done: true });
  ev(d, { type: "plan", item: "g2026-12-14-lot-2026-12-01", done: true });
  ev(d, { type: "lesson", item: "nomod", n: 3 });
  ev(d, { type: "hist", row: { id: "h-orph", ts: d.clock.t, kind: "mcq", mode: "ids", title: "Lotul din 1 decembrie", n: 2, c: 1, dur: 60, ids: ["zz-99", "aio-77"] } });
}
const isOrphanKey = k => /^(zz-|aio-77|oop-99|o-zz|s-zz|k99)/.test(k) || /nomod|k99|lot-/.test(k);
const withoutOrphans = S => {
  const out = JSON.parse(JSON.stringify(S));
  for (const m of ["q", "o", "x", "k", "s", "p", "l"]) for (const k of Object.keys(out[m])) if (isOrphanKey(k)) delete out[m][k];
  out.h = out.h.filter(r => r.id !== "h-orph");
  return out;
};

test("orphan events change nothing for the real items: the projection minus the orphans is the projection without them", async () => {
  const a = await device("phone", fakeServer()), b = await device("phone", fakeServer(), clockOf());
  real(a); orphans(a);
  real(b);
  const S = proj(a);
  assert.deepEqual(withoutOrphans(S), proj(b), "same boxes, counts, timestamps (so same due dates and same daily portion) for what exists");
  for (const id of ["zz-99", "aio-77", "oop-99"]) assert.ok(S.q[id], "the orphan progress is kept in the state: " + id);
  assert.equal(S.q["zz-99"].b, 1, "the guess is applied to the orphan, the way the rules say");
  assert.ok(S.x["zz-88"] && S.o["o-zz-9"] && S.s["s-zz-nope"] && S.k.k99 && S.p["g2026-12-14-kata-k99"] && S.l.nomod && S.h.some(r => r.id === "h-orph"));
});

test("an old state with orphan entries imports into the journal and projects back to the same state (nothing is dropped on the way)", async () => {
  const a = await device("phone", fakeServer());
  real(a); orphans(a);
  const S = proj(a), b = await device("laptop", fakeServer());
  await b.j.importState(S);
  assert.deepEqual(proj(b), S);
});

test("the rules for an orphan are the rules for any item (Leitner box, rd, due timestamp are the same as for a real id)", async () => {
  const a = await device("phone", fakeServer());
  a.clock.t = T0 - 3 * DAY;
  for (const id of [REAL.q, "zz-99"]) ev(a, { type: "answer", form: "q", item: id, result: { ok: true } });
  a.clock.t = T0;
  for (const id of [REAL.q, "zz-99"]) ev(a, { type: "answer", form: "q", item: id, result: { ok: true } });
  const S = proj(a);
  assert.equal(S.q["zz-99"].b, S.q[REAL.q].b);
  assert.equal(S.q["zz-99"].rd, S.q[REAL.q].rd, "the same day-of-repeat mark");
  assert.equal(S.q["zz-99"].t - S.q[REAL.q].t, 1000, "timestamps follow the events (one tick apart)");
});

test("export keeps every orphan event and import brings them all back, with the same projection", async () => {
  const srv = fakeServer(), a = await device("phone", srv), b = await device("laptop", srv);
  real(a); orphans(a);
  const events = await a.j.events();
  const doc = Journal.exportDoc(events, { device: "phone" });
  assert.equal(doc.count, events.length);
  const exported = new Set(doc.events.map(e => e.item));
  for (const it of ["zz-99", "aio-77", "oop-99", "zz-88", "o-zz-9", "s-zz-nope", "k99", "g2026-12-14-kata-k99", "g2026-12-14-sheet-nomod", "nomod"]) assert.ok(exported.has(it), "exported: " + it);
  assert.ok(doc.events.some(e => e.type === "answer" && e.item === "zz-99" && Array.isArray(e.points) && e.points.includes("zz:3")), "the points of the orphan event are kept as they were");
  const parsed = Journal.parseExport(JSON.stringify(doc));
  const r = await b.j.merge(parsed.events);
  assert.equal(r.added, events.length);
  assert.deepEqual(proj(b), proj(a));
  assert.equal((await b.j.merge(parsed.events)).added, 0, "importing again adds nothing");
});

test("a retired lot that comes back finds its progress: new events on the same ids continue the old boxes", async () => {
  const a = await device("phone", fakeServer());
  ev(a, { type: "answer", form: "q", item: "zz-99", result: { ok: true } });
  ev(a, { type: "answer", form: "q", item: "zz-99", result: { ok: true } });
  const before = proj(a).q["zz-99"];
  assert.equal(before.b, 3);
  // (lotul e retras, apoi revine: jurnalul n-a văzut nimic) primul răspuns după întoarcere
  ev(a, { type: "answer", form: "q", item: "zz-99", result: { ok: true } });
  assert.equal(proj(a).q["zz-99"].b, 4);
  assert.equal(proj(a).q["zz-99"].n, 3);
});

test("sync carries orphan events like any others: no refusal, no stuck events, the other device gets them", async () => {
  const srv = fakeServer(), a = await device("phone", srv), b = await device("laptop", srv);
  real(a); orphans(a);
  const n = (await a.j.events()).length;
  await a.sync.syncNow();
  assert.equal(srv.events.length, n, "the server took all of them");
  const st = a.sync.status();
  assert.equal(st.state, "synced");
  assert.equal(st.unsent, 0);
  assert.equal(st.stuck, 0);
  assert.equal(srv.calls.filter(c => c.method === "POST" && c.url.endsWith("/events")).length, 1);
  await b.sync.syncNow();
  assert.equal(b.sync.status().state, "synced");
  assert.deepEqual(proj(b), proj(a), "the second device ends with the same state, orphans included");
  assert.deepEqual(srv.events.map(e => e.item).filter(Boolean).filter(i => i === "zz-99").length, 3, "orphan events were not altered or dropped on the way");
});

test("an orphan-only journal syncs and exports too", async () => {
  const srv = fakeServer(), a = await device("phone", srv);
  orphans(a);
  await a.sync.syncNow();
  assert.equal(a.sync.status().state, "synced");
  const doc = Journal.exportDoc(await a.j.events(), { device: "phone" });
  assert.equal(doc.count, srv.events.length);
});

test("the brief ignores orphan ids (export/make_brief.js on a journal export with orphan events)", async () => {
  const a = await device("phone", fakeServer());
  real(a); orphans(a);
  const dir = mkdtempSync(join(tmpdir(), "orph-"));
  const inp = join(dir, "jurnal.json"), out = join(dir, "brief.md");
  writeFileSync(inp, JSON.stringify(Journal.exportDoc(await a.j.events(), { device: "phone" })));
  execFileSync("node", [join(ROOT, "export/make_brief.js"), inp, out], { stdio: "pipe" });
  const text = readFileSync(out, "utf8");
  const section = t => t.split("Progresul de azi dimineață:")[1].split("\n\n")[0];
  assert.ok(text.length > 1000, "the brief was written");
  for (const id of ["zz-99", "aio-77", "oop-99", "o-zz-9", "s-zz-nope"]) assert.ok(!text.includes(id), "no orphan id in the brief: " + id);
  assert.ok(!/NaN/.test(section(text)), "no NaN in the progress section");
  // aceleași numere ca pe jurnalul fără orfani
  const b = await device("phone", fakeServer());
  real(b);
  const inp2 = join(dir, "jurnal2.json"), out2 = join(dir, "brief2.md");
  writeFileSync(inp2, JSON.stringify(Journal.exportDoc(await b.j.events(), { device: "phone" })));
  execFileSync("node", [join(ROOT, "export/make_brief.js"), inp2, out2], { stdio: "pipe" });
  assert.equal(section(text).replace(/Sesiunile pe module.*/s, ""), section(readFileSync(out2, "utf8")).replace(/Sesiunile pe module.*/s, ""));
  // și din exportul vechi al stării (progress.json), cu orfani în q și s
  const inp3 = join(dir, "progress.json"), out3 = join(dir, "brief3.md");
  writeFileSync(inp3, JSON.stringify(proj(a)));
  execFileSync("node", [join(ROOT, "export/make_brief.js"), inp3, out3], { stdio: "pipe" });
  const t3 = readFileSync(out3, "utf8");
  for (const id of ["zz-99", "aio-77", "oop-99", "s-zz-nope"]) assert.ok(!t3.includes(id), "no orphan id in the brief from a state export: " + id);
  assert.equal(section(t3).replace(/Sesiunile pe module.*/s, ""), section(readFileSync(out2, "utf8")).replace(/Sesiunile pe module.*/s, ""));
});

