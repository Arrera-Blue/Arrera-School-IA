"""Le référentiel de l'éducation musicale du cycle 2 (lot 7, étape 7.1) : education-musicale-cp.yaml, -ce1.yaml,
-ce2.yaml, à partir du brouillon d'extraire_objectifs_musique_c2.py. **Un programme de cycle** : les trois fichiers ont les
mêmes libellés (seuls les identifiants changent de classe), recopiés tels quels ; s'y ajoutent les identifiants, la
colonne d'où vient chaque thème (« competences », « attendus », « connaissances »), les domaines du socle d'une
compétence (« socle »), la sorte de puce d'un libellé des connaissances et compétences associées (`sous_theme` :
« Compétences associées » ou « Connaissances ») et le champ « qcm » : un classement du projet, pas du programme
(docs/Generateur-Procedural/lot-7-education-musicale.md §6.2), revu à la conception (7.2, décision 8). Se prêtent à un
QCM : le vocabulaire que nomme le programme (les registres vocaux, l'usage musical de la voix, le lexique pour décrire la
musique, les paramètres du son), les grandes œuvres du patrimoine, la diversité des matériaux sonores (les familles
d'instruments) et l'expérience des paramètres du son (des sons fabriqués, à comparer) ; le reste se pratique ou s'écoute.

Usage : python -I construire_referentiel_musique_c2.py <brouillon.json> <dossier generateur/programmes>"""
import json
import sys
from pathlib import Path

import yaml

IDENTIFIANTS = {"Chanter": "chanter", "Écouter, comparer": "ecouter-comparer", "Explorer et imaginer": "explorer-imaginer",
                "Échanger, partager": "echanger-partager"}
# les débuts de libellé qui se prêtent à un QCM (le classement du projet)
# « Diversité des matériaux sonores » (les familles d'instruments) et « Expérimenter les paramètres du son » (des sons
# fabriqués, à comparer) : décision 8 du 11/12
QCM = ("Les principaux registres vocaux", "Éléments de vocabulaire concernant l’usage musical de la voix",
       "Lexique élémentaire pour décrire la musique", "Éléments de vocabulaire liés aux paramètres du son",
       "Quelques grandes œuvres du patrimoine", "Diversité des matériaux sonores",
       "Expérimenter les paramètres du son")
ENTETE = """# Référentiel des attendus — education-musicale, {niveau} (générateur procédural du cycle 2, lot 7, étape 7.1). Libellés
# recopiés MOT POUR MOT du programme du cycle 2 (annexe 1 de l'arrêté du 17 juillet 2020, volet 3, « Éducation
# musicale ») : les compétences travaillées, les attendus de fin de cycle, les connaissances et compétences associées
# de chaque compétence. UN PROGRAMME DE CYCLE : les mêmes libellés au CP, au CE1 et au CE2. Seuls les identifiants, la
# colonne, les domaines du socle, la sorte de puce (sous_theme) et le champ « qcm » (se prête ou non à un QCM :
# classement du projet, pas du programme) sont ajoutés. Méthode : docs/Generateur-Procedural/lot-7-education-musicale.md §6.2.
"""


def themes(brouillon: dict, classe: str) -> list[dict]:
    seg = classe.lower()

    def attendu(tid, i, libelle, sous_theme=None):
        return {"id": f"{tid}.{i:02d}", "libelle": libelle, **({"sous_theme": sous_theme} if sous_theme else {}),
                "qcm": libelle.startswith(QCM)}

    resultat = []
    for b in brouillon["competences"]:
        tid = f"education-musicale.{seg}.{IDENTIFIANTS[b['theme']]}"
        resultat.append({"id": tid, "domaine": "Compétences travaillées", "theme": b["theme"], "colonne": "competences",
                         "socle": b["socle"], "attendus": [attendu(tid, i, l) for i, l in enumerate(b["objectifs"], 1)]})
    tid = f"education-musicale.{seg}.attendus-fin-de-cycle"
    resultat.append({"id": tid, "domaine": "Attendus de fin de cycle", "theme": "Attendus de fin de cycle", "colonne": "attendus",
                     "attendus": [attendu(tid, i, l) for i, l in enumerate(brouillon["attendus_fin_de_cycle"], 1)]})
    for b in brouillon["connaissances"]:
        tid = f"education-musicale.{seg}.{IDENTIFIANTS[b['theme']]}-associees"
        libelles = [(l, "Compétences associées") for l in b["competences"]] + [(l, "Connaissances") for l in b["connaissances"]]
        resultat.append({"id": tid, "domaine": "Connaissances et compétences associées", "theme": b["theme"],
                         "colonne": "connaissances",
                         "attendus": [attendu(tid, i, l, s) for i, (l, s) in enumerate(libelles, 1)]})
    return resultat


def construire(brouillon: dict, dossier: Path) -> dict[str, int]:
    comptes = {}
    for classe in ("CP", "CE1", "CE2"):
        doc = {"matiere": "education-musicale", "niveau": classe, "cycle": 2,
               "source": {"texte": "Programme d’enseignement du cycle des apprentissages fondamentaux (cycle 2), annexe 1 "
                                   "de l’arrêté",
                          "arrete": "Arrêté du 17 juillet 2020 (JO du 28 juillet 2020)", "nor": "MENE2018714A",
                          "bo": "BO n° 31 du 30 juillet 2020", "url": "https://www.education.gouv.fr/bo/20/Hebdo31/MENE2018714A.htm",
                          "en_vigueur": "depuis la rentrée 2020 ; un programme de cycle : les mêmes attendus au CP, au CE1 et au CE2",
                          "extrait": "Programme du cycle 2 (annexe 1), volet 3, « Enseignements artistiques », « Éducation musicale »",
                          "releve": "2026-12-10"},
               "themes": themes(brouillon, classe)}
        texte = ENTETE.format(niveau=classe) + yaml.safe_dump(doc, allow_unicode=True, sort_keys=False, width=120)
        (dossier / f"education-musicale-{classe.lower()}.yaml").write_text(texte, encoding="utf-8")
        comptes[classe] = sum(len(t["attendus"]) for t in doc["themes"])
    return comptes


if __name__ == "__main__":
    print(construire(json.loads(Path(sys.argv[1]).read_text(encoding="utf-8")), Path(sys.argv[2])))
