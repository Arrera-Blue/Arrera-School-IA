"""Phase 7, étape 7.2 : la relecture par des personnes extérieures au projet (docs/etapes/etape-7-evaluation.md §2).

24 exercices tirés une fois pour toutes dans les comparaisons du générateur procédural au modèle seul : 4 demandes par
comparaison, chacune par les deux chemins ; en anglais, seulement au CE2 (au CP et au CE1, le modèle écrit l'anglais, et ne
pouvait pas réussir). Mélangés, sans rien qui dise le chemin : ni le titre (son style se reconnaît), ni la difficulté (seul
le modèle la remplit), et les propositions dans un ordre tiré au sort (le modèle met rarement la bonne en dernier) ;
les deux versions d'une même demande, loin l'une de l'autre.

Chaque relecteur reçoit **une page HTML autonome** (rien à installer, rien en ligne) : il donne son profil (enseignant ou
non, sans son nom), puis, pour chaque exercice, « je le donnerais tel quel », « après une retouche » ou « non », et
pourquoi ; ses réponses restent dans son navigateur, et il les enregistre dans un fichier qu'il renvoie. Le fichier est
une donnée extérieure : il est vérifié strictement avant d'être gardé.

    python -m generateur.outils.relecture_externe preparer               # le tirage et la page (une fois)
    python -m generateur.outils.relecture_externe importer <fichier.json> # les réponses d'un relecteur
    python -m generateur.outils.relecture_externe bilan                  # les résultats, en Markdown

Les données : donnees/evaluation/relecture/ (hors du dépôt) : le tirage et sa clé, les réponses ; la page :
sortie/relecture/relecture.html.
"""

import argparse
import json
import random
import re
from collections import Counter
from datetime import datetime
from itertools import combinations
from pathlib import Path

from jinja2 import Environment, FileSystemLoader

from generateur.entrainement import aveugle
from generateur.moteur import banque, config

GRAINE = 2026
PAR_COMPARAISON = 4
ECART_MIN = 4  # les deux versions d'une même demande : au moins 4 exercices d'écart (côte à côte, elles se comparent)
A_L_ECOUTE = ("CP", "CE1")
AVIS = {"tel_quel": "Je le donnerais tel quel", "retouche": "Après une petite retouche (sans changer les réponses)",
        "non": "Je ne le donnerais pas"}
PROFIL_CLASSES = ("CP", "CE1", "CE2", "CM1", "CM2", "collège", "autre")
ANCIENNETES = ("moins de 5 ans", "5 à 15 ans", "plus de 15 ans")
COMMENTAIRE_MAX, CODE = 600, re.compile(r"R\d{1,2}")
CHEMINS = {"modele": "Modèle seul", "procedural": "Générateur procédural"}


def dossier() -> Path:
    return config.chemin("entrainement").parent / "evaluation" / "relecture"


# --- le tirage et la page --------------------------------------------------------------------------------------

def tirer(racine: Path, graine: int = GRAINE) -> tuple[list[dict], dict]:
    """Les exercices à relire, mélangés et numérotés (R01…), et la clé (de quelle comparaison, quel chemin, la décision
    déléguée) : 4 demandes par comparaison des deux chemins, en anglais seulement au CE2."""
    choisis = []
    for comparaison in sorted(p for p in racine.glob("*") if (p / "cle.json").is_file()):
        plan = aveugle.lire_plan(comparaison)
        if not aveugle.des_chemins(plan):
            continue
        cle = json.loads((comparaison / "cle.json").read_text(encoding="utf-8"))
        melange = {(c["modele"], c["n"]): ident for ident, c in cle.items()}
        possibles = [d for d in plan["demandes"]
                     if not (d["demande"].get("matiere") == "anglais" and d["demande"].get("niveau") in A_L_ECOUTE)
                     and all((comparaison / "originaux" / f"{m}-{d['n']:02d}.json").is_file() for m in CHEMINS)]
        for d in random.Random(f"{graine}-{comparaison.name}").sample(possibles, min(PAR_COMPARAISON, len(possibles))):
            for chemin in CHEMINS:
                original = json.loads((comparaison / "originaux" / f"{chemin}-{d['n']:02d}.json").read_text(encoding="utf-8"))
                relu = json.loads((aveugle.chemins(comparaison)["banque"] / f"{melange[(chemin, d['n'])]}.json")
                                  .read_text(encoding="utf-8"))
                choisis.append((comparaison.name, d, chemin, original, relu))
    rng = random.Random(graine)
    for _ in range(10_000):
        rng.shuffle(choisis)
        rangs: dict[tuple, list[int]] = {}
        for rang, (nom, d, *_) in enumerate(choisis):
            rangs.setdefault((nom, d["n"]), []).append(rang)
        if all(abs(r[0] - r[-1]) >= ECART_MIN for r in rangs.values()):
            break
    exercices, cle = [], {}
    for rang, (nom, d, chemin, original, relu) in enumerate(choisis, start=1):
        ident = f"R{rang:02d}"
        questions = []
        for q in original["questions"]:
            ordre = rng.sample(range(len(q["propositions"])), len(q["propositions"]))
            questions.append({"enonce": q["enonce"], "propositions": [q["propositions"][i] for i in ordre],
                              "bonne": ordre.index(q["index_correct"]), "explication": q["explication"]})
        exercices.append({"id": ident, "demande": d["phrase"], "classe": d["demande"].get("niveau"),
                          "questions": questions})
        decision = aveugle._decision(relu)
        cle[ident] = {"comparaison": nom, "n": d["n"], "matiere": d["demande"].get("matiere"), "chemin": chemin,
                      "deleguee": banque.statut(relu), "motifs_delegues": decision.get("motifs") or []}
    return exercices, cle


def page(exercices: list[dict]) -> str:
    """La page autonome du relecteur : les exercices rangés dedans, en JSON échappé ; aucune ressource extérieure."""
    env = Environment(loader=FileSystemLoader(Path(__file__).parent), autoescape=True)
    questions = sum(len(e["questions"]) for e in exercices)
    minutes = max(5, round(questions / 2 / 5) * 5)  # une demi-minute par question, à 5 minutes près
    duree = f"{minutes} minutes" if minutes < 60 else f"{minutes // 60} h" + (f" {minutes % 60:02d}" if minutes % 60 else "")
    return env.get_template("relecture_externe.html").render(
        exercices=exercices, questions=questions, duree=duree, avis=AVIS, motifs=banque.MOTIFS_DE_REJET, classes=PROFIL_CLASSES, anciennetes=ANCIENNETES,
        commentaire_max=COMMENTAIRE_MAX)


def preparer(racine: Path, ici: Path, sortie: Path, graine: int = GRAINE) -> Path:
    """Le tirage, une fois pour toutes (refait à l'identique s'il existe déjà), et la page."""
    exercices, cle = tirer(racine, graine)
    fichier = ici / "tirage.json"
    if fichier.is_file():
        deja = json.loads(fichier.read_text(encoding="utf-8"))
        if deja["exercices"] != exercices:
            raise ValueError(f"le tirage a changé depuis {deja['date']} (les comparaisons ont changé ?) : "
                             f"{fichier} est gardé, la page n'est pas refaite")
    else:
        ici.mkdir(parents=True, exist_ok=True)
        fichier.write_text(json.dumps({"date": datetime.now().isoformat(timespec="seconds"), "graine": graine,
                                       "exercices": exercices, "cle": cle}, ensure_ascii=False, indent=1),
                           encoding="utf-8")
    sortie.parent.mkdir(parents=True, exist_ok=True)
    sortie.write_text(page(exercices), encoding="utf-8")
    return sortie


# --- les réponses d'un relecteur : une donnée extérieure, vérifiée ------------------------------------------------

class ReponsesInvalides(ValueError):
    pass


def verifier(reponses, ids: set[str]) -> dict:
    """Le fichier renvoyé par un relecteur, vérifié champ par champ ; ReponsesInvalides dit tout ce qui ne va pas."""
    erreurs = []
    if not isinstance(reponses, dict) or set(reponses) - {"version", "code", "profil", "reponses", "date"}:
        raise ReponsesInvalides("ce n'est pas un fichier de relecture")
    code, profil, avis = reponses.get("code"), reponses.get("profil"), reponses.get("reponses")
    if not isinstance(code, str) or not CODE.fullmatch(code):
        erreurs.append("le code du relecteur : R suivi d'un nombre (R1, R2…)")
    if not isinstance(profil, dict) or set(profil) - {"enseignant", "classes", "anciennete"} \
            or not isinstance(profil.get("enseignant"), bool):
        erreurs.append("le profil : enseignant ou non")
    elif profil["enseignant"]:
        if not isinstance(profil.get("classes"), list) or not profil["classes"] \
                or not set(profil["classes"]) <= set(PROFIL_CLASSES):
            erreurs.append("le profil : les classes enseignées")
        if profil.get("anciennete") not in ANCIENNETES:
            erreurs.append("le profil : l'ancienneté")
    if not isinstance(avis, dict) or not avis:
        erreurs.append("aucune réponse")
        avis = {}
    for ident, a in avis.items():
        if ident not in ids:
            erreurs.append(f"{ident} : pas un exercice du tirage")
        elif not isinstance(a, dict) or set(a) - {"avis", "motifs", "commentaire"} or a.get("avis") not in AVIS:
            erreurs.append(f"{ident} : l'avis")
        elif not isinstance(a.get("motifs", []), list) or not set(a.get("motifs", [])) <= set(banque.MOTIFS_DE_REJET) \
                or (a["avis"] == "tel_quel" and a.get("motifs")):
            erreurs.append(f"{ident} : les motifs")
        elif not isinstance(a.get("commentaire", ""), str) or len(a.get("commentaire", "")) > COMMENTAIRE_MAX:
            erreurs.append(f"{ident} : le commentaire ({COMMENTAIRE_MAX} caractères au plus)")
    if erreurs:
        raise ReponsesInvalides("fichier refusé : " + " ; ".join(erreurs[:10]))
    return {"code": code, "profil": {k: profil[k] for k in ("enseignant", "classes", "anciennete") if k in profil},
            "reponses": {i: {"avis": a["avis"], "motifs": a.get("motifs", []), "commentaire": a.get("commentaire", "").strip()}
                         for i, a in sorted(avis.items())},
            "importe_le": datetime.now().isoformat(timespec="seconds")}


def importer(fichier: Path, ici: Path) -> dict:
    if fichier.stat().st_size > 200_000:
        raise ReponsesInvalides("fichier trop gros pour une relecture")
    tirage = json.loads((ici / "tirage.json").read_text(encoding="utf-8"))
    try:
        brut = json.loads(fichier.read_text(encoding="utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        raise ReponsesInvalides("ce n'est pas un fichier de relecture (JSON illisible)") from None
    propres = verifier(brut, {e["id"] for e in tirage["exercices"]})
    (ici / "reponses").mkdir(exist_ok=True)
    (ici / "reponses" / f"{propres['code']}.json").write_text(json.dumps(propres, ensure_ascii=False, indent=1),
                                                             encoding="utf-8")
    return propres


# --- les résultats ---------------------------------------------------------------------------------------------

def kappa(a: list[str], b: list[str]) -> float | None:
    """Le kappa de Cohen : l'accord de deux relecteurs, corrigé de celui que le hasard donnerait (1 : parfait ; 0 : le
    hasard). None : pas calculable (une seule catégorie partout)."""
    n = len(a)
    if not n:
        return None
    observe = sum(x == y for x, y in zip(a, b)) / n
    ca, cb = Counter(a), Counter(b)
    attendu = sum(ca[k] * cb[k] for k in set(a) | set(b)) / (n * n)
    return None if attendu == 1 else (observe - attendu) / (1 - attendu)


def _acceptable(avis: str) -> str:
    return "oui" if avis in ("tel_quel", "retouche") else "non"


def bilan(ici: Path) -> str | None:
    """Les résultats ; None tant qu'aucun relecteur n'a répondu."""
    fichiers = sorted((ici / "reponses").glob("R*.json")) if (ici / "reponses").is_dir() else []
    if not fichiers:
        return None
    cle = json.loads((ici / "tirage.json").read_text(encoding="utf-8"))["cle"]
    relecteurs = [json.loads(f.read_text(encoding="utf-8")) for f in fichiers]
    profil = lambda r: "enseignants" if r["profil"]["enseignant"] else "non-enseignants"  # noqa: E731
    texte = ["| Relecteurs | Chemin | Relus | Tel quel | Après retouche | Non | … dont une réponse fausse ou plusieurs justes |",
             "|---|---|---|---|---|---|---|"]
    for groupe in ("enseignants", "non-enseignants"):
        siens = [r for r in relecteurs if profil(r) == groupe]
        if not siens:
            continue
        for chemin, libelle in CHEMINS.items():
            avis = [a for r in siens for i, a in r["reponses"].items() if cle[i]["chemin"] == chemin]
            compte = Counter(a["avis"] for a in avis)
            fausses = sum(1 for a in avis if a["avis"] == "non" and set(a["motifs"]) & set(aveugle.REPONSES_FAUSSES))
            texte.append(f"| {groupe} ({len(siens)}) | {libelle} | {len(avis)} | {compte['tel_quel']} | "
                         f"{compte['retouche']} | {compte['non']} | {fausses} |")
    texte += ["", "**L'accord** (« acceptable » : tel quel ou après retouche) :", "",
              "| Entre | Exercices communs | Même avis | Kappa (3 avis) | Même « acceptable » | Kappa (acceptable) |",
              "|---|---|---|---|---|---|"]
    fmt = lambda k: "—" if k is None else f"{k:.2f}".replace(".", ",")  # noqa: E731
    for r1, r2 in combinations(relecteurs, 2):
        communs = sorted(set(r1["reponses"]) & set(r2["reponses"]))
        a, b = [r1["reponses"][i]["avis"] for i in communs], [r2["reponses"][i]["avis"] for i in communs]
        aa, bb = [_acceptable(x) for x in a], [_acceptable(x) for x in b]
        texte.append(f"| {r1['code']} et {r2['code']} | {len(communs)} | {sum(x == y for x, y in zip(a, b))} | "
                     f"{fmt(kappa(a, b))} | {sum(x == y for x, y in zip(aa, bb))} | {fmt(kappa(aa, bb))} |")
    for r in relecteurs:
        communs = [i for i in r["reponses"] if cle[i]["deleguee"] in (banque.ACCEPTE, banque.REJETE)]
        rel = [_acceptable(r["reponses"][i]["avis"]) for i in communs]
        dele = ["oui" if cle[i]["deleguee"] == banque.ACCEPTE else "non" for i in communs]
        texte.append(f"| {r['code']} et la relecture déléguée | {len(communs)} | — | — | "
                     f"{sum(x == y for x, y in zip(rel, dele))} | {fmt(kappa(rel, dele))} |")
    commentaires = [(r["code"], i, r["reponses"][i]["commentaire"]) for r in relecteurs for i in sorted(r["reponses"])
                    if r["reponses"][i]["commentaire"]]
    if commentaires:
        texte += ["", "**Les commentaires** (le chemin entre parenthèses) :", ""]
        texte += [f"- {code}, {i} ({CHEMINS[cle[i]['chemin']].lower()}) : "
                  + re.sub(r"[<>|`*_\[\]]", " ", c).replace("\n", " ") for code, i, c in commentaires]
    return "\n".join(texte)


def main() -> None:
    parser = argparse.ArgumentParser(description="Phase 7 : la relecture par des personnes extérieures au projet.")
    sous = parser.add_subparsers(dest="commande", required=True)
    sous.add_parser("preparer", help="le tirage des 24 exercices (une fois) et la page à envoyer")
    i = sous.add_parser("importer", help="les réponses d'un relecteur (le fichier qu'il a renvoyé)")
    i.add_argument("fichier", type=Path)
    sous.add_parser("bilan", help="les résultats")
    args = parser.parse_args()
    ici = dossier()
    try:
        if args.commande == "preparer":
            chemin = preparer(config.chemin("entrainement") / "aveugle", ici, config.chemin("sortie") / "relecture" /
                              "relecture.html")
            print(f"la page à envoyer : {chemin} (le tirage et sa clé : {ici / 'tirage.json'})")
        elif args.commande == "importer":
            r = importer(args.fichier, ici)
            print(f"{r['code']} : {len(r['reponses'])} exercice(s) relu(s), "
                  f"{'enseignant' if r['profil']['enseignant'] else 'non-enseignant'}")
        else:
            print(bilan(ici) or "aucune réponse importée pour l'instant")
    except (ReponsesInvalides, FileNotFoundError, ValueError) as e:
        raise SystemExit(str(e)) from None


if __name__ == "__main__":
    main()
