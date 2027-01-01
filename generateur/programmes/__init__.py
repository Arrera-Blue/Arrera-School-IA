"""Le référentiel des programmes officiels (évolution E2) : se baser sur les programmes de l'Éducation nationale.

Un fichier par matière et par classe (`maths-6e.yaml`…) : les « Objectifs d'apprentissage » du programme en vigueur,
recopiés MOT POUR MOT, rangés par thème, avec la source (arrêté, NOR, Bulletin officiel). Méthode, vérification et
corrections : docs/etapes/etape-E2-programmes.md. Au cycle 2, les sciences et technologie et l'histoire-géographie
viennent des programmes de 2026, en vigueur au CP depuis la rentrée 2026, au CE1 et au CE2 à la rentrée 2027 ; en
histoire-géographie, la colonne « Attendus » est relevée aussi (`colonne` : « objectifs » ou « attendus »). L'anglais
du cycle 2 vient du programme de langues vivantes de 2026 (lot 3 : docs/Generateur-Procedural/lot-3-anglais.md), en
vigueur aux mêmes dates : les attendus de fin d'année (`colonne: attendus`) et les objectifs d'apprentissage
(`colonne: objectifs`), avec le code de la compétence (`code` : CO-CP…) et le niveau du CECRL (`niveau_cecrl`).

Identifiants : `maths.6e.fractions` désigne un thème, `maths.6e.fractions.09` un attendu de ce thème. Un exercice
peut viser un attendu précis ou un thème entier ; un filtre sur un thème trouve aussi les exercices de ses attendus
(`couvre`). La classe s'y écrit en minuscules (`francais.ce1.…` pour le CE1 : `segment`).

`reperes.yaml` : des notions qui n'apparaissent qu'à partir d'une classe (« racine carrée » : 4e), pour avertir
quand un exercice sort de son niveau (validation/programme.py).
"""

import math
import re
import unicodedata
from dataclasses import asdict, dataclass
from functools import cache
from pathlib import Path

import yaml

DOSSIER = Path(__file__).parent
# les classes, dans l'ordre de la scolarité (`rang`) ; le cycle 2 depuis le générateur procédural du cycle 2 (lot 0,
# docs/Generateur-Procedural/cycle-2-cp-ce1-ce2.md) ; le CM1 et le CM2 depuis le lot 8
# (docs/Generateur-Procedural/cycle-3-cm1-cm2.md)
NIVEAUX = ("CP", "CE1", "CE2", "CM1", "CM2", "6e", "5e", "4e", "3e")
CYCLES = {"CP": 2, "CE1": 2, "CE2": 2, "CM1": 3, "CM2": 3, "6e": 3, "5e": 4, "4e": 4, "3e": 4}
# l'école élémentaire, du CP au CM2 : ses matières de 2026 (« sciences et technologie », « histoire-géographie »)
ECOLE = ("CP", "CE1", "CE2", "CM1", "CM2")
_SEGMENTS = "|".join(n.lower() for n in NIVEAUX)
# les matières du référentiel : les maths et le français (E2, étape 0.4) ; les sciences et l'histoire-géographie du
# cycle 2 (lot 2, programmes de 2026 : docs/Generateur-Procedural/lot-2-questionner-le-monde.md) ; l'anglais du cycle 2
# (lot 3, programme de langues vivantes de 2026 : docs/Generateur-Procedural/lot-3-anglais.md) ; l'EMC du cycle 2 (lot 4,
# programme du 29 mai 2024, au CE2 depuis la rentrée 2026 : docs/Generateur-Procedural/lot-4-emc.md) ; les arts plastiques
# du cycle 2 (lot 6, programme du cycle 2 de 2020 : un programme de cycle, les mêmes attendus dans les trois classes ;
# docs/Generateur-Procedural/lot-6-arts-plastiques.md) ; l'éducation musicale du cycle 2 (lot 7, le même programme de
# cycle : docs/Generateur-Procedural/lot-7-education-musicale.md) ; le français du CM1 et du CM2 (lot 9, le
# programme du cycle 3 de 2025, comme en 6e : docs/Generateur-Procedural/lot-9-francais-cm1-cm2.md)
_MATIERES = "maths|francais|sciences-et-technologie|histoire-geo|anglais|emc|arts-plastiques|education-musicale"
ID_THEME = re.compile(rf"^({_MATIERES})\.({_SEGMENTS})\.[a-z0-9]+(?:-[a-z0-9]+)*$")
ID_ATTENDU = re.compile(rf"^({_MATIERES})\.({_SEGMENTS})\.[a-z0-9]+(?:-[a-z0-9]+)*\.\d{{2}}$")
CHAMPS_SOURCE = ("texte", "arrete", "nor", "bo", "url", "en_vigueur", "extrait", "releve")


@dataclass(frozen=True)
class Attendu:
    id: str
    libelle: str
    matiere: str
    niveau: str
    cycle: int
    domaine: str
    theme: str
    theme_id: str
    sous_theme: str | None
    qcm: bool
    source: str  # « BO n° 16 du 17 avril 2025 »

    def en_dict(self) -> dict:
        return asdict(self)


@dataclass(frozen=True)
class Repere:
    matiere: str
    niveau: str
    notion: str
    motif: re.Pattern
    source: str


def sans_accents(texte: str) -> str:
    """Sans accents, en minuscules ; « œ » et « æ » deviennent « oe » et « ae » (« cœur » : « coeur », pas « cur »)."""
    texte = (texte or "").replace("œ", "oe").replace("Œ", "Oe").replace("æ", "ae").replace("Æ", "Ae")
    return unicodedata.normalize("NFKD", texte).encode("ascii", "ignore").decode().lower()


# --- lecture --------------------------------------------------------------------------------------

@cache
def documents() -> tuple[dict, ...]:
    """Les fichiers du référentiel, tels quels (matière, classe, source, thèmes)."""
    return tuple(yaml.safe_load(f.read_text(encoding="utf-8"))
                 for f in sorted(DOSSIER.glob("*.yaml")) if f.name != "reperes.yaml")


@cache
def _index() -> dict[str, Attendu]:
    index = {}
    for doc in documents():
        for theme in doc["themes"]:
            for a in theme["attendus"]:
                index[a["id"]] = Attendu(a["id"], a["libelle"], doc["matiere"], doc["niveau"], doc["cycle"],
                                         theme["domaine"], theme["theme"], theme["id"], a.get("sous_theme"),
                                         bool(a["qcm"]), doc["source"]["bo"])
    return index


def attendu(ident: str | None) -> Attendu | None:
    return _index().get(ident or "")


def theme(ident: str | None) -> dict | None:
    """{id, domaine, theme, matiere, niveau, source, attendus: [Attendu…]} ; None si l'identifiant n'est pas un thème."""
    for doc in documents():
        for t in doc["themes"]:
            if t["id"] == ident:
                return {"id": t["id"], "domaine": t["domaine"], "theme": t["theme"], "matiere": doc["matiere"],
                        "niveau": doc["niveau"], "source": doc["source"]["bo"],
                        "attendus": [_index()[a["id"]] for a in t["attendus"]]}
    return None


def existe(ident: str | None) -> bool:
    """Un attendu ou un thème du référentiel."""
    return attendu(ident) is not None or theme(ident) is not None


def libelle(ident: str) -> str:
    """Le libellé d'un attendu, ou « Tout le thème : … » pour un thème."""
    if a := attendu(ident):
        return a.libelle
    t = theme(ident)
    return f"Tout le thème : {t['theme']}" if t else ident


def notion_de(ident: str, longueur: int = 120) -> str:
    """La notion d'un exercice qui vise `ident` sans notion écrite : le libellé de l'attendu ou le nom du thème, coupé
    à la longueur permise par le schéma."""
    texte = libelle(ident).removeprefix("Tout le thème : ")
    return texte if len(texte) <= longueur else texte[:longueur - 3].rsplit(" ", 1)[0] + "…"


def couvre(cible: str, ident: str) -> bool:
    """`ident` (un attendu ou un thème) relève-t-il de `cible` (un attendu ou un thème) ?"""
    return ident == cible or ident.startswith(cible + ".") or cible.startswith(ident + ".")


def suivant(ident: str) -> str | None:
    """L'attendu qui suit `ident` dans son thème, parmi ceux qui se prêtent à un QCM (« pour aller plus loin », E4)."""
    a = attendu(ident)
    if a is None:
        return None
    du_theme = [x.id for x in lister(a.matiere, a.niveau, qcm=True) if x.theme_id == a.theme_id]
    rang = du_theme.index(ident) if ident in du_theme else -1
    return du_theme[rang + 1] if 0 <= rang < len(du_theme) - 1 else None


def couvert(matiere: str | None, niveau: str | None) -> bool:
    """Le référentiel a-t-il cette matière à cette classe ?"""
    return any(d["matiere"] == matiere and d["niveau"] == niveau for d in documents())


def lister(matiere: str | None = None, niveau: str | None = None, qcm: bool | None = None) -> list[Attendu]:
    return [a for a in _index().values() if (matiere is None or a.matiere == matiere)
            and (niveau is None or a.niveau == niveau) and (qcm is None or a.qcm == qcm)]


def arbre(matiere: str, niveau: str, qcm: bool | None = True) -> dict | None:
    """Pour le formulaire : {source, themes: [{id, domaine, theme, attendus: [{id, libelle, sous_theme}]}]}, sans les
    thèmes vides ; None si la matière n'est pas au référentiel à cette classe."""
    for doc in documents():
        if doc["matiere"] == matiere and doc["niveau"] == niveau:
            themes = []
            for t in doc["themes"]:
                attendus = [{"id": a["id"], "libelle": a["libelle"], "sous_theme": a.get("sous_theme")}
                            for a in t["attendus"] if qcm is None or bool(a["qcm"]) == qcm]
                if attendus:
                    themes.append({"id": t["id"], "domaine": t["domaine"], "theme": t["theme"], "attendus": attendus})
            return {"matiere": matiere, "niveau": niveau, "source": doc["source"], "themes": themes}
    return None


# --- l'attendu le plus proche d'une notion (analyse d'une phrase, E2.3) -----------------------------

MOTS_VIDES = {"les", "des", "une", "aux", "sur", "pour", "par", "avec", "dans", "son", "ses", "qui", "que", "est",
              "exercice", "exercices", "qcm", "question", "questions", "classe", "niveau", "eleves", "notion", "cours",
              "travail", "travailler", "revoir", "reviser", "entrainement", "maths", "mathematiques", "francais",
              "anglais", "english", "sixieme", "cinquieme", "facile", "difficile", "moyen",
              # le nom de la matière : « arts plastiques » est dans le titre d'un thème (« Se repérer dans les domaines liés
              # aux arts plastiques… »), qui ne doit pas l'emporter pour autant (lot 6, étape 6.4)
              "arts", "plastique", "plastiques", "education", "musicale", "musical"}


def _racines(texte: str) -> set[str]:
    """Les mots utiles, réduits à leurs 6 premières lettres : « fractions » et « fraction », « comparer » et
    « comparaison » se rejoignent."""
    texte = re.sub(r"['’]", " ", texte or "")  # « l’accord » : deux mots, pas « laccord »
    return {m[:6] for m in re.findall(r"[a-z]+", sans_accents(texte)) if len(m) >= 3 and m not in MOTS_VIDES}


def _score(cherche: set[str], principal: str, secondaire: str = "") -> float:
    """Part des mots cherchés présents : 1 dans le libellé, 0,5 seulement dans le thème ou le sous-thème."""
    if not cherche:
        return 0.0
    dans_libelle, autour = _racines(principal), _racines(secondaire)
    return sum(1.0 if m in dans_libelle else 0.5 if m in autour else 0.0 for m in cherche) / len(cherche)


SEUIL = 0.6


def proposer(texte: str, matiere: str | None, niveau: str | None) -> tuple[str | None, list[str]]:
    """L'attendu (ou le thème) le plus proche de `texte`, parmi ceux qui se prêtent à un QCM, et les ex aequo.

    Renvoie (identifiant, []) si un seul se détache ; (None, [ex aequo…]) si plusieurs se valent (« les
    pourcentages » : cinq attendus) ; (None, []) si rien n'est assez proche. Un thème l'emporte sur ses propres
    attendus à égalité : « les fractions » vise le thème, « comparer des fractions » un attendu."""
    if not couvert(matiere, niveau):
        return None, []
    cherche = _racines(texte)
    candidats: list[tuple[float, int, str]] = []
    attendus = lister(matiere, niveau, qcm=True)
    for a in attendus:
        candidats.append((_score(cherche, a.libelle, f"{a.theme} {a.sous_theme or ''}"), 0, a.id))
    for theme_id in dict.fromkeys(a.theme_id for a in attendus):
        candidats.append((_score(cherche, theme(theme_id)["theme"]), 1, theme_id))
    candidats.sort(key=lambda c: (-c[0], -c[1]))
    if not candidats or candidats[0][0] < SEUIL:
        return None, []
    meilleur, est_theme, ident = candidats[0]
    egaux = [c[2] for c in candidats if math.isclose(c[0], meilleur) and not (est_theme and couvre(ident, c[2]))]
    if est_theme or len(egaux) == 1:
        return ident, []
    return None, egaux


# --- repères de niveau (E2.6) -----------------------------------------------------------------------

@cache
def reperes() -> tuple[Repere, ...]:
    donnees = yaml.safe_load((DOSSIER / "reperes.yaml").read_text(encoding="utf-8"))
    return tuple(Repere(r["matiere"], r["niveau"], r["notion"], re.compile(r["motif"]), r["source"])
                 for r in donnees["reperes"])


def rang(niveau: str | None) -> int:
    return NIVEAUX.index(niveau) if niveau in NIVEAUX else -1


def cycle(niveau: str | None) -> int | None:
    """2 pour le CP, le CE1 et le CE2 ; 3 pour la 6e ; 4 de la 5e à la 3e ; None pour une classe inconnue."""
    return CYCLES.get(niveau)


def segment(niveau: str) -> str:
    """La classe telle qu'elle s'écrit dans un identifiant : « CE1 » → « ce1 », « 6e » → « 6e »."""
    return niveau.lower()


# les matières de chaque classe (docs/plans/matieres-cp-3e.md), pour la liste « Matière » de la demande (lot A1) : à
# l'école, celles de 2026 (« sciences et technologie », « histoire-géographie ») et l'histoire des arts au CM1 et au CM2 ;
# au collège, les SVT, la physique-chimie et la technologie, comme l'analyse de la phrase (la 6e ne change pas). Sans
# l'EPS, hors du QCM, ni « questionner le monde » (2020), gardé pour les exercices déjà faits.
_DE_L_ECOLE = ("francais", "maths", "sciences-et-technologie", "histoire-geo", "anglais", "emc", "arts-plastiques",
               "education-musicale")
_DU_COLLEGE = ("francais", "maths", "svt", "physique-chimie", "technologie", "histoire-geo", "anglais", "emc",
               "arts-plastiques", "education-musicale", "histoire-des-arts")


def matieres_de(niveau: str) -> tuple[str, ...]:
    """Les matières enseignées dans cette classe, dans l'ordre de la liste ; () pour une classe inconnue."""
    if niveau not in NIVEAUX:
        return ()
    if niveau in ECOLE:
        return _DE_L_ECOLE + (("histoire-des-arts",) if cycle(niveau) == 3 else ())
    return _DU_COLLEGE


# --- contrôle du référentiel ---------------------------------------------------------------------

def verifier() -> list[str]:
    """Les défauts du référentiel (vide : tout va bien) : identifiants mal formés ou en double, libellés vides,
    source incomplète, repère qui cite un attendu inconnu."""
    defauts, vus = [], set()
    for doc in documents():
        nom = f"{doc.get('matiere')}-{doc.get('niveau')}"
        if doc.get("niveau") not in NIVEAUX:
            defauts.append(f"{nom} : classe inconnue")
        manque = [c for c in CHAMPS_SOURCE if not (doc.get("source") or {}).get(c)]
        if manque:
            defauts.append(f"{nom} : source incomplète ({', '.join(manque)})")
        for t in doc.get("themes", []):
            if not ID_THEME.match(t.get("id", "")) or not t["id"].startswith(
                    f"{doc['matiere']}.{segment(str(doc['niveau']))}."):
                defauts.append(f"{nom} : identifiant de thème mal formé : {t.get('id')}")
            if not t.get("attendus"):
                defauts.append(f"{nom} : thème vide : {t.get('id')}")
            for rang_, a in enumerate(t.get("attendus", []), 1):
                ident = a.get("id", "")
                if not ID_ATTENDU.match(ident) or ident != f"{t['id']}.{rang_:02d}":
                    defauts.append(f"{nom} : identifiant d'attendu mal formé ou mal numéroté : {ident}")
                if ident in vus:
                    defauts.append(f"{nom} : identifiant en double : {ident}")
                vus.add(ident)
                if not (a.get("libelle") or "").strip() or not isinstance(a.get("qcm"), bool):
                    defauts.append(f"{nom} : attendu incomplet : {ident}")
    for r in reperes():
        if ID_ATTENDU.match(r.source) and r.source not in vus:
            defauts.append(f"repère « {r.notion} » : attendu inconnu {r.source}")
    return defauts
