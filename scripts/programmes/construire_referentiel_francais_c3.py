"""Le référentiel du français du CM1 et du CM2 (lot 9, étape 9.1 : docs/Generateur-Procedural/lot-9-francais-cm1-cm2.md) :
des brouillons d'`extraire_objectifs.py` (le même script qu'en 6e, sur l'annexe « Programme de français pour le cycle 3 »
du BO n° 16 du 17 avril 2025) aux fichiers `generateur/programmes/francais-cm1.yaml` et `francais-cm2.yaml`, au format
d'E2. Les libellés sont ceux du programme, mot pour mot ; les corrections à la main sont listées ici, une par une ; seuls
les identifiants et le champ « qcm » (un classement du projet, pas du programme) sont ajoutés.

Usage : python -I construire_referentiel_francais_c3.py <dossier des brouillons> <dossier generateur/programmes>
  (les brouillons : francais-cm1.json et francais-cm2.json)"""
import json
import sys
import unicodedata
from pathlib import Path

import yaml

brouillons, sortie = Path(sys.argv[1]), Path(sys.argv[2])

SOURCE = {"texte": "Programmes d’enseignement de français et de mathématiques du cycle de consolidation (cycle 3)",
          "arrete": "Arrêté du 10 avril 2025 (JO du 16 avril 2025)", "nor": "MENE2504620A",
          "bo": "BO n° 16 du 17 avril 2025", "url": "https://www.education.gouv.fr/bo/2025/Hebdo16/MENE2504620A"}
CLASSES = {
    "CM1": ("au CM1 depuis la rentrée 2025-2026 (article 3 de l’arrêté)", "« Cours moyen première année »"),
    "CM2": ("au CM2 depuis la rentrée 2026-2027 (article 3 de l’arrêté)", "« Cours moyen deuxième année »"),
}

# --- corrections à la main ------------------------------------------------------------------------
# les titres des rubriques (« Acquérir l'orthographe grammaticale ») et une remarque du tableau, qui n'est pas un
# objectif (CM2 : « Cette compétence se consolide en parallèle avec la compétence Analyser une phrase simple »)
PAS_DES_OBJECTIFS = {"Acquérir l’orthographe grammaticale", "Se repérer dans la phrase complexe",
                     "Identifier les constituants d’une phrase simple",
                     "Cette compétence se consolide en parallèle avec la compétence Analyser une phrase simple"}
# un objectif coupé en deux lignes (CM1, page 18 du PDF) ; un mot coupé en fin de ligne (CM2, page 20)
RECOLLES = {("Repérer des groupes nominaux dans une phrase simple et nommer les différents éléments qui les constituent : "
             "Dét. + Nom ;", "Dét. + Nom + Adj. ; Dét. + Adj.+ Nom"):
            "Repérer des groupes nominaux dans une phrase simple et nommer les différents éléments qui les constituent : "
            "Dét. + Nom ; Dét. + Nom + Adj. ; Dét. + Adj.+ Nom"}
REECRITS = {"plus-que- parfait": "plus-que-parfait"}

# les identifiants des thèmes, ceux de 6e quand le thème est le même
SLUGS = {
    "Lire avec fluidité": "lire-fluidite", "Lire à voix haute avec expressivité": "lire-voix-haute",
    "Lire et comprendre seul des textes, des documents et des images": "comprendre-textes",
    "Lire et comprendre des textes, des documents et des images pour apprendre dans toutes les disciplines": "comprendre-documents",
    "Lire une œuvre et se l’approprier": "lire-oeuvre", "Écrire à la main de manière fluide et efficace": "ecrire-main",
    "Écrire pour réfléchir, apprendre et mémoriser": "ecrire-reflechir", "Produire des écrits variés": "ecrits-varies",
    "Écouter pour comprendre": "ecouter", "Dire pour être compris dans toutes les disciplines": "dire",
    "Participer à des échanges verbaux": "echanges", "Enrichir son vocabulaire dans toutes les disciplines": "vocabulaire",
    "Établir des relations entre les mots": "relations-mots", "Réemployer le vocabulaire étudié": "reemployer",
    "Mémoriser l’orthographe des mots": "orthographe-lexicale", "Analyser une phrase simple": "phrase-simple",
    "Analyser le groupe nominal": "groupe-nominal",
    "Identifier les classes de mots subissant des variations": "classes-variables",
    "Réaliser la chaîne d’accords au sein du groupe nominal": "accords-gn", "Accorder le sujet et le verbe": "accord-sujet-verbe",
    "Approfondir sa maîtrise de la conjugaison": "conjugaison",
    # le CM1 et le CM2
    "Connaître les trois types de phrases et leurs formes": "types-phrases",
    "Distinguer les notions de nature ou classe grammaticale et de fonction": "nature-fonction",
    "Distinguer les notions de nature/classe grammaticales et de fonction": "nature-fonction",
    "Identifier les mots, un groupe de mots selon leur nature": "nature-mots",
    "Identifier les mots, un groupe de mots selon leur nature/classe grammaticale": "nature-mots",
    "Différencier phrase simple et phrase complexe": "phrase-complexe",
}

# --- le champ « qcm » : la règle d'E2 et du cycle 2 -------------------------------------------------
# en français, seuls le vocabulaire et la grammaire se travaillent par QCM ; jamais la lecture, l'écriture, l'oral, ni
# ce qui demande une production ou un geste (utiliser un dictionnaire, réemployer à l'oral ou à l'écrit, mobiliser dans
# l'écriture, transformer à l'oral). Les attendus qui n'en relèvent pas, par classe et par thème, rang dans le thème :
QCM_POSSIBLE = ("Vocabulaire", "Grammaire et orthographe grammaticale")
PAS_QCM = {
    ("CM1", "reemployer"): {1, 2},       # utiliser à bon escient, à l'oral et à l'écrit (production)
    ("CM1", "phrase-simple"): {7},       # utiliser les manipulations syntaxiques (comme en 6e)
    ("CM1", "classes-variables"): {3},   # mobiliser ces connaissances dans l'écriture
    ("CM1", "accords-gn"): {4},          # justifier les variations effectuées (une explication)
    ("CM2", "vocabulaire"): {3},         # utiliser des dictionnaires (un geste, comme au cycle 2)
    ("CM2", "reemployer"): {1, 2},       # utiliser précisément, à l'oral et à l'écrit (production)
    ("CM2", "phrase-simple"): {7},       # mobiliser les manipulations syntaxiques
    ("CM2", "classes-variables"): {2},   # utiliser les outils de référence
}


def propre(texte: str) -> str:
    texte = " ".join(unicodedata.normalize("NFC", texte).split())
    for avant, apres in REECRITS.items():
        texte = texte.replace(avant, apres)
    return texte


def objectifs(bloc: dict, titres: set[str]) -> list[str]:
    lignes = [propre(o) for o in bloc["objectifs"]]
    for (debut, fin), entier in RECOLLES.items():
        if debut in lignes and fin in lignes and lignes.index(fin) == lignes.index(debut) + 1:
            i = lignes.index(debut)
            lignes[i:i + 2] = [entier]
    return [l for l in lignes if l not in titres and l not in PAS_DES_OBJECTIFS]


for classe, (en_vigueur, extrait) in CLASSES.items():
    segment = classe.lower()
    blocs = json.loads((brouillons / f"francais-{segment}.json").read_text(encoding="utf-8"))
    titres = {propre(b["theme"]) for b in blocs}
    themes = []
    for bloc in blocs:
        slug = SLUGS[bloc["theme"]]
        ident = f"francais.{segment}.{slug}"
        attendus = [{"id": f"{ident}.{rang:02d}", "libelle": libelle,
                     "qcm": bloc["domaine"] in QCM_POSSIBLE and rang not in PAS_QCM.get((classe, slug), set())}
                    for rang, libelle in enumerate(objectifs(bloc, titres), 1)]
        if attendus:
            themes.append({"id": ident, "domaine": bloc["domaine"], "theme": bloc["theme"], "attendus": attendus})
    document = {"matiere": "francais", "niveau": classe, "cycle": 3,
                "source": SOURCE | {"en_vigueur": en_vigueur,
                                    "extrait": f"Programme de français pour le cycle 3 (annexe), {extrait}",
                                    "releve": "2026-12-22"},
                "themes": themes}
    entete = (f"# Référentiel des attendus — français, {classe} (générateur procédural du CM1 et du CM2, lot 9, étape 9.1).\n"
              f"# Libellés recopiés MOT POUR MOT des « Objectifs d’apprentissage » du programme officiel (source ci-dessous) ;\n"
              f"# seuls les identifiants et le champ « qcm » (se prête ou non à un QCM : classement du projet, pas du programme)\n"
              f"# sont ajoutés. Méthode et corrections : scripts/programmes/construire_referentiel_francais_c3.py ;\n"
              f"# docs/Generateur-Procedural/lot-9-francais-cm1-cm2.md.\n")
    (sortie / f"francais-{segment}.yaml").write_text(
        entete + yaml.safe_dump(document, allow_unicode=True, sort_keys=False, width=120), encoding="utf-8")
    total = sum(len(t["attendus"]) for t in themes)
    qcm = sum(a["qcm"] for t in themes for a in t["attendus"])
    print(f"francais-{segment}.yaml : {len(themes)} thèmes, {total} attendus, dont {qcm} pour un QCM")
