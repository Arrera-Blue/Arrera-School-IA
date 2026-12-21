"""Phase 7, étape 7.1 : la synthèse des mesures (docs/etapes/etape-7-evaluation.md). Tout est relu dans les données
enregistrées, rien n'est recopié à la main : les comparaisons à l'aveugle (le générateur procédural contre le modèle
seul ; le modèle de base contre le modèle entraîné), la banque de l'enseignant, le lot d'entraînement, les durées et
les machines (outils/mesurer.py), ce que N4 recalcule (outils/bilan_n4.py).

**Qui a jugé** chaque décision, car c'est ce qu'elle vaut : « l'utilisateur » (une décision sans mention) ;
« déléguée » (une relecture déléguée à une IA : chaque décision le dit, depuis la première) ; « pas décidé ».

    python -m generateur.outils.evaluation                       # le rapport, en Markdown
    python -m generateur.outils.evaluation --sortie evaluation.md
"""

import argparse
import json
from collections import Counter
from datetime import date
from pathlib import Path

from generateur.entrainement import aveugle, relecture
from generateur.moteur import banque, config
from generateur.outils import bilan_n4, essai_enseignant, mesurer, relecture_externe

UTILISATEUR, DELEGUEE, PAS_DECIDE = "l'utilisateur", "déléguée", "pas décidé"
# le début du motif d'une décision déléguée, tel qu'il a été écrit au fil du projet
MARQUES_DELEGUEES = (aveugle.PAR_CLAUDE, aveugle.DELEGUEE, "Accepté par Claude")
MATIERES = {"francais": "français", "histoire-geo": "histoire-géographie", "sciences-et-technologie": "sciences",
            "maths": "maths", "anglais": "anglais"}
CLASSES = ("CP", "CE1", "CE2", "CM1", "CM2", "6e", "5e", "4e", "3e")
# au CP et au CE1, l'anglais s'entend (lot 3, étape 3.5) : le modèle seul l'écrit, et ne pouvait pas réussir
A_L_ECOUTE = ("CP", "CE1")


def statut(instance: dict | None) -> str | None:
    """Le statut d'un exercice ; None : pas produit (rejeté par N1 → N4, ou pas fait)."""
    return banque.statut(instance) if instance else None


def auteur(instance: dict | None) -> str:
    """Qui a pris la dernière décision d'un exercice."""
    decisions = ((instance or {}).get("meta") or {}).get("decisions") or []
    if not decisions or statut(instance) != banque.ACCEPTE and statut(instance) != banque.REJETE:
        return PAS_DECIDE
    return DELEGUEE if (decisions[-1].get("motif") or "").startswith(MARQUES_DELEGUEES) else UTILISATEUR


def faux(instance: dict | None) -> bool:
    """Rejeté pour une réponse fausse ou plusieurs réponses justes."""
    return (statut(instance) == banque.REJETE
            and bool(set(aveugle._decision(instance).get("motifs") or []) & set(aveugle.REPONSES_FAUSSES)))


def _fausses(exercices: list[dict | None]) -> str:
    """Combien sont faux ; « inconnu » si des rejets n'ont pas de motif (on ne sait pas pourquoi ils l'ont été)."""
    sans_motif = sum(1 for i in exercices if statut(i) == banque.REJETE and not aveugle._decision(i).get("motifs"))
    if sans_motif:
        return f"inconnu ({sans_motif} rejet{'s' if sans_motif > 1 else ''} sans motif)"
    return str(sum(faux(i) for i in exercices))


def _juges(instances: list[dict | None]) -> str:
    """« déléguée » ; « l'utilisateur (12), déléguée (3) »."""
    compte = Counter(auteur(i) for i in instances if auteur(i) != PAS_DECIDE)
    if len(compte) == 1:
        return next(iter(compte))
    return ", ".join(f"{qui} ({n})" for qui, n in compte.most_common()) or "—"


def comparaisons(racine: Path) -> list[dict]:
    """Chaque comparaison à l'aveugle mélangée : ses demandes, et pour chacune l'exercice de chaque côté."""
    lues = []
    for dossier in sorted(p for p in racine.glob("*") if (p / "cle.json").is_file()):
        plan = aveugle.lire_plan(dossier)
        cle = json.loads((dossier / "cle.json").read_text(encoding="utf-8"))
        lot = {i["meta"]["id"]: i for i in relecture.instances(aveugle.chemins(dossier)["banque"])}
        par = {(c["modele"], c["n"]): lot.get(ident) for ident, c in cle.items()}
        lues.append({"nom": dossier.name, "nature": "chemins" if aveugle.des_chemins(plan) else "modeles",
                     "cotes": aveugle.cotes(plan), "adaptateur": (plan.get("adaptateur") or {}).get("nom"),
                     "demandes": [{**d["demande"], "exercices": {m: par.get((m, d["n"])) for m in aveugle.cotes(plan)}}
                                  for d in plan["demandes"]]})
    return lues


def _ligne_comparaison(c: dict, demandes: list[dict]) -> str:
    a, b = c["cotes"]
    tous = [d["exercices"][m] for d in demandes for m in (a, b)]
    acceptes = {m: sum(statut(d["exercices"][m]) == banque.ACCEPTE for d in demandes) for m in (a, b)}
    fausses = {m: _fausses([d["exercices"][m] for d in demandes]) for m in (a, b)}
    matieres = Counter(MATIERES.get(d.get("matiere"), d.get("matiere")) for d in demandes)
    classes = sorted({d.get("niveau") for d in demandes}, key=lambda x: CLASSES.index(x) if x in CLASSES else 9)
    n = len(demandes)
    return (f"| {c['nom']} | {', '.join(f'{m} {k}' for m, k in matieres.most_common())} ({', '.join(classes)}) | {n} | "
            f"{acceptes[a]} sur {n} | {acceptes[b]} sur {n} | {fausses[a]} | {fausses[b]} | {_juges(tous)} |")


def section_chemins(lues: list[dict]) -> list[str]:
    chemins = [c for c in lues if c["nature"] == "chemins"]
    if not chemins:
        return []
    entete = ["| Comparaison | Matières (classes) | Demandes | Acceptés : modèle seul | Acceptés : générateur | "
              "Faux : modèle seul | Faux : générateur | Jugé par |", "|---|---|---|---|---|---|---|---|"]
    lignes = [_ligne_comparaison(c, c["demandes"]) for c in chemins]
    toutes = {"nom": "**Total**", "cotes": ("modele", "procedural"), "demandes": [d for c in chemins for d in c["demandes"]]}
    sans = [d for d in toutes["demandes"] if not (d.get("matiere") == "anglais" and d.get("niveau") in A_L_ECOUTE)]
    texte = ["## 1. Le générateur procédural contre le modèle seul", "",
             "Des demandes réelles, écrites comme un enseignant, passées par les deux chemins puis mélangées. « Faux » : "
             "rejeté pour une réponse fausse ou plusieurs réponses justes.", "", *entete, *lignes,
             _ligne_comparaison(toutes, toutes["demandes"])]
    if len(sans) < len(toutes["demandes"]):
        retirees = len(toutes["demandes"]) - len(sans)
        texte += [_ligne_comparaison({**toutes, "nom": "**Sans l'anglais du CP et du CE1**"}, sans), "",
                  "Au CP et au CE1, l'anglais s'entend et ne s'écrit pas : le modèle seul l'écrit, et ne pouvait pas réussir "
                  + (f"ces {retirees} demandes. La dernière ligne les retire." if retirees > 1
                     else "cette demande. La dernière ligne la retire.")]
    return texte + [""]


def section_modeles(lues: list[dict]) -> list[str]:
    modeles = [c for c in lues if c["nature"] == "modeles"]
    if not modeles:
        return []
    texte = ["## 2. Le modèle de base contre le modèle entraîné", "",
             "| Comparaison | Adaptateur | Demandes | Acceptés : base | Acceptés : entraîné | Faux : base | Faux : entraîné | "
             "Jugé par |", "|---|---|---|---|---|---|---|---|"]
    for c in modeles:
        ligne = _ligne_comparaison(c, c["demandes"]).split(" | ")
        texte.append(" | ".join([ligne[0], f"`{c['adaptateur']}`", *ligne[2:]]))
    return texte + [""]


def _ligne_banque(nom: str, instances: list[dict]) -> str:
    statuts = Counter(banque.statut(i) for i in instances)
    modifiees = sum(len((i.get("meta") or {}).get("modifications") or []) for i in instances)
    regenerees = sum(len((i.get("meta") or {}).get("regenerations") or []) for i in instances)
    return (f"| {nom} | {len(instances)} | {statuts[banque.ACCEPTE]} | {statuts[banque.REJETE]} | "
            f"{statuts[banque.GENERE]} | {_juges(instances)} | {modifiees} | {regenerees} |")


def section_banques(instances: list[dict], lot: list[dict]) -> list[str]:
    entete = ["| | Exercices | Acceptés | Rejetés | Pas décidés | Jugé par | Questions modifiées | Questions régénérées |",
              "|---|---|---|---|---|---|---|---|"]
    origine = lambda i: "procedural" if (i.get("meta") or {}).get("origine") == "procedural" else "modele"  # noqa: E731
    texte = ["## 3. La banque de l'enseignant", "", *entete]
    for cle, nom in (("procedural", "Générateur procédural"), ("modele", "Modèle seul")):
        texte.append(_ligne_banque(nom, [i for i in instances if origine(i) == cle]))
    if lot:
        texte += ["", "## 4. Le lot d'entraînement (des exercices du modèle seul, relus pour l'entraîner)", "", *entete,
                  _ligne_banque("Lot d'entraînement", lot)]
    return texte + [""]


def section_relecteurs(dossier_relecture: Path | None) -> tuple[list[str], int]:
    """Les résultats des relecteurs extérieurs (étapes 7.2 et 7.4), et combien d'avis ils ont donnés."""
    resultats = relecture_externe.bilan(dossier_relecture) if dossier_relecture else None
    if not resultats:
        return [], 0
    avis = sum(len(json.loads(f.read_text(encoding="utf-8"))["reponses"])
               for f in (dossier_relecture / "reponses").glob("R*.json"))
    return ["## 7. La relecture par des personnes extérieures au projet", "",
            "24 exercices tirés des comparaisons du §1 (en anglais, seulement au CE2), relus à l'aveugle : « tel quel », "
            "« après retouche » ou « non ».", "", resultats, ""], avis


def section_essai(dossier_essai: Path | None, dossier_banque: Path) -> tuple[list[str], int]:
    """Les séances d'essai de l'application (étapes 7.3 et 7.4), et combien il y en a."""
    resultats = essai_enseignant.bilan(dossier_essai, dossier_banque) if dossier_essai else None
    if not resultats:
        return [], 0
    return ["## 8. L'essai de l'application", "", resultats, ""], len(essai_enseignant.seances(dossier_essai))


def rapport(racine_aveugle: Path, dossier_banque: Path, dossier_rejets: Path, dossier_lot: Path | None,
            dossier_relecture: Path | None = None, dossier_essai: Path | None = None) -> str:
    lues = comparaisons(racine_aveugle)
    instances, lot = relecture.instances(dossier_banque), relecture.instances(dossier_lot)
    tous = [d["exercices"][m] for c in lues for d in c["demandes"] for m in c["cotes"]] + instances + lot
    juges = Counter(auteur(i) for i in tous if i)
    relecteurs, avis_exterieurs = section_relecteurs(dossier_relecture)
    essai, nombre_de_seances = section_essai(dossier_essai, dossier_banque)
    texte = ["# Évaluation : la synthèse des mesures", "",
             f"> Écrite le {date.today().isoformat()} par `python -m generateur.outils.evaluation`, d'après les données "
             "enregistrées. **Qui a jugé** : « l'utilisateur » (une décision sans mention) ou « déléguée » (une relecture "
             "déléguée à une IA, marquée dans chaque décision).", "",
             *section_chemins(lues), *section_modeles(lues), *section_banques(instances, lot),
             *relecteurs, *essai, "## 5. Les durées et les machines", "", mesurer.rapport(mesurer.mesurer(dossier_banque, dossier_rejets)), "",
             "## 6. Ce que N4 recalcule (les maths écrites par le modèle seul)", "", "```",
             bilan_n4.rapport(bilan_n4.mesurer(dossier_banque, dossier_rejets)), "```", "",
             "## Ce qui manque", "",
             f"- Décisions prises : {juges[UTILISATEUR]} par l'utilisateur, {juges[DELEGUEE]} déléguées ; "
             + (f"{avis_exterieurs} avis de relecteurs extérieurs (§7)." if avis_exterieurs else
                "**aucune par un relecteur extérieur au projet** (étape 7.4 : la page de relecture est prête)."),
             f"- L'essai de l'application : {nombre_de_seances} séance(s) (§8)." if nombre_de_seances else
             "- L'essai de l'application par un enseignant : **pas encore fait** (étape 7.4 : la séance est prête).",
             "- La sécurité de l'IA (bancs d'attaque et de contrôle) : relevée à part, `docs/etapes/etape-IA1-securite-ia.md` §3.",
             ""]
    return "\n".join(texte)


def main() -> None:
    parser = argparse.ArgumentParser(description="Phase 7 : la synthèse des mesures, pour le mémoire.")
    parser.add_argument("--sortie", type=Path, help="écrire le rapport dans ce fichier (Markdown)")
    args = parser.parse_args()
    entrainement = config.chemin("entrainement")
    texte = rapport(entrainement / "aveugle", config.chemin("banque"), config.chemin("rejets"),
                    entrainement / "banque" / "instances", relecture_externe.dossier(), essai_enseignant.dossier())
    if args.sortie:
        args.sortie.write_text(texte, encoding="utf-8")
        print(f"rapport écrit : {args.sortie}")
    else:
        print(texte)


if __name__ == "__main__":
    main()
