"""Le référentiel des arts plastiques du cycle 2 (lot 6, étape 6.1) : arts-plastiques-cp.yaml, -ce1.yaml, -ce2.yaml, à
partir du brouillon d'extraire_objectifs_arts_c2.py. Le programme est **un programme de cycle** : les trois fichiers ont
les mêmes libellés (seuls les identifiants changent de classe), recopiés tels quels ; s'y ajoutent les identifiants, la
colonne d'où vient chaque thème (« competences », « attendus », « connaissances »), les domaines du socle d'une
compétence (« socle ») et le champ « qcm » : un classement du projet, pas du programme (docs/Generateur-Procedural/
lot-6-arts-plastiques.md §6.3), revu à la conception (6.2, décision 10). Presque tout se pratique ; se prêtent à un
QCM : connaître des œuvres (« Connaître diverses formes artistiques… », « S’approprier quelques œuvres… »), les effets des
couleurs (« Expérimenter les effets des couleurs… » : leurs mélanges se vérifient) et le vocabulaire des domaines
(« Représenter le monde environnant… (dessin, collage, modelage, sculpture, photographie …) »).

Usage : python -I construire_referentiel_arts_c2.py <brouillon.json> <dossier generateur/programmes>"""
import json
import sys
from pathlib import Path

import yaml

COMPETENCES = {"Expérimenter, produire, créer": "experimenter-produire-creer",
               "Mettre en œuvre un projet artistique": "projet-artistique",
               "S’exprimer, analyser sa pratique, celle de ses pairs ; établir une relation avec celle des artistes, "
               "s’ouvrir à l’altérité": "s-exprimer-analyser",
               "Se repérer dans les domaines liés aux arts plastiques, être sensible aux questions de l’art.": "se-reperer"}
QUESTIONS = {"La représentation du monde": "representation-monde", "L’expression des émotions": "expression-emotions",
             "La narration et le témoignage par les images": "narration-temoignage"}
# les débuts de libellé qui se prêtent à un QCM (le classement du projet)
# « Représenter le monde environnant… (dessin, collage, modelage…) » : le vocabulaire des domaines (décision 10 du 10/12)
QCM = ("S’approprier quelques œuvres", "Connaître diverses formes artistiques", "Expérimenter les effets des couleurs",
       "Représenter le monde environnant")
ENTETE = """# Référentiel des attendus — arts-plastiques, {niveau} (générateur procédural du cycle 2, lot 6, étape 6.1). Libellés
# recopiés MOT POUR MOT du programme du cycle 2 (annexe 1 de l'arrêté du 17 juillet 2020, volet 3, « Arts plastiques ») :
# les compétences travaillées, les attendus de fin de cycle, les connaissances et compétences associées de chaque
# question. UN PROGRAMME DE CYCLE : les mêmes libellés au CP, au CE1 et au CE2. Seuls les identifiants, la colonne, les
# domaines du socle et le champ « qcm » (se prête ou non à un QCM : classement du projet, pas du programme) sont ajoutés.
# Méthode : docs/Generateur-Procedural/lot-6-arts-plastiques.md §6.3.
"""


def themes(brouillon: dict, classe: str) -> list[dict]:
    seg = classe.lower()

    def theme(ident, domaine, titre, colonne, libelles, **plus):
        tid = f"arts-plastiques.{seg}.{ident}"
        return {"id": tid, "domaine": domaine, "theme": titre, "colonne": colonne, **plus,
                "attendus": [{"id": f"{tid}.{i:02d}", "libelle": l, "qcm": l.startswith(QCM)}
                             for i, l in enumerate(libelles, 1)]}

    resultat = [theme(COMPETENCES[b["theme"]], "Compétences travaillées", b["theme"], "competences", b["objectifs"],
                      socle=b["socle"]) for b in brouillon["competences"]]
    resultat.append(theme("attendus-fin-de-cycle", "Attendus de fin de cycle", "Attendus de fin de cycle", "attendus",
                          brouillon["attendus_fin_de_cycle"]))
    resultat += [theme(QUESTIONS[b["theme"]], "Connaissances et compétences associées", b["theme"], "connaissances",
                       b["objectifs"]) for b in brouillon["questions"]]
    return resultat


def construire(brouillon: dict, dossier: Path) -> dict[str, int]:
    comptes = {}
    for classe in ("CP", "CE1", "CE2"):
        doc = {"matiere": "arts-plastiques", "niveau": classe, "cycle": 2,
               "source": {"texte": "Programme d’enseignement du cycle des apprentissages fondamentaux (cycle 2), annexe 1 "
                                   "de l’arrêté",
                          "arrete": "Arrêté du 17 juillet 2020 (JO du 28 juillet 2020)", "nor": "MENE2018714A",
                          "bo": "BO n° 31 du 30 juillet 2020", "url": "https://www.education.gouv.fr/bo/20/Hebdo31/MENE2018714A.htm",
                          "en_vigueur": "depuis la rentrée 2020 ; un programme de cycle : les mêmes attendus au CP, au CE1 et au CE2",
                          "extrait": "Programme du cycle 2 (annexe 1), volet 3, « Enseignements artistiques », « Arts plastiques »",
                          "releve": "2026-12-10"},
               "themes": themes(brouillon, classe)}
        texte = ENTETE.format(niveau=classe) + yaml.safe_dump(doc, allow_unicode=True, sort_keys=False, width=120)
        (dossier / f"arts-plastiques-{classe.lower()}.yaml").write_text(texte, encoding="utf-8")
        comptes[classe] = sum(len(t["attendus"]) for t in doc["themes"])
    return comptes


if __name__ == "__main__":
    print(construire(json.loads(Path(sys.argv[1]).read_text(encoding="utf-8")), Path(sys.argv[2])))
