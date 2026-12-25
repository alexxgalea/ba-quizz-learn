// Inlines CSS, data, explanations, glossary, tested kata solutions and app code into one self-contained page.
import fs from "node:fs";
import crypto from "node:crypto";
import { DATA_FILES, LIB_FILES, loadData, applyLotPatch, loadCode, buildExplanations, buildDesf, readDesfFiles } from "./lib.mjs";

const root = new URL("./", import.meta.url);
const read = p => fs.readFileSync(new URL(p, root), "utf8");
const { kataCode, skelCode } = loadCode(root);

// explanations (src/expl/*.md) and glossary (src/expl/glosar.md), checked against the questions
const P = loadData(root);
if (P.lotInfo.errors.length) throw new Error("loturi:\n" + P.lotInfo.errors.join("\n"));
const { expl, gloss, errors } = buildExplanations(root, P);
if (errors.length) throw new Error("explanations:\n" + errors.join("\n"));
const dz = buildDesf(P, readDesfFiles(root));
if (dz.errors.length) throw new Error("desfășurări:\n" + dz.errors.join("\n"));
const cap = s => s.replace(/^\p{Ll}/u, c => c.toUpperCase());
for (const x of Object.values(expl)) for (const k of Object.keys(x.gr)) x.gr[k] = cap(x.gr[k]);

// Loturile (src/loturi) nu sunt în fișierele de date: build-ul lipsește după ele aceeași funcție pe care o rulează Node (applyLotPatch), cu patch-ul calculat din dosar.
const data = DATA_FILES.map(f => read("./src/" + f)).join("\n") +
  "\n(" + applyLotPatch.toString() + ")(window.PREP, " + JSON.stringify(P.lotInfo.patch) + ");\n" +
  "\nwindow.PREP.kataCode = " + JSON.stringify(kataCode) + ";\n" +
  "window.PREP.skelCode = " + JSON.stringify(skelCode) + ";\n" +
  "window.PREP.expl = " + JSON.stringify(expl) + ";\n" +
  "window.PREP.gloss = " + JSON.stringify(gloss) + ";\n" +
  "window.PREP.desf = " + JSON.stringify(dz.desf) + ";\n";
// „Versiunea” afișată în ecranul Jarvis: un hash scurt al codului, ca să se vadă pe telefon dacă rulează varianta nouă (service worker-ul poate ține una veche în cache).
const appSrc = LIB_FILES.map(f => read("./src/" + f)).join("\n") + "\n" + read("./src/app.js");
const buildId = crypto.createHash("sha1").update(appSrc + data + read("./src/app.css")).digest("hex").slice(0, 7);
// Două variante ale aceluiași cod: în PWA progresul e un jurnal de încercări în IndexedDB; artifactul păstrează S în localStorage și în sincronizarea prin `window.claude`, ca până acum (vezi `JOURNAL` în app.js).
const appFor = journal => appSrc.replace("__BUILD__", buildId).replace("__JOURNAL__", journal ? "on" : "off");
const app = appFor(false), appPwa = appFor(true);

for (const [name, js] of [["data", data], ["app", app]]) if (/<\/script/i.test(js)) throw new Error("</script inside " + name);

const page = a => read("./src/shell.html")
  .replace("/*CSS*/", () => read("./src/app.css"))
  .replace("/*DATA*/", () => data)
  .replace("/*APP*/", () => a);
const html = page(app), htmlPwa = page(appPwa);

// PWA (dist/app): aceeași pagină ca document întreg, cu manifest, iconițe și service worker. Artifactul rămâne fără ele.
const split = htmlPwa.indexOf("</style>") + "</style>".length;
const pwaHtml = '<!doctype html>\n<html lang="ro">\n<head>\n<meta charset="utf-8">\n<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">\n<meta name="theme-color" content="#2c4fd3">\n' +
  '<link rel="manifest" href="manifest.webmanifest">\n<link rel="icon" href="icon-192.png">\n<meta name="apple-mobile-web-app-title" content="Apprep">\n<link rel="apple-touch-icon" href="icon-192.png">\n' + htmlPwa.slice(0, split) +
  '\n</head>\n<body>\n' + htmlPwa.slice(split) + '\n<script>if ("serviceWorker" in navigator) navigator.serviceWorker.register("sw.js").catch(function () {});</script>\n</body>\n</html>\n';
const manifest = { name: "Apprep", short_name: "Apprep", description: "Grile, carduri orale, Jarvis (interviu vorbit) și plan pe zile pentru backend Python și frontend React.", lang: "ro", start_url: "./", scope: "./", display: "standalone", orientation: "portrait",
  background_color: "#0e121a", theme_color: "#2c4fd3", icons: [192, 512].map(n => ({ src: "icon-" + n + ".png", sizes: n + "x" + n, type: "image/png", purpose: "any maskable" })) };
const appDir = new URL("./dist/app/", root);
fs.mkdirSync(appDir, { recursive: true });
fs.writeFileSync(new URL("index.html", appDir), pwaHtml);
fs.writeFileSync(new URL("manifest.webmanifest", appDir), JSON.stringify(manifest, null, 2) + "\n");
fs.writeFileSync(new URL("sw.js", appDir), read("./src/pwa/sw.js").replace("__CACHE__", "pregatire-" + crypto.createHash("sha1").update(pwaHtml).digest("hex").slice(0, 10)));
for (const n of [192, 512]) fs.copyFileSync(new URL("./src/pwa/icon-" + n + ".png", root), new URL("icon-" + n + ".png", appDir));

fs.mkdirSync(new URL("./dist/", root), { recursive: true });
fs.writeFileSync(new URL("./dist/pregatire-onapsis.html", root), html);
fs.writeFileSync(new URL("./dist/bundle-check.js", root), data + "\n" + app);
console.log("katas:", Object.keys(kataCode).join(","), "| schelete:", Object.keys(skelCode).length, "| explanations:", Object.keys(expl).length + "/" + P.mcq.length, "| terms:", gloss.length, "| desfășurări:", Object.keys(dz.desf).join(",") || "-", "| loturi:", P.lots.map(l => l.date).join(",") || "-",
  "| bytes:", Buffer.byteLength(html), "| title in first 8KB:", html.slice(0, 8192).includes("<title>"));
