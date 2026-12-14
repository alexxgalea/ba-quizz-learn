import test from "node:test";
import assert from "node:assert/strict";
import { createRequire } from "node:module";

const require = createRequire(import.meta.url);
const ServerDelivery = require("../../src/delivery.js");
const ServerConn = require("../../src/server_conn.js");

const memStore = () => { const m = {}; return { getItem: k => (k in m ? m[k] : null), setItem: (k, v) => { m[k] = String(v); }, removeItem: k => { delete m[k]; } }; };
function fakeFetch(reply) {
  const f = { calls: [] };
  f.fetch = async (url, init) => {
    f.calls.push({ url, init });
    const r = typeof reply === "function" ? reply(url, init) : reply;
    if (r instanceof Error) throw r;
    return { ok: r.status >= 200 && r.status < 300, status: r.status, json: async () => { if (r.bad) throw new Error("bad json"); return r.body; } };
  };
  return f;
}
const setup = (reply, configured = true) => {
  const conn = ServerConn.create(memStore());
  if (configured) conn.set({ url: "https://srv.example", secret: "alex-secret-for-tests-0123456789abcdef" });
  const f = fakeFetch(reply);
  return { f, d: ServerDelivery.create({ conn, fetch: f.fetch }) };
};
const code = p => p.then(() => null, e => e.code);

test("get: GET /delivery with the secret; the state comes back as it is", async () => {
  const { d, f } = setup({ status: 200, body: { on: true, last_batch: "2026-12-14" } });
  assert.deepEqual(await d.get(), { on: true, last_batch: "2026-12-14", pending: null });
  assert.equal(f.calls[0].url, "https://srv.example/delivery");
  assert.equal(f.calls[0].init.method, "GET");
  assert.equal(f.calls[0].init.headers.authorization, "Bearer alex-secret-for-tests-0123456789abcdef");
});

test("a state without a batch date keeps last_batch null", async () => {
  const { d } = setup({ status: 200, body: { on: false } });
  assert.deepEqual(await d.get(), { on: false, last_batch: null, pending: null });
});

test("a pending batch comes back with its date, PR, undecided count and reminders", async () => {
  const pending = { date: "2026-12-14", pr: 42, left: 2, total: 3, reminders: 1 };
  const { d } = setup({ status: 200, body: { on: true, last_batch: "2026-12-14", pending } });
  assert.deepEqual(await d.get(), { on: true, last_batch: "2026-12-14", pending });
});

test("pending null (or absent, from an older server) means no batch is waiting", async () => {
  assert.equal((await setup({ status: 200, body: { on: true, last_batch: null, pending: null } }).d.get()).pending, null);
  assert.equal((await setup({ status: 200, body: { on: true, last_batch: null } }).d.get()).pending, null);
});

test("a malformed pending batch is a format error, not shown", async () => {
  const bad = [{ date: "ieri", pr: 1, left: 1, total: 1, reminders: 0 }, { date: "2026-12-14", pr: "x", left: 1, total: 1, reminders: 0 }, { date: "2026-12-14", pr: 1, left: 2, total: 1, reminders: 0 }, { date: "2026-12-14", pr: 1, left: 1, total: 1, reminders: -1 }, "lot", 7];
  for (const pending of bad) assert.equal(await code(setup({ status: 200, body: { on: true, last_batch: null, pending } }).d.get()), "format", JSON.stringify(pending));
});

test("set: POST /delivery with {on} and the secret; the answer is the new state", async () => {
  const { d, f } = setup({ status: 200, body: { on: false, last_batch: null } });
  assert.deepEqual(await d.set(false), { on: false, last_batch: null, pending: null });
  const c = f.calls[0];
  assert.equal(c.url, "https://srv.example/delivery");
  assert.equal(c.init.method, "POST");
  assert.deepEqual(JSON.parse(c.init.body), { on: false });
  assert.equal(c.init.headers["Content-Type"], "application/json");
  assert.equal(c.init.headers.authorization, "Bearer alex-secret-for-tests-0123456789abcdef");
});

test("errors: no server → nokey (no request), 401 → auth, 403 → forbidden, 404 → old, 5xx → server, network, bad body → format", async () => {
  const none = setup({ status: 200, body: {} }, false);
  assert.equal(await code(none.d.get()), "nokey");
  assert.equal(none.f.calls.length, 0);
  assert.equal(await code(setup({ status: 401, body: {} }).d.get()), "auth");
  assert.equal(await code(setup({ status: 403, body: {} }).d.get()), "forbidden");
  assert.equal(await code(setup({ status: 404, body: {} }).d.set(true)), "old");
  assert.equal(await code(setup({ status: 502, body: {} }).d.get()), "server");
  assert.equal(await code(setup(new TypeError("Failed to fetch")).d.get()), "network");
  assert.equal(await code(setup({ status: 200, body: { on: "yes" } }).d.get()), "format");
  assert.equal(await code(setup({ status: 200, body: null }).d.get()), "format");
  assert.equal(await code(setup({ status: 200, bad: true }).d.get()), "format");
});

test("a state with a malformed date is a format error, not shown", async () => {
  assert.equal(await code(setup({ status: 200, body: { on: true, last_batch: "ieri" } }).d.get()), "format");
});

test("set refuses a non-boolean before any request", async () => {
  const { d, f } = setup({ status: 200, body: { on: true } });
  assert.equal(await code(d.set("yes")), "format");
  assert.equal(f.calls.length, 0);
});

test("labels: the Romanian text of every error", () => {
  for (const c of ["nokey", "network", "auth", "forbidden", "old", "server", "format"]) assert.ok(ServerDelivery.errorText(c).length > 10, c);
  assert.ok(ServerDelivery.errorText("necunoscut").length > 10);
});
