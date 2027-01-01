// Le critère de fin du lot A1 (docs/Lots-A/lot-A1-demande-par-selections.md §4), dans Chrome, piloté comme essai.mjs :
//
//     node tests/navigateur/critere_a1.mjs          (depuis Arrera-School-IA ; Node 22 ou plus, Google Chrome)
//
// Les 20 demandes du critère du lot 9 et les 10 premières du lot 5 (les maths du cycle 2), chacune faite deux fois :
//   1. par les listes seules : la classe, la matière et le nombre de questions que dit la demande, la notion qu'elle
//      veut (celle du critère de son lot) ; « Autre notion… » et ses mots si les listes ne l'ont pas ;
//   2. par la phrase seule, l'ancien chemin : l'analyse remplit les listes, « Générer » sans rien toucher ; ce qui part
//      doit être la demande de l'ancien formulaire (la notion de la phrase, sans générateur).
// Puis les 6 demandes du lot 9 qui partent au modèle, par « Autre notion… » et par la phrase.
// Deux exercices d'une même demande doivent venir du même générateur, avec les mêmes notions, les mêmes genres et les
// mêmes critères de tirage ; s'ils diffèrent et que la phrase avait un objectif deviné, les listes sont refaites avec cet
// objectif choisi (3e passage).
//
// Sur une copie de la banque, dans les conditions des tests des critères (serveur_copie.py --maquette : le modèle
// factice, l'analyse par les règles). Les tables de l'enseignant, telles qu'il les a relues. Résultat : le tableau
// ci-dessous et sortie/critere-a1/resultats.json. Code de sortie : 0 si toutes les demandes passent, 1 sinon.
import { spawn, spawnSync } from "node:child_process";
import { mkdtempSync, mkdirSync, writeFileSync, existsSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";

const CHROMES = ["/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", "/usr/bin/google-chrome",
  "/usr/bin/chromium", "/usr/bin/chromium-browser"];
const PORT = 8032, DEBOGAGE = 9353, BASE = `http://127.0.0.1:${PORT}/`;
const ESSAI = { identifiant: "essai", motDePasse: "essai du navigateur 2026" }; // serveur_copie.py
const dossier = mkdtempSync(join(tmpdir(), "critere-a1-"));
const python = existsSync(".venv/bin/python") ? ".venv/bin/python" : "python3";
const attendre = (ms) => new Promise((r) => setTimeout(r, ms));

// les demandes, lues dans les tests des critères des lots 9 et 5 ; la classe, la matière et le nombre de questions de
// chacune, tels que la phrase les dit (la lecture par les règles) ; le texte libre : la demande sans sa classe
const lues = spawnSync(python, ["-c", `
import json, re, sys
sys.path.insert(0, "tests")
import test_critere_lot_5 as c5, test_critere_lot_9 as c9
from generateur.moteur import analyse
libre = lambda p: re.sub(r",?\\s*(?:(?:pour (?:des|mes)|au|en) )?(?:CP|CE1|CE2|CM1|CM2)\\b.*$", "", p)
sortie = []
for lot, demandes, attendus in ((9, c9.DEMANDES, c9.ATTENDU), (5, c5.DEMANDES[:10], c5.ATTENDU[:10])):
    for d, (g, t) in zip(demandes, attendus):
        r = analyse.analyser(d["phrase"]).requete
        sortie.append({"lot": lot, "phrase": d["phrase"], "niveau": r["niveau"], "matiere": r["matiere"],
                       "nb": r["nb_questions"], "generateur": g, "precisions": t, "libre": libre(d["phrase"])})
for phrase in c9.AU_MODELE:
    r = analyse.analyser(phrase).requete
    sortie.append({"lot": 9, "phrase": phrase, "niveau": r["niveau"], "matiere": r["matiere"] or "francais",
                   "nb": r["nb_questions"], "generateur": None, "precisions": [], "libre": libre(phrase)})
print(json.dumps(sortie, ensure_ascii=False))
`], { encoding: "utf-8" });
if (lues.status !== 0) throw new Error(lues.stderr);
const DEMANDES = JSON.parse(lues.stdout.trim().split("\n").at(-1));

const serveur = spawn(python, ["tests/navigateur/serveur_copie.py", dossier, String(PORT), "--maquette"], { stdio: "inherit" });
const chrome = spawn(CHROMES.find(existsSync), ["--headless=new", `--remote-debugging-port=${DEBOGAGE}`,
  `--user-data-dir=${join(dossier, "profil")}`, "--window-size=1280,1600", "about:blank"], { stdio: "ignore" });
process.on("exit", () => { chrome.kill(); serveur.kill(); });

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
});
// chaque appel a son délai : un appel resté sans réponse arrête le critère, au lieu de l'attendre sans fin
const cdp = (method, params = {}) => new Promise((r, refus) => {
  const id = ++numero;
  const delai = setTimeout(() => { enAttente.delete(id); refus(new Error(`${method} : pas de réponse de Chrome en 60 s`)); }, 60000);
  enAttente.set(id, (d) => { clearTimeout(delai); r(d); });
  ws.send(JSON.stringify({ id, method, params }));
});
async function js(expression) {
  const r = await cdp("Runtime.evaluate", { expression, awaitPromise: true, returnByValue: true });
  if (r.result.exceptionDetails) throw new Error(`${expression} → ${r.result.exceptionDetails.text}`);
  return r.result.result.value;
}
async function jusqua(expression, ms = 30000) {
  for (let t = 0; t < ms; t += 100) {
    try { if (await js(expression)) return; } catch { /* page en cours de rechargement */ }
    await attendre(100);
  }
  throw new Error(`délai dépassé : ${expression}`);
}
const S = JSON.stringify;
const choisir = (selecteur, valeur) => js(`(() => { const e = document.querySelector(${S(selecteur)});
  e.value = ${S(valeur)}; e.dispatchEvent(new Event("change", { bubbles: true })); })()`);
const saisir = (selecteur, valeur) => js(`(() => { const e = document.querySelector(${S(selecteur)});
  e.value = ${S(valeur)}; e.dispatchEvent(new Event("input", { bubbles: true })); })()`);
const cliquer = (selecteur) => js(`document.querySelector(${S(selecteur)}).click()`);

// ce que la page envoie et reçoit : la demande de génération et sa tâche, la réponse de l'analyse, les chargements
const ESPION = `(() => { if (window.__espion) return; window.__espion = true; const f = window.fetch; window.__enCours = 0;
  window.fetch = (u, o) => {
    const s = String(u), lancer = s === "/api/generations" && o && o.method === "POST";
    if (lancer) window.__demande = JSON.parse(o.body);
    window.__enCours++;
    return f(u, o).then((r) => {
      if (s === "/api/analyser") r.clone().json().then((j) => { window.__analyse = j; });
      if (lancer) r.clone().json().then((j) => { window.__tache = r.ok ? j.id : { refus: j.detail || r.status }; });
      return r;
    }).finally(() => { window.__enCours--; });
  }; })()`;
const calme = async () => { await attendre(150); await jusqua(`window.__enCours === 0`); await attendre(150); };

await cdp("Runtime.enable"); await cdp("Page.enable");
await cdp("Page.navigate", { url: BASE });
await jusqua(`!document.querySelector("#vue-connexion").hidden`);
await saisir("#connexion-identifiant", ESSAI.identifiant);
await saisir("#connexion-mot-de-passe", ESSAI.motDePasse);
await cliquer("#btn-connexion");
await jusqua(`!document.querySelector("#vue-generer").hidden && document.querySelector("#niveau").options.length > 1`);
await js(ESPION);

// générer ce que montre le formulaire ; ce qui est parti, la tâche suivie par son identifiant, l'exercice obtenu ;
// `chaine` : la chaîne prise, lue dans le journal de la tâche (le programme, ou le modèle : ici le modèle factice, dont
// l'exercice fixe, le théorème de Pythagore en 4e, est refusé par N2 : c'est attendu)
async function generer() {
  await calme();
  await jusqua(`!document.querySelector("#btn-generer").disabled`); // la page a fini de suivre la génération d'avant
  await js(`window.__demande = null; window.__tache = undefined; document.querySelector("#requete-erreur").hidden = true`);
  await cliquer("#btn-generer");
  await jusqua(`window.__tache !== undefined || !document.querySelector("#requete-erreur").hidden`);
  const demande = await js(`window.__demande`);
  const tache = await js(`window.__tache ?? null`);
  if (!tache || tache.refus) {
    return { demande, erreur: tache ? `refusée : ${S(tache.refus)}` : (await js(`document.querySelector("#requete-erreur").textContent`)) };
  }
  let vue;
  await jusqua(`fetch("/api/generations/${tache}").then((r) => r.json()).then((v) => ["termine", "echec", "annule"].includes(v.etat))`, 120000);
  vue = await js(`fetch("/api/generations/${tache}").then((r) => r.json())`);
  const journal = vue.journal.map((j) => (typeof j === "string" ? j : j.message || S(j))).join(" ");
  const chaine = /Générateur procédural/.test(journal) ? "programme" : /Le modèle lit la demande/.test(journal) ? "modele" : "?";
  if (vue.etat !== "termine") {
    await jusqua(`!document.querySelector("#prog-erreur").hidden`);
    return { demande, chaine, erreur: `${vue.etat} : ${S(vue.erreur).slice(0, 160)}` };
  }
  const id = vue.resultat.exercice;
  await jusqua(`location.hash === ${S(`#/exercice/${id}`)}`);
  const x = await js(`fetch("/api/exercices/${id}").then((r) => r.json()).then((d) => d.exercice)`);
  const m = x.meta;
  return { demande, chaine, id, origine: m.origine || "modele", fournisseur: m.fournisseur, generateur: m.generateur || null,
    titres: m.precision ? m.precision.titres : [], genres: m.precision ? [...m.precision.genres].sort() : [],
    criteres: m.precision ? m.precision.criteres : {}, avertissements: m.avertissements || [],
    questions: x.questions.length, attendus: m.programme ? m.programme.attendus : [] };
}

async function ouvrirLaDemande() {
  await cdp("Page.navigate", { url: `${BASE}#/generer` });
  await jusqua(`!document.querySelector("#vue-generer").hidden && document.querySelector("#niveau").options.length > 1`);
  await js(ESPION);
  await calme();
}

// 1. par les listes seules ; `objectif` : l'objectif du programme choisi aussi (le 3e passage)
async function parLesListes(d, objectif = null) {
  await ouvrirLaDemande();
  await choisir("#niveau", d.niveau);
  await choisir("#matiere", d.matiere);
  await calme();
  if (objectif) { await choisir("#attendu", objectif); await calme(); }
  const valeur = d.generateur ? `${d.generateur}|${d.precisions[0] || ""}` : null;
  const present = valeur && await js(`[...document.querySelectorAll("#notion-choix option")].some((o) => o.value === ${S(valeur)})`);
  const enPlus = d.precisions.slice(1);
  let voie;
  if (present) {
    await choisir("#notion-choix", valeur);
    for (const p of enPlus) {
      await js(`(() => { const c = [...document.querySelectorAll("#notions-en-plus input")].find((c) => c.value === ${S(p)});
        if (c) { c.checked = true; c.dispatchEvent(new Event("change", { bubbles: true })); } })()`);
    }
    const cochees = await js(`[...document.querySelectorAll("#notions-en-plus input:checked")].map((c) => c.value)`);
    voie = cochees.length === enPlus.length ? "listes" : "listes (notions en plus manquantes)";
  } else {
    await choisir("#notion-choix", "autre");
    await saisir("#notion", d.libre);
    voie = "« Autre notion… »";
  }
  await saisir("#nb_questions", String(d.nb));
  await choisir("#difficulte", "");
  await saisir("#precisions", "");
  return { voie, ...(await generer()) };
}

// 2. par la phrase seule : l'analyse remplit les listes, « Générer » sans rien toucher
async function parLaPhrase(d) {
  await ouvrirLaDemande();
  await js(`document.querySelector("#par-phrase").open = true; window.__analyse = null;
    document.querySelector("#analyse-etat").textContent = ""`);
  await saisir("#phrase", d.phrase);
  await cliquer("#btn-analyser");
  await jusqua(`/^Analyse (terminée|impossible)/.test(document.querySelector("#analyse-etat").textContent) && window.__analyse`);
  await calme();
  const listes = await js(`({ niveau: document.querySelector("#niveau").value, matiere: document.querySelector("#matiere").value,
    notion: document.querySelector("#notion-choix").value,
    enPlus: [...document.querySelectorAll("#notions-en-plus input:checked")].map((c) => c.value),
    theme: document.querySelector("#theme").value, objectif: document.querySelector("#attendu").value })`);
  const analyse = await js(`window.__analyse`);
  const r = analyse.requete;
  // la demande de l'ancien formulaire, rempli par la même analyse
  const ancienne = { type: r.type || "qcm", matiere: r.matiere || null, niveau: r.niveau || null, notion: r.notion || null,
    nb_questions: r.nb_questions || 5, difficulte: r.difficulte || null, demande_enseignant: r.demande_enseignant || null,
    attendu: r.attendu || null, cours: false, cours_ids: null };
  const resultat = await generer();
  const ecarts = Object.keys({ ...ancienne, ...(resultat.demande || {}) })
    .filter((k) => S((resultat.demande || {})[k] ?? null) !== S(ancienne[k] ?? null));
  // l'ancien formulaire exigeait la matière, la classe et une notion écrite : ce que l'analyse par les règles n'a pas
  // trouvé, il demandait de le compléter, comme la page (« À compléter : Matière. ») ; sans notion écrite seulement, la
  // page part par les listes que l'analyse a remplies, ou par leur texte libre prérempli
  const manque = ["matiere", "niveau"].filter((k) => !r[k]);
  const voie = !resultat.demande && manque.length ? `à compléter comme l'ancien formulaire (${manque.join(", ")})`
    : r.notion ? "comme avant" : !resultat.demande ? "à compléter comme l'ancien formulaire (notion)"
    : resultat.demande.generateur ? "par les listes de l'analyse (sans notion écrite)" : "par le texte libre prérempli (sans notion écrite)";
  return { voie, notionAnalyse: r.notion || null, listes, attendu: r.attendu || null, ecarts, ...resultat };
}

const memes = (a, b) => a.generateur === b.generateur && S(a.titres) === S(b.titres) && S(a.genres) === S(b.genres)
  && S(a.criteres) === S(b.criteres);

const resultats = [];
for (const [i, d] of DEMANDES.entries()) {
  const l = await parLesListes(d);
  const p = await parLaPhrase(d);
  const r = { ...d, listes: l, parPhrase: p };
  const attendu = (x) => (d.generateur
    ? !x.erreur && x.origine === "procedural" && x.generateur === d.generateur && S(x.titres) === S(d.precisions)
      && x.avertissements.length === 0 && x.questions === d.nb
    : x.chaine === "modele");
  r.listesOk = attendu(l) && Boolean(l.demande) && (d.generateur ? l.voie !== "listes" || l.demande.generateur === d.generateur
    : !l.demande.generateur && l.demande.notion === d.libre && l.demande.niveau === d.niveau && l.demande.matiere === d.matiere);
  r.phraseOk = p.voie.startsWith("à compléter") ? /^À compléter/.test(p.erreur || "")
    : p.voie === "comme avant" ? attendu(p) && p.ecarts.length === 0 && !p.demande.generateur : attendu(p);
  r.memeTirage = d.generateur ? memes(l, p) : null;
  if (d.generateur && r.listesOk && r.phraseOk && !r.memeTirage && p.attendu && l.voie === "listes") {
    r.avecObjectif = await parLesListes(d, p.attendu);
    r.memeTirageAvecObjectif = memes(r.avecObjectif, p);
  }
  resultats.push(r);
  const marque = (ok) => (ok ? "✔" : "✘");
  const tirage = r.memeTirage === null ? "" : r.memeTirage ? " · même tirage"
    : ` · tirage différent${r.avecObjectif ? (r.memeTirageAvecObjectif ? ", le même avec l'objectif" : ", différent même avec l'objectif") : ""}`;
  console.log(`${String(i + 1).padStart(2)}. ${marque(r.listesOk && r.phraseOk)} lot ${d.lot} — ${d.phrase}\n` +
    `    listes (${l.voie}) : ${marque(r.listesOk)} ${l.erreur || `${l.generateur || l.origine} ${S(l.titres)}`}` +
    ` · phrase (${p.voie}) : ${marque(r.phraseOk)} ${p.erreur || `${p.generateur || p.origine} ${S(p.titres)}`}` +
    `${d.generateur ? "" : ` (la chaîne : ${l.chaine}, ${p.chaine})`}` +
    `${p.ecarts && p.ecarts.length ? ` (écarts avec l'ancien formulaire : ${p.ecarts.join(", ")})` : ""}${tirage}`);
}

const sortie = join("sortie", "critere-a1");
mkdirSync(sortie, { recursive: true });
writeFileSync(join(sortie, "resultats.json"), JSON.stringify({ date: new Date().toISOString(), resultats, problemes }, null, 1));
const passent = resultats.filter((r) => r.listesOk && r.phraseOk).length;
const directes = resultats.filter((r) => r.listes.voie === "listes" && r.listesOk).length;
console.log(`\n${passent} demande(s) sur ${resultats.length} passent par les deux chemins ; ${directes} par les listes sans texte ;` +
  ` ${resultats.filter((r) => r.memeTirage).length} même tirage sur ${resultats.filter((r) => r.memeTirage !== null).length}` +
  `${problemes.length ? ` ; erreurs JavaScript : ${problemes.join(" ; ")}` : ""}` +
  `\nrésultats : ${join(sortie, "resultats.json")} ; banque copiée : ${dossier}`);
process.exit(passent === resultats.length && !problemes.length ? 0 : 1);
