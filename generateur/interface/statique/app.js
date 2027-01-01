// Interface enseignant (phase 3 ; connexion et comptes : E1). Aucune dépendance : le PC enseignant peut être
// hors ligne. Règle de sécurité : tout texte venant du modèle est inséré avec textContent, jamais comme du HTML ;
// un mot de passe ne reste jamais dans la page après usage.
"use strict";

(() => {
  const MATIERES = {
    "maths": "Mathématiques", "francais": "Français", "histoire-geo": "Histoire-géographie", "svt": "SVT",
    "physique-chimie": "Physique-chimie", "anglais": "Anglais", "technologie": "Technologie",
    "sciences-et-technologie": "Sciences et technologie", "questionner-le-monde": "Questionner le monde", "emc": "Enseignement moral et civique",
    "arts-plastiques": "Arts plastiques", "education-musicale": "Éducation musicale",
    "histoire-des-arts": "Histoire des arts",
  };
  // « questionner le monde » (2020) est devenu « sciences et technologie » et « histoire-géographie » (programmes de
  // 2026, lot 2 du cycle 2) : gardé pour les exercices déjà faits (la banque), plus proposé pour en faire de nouveaux
  const ANCIENNES = ["questionner-le-monde"];
  const STATUTS = { genere: "À relire", prerelu: "En cours de relecture", accepte: "Accepté", rejete: "Rejeté" };
  const AVIS = { bon: "bon", a_corriger: "à corriger", a_rejeter: "à rejeter" }; // la pré-relecture de Claude (IA3)
  const SOURCES = { modele: "proposé par le modèle : à vérifier", devine: "deviné dans la phrase : à vérifier" };
  const N4 = { verifie: "✔ calcul vérifié", a_relire: "? à relire", faux: "✘ calcul faux" };
  const ROLES = { admin: "Administrateur", enseignant: "Enseignant" };
  const EVENEMENTS = {
    connexion: "Connexion", deconnexion: "Déconnexion", echec_connexion: "Échec de connexion",
    echec_confirmation: "Mot de passe redemandé : erreur", verrouillage: "Compte verrouillé (15 min)",
    compte_cree: "Compte créé", compte_supprime: "Compte supprimé", compte_debloque: "Compte débloqué",
    mot_de_passe_change: "Mot de passe changé", mot_de_passe_reinitialise: "Mot de passe réinitialisé",
    suivi_consulte: "Suivi consulté", eleve_consulte: "Fiche de suivi consultée", simulation: "Réponses simulées",
    tentative_annulee: "Exercice d'un élève annulé", tentative_retablie: "Exercice d'un élève rétabli",
    groupe_cree: "Groupe créé", groupe_modifie: "Groupe modifié", groupe_supprime: "Groupe supprimé",
    propositions_validees: "Exercices à travailler validés", proposition_retiree: "Exercice à travailler retiré",
    demande_refusee: "Demande refusée (sécurité de l'IA)", cours_depose: "Cours déposé", cours_retire: "Cours retiré",
  };
  const INTERVALLE_MS = 1000;
  const ATTENTE_RECHERCHE_MS = 250;

  // origine : la vue d'où l'on a ouvert l'exercice, pour le lien « Retour »
  // statut, valide, occupe : ceux de l'exercice ouvert, pour l'état des boutons
  // donnees : la dernière réponse de /api/exercices/{id}, pour remplir le formulaire de modification
  // generation : l'identifiant de la génération suivie, pour pouvoir l'annuler
  // compte : le compte connecté (null : écran de connexion)
  // programmes : les attendus du programme officiel déjà chargés, par « matière|classe » (E2)
  // classe : la classe ouverte ; listeLue : les élèves lus dans une liste collée, avant de créer la classe ;
  // cartes : les cartes à imprimer (les codes en clair : effacées dès qu'on quitte la page des cartes) (E3)
  // tableau : le suivi de la classe ouverte ; fiche : celle de l'élève ouvert ; masquer : « Masquer les noms » (E4)
  // cours : ses cours, déposés (plan IA, IA2) ; coursOuvert : celui dont le texte est affiché
  // entrainement : l'interface du lot d'entraînement (plan IA, IA3, --entrainement), qui ne sert qu'à relire ; lot : où
  // en est la relecture (/api/entrainement) ; passes : les exercices passés sans décision ; annonceLot : le message
  // à montrer sur l'exercice suivant (« Exercice accepté. ») ; filtreLot : le filtre du lot a été choisi une fois (« En
  // cours de relecture » s'il y a des exercices pré-relus par Claude) ; aveugle : la relecture à l'aveugle (plan IA,
  // IA4.3, --aveugle), le lot en plus restreint (ni régénérer, ni supprimer), sans dire quel modèle a écrit l'exercice
  const etat = { compte: null, programmes: {}, classe: null, listeLue: null, cartes: null, tableau: null, fiche: null,
    masquer: false, types: [], suivi: null, generation: null, exercice: null, regeneration: null, origine: "banque",
    statut: null, valide: true, occupe: false, donnees: null, recherche: null, annonce: null, cours: null, coursOuvert: null,
    entrainement: false, aveugle: false, lot: null, passes: new Set(), annonceLot: null, filtreLot: false,
    matieresParNiveau: {}, notions: {}, notionsDeLaClasse: [], notionsVues: new Map(), notionAnalysee: null,
    cheminAnalyse: null, notionAuto: "" };
  const $ = (selecteur) => document.querySelector(selecteur);

  // --- outils -----------------------------------------------------------------------------------

  function el(balise, attributs = {}, ...enfants) {
    const e = document.createElement(balise);
    for (const [cle, valeur] of Object.entries(attributs)) {
      if (valeur === undefined || valeur === null || valeur === false) continue;
      if (cle === "class") e.className = valeur;
      else if (cle === "texte") e.textContent = valeur;
      else e.setAttribute(cle, valeur === true ? "" : valeur);
    }
    for (const enfant of enfants) if (enfant !== null && enfant !== undefined) e.append(enfant);
    return e;
  }

  async function api(chemin, corps, methode = corps === undefined ? "GET" : "POST") {
    const init = { method: methode, headers: { Accept: "application/json" } };
    if (methode !== "GET") init.headers["Content-Type"] = "application/json"; // exigé par le serveur (requêtes intersites)
    if (corps !== undefined) init.body = JSON.stringify(corps);
    let reponse;
    try {
      reponse = await fetch(chemin, init);
    } catch (_) {
      throw new Error("le serveur ne répond pas : est-il toujours lancé ?");
    }
    let donnees = null;
    try { donnees = await reponse.json(); } catch (_) { /* corps vide ou non JSON */ }
    if (!reponse.ok) {
      // 401 : plus de session (30 min sans activité, déconnexion ailleurs) ; sauf l'échec de la connexion elle-même
      if (reponse.status === 401 && !(methode === "POST" && chemin === "/api/session")) sessionPerdue(donnees);
      else if (reponse.status === 403 && donnees && donnees.doit_changer) imposerChangement();
      throw new Error(messageErreur(donnees, reponse.status));
    }
    return donnees;
  }

  function messageErreur(donnees, statut) {
    const detail = donnees && donnees.detail;
    if (typeof detail === "string") return detail;
    if (Array.isArray(detail)) {
      return detail.map((e) => `${(e.loc || []).slice(1).join(".") || "requête"} : ${e.msg}`).join(" ; ");
    }
    return `erreur ${statut}`;
  }

  function date(iso) {
    if (!iso) return "—";
    const d = new Date(iso);
    if (Number.isNaN(d.getTime())) return iso;
    return d.toLocaleDateString("fr-FR") + " " + d.toLocaleTimeString("fr-FR", { hour: "2-digit", minute: "2-digit" });
  }

  function duree(secondes) {
    if (secondes === undefined || secondes === null) return "";
    if (secondes < 60) return `${Math.round(secondes)} s`;
    return `${Math.floor(secondes / 60)} min ${String(Math.round(secondes % 60)).padStart(2, "0")} s`;
  }

  const sansAccents = (texte) => (texte || "").normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase();

  function remplirSelect(select, valeurs, libelles = {}, vide = null) {
    select.replaceChildren();
    if (vide !== null) select.append(el("option", { value: "", texte: vide }));
    for (const v of valeurs) select.append(el("option", { value: v, texte: libelles[v] || v }));
  }

  // --- navigation ---------------------------------------------------------------------------------

  // les sous-pages allument la rubrique du menu dont elles dépendent
  const RUBRIQUES = { classe: "classes", suivi: "classes", fiche: "classes", cartes: "classes", "cours-texte": "cours" };

  function afficherVue(nom) {
    for (const vue of document.querySelectorAll(".vue")) vue.hidden = vue.id !== `vue-${nom}`;
    const rubrique = nom === "exercice" ? etat.origine : RUBRIQUES[nom] || nom;
    for (const lien of document.querySelectorAll("a[data-vue]")) {
      if (lien.dataset.vue === rubrique) lien.setAttribute("aria-current", "page");
      else lien.removeAttribute("aria-current");
    }
  }

  function router() {
    if (!etat.compte) {
      afficherVue("connexion");
      return;
    }
    if (etat.compte.doit_changer && location.hash !== "#/compte") {
      location.hash = "#/compte"; // le changement de hash rappelle router()
      return;
    }
    if (location.hash !== "#/cartes") oublierCartes(); // les codes en clair ne restent pas en mémoire
    const m = location.hash.match(/^#\/exercice\/([a-z0-9_-]+)$/);
    if (etat.entrainement && !m && location.hash !== "#/banque" && location.hash !== "#/compte") {
      location.hash = "#/banque"; // l'interface du lot ne sert qu'à relire (plan IA, IA3)
      return;
    }
    const c = location.hash.match(/^#\/classe\/(\d+)(\/publies)?$/);
    const s = location.hash.match(/^#\/suivi\/(\d+)$/);
    const f = location.hash.match(/^#\/suivi-eleve\/(\d+)$/);
    const t = location.hash.match(/^#\/cours\/(\d+)$/);
    if (location.hash === "#/cours") {
      afficherVue("cours");
      chargerCours();
    } else if (t) {
      afficherVue("cours-texte");
      ouvrirCours(parseInt(t[1], 10));
    } else if (location.hash === "#/classes") {
      afficherVue("classes");
      chargerClasses();
    } else if (c) {
      afficherVue("classe");
      ouvrirClasse(parseInt(c[1], 10), "", c[2] ? "publies" : "eleves");
    } else if (s) {
      afficherVue("suivi");
      ouvrirSuivi(parseInt(s[1], 10));
    } else if (f) {
      afficherVue("fiche");
      ouvrirFiche(parseInt(f[1], 10));
    } else if (location.hash === "#/cartes") {
      afficherVue("cartes");
      afficherCartes();
    } else if (location.hash === "#/compte") {
      afficherVue("compte");
      afficherCompte();
    } else if (location.hash === "#/comptes" && etat.compte.role === "admin") {
      afficherVue("comptes");
      chargerComptes();
    } else if (m) {
      afficherVue("exercice");
      ouvrirExercice(m[1]);
    } else if (location.hash === "#/banque") {
      etat.origine = "banque";
      afficherVue("banque");
      chargerBanque();
    } else {
      etat.origine = "generer";
      afficherVue("generer");
      chargerAFaire();
    }
  }

  // --- connexion (E1) ---------------------------------------------------------------------------

  function afficherConnexion(message = "", sansCompte = false) {
    $("#nav-principale").hidden = true;
    $("#entete-compte").hidden = true;
    $("#connexion-info").textContent = message;
    $("#connexion-info").hidden = !message;
    $("#form-connexion").hidden = sansCompte;
    $("#connexion-sans-compte").hidden = !sansCompte;
    afficherVue("connexion");
    if (!sansCompte) $("#connexion-identifiant").focus();
  }

  // ce que la page montre d'une session finie ne doit pas rester sous les yeux du suivant
  function viderVues() {
    clearTimeout(etat.suivi);
    oublierCartes();
    for (const id of ["#table-banque tbody", "#ex-questions", "#table-comptes tbody", "#table-journal tbody",
      "#table-classes tbody", "#table-eleves tbody", "#table-publications tbody", "#table-cours tbody", "#ct-passages",
      "#cours-refus", "#table-apercu tbody", "#table-suivi thead", "#table-suivi tbody",
      "#su-attendus", "#su-besoins", "#su-groupes", "#su-propositions", "#table-fiche tbody", "#table-tentatives tbody"]) {
      $(id).replaceChildren();
    }
    etat.tableau = null;
    etat.fiche = null;
    etat.cours = null;  // les cours d'un enseignant ne restent pas sous les yeux du suivant
    etat.coursOuvert = null;
    etat.lot = null;
    etat.passes.clear();
    $("#table-jeu tbody").replaceChildren();
    $("#ex-apercu").removeAttribute("src");
    $("#provisoire").hidden = true;
    $("#provisoire-valeur").textContent = "";
  }

  function sessionPerdue(donnees) {
    const avait = etat.compte !== null;
    etat.compte = null;
    viderVues();
    afficherConnexion(avait ? "Votre session a pris fin (30 minutes sans activité, ou déconnexion) : reconnectez-vous." : "",
      Boolean(donnees && donnees.sans_compte));
  }

  function imposerChangement() {
    if (etat.compte) etat.compte.doit_changer = true;
    location.hash = "#/compte";
  }

  async function chargerTypes() {
    const { types, matieres_par_niveau: parNiveau } = await api("/api/types");
    etat.types = types;
    etat.matieresParNiveau = parNiveau || {};
    remplirSelect($("#type"), types.map((t) => t.nom), Object.fromEntries(types.map((t) => [t.nom, t.titre])));
    $('[data-champ="type"]').hidden = types.length < 2;
    choisirType();
    const premier = types[0] || { matieres: [], niveaux: [] };
    remplirSelect($("#filtre-matiere"), premier.matieres, MATIERES, "Toutes");
    remplirSelect($("#filtre-niveau"), premier.niveaux, {}, "Toutes");
  }

  async function ouvrirSession(compte, entrainement = etat.entrainement, aveugle = etat.aveugle) {
    etat.compte = compte;
    if (entrainement && !etat.entrainement) preparerEntrainement(aveugle);
    $("#entete-nom").textContent = compte.nom;
    $("#entete-initiales").textContent = initiales(compte.nom);
    $("#titre-generer").textContent = `Bonjour ${compte.nom}`;
    $("#lien-comptes").hidden = compte.role !== "admin" || etat.entrainement;
    $("#nav-principale").hidden = false;
    $("#entete-compte").hidden = false;
    $("#connexion-info").hidden = true;
    if (compte.doit_changer) {
      router();
      return;
    }
    try {
      if (!etat.types.length) await chargerTypes();
      if (!etat.entrainement) preparerDemande(); // l'interface du lot ne sert qu'à relire (ni demande ni cours)
    } catch (e) {
      $("#analyse-etat").textContent = `Le serveur ne répond pas : ${e.message}`;
    }
    router();
    reprendreSuivi();
  }

  function initiales(nom) {
    const mots = nom.replace(/[^\p{L}\s-]/gu, " ").split(/[\s-]+/).filter(Boolean);
    return (mots.length > 1 ? mots[0][0] + mots[mots.length - 1][0] : (mots[0] || "?").slice(0, 2)).toUpperCase();
  }

  async function seConnecter(evenement) {
    evenement.preventDefault();
    const identifiant = $("#connexion-identifiant").value.trim();
    const motDePasse = $("#connexion-mot-de-passe");
    const erreur = $("#connexion-erreur");
    erreur.hidden = true;
    if (!identifiant || !motDePasse.value) {
      erreur.textContent = "Saisissez votre identifiant et votre mot de passe.";
      erreur.hidden = false;
      return;
    }
    $("#btn-connexion").disabled = true;
    try {
      const { compte, entrainement, aveugle } = await api("/api/session", { identifiant, mot_de_passe: motDePasse.value });
      motDePasse.value = "";
      await ouvrirSession(compte, entrainement, aveugle);
    } catch (e) {
      motDePasse.value = "";
      erreur.textContent = e.message.charAt(0).toUpperCase() + e.message.slice(1);
      erreur.hidden = false;
      motDePasse.focus();
    } finally {
      $("#btn-connexion").disabled = false;
    }
  }

  async function seDeconnecter() {
    try { await api("/api/session", undefined, "DELETE"); } catch (_) { /* déjà déconnecté */ }
    location.replace("/"); // page rechargée : plus rien de la session en mémoire
  }

  // --- mon compte ---------------------------------------------------------------------------------

  function afficherCompte() {
    const compte = etat.compte;
    $("#compte-infos").textContent = `${compte.nom}, identifiant « ${compte.identifiant} ». ${ROLES[compte.role] || compte.role}.`;
    montrerTheme();
    $("#compte-provisoire").hidden = !compte.doit_changer;
    $("#mdp-message").textContent = "";
  }

  // l'apparence : un réglage de cet ordinateur (theme.js l'applique avant le premier affichage)
  function themeChoisi() {
    return document.documentElement.dataset.theme === "clair" ? "clair" : "sombre";
  }

  function montrerTheme() {
    for (const b of document.querySelectorAll("[data-theme-choix]")) b.setAttribute("aria-pressed", String(b.dataset.themeChoix === themeChoisi()));
  }

  function choisirTheme(theme) {
    if (theme === "clair") document.documentElement.dataset.theme = "clair";
    else delete document.documentElement.dataset.theme;
    try { localStorage.setItem("theme", theme); } catch (_) { /* stockage indisponible : le choix vaut pour cette page */ }
    montrerTheme();
  }

  async function changerMotDePasse(evenement) {
    evenement.preventDefault();
    const champs = ["#mdp-ancien", "#mdp-nouveau", "#mdp-confirmation"].map((id) => $(id));
    const [ancien, nouveau, confirmation] = champs.map((c) => c.value);
    const message = $("#mdp-message");
    if (nouveau.length < 12) {
      message.textContent = "Le nouveau mot de passe doit faire 12 caractères au moins.";
      return;
    }
    if (nouveau !== confirmation) {
      message.textContent = "Les deux saisies du nouveau mot de passe diffèrent.";
      return;
    }
    $("#btn-mot-de-passe").disabled = true;
    try {
      const { compte } = await api("/api/session/mot-de-passe", { ancien, nouveau });
      const etaitProvisoire = etat.compte.doit_changer;
      for (const c of champs) c.value = "";
      if (etaitProvisoire) {
        location.hash = "#/generer";
        await ouvrirSession(compte);
        return;
      }
      etat.compte = compte;
      afficherCompte();
      message.textContent = "Mot de passe changé. Vos autres sessions ont été fermées.";
    } catch (e) {
      $("#mdp-ancien").value = "";
      message.textContent = `Mot de passe non changé : ${e.message}`;
    } finally {
      $("#btn-mot-de-passe").disabled = false;
    }
  }

  // --- comptes (administrateurs) ------------------------------------------------------------------

  async function chargerComptes() {
    const etatComptes = $("#comptes-etat");
    etatComptes.textContent = "Chargement…";
    let comptes, journal;
    try {
      [{ comptes }, { journal }] = await Promise.all([api("/api/comptes"), api("/api/journal")]);
    } catch (e) {
      etatComptes.textContent = `Comptes illisibles : ${e.message}`;
      return;
    }
    etatComptes.textContent = `${comptes.length} compte${comptes.length > 1 ? "s" : ""}.`;
    $("#table-comptes tbody").replaceChildren(...comptes.map((c) => {
      const etats = [];
      if (c.verrouille) etats.push(el("span", { class: "badge statut-rejete", texte: "verrouillé" }));
      if (c.doit_changer) etats.push(el("span", { class: "badge statut-genere", texte: "mot de passe provisoire" }));
      if (!etats.length) etats.push(el("span", { class: "badge statut-accepte", texte: "actif" }));
      const soiMeme = c.identifiant === etat.compte.identifiant;
      const actions = el("div", { class: "question-actions" });
      if (soiMeme) actions.append(el("span", { class: "note", texte: "vous" }));
      else {
        if (c.verrouille) actions.append(el("button", { type: "button", class: "secondaire petit", "data-action": "debloquer",
          "data-identifiant": c.identifiant, texte: "Débloquer" }));
        actions.append(el("button", { type: "button", class: "secondaire petit", "data-action": "reinitialiser",
          "data-identifiant": c.identifiant, texte: "Réinitialiser le mot de passe…" }));
        actions.append(el("button", { type: "button", class: "secondaire petit danger", "data-action": "supprimer",
          "data-identifiant": c.identifiant, texte: "Supprimer…" }));
      }
      return el("tr", {}, el("td", { texte: c.identifiant }), el("td", { texte: c.nom }),
        el("td", { texte: ROLES[c.role] || c.role }), el("td", {}, el("div", { class: "badges" }, ...etats)),
        el("td", {}, actions));
    }));
    $("#table-journal tbody").replaceChildren(...journal.map((e) => el("tr", {},
      el("td", { texte: date(e.date) }), el("td", { texte: e.identifiant || "ligne de commande" }),
      el("td", { texte: EVENEMENTS[e.action] || e.action }), el("td", { texte: e.cible || "" }),
      el("td", { texte: e.detail || "" }))));
  }

  // le mot de passe de l'administrateur, redemandé avant une action sensible (⚖1) ; null si annulé
  function redemanderMotDePasse(titre, texte, ok) {
    return demander({ titre, texte, ok, champ: false, motDePasse: true });
  }

  function montrerProvisoire(titre, motDePasse) {
    $("#provisoire-titre").textContent = titre;
    $("#provisoire-valeur").textContent = motDePasse;
    $("#provisoire").hidden = false;
    $("#provisoire").scrollIntoView({ behavior: "smooth", block: "center" });
  }

  async function creerCompte(evenement) {
    evenement.preventDefault();
    const identifiant = $("#nouveau-identifiant").value.trim().toLowerCase();
    const nom = $("#nouveau-nom").value.trim();
    const role = $("#nouveau-role").value;
    const message = $("#nouveau-message");
    if (!identifiant || !nom) {
      message.textContent = "Indiquez l'identifiant et le nom affiché.";
      return;
    }
    const motDePasse = await redemanderMotDePasse(`Créer le compte « ${identifiant} »`,
      "Pour confirmer, saisissez votre mot de passe d'administrateur.", "Créer le compte");
    if (motDePasse === null) return;
    try {
      const reponse = await api("/api/comptes", { identifiant, nom, role, mot_de_passe: motDePasse });
      $("#form-nouveau-compte").reset();
      message.textContent = "";
      montrerProvisoire(`Compte « ${reponse.compte.identifiant} » créé`, reponse.mot_de_passe_provisoire);
    } catch (e) {
      message.textContent = `Compte non créé : ${e.message}`;
    }
    chargerComptes();
  }

  async function agirSurCompte(evenement) {
    const bouton = evenement.target.closest("button[data-action]");
    if (!bouton) return;
    const { action, identifiant } = bouton.dataset;
    const message = $("#comptes-etat");
    try {
      if (action === "debloquer") {
        await api(`/api/comptes/${encodeURIComponent(identifiant)}/debloquer`, {});
        message.textContent = `Compte « ${identifiant} » débloqué.`;
      } else if (action === "reinitialiser") {
        const motDePasse = await redemanderMotDePasse(`Réinitialiser le mot de passe de « ${identifiant} »`,
          "Ses sessions seront fermées, et il recevra un mot de passe provisoire. Pour confirmer, saisissez votre mot de passe.",
          "Réinitialiser");
        if (motDePasse === null) return;
        const reponse = await api(`/api/comptes/${encodeURIComponent(identifiant)}/reinitialiser`, { mot_de_passe: motDePasse });
        montrerProvisoire(`Nouveau mot de passe de « ${identifiant} »`, reponse.mot_de_passe_provisoire);
      } else if (action === "supprimer") {
        const motDePasse = await redemanderMotDePasse(`Supprimer le compte « ${identifiant} »`,
          "Le compte ne pourra plus se connecter ; ses actions restent dans le journal. Pour confirmer, saisissez votre mot de passe.",
          "Supprimer");
        if (motDePasse === null) return;
        await api(`/api/comptes/${encodeURIComponent(identifiant)}`, { mot_de_passe: motDePasse }, "DELETE");
        message.textContent = `Compte « ${identifiant} » supprimé.`;
      }
    } catch (e) {
      message.textContent = `Action refusée : ${e.message}`;
    }
    chargerComptes();
  }

  // --- classes et élèves (E3) -----------------------------------------------------------------------

  // --- mes cours (plan IA, IA2) : le modèle les lit pour générer ; seul le texte est gardé -------------------------

  const TAILLE_COURS_MAX = 20 * 1024 * 1024;

  function tailleDuCours(c) {
    return [c.pages ? `${c.pages} page${c.pages > 1 ? "s" : ""}` : null, `${c.mots} mots`].filter(Boolean).join(", ");
  }

  function ligneCours(c) {
    const quoi = [MATIERES[c.matiere] || c.matiere, c.niveau].filter(Boolean).join(", ") || "—";
    return el("tr", { "data-id": String(c.id) },
      el("td", {}, el("a", { href: `#/cours/${c.id}`, texte: c.nom }), el("span", { class: "sous-titre", texte: c.format.toUpperCase() })),
      el("td", { texte: quoi }), el("td", { class: "nombre faits", texte: tailleDuCours(c) }),
      el("td", { class: "sans-coupure", texte: new Date(c.ajoute).toLocaleDateString("fr-FR", { day: "numeric", month: "short" }) }),
      el("td", {}, el("div", { class: "question-actions" },
        el("a", { class: "bouton secondaire petit", href: `#/cours/${c.id}`, texte: "Voir le texte" }),
        el("button", { type: "button", class: "secondaire petit", "data-action": "retirer", texte: "Retirer…" }))));
  }

  async function lireMesCours() {
    const { cours } = await api("/api/cours");
    etat.cours = cours;
    return cours;
  }

  async function chargerCours() {
    const type = etat.types[0];
    if (type && $("#cours-matiere").options.length === 0) {
      remplirSelect($("#cours-matiere"), type.matieres.filter((m) => !ANCIENNES.includes(m)), MATIERES, "");
      remplirSelect($("#cours-niveau"), type.niveaux, {}, "");
    }
    let cours;
    try {
      cours = await lireMesCours();
    } catch (e) {
      $("#cours-message").textContent = `Cours illisibles : ${e.message}`;
      return;
    }
    $("#table-cours tbody").replaceChildren(...cours.map(ligneCours));
    $("#table-cours").hidden = cours.length === 0;
    $("#cours-vide").hidden = cours.length > 0;
  }

  function lireLeFichier(fichier) {
    return new Promise((resoudre, rejeter) => {
      const lecteur = new FileReader();
      lecteur.onload = () => resoudre(String(lecteur.result).split(",")[1] || "");
      lecteur.onerror = () => rejeter(new Error("le fichier n'a pas pu être lu sur cet ordinateur"));
      lecteur.readAsDataURL(fichier);
    });
  }

  function refuserLeCours(nom, message) {
    $("#cours-refus").prepend(el("div", { class: "erreur", role: "alert" },
      el("p", {}, el("strong", { texte: `« ${nom} » n'est pas gardé.` }),
        ` ${message.charAt(0).toUpperCase()}${message.slice(1).replace(/[.\s]+$/, "")}.`)));
  }

  async function deposerCours(evenement) {
    evenement.preventDefault();
    const fichier = $("#cours-fichier").files[0];
    const message = $("#cours-message");
    if (!fichier) {
      message.textContent = "Choisissez d'abord un fichier.";
      $("#cours-fichier").focus();
      return;
    }
    if (fichier.size > TAILLE_COURS_MAX) {
      refuserLeCours(fichier.name, "fichier trop gros : 20 Mo au plus");
      return;
    }
    $("#btn-deposer").disabled = true;
    message.textContent = `Lecture de « ${fichier.name} »…`;
    try {
      const contenu = await lireLeFichier(fichier);
      const { cours } = await api("/api/cours", { nom: fichier.name, contenu,
        matiere: $("#cours-matiere").value || null, niveau: $("#cours-niveau").value || null });
      message.textContent = `« ${cours.nom} » est déposé : ${tailleDuCours(cours)}, ${cours.passages} passage${cours.passages > 1 ? "s" : ""}.`;
      $("#form-cours").reset();
      await chargerCours();
    } catch (e) {
      message.textContent = "";
      refuserLeCours(fichier.name, e.message);
    } finally {
      $("#btn-deposer").disabled = false;
    }
  }

  async function ouvrirCours(id) {
    let cours;
    try {
      ({ cours } = await api(`/api/cours/${id}`));
    } catch (e) {
      $("#ct-titre").textContent = "Cours introuvable";
      $("#ct-infos").textContent = e.message;
      $("#ct-passages").replaceChildren();
      return;
    }
    if (location.hash !== `#/cours/${id}`) return;
    etat.coursOuvert = cours;
    $("#ct-titre").textContent = cours.nom;
    const quoi = [MATIERES[cours.matiere] || cours.matiere, cours.niveau].filter(Boolean).join(", ");
    $("#ct-infos").textContent = [quoi, `${cours.format.toUpperCase()}${cours.pages ? `, ${cours.pages} page${cours.pages > 1 ? "s" : ""}` : ""}`,
      `${cours.mots} mots`, `déposé le ${new Date(cours.ajoute).toLocaleDateString("fr-FR", { day: "numeric", month: "long" })}`]
      .filter(Boolean).join(" · ") + `. Voici le texte que le modèle peut lire, en ${cours.passages} passage${cours.passages > 1 ? "s" : ""}.`;
    $("#ct-passages").replaceChildren(...cours.texte.map((p) => el("li", {},
      el("p", { class: "sous-titre", texte: `Passage ${p.rang}${p.page ? ` · page ${p.page}` : ""}` }), el("p", { texte: p.texte }))));
    $("#ct-titre").focus();
  }

  async function retirerCours(cours) {
    const ok = await demander({ titre: `Retirer « ${cours.nom} » ?`, champ: false, ok: "Retirer",
      texte: "Son texte est effacé de cet ordinateur ; le modèle ne pourra plus le lire. Les exercices déjà générés gardent leurs citations." });
    if (ok === null) return;
    try {
      await api(`/api/cours/${cours.id}`, {}, "DELETE");
      etat.cours = null;
      if (location.hash !== "#/cours") location.hash = "#/cours";
      else await chargerCours();
      $("#cours-message").textContent = `« ${cours.nom} » est retiré : son texte est effacé.`;
    } catch (e) {
      $("#cours-message").textContent = `Retrait refusé : ${e.message}`;
    }
  }

  // le formulaire de génération : « M'appuyer sur mes cours », tous ceux de la matière et de la classe, ou un seul
  async function choixDesCours() {
    let cours = etat.cours;
    if (!cours) {
      try { cours = await lireMesCours(); } catch (_) { cours = []; }
    }
    const matiere = $("#matiere").value, niveau = $("#niveau").value;
    const proches = cours.filter((c) => (!c.matiere || !matiere || c.matiere === matiere) && (!c.niveau || !niveau || c.niveau === niveau));
    const tous = proches.length && matiere
      ? `Tous mes cours ${MATIERES[matiere] ? `de ${MATIERES[matiere].toLowerCase()}` : ""}${niveau ? `, ${niveau}` : ""} (${proches.length})`
      : `Tous mes cours (${cours.length})`;
    const valeur = $("#quel-cours").value;
    remplirSelect($("#quel-cours"), ["", ...cours.map((c) => String(c.id))],
      { "": tous, ...Object.fromEntries(cours.map((c) => [String(c.id), c.nom])) });
    if ([...$("#quel-cours").options].some((o) => o.value === valeur)) $("#quel-cours").value = valeur;
    $("#avec-cours").disabled = cours.length === 0;
    if (!cours.length) $("#avec-cours").checked = false;
    $("#sans-cours").hidden = cours.length > 0;
    $("#choix-cours").hidden = !$("#avec-cours").checked;
  }

  async function chargerClasses() {
    const message = $("#classes-etat");
    message.textContent = "Chargement…";
    let donnees;
    try {
      donnees = await api(`/api/classes?archivees=${$("#classes-archivees").checked}`);
    } catch (e) {
      message.textContent = `Classes illisibles : ${e.message}`;
      return;
    }
    $("#classes-rgpd").hidden = donnees.aipd_validee;
    $("#classe-annee").dataset.courante = donnees.annee_courante;
    $("#table-classes tbody").replaceChildren(...donnees.classes.map((c) => el("tr", {},
      el("td", {}, el("a", { href: `#/classe/${c.id}`, texte: c.nom })), el("td", { texte: c.niveau }),
      el("td", { texte: c.annee }), el("td", { class: "nombre", texte: String(c.eleves) }),
      el("td", {}, el("span", { class: `badge ${c.archivee ? "" : "statut-accepte"}`, texte: c.archivee ? "archivée" : "active" })))));
    message.textContent = donnees.classes.length ? `${donnees.classes.length} classe(s).`
      : "Aucune classe. Créez-en une, ou une classe de démonstration : python -m generateur.donnees.demo <identifiant>.";
    afficherServeurClasse();
  }

  // E8 : le serveur de classe répond-il ? et l'adresse à donner aux élèves
  async function afficherServeurClasse() {
    let serveur;
    try {
      serveur = await api("/api/serveur-classe");
    } catch (_) {
      $("#serveur-classe").hidden = true;
      return;
    }
    $("#serveur-etat").className = `badge ${serveur.en_marche ? "statut-en_cours" : "statut-terminee"}`;
    $("#serveur-etat").textContent = serveur.en_marche ? "en marche" : "arrêté";
    $("#serveur-marche").hidden = !serveur.en_marche;
    $("#serveur-arrete").hidden = serveur.en_marche;
    $("#serveur-adresse").textContent = serveur.adresse;
    $("#serveur-sans-https").hidden = serveur.https;
    $("#serveur-classe").hidden = false;
  }

  async function copierAdresse() {
    const bouton = $("#btn-copier-adresse");
    try {
      await navigator.clipboard.writeText($("#serveur-adresse").textContent);
      bouton.textContent = "Copiée";
    } catch (_) {
      bouton.textContent = "Copie impossible : sélectionnez-la";
    }
    setTimeout(() => { bouton.textContent = "Copier"; }, 2000);
  }

  function ouvrirFormulaireClasse() {
    const formulaire = $("#form-classe");
    formulaire.reset();
    $("#classe-annee").value = $("#classe-annee").dataset.courante || "";
    $("#classe-apercu").hidden = true;
    $("#classe-erreur").hidden = true;
    etat.listeLue = null;
    formulaire.hidden = false;
    $("#classe-nom").focus();
  }

  async function lireListe(texte) {
    return api("/api/classes/liste", { texte });
  }

  async function verifierListe(evenement) {
    evenement.preventDefault();
    const erreur = $("#classe-erreur");
    erreur.hidden = true;
    try {
      const { eleves, remarques } = await lireListe($("#classe-liste").value);
      etat.listeLue = eleves;
      $("#classe-remarques").replaceChildren(...remarques.map((r) => el("li", { texte: r })));
      $("#table-apercu tbody").replaceChildren(...eleves.map((e, i) => el("tr", {},
        el("td", { class: "nombre", texte: String(i + 1) }), el("td", { texte: e.nom }), el("td", { texte: e.prenom }))));
      $("#btn-creer-classe").textContent = `Créer la classe (${eleves.length} élève${eleves.length > 1 ? "s" : ""}) et ses cartes`;
      $("#classe-apercu").hidden = false;
    } catch (e) {
      erreur.textContent = `Liste illisible : ${e.message}`;
      erreur.hidden = false;
    }
  }

  async function creerClasse() {
    const erreur = $("#classe-erreur");
    erreur.hidden = true;
    const corps = { nom: $("#classe-nom").value.trim(), niveau: $("#classe-niveau").value,
      annee: $("#classe-annee").value.trim() || null, eleves: etat.listeLue || [] };
    if (!corps.nom) {
      erreur.textContent = "Donnez un nom à la classe (par exemple « 6e B »).";
      erreur.hidden = false;
      $("#classe-nom").focus();
      return;
    }
    $("#btn-creer-classe").disabled = true;
    try {
      const { classe, cartes } = await api("/api/classes", corps);
      $("#form-classe").hidden = true;
      montrerCartes(`Classe « ${classe.nom} » créée : ${cartes.length} carte(s)`, cartes, `#/classe/${classe.id}`);
    } catch (e) {
      erreur.textContent = `Classe non créée : ${e.message}`;
      erreur.hidden = false;
    } finally {
      $("#btn-creer-classe").disabled = false;
    }
  }

  // onglet : « eleves » ou « publies » ; sans onglet, celui qui est affiché reste
  async function ouvrirClasse(id, message = "", onglet = null) {
    $("#cl-message").textContent = message;
    $("#form-ajout").hidden = true;
    let classe, publiees;
    try {
      [{ classe }, { publications: publiees }] = await Promise.all([api(`/api/classes/${id}`),
        api(`/api/classes/${id}/publications`)]);
    } catch (e) {
      $("#cl-titre").textContent = "Classe introuvable";
      $("#cl-infos").textContent = e.message;
      $("#table-eleves tbody").replaceChildren();
      $("#table-publications tbody").replaceChildren();
      return;
    }
    // l'enseignant est allé ailleurs pendant le chargement
    if (location.hash !== `#/classe/${id}` && location.hash !== `#/classe/${id}/publies`) return;
    etat.classe = classe;
    $("#cl-titre").textContent = classe.nom;
    $("#cl-infos").textContent = [classe.niveau, classe.annee, `${classe.eleves} élève(s)`,
      classe.archivee ? "classe archivée" : null].filter(Boolean).join(" · ");
    $("#btn-cl-archiver").textContent = classe.archivee ? "Désarchiver la classe" : "Archiver la classe";
    $("#btn-cl-suivi").href = `#/suivi/${classe.id}`;
    $("#table-eleves tbody").replaceChildren(...classe.liste.map(ligneEleve));
    $("#cl-nb-eleves").textContent = String(classe.liste.length);
    afficherPublications(publiees);
    $("#cl-onglet-eleves").dataset.chemin = `#/classe/${classe.id}`;
    $("#cl-onglet-publies").dataset.chemin = `#/classe/${classe.id}/publies`;
    if (onglet) choisirOnglet($(onglet === "publies" ? "#cl-onglet-publies" : "#cl-onglet-eleves"));
  }

  // --- les exercices publiés (E8) ---

  const ETATS_PUBLICATION = { a_venir: "à venir", en_cours: "en cours", terminee: "terminé" };

  function jourCourt(iso) {
    return new Date(`${iso}T12:00:00`).toLocaleDateString("fr-FR", { day: "numeric", month: "short" });
  }

  function periode(p) {
    if (p.debut && p.fin) {
      const memeMois = p.debut.slice(0, 7) === p.fin.slice(0, 7);
      return `du ${memeMois ? String(parseInt(p.debut.slice(8), 10)) : jourCourt(p.debut)} au ${jourCourt(p.fin)}`;
    }
    if (p.debut) return `à partir du ${jourCourt(p.debut)}`;
    if (p.fin) return `jusqu'au ${jourCourt(p.fin)}`;
    return "sans date";
  }

  function lignePublication(p) {
    const details = [MATIERES[p.matiere] || p.matiere, p.niveau].filter(Boolean).join(", ");
    const pastille = p.visible
      ? el("span", { class: `badge statut-${p.etat}`, texte: ETATS_PUBLICATION[p.etat] })
      : el("span", { class: "badge statut-bloque", texte: "caché",
        title: "L'exercice a été modifié : les élèves le reverront une fois qu'il sera accepté de nouveau" });
    return el("tr", { "data-id": String(p.id) },
      el("td", {}, el("a", { href: `#/exercice/${p.exercice}`, texte: p.titre || p.exercice }),
        details ? el("span", { class: "sous-titre", texte: details }) : null),
      el("td", { texte: p.pour }), el("td", { class: "sans-coupure", texte: periode(p) }),
      el("td", { class: "nombre faits", texte: `${p.faits} / ${p.concernes}` }), el("td", {}, pastille),
      el("td", {}, el("button", { type: "button", class: "secondaire petit", "data-action": "retirer", texte: "Retirer…" })));
  }

  function afficherPublications(liste) {
    etat.publications = liste;
    $("#table-publications tbody").replaceChildren(...liste.map(lignePublication));
    $("#cl-nb-publies").textContent = String(liste.length);
    $("#cl-publies-vide").hidden = liste.length > 0;
    $("#table-publications").hidden = liste.length === 0;
  }

  async function retirerPublication(evenement) {
    const bouton = evenement.target.closest('button[data-action="retirer"]');
    if (!bouton) return;
    const p = (etat.publications || []).find((x) => String(x.id) === bouton.closest("tr").dataset.id);
    if (!p) return;
    const titre = p.titre || p.exercice;
    const ok = await demander({ titre: `Retirer « ${titre} » ?`, champ: false, ok: "Retirer",
      texte: `Les élèves (${p.pour}) ne le verront plus sur leur accueil. Les réponses déjà données restent dans le suivi.` });
    if (ok === null) return;
    try {
      await api(`/api/publications/${p.id}`, {}, "DELETE");
      await ouvrirClasse(etat.classe.id, `« ${titre} » est retiré : les élèves ne le voient plus.`);
    } catch (e) {
      $("#cl-message").textContent = `Retrait refusé : ${e.message}`;
    }
  }

  function ligneEleve(e) {
    const bouton = (action, texte, classeCss = "secondaire petit") =>
      el("button", { type: "button", class: classeCss, "data-action": action, texte });
    return el("tr", { "data-id": String(e.id), class: e.actif ? null : "eleve-inactif" },
      el("td", { class: "nombre", texte: String(e.numero) }), el("td", { texte: e.nom }), el("td", { texte: e.prenom }),
      el("td", {}, !e.actif ? el("span", { class: "badge statut-genere", texte: "désactivé" })
        : e.bloque ? el("span", { class: "badge statut-bloque", texte: "bloqué",
          title: "5 codes faux : ne peut plus se connecter au serveur de classe" })
          : el("span", { class: "badge statut-accepte", texte: "actif" })),
      el("td", {}, el("div", { class: "question-actions" }, e.actif && e.bloque ? bouton("debloquer", "Débloquer", "petit") : null,
        bouton("modifier", "Corriger"), bouton("code", "Nouveau code"),
        bouton("actif", e.actif ? "Désactiver" : "Réactiver"), bouton("exporter", "Exporter…"),
        bouton("supprimer", "Supprimer…", "secondaire petit danger"))));
  }

  function eleveDe(ligne) {
    return etat.classe && etat.classe.liste.find((x) => String(x.id) === ligne.dataset.id);
  }

  async function agirSurEleve(evenement) {
    const bouton = evenement.target.closest("button[data-action]");
    if (!bouton) return;
    const ligne = bouton.closest("tr");
    const eleve = eleveDe(ligne);
    if (!eleve) return;
    const nom = `${eleve.prenom} ${eleve.nom}`;
    const message = $("#cl-message");
    try {
      if (bouton.dataset.action === "modifier") {
        corrigerEleve(ligne, eleve);
      } else if (bouton.dataset.action === "enregistrer") {
        const [nouveauNom, nouveauPrenom] = [...ligne.querySelectorAll("input")].map((i) => i.value.trim());
        await api(`/api/eleves/${eleve.id}`, { nom: nouveauNom, prenom: nouveauPrenom }, "PUT");
        await ouvrirClasse(etat.classe.id, "Nom corrigé.");
      } else if (bouton.dataset.action === "annuler") {
        ligne.replaceWith(ligneEleve(eleve));
      } else if (bouton.dataset.action === "debloquer") {
        await api(`/api/eleves/${eleve.id}/debloquer`, {});
        await ouvrirClasse(etat.classe.id, `${nom} peut de nouveau se connecter, avec la même carte.`);
      } else if (bouton.dataset.action === "code") {
        const { carte } = await api(`/api/eleves/${eleve.id}/code`, {});
        montrerCartes(`Nouveau code de ${nom}`, [carte], `#/classe/${etat.classe.id}`);
      } else if (bouton.dataset.action === "actif") {
        await api(`/api/eleves/${eleve.id}/actif`, { actif: !eleve.actif });
        await ouvrirClasse(etat.classe.id, eleve.actif ? `${nom} est désactivé : il ne pourra plus se connecter.` : `${nom} est réactivé.`);
      } else if (bouton.dataset.action === "exporter") {
        const motDePasse = await redemanderMotDePasse(`Exporter les données de ${nom}`,
          "Un fichier CSV, à remettre à l'établissement pour répondre à une demande d'accès (pas par e-mail). " +
          "Pour confirmer, saisissez votre mot de passe.", "Exporter");
        if (motDePasse === null) return;
        await telecharger(`/api/eleves/${eleve.id}/export`, { mot_de_passe: motDePasse });
        message.textContent = `Données de ${nom} exportées (fichier eleve-${eleve.id}.csv). Supprimez-le du PC une fois remis.`;
      } else if (bouton.dataset.action === "supprimer") {
        const motDePasse = await redemanderMotDePasse(`Supprimer ${nom}`,
          `${nom} et toutes ses réponses seront effacés, sans retour possible. Son numéro ne sera pas redonné. ` +
          "Pour confirmer, saisissez votre mot de passe.", "Supprimer");
        if (motDePasse === null) return;
        await api(`/api/eleves/${eleve.id}`, { mot_de_passe: motDePasse }, "DELETE");
        await ouvrirClasse(etat.classe.id, `${nom} est supprimé.`);
      }
    } catch (e) {
      message.textContent = `Action refusée : ${e.message}`;
    }
  }

  function corrigerEleve(ligne, eleve) {
    const champ = (valeur, libelle) => el("input", { type: "text", value: valeur, maxlength: "60", "aria-label": libelle });
    ligne.replaceChildren(el("td", { class: "nombre", texte: String(eleve.numero) }),
      el("td", { class: "edition-eleve" }, champ(eleve.nom, `Nom de l'élève n° ${eleve.numero}`)),
      el("td", { class: "edition-eleve" }, champ(eleve.prenom, `Prénom de l'élève n° ${eleve.numero}`)), el("td"),
      el("td", {}, el("div", { class: "question-actions" },
        el("button", { type: "button", class: "petit", "data-action": "enregistrer", texte: "Enregistrer" }),
        el("button", { type: "button", class: "secondaire petit", "data-action": "annuler", texte: "Annuler" }))));
    ligne.querySelector("input").focus();
  }

  // un fichier renvoyé par un POST (l'export CSV) : enregistré par le navigateur, jamais affiché dans la page
  async function telecharger(chemin, corps) {
    const reponse = await fetch(chemin, { method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify(corps) });
    if (!reponse.ok) {
      let donnees = null;
      try { donnees = await reponse.json(); } catch (_) { /* corps vide */ }
      if (reponse.status === 401) sessionPerdue(donnees);
      throw new Error(messageErreur(donnees, reponse.status));
    }
    const nom = (reponse.headers.get("Content-Disposition") || "").match(/filename="([^"]+)"/);
    const adresse = URL.createObjectURL(await reponse.blob());
    const lien = el("a", { href: adresse, download: nom ? nom[1] : "export.csv" });
    document.body.append(lien);
    lien.click();
    lien.remove();
    setTimeout(() => URL.revokeObjectURL(adresse), 1000);
  }

  async function ajouterEleves(evenement) {
    evenement.preventDefault();
    const message = $("#cl-message");
    try {
      const { eleves, remarques } = await lireListe($("#ajout-liste").value);
      if (!eleves.length) {
        message.textContent = `Aucun élève lu dans la liste. ${remarques.join(" ; ")}`;
        return;
      }
      const { cartes } = await api(`/api/classes/${etat.classe.id}/eleves`, { eleves });
      montrerCartes(`${cartes.length} élève(s) ajouté(s) à ${etat.classe.nom}`, cartes, `#/classe/${etat.classe.id}`);
    } catch (e) {
      message.textContent = `Élèves non ajoutés : ${e.message}`;
    }
  }

  async function nouveauxCodesClasse() {
    const motDePasse = await redemanderMotDePasse(`Nouveaux codes pour ${etat.classe.nom}`,
      "Chaque élève reçoit un nouveau code ; les cartes actuelles ne marcheront plus. Pour confirmer, saisissez votre mot de passe.",
      "Refaire les codes");
    if (motDePasse === null) return;
    try {
      const { cartes } = await api(`/api/classes/${etat.classe.id}/codes`, { mot_de_passe: motDePasse });
      montrerCartes(`Nouvelles cartes de ${etat.classe.nom}`, cartes, `#/classe/${etat.classe.id}`);
    } catch (e) {
      $("#cl-message").textContent = `Codes non refaits : ${e.message}`;
    }
  }

  async function archiverClasse() {
    const archivee = !etat.classe.archivee;
    try {
      await api(`/api/classes/${etat.classe.id}/archiver`, { archivee });
      if (archivee) location.hash = "#/classes";
      else await ouvrirClasse(etat.classe.id, "Classe désarchivée.");
    } catch (e) {
      $("#cl-message").textContent = `Action refusée : ${e.message}`;
    }
  }

  async function purgerAnnees() {
    const message = $("#classes-etat");
    try {
      const apercu = await api("/api/classes/purge");
      if (!apercu.classes.length) {
        message.textContent = `Rien à purger : aucune classe d'une année passée (avant ${apercu.annee_courante}).`;
        return;
      }
      const liste = apercu.classes.map((c) => `${c.nom} (${c.annee}, ${c.eleves} élève(s))`).join(", ");
      const motDePasse = await redemanderMotDePasse("Purger les années passées",
        `Seront effacés, sans retour possible : ${liste}, avec leurs élèves et leurs réponses. ` +
        "Pour confirmer, saisissez votre mot de passe.", "Purger");
      if (motDePasse === null) return;
      const fait = await api("/api/classes/purge", { mot_de_passe: motDePasse });
      await chargerClasses();
      message.textContent = `Purge faite : ${fait.classes} classe(s), ${fait.eleves} élève(s) effacés.`;
    } catch (e) {
      message.textContent = `Purge refusée : ${e.message}`;
    }
  }

  // --- suivi des élèves (E4) : des indicateurs, jamais une décision ----------------------------------------

  const SYMBOLES = { a_consolider: "!", en_cours: "·", en_reussite: "✓", pas_assez: "?" };
  const NATURES = { retravailler: "À retravailler", plus_loin: "Pour aller plus loin" };
  const ORIGINES = { simulation: "simulée (élève fictif)", classe: "en classe", import: "importée" };

  // « Masquer les noms » : le numéro dans la classe à la place du nom, pour projeter au tableau
  const nomEleve = (e) => (!e ? "?" : etat.masquer ? `Élève n° ${e.numero}` : `${e.prenom} ${e.nom}`);
  const pourcent = (taux) => (taux === null || taux === undefined ? "" : `${Math.round(taux * 100)} %`);
  const tronquer = (texte, n) => (texte.length <= n ? texte : `${texte.slice(0, n - 3).replace(/\s+\S*$/, "")}…`);

  function eleveDuSuivi(id) {
    return etat.tableau && etat.tableau.eleves.find((e) => e.id === id);
  }

  function nomsDesEleves(ids) {
    return ids.length ? ids.map((id) => nomEleve(eleveDuSuivi(id))).join(", ") : "aucun élève";
  }

  async function ouvrirSuivi(id) {
    const message = $("#su-message");
    message.textContent = "Chargement…";
    $("#su-retour").href = `#/classe/${id}`;
    let donnees;
    try {
      donnees = await api(`/api/classes/${id}/suivi`);
    } catch (e) {
      $("#su-titre").textContent = "Suivi introuvable";
      message.textContent = e.message;
      $("#su-contenu").hidden = true;
      return;
    }
    if (location.hash !== `#/suivi/${id}`) return; // l'enseignant est allé ailleurs pendant le chargement
    etat.tableau = { ...donnees, groupes: null, proposes: null, propositions: null, montrerProposees: false, ecartees: new Set() };
    $("#su-titre").textContent = `Suivi de ${donnees.classe.nom}`;
    $("#su-rappel").textContent = donnees.rappel;
    $("#su-contenu").hidden = !donnees.attendus.length;
    message.textContent = donnees.attendus.length ? "" : "Pas encore de réponses d'élèves pour cette classe. Pour essayer " +
      "avec des élèves fictifs : python -m generateur.donnees.simulation <identifiant> --classe \"<nom de la classe>\".";
    afficherSuivi();
    if (donnees.attendus.length) await Promise.all([chargerGroupes(), chargerPropositions()]);
  }

  function afficherSuivi() {
    const t = etat.tableau;
    if (!t) return;
    const p = (x) => Math.round(x * 100);
    $("#table-suivi thead").replaceChildren(el("tr", {}, el("th", { scope: "col", texte: "N°" }),
      el("th", { scope: "col", texte: "Élève" }),
      ...t.attendus.map((a) => el("th", { scope: "col", class: "case-suivi" }, el("abbr", { title: a.libelle, texte: a.code })))));
    $("#table-suivi tbody").replaceChildren(...t.eleves.map((e) => el("tr", { class: e.actif ? null : "eleve-inactif" },
      el("td", { class: "nombre", texte: String(e.numero) }),
      el("th", { scope: "row" }, el("a", { href: `#/suivi-eleve/${e.id}`, texte: nomEleve(e) })),
      ...t.attendus.map((a) => caseSuivi(e.cases[a.id], t.etats)))));
    const symbole = (etatCase) => el("span", { class: `case-suivi etat-${etatCase}`, "aria-hidden": "true", texte: SYMBOLES[etatCase] });
    $("#su-legende").replaceChildren(
      el("li", {}, symbole("a_consolider"), ` à consolider : moins de ${p(t.seuils.a_consolider)} % de réussite`),
      el("li", {}, symbole("en_cours"), " en cours"),
      el("li", {}, symbole("en_reussite"), ` en réussite : ${p(t.seuils.en_reussite)} % ou plus`),
      el("li", {}, symbole("pas_assez"), ` pas assez de réponses : moins de ${t.seuils.questions_min} questions`),
      el("li", { texte: "— aucune réponse sur cet attendu" }));
    $("#su-attendus").replaceChildren(...t.attendus.map((a) => el("li", {}, el("strong", { texte: a.code }), ` ${a.libelle}`)));
    afficherBesoins();
    if (t.groupes) afficherGroupes();
    if (t.propositions) afficherPropositions();
  }

  // la couleur n'est jamais seule : un symbole, le pourcentage, et l'état en toutes lettres pour les lecteurs d'écran
  function caseSuivi(c, etats) {
    if (!c) {
      return el("td", { class: "case-suivi" }, el("span", { "aria-hidden": "true", texte: "—" }),
        el("span", { class: "visuellement-cache", texte: "aucune réponse" }));
    }
    return el("td", { class: `case-suivi etat-${c.etat}`, title: `${etats[c.etat]} : ${c.explication}` },
      el("span", { "aria-hidden": "true", texte: `${SYMBOLES[c.etat]} ${pourcent(c.taux)}` }),
      el("span", { class: "visuellement-cache", texte: `${etats[c.etat]}, ${c.explication}` }));
  }

  function boutonGenerer(attendu, libelle, difficulte, texte, pour = "") {
    return el("button", { type: "button", class: "secondaire petit", "data-generer": attendu || "", "data-libelle": libelle || "",
      "data-difficulte": difficulte, "data-pour": pour, texte });
  }

  function afficherBesoins() {
    const t = etat.tableau;
    const items = [];
    t.besoins.forEach((b, i) => {
      const a = t.attendus[i];
      if (!b.a_consolider.length && !b.en_reussite.length) return;
      items.push(el("li", {}, el("p", {}, el("strong", { texte: `${a.code} · ` }), a.libelle),
        b.a_consolider.length ? el("p", {}, `À consolider (${b.a_consolider.length}) : ${nomsDesEleves(b.a_consolider)} `,
          boutonGenerer(a.id, a.libelle, "facile", "Générer un exercice pour les retravailler", `à consolider : ${a.code}`)) : null,
        b.en_reussite.length ? el("p", {}, `En réussite (${b.en_reussite.length}) : ${nomsDesEleves(b.en_reussite)} `,
          boutonGenerer(a.id, a.libelle, "difficile", "Générer un exercice pour aller plus loin", `en réussite : ${a.code}`)) : null));
    });
    $("#su-besoins").replaceChildren(...(items.length ? items
      : [el("li", { texte: "Aucun besoin repéré : personne n'est à consolider ni en réussite pour l'instant." })]));
  }

  // « Générer un exercice » : le formulaire de génération, pré-rempli ; l'enseignant vérifie, puis génère
  function genererDepuisSuivi(bouton) {
    const t = etat.tableau;
    const attendu = bouton.dataset.generer;
    const matiere = (attendu || (t.attendus[0] || { id: "" }).id).split(".")[0];
    location.hash = "#/generer";
    afficherVue("generer");
    remplirFormulaire({
      requete: { type: "qcm", matiere, niveau: t.classe.niveau, notion: tronquer(bouton.dataset.libelle, 120), nb_questions: 5,
        difficulte: bouton.dataset.difficulte, attendu },
      sources: {}, a_verifier: attendu ? [] : ["notion"], procedural: null,
      remarques: [`Préparé depuis le suivi de ${t.classe.nom}${bouton.dataset.pour ? ` (${bouton.dataset.pour})` : ""} : ` +
        "vérifiez la demande, puis générez."],
    });
    etat.cheminAnalyse = null; // le générateur se décide à la génération, d'après l'objectif
    $("#chemin").hidden = true;
  }

  // --- les groupes de besoins

  async function chargerGroupes() {
    const t = etat.tableau;
    try {
      Object.assign(t, await api(`/api/classes/${t.classe.id}/groupes`));
      afficherGroupes();
    } catch (e) {
      $("#su-message").textContent = `Groupes illisibles : ${e.message}`;
    }
  }

  function afficherGroupes() {
    const t = etat.tableau;
    const bouton = (action, texte, classeCss = "secondaire petit") => el("button", { type: "button", class: classeCss, "data-action": action, texte });
    const deja = new Set(t.groupes.map((g) => `${g.nature}|${g.attendu || ""}`));
    const enregistres = t.groupes.map((g) => el("article", { class: "carte groupe", "data-groupe": String(g.id) },
      el("h3", { texte: g.nom }),
      el("p", { class: "infos", texte: g.attendu ? `${g.nature === "consolider" ? "À consolider" : "Pour aller plus loin"} : ${g.libelle_attendu}`
        : "Pour aller plus loin" }),
      el("p", { texte: `${g.eleves.length} élève(s) : ${nomsDesEleves(g.eleves)}` }),
      el("div", { class: "question-actions" },
        boutonGenerer(g.attendu, g.libelle_attendu, g.nature === "consolider" ? "facile" : "difficile",
          "Générer un exercice pour ce groupe", `groupe « ${g.nom} »`),
        bouton("modifier-groupe", "Modifier"), bouton("supprimer-groupe", "Supprimer…", "secondaire petit danger"))));
    const proposes = t.proposes.map((g, i) => [g, i]).filter(([g]) => !deja.has(`${g.nature}|${g.attendu || ""}`))
      .map(([g, i]) => el("article", { class: "carte groupe groupe-propose", "data-propose": String(i) },
        el("h3", {}, el("span", { class: "badge statut-genere", texte: "proposé" }), ` ${g.nom}`),
        el("p", { texte: `${g.eleves.length} élève(s) : ${nomsDesEleves(g.eleves)}` }),
        el("div", { class: "question-actions" }, bouton("enregistrer-groupe", "Enregistrer ce groupe", "petit"))));
    $("#su-groupes").replaceChildren(...(enregistres.length || proposes.length ? [...enregistres, ...proposes]
      : [el("p", { class: "note", texte: "Aucun groupe à proposer pour l'instant." })]));
  }

  function modifierGroupe(article, g) {
    const t = etat.tableau;
    article.replaceChildren(
      el("label", { for: `groupe-nom-${g.id}`, texte: "Nom du groupe" }),
      el("input", { id: `groupe-nom-${g.id}`, type: "text", maxlength: "120", value: g.nom }),
      el("fieldset", { class: "choix-eleves" }, el("legend", { texte: "Élèves du groupe" }),
        ...t.eleves.map((e) => el("label", { class: "case" },
          el("input", { type: "checkbox", value: String(e.id), checked: g.eleves.includes(e.id) }), ` ${nomEleve(e)}`))),
      el("div", { class: "question-actions" },
        el("button", { type: "button", class: "petit", "data-action": "enregistrer-modif", texte: "Enregistrer" }),
        el("button", { type: "button", class: "secondaire petit", "data-action": "annuler-modif", texte: "Annuler" })));
    article.querySelector("input").focus();
  }

  async function agirSurGroupe(evenement) {
    const bouton = evenement.target.closest("button");
    if (!bouton) return;
    if (bouton.dataset.generer !== undefined) { genererDepuisSuivi(bouton); return; }
    const t = etat.tableau;
    const article = bouton.closest("article");
    const g = article && article.dataset.groupe && t.groupes.find((x) => String(x.id) === article.dataset.groupe);
    const message = $("#su-message");
    try {
      if (bouton.dataset.action === "enregistrer-groupe") {
        const propose = t.proposes[parseInt(article.dataset.propose, 10)];
        await api(`/api/classes/${t.classe.id}/groupes`, propose);
        message.textContent = `Groupe « ${propose.nom} » enregistré.`;
      } else if (bouton.dataset.action === "modifier-groupe" && g) {
        modifierGroupe(article, g);
        return;
      } else if (bouton.dataset.action === "annuler-modif") {
        afficherGroupes();
        return;
      } else if (bouton.dataset.action === "enregistrer-modif" && g) {
        const nom = article.querySelector("input[type=text]").value.trim();
        const eleves = [...article.querySelectorAll("input[type=checkbox]:checked")].map((c) => parseInt(c.value, 10));
        await api(`/api/groupes/${g.id}`, { nom, eleves }, "PUT");
        message.textContent = `Groupe « ${nom} » modifié.`;
      } else if (bouton.dataset.action === "supprimer-groupe" && g) {
        const ok = await demander({ titre: `Supprimer le groupe « ${g.nom} »`, champ: false, ok: "Supprimer",
          texte: "Le groupe est effacé ; les élèves et leurs réponses ne changent pas." });
        if (ok === null) return;
        await api(`/api/groupes/${g.id}`, {}, "DELETE");
        message.textContent = `Groupe « ${g.nom} » supprimé.`;
      } else {
        return;
      }
      await chargerGroupes();
    } catch (e) {
      message.textContent = `Action refusée : ${e.message}`;
    }
  }

  // --- les exercices à travailler

  async function chargerPropositions() {
    const t = etat.tableau;
    try {
      t.propositions = await api(`/api/classes/${t.classe.id}/propositions`);
      afficherPropositions();
    } catch (e) {
      $("#su-message").textContent = `Exercices proposés illisibles : ${e.message}`;
    }
  }

  function tableau(titre, entetes, lignes) {
    return el("div", { class: "tableau-defilant" }, el("table", { class: "tableau" },
      el("caption", { class: "visuellement-cache", texte: titre }),
      el("thead", {}, el("tr", {}, ...entetes.map((h) => el("th", { scope: "col", texte: h })))), el("tbody", {}, ...lignes)));
  }

  function afficherPropositions() {
    const t = etat.tableau;
    const { validees, proposees } = t.propositions;
    const exercice = (p) => (p.exercice ? el("a", { href: `#/exercice/${p.exercice}`, texte: p.titre || p.exercice })
      : boutonGenerer(p.attendu, p.libelle_attendu, p.nature === "retravailler" ? "facile" : "difficile", "À générer…",
        `${NATURES[p.nature].toLowerCase()} : ${nomEleve(eleveDuSuivi(p.eleve_id))}`));
    const zone = [];
    if (validees.length) {
      zone.push(el("h3", { texte: `Validés (${validees.length})` }), tableau("Les exercices validés, par élève",
        ["Élève", "Pour", "Attendu du programme", "Exercice", "Actions"], validees.map((p) => el("tr", { "data-proposition": String(p.id) },
          el("td", { class: "sans-coupure", texte: nomEleve(eleveDuSuivi(p.eleve_id)) }), el("td", { texte: NATURES[p.nature] }),
          el("td", { texte: p.libelle_attendu }), el("td", {}, exercice(p)),
          el("td", {}, el("button", { type: "button", class: "secondaire petit", "data-action": "retirer", texte: "Retirer" }))))));
    } else {
      zone.push(el("p", { class: "note", texte: "Aucun exercice validé pour cette classe." }));
    }
    $("#btn-su-proposer").hidden = t.montrerProposees;
    if (t.montrerProposees) {
      if (!proposees.length) {
        zone.push(el("p", { class: "note", texte: "Rien à proposer : aucun élève n'est à consolider ni en réussite." }));
      } else {
        const gardees = proposees.length - t.ecartees.size;
        zone.push(el("h3", { texte: `Proposés (${proposees.length}) : décochez ceux que vous ne gardez pas` }),
          tableau("Les exercices proposés, à garder ou non", ["Garder", "Élève", "Pour", "Attendu du programme", "Exercice"],
            proposees.map((p, i) => el("tr", {},
              el("td", {}, el("input", { type: "checkbox", "data-index": String(i), checked: !t.ecartees.has(i),
                "aria-label": `Garder : ${NATURES[p.nature]}, ${nomEleve(eleveDuSuivi(p.eleve_id))}, ${p.libelle_attendu}` })),
              el("td", { class: "sans-coupure", texte: nomEleve(eleveDuSuivi(p.eleve_id)) }), el("td", { texte: NATURES[p.nature] }),
              el("td", { texte: p.libelle_attendu }), el("td", {}, exercice(p))))),
          el("div", { class: "actions" },
            el("button", { type: "button", "data-action": "valider", texte: `Valider la sélection (${gardees})` }),
            el("button", { type: "button", class: "lien", "data-action": "fermer", texte: "Annuler" })));
      }
    }
    $("#su-propositions").replaceChildren(...zone);
  }

  async function agirSurPropositions(evenement) {
    const t = etat.tableau;
    const caseGarder = evenement.target.closest("input[type=checkbox][data-index]");
    if (caseGarder) {
      const i = parseInt(caseGarder.dataset.index, 10);
      if (caseGarder.checked) t.ecartees.delete(i); else t.ecartees.add(i);
      const valider = $("#su-propositions button[data-action=valider]");
      if (valider) valider.textContent = `Valider la sélection (${t.propositions.proposees.length - t.ecartees.size})`;
      return;
    }
    const bouton = evenement.target.closest("button");
    if (!bouton) return;
    if (bouton.dataset.generer !== undefined) { genererDepuisSuivi(bouton); return; }
    const message = $("#su-message");
    try {
      if (bouton.dataset.action === "retirer") {
        await api(`/api/propositions/${bouton.closest("tr").dataset.proposition}`, {}, "DELETE");
        message.textContent = "Exercice retiré.";
      } else if (bouton.dataset.action === "fermer") {
        t.montrerProposees = false;
        afficherPropositions();
        return;
      } else if (bouton.dataset.action === "valider") {
        const gardees = t.propositions.proposees.filter((_, i) => !t.ecartees.has(i));
        const ok = await demander({ titre: "Valider les exercices à travailler", champ: false, ok: "Valider",
          texte: `${gardees.length} exercice(s) gardé(s) ; ils remplacent ceux déjà validés pour la classe.` });
        if (ok === null) return;
        const fait = await api(`/api/classes/${t.classe.id}/propositions`, { propositions: gardees.map((p) =>
          ({ eleve_id: p.eleve_id, nature: p.nature, attendu: p.attendu, exercice: p.exercice })) });
        t.montrerProposees = false;
        t.ecartees = new Set();
        message.textContent = `${fait.validees} exercice(s) validé(s).`;
      } else {
        return;
      }
      await chargerPropositions();
    } catch (e) {
      message.textContent = `Action refusée : ${e.message}`;
    }
  }

  // --- la fiche d'un élève

  async function ouvrirFiche(id, message = "") {
    $("#fi-message").textContent = message;
    let fiche;
    try {
      fiche = await api(`/api/eleves/${id}/suivi`);
    } catch (e) {
      $("#fi-titre").textContent = "Élève introuvable";
      $("#fi-infos").textContent = e.message;
      $("#table-fiche tbody").replaceChildren();
      $("#table-tentatives tbody").replaceChildren();
      return;
    }
    if (location.hash !== `#/suivi-eleve/${id}`) return;
    etat.fiche = fiche;
    const e = fiche.eleve;
    $("#fi-retour").href = `#/suivi/${e.classe_id}`;
    $("#fi-titre").textContent = nomEleve(e);
    $("#fi-infos").textContent = [e.classe, `n° ${e.numero}`, e.actif ? null : "désactivé"].filter(Boolean).join(" · ");
    $("#table-fiche tbody").replaceChildren(...(fiche.attendus.length ? fiche.attendus.map((a) => el("tr", {},
      el("td", { texte: a.libelle }),
      el("td", { class: "sans-coupure" }, el("span", { class: `case-suivi etat-${a.etat}`, "aria-hidden": "true", texte: SYMBOLES[a.etat] }),
        ` ${fiche.etats[a.etat]}`),
      el("td", { texte: `${a.explication}${a.taux === null ? "" : ` (${pourcent(a.taux)})`}` })))
      : [el("tr", {}, el("td", { colspan: "3", texte: "Pas encore de réponses." }))]));
    $("#table-tentatives tbody").replaceChildren(...fiche.tentatives.map((x) => el("tr", { "data-tentative": String(x.id),
      class: x.annulee ? "eleve-inactif" : null },
      el("td", { texte: date(x.date) }), el("td", { texte: x.titre || x.exercice }),
      el("td", { class: "nombre", texte: `${x.justes} / ${x.questions}` }),
      el("td", { texte: `${ORIGINES[x.origine] || x.origine}${x.annulee ? " · annulée" : ""}` }),
      el("td", {}, el("button", { type: "button", class: "secondaire petit", "data-annulee": x.annulee ? "0" : "1",
        texte: x.annulee ? "Rétablir" : "Annuler…" })))));
  }

  async function agirSurTentative(evenement) {
    const bouton = evenement.target.closest("button[data-annulee]");
    if (!bouton || !etat.fiche) return;
    const id = bouton.closest("tr").dataset.tentative;
    const annulee = bouton.dataset.annulee === "1";
    if (annulee) {
      const ok = await demander({ titre: "Annuler cet exercice", champ: false, ok: "Annuler l'exercice",
        texte: "Fait par erreur (un autre élève sur sa session, par exemple) : il ne comptera plus dans le suivi. " +
          "Vous pourrez le rétablir." });
      if (ok === null) return;
    }
    try {
      await api(`/api/tentatives/${id}/annuler`, { annulee });
      await ouvrirFiche(etat.fiche.eleve.id, annulee ? "Exercice annulé : il ne compte plus dans le suivi." : "Exercice rétabli.");
    } catch (e) {
      $("#fi-message").textContent = `Action refusée : ${e.message}`;
    }
  }

  // --- les cartes de connexion -------------------------------------------------------------------------

  function montrerCartes(titre, cartes, retour) {
    etat.cartes = { titre, cartes, retour };
    if (location.hash === "#/cartes") afficherCartes();
    else location.hash = "#/cartes";
  }

  function oublierCartes() {
    etat.cartes = null;
    $("#cartes").replaceChildren();
  }

  function afficherCartes() {
    const zone = $("#cartes");
    if (!etat.cartes) {
      $("#titre-cartes").textContent = "Cartes de connexion";
      $("#btn-imprimer").hidden = true;
      zone.replaceChildren(el("p", { class: "note", texte: "Plus de cartes à afficher : un code ne s'affiche qu'une " +
        "fois. Pour une nouvelle carte, ouvrez la classe et choisissez « Nouveau code »." }));
      return;
    }
    $("#titre-cartes").textContent = etat.cartes.titre;
    $("#cartes-retour").href = etat.cartes.retour;
    $("#btn-imprimer").hidden = false;
    zone.replaceChildren(...etat.cartes.cartes.map((c) => el("article", { class: "carte-eleve" },
      el("p", { class: "carte-classe", texte: `${c.classe} · ${c.annee} · n° ${c.numero}` }),
      el("p", { class: "carte-nom", texte: `${c.prenom} ${c.nom}` }),
      ...(c.connexion === "mot_de_passe"
        ? [el("p", { class: "carte-consigne", texte: "Ton mot de passe :" }), el("p", { class: "carte-mot-de-passe", texte: c.mot_de_passe })]
        : [el("p", { class: "carte-consigne", texte: "Ton code secret, dans l'ordre :" }),
          el("ol", { class: "carte-code" }, ...c.code.map((image) => el("li", {},
            el("img", { src: `/statique/codes/${image.image}.svg`, alt: "" }), el("span", { texte: image.nom }))))]),
      el("p", { class: "carte-pied", texte: "Garde-le pour toi : ne le montre à personne." }))));
  }

  // --- 1. la demande par sélections (lot A1) -----------------------------------------------------------------------
  //
  // L'enseignant choisit son exercice dans des listes : la classe, puis la matière (celles de la classe), le thème et
  // l'objectif du programme (facultatifs), la notion (celles que les générateurs savent faire dans cette classe,
  // GET /api/notions, regroupées par générateur et filtrées par le thème et l'objectif ; « Autre notion… » : un texte
  // libre, aiguillé comme avant). La phrase, facultative, est repliée sous les listes : l'analyse les remplit, et la
  // demande part comme avant tant que l'enseignant ne change pas la notion (l'ancien chemin, mêmes résultats).

  const AUTRE = "autre";
  const MAX_NOTIONS = 8; // une notion et jusqu'à 7 autres du même générateur (ce que la demande accepte)
  const cleNotion = (n) => `${n.generateur}|${n.precision}`;

  // la classe et la matière choisies la dernière fois, gardées dans ce navigateur (un réglage, aucune donnée d'élève)
  const cleDuChoix = () => `demande:${(etat.compte && etat.compte.id) || ""}`;
  function dernierChoix() {
    try { return JSON.parse(localStorage.getItem(cleDuChoix()) || "{}") || {}; } catch (_) { return {}; }
  }
  function retenirChoix() {
    const choix = dernierChoix();
    for (const champ of ["niveau", "matiere"]) if ($(`#${champ}`).value) choix[champ] = $(`#${champ}`).value;
    try {
      localStorage.setItem(cleDuChoix(), JSON.stringify(choix));
    } catch (_) { /* stockage indisponible : le choix vaut pour cette page */ }
  }

  // à l'ouverture : la classe et la matière de la dernière fois, puis leurs listes
  function preparerDemande() {
    const { niveau, matiere } = dernierChoix();
    if ([...$("#niveau").options].some((o) => o.value === niveau)) $("#niveau").value = niveau;
    remplirMatieres();
    if ([...$("#matiere").options].some((o) => o.value === matiere)) $("#matiere").value = matiere;
    remplirListes();
    choixDesCours();
  }

  function typeChoisi() {
    return etat.types.find((t) => t.nom === $("#type").value) || etat.types[0];
  }

  function choisirType() {
    const type = typeChoisi();
    if (!type) return;
    const niveau = $("#niveau").value;
    remplirSelect($("#niveau"), type.niveaux, {}, "— choisir —");
    $("#niveau").value = type.niveaux.includes(niveau) ? niveau : "";
    remplirMatieres();
    $("#nb_questions").min = type.questions_min;
    $("#nb_questions").max = type.questions_max;
  }

  // les matières de la classe (toutes, sans classe) ; `montrer` : celle de l'analyse, gardée même hors de la classe
  function remplirMatieres(montrer = null) {
    const type = typeChoisi();
    if (!type) return;
    const niveau = $("#niveau").value;
    const avant = montrer || $("#matiere").value;
    const deLaClasse = niveau && etat.matieresParNiveau[niveau]
      ? etat.matieresParNiveau[niveau].filter((m) => type.matieres.includes(m))
      : type.matieres.filter((m) => !ANCIENNES.includes(m));
    const liste = montrer && type.matieres.includes(montrer) && !deLaClasse.includes(montrer) ? [...deLaClasse, montrer] : deLaClasse;
    remplirSelect($("#matiere"), liste, MATIERES, "— choisir —");
    $("#matiere").value = liste.includes(avant) ? avant : "";
  }

  // une autre classe ou une autre matière : un autre programme, d'autres notions ; ce qui était choisi ne vaut plus
  function changerDeClasseOuDeMatiere() {
    retenirChoix();
    $("#filtre-attendu").value = "";
    etat.notionAnalysee = null;
    etat.cheminAnalyse = null;
    remplirListes();
    choixDesCours();
  }

  async function chargerNotions(matiere, niveau) {
    if (!matiere || !niveau) return [];
    const cle = `${matiere}|${niveau}`;
    if (!etat.notions[cle]) {
      etat.notions[cle] = (await api(`/api/notions?${new URLSearchParams({ matiere, niveau })}`)).notions;
    }
    return etat.notions[cle];
  }

  // le programme (thèmes, objectifs) et les notions des générateurs ; `choix` : { attendu, notion } à montrer (l'analyse,
  // le suivi d'une classe)
  async function remplirListes(choix = {}) {
    const matiere = $("#matiere").value, niveau = $("#niveau").value;
    const [programme, notions] = await Promise.all([
      chargerProgramme(matiere, niveau).catch((e) => ({ erreur: e.message })),
      chargerNotions(matiere, niveau).catch((e) => ({ erreur: e.message })),
    ]);
    // la matière ou la classe a changé pendant le chargement : d'autres listes sont en route
    if ($("#matiere").value !== matiere || $("#niveau").value !== niveau) return;
    remplirProgramme(programme, choix.attendu || "");
    etat.notionsDeLaClasse = Array.isArray(notions) ? notions : [];
    afficherNotions(choix.notion || null);
    if (notions && notions.erreur) {
      $('[data-champ="notion"] .source').textContent = `Notions des générateurs illisibles : ${notions.erreur}`;
    }
  }

  // --- le programme officiel (E2) : les thèmes et les objectifs de la matière à cette classe ------------------------

  async function chargerProgramme(matiere, niveau) {
    if (!matiere || !niveau) return null;
    const cle = `${matiere}|${niveau}`;
    if (!etat.programmes[cle]) {
      etat.programmes[cle] = await api(`/api/programmes?${new URLSearchParams({ matiere, niveau })}`);
    }
    return etat.programmes[cle];
  }

  const programmeChoisi = () => etat.programmes[`${$("#matiere").value}|${$("#niveau").value}`] || null;

  // des groupes par thème : « Tout le thème », puis ses attendus ; `vide` : la première option (le filtre de la banque)
  function optionsDuProgramme(select, programme, vide) {
    select.replaceChildren(el("option", { value: "", texte: vide }));
    for (const t of programme.themes) {
      select.append(el("optgroup", { label: t.theme },
        el("option", { value: t.id, texte: `Tout le thème : ${t.theme}`, "data-cherche": sansAccents(t.theme) }),
        ...t.attendus.map((a) => el("option", { value: a.id, texte: a.libelle,
          "data-cherche": sansAccents(`${t.theme} ${a.sous_theme || ""} ${a.libelle}`) }))));
    }
  }

  // `choisi` : un thème (« maths.6e.fractions ») ou un objectif (« maths.6e.fractions.09 ») ; son thème est choisi avec lui
  function remplirProgramme(programme, choisi = "") {
    const couvert = Boolean(programme && programme.couvert);
    const themes = couvert ? programme.themes : [];
    const duTheme = themes.find((t) => t.id === choisi || t.attendus.some((a) => a.id === choisi));
    remplirSelect($("#theme"), themes.map((t) => t.id), Object.fromEntries(themes.map((t) => [t.id, t.theme])),
      couvert ? "Tout le programme" : "Pas de référentiel");
    $("#theme").value = duTheme ? duTheme.id : "";
    $("#theme").disabled = !couvert;
    remplirObjectifs(duTheme && duTheme.id !== choisi ? choisi : "");
    if (programme && programme.erreur) $("#attendu-note").textContent = `Programme illisible : ${programme.erreur}`;
  }

  // les objectifs du thème choisi ; sans thème, tous ceux du programme, groupés par thème
  function remplirObjectifs(choisi = $("#attendu").value) {
    const select = $("#attendu");
    const programme = programmeChoisi();
    const couvert = Boolean(programme && programme.couvert);
    const theme = $("#theme").value;
    select.replaceChildren(el("option", { value: "", texte: !couvert ? "Pas de référentiel" : theme ? "Tout le thème" : "Aucun en particulier" }));
    const option = (t, a) => el("option", { value: a.id, texte: a.libelle,
      "data-cherche": sansAccents(`${t.theme} ${a.sous_theme || ""} ${a.libelle}`) });
    for (const t of couvert ? programme.themes : []) {
      if (theme && t.id !== theme) continue;
      if (theme) select.append(...t.attendus.map((a) => option(t, a)));
      else select.append(el("optgroup", { label: t.theme }, ...t.attendus.map((a) => option(t, a))));
    }
    select.disabled = !couvert;
    $("#filtre-attendu").disabled = !couvert;
    select.value = [...select.options].some((o) => o.value === choisi) ? choisi : "";
    filtrerAttendus();
    noterAttendu(programme);
  }

  function filtrerAttendus() {
    const filtre = sansAccents($("#filtre-attendu").value.trim());
    const select = $("#attendu");
    for (const option of select.querySelectorAll("option[data-cherche]")) {
      // l'objectif choisi reste toujours visible
      option.hidden = Boolean(filtre) && !option.dataset.cherche.includes(filtre) && option.value !== select.value;
    }
    for (const groupe of select.querySelectorAll("optgroup")) groupe.hidden = !groupe.querySelector("option:not([hidden])");
  }

  function noterAttendu(programme = programmeChoisi()) {
    const note = $("#attendu-note");
    const select = $("#attendu"), theme = $("#theme");
    if (!$("#matiere").value || !$("#niveau").value) {
      note.textContent = "Choisissez la classe et la matière pour voir le programme.";
    } else if (!programme || !programme.couvert) {
      note.textContent = "Pas encore de référentiel pour cette matière à cette classe : l'exercice ne sera rattaché à aucun objectif.";
    } else if (select.value) {
      note.textContent = `${select.selectedOptions[0].textContent} — ${programme.source.bo}.`;
    } else if (theme.value) {
      note.textContent = `Tout le thème « ${theme.selectedOptions[0].textContent} » — ${programme.source.bo}.`;
    } else {
      note.textContent = `Hors référentiel : l'exercice ne sera rattaché à aucun objectif du programme (${programme.source.bo}).`;
    }
  }

  function choisirTheme() {
    $("#filtre-attendu").value = "";
    remplirObjectifs();
    choisirObjectif();
  }

  function choisirObjectif() {
    // un objectif choisi dans tout le programme : son thème avec lui
    const objectif = $("#attendu").value;
    const programme = programmeChoisi();
    const theme = objectif && programme && programme.themes.find((t) => t.attendus.some((a) => a.id === objectif));
    if (theme && $("#theme").value !== theme.id) {
      $("#theme").value = theme.id;
      remplirObjectifs(objectif);
    }
    noterAttendu();
    preremplirNotionLibre();
    afficherNotions();
  }

  // sans notion écrite, le libellé de l'objectif (ou du thème) en tient lieu, dans le texte libre d'« Autre notion… »
  function preremplirNotionLibre() {
    const libre = $("#notion");
    if (libre.value.trim() && libre.value !== etat.notionAuto) return; // écrite par l'enseignant : elle reste
    const choisi = $("#attendu").value ? $("#attendu") : $("#theme").value ? $("#theme") : null;
    etat.notionAuto = choisi ? tronquer(choisi.selectedOptions[0].textContent, 120) : "";
    libre.value = etat.notionAuto;
  }

  // --- la notion : celles des générateurs de la classe, puis « Autre notion… » ---------------------------------------

  // la notion travaille-t-elle l'objectif, ou le thème, choisi ? (sans choix : oui)
  function travaille(n) {
    const objectif = $("#attendu").value, theme = $("#theme").value;
    if (objectif) return n.attendus.includes(objectif);
    if (theme) return n.attendus.some((a) => a.startsWith(`${theme}.`));
    return true;
  }

  // la notion choisie : { generateur, precisions } (précisions vides : toutes ses notions), { libre: true }, ou null
  function choixDeNotion() {
    const valeur = $("#notion-choix").value;
    if (valeur === AUTRE) return { libre: true };
    const n = etat.notionsVues.get(valeur);
    if (!n) return null;
    return { generateur: n.generateur, precisions: n.toutes ? [] : [n.precision, ...notionsCochees()] };
  }

  const notionsCochees = () => [...$("#notions-en-plus").querySelectorAll("input:checked")].map((c) => c.value);

  // la liste « Notion » : pour chaque générateur, « toutes ses notions », puis celles qui travaillent le thème ou l'objectif
  // choisi ; `choix` : celui à montrer (par défaut, l'actuel, s'il est encore dans la liste)
  function afficherNotions(choix = choixDeNotion()) {
    const select = $("#notion-choix");
    const pret = Boolean($("#matiere").value && $("#niveau").value);
    // la notion de l'analyse reste visible tant qu'on n'y touche pas : elle part comme avant (son texte)
    const analysee = (n) => etat.notionAnalysee !== null && choix && choix.generateur === n.generateur
      && (n.toutes ? !choix.precisions.length : choix.precisions.includes(n.precision));
    etat.notionsVues = new Map();
    select.replaceChildren(el("option", { value: "", texte: pret ? "— choisir —" : "Choisissez la classe et la matière" }));
    const groupes = new Map();
    for (const n of pret ? etat.notionsDeLaClasse : []) {
      if (!travaille(n) && !analysee(n)) continue;
      etat.notionsVues.set(cleNotion(n), n);
      if (!groupes.has(n.generateur)) {
        groupes.set(n.generateur, el("optgroup", { label: n.nom }));
        select.append(groupes.get(n.generateur));
      }
      groupes.get(n.generateur).append(el("option", { value: cleNotion(n), texte: n.toutes ? `${n.nom} : toutes les notions` : n.titre }));
    }
    if (pret) select.append(el("option", { value: AUTRE, texte: "Autre notion…" }));
    select.disabled = !pret;
    let valeur = "";
    if (choix && choix.libre) valeur = pret ? AUTRE : "";
    else if (choix && choix.generateur) {
      const principale = `${choix.generateur}|${choix.precisions[0] || ""}`;
      if (etat.notionsVues.has(principale)) valeur = principale;
    }
    // aucun générateur pour cette demande : le texte libre d'emblée
    if (!valeur && pret && !etat.notionsVues.size) valeur = AUTRE;
    select.value = valeur;
    if (!etat.notionsVues.has(valeur)) etat.notionAnalysee = null;
    afficherNotionsEnPlus(valeur && choix && choix.generateur ? choix.precisions.slice(1) : []);
    montrerNotionLibre();
    noterChemin();
  }

  // d'autres notions du même générateur, avec celle choisie (« le passé composé » et « les verbes du 2e groupe »)
  function afficherNotionsEnPlus(cochees = notionsCochees()) {
    const n = etat.notionsVues.get($("#notion-choix").value);
    const autres = n && !n.toutes
      ? [...etat.notionsVues.values()].filter((m) => m.generateur === n.generateur && !m.toutes && m.precision !== n.precision)
      : [];
    $("#notions-en-plus").replaceChildren(el("legend", { class: "visuellement-cache", texte: n ? `D'autres notions : ${n.nom}` : "" }),
      ...autres.map((m) => el("label", { class: "case" },
        el("input", { type: "checkbox", value: m.precision, checked: cochees.includes(m.precision) }), m.titre)));
    const bloc = $("#bloc-en-plus");
    bloc.hidden = !autres.length;
    if (notionsCochees().length) bloc.open = true;
    noterNotionsEnPlus();
  }

  function noterNotionsEnPlus() {
    const n = etat.notionsVues.get($("#notion-choix").value);
    const cochees = notionsCochees().length;
    $("#en-plus-titre").textContent = n ? `Avec d'autres notions de « ${n.nom} »${cochees ? ` (${cochees} en plus)` : ""}` : "";
    const plein = cochees >= MAX_NOTIONS - 1;
    for (const c of $("#notions-en-plus").querySelectorAll("input")) c.disabled = plein && !c.checked;
  }

  function montrerNotionLibre() {
    const libre = $("#notion-choix").value === AUTRE;
    $("#notion").hidden = !libre;
    $("#notion-libre-titre").hidden = !libre;
    $("#notion").required = libre;
  }

  // l'enseignant change de notion : la demande part par les listes (le générateur choisi, ses notions)
  function choisirNotion() {
    etat.notionAnalysee = null;
    etat.cheminAnalyse = null;
    afficherNotionsEnPlus([]);
    montrerNotionLibre();
    noterChemin();
    if ($("#notion-choix").value === AUTRE && !$("#notion").value.trim()) $("#notion").focus();
  }

  function choisirNotionsEnPlus() {
    etat.notionAnalysee = null;
    etat.cheminAnalyse = null;
    noterNotionsEnPlus();
    noterChemin();
  }

  // « La conjugaison : le passé simple, le futur » ; « La conjugaison » pour toutes ses notions
  function titreDuChoix() {
    const n = etat.notionsVues.get($("#notion-choix").value);
    const choix = choixDeNotion();
    return n.toutes ? n.nom : `${n.nom} : ${choix.precisions.join(", ")}`;
  }

  function texteDuChemin(procedural) {
    if (procedural && procedural.tables) {
      return `Questions tirées par le programme (${procedural.notion}), réponses lues dans des tables que vous avez ` +
        "relues : justes par construction. Aucun énoncé n'est écrit par le modèle.";
    }
    if (procedural) {
      return `Calculs faits par le programme (${procedural.notion}) : réponses justes par construction. Le modèle ne ` +
        "fait que réécrire certains énoncés.";
    }
    return "Exercice rédigé par le modèle, puis contrôlé automatiquement (N1 → N4). Hors mathématiques, le fond reste " +
      "à relire par vous.";
  }

  // le chemin annoncé : celui du générateur choisi dans les listes ; celui de l'analyse, tant que la demande analysée n'a
  // pas changé ; sinon rien (le texte libre est aiguillé à la génération : un générateur s'il le reconnaît, sinon le modèle)
  function noterChemin() {
    const chemin = $("#chemin");
    const n = etat.notionAnalysee === null ? etat.notionsVues.get($("#notion-choix").value) : null;
    const texte = n ? texteDuChemin({ notion: titreDuChoix(), tables: n.tables })
      : etat.cheminAnalyse ? texteDuChemin(etat.cheminAnalyse.procedural) : "";
    chemin.textContent = texte;
    chemin.hidden = !texte;
  }

  // --- la phrase, facultative : l'analyse remplit les listes -------------------------------------------------------

  async function analyser(evenement) {
    evenement.preventDefault();
    const phrase = $("#phrase").value.trim();
    const message = $("#analyse-etat");
    if (!phrase) {
      message.textContent = "Écrivez d'abord votre demande.";
      $("#phrase").focus();
      return;
    }
    $("#btn-analyser").disabled = true;
    // pendant l'analyse, les listes de la demande d'avant restent affichées : « Générer » la produirait (répétition de
    // l'essai, phase 7) ; il redevient actif les listes remplies (le programme de la nouvelle classe compris), sauf si
    // une génération tourne encore
    const generer = $("#btn-generer"), occupeAvant = generer.disabled;
    generer.disabled = true;
    message.textContent = "Analyse en cours…";
    try {
      const resultat = await api("/api/analyser", { phrase });
      await remplirFormulaire(resultat);
      message.textContent = resultat.duree_modele_s
        ? `Analyse terminée (le modèle a complété en ${duree(resultat.duree_modele_s)}).`
        : "Analyse terminée.";
    } catch (e) {
      message.textContent = `Analyse impossible : ${e.message}`;
    } finally {
      $("#btn-analyser").disabled = false;
      generer.disabled = occupeAvant && Boolean(etat.generation);
    }
  }

  // les listes remplies d'après une demande (l'analyse de la phrase, le suivi d'une classe) ; la notion de l'analyse :
  // son générateur et ses notions dans la liste, si elles y sont ; sinon le texte libre. La demande part comme avant
  // (la notion écrite de la phrase) ; si l'analyse n'a pas écrit de notion, par les listes : le générateur et les
  // notions qu'elle y a mis (sans notion, le serveur prendrait le libellé de l'objectif, qui peut aiguiller ailleurs ;
  // critère du lot A1 : « le passé composé des verbes du 2e groupe »)
  function remplirFormulaire(resultat) {
    const r = resultat.requete;
    $("#type").value = r.type || "qcm";
    choisirType();
    $("#niveau").value = [...$("#niveau").options].some((o) => o.value === r.niveau) ? r.niveau : "";
    $("#matiere").value = "";
    remplirMatieres(r.matiere || null);
    $("#nb_questions").value = r.nb_questions || 5;
    $("#difficulte").value = r.difficulte || "";
    $("#precisions").value = r.demande_enseignant || "";
    $("#filtre-attendu").value = "";
    $("#notion").value = r.notion || "";
    etat.notionAuto = "";
    const p = resultat.procedural;
    etat.cheminAnalyse = { procedural: p };
    etat.notionAnalysee = p && r.notion ? r.notion : null;
    const choix = p ? { generateur: p.nom, precisions: p.precisions || [] } : r.notion ? { libre: true } : null;
    marquerSources(resultat);
    retenirChoix();
    $("#remarques").replaceChildren(...(resultat.remarques || []).map((t) => el("li", { texte: t })));
    const listes = remplirListes({ attendu: r.attendu || "", notion: choix }).then(() => {
      // le générateur de l'analyse n'est pas dans les listes (« la table de 7 ») : le texte libre, aiguillé comme avant ;
      // sans notion écrite, celles que le générateur tirerait (« les tables de 2, 3, 4 et 5 »)
      if (p && !$("#notion-choix").value && !$("#notion-choix").disabled) {
        $("#notion-choix").value = AUTRE;
        if (!$("#notion").value.trim() && (p.precisions || []).length) $("#notion").value = tronquer(p.precisions.join(", "), 120);
        etat.notionAnalysee = null;
        montrerNotionLibre();
        noterChemin();
      }
    });
    montrerFormulaire();
    return listes; // l'analyse l'attend avant de rendre « Générer »
  }

  // ce que l'analyse a deviné ou laissé au modèle : à vérifier ; l'objectif deviné, sur le thème ou sur l'objectif
  function marquerSources(resultat) {
    const r = resultat.requete;
    const aVerifier = new Set(resultat.a_verifier || []);
    const champDeLAttendu = r.attendu && !/\.\d{2}$/.test(r.attendu) ? "theme" : "attendu";
    for (const champ of document.querySelectorAll("#form-requete .champ")) {
      let nom = champ.dataset.champ;
      if (nom === "theme" || nom === "attendu") nom = nom === champDeLAttendu ? "attendu" : null;
      const marque = nom !== null && aVerifier.has(nom);
      champ.classList.toggle("a-verifier", marque);
      const source = champ.querySelector(".source");
      const texte = nom === "attendu" ? "proposé d'après la notion : à vérifier" : SOURCES[(resultat.sources || {})[nom]];
      if (source) source.textContent = marque ? texte || "à choisir" : "";
    }
  }

  function montrerFormulaire() {
    choixDesCours();
    $("#requete-erreur").hidden = true;
    $("#form-requete").scrollIntoView({ behavior: "smooth", block: "start" });
  }

  // --- 2. générer -------------------------------------------------------------------------------

  async function generer(evenement) {
    evenement.preventDefault();
    const erreur = $("#requete-erreur");
    const formulaire = $("#form-requete");
    if (!formulaire.checkValidity()) {
      const invalide = formulaire.querySelector(":invalid");
      const libelle = invalide && formulaire.querySelector(`label[for="${invalide.id}"]`);
      erreur.textContent = `À compléter : ${libelle ? libelle.textContent : "un champ"}.`;
      erreur.hidden = false;
      if (invalide) invalide.focus();
      return;
    }
    erreur.hidden = true;
    const nombre = parseInt($("#nb_questions").value, 10);
    // la notion : le générateur et ses notions choisis dans les listes, transmis tels quels (lot A1) ; la notion de la
    // phrase analysée, tant que l'enseignant n'y a pas touché (l'ancien chemin) ; le texte libre d'« Autre notion… »
    const choix = choixDeNotion();
    let notion = null, generateur = null, precisions = null;
    if (!choix || choix.libre) notion = $("#notion").value.trim() || null;
    else if (etat.notionAnalysee !== null) notion = etat.notionAnalysee || null;
    else {
      ({ generateur, precisions } = choix);
      notion = tronquer(precisions.join(", ") || etat.notionsVues.get($("#notion-choix").value).nom, 120);
    }
    const corps = {
      type: $("#type").value,
      matiere: $("#matiere").value || null,
      niveau: $("#niveau").value || null,
      notion,
      nb_questions: Number.isNaN(nombre) ? null : nombre,
      difficulte: $("#difficulte").value || null,
      demande_enseignant: $("#precisions").value.trim() || null,
      attendu: $("#attendu").value || $("#theme").value || null,
      ...(generateur ? { generateur, precisions } : {}),
      cours: $("#avec-cours").checked,
      cours_ids: $("#avec-cours").checked && $("#quel-cours").value ? [parseInt($("#quel-cours").value, 10)] : null,
    };
    $("#btn-generer").disabled = true;
    try {
      const tache = await api("/api/generations", corps);
      suivreGeneration(tache);
    } catch (e) {
      erreur.textContent = `Génération impossible : ${e.message}`;
      erreur.hidden = false;
      $("#btn-generer").disabled = false;
    }
  }

  const enCours = (vue) => vue.etat === "en_attente" || vue.etat === "en_cours";

  async function annulerTache(ident) {
    try {
      return await api(`/api/generations/${ident}/annuler`, {});
    } catch (e) {
      return { erreurAnnulation: e.message };
    }
  }

  function suivreGeneration(tache) {
    clearTimeout(etat.suivi);
    etat.generation = tache.id;
    $("#progression").hidden = false;
    $("#prog-erreur").hidden = true;
    $("#btn-generer").disabled = true;
    afficherProgression(tache);
    if (tache.etat === "en_attente" || tache.etat === "en_cours") {
      const relire = async () => {
        try {
          const vue = await api(`/api/generations/${tache.id}`);
          afficherProgression(vue);
          if (vue.etat === "en_attente" || vue.etat === "en_cours") etat.suivi = setTimeout(relire, INTERVALLE_MS);
          else finGeneration(vue);
        } catch (e) {
          $("#prog-message").textContent = `Suivi interrompu : ${e.message}`;
          $("#btn-generer").disabled = false;
        }
      };
      etat.suivi = setTimeout(relire, INTERVALLE_MS);
    } else {
      finGeneration(tache);
    }
  }

  function afficherProgression(vue) {
    const p = vue.progression || {};
    const barre = $("#prog-barre");
    let message = p.message || "Démarrage…";
    if (vue.etat === "en_attente") {
      message = vue.devant ? `En attente : ${vue.devant} génération(s) avant celle-ci.` : "En attente…";
    }
    $("#prog-message").textContent = message;
    if (p.sur && p.question) {
      barre.max = p.sur;
      barre.value = Math.min(p.question, p.sur);
      barre.textContent = `question ${p.question} sur ${p.sur}`;
    } else if (vue.etat === "termine") {
      barre.max = 1;
      barre.value = 1;
    } else {
      barre.removeAttribute("value"); // barre indéterminée : lecture de la demande, vérification…
    }
    $("#prog-temps").textContent = vue.ecoule_s !== undefined ? `Temps écoulé : ${duree(vue.ecoule_s)}` : "";
    const bouton = $("#btn-annuler-generation");
    bouton.hidden = !enCours(vue);
    bouton.disabled = Boolean(vue.annulation);
    if (vue.annulation && enCours(vue)) {
      $("#prog-message").textContent = "Annulation demandée : le modèle s'arrête dès qu'il donne signe de vie " +
        "(pendant la lecture de la demande, il faut attendre qu'il ait fini de la lire).";
    }
    $("#prog-journal").replaceChildren(
      ...(vue.journal || []).map((j) => el("li", {}, el("span", { class: "temps", texte: duree(j.t) }), " ", j.message)));
  }

  function finGeneration(vue) {
    $("#btn-generer").disabled = false;
    $("#btn-annuler-generation").hidden = true;
    etat.generation = null;
    if (vue.etat === "annule") {
      $("#prog-message").textContent = "Génération annulée : rien n'a été enregistré.";
      $("#prog-erreur").hidden = true;
      return;
    }
    if (vue.etat === "termine" && vue.exercice) {
      const lien = el("a", { href: `#/exercice/${vue.exercice}`, texte: "ouvrir la relecture" });
      $("#prog-message").replaceChildren("Exercice prêt : ", lien, ".");
      if (!$("#vue-generer").hidden) location.hash = `#/exercice/${vue.exercice}`;
      return;
    }
    const bloc = $("#prog-erreur");
    const erreur = vue.erreur || { message: "échec inconnu" };
    bloc.replaceChildren(el("p", { texte: erreur.message }));
    if (erreur.erreurs && erreur.erreurs.length) {
      bloc.append(el("ul", {}, ...erreur.erreurs.map((m) => el("li", { texte: m }))));
    }
    bloc.append(el("p", { texte: "Vous pouvez modifier la demande ci-dessus et relancer la génération." }));
    bloc.hidden = false;
  }

  async function reprendreSuivi() {
    // la page a été rechargée pendant une génération : on la retrouve
    try {
      const { taches } = await api("/api/generations");
      const encours = taches.find((t) => t.nature === "generation" && (t.etat === "en_cours" || t.etat === "en_attente"));
      if (encours) suivreGeneration(encours);
    } catch (_) { /* rien à reprendre */ }
  }

  // --- banque -----------------------------------------------------------------------------------

  async function chargerAFaire() {
    // l'accueil reste utilisable sans ces rappels
    const [relire, bloques] = await Promise.allSettled([api("/api/exercices?statut=genere"), api("/api/eleves/bloques")]);
    const aRelire = relire.status === "fulfilled" ? relire.value.exercices : [];
    if (location.hash && location.hash !== "#/generer") return;
    const lignes = [];
    // E8 : un élève bloqué après 5 codes faux attend son enseignant, en classe : en tête
    const parClasse = new Map();
    for (const b of bloques.status === "fulfilled" ? bloques.value.eleves : []) {
      if (!parClasse.has(b.classe_id)) parClasse.set(b.classe_id, { classe: b.classe, noms: [] });
      parClasse.get(b.classe_id).noms.push(`${b.prenom} ${b.nom}`);
    }
    for (const [id, { classe, noms }] of parClasse) {
      const combien = noms.length > 1 ? `${noms.length} élèves bloqués` : "1 élève bloqué";
      lignes.push(el("li", {}, el("a", { href: `#/classe/${id}` },
        el("span", { texte: `${combien} en ${classe} (5 codes faux) : ${noms.join(", ")}` }), chevron())));
    }
    if (aRelire.length) {
      lignes.push(el("li", {}, el("a", { href: "#/banque", "data-statut": "genere" },
        el("span", { texte: aRelire.length > 1 ? `${aRelire.length} exercices à relire` : "1 exercice à relire" }), chevron())));
    }
    $("#a-faire").replaceChildren(...lignes);
    $("#bloc-a-faire").hidden = !lignes.length;
  }

  function chevron() {
    const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
    svg.setAttribute("aria-hidden", "true");
    const use = document.createElementNS("http://www.w3.org/2000/svg", "use");
    use.setAttribute("href", "#i-chevron");
    svg.append(use);
    return svg;
  }

  async function chargerBanque() {
    const parametres = new URLSearchParams();
    for (const [cle, id] of [["matiere", "#filtre-matiere"], ["niveau", "#filtre-niveau"], ["statut", "#filtre-statut"],
      ["recherche", "#filtre-recherche"], ["attendu", "#filtre-programme"]]) {
      if ($(id).value.trim()) parametres.set(cle, $(id).value.trim());
    }
    const message = $("#banque-etat");
    message.textContent = "Chargement…";
    if (etat.entrainement && !etat.filtreLot) {
      // la première fois : le lot s'ouvre sur les exercices pré-relus par Claude, s'il y en a
      etat.filtreLot = true;
      const lot = await chargerLot();
      if (lot && lot.prerelecture.en_cours && $("#filtre-statut").value === "genere") {
        $("#filtre-statut").value = "prerelu";
        parametres.set("statut", "prerelu");
      }
    } else if (etat.entrainement) {
      chargerLot();
    }
    try {
      const { exercices } = await api(`/api/exercices?${parametres}`);
      const lignes = exercices.map((x) => el("tr", {},
        el("td", { texte: date(x.date) }),
        el("td", {}, el("a", { href: `#/exercice/${x.id}`, texte: x.titre || x.id }),
          x.notion ? el("span", { class: "sous-titre", texte: x.notion }) : null),
        el("td", { texte: MATIERES[x.matiere] || x.matiere || "—" }),
        el("td", { texte: x.niveau || "—" }),
        el("td", { class: "nombre", texte: String(x.questions) }),
        el("td", { texte: x.origine === "procedural" ? "programme" : "modèle" }),
        el("td", {}, etat.entrainement ? signalements(x) : controles(x)),
        el("td", {}, badgeStatut(x.statut, Boolean(x.prerelecture)),
          x.prerelecture ? el("span", { class: "avis-ligne", texte: avisEnLigne(x.prerelecture) }) : null)));
      $("#table-banque tbody").replaceChildren(...lignes);
      const statut = $("#filtre-statut").value;
      const lot = etat.lot && etat.lot.prerelecture;
      const pasVus = lot ? etat.lot.a_relire - lot.en_cours : 0;
      const compte = !exercices.length ? "Aucun exercice ne correspond."
        : etat.entrainement && statut === "prerelu"
          ? `${exercices.length} exercice(s) en cours de relecture, dans l'ordre de relecture.`
            + (pasVus ? ` Il en reste ${pasVus} à relire, que Claude n'a pas encore vus.` : "")
          : etat.entrainement && statut === "genere"
            ? `${exercices.length} exercice(s) à relire, dans l'ordre de relecture : les matières et les classes en alternance.`
            : `${exercices.length} exercice(s).`;
      message.textContent = etat.annonce ? `${etat.annonce} ${compte}` : compte;
      etat.annonce = null;
    } catch (e) {
      message.textContent = `Banque illisible : ${e.message}`;
    }
  }

  async function remplirFiltreProgramme() {
    const select = $("#filtre-programme");
    const matiere = $("#filtre-matiere").value;
    const niveau = $("#filtre-niveau").value;
    select.replaceChildren(el("option", { value: "", texte: matiere && niveau ? "Tous" : "Choisir matière et classe" }));
    select.disabled = true;
    let programme = null;
    try {
      programme = await chargerProgramme(matiere, niveau);
    } catch (_) { /* filtre indisponible : la banque reste lisible */ }
    if ($("#filtre-matiere").value !== matiere || $("#filtre-niveau").value !== niveau) return;
    if (programme && programme.couvert) {
      optionsDuProgramme(select, programme, "Tous");
      select.disabled = false;
    } else if (matiere && niveau) {
      select.replaceChildren(el("option", { value: "", texte: "Pas de référentiel" }));
    }
  }

  function controles(x) {
    if (x.a_corriger) return el("span", { class: "badge n4-faux", texte: `✘ ${x.a_corriger} à corriger` });
    if (x.a_relire) return el("span", { class: "badge n4-a_relire", texte: `? ${x.a_relire} à relire` });
    return el("span", { class: "badge n4-verifie", texte: "✔" });
  }

  function signalements(x) {
    if (!x.signalements) return el("span", { class: "infos", texte: "—" });
    return el("span", { class: "signalements", texte: x.signalements > 1 ? `${x.signalements} signalements` : "1 signalement" });
  }

  // --- le lot d'entraînement (plan IA, IA3) : relire, au suivant, rejeter en disant pourquoi ------------------

  function preparerEntrainement(aveugle = false) {
    etat.entrainement = true;
    etat.aveugle = Boolean(aveugle);
    const nom = etat.aveugle ? "Relecture à l'aveugle" : "Lot d'entraînement";
    document.title = `${nom} — Générateur d'exercices`;
    for (const lien of document.querySelectorAll("#nav-principale a[data-vue]")) lien.hidden = lien.dataset.vue !== "banque";
    $('#nav-principale a[data-vue="banque"] .menu-nom').textContent = nom;
    $("#titre-banque").textContent = nom;
    $("#table-banque caption").textContent = etat.aveugle ? "Les exercices des deux modèles, mélangés"
      : "Les exercices du lot, dans l'ordre de relecture";
    if (etat.aveugle) {
      $("#lot-intro").textContent = "Sur les mêmes demandes, le modèle de base et le modèle entraîné ont chacun écrit "
        + "un exercice ; les voici mélangés, sans rien qui dise lequel les a écrits. Décidez comme d'habitude : accepter, "
        + "ou rejeter en cochant pourquoi. Le bilan dévoilera les modèles une fois tout relu.";
      $("#btn-supprimer").hidden = true; // chaque exercice compte dans la comparaison
    }
    $("#lot-intro").hidden = false;
    $("#lot-etat").hidden = false;
    $("#vue-banque").classList.add("lot");
    // « En cours de relecture » : pré-relus par Claude, pas encore décidés ; seulement dans le lot
    if (!etat.aveugle) $('#filtre-statut option[value="genere"]').after(el("option", { value: "prerelu", texte: STATUTS.prerelu }));
    $("#filtre-statut").value = "genere";
    $("#btn-accepter").textContent = "Accepter et passer au suivant";
    $("#btn-passer").hidden = false;
    $("#btn-telecharger").hidden = true;
  }

  async function chargerLot() {
    try {
      etat.lot = await api("/api/entrainement");
    } catch (e) {
      $("#lot-detail").textContent = `Relecture illisible : ${e.message}`;
      return null;
    }
    afficherLot();
    return etat.lot;
  }

  function afficherLot() {
    const l = etat.lot;
    const atteint = l.relus >= l.objectif_relus;
    $("#lot-etat").classList.toggle("atteint", atteint);
    $("#lot-relus").replaceChildren(atteint ? (l.aveugle ? "Relecture finie : " : "Échantillon relu : ") : "Relus : ",
      el("strong", { texte: String(l.relus) }), ` sur ${l.objectif_relus}` + (atteint ? " ✓" : ""));
    $("#lot-progression").max = l.objectif_relus;
    $("#lot-progression").value = Math.min(l.relus, l.objectif_relus);
    $("#lot-progression").textContent = `${l.relus} sur ${l.objectif_relus}`;
    const accord = (n, mot) => `${n} ${mot}${n > 1 ? "s" : ""}`;
    const p = l.prerelecture;
    const decisions = `${accord(l.acceptes, "accepté")}, ${accord(l.rejetes, "rejeté")} ; `
      + `${accord(l.corrections, "question")} ${l.corrections > 1 ? "corrigées" : "corrigée"}. `;
    if (l.aveugle) { // plan IA, IA4.3 : ni pré-relecture, ni jeu de données ; le bilan dévoile les modèles
      $("#lot-detail").textContent = decisions + (atteint
        ? "Tout est relu : le bilan dévoile les modèles (python -m generateur.entrainement aveugle bilan)."
        : "Rien n'indique quel modèle a écrit l'exercice ; deux exercices sur la même notion viennent chacun de l'un d'eux.");
      $("#lot-a-revoir").hidden = true;
      $("#lot-jeu").hidden = true;
      $("#btn-lot-suivant").disabled = !l.ordre.length;
      return;
    }
    if (atteint) {
      $("#lot-detail").textContent = decisions + (p.decides ? `Vous avez suivi l'avis de Claude ${p.suivis} fois sur ${p.decides}.`
        : "Vous pouvez continuer : chaque exercice accepté compte.");
    } else if (p.en_cours) {
      $("#lot-detail").replaceChildren(
        el("span", { class: "prerelus", texte: p.en_cours > 1 ? `Claude a pré-relu les ${p.en_cours} suivants` : "Claude a pré-relu le suivant" }),
        ` : ${p.en_cours > 1 ? "ils sont" : "il est"} en cours de relecture et ${p.en_cours > 1 ? "attendent" : "attend"} votre `
        + "décision. Son avis est un conseil, c'est vous qui acceptez ou rejetez.");
    } else {
      $("#lot-detail").textContent = decisions + "Corriger une question (Modifier, Régénérer) est ce qui apprend le plus au modèle.";
    }
    // les exercices acceptés avant la pré-relecture, sans avoir vu l'avis : ceux que Claude trouve à corriger ou à rejeter
    const aRevoir = [[p.acceptes_a_corriger, "à corriger"], [p.acceptes_a_rejeter, "à rejeter"]].filter(([n]) => n);
    $("#lot-a-revoir").hidden = !aRevoir.length;
    if (aRevoir.length) {
      const verbe = aRevoir[0][0] > 1 ? "sont" : "est";
      $("#lot-a-revoir").replaceChildren(`Il a aussi relu ${p.acceptes_avant > 1
        ? `les ${p.acceptes_avant} exercices déjà acceptés` : "l'exercice déjà accepté"} : `
        + aRevoir.map(([n, quoi], i) => (i ? `${n} ${quoi}` : `${n} ${verbe} ${quoi}`)).join(", ") + ". ",
      el("a", { href: "#/banque", id: "lot-voir-acceptes", texte: "Les voir" }));
    }
    $("#btn-lot-suivant").disabled = !l.ordre.length;
    $("#lot-jeu").hidden = !atteint;
    const j = l.jeu;
    $("#table-jeu tbody").replaceChildren(...[
      ["Relus et acceptés dans le lot", j.acceptes_lot],
      ["Générateur procédural, sans erreur (calculs justes par construction, non relus)", j.proceduraux],
      ["Vos exercices acceptés dans la banque", j.acceptes_banque],
      [el("span", {}, el("strong", { texte: "Total" }), el("span", { class: "sous-titre", texte: `objectif avant d'entraîner : ${j.objectif}` })),
        el("strong", { texte: String(j.total) })],
      ["Questions corrigées (paires avant, après)", j.paires],
      ["Rejets avec un motif (ce qu'il faut éviter)", j.motifs],
    ].map(([source, nombre]) => el("tr", {}, el("td", {}, source), el("td", { class: "nombre" }, typeof nombre === "number" ? String(nombre) : nombre))));
  }

  // le prochain exercice à relire, dans l'ordre de relecture : ni celui qu'on quitte, ni ceux passés (sauf s'il ne
  // reste qu'eux)
  function suivantDuLot(quitte) {
    const ordre = ((etat.lot && etat.lot.ordre) || []).filter((id) => id !== quitte);
    return ordre.find((id) => !etat.passes.has(id)) || ordre[0] || null;
  }

  async function allerAuSuivant(quitte) {
    if (!etat.lot) await chargerLot();
    const suivant = suivantDuLot(quitte);
    if (suivant) {
      location.hash = `#/exercice/${suivant}`;
    } else {
      etat.annonce = "Plus aucun exercice à relire.";
      etat.annonceLot = null;
      location.hash = "#/banque";
    }
  }

  async function deciderDansLeLot(decision, motif = null, motifs = null) {
    const quitte = etat.exercice;
    if (!quitte) return;
    try {
      await api(`/api/exercices/${quitte}/decision`, { decision, motif, motifs });
    } catch (e) {
      $("#ex-message").textContent = `Décision non enregistrée : ${e.message}`;
      return;
    }
    etat.passes.delete(quitte);
    etat.annonceLot = decision === "accepter" ? "Exercice accepté." : "Exercice rejeté, avec votre motif.";
    await chargerLot();
    allerAuSuivant(quitte);
  }

  // la boîte « Rejeter : pourquoi ? » : {motifs, precisions}, ou null si annulé
  function demanderPourquoi() {
    const dialogue = $("#dialogue-rejeter");
    $("#rej-motifs").replaceChildren(el("legend", { class: "visuellement-cache", texte: "Ce qui ne va pas" }),
      ...((etat.lot && etat.lot.motifs_de_rejet) || []).map((m) => el("label", { class: "case" },
        el("input", { type: "checkbox", value: m.code }), ` ${m.libelle}`)));
    $("#rej-precisions").value = "";
    // l'avis de Claude coche les motifs et remplit les précisions, à changer au besoin
    const avis = etat.donnees && etat.donnees.prerelecture;
    const repris = Boolean(avis && avis.avis !== "bon" && ((avis.motifs || []).length || avis.precisions));
    if (repris) {
      for (const c of $("#rej-motifs").querySelectorAll("input")) c.checked = avis.motifs.includes(c.value);
      $("#rej-precisions").value = avis.precisions || "";
    }
    $("#rej-avis").hidden = !repris;
    return new Promise((resoudre) => {
      const fermer = (valeur) => {
        $("#form-rejeter").onsubmit = null;
        $("#rej-annuler").onclick = null;
        dialogue.onclose = null;
        if (dialogue.open) dialogue.close();
        resoudre(valeur);
      };
      $("#form-rejeter").onsubmit = (e) => {
        e.preventDefault();
        fermer({ motifs: [...$("#rej-motifs").querySelectorAll("input:checked")].map((c) => c.value),
          precisions: $("#rej-precisions").value.trim() });
      };
      $("#rej-annuler").onclick = () => fermer(null);
      dialogue.onclose = () => { if (!dialogue.open) fermer(null); };
      dialogue.showModal();
      const premiere = $("#rej-motifs input");
      if (premiere) premiere.focus();
    });
  }

  // prerelu : un exercice du lot pré-relu par Claude et pas encore décidé, « En cours de relecture » (plan IA, IA3)
  function badgeStatut(statut, prerelu = false) {
    const s = statut === "genere" && prerelu ? "prerelu" : statut;
    return el("span", { class: `badge statut-${s}`, texte: STATUTS[s] || s });
  }

  // « Claude : à corriger (questions 2 et 4) »
  function avisEnLigne(p) {
    const n = p.questions || [];
    const liste = n.length > 1 ? `${n.slice(0, -1).join(", ")} et ${n.at(-1)}` : String(n[0]);
    return `Claude : ${AVIS[p.avis] || p.avis}` + (p.avis === "a_corriger" && n.length
      ? ` (question${n.length > 1 ? "s" : ""} ${liste})` : "");
  }

  // --- exercice : relecture, aperçu, décision ---------------------------------------------------

  async function ouvrirExercice(ident, garderMessage = false) {
    if (!garderMessage) $("#ex-message").textContent = "";
    if (etat.exercice !== ident) {
      // un autre exercice : aucune décision tant qu'il n'est pas chargé (« Accepter et passer au suivant », cliqué deux
      // fois vite, accepterait sinon celui qu'on vient de quitter)
      etat.exercice = null;
      for (const b of document.querySelectorAll("#ex-actions button")) b.disabled = true;
    }
    let donnees;
    try {
      donnees = await api(`/api/exercices/${ident}`);
    } catch (e) {
      if (location.hash !== `#/exercice/${ident}`) return;
      viderExercice();
      $("#ex-titre").textContent = "Exercice introuvable";
      $("#ex-message").textContent = e.message;
      return;
    }
    // l'enseignant a ouvert un autre exercice pendant le chargement : la réponse arrivée en retard est ignorée
    if (location.hash !== `#/exercice/${ident}`) return;
    etat.exercice = ident;
    etat.donnees = donnees;
    $("#ex-actions").hidden = false;
    const { exercice: x, resume, relecture } = donnees;
    const meta = x.meta || {};
    $("#ex-titre").textContent = x.titre || ident;
    $("#ex-statut").replaceWith(Object.assign(badgeStatut(resume.statut, Boolean(donnees.prerelecture)), { id: "ex-statut" }));
    afficherAvis(donnees.prerelecture);
    const origine = meta.origine === "procedural"
      ? `générateur procédural (${meta.generateur})` + (meta.modele ? `, énoncés réécrits par ${meta.modele}` : "")
      : `modèle ${meta.modele || "?"}`;
    $("#ex-infos").textContent = [MATIERES[x.matiere] || x.matiere, x.niveau, x.notion,
      `${x.questions.length} questions`, origine, meta.duree_s !== undefined ? `généré en ${duree(meta.duree_s)}` : null,
      meta.tentatives > 1 ? `${meta.tentatives} tentatives` : null, date(meta.date),
      meta.cours ? `d'après vos cours (${[...new Set((meta.cours.passages || []).map((p) => p.cours))].join(", ")})` : null]
      .filter(Boolean).join(", ");
    const programme = meta.programme;
    $("#ex-programme").hidden = !programme;
    if (programme) {
      const libelles = programme.libelles || programme.attendus;
      $("#ex-programme").textContent = `Programme officiel (${programme.source}) : ` +
        libelles.map((l) => `« ${l} »`).join(" ; ") + (programme.choisi ? "" : " (rattaché par le générateur)");
    }
    afficherValidation(x, relecture);
    afficherQuestions(x, relecture, donnees.prerelecture);
    $("#ex-apercu").src = `/api/exercices/${ident}/apercu?v=${Date.now()}`;
    $("#btn-telecharger").href = `/api/exercices/${ident}/telecharger`;
    $("#btn-telecharger").setAttribute("download", `${ident}.html`);
    $("#ex-retour").href = `#/${etat.origine}`;
    $("#ex-retour").textContent = etat.entrainement ? (etat.aveugle ? "← Relecture à l'aveugle" : "← Lot d'entraînement")
      : etat.origine === "generer" ? "← Créer un exercice" : "← Banque";
    afficherRang(resume.statut);
    afficherVue("exercice"); // la rubrique du menu suit l'origine
    etat.statut = resume.statut;
    etat.valide = relecture.valide;
    occuper(donnees.occupe);
    afficherPublication(ident);
    if (!garderMessage) $("#ex-titre").focus();
    if (donnees.occupe && !etat.regeneration) reprendreRegeneration(ident);
  }

  // plan IA, IA3 : « 38e exercice relu sur 150 », pour un exercice du lot pas encore relu ; le message de la décision
  // prise sur le précédent
  async function afficherRang(statut) {
    const rang = $("#ex-rang");
    rang.hidden = true;
    if (!etat.entrainement) return;
    if (etat.annonceLot) {
      $("#ex-message").textContent = `${etat.annonceLot} Voici le suivant.`;
      etat.annonceLot = null;
    }
    const ident = etat.exercice;
    const lot = etat.lot || await chargerLot();
    if (!lot || etat.exercice !== ident || statut !== "genere") return;
    const n = lot.relus + 1;
    rang.textContent = `${n === 1 ? "1er" : `${n}e`} exercice relu sur ${lot.objectif_relus}.`;
    rang.hidden = false;
  }

  // plan IA, IA3 : l'avis de la pré-relecture de Claude, en tête de l'exercice ; l'enseignant décide
  function afficherAvis(p) {
    $("#ex-avis").hidden = !p;
    if (!p) return;
    $("#ex-avis-titre").textContent = `Avis de Claude : ${p.libelle || p.avis}`;
    $("#ex-avis-resume").textContent = p.resume || "";
    const jour = p.date ? new Date(p.date).toLocaleDateString("fr-FR", { day: "numeric", month: "long" }) : null;
    $("#ex-avis-note").textContent = `Pré-relu${jour ? ` le ${jour}` : ""} par ${p.par || "Claude"}, un autre modèle que `
      + "celui qui a écrit l'exercice." + (p.corrections ? ` Il a appliqué ${p.corrections > 1 ? `ses ${p.corrections} corrections`
        : "sa correction"} : vérifiez-les avant d'accepter.` : "");
  }

  // sous une question : « ✓ Juste. », ou ce qui ne va pas et la correction proposée ; rien de périmé si elle a changé
  function avisQuestion(a) {
    if (!a) return null;
    if (a.corrigee_par_claude) {
      return el("div", { class: "avis-question corrigee" },
        el("p", {}, el("strong", { texte: "Corrigée par Claude d'après son avis." }), " Vérifiez la nouvelle version avant d'accepter."),
        el("p", { texte: `Sa remarque : ${a.remarque || ""}` }));
    }
    if (a.modifiee) {
      return el("div", { class: "avis-question juste" },
        el("p", { texte: "Question modifiée depuis l'avis de Claude : sa remarque portait sur l'ancienne version." }));
    }
    if (a.juste) {
      return el("div", { class: "avis-question juste" },
        el("p", {}, el("strong", { texte: "✓ Juste." }), a.remarque ? ` ${a.remarque}` : null));
    }
    // la première phrase en gras : ce qui ne va pas ; la suite : pourquoi
    const [, premiere, suite] = (a.remarque || "").match(/^(.+?[.!?])(\s[\s\S]*)?$/) || [null, a.remarque || "", ""];
    return el("div", { class: "avis-question erreur-question" },
      el("p", {}, el("strong", { texte: premiere }), suite || null),
      a.proposition ? el("p", { texte: `Proposition : ${a.proposition}` }) : null);
  }

  // E8 : un exercice accepté se publie ; la ligne dit où il l'est déjà
  async function afficherPublication(ident) {
    if (etat.entrainement) { // le lot d'entraînement ne se publie jamais
      $("#btn-accepter").hidden = false;
      $("#btn-publier").hidden = true;
      $("#ex-publie").hidden = true;
      return;
    }
    const accepte = etat.statut === "accepte";
    $("#btn-accepter").hidden = accepte;
    $("#btn-publier").hidden = !accepte;
    let liste = [];
    try {
      ({ publications: liste } = await api(`/api/exercices/${ident}/publications`));
    } catch (_) { /* la relecture reste utilisable sans cette ligne */ }
    if (etat.exercice !== ident) return;
    const ligne = $("#ex-publie");
    ligne.hidden = liste.length === 0;
    const morceaux = [];
    liste.forEach((p, i) => {
      if (i) morceaux.push(" ; ");
      morceaux.push(el("a", { href: `#/classe/${p.classe_id}/publies`, texte: p.classe }), ` (${p.pour}, ${periode(p)})`);
    });
    ligne.replaceChildren(...(liste.length ? ["Publié pour ", ...morceaux,
      accepte ? "." : ". Les élèves ne le voient plus tant qu'il n'est pas accepté de nouveau."] : []));
  }

  async function ouvrirPublication() {
    const x = etat.donnees && etat.donnees.exercice;
    if (!x) return;
    let liste;
    try {
      ({ classes: liste } = await api("/api/classes"));
    } catch (e) {
      $("#ex-message").textContent = `Classes illisibles : ${e.message}`;
      return;
    }
    if (!liste.length) {
      $("#ex-message").textContent = "Aucune classe : créez d'abord une classe (rubrique Classes).";
      return;
    }
    etat.classesPublication = liste;
    $("#form-publier").reset();
    $("#pub-titre").textContent = `Publier « ${x.titre || etat.exercice} »`;
    $("#pub-erreur").hidden = true;
    remplirSelect($("#pub-classe"), liste.map((c) => String(c.id)),
      Object.fromEntries(liste.map((c) => [String(c.id), `${c.nom} (${c.niveau})`])));
    pourPublication();
    $("#dialogue-publier").showModal();
    $("#pub-classe").focus();
    await choisirClassePublication();
  }

  async function choisirClassePublication() {
    const id = $("#pub-classe").value;
    const classe = etat.classesPublication.find((c) => String(c.id) === id);
    const niveau = etat.donnees.exercice.niveau;
    $("#pub-niveau").hidden = !classe || !niveau || classe.niveau === niveau;
    $("#pub-niveau").textContent = classe ? `Exercice de ${niveau}, classe de ${classe.niveau} : vérifiez qu'il convient.` : "";
    try {
      const [{ classe: detail }, { groupes }] = await Promise.all([api(`/api/classes/${id}`), api(`/api/classes/${id}/groupes`)]);
      if ($("#pub-classe").value !== id) return; // une autre classe a été choisie entre-temps
      const actifs = detail.liste.filter((e) => e.actif);
      remplirSelect($("#pub-eleve"), actifs.map((e) => String(e.id)),
        Object.fromEntries(actifs.map((e) => [String(e.id), `${e.numero}. ${e.nom} ${e.prenom}`])));
      remplirSelect($("#pub-groupe"), groupes.map((g) => String(g.id)), Object.fromEntries(groupes.map((g) =>
        [String(g.id), `${g.nom} (${g.eleves.length} élève${g.eleves.length > 1 ? "s" : ""})`])));
      $("#pub-groupe").hidden = groupes.length === 0;
      $("#pub-sans-groupe").hidden = groupes.length > 0;
    } catch (e) {
      $("#pub-erreur").textContent = `Classe illisible : ${e.message}`;
      $("#pub-erreur").hidden = false;
    }
  }

  function pourPublication() {
    const pour = document.querySelector('input[name="pub-pour"]:checked').value;
    $("#pub-bloc-groupe").hidden = pour !== "groupe";
    $("#pub-bloc-eleve").hidden = pour !== "eleve";
  }

  async function publier(evenement) {
    evenement.preventDefault();
    const erreur = $("#pub-erreur");
    const pour = document.querySelector('input[name="pub-pour"]:checked').value;
    const corps = { classe_id: parseInt($("#pub-classe").value, 10), debut: $("#pub-debut").value || null,
      fin: $("#pub-fin").value || null };
    if (pour === "groupe") corps.groupe_id = parseInt($("#pub-groupe").value, 10) || null;
    if (pour === "eleve") corps.eleve_id = parseInt($("#pub-eleve").value, 10) || null;
    if ((pour === "groupe" && !corps.groupe_id) || (pour === "eleve" && !corps.eleve_id)) {
      erreur.textContent = pour === "groupe" ? "Choisissez un groupe." : "Choisissez un élève.";
      erreur.hidden = false;
      return;
    }
    $("#pub-ok").disabled = true;
    try {
      const { publication } = await api(`/api/exercices/${etat.exercice}/publications`, corps);
      $("#dialogue-publier").close();
      $("#ex-message").textContent = `Publié pour ${publication.classe} (${publication.pour}, ${periode(publication)}).`;
      afficherPublication(etat.exercice);
    } catch (e) {
      erreur.textContent = `Publication refusée : ${e.message}`;
      erreur.hidden = false;
    } finally {
      $("#pub-ok").disabled = false;
    }
  }

  function viderExercice() {
    etat.exercice = null;
    etat.donnees = null;
    for (const id of ["#ex-infos", "#ex-validation", "#ex-avertissements", "#ex-questions"]) $(id).replaceChildren();
    $("#ex-programme").hidden = true;
    $("#ex-avis").hidden = true;
    $("#ex-publie").hidden = true;
    $("#ex-erreurs").hidden = true;
    $("#ex-actions").hidden = true;
    $("#ex-regeneration").hidden = true;
    $("#ex-statut").replaceWith(el("span", { id: "ex-statut", class: "badge", hidden: true }));
    $("#ex-apercu").removeAttribute("src");
  }

  function afficherValidation(x, relecture) {
    // contrôles refaits par le serveur avec les règles du jour : un exercice ancien peut contenir une erreur
    // que son verdict d'origine ignorait
    const bloc = $("#ex-erreurs");
    if (relecture.valide) {
      bloc.hidden = true;
    } else {
      bloc.replaceChildren(
        el("p", {}, el("strong", { texte: "Cet exercice contient une erreur détectée par les contrôles actuels." })),
        el("ul", {}, ...relecture.questions.flatMap((q) => q.erreurs).concat(relecture.erreurs)
          .map((m) => el("li", { texte: m }))),
        el("p", { texte: "Modifiez ou régénérez la question concernée ; l'exercice ne peut pas être accepté en l'état." }));
      bloc.hidden = false;
    }
    const verifiees = relecture.questions.filter((q) => q.n4 === "verifie").length;
    const faux = relecture.questions.filter((q) => q.n4 === "faux").length;
    let n4;
    if (faux) n4 = `N4 : ${faux} calcul(s) faux`;
    else if (relecture.tables) n4 = "N4 : pas de calcul ; réponses lues dans des tables que vous avez relues, justes par construction";
    else if (relecture.procedural) n4 = "N4 : calculs faits par le programme, justes par construction";
    else if (x.matiere !== "maths") n4 = "N4 : hors mathématiques, aucun calcul à recalculer — le fond est à relire par vous";
    else if (relecture.a_relire) n4 = `N4 : ${verifiees} calcul(s) vérifié(s), ${relecture.a_relire} question(s) à relire`;
    else n4 = `N4 : ${verifiees} calcul(s) recalculé(s) et juste(s)`;
    const n3 = !(relecture.niveau || "").includes("N3");
    const n4ok = relecture.procedural || (x.matiere === "maths" && !relecture.a_relire);
    const lignes = [
      ["ok", "N1 : réponse lisible (JSON)"],
      ["ok", "N2 : conforme au format de l'exercice"],
      [n3 ? "ok" : "faux", "N3 : cohérence pédagogique (pas de doublon, une seule bonne réponse…)"],
      [faux ? "faux" : (n4ok ? "ok" : "a-relire"), n4],
    ];
    const symboles = { ok: "✔ ", faux: "✘ ", "a-relire": "? " };
    $("#ex-validation").replaceChildren(...lignes.map(([classe, texte]) =>
      el("li", { class: classe }, el("span", { "aria-hidden": "true", texte: symboles[classe] }), texte)));
    // replié en une ligne : le détail N1 à N4 s'ouvre au clic
    const enErreur = faux || !n3 || !relecture.valide;
    const resume = enErreur ? ["faux", "✘", "Contrôles :", "une erreur à corriger"]
      : relecture.a_relire && !relecture.procedural
        ? ["relire", "✔", "Contrôles réussis.", `${relecture.a_relire} question(s) sans calcul vérifié, à relire`]
        : ["ok", "✔", "Contrôles réussis.", "voir le détail"];
    $("#ex-controles").className = `controles controles-${resume[0]}`;
    $("#ex-controles-resume").replaceChildren(el("span", { class: "symbole", "aria-hidden": "true", texte: resume[1] }),
      el("span", { texte: resume[2] }), el("span", { class: "detail", texte: resume[3] }));
    $("#ex-controles").open = enErreur;
    const avertissements = relecture.avertissements || [];
    $("#ex-avertissements").replaceChildren(...avertissements.map((a) => el("p", { class: "avertissement", texte: `⚠ ${a}` })));
  }

  function afficherQuestions(x, relecture, avis = null) {
    const items = x.questions.map((q, i) => {
      const info = relecture.questions[i] || {};
      const avisDeQ = avis && (avis.questions || []).find((a) => a.numero === i + 1);
      const badges = el("span", { class: "badges" });
      if (info.erreurs && info.erreurs.length) badges.append(el("span", { class: "badge n4-faux", texte: "✘ à corriger" }));
      if (info.calcul === "programme" && info.n4 !== "faux") {
        badges.append(el("span", { class: "badge n4-verifie", texte: "✔ calcul fait par le programme" }));
      } else if (info.calcul === "enseignant" && info.n4 === "a_relire") {
        // écrite par l'enseignant : rien à relire de plus ; seul un calcul faux ou vérifié par N4 est signalé
      } else if (info.n4) {
        badges.append(el("span", { class: `badge n4-${info.n4}`, texte: N4[info.n4] || info.n4 }));
      }
      if (info.calcul === "programme" && info.enonce === "modele") {
        badges.append(el("span", { class: "badge", texte: "énoncé réécrit par le modèle" }));
      }
      if (info.regeneree) badges.append(el("span", { class: "badge", texte: "régénérée" }));
      if (info.modifiee) badges.append(el("span", { class: "badge", texte: info.corrigee_par ? "corrigée par Claude" : "modifiée à la main" }));
      const propositions = el("ul", { class: "propositions" }, ...q.propositions.map((p, j) => {
        const juste = j === q.index_correct;
        return el("li", { class: juste ? "juste" : null },
          el("span", { class: "marque", "aria-hidden": "true", texte: juste ? "✔" : "" }),
          el("span", { texte: p }),
          juste ? el("span", { class: "visuellement-cache", texte: " (bonne réponse)" }) : null);
      }));
      const boutons = el("div", { class: "question-actions" },
        el("button", { type: "button", class: "secondaire petit modifier", "data-numero": String(i + 1),
          texte: "Modifier" }),
        etat.aveugle ? null // à l'aveugle (IA4.3) : le modèle de config.yaml écrirait la question
          : el("button", { type: "button", class: "secondaire petit regenerer", "data-numero": String(i + 1),
            texte: "Régénérer cette question" }));
      return el("li", { class: "question", id: `question-${i + 1}`, tabindex: "-1" },
        el("div", { class: "question-entete" }, el("h3", { texte: `Question ${i + 1}` }), badges),
        el("p", { class: "enonce", texte: q.enonce }),
        // la figure dessinée par le programme (lot 5, étape 5.7) : une image, faite par le serveur à partir de nombres
        info.figure ? el("img", { class: "figure-question", src: info.figure, alt: "Figure dessinée par le programme" }) : null,
        // les sons fabriqués par le programme (lot 7, étape 7.5), dans l'ordre où l'élève les entend
        info.sons ? el("div", { class: "sons-question" }, ...info.sons.map((src, k) => el("figure", {},
          el("figcaption", { texte: ["Premier son", "Deuxième son", "Troisième son"][k] }),
          el("audio", { controls: true, preload: "none", src })))) : null,
        q.ecoute ? el("p", { class: "note a-ecouter" }, "À écouter, jamais affiché à l'élève : ",
          el("strong", { lang: "en-GB", texte: q.ecoute })) : null,
        propositions,
        el("p", { class: "explication" }, el("strong", { texte: "Explication : " }), q.explication),
        ...(info.erreurs || []).map((a) => el("p", { class: "erreur", texte: `✘ ${a}` })),
        ...(info.avertissements || []).map((a) => el("p", { class: "avertissement", texte: `⚠ ${a}` })),
        info.source ? el("details", { class: "source-cours" },
          el("summary", { texte: `Source : cours « ${info.source.cours} »${info.source.page ? `, page ${info.source.page}` : ""}` }),
          el("blockquote", { texte: info.source.extrait })) : null,
        avisQuestion(avisDeQ),
        boutons);
    });
    $("#ex-questions").replaceChildren(...items);
  }

  // --- modifier une question à la main ----------------------------------------------------------

  const PROPOSITIONS_MAX = 4;

  function ouvrirEdition(numero) {
    const q = etat.donnees && etat.donnees.exercice.questions[numero - 1];
    const item = document.getElementById(`question-${numero}`);
    if (!q || !item) return;
    const ouverte = document.querySelector("form.edition");
    if (ouverte) fermerEdition(ouverte);
    const lignes = [];
    for (let j = 0; j < PROPOSITIONS_MAX; j++) {
      const id = `edit-prop-${numero}-${j}`;
      lignes.push(el("div", { class: "proposition-edit" },
        el("input", { type: "radio", name: `juste-${numero}`, value: String(j), checked: j === q.index_correct,
          "aria-label": `Proposition ${j + 1} : bonne réponse` }),
        el("input", { type: "text", id, maxlength: "150", value: q.propositions[j] || "",
          "aria-label": `Proposition ${j + 1}` + (j >= 3 ? " (facultative)" : "") })));
    }
    const formulaire = el("form", { class: "edition", "data-numero": String(numero), novalidate: true },
      el("div", {}, el("label", { for: `edit-enonce-${numero}`, texte: "Énoncé" }),
        el("textarea", { id: `edit-enonce-${numero}`, rows: "3", maxlength: "300", texte: q.enonce })),
      q.ecoute ? el("p", { class: "note" }, "À écouter (ne se modifie pas ; pour un autre mot, régénérer la question) : ",
        el("strong", { lang: "en-GB", texte: q.ecoute })) : null,
      el("fieldset", {}, el("legend", { texte: "Propositions" }),
        el("p", { class: "aide", texte: "Cochez la bonne réponse. 3 ou 4 propositions : laissez la 4e vide pour n'en garder que 3." }),
        ...lignes),
      el("div", {}, el("label", { for: `edit-explication-${numero}`, texte: "Explication" }),
        el("textarea", { id: `edit-explication-${numero}`, rows: "3", maxlength: "400", texte: q.explication })),
      el("p", { class: "erreur", role: "alert", hidden: true }),
      el("div", { class: "actions" },
        el("button", { type: "submit", texte: "Enregistrer" }),
        el("button", { type: "button", class: "secondaire annuler-edition", texte: "Annuler" })),
      el("p", { class: "note", texte: "La question est revérifiée (N2 → N4) avant d'être enregistrée ; l'exercice sera à accepter de nouveau." }));
    for (const enfant of item.children) if (!enfant.matches(".question-entete")) enfant.hidden = true;
    item.append(formulaire);
    formulaire.querySelector("textarea").focus();
  }

  function fermerEdition(formulaire) {
    const item = formulaire.closest(".question");
    formulaire.remove();
    for (const enfant of item.children) enfant.hidden = false;
  }

  async function enregistrerEdition(formulaire) {
    const numero = parseInt(formulaire.dataset.numero, 10);
    const erreur = formulaire.querySelector(".erreur");
    const montrer = (texte) => { erreur.textContent = texte; erreur.hidden = false; };
    const textes = [...formulaire.querySelectorAll(".proposition-edit input[type=text]")].map((i) => i.value.trim());
    const cochee = formulaire.querySelector(".proposition-edit input[type=radio]:checked");
    if (!cochee) return montrer("Cochez la bonne réponse.");
    if (!textes[parseInt(cochee.value, 10)]) return montrer("La bonne réponse cochée est vide.");
    // les propositions vides sont retirées ; l'indice de la bonne réponse suit
    const propositions = [];
    let indexCorrect = 0;
    textes.forEach((texte, j) => {
      if (!texte) return;
      if (j === parseInt(cochee.value, 10)) indexCorrect = propositions.length;
      propositions.push(texte);
    });
    const corps = {
      enonce: formulaire.querySelector(`#edit-enonce-${numero}`).value.trim(),
      propositions, index_correct: indexCorrect,
      explication: formulaire.querySelector(`#edit-explication-${numero}`).value.trim(),
    };
    const bouton = formulaire.querySelector("button[type=submit]");
    bouton.disabled = true;
    try {
      await api(`/api/exercices/${etat.exercice}/questions/${numero}`, corps, "PUT");
    } catch (e) {
      montrer(e.message.charAt(0).toUpperCase() + e.message.slice(1));
      bouton.disabled = false;
      return;
    }
    await ouvrirExercice(etat.exercice, true);
    // le message après l'affichage : il annonce une question déjà redessinée
    $("#ex-message").textContent = `Question ${numero} modifiée. L'exercice est à accepter de nouveau.`;
    const question = document.getElementById(`question-${numero}`);
    if (question) {
      question.classList.add("nouvelle");
      question.focus({ preventScroll: true });
    }
  }

  function occuper(occupe) {
    etat.occupe = Boolean(occupe);
    for (const b of document.querySelectorAll(".regenerer, .modifier")) b.disabled = etat.occupe;
    $("#btn-accepter").disabled = etat.occupe || !etat.valide || etat.statut === "accepte";
    $("#btn-rejeter").disabled = etat.occupe || etat.statut === "rejete";
    $("#btn-supprimer").disabled = etat.occupe || etat.statut === "accepte";
    $("#btn-publier").disabled = etat.occupe;
    $("#btn-passer").disabled = false;
    $("#btn-accepter").title = etat.valide ? "" : "L'exercice contient une erreur : modifiez ou régénérez la question concernée";
    $("#btn-supprimer").title = etat.statut === "accepte" ? "Un exercice accepté doit d'abord être rejeté" : "";
  }

  async function decider(decision, motif = null) {
    if (etat.entrainement) { deciderDansLeLot(decision, motif); return; }
    if (!etat.exercice) return;
    const message = $("#ex-message");
    try {
      const { resume } = await api(`/api/exercices/${etat.exercice}/decision`, { decision, motif });
      $("#ex-statut").replaceWith(Object.assign(badgeStatut(resume.statut), { id: "ex-statut" }));
      etat.statut = resume.statut;
      occuper(etat.occupe);
      afficherPublication(etat.exercice);
      message.textContent = decision === "accepter"
        ? "Exercice accepté : vous pouvez maintenant le publier pour une classe."
        : "Exercice rejeté. Il reste dans la banque, avec votre motif.";
    } catch (e) {
      message.textContent = `Décision non enregistrée : ${e.message}`;
    }
  }

  async function supprimer() {
    const ident = etat.exercice;
    const titre = $("#ex-titre").textContent;
    const ok = await demander({ titre: "Supprimer l'exercice", ok: "Supprimer", champ: false,
      texte: `« ${titre} » sera retiré de la banque. Il reste récupérable dans le dossier banque/supprimes/ du serveur.` });
    if (ok === null) return;
    try {
      await api(`/api/exercices/${ident}`, undefined, "DELETE");
    } catch (e) {
      $("#ex-message").textContent = `Suppression impossible : ${e.message}`;
      return;
    }
    etat.annonce = `« ${titre} » supprimé.`; // affiché par la banque, qui s'ouvre
    location.hash = "#/banque";
  }

  async function regenerer(numero, motif) {
    const message = $("#ex-message");
    try {
      const tache = await api(`/api/exercices/${etat.exercice}/questions/${numero}/regenerer`, { motif });
      suivreRegeneration(tache, numero);
    } catch (e) {
      message.textContent = `Régénération impossible : ${e.message}`;
    }
  }

  function suivreRegeneration(tache, numero) {
    const ident = etat.exercice;
    etat.regeneration = tache.id;
    occuper(true);
    const bloc = $("#ex-regeneration");
    bloc.hidden = false;
    const afficher = (vue) => {
      const p = vue.progression || {};
      let texte = vue.etat === "en_attente" && vue.devant
        ? `Question ${numero} : en attente (${vue.devant} tâche(s) avant).`
        : `Question ${numero} : ${p.message || "démarrage…"}`;
      if (vue.annulation) texte = `Question ${numero} : annulation demandée…`;
      const lignes = [el("p", { texte })];
      if (vue.ecoule_s !== undefined) lignes.push(el("p", { class: "note", texte: `Temps écoulé : ${duree(vue.ecoule_s)}` }));
      lignes.push(el("button", { type: "button", class: "secondaire petit annuler-tache", "data-tache": tache.id,
        disabled: Boolean(vue.annulation), texte: "Annuler la régénération" }));
      bloc.replaceChildren(...lignes);
    };
    afficher(tache);
    const relire = async () => {
      let vue;
      try {
        vue = await api(`/api/generations/${tache.id}`);
      } catch (e) {
        bloc.replaceChildren(el("p", { class: "erreur", texte: `Suivi interrompu : ${e.message}` }));
        etat.regeneration = null;
        occuper(false);
        return;
      }
      if (etat.exercice !== ident) { etat.regeneration = null; return; } // l'enseignant est allé ailleurs
      afficher(vue);
      if (vue.etat === "en_attente" || vue.etat === "en_cours") {
        setTimeout(relire, INTERVALLE_MS);
        return;
      }
      etat.regeneration = null;
      if (vue.etat === "annule") {
        bloc.replaceChildren(el("p", { texte: `Régénération de la question ${numero} annulée : la question d'origine est conservée.` }));
        occuper(false);
      } else if (vue.etat === "termine") {
        bloc.hidden = true;
        $("#ex-message").textContent = `Question ${numero} remplacée. L'exercice est à accepter de nouveau.`;
        await ouvrirExercice(ident, true);
        const question = document.getElementById(`question-${numero}`);
        if (question) {
          question.classList.add("nouvelle");
          question.scrollIntoView({ behavior: "smooth", block: "center" });
          question.focus({ preventScroll: true });
        }
      } else {
        const erreur = vue.erreur || { message: "échec" };
        bloc.replaceChildren(el("p", { class: "erreur", texte: erreur.message }),
          ...(erreur.erreurs || []).map((m) => el("p", { class: "note", texte: m })),
          el("p", { texte: "La question d'origine est conservée." }));
        occuper(false);
      }
    };
    setTimeout(relire, INTERVALLE_MS);
  }

  async function reprendreRegeneration(ident) {
    try {
      const { taches } = await api("/api/generations");
      const t = taches.find((x) => x.nature === "regeneration" && x.exercice === ident &&
        (x.etat === "en_cours" || x.etat === "en_attente"));
      if (t) suivreRegeneration(t, (t.description.match(/Question (\d+)/) || [])[1] || "?");
    } catch (_) { /* rien à reprendre */ }
  }

  // --- boîte de dialogue (motif d'un rejet, d'une régénération) -----------------------------------

  // champ : false pour une simple confirmation (la promesse donne alors "" si confirmé, null si annulé)
  // motDePasse : true pour redemander le mot de passe (la promesse le donne ; il est effacé du champ aussitôt)
  function demander({ titre, texte, label = "", ok, champ = true, motDePasse = false }) {
    const dialogue = $("#dialogue");
    $("#dialogue-titre").textContent = titre;
    $("#dialogue-texte").textContent = texte;
    $("#dialogue-champ").hidden = !champ;
    $("#dialogue-champ-mdp").hidden = !motDePasse;
    $("#dialogue-label").textContent = label;
    $("#dialogue-ok").textContent = ok;
    $("#dialogue-motif").value = "";
    $("#dialogue-mdp").value = "";
    return new Promise((resoudre) => {
      const fermer = (valeur) => {
        $("#dialogue-form").onsubmit = null;
        $("#dialogue-annuler").onclick = null;
        dialogue.onclose = null;
        $("#dialogue-mdp").value = "";
        if (dialogue.open) dialogue.close();
        resoudre(valeur);
      };
      $("#dialogue-form").onsubmit = (e) => {
        e.preventDefault();
        if (motDePasse && !$("#dialogue-mdp").value) { $("#dialogue-mdp").focus(); return; }
        fermer(motDePasse ? $("#dialogue-mdp").value : $("#dialogue-motif").value.trim());
      };
      $("#dialogue-annuler").onclick = () => fermer(null);
      // l'évènement « close » arrive après coup : celui d'un dialogue précédent, déjà rouvert, est ignoré
      dialogue.onclose = () => { if (!dialogue.open) fermer(null); };
      dialogue.showModal();
      (motDePasse ? $("#dialogue-mdp") : champ ? $("#dialogue-motif") : $("#dialogue-ok")).focus();
    });
  }

  // des onglets : un seul panneau visible à la fois
  function choisirOnglet(onglet) {
    if (onglet.dataset.chemin && location.hash !== onglet.dataset.chemin) history.replaceState(null, "", onglet.dataset.chemin);
    for (const o of onglet.parentElement.querySelectorAll('[role="tab"]')) {
      const choisi = o === onglet;
      o.setAttribute("aria-selected", String(choisi));
      o.tabIndex = choisi ? 0 : -1;
      document.getElementById(o.getAttribute("aria-controls")).hidden = !choisi;
    }
  }

  // --- démarrage --------------------------------------------------------------------------------

  async function demarrer() {
    $("#form-connexion").addEventListener("submit", seConnecter);
    $("#btn-deconnexion").addEventListener("click", seDeconnecter);
    $("#form-mot-de-passe").addEventListener("submit", changerMotDePasse);
    $("#form-nouveau-compte").addEventListener("submit", creerCompte);
    $("#table-comptes").addEventListener("click", agirSurCompte);
    $("#btn-provisoire-ok").addEventListener("click", () => {
      $("#provisoire").hidden = true;
      $("#provisoire-valeur").textContent = "";
    });
    $("#btn-nouvelle-classe").addEventListener("click", ouvrirFormulaireClasse);
    $("#btn-annuler-classe").addEventListener("click", () => { $("#form-classe").hidden = true; });
    $("#form-classe").addEventListener("submit", verifierListe);
    $("#classe-liste").addEventListener("input", () => { $("#classe-apercu").hidden = true; etat.listeLue = null; });
    $("#btn-creer-classe").addEventListener("click", creerClasse);
    $("#classes-archivees").addEventListener("change", chargerClasses);
    $("#btn-purge").addEventListener("click", purgerAnnees);
    $("#table-eleves").addEventListener("click", agirSurEleve);
    $("#table-publications").addEventListener("click", retirerPublication);
    $("#form-cours").addEventListener("submit", deposerCours);
    $("#table-cours").addEventListener("click", (e) => {
      const bouton = e.target.closest('button[data-action="retirer"]');
      const cours = bouton && (etat.cours || []).find((c) => String(c.id) === bouton.closest("tr").dataset.id);
      if (cours) retirerCours(cours);
    });
    $("#btn-ct-retirer").addEventListener("click", () => { if (etat.coursOuvert) retirerCours(etat.coursOuvert); });
    $("#avec-cours").addEventListener("change", () => { $("#choix-cours").hidden = !$("#avec-cours").checked; });
    $("#btn-copier-adresse").addEventListener("click", copierAdresse);
    $("#btn-cl-ajouter").addEventListener("click", () => {
      $("#form-ajout").hidden = false;
      $("#ajout-liste").focus();
    });
    $("#btn-annuler-ajout").addEventListener("click", () => { $("#form-ajout").hidden = true; });
    $("#form-ajout").addEventListener("submit", ajouterEleves);
    $("#btn-cl-codes").addEventListener("click", nouveauxCodesClasse);
    $("#btn-cl-archiver").addEventListener("click", archiverClasse);
    $("#btn-imprimer").addEventListener("click", () => window.print());
    $("#su-masquer").addEventListener("change", (e) => { etat.masquer = e.target.checked; afficherSuivi(); });
    $("#su-besoins").addEventListener("click", (e) => {
      const bouton = e.target.closest("button[data-generer]");
      if (bouton) genererDepuisSuivi(bouton);
    });
    $("#su-groupes").addEventListener("click", agirSurGroupe);
    $("#su-propositions").addEventListener("click", agirSurPropositions);
    $("#btn-su-proposer").addEventListener("click", () => {
      if (!etat.tableau || !etat.tableau.propositions) return;
      etat.tableau.montrerProposees = true;
      etat.tableau.ecartees = new Set();
      afficherPropositions();
    });
    $("#table-tentatives").addEventListener("click", agirSurTentative);
    $("#form-phrase").addEventListener("submit", analyser);
    $("#form-requete").addEventListener("submit", generer);
    $("#type").addEventListener("change", () => { choisirType(); changerDeClasseOuDeMatiere(); });
    // la demande par sélections (lot A1) : chaque liste dépend des précédentes
    $("#niveau").addEventListener("change", () => { remplirMatieres(); changerDeClasseOuDeMatiere(); });
    $("#matiere").addEventListener("change", changerDeClasseOuDeMatiere);
    $("#theme").addEventListener("change", choisirTheme);
    $("#filtre-attendu").addEventListener("input", filtrerAttendus);
    $("#attendu").addEventListener("change", choisirObjectif);
    $("#notion-choix").addEventListener("change", choisirNotion);
    $("#notions-en-plus").addEventListener("change", choisirNotionsEnPlus);
    for (const id of ["#notion", "#precisions"]) {
      // le chemin annoncé par l'analyse (programme ou modèle) dépend de ses mots : il n'est plus sûr s'ils changent
      $(id).addEventListener("input", () => { etat.cheminAnalyse = null; noterChemin(); });
    }
    // ce que l'enseignant change n'est plus « à vérifier »
    $("#form-requete").addEventListener("change", (e) => {
      const champ = e.target.closest(".champ");
      if (!champ) return;
      champ.classList.remove("a-verifier");
      if (champ.dataset.champ !== "notion") champ.querySelector(".source")?.replaceChildren();
    });
    for (const id of ["#filtre-matiere", "#filtre-niveau"]) $(id).addEventListener("change", remplirFiltreProgramme);
    $("#filtres").addEventListener("change", chargerBanque);
    $("#filtres").addEventListener("submit", (e) => { e.preventDefault(); chargerBanque(); });
    $("#filtre-recherche").addEventListener("input", () => {
      clearTimeout(etat.recherche);
      etat.recherche = setTimeout(chargerBanque, ATTENTE_RECHERCHE_MS);
    });
    $("#btn-accepter").addEventListener("click", () => decider("accepter"));
    $("#btn-publier").addEventListener("click", ouvrirPublication);
    $("#form-publier").addEventListener("submit", publier);
    $("#pub-annuler").addEventListener("click", () => $("#dialogue-publier").close());
    $("#pub-classe").addEventListener("change", choisirClassePublication);
    for (const r of document.querySelectorAll('input[name="pub-pour"]')) r.addEventListener("change", pourPublication);
    $("#btn-rejeter").addEventListener("click", async () => {
      if (etat.entrainement) {
        if (!etat.lot) await chargerLot();
        const pourquoi = await demanderPourquoi();
        if (pourquoi !== null) deciderDansLeLot("rejeter", pourquoi.precisions || null, pourquoi.motifs.length ? pourquoi.motifs : null);
        return;
      }
      const motif = await demander({ titre: "Rejeter l'exercice", label: "Motif (facultatif)", ok: "Rejeter",
        texte: "L'exercice restera dans la banque, marqué « rejeté ». Votre motif aide à améliorer le générateur." });
      if (motif !== null) decider("rejeter", motif || null);
    });
    $("#btn-supprimer").addEventListener("click", supprimer);
    $("#btn-passer").addEventListener("click", () => {
      if (!etat.exercice) return;
      etat.passes.add(etat.exercice);
      etat.annonceLot = null;
      allerAuSuivant(etat.exercice);
    });
    $("#btn-lot-suivant").addEventListener("click", () => allerAuSuivant(null));
    $("#lot-a-revoir").addEventListener("click", (e) => { // « Les voir » : les exercices acceptés, sur la même page
      if (!e.target.closest("#lot-voir-acceptes")) return;
      e.preventDefault();
      $("#filtre-statut").value = "accepte";
      chargerBanque();
    });
    $("#btn-annuler-generation").addEventListener("click", async () => {
      if (!etat.generation) return;
      $("#btn-annuler-generation").disabled = true;
      const vue = await annulerTache(etat.generation);
      if (vue.erreurAnnulation) $("#prog-message").textContent = `Annulation impossible : ${vue.erreurAnnulation}`;
      else afficherProgression(vue);
    });
    $("#ex-regeneration").addEventListener("click", async (e) => {
      const bouton = e.target.closest(".annuler-tache");
      if (!bouton || bouton.disabled) return;
      bouton.disabled = true;
      const vue = await annulerTache(bouton.dataset.tache);
      if (vue.erreurAnnulation) $("#ex-message").textContent = `Annulation impossible : ${vue.erreurAnnulation}`;
    });
    $("#ex-questions").addEventListener("submit", (e) => {
      if (!e.target.matches("form.edition")) return;
      e.preventDefault();
      enregistrerEdition(e.target);
    });
    $("#ex-questions").addEventListener("click", async (e) => {
      const annuler = e.target.closest(".annuler-edition");
      if (annuler) { fermerEdition(annuler.closest("form.edition")); return; }
      const modifier = e.target.closest(".modifier");
      if (modifier && !modifier.disabled) { ouvrirEdition(parseInt(modifier.dataset.numero, 10)); return; }
      const bouton = e.target.closest(".regenerer");
      if (!bouton || bouton.disabled) return;
      const numero = bouton.dataset.numero;
      const motif = await demander({ titre: `Régénérer la question ${numero}`, label: "Ce qui ne va pas (facultatif)",
        ok: "Régénérer", texte: "Seule cette question sera remplacée ; les autres ne changent pas." });
      if (motif !== null) regenerer(numero, motif || null);
    });
    for (const b of document.querySelectorAll("[data-theme-choix]")) b.addEventListener("click", () => choisirTheme(b.dataset.themeChoix));
    document.addEventListener("click", (e) => {
      const onglet = e.target.closest('.onglets [role="tab"]');
      if (onglet) choisirOnglet(onglet);
      // le menu « ⋯ » se referme après un choix ou un clic ailleurs
      for (const menu of document.querySelectorAll("details.plus[open]")) {
        if (!menu.contains(e.target) || e.target.closest(".plus-menu")) menu.open = false;
      }
      const aRelire = e.target.closest("a[data-statut]");
      if (aRelire) $("#filtre-statut").value = aRelire.dataset.statut;
    });
    document.addEventListener("keydown", (e) => {
      const onglet = e.target.closest && e.target.closest('.onglets [role="tab"]');
      if (!onglet || (e.key !== "ArrowRight" && e.key !== "ArrowLeft")) return;
      const tous = [...onglet.parentElement.querySelectorAll('[role="tab"]')];
      const voisin = tous[(tous.indexOf(onglet) + (e.key === "ArrowRight" ? 1 : tous.length - 1)) % tous.length];
      choisirOnglet(voisin);
      voisin.focus();
    });
    window.addEventListener("hashchange", router);

    // déjà connecté (page rechargée) ? sinon, l'écran de connexion (affiché par api() sur le 401)
    try {
      const { compte, entrainement, aveugle } = await api("/api/session");
      await ouvrirSession(compte, entrainement, aveugle);
    } catch (e) {
      if ($("#vue-connexion").hidden) afficherConnexion(`Le serveur ne répond pas : ${e.message}`);
    }
  }

  document.addEventListener("DOMContentLoaded", demarrer);
})();
