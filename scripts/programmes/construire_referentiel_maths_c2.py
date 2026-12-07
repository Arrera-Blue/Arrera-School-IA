"""Le référentiel des maths du cycle 2 (lot 5, étape 5.0) : du brouillon (extraire_objectifs_maths_c2.py) aux fichiers
`generateur/programmes/maths-cp.yaml`, `-ce1.yaml`, `-ce2.yaml`, au format d'E2. Les libellés sont ceux du brouillon, mot
pour mot ; seuls les identifiants des thèmes et le champ « qcm » (un classement du projet, pas du programme) sont ajoutés,
plus les trois objectifs du CE2 sans puce (ci-dessous).

Usage : python -I construire_referentiel_maths_c2.py <brouillon.json> <dossier generateur/programmes>"""
import json
import sys
from pathlib import Path

import yaml

brouillon, sortie = json.load(open(sys.argv[1], encoding="utf-8")), Path(sys.argv[2])

# Au CE2, « Organisation et gestion de données » écrit ses trois objectifs sans puce : l'extraction (qui lit les puces)
# ne les voit pas. Recopiés à la main, mot pour mot (« diagramme en barre » au singulier, comme dans le texte), et
# vérifiés comme les autres par verifier_mot_pour_mot_maths_c2.py.
SANS_PUCE = {"domaine": "Organisation et gestion de données", "classe": "CE2",
             "theme": "Organisation et gestion de données", "sous_theme": None, "objectifs": [
                 {"libelle": "Produire un tableau ou un diagramme en barres pour présenter des données recueillies."},
                 {"libelle": "Lire et interpréter les données d’un tableau à double entrée ou d’un diagramme en barres."},
                 {"libelle": "Résoudre des problèmes en utilisant les données d’un tableau à double entrée ou d’un "
                             "diagramme en barre."}]}
assert not any(b["classe"] == "CE2" and b["theme"] == SANS_PUCE["theme"] for b in brouillon)
brouillon = brouillon + [SANS_PUCE]

# les identifiants des thèmes, repris de la 6e quand le thème est le même (fractions, durees, geometrie-plane, donnees)
THEMES = {
    "Les nombres entiers": "nombres-entiers",
    "Les fractions": "fractions",
    "Les quatre opérations": "operations",
    "Le calcul mental": "calcul-mental",
    "La résolution de problèmes": "problemes",
    "Les longueurs et les masses": "longueurs-masses",
    "Les longueurs, les masses et les contenances": "longueurs-masses-contenances",
    "La monnaie": "monnaie",
    "Le repérage dans le temps": "durees",
    "Le repérage dans le temps et les durées": "durees",
    "Les solides": "solides",
    "La géométrie plane": "geometrie-plane",
    "Le repérage dans l’espace": "reperage-espace",
    "Organisation et gestion de données": "donnees",
}

# Le champ « qcm » : un attendu se prête à un QCM si une question à une seule réponse, à choisir, peut montrer qu'il est
# acquis : en texte, ou avec une figure dessinée par le programme (décision 2 du lot 5 : l'horloge, la demi-droite
# graduée, une collection, une figure). Pas QCM : manipuler, construire, tracer, mesurer avec un instrument, se déplacer,
# produire un tableau ou un plan. Les attendus qui ne s'y prêtent pas, par classe et par thème, rang dans le thème :
PAS_QCM = {
    ("CP", "nombres-entiers"): {2},                 # construire des collections
    ("CE1", "nombres-entiers"): {2},
    ("CE2", "nombres-entiers"): {2},
    ("CE2", "fractions"): {2},                      # partager une unité de longueur et mesurer (manipulation)
    ("CP", "longueurs-masses"): {4},                # mesurer avec une règle graduée
    ("CE1", "longueurs-masses"): {4},
    ("CE2", "longueurs-masses-contenances"): {5, 9, 10},  # tracer ; comparer au compas ; mesurer à la règle
    ("CP", "durees"): {2},                          # positionner les aiguilles
    ("CE1", "durees"): {2},
    ("CE2", "durees"): {2},
    ("CP", "solides"): {4},                         # construire
    ("CE1", "solides"): {5},
    ("CE2", "solides"): {5, 6},                     # construire ; construire à partir d'un patron
    ("CP", "geometrie-plane"): {5, 6, 7},           # utiliser la règle ; tracer ; construire
    ("CE1", "geometrie-plane"): {4, 5, 6},          # reproduire, construire ; vérifier et tracer aux instruments
    ("CE2", "geometrie-plane"): {4, 7},             # reproduire, construire ; compléter une figure symétrique
    ("CP", "reperage-espace"): {2, 3, 4, 5, 6},     # situer dans la classe, représenter, assembler, se déplacer
    ("CE1", "reperage-espace"): {2, 3, 4},
    ("CP", "donnees"): {1, 2},                      # collecter, présenter, construire un tableau
    ("CE1", "donnees"): {1},                        # produire un tableau ou un diagramme
    ("CE2", "donnees"): {1},
}

SOURCE = {
    "texte": "Programme de mathématiques du cycle 2 (annexe 4 de l’arrêté)",
    "arrete": "Arrêté du 22 octobre 2024 (JO du 25 octobre 2024)",
    "nor": "MENE2415135A",
    "bo": "BO n° 41 du 31 octobre 2024",
    "url": "https://www.education.gouv.fr/bo/2024/Hebdo41/MENE2415135A",
    "en_vigueur": "en CP, CE1 et CE2 depuis la rentrée 2025-2026 (article 3 de l’arrêté)",
}
EXTRAIT = {"CP": "« Cours préparatoire »", "CE1": "« Cours élémentaire première année »",
           "CE2": "« Cours élémentaire deuxième année »"}
ENTETE = """# Référentiel des attendus — maths, {classe} (générateur procédural du cycle 2, lot 5, étape 5.0). Libellés recopiés
# MOT POUR MOT des « Objectifs d’apprentissage » du programme officiel (source ci-dessous ; le PDF de l’annexe :
# https://www.education.gouv.fr/sites/default/files/ensel135_annexe4.pdf) ; seuls les identifiants et le champ « qcm »
# (se prête ou non à un QCM, avec une figure s'il le faut : classement du projet, pas du programme) sont ajoutés. Mise en
# page : une fraction écrite en étage s'écrit « 1/2 ». Méthode et corrections :
# docs/Generateur-Procedural/lot-5-maths-cycle-2.md §9.1.
"""


class Ligne(yaml.SafeDumper):
    pass


for classe in ("CP", "CE1", "CE2"):
    segment = classe.lower()
    themes, par_theme = [], {}
    for bloc in (b for b in brouillon if b["classe"] == classe):
        cle = THEMES[bloc["theme"]]
        if cle not in par_theme:  # les sous-thèmes d'un thème (le calcul mental…) : un seul thème, numéroté de suite
            par_theme[cle] = {"id": f"maths.{segment}.{cle}", "domaine": bloc["domaine"], "theme": bloc["theme"],
                              "attendus": []}
            themes.append(par_theme[cle])
        theme = par_theme[cle]
        for objectif in bloc["objectifs"]:
            rang = len(theme["attendus"]) + 1
            attendu = {"id": f"{theme['id']}.{rang:02d}", "libelle": objectif["libelle"],
                       "qcm": rang not in PAS_QCM.get((classe, cle), set())}
            if bloc["sous_theme"]:
                attendu["sous_theme"] = bloc["sous_theme"]
            theme["attendus"].append(attendu)
    doc = {"matiere": "maths", "niveau": classe, "cycle": 2,
           "source": SOURCE | {"extrait": f"Programme de mathématiques du cycle 2 (annexe 4), {EXTRAIT[classe]}",
                               "releve": "2026-12-07"},
           "themes": themes}
    texte = ENTETE.format(classe=classe) + yaml.dump(doc, Dumper=Ligne, allow_unicode=True, sort_keys=False, width=120)
    (sortie / f"maths-{segment}.yaml").write_text(texte, encoding="utf-8")
    n = sum(len(t["attendus"]) for t in themes)
    print(f"maths-{segment}.yaml : {len(themes)} thèmes, {n} attendus, dont {sum(a['qcm'] for t in themes for a in t['attendus'])} QCM")
