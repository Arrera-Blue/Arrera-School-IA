"""Phase 7, étape 7.3 : l'essai de l'application par un enseignant (docs/etapes/etape-7-evaluation.md §3 ; le déroulé :
docs/etapes/essai-enseignant-deroule.md).

Une séance de 30 à 40 minutes, sur le Mac, sans élève : trois tâches (préparer un exercice avec ses propres
mots ; le relire et corriger ce qui ne va pas ; l'essayer comme un élève), puis le questionnaire d'utilisabilité **SUS**,
dans sa traduction française validée (Gronier et Baudet, 2021 : les 10 items mot pour mot), et quatre questions ouvertes.
**Une page HTML autonome par séance** : l'observateur y note, tâche par tâche, la réussite, la durée et ce qui a bloqué, et
les identifiants des exercices faits pendant l'essai ; l'enseignant y répond au questionnaire. Les réponses restent dans le
navigateur jusqu'à « Enregistrer », qui crée un fichier ; il est vérifié strictement avant d'être gardé.

Les décisions de l'enseignant sur les exercices faits pendant l'essai (acceptés, rejetés, une question corrigée) sont
les premières d'une personne extérieure au projet : le bilan les relit dans la banque.

    python -m generateur.outils.essai_enseignant preparer               # la page de la séance
    python -m generateur.outils.essai_enseignant importer <fichier.json> # une séance
    python -m generateur.outils.essai_enseignant bilan                  # les résultats

Les données : donnees/evaluation/essai/ (hors du dépôt) ; la page : sortie/essai/essai.html.
"""

import argparse
import json
import re
from datetime import datetime
from pathlib import Path
from statistics import median

from jinja2 import Environment, FileSystemLoader

from generateur.moteur import banque, config
from generateur.outils.relecture_externe import ANCIENNETES, PROFIL_CLASSES

# le SUS en français : Gronier, G. et Baudet, A. (2021), « Psychometric evaluation of the F-SUS: Creation and validation of
# the French version of the System Usability Scale », International Journal of Human-Computer Interaction,
# https://doi.org/10.1080/10447318.2021.1898828 ; le texte recopié de la fiche de l'université de Lille
# (« SUS GRONIER BAUDET 2021 »), lue le 05/12/2026
SUS = ("Je voudrais utiliser ce système fréquemment.",
       "Ce système est inutilement complexe.",
       "Ce système est facile à utiliser.",
       "J’aurais besoin du soutien d’un technicien pour être capable d'utiliser ce système.",
       "Les différentes fonctionnalités de ce système sont bien intégrées.",
       "Il y a trop d’incohérences dans ce système.",
       "La plupart des gens apprendront à utiliser ce système très rapidement.",
       "Ce système est très lourd à utiliser.",
       "Je me suis senti·e très confiant·e en utilisant ce système.",
       "J’ai eu besoin d’apprendre beaucoup de choses avant de pouvoir utiliser ce système")
ECHELLE = ("pas du tout d’accord", "très peu d’accord", "moyennement d’accord", "assez d’accord", "tout à fait d’accord")
# les qualificatifs de Bangor, Kortum et Miller (2009), tels que les donne la même fiche
QUALIFICATIFS = ((25, "la pire qu’on puisse imaginer"), (35.7, "mauvaise"), (50.9, "acceptable"), (71.4, "bonne"),
                 (85.5, "excellente"), (90.9, "la meilleure qu’on puisse imaginer"))
TACHES = {"preparer": "Préparer un exercice pour sa classe, avec ses propres mots",
          "relire": "Le relire, et corriger ou régénérer une question qui ne va pas",
          "essayer": "Le télécharger et le faire comme un élève (au clavier ou à la souris), écouter une question"}
REUSSITES = {"seul": "réussie seul(e)", "aide": "réussie avec une aide", "non": "pas réussie"}
SERVIRAIT = {"oui": "oui", "peut-etre": "peut-être", "non": "non"}
TEXTE_MAX, CODE, IDENT = 600, re.compile(r"E\d{1,2}"), re.compile(r"[a-z0-9][a-z0-9_-]{0,160}")


def dossier() -> Path:
    return config.chemin("entrainement").parent / "evaluation" / "essai"


def score_sus(reponses: list[int]) -> float:
    """Le score SUS sur 100 : items impairs, la réponse moins 1 ; items pairs, 5 moins la réponse ; la somme × 2,5."""
    return 2.5 * sum(r - 1 if i % 2 == 0 else 5 - r for i, r in enumerate(reponses))


def qualifier(score: float) -> str:
    """« entre « bonne » (71,4) et « excellente » (85,5) » : où tombe un score parmi les qualificatifs de Bangor et al."""
    fmt = lambda x: f"{x:g}".replace(".", ",")  # noqa: E731
    sous = [q for q in QUALIFICATIFS if q[0] <= score]
    dessus = [q for q in QUALIFICATIFS if q[0] > score]
    if not sous:
        return f"sous « {dessus[0][1]} » ({fmt(dessus[0][0])})"
    if not dessus:
        return f"au-dessus de « {sous[-1][1]} » ({fmt(sous[-1][0])})"
    return f"entre « {sous[-1][1]} » ({fmt(sous[-1][0])}) et « {dessus[0][1]} » ({fmt(dessus[0][0])})"


def page() -> str:
    env = Environment(loader=FileSystemLoader(Path(__file__).parent), autoescape=True)
    return env.get_template("essai_enseignant.html").render(
        sus=SUS, echelle=ECHELLE, taches=TACHES, reussites=REUSSITES, servirait=SERVIRAIT, classes=PROFIL_CLASSES,
        anciennetes=ANCIENNETES, texte_max=TEXTE_MAX)


class SeanceInvalide(ValueError):
    pass


def _texte(valeur, nom: str, erreurs: list[str]) -> str:
    if not isinstance(valeur, str) or len(valeur) > TEXTE_MAX:
        erreurs.append(f"{nom} : un texte de {TEXTE_MAX} caractères au plus")
        return ""
    return valeur.strip()


def verifier(seance) -> dict:
    """Le fichier d'une séance, vérifié champ par champ (une donnée qui vient d'ailleurs)."""
    attendus = {"version", "code", "consentement", "profil", "taches", "exercices", "sus", "ouvertes", "date"}
    if not isinstance(seance, dict) or set(seance) - attendus:
        raise SeanceInvalide("ce n'est pas un fichier de séance")
    erreurs = []
    code, profil, taches = seance.get("code"), seance.get("profil"), seance.get("taches")
    if not isinstance(code, str) or not CODE.fullmatch(code):
        erreurs.append("le code de la séance : E suivi d'un nombre (E1, E2…)")
    if seance.get("consentement") is not True:
        erreurs.append("le consentement n'est pas donné")
    if not isinstance(profil, dict) or set(profil) - {"enseignant", "classes", "anciennete"} \
            or not isinstance(profil.get("enseignant"), bool) or (profil["enseignant"] and (
                not isinstance(profil.get("classes"), list) or not profil["classes"]
                or not set(profil["classes"]) <= set(PROFIL_CLASSES) or profil.get("anciennete") not in ANCIENNETES)):
        erreurs.append("le profil")
    propres_taches = {}
    if not isinstance(taches, dict) or set(taches) - set(TACHES):
        erreurs.append("les tâches")
    else:
        for cle, t in taches.items():
            if not isinstance(t, dict) or set(t) - {"reussite", "minutes", "remarques"} or t.get("reussite") not in REUSSITES \
                    or not isinstance(t.get("minutes"), (int, float)) or isinstance(t.get("minutes"), bool) \
                    or not 0 < t["minutes"] <= 60:
                erreurs.append(f"la tâche « {cle} » : la réussite, et la durée (de 1 à 60 minutes)")
            else:
                propres_taches[cle] = {"reussite": t["reussite"], "minutes": t["minutes"],
                                       "remarques": _texte(t.get("remarques", ""), f"la tâche « {cle} »", erreurs)}
    exercices = seance.get("exercices", [])
    if not isinstance(exercices, list) or len(exercices) > 20 or not all(isinstance(i, str) and IDENT.fullmatch(i)
                                                                         for i in exercices):
        erreurs.append("les identifiants des exercices (qcm-…)")
        exercices = []
    sus = seance.get("sus")
    if not isinstance(sus, list) or len(sus) != len(SUS) or not all(isinstance(r, int) and not isinstance(r, bool)
                                                                     and 1 <= r <= 5 for r in sus):
        erreurs.append("le questionnaire : les 10 réponses, de 1 à 5")
    ouvertes = seance.get("ouvertes", {})
    if not isinstance(ouvertes, dict) or set(ouvertes) - {"plu", "gene", "servirait", "pourquoi", "minutes_habituelles"} \
            or ouvertes.get("servirait", "oui") not in SERVIRAIT:
        erreurs.append("les questions ouvertes")
        ouvertes = {}
    habituelles = ouvertes.get("minutes_habituelles")
    if habituelles is not None and (not isinstance(habituelles, (int, float)) or isinstance(habituelles, bool)
                                    or not 0 < habituelles <= 600):
        erreurs.append("le temps habituel (de 1 à 600 minutes)")
    propres_ouvertes = {k: _texte(ouvertes.get(k, ""), k, erreurs) for k in ("plu", "gene", "pourquoi")}
    if erreurs:
        raise SeanceInvalide("fichier refusé : " + " ; ".join(erreurs[:10]))
    return {"code": code, "profil": {k: profil[k] for k in ("enseignant", "classes", "anciennete") if k in profil},
            "taches": propres_taches, "exercices": sorted(set(exercices)), "sus": sus,
            "ouvertes": propres_ouvertes | {"servirait": ouvertes.get("servirait"), "minutes_habituelles": habituelles},
            "importe_le": datetime.now().isoformat(timespec="seconds")}


def importer(fichier: Path, ici: Path) -> dict:
    if fichier.stat().st_size > 100_000:
        raise SeanceInvalide("fichier trop gros pour une séance")
    try:
        brut = json.loads(fichier.read_text(encoding="utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        raise SeanceInvalide("ce n'est pas un fichier de séance (JSON illisible)") from None
    propre = verifier(brut)
    (ici / "seances").mkdir(parents=True, exist_ok=True)
    (ici / "seances" / f"{propre['code']}.json").write_text(json.dumps(propre, ensure_ascii=False, indent=1), encoding="utf-8")
    return propre


def seances(ici: Path) -> list[dict]:
    return [json.loads(f.read_text(encoding="utf-8")) for f in sorted((ici / "seances").glob("E*.json"))] \
        if (ici / "seances").is_dir() else []


def _propre(texte: str) -> str:
    """Un texte de séance dans un tableau Markdown : ni HTML, ni barre, ni saut de ligne."""
    return re.sub(r"[<>|`*_\[\]]", " ", texte or "").replace("\n", " ").strip() or "—"


def bilan(ici: Path, dossier_banque: Path) -> str | None:
    lues = seances(ici)
    if not lues:
        return None
    fmt = lambda x: f"{x:g}".replace(".", ",")  # noqa: E731
    scores = [score_sus(s["sus"]) for s in lues]
    texte = ["| Séance | Profil | SUS (sur 100) | " + " | ".join(f"Tâche {i}" for i in range(1, len(TACHES) + 1))
             + " | S'en servirait | Temps habituel pour un QCM |", "|---" * (5 + len(TACHES)) + "|"]
    for s, score in zip(lues, scores):
        p = s["profil"]
        profil = (f"enseignant ({', '.join(p['classes'])} ; {p['anciennete']})" if p["enseignant"] else "non-enseignant")
        taches = [f"{REUSSITES[s['taches'][t]['reussite']]}, {fmt(s['taches'][t]['minutes'])} min" if t in s["taches"]
                  else "—" for t in TACHES]
        habituel = s["ouvertes"].get("minutes_habituelles")
        texte.append(f"| {s['code']} | {profil} | {fmt(score)} | " + " | ".join(taches)
                     + f" | {SERVIRAIT.get(s['ouvertes'].get('servirait'), '—')} | {fmt(habituel) + ' min' if habituel else '—'} |")
    texte += ["", f"**Le SUS** : médiane {fmt(median(scores))} sur 100 ({len(scores)} séance(s)), "
                  f"{qualifier(median(scores))} sur l'échelle de Bangor, Kortum et Miller (2009).", "",
              "Les tâches : " + " ; ".join(f"{i}. {libelle}" for i, libelle in enumerate(TACHES.values(), start=1)) + "."]
    # les exercices faits pendant l'essai : qui les a écrits (la part des demandes d'enseignants que couvrent les
    # générateurs : les comparaisons ne la mesurent pas, leurs demandes visaient les notions couvertes), et la décision
    decisions = []
    for s in lues:
        for ident in s["exercices"]:
            fichier = dossier_banque / f"{ident}.json"
            instance = json.loads(fichier.read_text(encoding="utf-8")) if fichier.is_file() else None
            meta = (instance or {}).get("meta", {})
            chemin = "—" if instance is None else "le programme" if meta.get("origine") == "procedural" else "le modèle"
            decisions.append((s["code"], ident, chemin, banque.statut(instance) if instance else "introuvable",
                              len(meta.get("modifications") or []), len(meta.get("regenerations") or [])))
    if decisions:
        trouves = [d for d in decisions if d[2] != "—"]
        par_programme = sum(d[2] == "le programme" for d in trouves)
        texte += ["", "**Les exercices faits pendant l'essai, et la décision de l'enseignant** :", "",
                  "| Séance | Exercice | Écrit par | Décision | Questions corrigées | Questions régénérées |",
                  "|---|---|---|---|---|---|"]
        texte += [f"| {c} | {i} | {e} | {d} | {m} | {r} |" for c, i, e, d, m, r in decisions]
        if trouves:
            texte += ["", f"Écrits par le programme : **{par_programme} sur {len(trouves)}** (les autres, par le modèle "
                          "seul : la demande sortait de ce que couvrent les générateurs)."]
    for cle, titre in (("plu", "Ce qui a plu"), ("gene", "Ce qui a gêné"), ("pourquoi", "S'en servirait-il, et pourquoi")):
        reponses = [(s["code"], s["ouvertes"].get(cle)) for s in lues if s["ouvertes"].get(cle)]
        if reponses:
            texte += ["", f"**{titre}** :", ""] + [f"- {c} : {_propre(r)}" for c, r in reponses]
    remarques = [(s["code"], t, s["taches"][t]["remarques"]) for s in lues for t in TACHES
                 if t in s["taches"] and s["taches"][t]["remarques"]]
    if remarques:
        texte += ["", "**Ce que l'observateur a noté** :", ""]
        texte += [f"- {c}, tâche {list(TACHES).index(t) + 1} : {_propre(r)}" for c, t, r in remarques]
    return "\n".join(texte)


def main() -> None:
    parser = argparse.ArgumentParser(description="Phase 7 : l'essai de l'application par un enseignant.")
    sous = parser.add_subparsers(dest="commande", required=True)
    sous.add_parser("preparer", help="la page de la séance (une seule, pour toutes les séances)")
    i = sous.add_parser("importer", help="le fichier d'une séance")
    i.add_argument("fichier", type=Path)
    sous.add_parser("bilan", help="les résultats")
    args = parser.parse_args()
    ici = dossier()
    try:
        if args.commande == "preparer":
            sortie = config.chemin("sortie") / "essai" / "essai.html"
            sortie.parent.mkdir(parents=True, exist_ok=True)
            sortie.write_text(page(), encoding="utf-8")
            print(f"la page de la séance : {sortie}")
        elif args.commande == "importer":
            s = importer(args.fichier, ici)
            print(f"{s['code']} : SUS {score_sus(s['sus']):g} sur 100, {len(s['exercices'])} exercice(s) fait(s) pendant l'essai")
        else:
            print(bilan(ici, config.chemin("banque")) or "aucune séance importée pour l'instant")
    except (SeanceInvalide, FileNotFoundError) as e:
        raise SystemExit(str(e)) from None


if __name__ == "__main__":
    main()
