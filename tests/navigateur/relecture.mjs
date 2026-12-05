// Essai de la page de relecture des personnes extérieures (phase 7, étape 7.2) dans Chrome, en file:// : le profil, les
// avis, la reprise après un rechargement (les réponses restent dans le navigateur), le fichier enregistré, qu'accepte
// l'import (generateur/outils/relecture_externe.py) ; un texte d'exercice piégé reste du texte ; aucune erreur
// JavaScript ni violation de CSP.
//
//     node tests/navigateur/relecture.mjs        (depuis Arrera-School-IA ; Node 22 ou plus, Google Chrome)
import { spawn, spawnSync } from "node:child_process";
import { mkdtempSync, writeFileSync, existsSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { pathToFileURL } from "node:url";

const CHROMES = ["/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", "/usr/bin/google-chrome",
  "/usr/bin/chromium", "/usr/bin/chromium-browser"];
const DEBOGAGE = 9335, dossier = mkdtempSync(join(tmpdir(), "essai-relecture-"));
const python = existsSync(".venv/bin/python") ? ".venv/bin/python" : "python3";
const attendre = (ms) => new Promise((r) => setTimeout(r, ms));
const PIEGE = '<img src=x onerror="window.__pirate=1">';
const q = (enonce) => ({ enonce, propositions: ["un", "deux", "trois", "quatre"], bonne: 2, explication: "Parce que." });
const exercices = [{ id: "R01", demande: "les couleurs en anglais pour des CE2", classe: "CE2", questions: [q("Que veut dire « red » ?")] },
  { id: "R02", demande: PIEGE, classe: "CE1", questions: [q(PIEGE), q("Deuxième question ?")] }];
writeFileSync(join(dossier, "exercices.json"), JSON.stringify(exercices));
const rendu = spawnSync(python, ["-c", `import json, sys
from generateur.outils import relecture_externe as r
open(sys.argv[2], "w", encoding="utf-8").write(r.page(json.load(open(sys.argv[1], encoding="utf-8"))))`,
  join(dossier, "exercices.json"), join(dossier, "relecture.html")], { encoding: "utf-8" });
if (rendu.status !== 0) { console.error(rendu.stderr); process.exit(1); }
const URL = pathToFileURL(join(dossier, "relecture.html")).href;

const chrome = spawn(CHROMES.find(existsSync), ["--headless=new", `--remote-debugging-port=${DEBOGAGE}`,
  `--user-data-dir=${join(dossier, "profil")}`, "--window-size=1100,1400", "about:blank"], { stdio: "ignore" });
process.on("exit", () => chrome.kill());
let liste;
for (let i = 0; i < 100 && !liste; i++) { try { liste = await (await fetch(`http://127.0.0.1:${DEBOGAGE}/json`)).json(); } catch { await attendre(200); } }
const ws = new WebSocket(liste.find((c) => c.type === "page").webSocketDebuggerUrl);
await new Promise((r) => ws.addEventListener("open", r));
let numero = 0;
const enAttente = new Map(), problemes = [], resultats = [];
ws.addEventListener("message", (m) => {
  const d = JSON.parse(m.data);
  if (d.id && enAttente.has(d.id)) { enAttente.get(d.id)(d); enAttente.delete(d.id); }
  if (d.method === "Runtime.exceptionThrown") problemes.push(`exception : ${d.params.exceptionDetails.exception?.description}`);
  if (d.method === "Log.entryAdded" && d.params.entry.level === "error") problemes.push(`console : ${d.params.entry.text}`);
});
const cdp = (method, params = {}) => new Promise((r) => { const id = ++numero; enAttente.set(id, r); ws.send(JSON.stringify({ id, method, params })); });
async function js(expression) {
  const r = await cdp("Runtime.evaluate", { expression, awaitPromise: true, returnByValue: true });
  if (r.result.exceptionDetails) throw new Error(`${expression} → ${r.result.exceptionDetails.text}`);
  return r.result.result.value;
}
const verifier = (nom, ok, detail = "") => resultats.push({ nom, ok: Boolean(ok), detail });
async function ouvrir() {
  await cdp("Page.navigate", { url: URL });
  for (let i = 0; i < 50 && !(await js(`document.readyState === "complete"`).catch(() => false)); i++) await attendre(100);
}
const cliquer = (sel) => js(`document.querySelector(${JSON.stringify(sel)}).click()`);

await cdp("Runtime.enable"); await cdp("Log.enable"); await cdp("Page.enable");
try {
  await ouvrir();
  verifier("la page : deux exercices, la bonne réponse annoncée marquée", await js(`document.querySelectorAll("section.carte").length === 2
    && document.querySelector("#R01 .bonne").textContent === "trois  ✔ (bonne réponse annoncée)"`));
  verifier("un texte d'exercice piégé reste du texte", await js(`!window.__pirate && !document.querySelector("#R02 img")
    && document.querySelector("#R02 .enonce").textContent.includes("<img")`));
  await cliquer("#enregistrer");
  verifier("enregistrer sans code : la page le demande", (await js(`document.querySelector("#message").textContent`)).startsWith("Indiquez d'abord votre code"));
  await js(`(() => { const c = document.querySelector("#code"); c.value = "r1"; c.dispatchEvent(new Event("input")); })()`);
  await cliquer('input[name=enseignant][value="oui"]');
  verifier("enseignant : les classes et l'ancienneté apparaissent", await js(`!document.querySelector("#si-enseignant").hidden`));
  await cliquer('input[name=classes][value="CE1"]');
  await cliquer('input[name=anciennete][value="5 à 15 ans"]');
  await cliquer('input[name="avis-R01"][value="tel_quel"]');
  verifier("« tel quel » : pas de motifs à cocher", await js(`document.querySelector("#R01 .motifs").hidden`));
  await cliquer('input[name="avis-R02"][value="non"]');
  verifier("« non » : les motifs à cocher", await js(`!document.querySelector("#R02 .motifs").hidden`));
  await cliquer('input[name="motifs-R02"][value="plusieurs_justes"]');
  await js(`(() => { const z = document.querySelector('textarea[name="commentaire-R02"]'); z.value = "Deux réponses justes."; z.dispatchEvent(new Event("input")); })()`);
  verifier("l'avancement : 2 sur 2", (await js(`document.querySelector("#avancement").textContent`)) === "2 exercice(s) relu(s) sur 2");
  await ouvrir();
  verifier("rechargée : le profil et les avis sont repris", await js(`document.querySelector("#code").value === "R1"
    && document.querySelector('input[name="avis-R02"][value="non"]').checked
    && document.querySelector('input[name="motifs-R02"][value="plusieurs_justes"]').checked
    && document.querySelector('textarea[name="commentaire-R02"]').value === "Deux réponses justes."`));
  await cliquer("#enregistrer-bas");
  const fichier = await js(`window.__dernierFichier`);
  verifier("le fichier : le code, le profil, les deux avis", fichier && fichier.code === "R1" && fichier.profil.enseignant === true
    && fichier.reponses.R02.motifs[0] === "plusieurs_justes" && (await js(`document.querySelector("#message").textContent`)).includes("Merci"));
  writeFileSync(join(dossier, "relecture-R1.json"), JSON.stringify(fichier));
  const lu = spawnSync(python, ["-c", `import json, sys
from generateur.outils import relecture_externe as r
print(r.verifier(json.load(open(sys.argv[1])), {"R01", "R02"})["code"])`, join(dossier, "relecture-R1.json")], { encoding: "utf-8" });
  verifier("l'import de Python accepte le fichier", lu.status === 0 && lu.stdout.trim() === "R1", lu.stderr);
  const image = await cdp("Page.captureScreenshot", { format: "png" });
  writeFileSync(join(dossier, "relecture.png"), Buffer.from(image.result.data, "base64"));
} catch (e) {
  verifier("parcours interrompu", false, e.message);
}
verifier("aucune erreur JavaScript ni violation de CSP", problemes.length === 0, problemes.join(" | "));
for (const r of resultats) console.log(`${r.ok ? "✔" : "✘"} ${r.nom}${r.ok || !r.detail ? "" : " — " + r.detail}`);
const ok = resultats.filter((r) => r.ok).length;
console.log(`\n${ok} contrôle(s) sur ${resultats.length} ; capture : ${join(dossier, "relecture.png")}`);
process.exit(ok === resultats.length ? 0 : 1);
