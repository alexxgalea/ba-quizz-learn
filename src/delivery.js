// ServerDelivery: comutatorul livrării zilnice de grile (grile-zilnice, tichetul 07; ADR 0007), pe server.
// `GET /delivery` citește starea `{ on, last_batch, pending }` (`pending` = lotul care așteaptă răspuns: `{ date, pr, left, total, reminders }`, sau null), `POST /delivery` cu `{ on }` o schimbă (doar contul lui Alex; același comutator merge
// din Telegram, cu /opreste și /porneste). Adresa și secretul vin de la `ServerConn` (`env.conn`, nu se țin aici); starea nu se păstrează
// nicăieri în aplicație (nu intră în S, în jurnal, în export sau în brief): ecranul o citește de la server de fiecare dată.
// Mic și fără importuri: `fetch` și legătura se primesc prin `create`. În pagină e o declarație globală, în Node un modul.
const ServerDelivery = (() => {
  const err = code => Object.assign(new Error(code), { code });
  const MSG = {
    nokey: "Adaugă mai întâi serverul, în cardul „Serverul”.",
    network: "Nu am ajuns la server. Verifică semnalul și încearcă din nou.",
    auth: "Serverul a refuzat secretul. Verifică-l în cardul „Serverul”.",
    forbidden: "Doar contul lui Alex poate schimba livrarea.",
    old: "Serverul nu știe încă de livrarea zilnică. Lansează-l din nou.",
    server: "Serverul nu a răspuns bine. Încearcă din nou peste puțin.",
    format: "Serverul a răspuns altfel decât mă așteptam."
  };
  const errorText = code => MSG[code] || "Nu a mers. Încearcă din nou.";

  const isDate = x => typeof x === "string" && /^\d{4}-\d{2}-\d{2}$/.test(x);
  const isCount = x => Number.isInteger(x) && x >= 0;
  // Lotul în așteptare valid (tichetul 09) sau null; `undefined` pentru o formă stricată (un server mai vechi nu trimite câmpul: null).
  function cleanPending(p) {
    if (p == null) return null;
    if (typeof p !== "object" || !isDate(p.date) || !Number.isInteger(p.pr) || p.pr < 1) return undefined;
    if (!isCount(p.left) || !isCount(p.total) || p.left > p.total || !isCount(p.reminders)) return undefined;
    return { date: p.date, pr: p.pr, left: p.left, total: p.total, reminders: p.reminders };
  }
  // Starea validă (`on` boolean, `last_batch` dată AAAA-LL-ZZ sau null, `pending` lot sau null) sau null.
  function clean(j) {
    if (!j || typeof j.on !== "boolean") return null;
    const lb = j.last_batch == null ? null : j.last_batch;
    if (lb !== null && !isDate(lb)) return null;
    const pending = cleanPending(j.pending);
    if (pending === undefined) return null;
    return { on: j.on, last_batch: lb, pending };
  }

  function create(env) {
    async function call(method, body) {
      const cfg = env.conn.valid();
      if (!cfg) throw err("nokey");
      const init = { method, headers: { authorization: "Bearer " + cfg.secret } };
      if (body) { init.headers["Content-Type"] = "application/json"; init.body = JSON.stringify(body); }
      let r;
      try { r = await env.fetch(cfg.url + "/delivery", init); } catch (e) { throw err("network"); }
      if (r.status === 401) throw err("auth");
      if (r.status === 403) throw err("forbidden");
      if (r.status === 404) throw err("old");
      if (!r.ok) throw err(r.status >= 500 ? "server" : "format");
      let j = null;
      try { j = await r.json(); } catch (e) { /* corp stricat: format */ }
      const st = clean(j);
      if (!st) throw err("format");
      return st;
    }
    return {
      get: () => call("GET"),
      set(on) { if (typeof on !== "boolean") return Promise.reject(err("format")); return call("POST", { on }); }
    };
  }

  return { create, errorText };
})();
if (typeof module !== "undefined" && module.exports) module.exports = ServerDelivery;
