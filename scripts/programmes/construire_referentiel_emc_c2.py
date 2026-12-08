"""Le référentiel de l'EMC du cycle 2 (lot 4, étape 4.1) : emc-cp.yaml, emc-ce1.yaml, emc-ce2.yaml, à partir du brouillon
d'extraire_objectifs_emc_c2.py. Les libellés sont recopiés tels quels ; s'y ajoutent les identifiants, les notions du
thème (« notions ») et le champ « qcm » : un classement du projet, pas du programme (docs/Generateur-Procedural/
lot-4-emc.md §6.2) — une connaissance (« savoir que… », « identifier le drapeau français », « connaître et appliquer les
règles élémentaires d'hygiène ») se prête à un QCM ; une attitude à développer (« consolider sa confiance en soi »,
« apprendre à chanter… La Marseillaise ») non ; les règles de l'intimité personnelle, sujet délicat, restent à la classe.

Usage : python -I construire_referentiel_emc_c2.py <brouillon.json> <dossier generateur/programmes>"""
import json
import sys
from pathlib import Path

import yaml

IDENTIFIANTS = {
    "Connaissance et maîtrise de soi": "maitrise-soi",
    "Les règles collectives et l’autonomie": "regles-autonomie",
    "Règles d’hygiène et exigence d’intimité": "hygiene-intimite",
    "Être élève à l’école de la République": "eleve-republique",
    "Altérité et sociabilité": "alterite-sociabilite",
    "Règles collectives et prise d’initiative": "regles-initiative",
    "Principes et symboles de la République": "principes-symboles",
    "L’engagement pour le bien commun": "bien-commun",
    "La République et son fonctionnement": "republique-fonctionnement",
}
# les débuts de libellé qui ne se prêtent pas à un QCM (le classement du projet)
PAS_QCM = ("trouver les réponses appropriées", "consolider sa confiance", "acquérir une estime de soi",
           "développer son autonomie", "prendre des initiatives", "respecter les équipements",
           "Avoir conscience de son intégrité", "connaître et respecter les règles élémentaires de l’intimité",
           "développer sa capacité d’empathie", "s’entraider et partager", "reconnaitre la diversité comme richesse",
           "faire comprendre que la solidarité", "apprendre à chanter", "aborder des enjeux d’intérêt collectif")
EN_VIGUEUR = {"CP": "au CP depuis la rentrée 2024-2025 (article 3 de l’arrêté)",
              "CE1": "au CE1 depuis la rentrée 2025-2026 (article 3 de l’arrêté)",
              "CE2": "au CE2 depuis la rentrée 2026-2027 (article 3 de l’arrêté)"}
TITRES = {"CP": "CP : Se reconnaitre comme individu et élève", "CE1": "CE1 : Respecter les autres",
          "CE2": "CE2 : Apprendre ensemble et vivre ensemble"}
ENTETE = """# Référentiel des attendus — emc, {niveau} (générateur procédural du cycle 2, lot 4, étape 4.1). Libellés recopiés
# MOT POUR MOT de la colonne « Contenus d’enseignement » du programme d’enseignement moral et civique (source
# ci-dessous ; le PDF du BO : https://www.education.gouv.fr/sites/default/files/Bulletin_officiel_MENJS_2024_06_13_BO24-1718196134.pdf) ;
# seuls les identifiants, les notions du thème (colonne « Notions abordées ») et le champ « qcm » (se prête ou non à un
# QCM : classement du projet, pas du programme) sont ajoutés. Méthode : docs/Generateur-Procedural/lot-4-emc.md §6.2.
"""


def construire(brouillon: list[dict], dossier: Path) -> dict[str, int]:
    comptes = {}
    for niveau in ("CP", "CE1", "CE2"):
        themes = []
        for bloc in (b for b in brouillon if b["classe"] == niveau):
            ident = f"emc.{niveau.lower()}.{IDENTIFIANTS[bloc['theme']]}"
            themes.append({"id": ident, "domaine": bloc["titre_classe"], "theme": bloc["theme"], "notions": bloc["notions"],
                           "attendus": [{"id": f"{ident}.{i:02d}", "libelle": libelle,
                                         "qcm": not libelle.startswith(PAS_QCM)}
                                        for i, libelle in enumerate(bloc["objectifs"], 1)]})
        doc = {"matiere": "emc", "niveau": niveau, "cycle": 2,
               "source": {"texte": "Programme d’enseignement moral et civique du cours préparatoire à la classe terminale "
                                   "(annexe de l’arrêté)",
                          "arrete": "Arrêté du 29 mai 2024 (JO du 12 juin 2024)", "nor": "MENE2413934A",
                          "bo": "BO n° 24 du 13 juin 2024", "url": "https://www.education.gouv.fr/bo/2024/Hebdo24/MENE2413934A",
                          "en_vigueur": EN_VIGUEUR[niveau],
                          "extrait": f"Programme d’enseignement moral et civique (annexe), « École élémentaire », « {TITRES[niveau]} »",
                          "releve": "2026-12-08"},
               "themes": themes}
        texte = ENTETE.format(niveau=niveau) + yaml.safe_dump(doc, allow_unicode=True, sort_keys=False, width=120)
        (dossier / f"emc-{niveau.lower()}.yaml").write_text(texte, encoding="utf-8")
        comptes[niveau] = sum(len(t["attendus"]) for t in themes)
    return comptes


if __name__ == "__main__":
    print(construire(json.loads(Path(sys.argv[1]).read_text(encoding="utf-8")), Path(sys.argv[2])))
