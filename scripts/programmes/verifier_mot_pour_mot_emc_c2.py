"""Chaque libellé de l'EMC du cycle 2 (emc-cp.yaml…) est-il dans le texte officiel, mot pour mot ?

Le texte de référence est celui de pypdf en mode ordinaire, page par page, les lignes recollées : la même lecture que
l'extraction (le mode mise en page ne rend rien sur ces pages, et le projet n'a pas d'autre lecteur PDF) ; la
vérification attrape donc une erreur de recollage ou une retouche du fichier, pas une erreur de lecture du PDF. La puce
« » est retirée ; la mise en page est mise à part (sauts de ligne, espaces, mot coupé après un trait d'union).

Usage : python -I verifier_mot_pour_mot_emc_c2.py <bo24.pdf> <emc-cp.yaml …>"""
import re
import sys

import yaml
from pypdf import PdfReader

texte = ""
for page in PdfReader(sys.argv[1]).pages:
    for ligne in (page.extract_text() or "").replace("", " ").splitlines():
        ligne = ligne.strip()
        if ligne:
            texte += ligne if re.search(r"[a-zà-ÿ]-$", texte) else " " + ligne


def normal(t: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"\s+([,.;:)»])", r"\1", t)).strip()


texte = normal(texte)
absents = []
total = 0
for chemin in sys.argv[2:]:
    doc = yaml.safe_load(open(chemin, encoding="utf-8"))
    for theme in doc["themes"]:
        if normal(theme["theme"]) not in texte:
            absents.append(f"thème : {theme['theme']}")
        for a in theme["attendus"]:
            total += 1
            if normal(a["libelle"]) not in texte:
                absents.append(f"{a['id']} : {a['libelle']}")
print(f"{total} libellés ; absents du texte officiel : {len(absents)}")
for a in absents:
    print("  ✗", a)
sys.exit(1 if absents else 0)
