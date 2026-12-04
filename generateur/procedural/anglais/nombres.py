"""Les nombres et le temps en anglais (lot 3, étape 3.1 : docs/Generateur-Procedural/lot-3-anglais.md §4). Le
programme de langues vivantes de 2026 : reconnaître des nombres connus, les jours de la semaine, des dates (« Today is
Monday, the third of December »), des horaires ; au CE2, les nombres en écriture littérale, (A1) jusqu'à 100.

Presque tout se calcule : les nombres de 21 à 99 se forment (la dizaine, un trait d'union, l'unité : « forty-two »),
les ordinaux aussi (seul le dernier mot change : « twenty-first »), la date, l'heure ronde. Les mots se lisent dans
deux tables relues par l'enseignant (donnees/anglais/) : les noms des nombres, le calendrier. Les mauvaises réponses
sont les confusions typiques (-teen et -ty : fourteen et forty ; les chiffres inversés : 42 et 24 ; Tuesday et
Thursday ; third et thirteenth), jamais une forme inventée.

Ce qui n'est jamais demandé (§3) : zéro (zero, nought ou oh selon les usages) ; « a hundred » en mauvaise réponse
(« one hundred » et « a hundred » sont justes tous les deux) ; un mot transparent seul (« six », janvier, avril) ;
la date à l'américaine (« December 3rd ») ; « twelve o'clock » (midi ou minuit) ; une heure de l'après-midi en mauvaise
réponse (« eight o'clock », c'est 8 heures ou 20 heures) ; le premier jour de la semaine.

Au CP et au CE1, à l'écoute (étape 3.5) : les nombres (jusqu'à 10, jusqu'à 31) et les jours, entendus, jamais écrits.
"""

import calendar
import random

from generateur.procedural import Precision, Retirer, Squelette, distracteurs, tables
from generateur.procedural.anglais import A_L_ECOUTE, A_L_ECRIT, CYCLE_2

NOM, TITRE, NOTION, NIVEAU = ("nombres", "Les nombres et le temps en anglais", "les nombres et le temps en anglais",
                              "CE2")
MATIERE, NIVEAUX = "anglais", CYCLE_2  # NIVEAU : la classe par défaut ; NIVEAUX : celles où il s'applique
MOTS_CLES = ("nombre", "chiffre", "compter", "number", "jours de la semaine", "jour de la semaine", "les jours", "days",
             "mois", "month", "date", "l'heure", "quelle heure", "heures", "o'clock", "what time")
TABLES = ("nombres", "calendrier")
# les notions précises, de la plus précise à la plus générale ; « les nombres jusqu'à 20 », « de 1 à 20 » : la limite
# demandée ; une autre plage (« de 20 à 50 ») : le générateur ne sait pas faire
PRECISIONS = tuple(
    Precision(rf"\b(?:jusqu'?a|de (?:0|1|zero|un) a|from (?:0|1|one) to|up to|entre (?:0|1) et) {n}\b",
              f"les nombres jusqu'à {n}", ("nombre",), (("maximum", (str(n),)),)) for n in range(10, 101)
) + (
    Precision(r"\b(?:de|entre) \d+ (?:a|et) \d+\b", "les nombres", ("nombre",), (("maximum", ("inconnu",)),)),
    Precision(r"\bheures?\b|o'clock|what time|\btime\b", "l'heure", ("heure",)),
    Precision(r"\bdates?\b", "la date", ("date",)),
    Precision(r"jours? de la semaine|\bjours\b|\bdays?\b", "les jours de la semaine", ("jour",)),
    Precision(r"\bmois\b|\bmonths?\b", "les mois", ("mois",)),
    Precision(r"nombres?\b(?! et le temps)|chiffres?|compter|numbers?", "les nombres", ("nombre",)),
)

# jusqu'où vont les nombres, par classe : au CP, les chiffres (« 1, 2, buckle my shoe ») ; au CE1, (A1) jusqu'à 31
# environ ; au CE2, (A1) jusqu'à 100 environ. Le CP et le CE1 : à l'écoute
MAXIMUM = {"CP": 10, "CE1": 31, "CE2": 100}
# les confusions entre deux mots du calendrier, la plus plausible d'abord
PIEGES = {"Tuesday": "Thursday", "Thursday": "Tuesday", "Saturday": "Sunday", "Sunday": "Saturday",
          "June": "July", "July": "June", "March": "May", "May": "March"}
ANNEE = 2027  # une année qui n'est pas bissextile : jamais le 29 février


def _table(nom: str) -> tables.Table:
    return tables.charger(MATIERE, nom)


def _nombres() -> dict[int, dict]:
    return {l["nombre"]: l for l in _table("nombres").lignes}


def en_lettres(n: int) -> str:
    """1 → « one » ; 42 → « forty-two » ; 100 → « one hundred ». De 21 à 99, hors des dizaines : la dizaine, un trait
    d'union, l'unité (la règle des deux sources de la table)."""
    lignes = _nombres()
    if n in lignes:
        return lignes[n]["cardinal"]
    if 21 <= n <= 99:
        return f"{lignes[n - n % 10]['cardinal']}-{lignes[n % 10]['cardinal']}"
    raise ValueError(f"{n} : hors des nombres de 1 à 100")


def ordinal(n: int) -> str:
    """3 → « third » ; 23 → « twenty-third » : seul le dernier mot devient ordinal."""
    lignes = _nombres()
    if n in lignes:
        return lignes[n]["ordinal"]
    if 21 <= n <= 99:
        return f"{lignes[n - n % 10]['cardinal']}-{lignes[n % 10]['ordinal']}"
    raise ValueError(f"{n} : hors des nombres de 1 à 100")


def transparent(n: int) -> bool:
    """« six » s'écrit comme en français : jamais demandé seul."""
    ligne = _nombres().get(n)
    return bool(ligne) and ligne["transparent"] == "oui"


def recoupe(a: str, b: str) -> bool:
    """« forty » et « forty-one » : l'un est un morceau de l'autre (N3 le signalerait)."""
    return a != b and (a in b.split("-") or b in a.split("-"))


def _confusions(n: int) -> list[int]:
    """Les erreurs typiques sur un nombre, de la plus plausible à la moins plausible : -teen et -ty (14 et 40), les
    chiffres inversés (42 et 24), twelve et twenty, le voisin, la dizaine voisine."""
    d, u = divmod(n, 10)
    if 13 <= n <= 19:
        return [u * 10, n - 1, n + 1, u * 10 + 1, u]
    if n == 20:
        return [12, 30, 10, 19, 21]
    if 30 <= n <= 90 and u == 0:
        return [d + 10, n - 10, n + 10, n + 1, d]
    if 21 <= n <= 99:
        return [u * 10 + d if u else 0, n - 1, n + 1, n + 10, n - 10, n + 2]
    if n == 100:
        return [10, 90, 99, 1]
    if n == 12:
        return [20, 11, 13, 2]
    if n == 11:
        return [12, 10, 1, 21]
    # de 1 à 10 : le -teen et la dizaine du même chiffre (4 : 14 et 40)
    return [n + 10 if n >= 3 else 0, n * 10 if n >= 2 else 0, n - 1, n + 1, n + 2, n + 11]


def _explication_nombre(n: int) -> str:
    mot, (d, u) = en_lettres(n), divmod(n, 10)
    texte = f"« {mot} », c'est {n}."
    if 13 <= n <= 19:
        texte += (f" De 13 à 19, les nombres finissent par -teen ; les dizaines finissent par -ty : "
                  f"« {en_lettres(u * 10)} », c'est {u * 10}.")
    elif 30 <= n <= 90 and u == 0:
        texte += (f" Les dizaines finissent par -ty ; de 13 à 19, les nombres finissent par -teen : "
                  f"« {en_lettres(d + 10)} », c'est {d + 10}.")
    elif 21 <= n <= 99:
        texte += (f" On dit la dizaine, « {en_lettres(n - u)} » ({n - u}), puis l'unité, « {en_lettres(u)} » ({u}), "
                  "avec un trait d'union.")
    elif n == 20:
        texte += " Attention : « twelve », c'est 12."
    elif 3 <= n <= 9:
        texte += f" Attention : « {en_lettres(n + 10)} », c'est {n + 10} ; « {en_lettres(n * 10)} », c'est {n * 10}."
    return texte


# --- les genres --------------------------------------------------------------------------------------------

def nombre(rng: random.Random, niveau: str = NIVEAU, criteres: dict | None = None) -> Squelette:
    """« Quel nombre s'écrit « fourteen » en anglais ? » → 14 ; « Comment écrit-on 40 en anglais ? » → forty. Au CE2,
    une fois sur deux un nombre jusqu'à 20 (les -teen), une fois sur deux de 21 à 100. Au CP et au CE1, à l'écoute :
    « Écoute. Quel nombre entends-tu ? » → 4. `criteres` : la limite demandée (« jusqu'à 20 ») ; au-delà de celle de la
    classe, aucune question."""
    maximum = MAXIMUM[niveau]
    if demande := (criteres or {}).get("maximum"):
        if not demande[0].isdigit() or int(demande[0]) > maximum:
            raise Retirer(f"les nombres demandés ({demande[0]}) ne sont pas ceux du {niveau}")
        maximum = int(demande[0])
    if maximum > 20 and rng.random() < 0.5:
        possibles = range(21, maximum + 1)
    else:
        possibles = range(1, min(maximum, 20) + 1)
    n = rng.choice([x for x in possibles if not transparent(x)])
    autres = [x for x in dict.fromkeys(_confusions(n)) if 1 <= x <= maximum and x != n]
    autres += [x for x in rng.sample(range(1, maximum + 1), maximum) if x not in autres and x != n]
    mot = en_lettres(n)
    if niveau in A_L_ECOUTE:
        return Squelette(genre=f"{NOM}.nombre", enonce="Écoute. Quel nombre entends-tu ?", ecoute=mot, reponse=str(n),
                         distracteurs=distracteurs(str(n), [str(x) for x in autres]),
                         explication=f"Le nombre que tu as entendu, c'est {n}.", cle=("nombre", "entendre", n),
                         sujet=("nombre", n))
    if rng.random() < 0.5:
        enonce, reponse = f"Quel nombre s'écrit « {mot} » en anglais ?", str(n)
        faux = distracteurs(reponse, [str(x) for x in autres])
        sens = "lire"
    else:
        enonce, reponse = f"Comment écrit-on {n} en anglais ?", mot
        faux = distracteurs(reponse, [en_lettres(x) for x in autres if not recoupe(mot, en_lettres(x))])
        sens = "ecrire"
    return Squelette(genre=f"{NOM}.nombre", enonce=enonce, reponse=reponse, distracteurs=faux,
                     explication=_explication_nombre(n), cle=("nombre", sens, n), sujet=("nombre", n),
                     propositions_en_anglais=sens == "ecrire")


def _mot_du_calendrier(rng: random.Random, suite: str, niveau: str) -> Squelette:
    """« Que veut dire « Tuesday » ? » → mardi ; « Comment dit-on mardi en anglais ? » → Tuesday ; au CP et au CE1 :
    « Écoute. Quel jour entends-tu ? » → mardi. Jamais un mois transparent (janvier, septembre…) : il se devine sans
    savoir l'anglais."""
    toutes = list(_table("calendrier").filtrer(suite=suite))
    ligne = rng.choice([l for l in toutes if l["transparent"] == "non"])
    piege = next((l for l in toutes if l["anglais"] == PIEGES.get(ligne["anglais"])), None)
    autres = [l for l in toutes if l is not ligne and l is not piege]
    rng.shuffle(autres)
    autres.sort(key=lambda l: l["transparent"] == "oui")  # les mots transparents en dernier : trop faciles à écarter
    candidats = ([piege] if piege else []) + autres
    en, fr = ligne["anglais"], ligne["francais"]
    if niveau in A_L_ECOUTE:
        return Squelette(genre=f"{NOM}.{suite}", enonce="Écoute. Quel jour entends-tu ?", ecoute=en, reponse=fr,
                         distracteurs=distracteurs(fr, [l["francais"] for l in candidats]),
                         explication=f"Le jour que tu as entendu, c'est {fr}.", cle=(suite, "entendre", ligne["rang"]),
                         sujet=(suite, ligne["rang"]))
    if rng.random() < 0.5:
        enonce, reponse, faux = f"Que veut dire « {en} » ?", fr, distracteurs(fr, [l["francais"] for l in candidats])
        sens = "comprendre"
    else:
        enonce, reponse, faux = (f"Comment dit-on {fr} en anglais ?", en,
                                 distracteurs(en, [l["anglais"] for l in candidats]))
        sens = "dire"
    explication = f"« {en} » veut dire {fr}."
    if piege:
        explication += f" Attention : « {piege['anglais']} », c'est {piege['francais']}."
    explication += f" En anglais, les {'jours' if suite == 'jour' else 'mois'} prennent une majuscule."
    return Squelette(genre=f"{NOM}.{suite}", enonce=enonce, reponse=reponse, distracteurs=faux,
                     explication=explication, cle=(suite, sens, ligne["rang"]), sujet=(suite, ligne["rang"]),
                     propositions_en_anglais=sens == "dire")


def jour(rng: random.Random, niveau: str = NIVEAU) -> Squelette:
    """Les jours de la semaine, dans les deux sens. Jamais « le premier jour de la semaine »."""
    return _mot_du_calendrier(rng, "jour", niveau)


def mois(rng: random.Random, niveau: str = NIVEAU) -> Squelette:
    """Les mois qui ne se devinent pas (février, juin, juillet, août), dans les deux sens."""
    return _mot_du_calendrier(rng, "mois", niveau)


def _le(d: int) -> str:
    """« le 1er », « le 3 »."""
    return "le 1er" if d == 1 else f"le {d}"


def date(rng: random.Random, niveau: str = NIVEAU) -> Squelette:
    """« Que veut dire « the third of December » ? » → le 3 décembre ; les mauvaises réponses changent le jour (third
    et thirteenth, thirtieth, twenty-third). Toujours un jour qui existe dans le mois (une année non bissextile).
    Seulement dans ce sens : la date à l'américaine (« December 3rd ») n'est jamais opposée à la date britannique."""
    m = rng.choice(list(_table("calendrier").filtrer(suite="mois")))
    longueur = calendar.monthrange(ANNEE, m["rang"])[1]
    d = rng.choice([x for x in range(1, longueur + 1) if not transparent(x)])
    autres = [x for x in dict.fromkeys((d + 10, d - 10, d * 10, d + 20, d - 20, d + 1, d - 1, d + 2, d - 2))
              if 1 <= x <= longueur and x != d]
    en, fr = m["anglais"], m["francais"]
    reponse = f"{_le(d)} {fr}"
    faux = distracteurs(reponse, [f"{_le(x)} {fr}" for x in autres])
    premier_faux = int(faux[0].split()[1].removesuffix("er"))
    explication = (f"« {ordinal(d)} », c'est le {d if d > 1 else '1er'} ; « {en} », c'est {fr} : "
                   f"« the {ordinal(d)} of {en} » veut dire {reponse}. Attention : « {ordinal(premier_faux)} », "
                   f"c'est le {premier_faux if premier_faux > 1 else '1er'}.")
    return Squelette(genre=f"{NOM}.date", enonce=f"Que veut dire « the {ordinal(d)} of {en} » ?", reponse=reponse,
                     distracteurs=faux, explication=explication, cle=("date", m["rang"], d), sujet=("date", d))


def _il_est(h: int) -> str:
    return "Il est une heure." if h == 1 else f"Il est {h} heures."


def heure(rng: random.Random, niveau: str = NIVEAU) -> Squelette:
    """« Que veut dire « It's eight o'clock » ? » → Il est 8 heures ; « Il est 8 heures. Comment le dit-on en
    anglais ? » → It's eight o'clock. De 1 à 11 heures (sans « six », transparent) : jamais twelve o'clock (midi ou
    minuit), jamais une heure de l'après-midi en mauvaise réponse (eight o'clock, c'est aussi 20 heures)."""
    h = rng.choice([x for x in range(1, 12) if not transparent(x)])
    autres = [x for x in dict.fromkeys((h + 1, h - 1, h + 2, h - 2, h + 3, h - 3, h + 4)) if 1 <= x <= 11]
    anglais = f"It's {en_lettres(h)} o'clock"
    if rng.random() < 0.5:
        enonce, reponse = f"Que veut dire « {anglais} » ?", _il_est(h)
        faux = distracteurs(reponse, [_il_est(x) for x in autres])
        sens = "comprendre"
    else:
        enonce, reponse = f"{_il_est(h)} Comment le dit-on en anglais ?", f"{anglais}."
        faux = distracteurs(reponse, [f"It's {en_lettres(x)} o'clock." for x in autres])
        sens = "dire"
    explication = (f"« {anglais} » veut dire : {_il_est(h)[0].lower()}{_il_est(h)[1:-1]}. « {en_lettres(h)} », "
                   f"c'est {h} ; « o'clock » se dit pour une heure pile.")
    return Squelette(genre=f"{NOM}.heure", enonce=enonce, reponse=reponse, distracteurs=faux, explication=explication,
                     cle=("heure", sens, h), sujet=("heure", h), propositions_en_anglais=sens == "dire")


GENRES = (nombre, jour, mois, date, heure)
CLASSES_DU_GENRE = {"nombre": CYCLE_2, "jour": CYCLE_2, "mois": A_L_ECRIT, "date": A_L_ECRIT, "heure": A_L_ECRIT}
ATTENDUS = {
    "nombre": {"CP": ("anglais.cp.mots-familiers.01", "anglais.cp.suivre-histoire.02", "anglais.cp.suivre-histoire.04",
                      "anglais.cp.echanger-informations.03"),
               "CE1": ("anglais.ce1.mots-familiers.01", "anglais.ce1.suivre-histoire.02",
                       "anglais.ce1.suivre-histoire.04", "anglais.ce1.echanger-informations.03"),
               "CE2": ("anglais.ce2.mots-familiers.01", "anglais.ce2.suivre-histoire.02",
                       "anglais.ce2.suivre-histoire.04", "anglais.ce2.echanger-informations.03",
                       "anglais.ce2.mots-ecrits.04", "anglais.ce2.mots-ecrits.05", "anglais.ce2.informations-ecrits.06")},
    "jour": {"CP": ("anglais.cp.mots-familiers.01",), "CE1": ("anglais.ce1.mots-familiers.01",),
             "CE2": ("anglais.ce2.mots-familiers.01",)},
    "mois": {"CE2": ("anglais.ce2.mots-familiers.01",)},
    "date": {"CE2": ("anglais.ce2.mots-familiers.01",)},
    "heure": {"CE2": ("anglais.ce2.mots-ecrits.05",)},
}
