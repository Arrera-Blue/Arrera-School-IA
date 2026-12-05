// Essai de la page de séance de l'essai de l'application (phase 7, étape 7.3) dans Chrome, en file:// : le consentement
// demandé, les 10 phrases du SUS mot pour mot, la partie de l'observateur, la reprise après un rechargement, le fichier
// enregistré, qu'accepte l'import (generateur/outils/essai_enseignant.py), la nouvelle séance qui efface tout ; aucune
// erreur JavaScript ni violation de CSP.
//
//     node tests/navigateur/essai_enseignant.mjs        (depuis Arrera-School-IA ; Node 22 ou plus, Google Chrome)
import { spawn, spawnSync } from "node:child_process";
import { mkdtempSync, writeFileSync, existsSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { pathToFileURL } from "node:url";

const CHROMES = ["/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", "/usr/bin/google-chrome",
  "/usr/bin/chromium", "/usr/bin/chromium-browser"];
const DEBOGAGE = 9336, dossier = mkdtempSync(join(tmpdir(), "essai-seance-"));
const python = existsSync(".venv/bin/python") ? ".venv/bin/python" : "python3";
const attendre = (ms) => new Promise((r) => setTimeout(r, ms));
const rendu = spawnSync(python, ["-c", `import sys, json
from generateur.outils import essai_enseignant as e
open(sys.argv[1], "w", encoding="utf-8").write(e.page())
print(json.dumps(e.SUS))`, join(dossier, "essai.html")], { encoding: "utf-8" });
if (rendu.status !== 0) { console.error(rendu.stderr); process.exit(1); }
const SUS = JSON.parse(rendu.stdout);
const URL = pathToFileURL(join(dossier, "essai.html")).href;

const chrome = spawn(CHROMES.find(existsSync), ["--headless=new", `--remote-debugging-port=${DEBOGAGE}`,
  `--user-data-dir=${join(dossier, "profil")}`, "--window-size=1100,1600", "about:blank"], { stdio: "ignore" });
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
const remplir = (sel, valeur) => js(`(() => { const c = document.querySelector(${JSON.stringify(sel)}); c.value = ${JSON.stringify(valeur)};
  c.dispatchEvent(new Event("input", { bubbles: true })); })()`);
try {
  await ouvrir();
  verifier("les 10 phrases du SUS, mot pour mot, et l'échelle de 1 à 5", await js(`(() => {
    const lignes = [...document.querySelectorAll("table.sus tbody th")].map((t) => t.textContent.slice(4));
    return JSON.stringify(lignes) === JSON.stringify(${JSON.stringify(SUS)}) && document.querySelectorAll("table.sus input").length === 50; })()`));
  await cliquer("#enregistrer");
  verifier("enregistrer sans consentement : la page le demande", (await js(`document.querySelector("#message").textContent`)) === "Il manque : Le consentement, en haut de la page.");
  await cliquer("#consentement");
  await remplir("#code", "e1");
  await cliquer('input[name=enseignant][value="oui"]');
  await cliquer('input[name=classes][value="CE2"]');
  await cliquer('input[name=anciennete][value="plus de 15 ans"]');
  for (const [t, minutes] of [["preparer", "4"], ["relire", "6.5"], ["essayer", "3"]]) {
    await cliquer(`input[name="reussite-${t}"][value="${t === "relire" ? "aide" : "seul"}"]`);
    await remplir(`input[name="minutes-${t}"]`, minutes);
  }
  await remplir('textarea[name="remarques-relire"]', "Le bouton Modifier ne se voyait pas.");
  await remplir("#exercices", "qcm-les-fractions-6e-20261206-101010\nqcm-le-vivant-cp-20261206-101500");
  for (let i = 1; i <= 9; i++) await cliquer(`input[name="sus-${i}"][value="${i % 2 ? 4 : 2}"]`);
  await cliquer("#enregistrer");
  verifier("une phrase du SUS oubliée : la page le dit", (await js(`document.querySelector("#message").textContent`)) === "Il manque : Le questionnaire : la phrase 10.");
  await cliquer('input[name="sus-10"][value="2"]');
  await cliquer('input[name=servirait][value="oui"]');
  await remplir("#habituelles", "30");
  await ouvrir();
  verifier("rechargée : tout est repris", await js(`document.querySelector("#code").value === "e1" && document.querySelector('input[name="sus-10"][value="2"]').checked
    && document.querySelector('textarea[name="remarques-relire"]').value.startsWith("Le bouton") && !document.querySelector("#si-enseignant").hidden`));
  await cliquer("#enregistrer");
  const seance = await js(`window.__derniereSeance`);
  verifier("la séance enregistrée", seance && seance.code === "E1" && seance.taches.relire.minutes === 6.5 && seance.exercices.length === 2
    && seance.sus.join("") === "4242424242" && seance.ouvertes.minutes_habituelles === 30);
  writeFileSync(join(dossier, "essai-E1.json"), JSON.stringify(seance));
  const lu = spawnSync(python, ["-c", `import json, sys
from generateur.outils import essai_enseignant as e
s = e.verifier(json.load(open(sys.argv[1])))
print(s["code"], e.score_sus(s["sus"]))`, join(dossier, "essai-E1.json")], { encoding: "utf-8" });
  verifier("l'import de Python accepte la séance : SUS 75", lu.status === 0 && lu.stdout.trim() === "E1 75.0", lu.stderr + lu.stdout);
  const image = await cdp("Page.captureScreenshot", { format: "png" });
  writeFileSync(join(dossier, "essai.png"), Buffer.from(image.result.data, "base64"));
  await js(`window.confirm = () => true`);
  await cliquer("#nouvelle");
  await ouvrir();
  verifier("nouvelle séance : la page est vide, même rechargée", await js(`document.querySelector("#code").value === "" && !document.querySelector("#consentement").checked
    && !document.querySelector("table.sus input:checked")`));
} catch (e) {
  verifier("parcours interrompu", false, e.message);
}
verifier("aucune erreur JavaScript ni violation de CSP", problemes.length === 0, problemes.join(" | "));
for (const r of resultats) console.log(`${r.ok ? "✔" : "✘"} ${r.nom}${r.ok || !r.detail ? "" : " — " + r.detail}`);
const ok = resultats.filter((r) => r.ok).length;
console.log(`\n${ok} contrôle(s) sur ${resultats.length} ; capture : ${join(dossier, "essai.png")}`);
process.exit(ok === resultats.length ? 0 : 1);
