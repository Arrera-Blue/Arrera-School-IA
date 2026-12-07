"""Chaque libellé des maths du cycle 2 (le brouillon, ou les fichiers maths-cp.yaml…) est-il dans le texte officiel, mot
pour mot ? Le texte de référence est celui de pypdf **en mode ordinaire** : une autre lecture que celle de l'extraction
(extraire_objectifs_maths_c2.py, en mode mise en page), donc une vérification indépendante.

La mise en page est mise à part : sauts de ligne et de page, espaces (et l'espace avant une ponctuation), puce « - » en
début de ligne, mot coupé après un trait d'union en fin de ligne ; une fraction en étage, que le texte ordinaire rend
« 1 2 » et le relevé « 1/2 ». Le texte ordinaire intercale parfois une ligne de la colonne des exemples au milieu d'un
objectif : un libellé retrouvé **en morceaux, dans l'ordre et à moins de 400 caractères l'un de l'autre**, est accepté et
signalé (à regarder une fois à la main).

Usage : python -I verifier_mot_pour_mot_maths_c2.py <ensel135_annexe4.pdf> <brouillon.json | maths-cp.yaml …>"""
import json
import re
import sys

from pypdf import PdfReader

texte = ""
for page in PdfReader(sys.argv[1]).pages:
    for ligne in (page.extract_text() or "").splitlines():
        ligne = re.sub(r"^\s*-\s+", "", ligne.strip())
        if ligne:
            texte += ligne if re.search(r"\w-$", texte) else " " + ligne


def normal(t: str) -> str:
    t = re.sub(r"(\d+)/(\d+)", r"\1 \2", t)
    t = re.sub(r"\s+([,.;:)])", r"\1", t)
    return re.sub(r"\s+", " ", t).strip()


texte = normal(texte)
libelles = []
for chemin in sys.argv[2:]:
    if chemin.endswith(".json"):
        libelles += [o["libelle"] for b in json.load(open(chemin, encoding="utf-8")) for o in b["objectifs"]]
    else:
        import yaml
        doc = yaml.safe_load(open(chemin, encoding="utf-8"))
        libelles += [a["libelle"] for t in doc["themes"] for a in t["attendus"]]

def en_morceaux(libelle: str) -> bool:
    """Le libellé, coupé en morceaux consécutifs, chacun dans le texte, dans l'ordre, à moins de 400 caractères ; chaque
    occurrence d'un morceau est essayée (le début d'un libellé peut être aussi celui d'un autre, d'une autre classe)."""
    mots = libelle.split(" ")

    def chercher(i: int, position: int) -> bool:
        if i == len(mots):
            return True
        for j in range(len(mots), i, -1):  # le plus long morceau d'abord
            morceau = " ".join(mots[i:j])
            if len(morceau) < 3:
                continue
            k = texte.find(morceau, max(position, 0))
            while k != -1 and (position == -1 or k - position < 400):
                if chercher(j, k + len(morceau)):
                    return True
                k = texte.find(morceau, k + 1)
        return False

    return chercher(0, -1)


absents = []
for l in libelles:
    if normal(l) in texte:
        continue
    if en_morceaux(normal(l)):
        print(f"  ~ en morceaux (l'autre colonne intercalée) : {l[:90]}")
        continue
    absents.append(l)
print(f"{len(libelles) - len(absents)} libellés sur {len(libelles)} retrouvés tels quels")
for l in absents:
    print("  ✗", l)
sys.exit(1 if absents else 0)
