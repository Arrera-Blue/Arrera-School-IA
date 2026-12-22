"""Chaque libellé du français du CM1 et du CM2 cherché dans le texte officiel (lot 9, étape 9.1), mise en page mise à
part (les sauts de ligne, les numéros de page). Usage : python -I verifier_mot_pour_mot_francais_c3.py <texte.txt>
<dossier generateur/programmes>"""
import re
import sys
import unicodedata
from pathlib import Path

import yaml

texte, ref = Path(sys.argv[1]), Path(sys.argv[2])


def plat(t: str) -> str:
    t = unicodedata.normalize("NFC", t)
    t = re.sub(r"=== page \d+ ===", " ", t)
    t = re.sub(r"(?<=-)\s*\n\s*(?=\w)", "", t)  # « plus-que-⏎parfait » : le trait d'union en fin de ligne
    return re.sub(r"\s+", " ", t)


source = plat(texte.read_text(encoding="utf-8"))
total = absents = 0
for classe in ("cm1", "cm2"):
    for theme in yaml.safe_load((ref / f"francais-{classe}.yaml").read_text(encoding="utf-8"))["themes"]:
        for a in theme["attendus"]:
            total += 1
            if re.sub(r"\s+", " ", a["libelle"]) not in source:
                absents += 1
                print("ABSENT", a["id"], a["libelle"][:100])
print(f"{total} libellés, {absents} introuvables tels quels dans la source")
