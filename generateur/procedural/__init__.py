"""Générateur procédural (étape 1.7) : la réponse pour le programme, la langue pour le modèle.

Pour les notions couvertes, le programme tire la question, connaît la réponse (il la calcule) et fabrique les
distracteurs à partir d'erreurs typiques d'élèves. En maths, le modèle peut réécrire l'énoncé, sous contrôle
(habillage.py). La réponse est juste par construction, au lieu d'être vérifiée après coup. Conception :
docs/etapes/etape-1.7-procedural.md.

Un sous-dossier par matière (`maths/` ; le cycle 2 : docs/Generateur-Procedural/cycle-2-cp-ce1-ce2.md, `francais/`,
`histoire_geo/` pour la matière « histoire-geo », `sciences_et_technologie/`, `anglais/`) : son
`__init__` déclare `MATIERE`, `AUTRES_NOTIONS` (les notions de la matière qu'aucun générateur ne couvre) et
`generateurs()` ; chaque module de générateur, `NOM` (unique, toutes matières), `MATIERE`, `NIVEAU` (la classe par
défaut), `NIVEAUX` (celles où il s'applique), `MOTS_CLES`, `GENRES`, `ATTENDUS`, et `TABLES` s'il lit ses réponses
dans des tables de référence (tables.py) ; `TABLES_PAR_CLASSE` ({classe: (tables…)}), celles qu'une classe lit en plus
(le CM1 et le CM2 : des tables à eux, relues à part ; le CP-CE2 n'attend pas leur relecture). Un genre peut recevoir la classe (`genre(rng, niveau)` : la conjugaison du
CP n'est pas celle du CE2) et ne servir qu'à certaines classes (`CLASSES_DU_GENRE = {nom du genre: (classes…)}`).
Un générateur large (la conjugaison, le vocabulaire) déclare ses notions précises (`PRECISIONS`, `Precision`) : « les
contraires » ne tire que des contraires, « l'imparfait » que l'imparfait (critère de fin du lot 1, 13/11).
Un générateur qui est une façon de faire plutôt qu'une notion (écouter des sons fabriqués : lot 7, étape 7.5) déclare
`SUR_DEMANDE = True` : il n'est choisi que si l'un de ses `MOTS_CLES` est dans la demande, jamais sur un objectif du
programme seul (« le tempo » : le vocabulaire du son, en texte ; « écouter le tempo » : les sons).
Ce paquet-ci est commun : le squelette d'une question, les distracteurs, l'aiguillage, le tirage, l'assemblage.
"""

import inspect
import random
import re
import unicodedata
from collections.abc import Callable
from dataclasses import dataclass, field, replace
from fractions import Fraction

from generateur import programmes
from generateur.moteur.politesse import sans_politesse
from generateur.moteur.validation.n3_pedagogie import cle_de_comparaison, normaliser, valeur


@dataclass(frozen=True)
class Squelette:
    """Une question tirée : juste par construction, prête à être habillée puis assemblée."""
    genre: str                      # « pourcentages.remise »
    enonce: str                     # énoncé-gabarit, reconnu par N4 quand c'est possible
    reponse: str
    distracteurs: tuple[str, ...]   # 3 mauvaises réponses, distinctes en valeur
    explication: str
    cle: tuple                      # deux questions de même clé ne figurent pas dans un même exercice
    # habillage par le modèle : interdit pour le calcul mental (une histoire changerait l'opération) et
    # les conversions ; sinon, motifs que l'énoncé réécrit doit tous contenir, ou ne doit pas contenir
    habillable: bool = False
    obligatoires: tuple[str, ...] = field(default=())
    interdits: tuple[str, ...] = field(default=())
    # les mêmes, pour la seule question finale : « Quel est son nouveau prix ? », pas « le montant de la remise »
    demande: tuple[str, ...] = field(default=())
    demande_interdits: tuple[str, ...] = field(default=())
    # ce dont parle la question (la paire allumer / éteindre, le trio boulot / travail / labeur) : deux questions du
    # même sujet ne viennent dans un exercice que s'il ne reste pas assez d'autres sujets (pas de redondance : l'une
    # donnerait la réponse de l'autre)
    sujet: tuple | None = None
    # ce que dit la bonne réponse, quand il n'y a que quelques possibilités, et toutes celles-ci (« herbivore »,
    # (« carnivore », « herbivore », « omnivore ») ; « Lequel est herbivore ? » → le lapin dit aussi « herbivore ») :
    # tant que c'est possible, chacune est la bonne réponse d'autant de questions, à une près (« un fleuve » 5 fois sur
    # 5, « herbivore » jamais : critère de fin du lot 2)
    equilibre: tuple[str, tuple[str, ...]] | None = None
    # les propositions sont en anglais (« Comment dit-on mardi en anglais ? » → Tuesday, Thursday…) : la voix anglaise
    # les lit (lot 3, étape 3.4) ; dans l'énoncé et l'explication, l'anglais est entre guillemets (moteur/lecture.py)
    propositions_en_anglais: bool = False
    # à l'écoute (l'anglais au CP et au CE1 : lot 3, étape 3.5) : l'anglais entendu, jamais écrit ; l'énoncé dit
    # d'écouter (« Écoute. Que veut dire ce mot ? »), les propositions sont en français
    ecoute: str | None = None
    # une figure dessinée par le programme (lot 5, étape 5.7 : moteur/figures.py) : des nombres et des noms, que la page
    # dessine ; l'énoncé peut être le même d'une question à l'autre (« Quelle heure indique l'horloge ? »)
    figure: dict | None = None
    # trois sons fabriqués par le programme, à écouter puis comparer (lot 7, étape 7.5 : moteur/sons.py) : des nombres
    sons: tuple[dict, ...] | None = None
    # les propositions dans cet ordre, jamais mélangées (« le premier son », « le deuxième son », « le troisième son » :
    # l'ordre où on les entend) ; la place de la bonne réponse varie avec les sons (`equilibre`)
    ordre: tuple[str, ...] | None = None


@dataclass(frozen=True)
class Precision:
    """Une notion plus précise que son générateur : « les contraires » dans le vocabulaire, « l'imparfait » dans la
    conjugaison. `motif` : les mots qui la nomment (texte sans accents) ; `titre` : ajouté au titre de l'exercice ;
    `genres` : les genres qui la travaillent (vide : elle n'en écarte aucun) ; `criteres` : ce que leurs questions
    doivent respecter ((("temps", ("imparfait",)),) : une ligne de la table dont le temps est l'imparfait), donné à
    ces genres (`genre(rng, niveau, criteres)`), à eux seuls (« l'imparfait et l'infinitif » : l'infinitif de
    n'importe quelle forme). `nombres` : le critère que remplissent les nombres que le motif a lus, dans son premier
    groupe (« les tables de 2, 3, 4 et 5 » : table = 2, 3, 4, 5 ; lot 5) ; `titre` les reçoit à la place de « {} »."""
    motif: str
    titre: str
    genres: tuple[str, ...] = ()
    criteres: tuple[tuple[str, tuple[str, ...]], ...] = ()
    nombres: str = ""


class Retirer(Exception):
    """Tirage inutilisable (distracteurs trop peu nombreux, résultat non entier…) : on tire à nouveau."""


class PasAssezDeQuestions(RuntimeError):
    """Le générateur n'a plus de question nouvelle pour cette demande (le circuit électrique : six questions) : en mode
    automatique, l'exercice part au modèle (generation.generer)."""


Genre = Callable[[random.Random], Squelette]


# --- écriture des nombres ------------------------------------------------------------------------

def ecrire(x: Fraction | int) -> str:
    """35 → « 35 » ; 7,5 → « 7,5 » (virgule décimale, à la française)."""
    x = Fraction(x)
    if x.denominator == 1:
        return str(x.numerator)
    texte = f"{float(x):.6f}".rstrip("0").rstrip(".")
    if Fraction(texte) != x:
        raise Retirer(f"{x} n'a pas d'écriture décimale courte")
    return texte.replace(".", ",")


def distracteurs(reponse: str, candidats: list[str], nombre: int = 3,
                 egales_permises: bool = False) -> tuple[str, ...]:
    """Les premiers candidats valables, dans l'ordre (le plus plausible d'abord) : distincts en valeur entre eux
    et de la réponse (sinon N3 rejetterait le QCM), et jamais nuls ni négatifs.

    `egales_permises` : des écritures différentes d'une même valeur sont admises (« 6/9 » pour la forme
    irréductible 2/3 de 12/18 : N3 l'accepte quand l'énoncé demande la forme irréductible)."""
    vus, retenus = {cle_de_comparaison(reponse), normaliser(reponse)}, []
    for candidat in candidats:
        v = valeur(candidat)
        cle = normaliser(candidat) if egales_permises else cle_de_comparaison(candidat)
        if cle in vus or (v is not None and v[1] <= 0):
            continue
        vus.add(cle)
        retenus.append(candidat)
        if len(retenus) == nombre:
            return tuple(retenus)
    raise Retirer("pas assez de distracteurs distincts")


# --- aiguillage ----------------------------------------------------------------------------------

def sans_accents(texte: str) -> str:
    """Sans accents, en minuscules ; « œ » et « æ » deviennent « oe » et « ae » (« cœur » : « coeur », pas « cur »)."""
    texte = (texte or "").replace("œ", "oe").replace("Œ", "Oe").replace("æ", "ae").replace("Æ", "Ae")
    return unicodedata.normalize("NFKD", texte).encode("ascii", "ignore").decode().lower()


def matieres() -> dict:
    """Les matières qui ont des générateurs : {matière : son paquet}. Import local : le paquet reste léger à charger."""
    from generateur.procedural import (anglais, arts_plastiques, education_musicale, emc, francais, histoire_geo, maths,
                                       sciences_et_technologie)
    return {p.MATIERE: p for p in (maths, francais, histoire_geo, sciences_et_technologie, anglais, emc, arts_plastiques,
                                   education_musicale)}


def notions() -> dict:
    """Les générateurs disponibles, toutes matières, par nom."""
    return {m.NOM: m for paquet in matieres().values() for m in paquet.generateurs()}


def candidats(demande: dict) -> dict:
    """Les générateurs de la matière et de la classe demandées (toutes, si la demande ne les dit pas), dont les tables
    de référence sont relues : un générateur dont une table n'a pas été validée n'est jamais proposé."""
    from generateur.procedural import tables  # import local : `python -m generateur.procedural.tables` reste propre
    matiere, niveau = demande.get("matiere"), demande.get("niveau")
    return {nom: m for nom, m in notions().items()
            if (matiere is None or m.MATIERE == matiere) and (niveau is None or niveau in m.NIVEAUX)
            and tables.relues(m.MATIERE, tables_du_module(m, niveau))}


def tables_du_module(module, niveau: str | None = None, toutes: bool = False) -> tuple[str, ...]:
    """Les tables qu'un générateur lit dans cette classe : `TABLES`, et celles de la classe (`TABLES_PAR_CLASSE`) ;
    `toutes` : celles de toutes les classes."""
    par_classe = getattr(module, "TABLES_PAR_CLASSE", {})
    en_plus = [t for c, ts in par_classe.items() if toutes or c == niveau for t in ts]
    return tuple(dict.fromkeys((*getattr(module, "TABLES", ()), *en_plus)))


# --- programmes officiels (évolution E2.5) ----------------------------------------------------------
# Chaque générateur déclare, genre par genre et classe par classe, les attendus du programme qu'il travaille
# (ATTENDUS = {genre: {classe: (identifiants…)}}) : un genre sans attendu (le calcul mental de tables, un
# automatisme ; la « partie d'un tout », vue au cours moyen) n'est rattaché à rien.

def attendus_du_genre(module, genre: str, niveau: str | None) -> tuple[str, ...]:
    return tuple(getattr(module, "ATTENDUS", {}).get(genre, {}).get(niveau, ()))


def genres_pour(module, cible: str, niveau: str | None) -> list[Genre]:
    """Les genres du module qui travaillent l'attendu, ou un attendu du thème, `cible`, à cette classe."""
    return [g for g in module.GENRES
            if any(programmes.couvre(cible, a) for a in attendus_du_genre(module, g.__name__, niveau))]


def texte_de(demande: dict) -> str:
    """La notion et la phrase de l'enseignant (sans son « bonjour » ni son « merci »), sans accents : ce que lisent les
    mots-clés et les notions précises."""
    return sans_accents(f"{demande.get('notion') or ''} {sans_politesse(str(demande.get('demande_enseignant') or ''))}")


def preciser(module, demande: dict) -> list[Precision]:
    """Les notions précises que la demande nomme, de la plus précise à la plus générale (l'ordre de `PRECISIONS`) : ce
    qu'une notion a lu ne compte plus pour les suivantes (« les pluriels en -aux » n'est pas aussi « le pluriel »)."""
    texte, trouvees = texte_de(demande), []
    for precision in getattr(module, "PRECISIONS", ()):
        motif = re.compile(precision.motif)
        if m := motif.search(texte):
            if precision.nombres:  # les nombres lus deviennent le critère, et vont au titre
                valeurs = tuple(dict.fromkeys(re.findall(r"\d+", m.group(1))))
                liste = valeurs[0] if len(valeurs) == 1 else f"{', '.join(valeurs[:-1])} et {valeurs[-1]}"
                titre = precision.titre if len(valeurs) == 1 else precision.titre.replace("la table", "les tables")
                precision = replace(precision, titre=titre.format(liste),
                                    criteres=(*precision.criteres, (precision.nombres, valeurs)))
            trouvees.append(precision)
            texte = motif.sub(" ", texte)
    return trouvees


@dataclass(frozen=True)
class Selection:
    """Ce que le générateur tire pour une demande : les genres, les critères de chacun ({nom du genre : critères}),
    les notions précises nommées."""
    genres: list
    criteres: dict[str, dict]
    titres: list[str]
    # l'objectif deviné écarté : seuls des générateurs que la demande exclut le travaillent (`objectif_ecarte`)
    sans_attendu: bool = False


def _utilisable(genre: Genre, niveau: str | None, criteres: dict) -> bool:
    """Le genre sait-il tirer une question qui respecte les critères (« être et avoir » : pas de terminaison, les
    terminaisons n'étant demandées qu'aux verbes en -er) ?"""
    if "criteres" not in inspect.signature(genre).parameters:
        return False
    rng = random.Random(0)
    for _ in range(50):
        try:
            _appeler(genre, rng, niveau, criteres)
            return True
        except Retirer:
            continue
    return False


def notions_de(matiere: str, niveau: str) -> list[dict]:
    """Ce que les générateurs savent faire dans cette matière à cette classe, pour les listes de la demande (lot A1) :
    pour chacun (ses tables relues), « toutes ses notions », puis chacune de ses notions précises qui a des questions
    dans cette classe ; chaque notion avec les objectifs du programme qu'elle travaille (de quoi filtrer la liste par
    thème et par objectif) ; `tables` : ses réponses sont lues dans des tables relues (sinon, calculées).
    [{generateur, nom, titre, precision, toutes, tables, attendus}]"""
    sortie = []
    for nom, module in candidats({"matiere": matiere, "niveau": niveau}).items():
        de_la_classe = [g for g in module.GENRES if niveau in classes_du_genre(module, g)]
        if not de_la_classe:
            continue

        def travailles(genres) -> list[str]:
            return sorted({a for g in genres for a in attendus_du_genre(module, g.__name__, niveau)})

        avec_tables = bool(getattr(module, "TABLES", ()))
        sortie.append({"generateur": nom, "nom": module.TITRE, "titre": module.TITRE, "precision": "", "toutes": True,
                       "tables": avec_tables, "attendus": travailles(de_la_classe)})
        vus = set()
        for p in getattr(module, "PRECISIONS", ()):
            if "{}" in p.titre or p.titre in vus:  # « la table de {} » : le nombre se lit dans la phrase
                continue
            genres = selection(module, {"notion": p.titre, "generateur": nom, "precisions": [p.titre]}, niveau).genres
            if genres:
                vus.add(p.titre)
                sortie.append({"generateur": nom, "nom": module.TITRE, "titre": p.titre, "precision": p.titre,
                               "toutes": False, "tables": avec_tables, "attendus": travailles(genres)})
    return sortie


def objectif_ecarte(demande: dict) -> bool:
    """L'objectif deviné ne vaut pas pour cette demande : les générateurs qui le travaillent sont tous exclus par ses mots
    (« le sujet et le verbe conjugué » : l'objectif deviné, « accorder sujet et verbe », n'est travaillé que par la
    conjugaison, qui exclut « le sujet et le verbe » ; critère de fin du lot 9). Les mots de l'enseignant l'emportent :
    l'exercice est rattaché aux objectifs que ses questions travaillent, pourvu qu'un autre générateur fasse une notion
    que la demande nomme. Un objectif qu'aucun générateur ne travaille est gardé (« la devise de la République » pour en
    juger : au modèle), comme celui dont l'exclusion veut dire « au modèle » (« le bien commun »)."""
    cible, niveau = demande.get("attendu"), demande.get("niveau")
    if not cible:
        return False
    texte = texte_de(demande)
    exclu = lambda m: any(x in texte for x in getattr(m, "EXCLUS", ()))
    modules = candidats(demande).values()
    qui = [m for m in modules if genres_pour(m, cible, niveau)]
    if not qui or not all(exclu(m) for m in qui):
        return False
    # et un autre générateur, non exclu, fait une notion que la demande nomme dans cette classe : sinon l'exclusion veut
    # dire « au modèle » (« le bien commun » : un jugement, décision 2 du lot 4)
    return any(not exclu(m) and any(set(p.genres) & {g.__name__ for g in m.GENRES if niveau in classes_du_genre(m, g)}
                                    for p in preciser(m, demande)) for m in modules if m not in qui)


def selection(module, demande: dict, niveau: str | None) -> Selection:
    """Les genres de la classe ; ceux de l'attendu du programme, s'il y en a un ; ceux des notions précises nommées
    (« les contraires »), s'il y en a. Vide : le générateur ne sait pas faire cette demande (« la ponctuation » au CP :
    la demande part au modèle)."""
    genres = [g for g in module.GENRES if niveau is None or niveau in classes_du_genre(module, g)]
    precisions = preciser(module, demande)
    # les notions précises choisies dans les listes (lot A1), une ou plusieurs du même générateur : elles-mêmes, sans
    # relire leur titre (« les durées » se lisait « les heures et les durées ») ; [] : toutes ses notions
    if "precisions" in demande and demande.get("generateur") == getattr(module, "NOM", None):
        choisies, precisions = set(demande["precisions"] or ()), []
        for p in getattr(module, "PRECISIONS", ()):  # dans l'ordre du générateur, chaque titre une fois
            if p.titre in choisies and p.titre not in {q.titre for q in precisions}:
                precisions.append(p)
    sans_attendu = objectif_ecarte(demande)
    if (cible := demande.get("attendu")) and not sans_attendu:
        du_programme = genres_pour(module, cible, niveau)
        # un objectif qui écarte une notion nommée tout entière (« les jours de la semaine et les mois » : l'objectif
        # deviné ne parle que des mois) : son thème, s'il les couvre toutes (critère de fin du lot 2). Un objectif qui
        # ne garde qu'une partie d'une notion la restreint, comme avant (« le présent » sans la terminaison)
        classe, gardes = {g.__name__ for g in genres}, {g.__name__ for g in du_programme}
        ecartees = [set(p.genres) & classe for p in precisions if set(p.genres) & classe and not set(p.genres) & gardes]
        if ecartees and (a := programmes.attendu(cible)):
            du_theme = genres_pour(module, a.theme_id, niveau)
            if all(e & {g.__name__ for g in du_theme} for e in ecartees):
                du_programme = du_theme
        genres = [g for g in genres if g in du_programme]
    if noms := {n for p in precisions for n in p.genres}:
        genres = [g for g in genres if g.__name__ in noms]
    criteres: dict[str, dict] = {}
    for g in genres:  # « le présent et le futur » : les deux temps ; « le futur des verbes en -er » : les deux critères
        siens: dict[str, tuple] = {}
        for p in precisions:
            if not p.genres or g.__name__ in p.genres:
                for cle, valeurs in p.criteres:
                    siens[cle] = tuple(dict.fromkeys((*siens.get(cle, ()), *valeurs)))
        if siens:
            criteres[g.__name__] = siens
    genres = [g for g in genres if g.__name__ not in criteres or _utilisable(g, niveau, criteres[g.__name__])]
    # au titre, une notion déjà comprise dans une autre n'est pas répétée (« les pluriels et les féminins
    # particuliers » dans la notion, « les pluriels en -aux » dans la phrase)
    titres = [p.titre for i, p in enumerate(precisions)
              if p.criteres or not p.genres or not any(set(p.genres) <= set(q.genres) for q in precisions[:i])]
    return Selection(genres, {n: c for n, c in criteres.items() if n in {g.__name__ for g in genres}},
                     list(dict.fromkeys(titres)), sans_attendu)


def titre(module, titres: list[str]) -> str:
    """« Le vocabulaire : les contraires », « La conjugaison : le futur, les verbes en -er » ; le titre du générateur
    seul s'il est trop long pour le schéma (80)."""
    if not titres:
        return module.TITRE
    complet = f"{module.TITRE} : {', '.join(titres)}"
    return complet if len(complet) <= 80 else module.TITRE


def aiguiller(demande: dict) -> str | None:
    """Le générateur qui couvre la demande, ou None pour la chaîne habituelle (modèle → N1…N4 → reprise).

    Avec un attendu du programme (E2) : le générateur qui en travaille le plus d'attendus distincts (« Les
    fractions » de 6e : les fractions plutôt que les pourcentages, rangés dans le même thème) ; aucun → le modèle.

    Sans attendu : une seule notion couverte, et aucune autre notion de sa matière citée : « les pourcentages »,
    « l'addition de fractions » → oui ; « fractions et pourcentages », « les nombres décimaux » → non. Un générateur
    peut déclarer des mots qui l'excluent (EXCLUS) : « addition » désigne le calcul mental, sauf s'il s'agit de
    fractions.

    Seuls les générateurs de la matière et de la classe demandées comptent (`candidats`) : « le calcul mental »
    pour des CP n'est pas celui de 6e. Une notion précise que le générateur n'a pas dans cette classe (« la
    ponctuation » au CP) part au modèle (`selection` vide)."""
    modules = candidats(demande)
    if not modules:
        return None
    niveau = demande.get("niveau")
    # le générateur choisi dans les listes (lot A1) : pris tel quel s'il fait cette notion dans cette classe, sans rien
    # deviner ; sinon le modèle (jamais un autre générateur à sa place)
    if choisi := demande.get("generateur"):
        return choisi if choisi in modules and selection(modules[choisi], demande, niveau).genres else None
    if cible := demande.get("attendu"):
        # les mots qui excluent un générateur valent aussi ici (« les conversions de longueurs » : l'objectif deviné est
        # le thème entier des grandeurs, mais pas l'estimation ; critère de fin du lot 5)
        texte = texte_de(demande)
        modules = {nom: m for nom, m in modules.items() if not any(x in texte for x in getattr(m, "EXCLUS", ()))
                   and (not getattr(m, "SUR_DEMANDE", False) or any(x in texte for x in m.MOTS_CLES))}
        if not modules:
            return None
        scores = []
        # un seul générateur dont les mots-clés sont dans la demande, et qui travaille l'objectif : lui (« le sujet du
        # verbe » : l'objectif deviné est le thème entier, que travaillent aussi la phrase et les accords ; lot 9, 9.7)
        nommes = [nom for nom, m in modules.items() if any(x in texte for x in m.MOTS_CLES)]
        if len(nommes) == 1 and selection(modules[nommes[0]], demande, niveau).genres:
            return nommes[0]
        for nom, module in modules.items():
            genres = selection(module, demande, niveau).genres
            distincts = {a for g in genres for a in attendus_du_genre(module, g.__name__, niveau)}
            scores.append((len(distincts), len(genres), nom))
        meilleur = max(scores)
        return meilleur[2] if meilleur[1] else None
    texte = texte_de(demande)
    for paquet in matieres().values():  # « histoire-géographie » nomme la matière, pas l'histoire
        if nom_de_la_matiere := getattr(paquet, "NOM_DE_LA_MATIERE", None):
            texte = nom_de_la_matiere.sub(" ", texte)
    couvertes = [nom for nom, module in modules.items()
                 if any(m in texte for m in module.MOTS_CLES) and not any(x in texte for x in getattr(module, "EXCLUS", ()))]
    if len(couvertes) != 1:
        return None
    module = modules[couvertes[0]]
    # une notion que le générateur couvre lui-même n'en fait pas une autre (« la géométrie », « la symétrie » : celle du
    # cycle 2, lot 5) ; « le volume d'un cube » reste une autre notion
    reste = texte
    # les plus longs d'abord : « accord » ne doit pas couper « accord du participe » (lot 9, étape 9.5)
    for mot in sorted(module.MOTS_CLES, key=len, reverse=True):
        reste = reste.replace(mot, " ")
    if matieres()[module.MATIERE].AUTRES_NOTIONS.search(reste):
        return None
    return couvertes[0] if selection(module, demande, niveau).genres else None


# --- tirage et assemblage ------------------------------------------------------------------------

ESSAIS_MAX = 200


def _appeler(genre: Genre, rng: random.Random, niveau: str | None, criteres: dict | None = None) -> Squelette:
    """Le genre, avec la classe s'il la demande (`genre(rng, niveau)`) ; les genres des maths ne la demandent pas. Les
    critères d'une notion précise, s'il y en a (`genre(rng, niveau, criteres)`)."""
    parametres = inspect.signature(genre).parameters
    options = {}
    if niveau is not None and "niveau" in parametres:
        options["niveau"] = niveau
    if criteres and "criteres" in parametres:
        options["criteres"] = criteres
    return genre(rng, **options)


def classes_du_genre(module, genre: Genre) -> tuple[str, ...]:
    """Les classes où le genre sert (toutes celles du module, s'il ne dit rien)."""
    return tuple(getattr(module, "CLASSES_DU_GENRE", {}).get(genre.__name__, module.NIVEAUX))


def tirer_une(genre: Genre, rng: random.Random, deja: set, niveau: str | None = None,
              criteres: dict | None = None) -> Squelette:
    """Une question du genre, différente de celles déjà tirées ; tant que c'est possible (la moitié des essais :
    ensuite, une question nouvelle vaut mieux que pas de question), d'un autre sujet, et d'une bonne réponse qui ne
    devient pas celle de plus de la moitié des questions, ni ne dit ce que d'autres ont dit plus souvent
    (`Squelette.equilibre`)."""
    secours = None
    for essai in range(ESSAIS_MAX):
        try:
            squelette = _appeler(genre, rng, niveau, criteres)
        except Retirer:
            continue
        if squelette.cle in deja:
            continue
        deja_vu = squelette.sujet is not None and ("sujet", squelette.sujet) in deja
        if (deja_vu or _trop_souvent(squelette, deja)) and essai < ESSAIS_MAX // 2:
            secours = secours or squelette
            continue
        return _retenir(squelette, deja)
    if secours is not None:
        return _retenir(secours, deja)
    raise PasAssezDeQuestions("le générateur ne trouve plus de question nouvelle : demander moins de questions")


def _deja_dits(deja: set, sorte: str) -> list[str]:
    """Les bonnes réponses (`sorte` : « bonne reponse ») ou ce qu'elles disent (« equilibre ») des questions déjà
    tirées, une par question."""
    return [x[1] for x in deja if isinstance(x, tuple) and len(x) == 3 and x[0] == sorte]


def _trop_souvent(squelette: Squelette, deja: set) -> bool:
    """Avec cette question, la bonne réponse serait celle de plus de la moitié des questions (arrondie au-dessus : au
    plus 1 sur 2, 2 sur 3, 2 sur 4, 3 sur 5) ; ou elle dirait ce que d'autres ont dit plus souvent (`equilibre`)."""
    reponses = _deja_dits(deja, "bonne reponse")
    if reponses.count(squelette.reponse) + 1 > (len(reponses) + 2) // 2:
        return True
    if squelette.equilibre is None:
        return False
    dit, possibles = squelette.equilibre
    dits = _deja_dits(deja, "equilibre")
    return dits.count(dit) > min(dits.count(p) for p in possibles)


def _retenir(squelette: Squelette, deja: set) -> Squelette:
    deja.add(squelette.cle)
    if squelette.sujet is not None:
        deja.add(("sujet", squelette.sujet))
    deja.add(("bonne reponse", squelette.reponse, len(_deja_dits(deja, "bonne reponse"))))
    if squelette.equilibre is not None:
        deja.add(("equilibre", squelette.equilibre[0], len(_deja_dits(deja, "equilibre"))))
    return squelette


def tirer(notion: str, nombre: int, rng: random.Random, genres: list[Genre] | None = None,
          niveau: str | None = None, criteres: dict[str, dict] | None = None) -> list[Squelette]:
    """`nombre` questions de la notion, de genres variés : chaque genre une fois, dans un ordre tiré au sort,
    avant qu'un genre revienne ; un genre qui n'a plus de question nouvelle laisse sa place aux autres (les symboles de
    la République au CP : 2 questions sur l'hymne, 11 sur le drapeau ; lot 4). `genres` : seulement ceux-là (`selection`). `niveau` : la classe, donnée aux genres qui
    la demandent ; seuls servent les genres de cette classe. `criteres` : ceux des notions précises, genre par genre
    (`selection`)."""
    module = notions()[notion]
    genres = [g for g in (genres or module.GENRES) if niveau is None or niveau in classes_du_genre(module, g)]
    if not genres:
        raise RuntimeError(f"aucune question de « {module.NOTION} » pour la classe {niveau}")
    ordre: list[Genre] = []
    while len(ordre) < nombre:
        ordre += rng.sample(genres, len(genres))
    deja: set = set()
    squelettes: list[Squelette] = []
    epuises: set = set()
    for g in ordre[:nombre]:
        for essai in [g] + [x for x in dict.fromkeys(ordre) if x is not g]:
            if essai in epuises:
                continue
            try:
                squelettes.append(tirer_une(essai, rng, deja, niveau, (criteres or {}).get(essai.__name__)))
                break
            except PasAssezDeQuestions as e:
                epuises.add(essai)
                erreur = e
        else:
            raise PasAssezDeQuestions(f"{erreur} ({len(squelettes)} trouvées sur {nombre})") from None
    return squelettes


def empreintes_des_tables(module, niveau: str | None = None) -> dict[str, str]:
    """{« francais/conjugaisons » : empreinte} : de quelle version des tables l'exercice est tiré."""
    from generateur.procedural import tables
    return {f"{module.MATIERE}/{nom}": tables.charger(module.MATIERE, nom).empreinte
            for nom in tables_du_module(module, niveau)}


def question(squelette: Squelette, enonce: str, rng: random.Random) -> dict:
    """La question QCM : les propositions mélangées (sauf un `ordre` imposé), la position de la bonne réponse retenue."""
    propositions = [squelette.reponse, *squelette.distracteurs]
    if squelette.ordre:
        propositions.sort(key=squelette.ordre.index)
    else:
        rng.shuffle(propositions)
    return {"enonce": enonce, **({"ecoute": squelette.ecoute} if squelette.ecoute else {}),
            **({"figure": squelette.figure} if squelette.figure else {}),
            **({"sons": [dict(s) for s in squelette.sons]} if squelette.sons else {}),
            "propositions": propositions, "index_correct": propositions.index(squelette.reponse),
            "explication": squelette.explication}


def assembler(notion: str, niveau: str, squelettes: list[Squelette], enonces: list[str],
              rng: random.Random, titres: list[str] | None = None) -> dict:
    module = notions()[notion]
    questions = [question(s, e, rng) for s, e in zip(squelettes, enonces)]
    varier_les_positions(questions, squelettes)
    return {"type": "qcm", "titre": titre(module, titres or []), "matiere": module.MATIERE, "niveau": niveau, "notion": module.NOTION,
            "questions": questions}


def varier_les_positions(questions: list[dict], squelettes: list[Squelette]) -> None:
    """La bonne réponse toujours à la même place (N3 : « le signe d'un exercice peu travaillé ») : un hasard du mélange
    (4 tirages sur 1 000 pour 5 questions ; critère de fin du lot 9). La dernière question au mélange libre voit sa bonne
    réponse avancer d'une place, sans nouveau tirage : les autres exercices d'une graine ne changent pas."""
    if len(questions) < 3 or len({q["index_correct"] for q in questions}) > 1:
        return
    for q, s in zip(reversed(questions), reversed(squelettes)):
        if not s.ordre and len(q["propositions"]) > 1:
            i = q["index_correct"]
            j = (i + 1) % len(q["propositions"])
            q["propositions"][i], q["propositions"][j] = q["propositions"][j], q["propositions"][i]
            q["index_correct"] = j
            return
