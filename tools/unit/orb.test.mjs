// Pregătirea rezolvitorului orb (tools/orb.mjs; spec grile-zilnice › Poarta de judecată): promptul are doar întrebarea, codul și variantele amestecate;
// cheia arată litera variantei de la indexul 0. Lot fals într-o copie a repo-ului (tools/lot_fixture.mjs).
import test, { before, after } from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { spawnSync } from "node:child_process";
import { fileURLToPath } from "node:url";
import { loadData } from "../../lib.mjs";
import { REPO, copyRepo, sampleLot, writeFiles, LOT_DATE } from "../lot_fixture.mjs";
import { orbItems, shuffle, blindPrompt } from "../orb.mjs";

const ORB = fileURLToPath(new URL("../orb.mjs", import.meta.url));
let root;
before(() => { root = copyRepo(fs.mkdtempSync(path.join(os.tmpdir(), "orb-"))); writeFiles(root, sampleLot(loadData(REPO))); });
after(() => { if (root) fs.rmSync(root, { recursive: true, force: true }); });

test("shuffle: o permutare, determinată de sămânță, cu indexul 0 mutat", () => {
  for (const id of ["a-01", "b-02", "c-03", "d-04", "e-05", "f-06"]) {
    const o = shuffle(4, id);
    assert.deepEqual([...o].sort(), [0, 1, 2, 3]);
    assert.notEqual(o[0], 0);
    assert.deepEqual(shuffle(4, id), o);
  }
  assert.deepEqual([...shuffle(2, "x")].sort(), [0, 1]);
});

test("promptul rezolvitorului: întrebarea, codul și variantele cu litere; fără explicație, context, modul sau cheie", () => {
  const [it] = orbItems(root, LOT_DATE);
  const id = it.id;
  assert.ok(id);
  const lotP = loadData(new URL("file://" + root + path.sep));
  const q = lotP.mcq.find(x => x.id === id);
  assert.ok(it.prompt.includes(q.q));
  assert.ok(it.prompt.includes(q.code), "codul grilei e în prompt");
  for (const o of q.o) assert.ok(it.prompt.includes(o), "variantă lipsă: " + o);
  assert.match(it.prompt, /\nA\) /);
  assert.match(it.prompt, /\nD\) /);
  for (const secret of [q.e, "Context", "Varianta greșită", "Explicație", "Pe scurt"]) if (secret) assert.ok(!it.prompt.includes(secret), "prompt scurs: " + secret);
  assert.equal(it.prompt.includes("modulul"), false);
});

test("cheia e litera variantei corecte în ordinea amestecată", () => {
  const lotP = loadData(new URL("file://" + root + path.sep));
  for (const it of orbItems(root, LOT_DATE)) {
    const q = lotP.mcq.find(x => x.id === it.id);
    const at = "ABCD".indexOf(it.cheie);
    assert.equal(q.o[it.ordine[at]], q.o[q.a]);
    assert.ok(it.prompt.includes(it.cheie + ") " + q.o[0]));
    assert.notEqual(it.cheie, "A", "varianta corectă nu rămâne prima");
  }
});

test("blindPrompt: fără cod, nu apare blocul de cod", () => {
  const p = blindPrompt({ q: "Ce e?", o: ["x", "y"] }, [1, 0]);
  assert.ok(!p.includes("```"));
  assert.match(p, /A\) y\nB\) x/);
});

test("comanda: JSON pe grilele lotului; lot inexistent sau id străin → ieșire 2", () => {
  const ok = spawnSync("node", [ORB, LOT_DATE, "--root", root], { encoding: "utf8" });
  assert.equal(ok.status, 0, ok.stderr);
  const out = JSON.parse(ok.stdout);
  assert.equal(out.length, 1);
  assert.deepEqual(Object.keys(out[0]).sort(), ["cheie", "id", "ordine", "prompt"]);
  assert.equal(spawnSync("node", [ORB, "2030-01-01", "--root", root], { encoding: "utf8" }).status, 2);
  assert.equal(spawnSync("node", [ORB, LOT_DATE, "dj-01", "--root", root], { encoding: "utf8" }).status, 2, "dj-01 e o rescriere, nu o grilă nouă");
});
