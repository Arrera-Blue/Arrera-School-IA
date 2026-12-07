"""Brouillon du référentiel des maths du cycle 2 (lot 5, étape 5.0) : les « Objectifs d'apprentissage » de chaque
classe, mot pour mot, avec leur domaine, leur thème et leur sous-thème.

Le programme (annexe 4 de l'arrêté du 22 octobre 2024, BO n° 41 du 31 octobre 2024) range, pour chaque classe, des
tableaux « Objectifs d'apprentissage | Exemples de réussite ». Les objectifs sont des puces « - » dans la colonne de
gauche ; les exemples, des paragraphes **sans puce** dans celle de droite (« Les collections peuvent… », « Face à une
collection… ») : un classement par le contenu, comme pour le français (extraire_objectifs_c2.py), les collerait à
l'objectif d'avant. On lit donc la page **en mode mise en page** (pypdf, `extraction_mode="layout"`), qui garde les
colonnes alignées : la case de gauche est ce qui précède le premier blanc de 3 espaces ou plus ; une puce commence en
colonne 0 (« - … »), sa suite de ligne est en retrait (« … »), une ligne qui ne porte que la colonne de droite commence
loin à droite.

Les titres (domaines, classes, thèmes, sous-thèmes) viennent du sommaire de la première page. Sous-thèmes : les trois
parties du calcul mental ; les longueurs, les masses et les contenances.

Mise en page : un mot coupé en fin de ligne après un trait d'union est recollé sans espace ; **une fraction écrite en
étage** (le numérateur sur une ligne, le dénominateur sur la suivante, à la même colonne : « fractions 1 , 1 et 1 . »
puis « 2 3 10 ») s'écrit « 1/2 » (« fractions 1/2, 1/3 et 1/10. »), chaque dénominateur rattaché au numérateur de sa
colonne ; la case de gauche s'arrête à la colonne de l'en-tête « Exemples de réussite ».

Usage : python -I extraire_objectifs_maths_c2.py <ensel135_annexe4.pdf> -> JSON sur la sortie standard ; sur la sortie
d'erreur, ce qui est à relire (recollages, lignes inattendues dans un tableau)."""
import json
import re
import sys

from pypdf import PdfReader

CLASSES = {"Cours préparatoire": "CP", "Cours élémentaire première année": "CE1",
           "Cours élémentaire deuxième année": "CE2"}
DOMAINES = ("Nombres, calcul et résolution de problèmes", "Grandeurs et mesures", "Espace et géométrie",
            "Organisation et gestion de données")
# les thèmes qui ont des sous-thèmes, et ces sous-thèmes
SOUS_THEMES = {
    "Le calcul mental": {"Mémoriser des faits numériques", "Utiliser ses connaissances en numération pour calculer "
                         "mentalement", "Apprendre des procédures de calcul mental"},
    "Les longueurs et les masses": {"Les longueurs", "Les masses"},
    "Les longueurs, les masses et les contenances": {"Les longueurs", "Les masses", "Les contenances"},
}
ENTETE = re.compile(r"^Objectifs d’apprentissage\s{2,}Exemples de réussite")
PUCE = re.compile(r"^- (\S.*?)\s*$")
SUITE = re.compile(r"^ {2,8}(\S.*?)\s*$")
DENOMINATEURS = re.compile(r"^[\d ]+$")


def etager(ligne: str, denominateurs: str) -> str | None:
    """« fractions 1 , 1 et 1 . » + « 2 3 10 » (alignés sur les numérateurs) → « fractions 1/2, 1/3 et 1/10. » ; None si
    aucun chiffre de la ligne n'est sous un numérateur (le chiffre d'une fraction de la colonne des exemples, qui
    déborde)."""
    numerateurs = [(m.start(), m.end()) for m in re.finditer(r"(?<![\d/])\d+(?![\d/])", ligne)]
    milieu = lambda a, b: (a + b) / 2  # noqa: E731
    places = 0
    for d in sorted(re.finditer(r"\d+", denominateurs), key=lambda m: -m.start()):  # de droite à gauche
        proche = min(numerateurs, key=lambda n: abs(milieu(*n) - milieu(d.start(), d.end())), default=None)
        if proche is None or abs(milieu(*proche) - milieu(d.start(), d.end())) > 3:
            continue
        ligne = ligne[:proche[1]] + "/" + d[0] + ligne[proche[1]:]
        numerateurs.remove(proche)
        places += 1
    return re.sub(r"(\d/\d+) ([,.])", r"\1\2", ligne) if places else None


BLANC = "\x00"  # un blanc de la mise en page à l'intérieur de la case : un espace, ou rien (tranché à la fin)


def case_de_gauche(brute: str, colonne: int) -> str:
    """La case de gauche d'une ligne de tableau : jusqu'à la colonne des exemples. Un blanc de 3 espaces ou plus qui mène
    près de cette colonne est le début d'un exemple qui déborde un peu à gauche (« nombre pair.     d ») : la case s'arrête
    là. Un blanc plus à gauche est dans la case (« l'ordre croissant    ou », mais aussi « interv       alles ») : il est
    marqué, et tranché à la fin par le texte ordinaire du PDF."""
    gauche = brute[:colonne].rstrip()
    retrait = len(gauche) - len(gauche.lstrip())
    case = gauche[:retrait]
    for morceau in re.finditer(r"(\S(?:.*?\S)?)(?=\s{3,}|$)", gauche[retrait:]):
        debut = retrait + morceau.start()
        if case.strip() and debut >= colonne - 6:
            break
        case += (BLANC if case.strip() else "") + morceau[1]
    return case

pages = [p.extract_text(extraction_mode="layout") or "" for p in PdfReader(sys.argv[1]).pages]
lignes = [l.rstrip() for page in pages for l in page.splitlines()]

# le sommaire : de « Sommaire » au deuxième « Principes » (le premier est une entrée du sommaire)
debut = next(i for i, l in enumerate(lignes) if l.strip() == "Sommaire")
fin = [i for i, l in enumerate(lignes) if l.strip() == "Principes"][1]
TITRES = {l.strip() for l in lignes[debut + 1:fin] if l.strip()} - {"Principes"}

blocs, domaine, classe, theme, sous_theme, courant, objectif = [], None, None, None, None, None, None
colonne, gauche_brute = 0, None  # où commence la colonne des exemples ; la dernière case de gauche lue (pour les fractions)
for brute in lignes[fin:]:
    ligne = brute.strip()
    sans_entete = re.match(r"^- \S.*?\s{3,}(\S)", brute)
    if courant is None and sans_entete:  # une puce et un exemple sur la même ligne : un tableau dont l'en-tête manque
        colonne = sans_entete.start(1)
        print(f"~ tableau sans en-tête : {classe} | {theme} | {ligne[:50]}", file=sys.stderr)
        courant = {"domaine": domaine, "classe": classe, "theme": theme or domaine, "sous_theme": sous_theme,
                   "objectifs": []}
        blocs.append(courant)
    if courant is not None:  # dans un tableau
        tranche = brute[:colonne].rstrip()
        if not tranche.strip():  # rien dans la colonne des objectifs
            continue
        if DENOMINATEURS.match(tranche):  # des chiffres seuls : les dénominateurs d'une fraction en étage, ou rien
            etagee = etager(gauche_brute, tranche) if objectif is not None and gauche_brute is not None else None
            if etagee is not None:
                objectif[-1] = re.sub(r"^- ", "", etagee.strip()).strip()
                print(f"~ fraction en étage : {objectif[-1][:70]}", file=sys.stderr)
                gauche_brute = None
            continue
        if ligne in DOMAINES or ligne in CLASSES:  # une autre classe, un autre domaine : le tableau est fini
            courant, objectif = None, None
        elif ligne in TITRES and not brute.startswith(" "):  # un titre dans le tableau : un nouveau bloc, même tableau
            if theme in SOUS_THEMES and ligne in SOUS_THEMES[theme]:
                sous_theme = ligne
            else:
                theme, sous_theme = ligne, None
            courant = {"domaine": domaine, "classe": classe, "theme": theme, "sous_theme": sous_theme, "objectifs": []}
            blocs.append(courant)
            objectif = None
            continue
        else:
            gauche = case_de_gauche(brute, colonne)
            if not gauche.strip():
                continue
            puce, suite = PUCE.match(gauche), SUITE.match(gauche)
            if puce:
                objectif = [puce[1]]
                courant["objectifs"].append(objectif)
                gauche_brute = gauche
                continue
            if suite and objectif is not None:
                if re.search(r"\w-$", objectif[-1]):
                    print(f"~ recollé : …{objectif[-1][-25:]}|{suite[1][:25]}…", file=sys.stderr)
                objectif.append(suite[1])
                gauche_brute = gauche
                continue
            if gauche.startswith(" " * 9):
                print(f"? ligne ignorée dans la colonne des objectifs : {gauche.strip()[:70]}", file=sys.stderr)
                continue
            courant, objectif = None, None  # le tableau est fini : la ligne est un titre ou un paragraphe
    if ligne in DOMAINES:
        domaine, theme, sous_theme = ligne, None, None
    elif ligne in CLASSES:
        classe, theme, sous_theme = CLASSES[ligne], None, None
    elif ENTETE.match(ligne):
        colonne = brute.index("Exemples de réussite")
        courant = {"domaine": domaine, "classe": classe, "theme": theme or domaine, "sous_theme": sous_theme,
                   "objectifs": []}
        blocs.append(courant)
    elif ligne in TITRES:
        if theme in SOUS_THEMES and ligne in SOUS_THEMES[theme]:
            sous_theme = ligne
        else:
            theme, sous_theme = ligne, None


def recoller(morceaux: list[str]) -> str:
    texte = ""
    for m in morceaux:
        texte += m if re.search(r"\w-$", texte) else (" " if texte else "") + m
    return re.sub(r"\s+", " ", texte).strip()


def normal(t: str) -> str:
    t = re.sub(r"(\d+)/(\d+)", r"\1 \2", t)
    return re.sub(r"\s+", " ", re.sub(r"\s+([,.;:)])", r"\1", t)).strip()


# le texte ordinaire du PDF, pour trancher les blancs marqués : un espace, ou rien
ORDINAIRE = ""
for page in PdfReader(sys.argv[1]).pages:
    for ligne in (page.extract_text() or "").splitlines():
        ligne = re.sub(r"^\s*-\s+", "", ligne.strip())
        if ligne:
            ORDINAIRE += ligne if re.search(r"\w-$", ORDINAIRE) else " " + ligne
ORDINAIRE = normal(ORDINAIRE)


def trancher(libelle: str) -> str:
    if BLANC not in libelle:
        return libelle
    nombre = libelle.count(BLANC)
    for choix in range(2 ** nombre):  # chaque blanc : un espace (bit 0) ou rien (bit 1)
        essai = libelle
        for k in range(nombre):
            essai = essai.replace(BLANC, "" if choix >> k & 1 else " ", 1)
        if normal(essai) in ORDINAIRE:
            print(f"~ blanc de mise en page tranché : {essai[:90]}", file=sys.stderr)
            return essai
    retenu = libelle.replace(BLANC, " ")
    print(f"? blanc de mise en page non tranché (un espace) : {retenu[:90]}", file=sys.stderr)
    return retenu


# un titre suivi de son introduction, puis de l'en-tête d'un tableau, laisse un bloc vide : retiré
sortie = [{**{k: v for k, v in b.items() if k != "objectifs"},
           "objectifs": [{"libelle": trancher(recoller(o))} for o in b["objectifs"]]} for b in blocs if b["objectifs"]]
json.dump(sortie, sys.stdout, ensure_ascii=False, indent=1)
