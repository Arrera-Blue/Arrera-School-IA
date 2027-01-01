// La répétition d'une séance d'essai de l'application (phase 7, étape 7.4 ; docs/etapes/essai-enseignant-deroule.md) :
// les trois tâches du déroulé, **avec le vrai modèle**, sur une copie de la banque (rien ne touche la vraie) :
//   1. préparer des exercices avec des demandes écrites comme un enseignant (par défaut, trois demandes d'école) ;
//   2. relire le premier : régénérer la question 2 avec un motif, modifier la question 1, accepter ;
//   3. télécharger sa page et la faire comme un élève, au clavier, jusqu'au score ; se faire lire une question.
// Pour chaque demande : le chemin (programme ou modèle), la classe, la durée ; les attentes que verra l'enseignant.
// À lancer avant une séance, pour vérifier que tout marche sur ce Mac (le modèle se charge à la première demande).
//
//     node tests/navigateur/seance.mjs                                  (depuis Arrera-School-IA ; plusieurs minutes)
//     node tests/navigateur/seance.mjs --demande "…" [--demande "…"]    (ses propres demandes)
//
// Code de sortie : 0 si tous les contrôles passent, 1 sinon.
import { spawn } from "node:child_process";
import { mkdtempSync, writeFileSync, existsSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { pathToFileURL } from "node:url";

const CHROMES = ["/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", "/usr/bin/google-chrome",
  "/usr/bin/chromium", "/usr/bin/chromium-browser"];
const PORT = 8016, DEBOGAGE = 9337, BASE = `http://127.0.0.1:${PORT}/`;
const ESSAI = { identifiant: "essai", nom: "Essai navigateur", motDePasse: "essai du navigateur 2026" }; // serveur_copie.py
const dossier = mkdtempSync(join(tmpdir(), "repetition-seance-"));
const python = existsSync(".venv/bin/python") ? ".venv/bin/python" : "python3";
const attendre = (ms) => new Promise((r) => setTimeout(r, ms));
const DEMANDES = process.argv.flatMap((a, i, t) => (t[i - 1] === "--demande" ? [a] : []));
if (!DEMANDES.length) DEMANDES.push(
  "Un QCM de 5 questions sur le passé composé pour mes CE2",
  "Quelques questions sur ce dont une plante a besoin pour vivre, pour mes CE1",
  "Un petit QCM sur les dangers de la maison pour des CP");
const GENERATION_MAX = 6 * 60_000; // le modèle se charge à la première demande

const serveur = spawn(python, ["tests/navigateur/serveur_copie.py", dossier, String(PORT)], { stdio: "inherit" });
const chrome = spawn(CHROMES.find(existsSync), ["--headless=new", `--remote-debugging-port=${DEBOGAGE}`,
  `--user-data-dir=${join(dossier, "profil")}`, "--window-size=1280,1600", "about:blank"], { stdio: "ignore" });
const arreter = () => { chrome.kill(); serveur.kill(); };
process.on("exit", arreter);

async function prete(url) {
  for (let i = 0; i < 100; i++) { try { return await (await fetch(url)).json(); } catch { await attendre(200); } }
  throw new Error(`${url} ne répond pas`);
}
await prete(BASE + "api/types");
const page = (await prete(`http://127.0.0.1:${DEBOGAGE}/json`)).find((c) => c.type === "page");
const ws = new WebSocket(page.webSocketDebuggerUrl);
await new Promise((r) => ws.addEventListener("open", r));

let numero = 0;
const enAttente = new Map(), problemes = [];
ws.addEventListener("message", (m) => {
  const d = JSON.parse(m.data);
  if (d.id && enAttente.has(d.id)) { enAttente.get(d.id)(d); enAttente.delete(d.id); }
  if (d.method === "Runtime.exceptionThrown") problemes.push(`exception : ${d.params.exceptionDetails.exception?.description}`);
  if (d.method === "Log.entryAdded" && d.params.entry.level === "error" && !/status of 4(01|03|09|22|29)/.test(d.params.entry.text)) {
    problemes.push(`console : ${d.params.entry.text}`); // 401, 403, 409, 422, 429 : refus attendus, provoqués par l'essai
  }
});
const cdp = (method, params = {}) => new Promise((r) => {
  const id = ++numero; enAttente.set(id, r); ws.send(JSON.stringify({ id, method, params }));
});
async function js(expression) {
  const r = await cdp("Runtime.evaluate", { expression, awaitPromise: true, returnByValue: true });
  if (r.result.exceptionDetails) throw new Error(`${expression} → ${r.result.exceptionDetails.text}`);
  return r.result.result.value;
}
async function jusqua(expression, ms = 15000) {
  for (let t = 0; t < ms; t += 100) {
    try { if (await js(expression)) return; } catch { /* page en cours de rechargement */ }
    await attendre(100);
  }
  throw new Error(`délai dépassé : ${expression}`);
}
async function capture(nom) {
  const r = await cdp("Page.captureScreenshot", { format: "png" });
  writeFileSync(join(dossier, `${nom}.png`), Buffer.from(r.result.data, "base64"));
}
const aller = (chemin) => cdp("Page.navigate", { url: BASE + chemin });
const resultats = [];
const verifier = (nom, ok, detail = "") => resultats.push({ nom, ok: Boolean(ok), detail });
const saisir = (selecteur, valeur) => js(`(() => { const e = document.querySelector(${JSON.stringify(selecteur)});
  e.value = ${JSON.stringify(valeur)}; e.dispatchEvent(new Event("input", { bubbles: true })); })()`);

await cdp("Runtime.enable"); await cdp("Log.enable"); await cdp("Page.enable");
const statutApi = () => js(`fetch("/api/exercices").then((r) => r.status)`); // depuis la page, avec ses cookies
const cliquer = (selecteur) => js(`document.querySelector(${JSON.stringify(selecteur)}).click()`);
const secondes = (ms) => `${Math.round(ms / 1000)} s`;
const mesures = [];
// la page de l'élève : la voix (Piper, dans la page) et la synthèse du navigateur notent ce qu'on leur fait lire
await cdp("Page.addScriptToEvaluateOnNewDocument", { source: `(() => {
  if (location.protocol !== "file:") return;
  window.__lu = []; window.__joue = [];
  window.Audio = function () { const fin = []; const son = { src: "", addEventListener(t, f) { if (t === "ended") fin.push(f); },
    play() { window.__joue.push(son.src); setTimeout(() => fin.forEach((f) => f()), 1); return Promise.resolve(); }, pause() {} }; return son; };
  window.SpeechSynthesisUtterance = function (texte) { this.text = texte; };
  Object.defineProperty(window, "speechSynthesis", { value: { getVoices: () => [{ name: "Thomas", lang: "fr-FR", localService: true }],
    addEventListener() {}, removeEventListener() {}, speak: (u) => window.__lu.push(u.text), cancel() {} } });
})()` });
const TOUCHES = { 1: ["1", "Digit1", 49], Enter: ["Enter", "Enter", 13], l: ["l", "KeyL", 76] };
async function appuyer(nom) {
  const [key, code, windowsVirtualKeyCode] = TOUCHES[nom], text = key === "Enter" ? "\r" : key;
  await cdp("Input.dispatchKeyEvent", { type: "keyDown", key, code, windowsVirtualKeyCode, text });
  await cdp("Input.dispatchKeyEvent", { type: "keyUp", key, code, windowsVirtualKeyCode });
  await attendre(120);
}

try {
  await aller("");
  await jusqua(`!document.querySelector("#vue-connexion").hidden`);
  await saisir("#connexion-identifiant", ESSAI.identifiant);
  await saisir("#connexion-mot-de-passe", ESSAI.motDePasse);
  await cliquer("#btn-connexion");
  await jusqua(`!document.querySelector("#vue-generer").hidden && document.querySelector("#type").options.length > 0`);

  // tâche 1 : préparer un exercice, avec les mots d'un enseignant
  const faits = [];
  for (const [i, demande] of DEMANDES.entries()) {
    await aller("#/generer");
    await jusqua(`!document.querySelector("#vue-generer").hidden && document.querySelector("#type").options.length > 0`);
    await saisir("#phrase", demande);
    await js(`document.querySelector("#analyse-etat").textContent = ""`);
    let debut = Date.now();
    await cliquer("#btn-analyser");
    // attendre la fin de CETTE analyse : pendant « Analyse en cours… », le formulaire de la demande précédente reste
    // affiché, et « Générer » actif (un enseignant pressé générerait l'ancienne demande)
    await jusqua(`/^Analyse (terminée|impossible)/.test(document.querySelector("#analyse-etat").textContent)`, GENERATION_MAX);
    const analyse = Date.now() - debut;
    if (await js(`document.querySelector("#analyse-etat").textContent.startsWith("Analyse impossible")`)) {
      verifier(`tâche 1, demande ${i + 1} : l'analyse aboutit`, false, await js(`document.querySelector("#analyse-etat").textContent`));
      continue;
    }
    const champs = await js(`({ matiere: document.querySelector("#matiere").value, niveau: document.querySelector("#niveau").value,
      remarques: [...document.querySelectorAll("#remarques li")].map((l) => l.textContent.trim()) })`);
    debut = Date.now();
    await cliquer("#btn-generer");
    await jusqua(`(location.hash.startsWith("#/exercice/") && document.querySelectorAll("#ex-questions .question").length > 0)
      || !document.querySelector("#prog-erreur").hidden || !document.querySelector("#requete-erreur").hidden`, GENERATION_MAX);
    const duree = Date.now() - debut;
    if (!(await js(`location.hash.startsWith("#/exercice/")`))) {
      verifier(`tâche 1, demande ${i + 1} : la génération aboutit`, false,
        await js(`(document.querySelector("#prog-erreur").textContent || document.querySelector("#requete-erreur").textContent).trim()`));
      await capture(`1-echec-${i + 1}`);
      continue;
    }
    const ident = await js(`location.hash.slice("#/exercice/".length)`);
    const x = await js(`fetch("/api/exercices/${ident}").then((r) => r.json())`);
    const ex = x.exercice || x, meta = ex.meta || {};
    faits.push(ident);
    mesures.push(`« ${demande} » : ${champs.matiere}, ${champs.niveau} ; ${meta.origine === "procedural" ? "le programme" : "le modèle"} ; `
      + `${ex.questions.length} questions ; analyse ${secondes(analyse)}, génération ${secondes(duree)} ; « ${ex.titre} »`
      + (champs.remarques.length ? ` ; remarques : ${champs.remarques.join(" / ")}` : ""));
    verifier(`tâche 1, demande ${i + 1} : un exercice à relire (${secondes(analyse + duree)})`, ex.questions.length > 0, ident);
    await capture(`1-relecture-${i + 1}`);
  }
  if (!faits.length) throw new Error("aucun exercice : les tâches 2 et 3 ne peuvent pas se faire");

  // tâche 2 : relire le premier ; régénérer la question 2 avec un motif ; modifier la question 1 ; accepter
  const ident = faits[0];
  await aller(`#/exercice/${ident}`);
  // l'exercice chargé (et pas l'affichage de celui qu'on quitte) : son lien de téléchargement, les décisions permises
  await jusqua(`document.querySelector("#btn-telecharger").getAttribute("href") === "/api/exercices/${ident}/telecharger"
    && !document.querySelector("#btn-accepter").disabled && document.querySelector("#question-2 .regenerer")`);
  const q2 = `[document.querySelector("#question-2 .enonce").textContent, ...[...document.querySelectorAll("#question-2 .propositions li")]
    .map((l) => l.textContent)].join(" | ")`; // l'énoncé et les propositions : régénérée, la question peut garder son énoncé
  const avant = await js(q2);
  await cliquer("#question-2 .regenerer");
  await jusqua(`document.querySelector("#dialogue").open`);
  await saisir("#dialogue-motif", "Trop facile pour ma classe.");
  let debut = Date.now();
  await cliquer("#dialogue-ok");
  await jusqua(`document.querySelector("#ex-message").textContent.includes("remplacée")
    || /impossible|interrompu|annulée/.test(document.querySelector("#ex-regeneration").textContent + document.querySelector("#ex-message").textContent)`, GENERATION_MAX);
  const regeneration = Date.now() - debut;
  // l'exercice réaffiché, les boutons des questions de nouveau actifs
  await jusqua(`document.querySelector("#ex-regeneration").hidden && document.querySelector("#question-1 .modifier")
    && !document.querySelector("#question-1 .modifier").disabled`);
  const apres = await js(q2);
  verifier(`tâche 2 : la question 2 régénérée (${secondes(regeneration)})`,
    (await js(`document.querySelector("#ex-message").textContent`)).includes("remplacée") && apres !== avant,
    `${await js(`document.querySelector("#ex-message").textContent`)} ; avant : ${avant} ; après : ${apres}`);
  mesures.push(`régénérer une question : ${secondes(regeneration)}`);
  await cliquer("#question-1 .modifier");
  await jusqua(`document.querySelector("#question-1 form.edition")`);
  await js(`(() => { const f = document.querySelector("#question-1 form.edition");
    f.querySelector("textarea[id^=edit-explication]").value += " (relu en classe)"; f.requestSubmit(); })()`);
  await jusqua(`document.querySelector("#ex-message").textContent.includes("modifiée")`);
  verifier("tâche 2 : la question 1 modifiée à la main", await js(`document.querySelector("#question-1 .badges").textContent.includes("modifiée à la main")`));
  await cliquer("#btn-accepter");
  await jusqua(`document.querySelector("#ex-statut").textContent === "Accepté"`);
  verifier("tâche 2 : l'exercice accepté", true);
  await capture("2-accepte");
  verifier("tâche 3 : « Télécharger le fichier HTML » est rangé dans le menu « ⋯ » (à savoir pour l'observateur)",
    await js(`document.querySelector("#btn-telecharger").closest("details.plus") !== null`));

  // tâche 3 : la page de l'exercice, faite comme un élève, au clavier
  const html = await js(`fetch(document.querySelector("#btn-telecharger").href).then((r) => r.text())`);
  writeFileSync(join(dossier, `${ident}.html`), html);
  await cdp("Page.navigate", { url: pathToFileURL(join(dossier, `${ident}.html`)).href });
  await jusqua(`document.readyState === "complete" && document.querySelector(".question")`);
  if (await js(`!!document.querySelector("#ecran-depart") && !document.querySelector("#ecran-depart").hidden`)) await appuyer("Enter");
  await jusqua(`[...document.querySelectorAll(".question")].some((q) => !q.hidden)`);
  await appuyer("l");
  await attendre(300);
  verifier("tâche 3 : une question lue à voix haute (L)", await js(`window.__joue.length + window.__lu.length > 0`),
    await js(`JSON.stringify({ voix: window.__joue.length, navigateur: window.__lu.length })`));
  const n = await js(`document.querySelectorAll(".question").length`);
  const visible = `[...document.querySelectorAll(".question")].findIndex((q) => !q.hidden)`;
  for (let q = 0; q < n; q++) {
    await jusqua(`${visible} === ${q}`);
    await attendre(800); // le temps d'un élève : l'animation de la question finie
    await appuyer("1");
    await appuyer("Enter");
    await jusqua(`!document.querySelector("#verdict").hidden`);
    await attendre(400);
    await appuyer("Enter");
  }
  await jusqua(`!document.querySelector("#ecran-fin").hidden`);
  verifier(`tâche 3 : l'exercice fait jusqu'au bout (${n} questions)`, true, await js(`document.querySelector("#score").textContent.trim()`));
  await capture("3-fin");
} catch (e) {
  verifier("répétition interrompue", false, e.message);
}
verifier("aucune erreur JavaScript ni violation de CSP", problemes.length === 0, problemes.join(" | "));
for (const r of resultats) console.log(`${r.ok ? "✔" : "✘"} ${r.nom}${r.ok || !r.detail ? "" : " — " + r.detail}`);
console.log("\nCe que verra l'enseignant :\n" + mesures.map((m) => `- ${m}`).join("\n"));
const ok = resultats.filter((r) => r.ok).length;
console.log(`\n${ok} contrôle(s) sur ${resultats.length} ; captures et copie de la banque : ${dossier}`);
process.exit(ok === resultats.length ? 0 : 1);
