// node tools/lotids.mjs <modul> [n]  → următoarele n id-uri libere (implicit 1) pentru grile noi dintr-un lot: după datele de bază, loturi și src/loturi/registru.json (lotul retras rămâne în registru).
import { loadData, nextLotIds } from "../lib.mjs";

const [m, n = "1"] = process.argv.slice(2);
if (!m) { console.error("folosire: node tools/lotids.mjs <modul> [n]"); process.exit(1); }
const P = loadData(new URL("../", import.meta.url));
if (!P.modules.some(x => x.id === m)) { console.error("modul necunoscut: " + m); process.exit(1); }
console.log(nextLotIds(P, m, +n).join("\n"));
