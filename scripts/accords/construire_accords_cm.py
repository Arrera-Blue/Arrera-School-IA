"""Les tables des accords du CM1 et du CM2 (lot 9, étape 9.5 : docs/Generateur-Procedural/lot-9-francais-cm1-cm2.md),
à part des tables du cycle 2 (qui ne changent pas et restent relues) :

- `francais/determinants` (CM1, « Retenir et restituer les variations des déterminants : articles, déterminants
  possessifs et démonstratifs ») : chaque déterminant selon le genre et le nombre du nom, et s'il commence par une voyelle
  (« cet arbre », « mon école ») ;
- `francais/adjectifs_cm` (CM1, « les formes irrégulières sont introduites et stabilisées au cours du cycle ») : des
  adjectifs aux quatre formes toutes différentes (actif, active, actifs, actives) ; jamais beau, nouveau, vieux (bel,
  nouvel, vieil devant une voyelle) ;
- `francais/participes` : les quatre formes du participe passé des verbes du programme ; avec être, ceux qui se
  conjuguent avec lui (décision 3 : le sujet dit toujours son genre et son nombre) ;
- `francais/participes_avoir` (CM2, « Accorder le participe passé avec le COD pour les verbes étudiés et conjugués avec
  l'auxiliaire avoir », décision 4) : des phrases sûres, écrites une à une, le COD avant le verbe (« Les tartes que nous
  avons faites ») ou après (« Nous avons fait des tartes ») ; aucun prénom (il pourrait être celui d'un élève), comme au
  cycle 2.

Usage : python -I construire_accords_cm.py <dossier generateur/procedural/donnees>
Puis : verifier_accords_cm.py (les participes comparés à Verbiste ; les adjectifs et les déterminants à Lexique 3.83)."""
import sys
from pathlib import Path

import yaml

# --- les déterminants ------------------------------------------------------------------------------
# (sorte, personne) : {(genre, nombre, voyelle) : forme} ; la voyelle : le nom commence par une voyelle ou un h muet
# (la table des noms le dit : son article défini est « l' »)
def _det(m, m_voy, f, f_voy, p):
    return {("m", "s", "non"): m, ("m", "s", "oui"): m_voy, ("f", "s", "non"): f, ("f", "s", "oui"): f_voy,
            ("m", "p", "non"): p, ("m", "p", "oui"): p, ("f", "p", "non"): p, ("f", "p", "oui"): p}


DETERMINANTS = {
    ("article_defini", "aucune"): _det("le", "l'", "la", "l'", "les"),
    ("article_indefini", "aucune"): _det("un", "un", "une", "une", "des"),
    ("demonstratif", "aucune"): _det("ce", "cet", "cette", "cette", "ces"),
    ("possessif", "moi"): _det("mon", "mon", "ma", "mon", "mes"),
    ("possessif", "toi"): _det("ton", "ton", "ta", "ton", "tes"),
    ("possessif", "lui"): _det("son", "son", "sa", "son", "ses"),
    ("possessif", "nous"): _det("notre", "notre", "notre", "notre", "nos"),
    ("possessif", "vous"): _det("votre", "votre", "votre", "votre", "vos"),
    ("possessif", "eux"): _det("leur", "leur", "leur", "leur", "leurs"),
}

# --- les adjectifs (ms, fs, mp, fp, place, pour) ---------------------------------------------------------------
ADJECTIFS = [
    ("actif", "active", "actifs", "actives", "apres", "personne animal"),
    ("sportif", "sportive", "sportifs", "sportives", "apres", "personne"),
    ("fier", "fière", "fiers", "fières", "apres", "personne animal"),
    ("inquiet", "inquiète", "inquiets", "inquiètes", "apres", "personne animal"),
    ("muet", "muette", "muets", "muettes", "apres", "personne animal"),
    ("cruel", "cruelle", "cruels", "cruelles", "apres", "personne animal"),
    ("léger", "légère", "légers", "légères", "apres", "objet aliment"),
    ("neuf", "neuve", "neufs", "neuves", "apres", "objet"),
    ("sec", "sèche", "secs", "sèches", "apres", "objet nature aliment"),
    ("naturel", "naturelle", "naturels", "naturelles", "apres", "aliment nature"),
    ("public", "publique", "publics", "publiques", "apres", "lieu"),
    ("ancien", "ancienne", "anciens", "anciennes", "apres", "objet lieu"),
    ("premier", "première", "premiers", "premières", "avant", "tout"),
    ("dernier", "dernière", "derniers", "dernières", "avant", "tout"),
    ("bon", "bonne", "bons", "bonnes", "avant", "aliment"),
]

# --- les participes passés (ms, fs, mp, fp), leur auxiliaire ------------------------------------------------
PARTICIPES = {
    # avec être (le CM1 ; au CM2, le plus-que-parfait aussi)
    "aller": ("allé", "allée", "allés", "allées", "être"), "venir": ("venu", "venue", "venus", "venues", "être"),
    "arriver": ("arrivé", "arrivée", "arrivés", "arrivées", "être"), "partir": ("parti", "partie", "partis", "parties", "être"),
    "tomber": ("tombé", "tombée", "tombés", "tombées", "être"), "rester": ("resté", "restée", "restés", "restées", "être"),
    "entrer": ("entré", "entrée", "entrés", "entrées", "être"), "sortir": ("sorti", "sortie", "sortis", "sorties", "être"),
    "monter": ("monté", "montée", "montés", "montées", "être"),
    "descendre": ("descendu", "descendue", "descendus", "descendues", "être"),
    "revenir": ("revenu", "revenue", "revenus", "revenues", "être"),
    # avec avoir (le CM2 : l'accord avec le COD placé avant)
    "faire": ("fait", "faite", "faits", "faites", "avoir"), "prendre": ("pris", "prise", "pris", "prises", "avoir"),
    "voir": ("vu", "vue", "vus", "vues", "avoir"), "manger": ("mangé", "mangée", "mangés", "mangées", "avoir"),
    "chanter": ("chanté", "chantée", "chantés", "chantées", "avoir"),
    "écouter": ("écouté", "écoutée", "écoutés", "écoutées", "avoir"),
    "choisir": ("choisi", "choisie", "choisis", "choisies", "avoir"),
    "acheter": ("acheté", "achetée", "achetés", "achetées", "avoir"),
    "appeler": ("appelé", "appelée", "appelés", "appelées", "avoir"),
    "finir": ("fini", "finie", "finis", "finies", "avoir"), "remplir": ("rempli", "remplie", "remplis", "remplies", "avoir"),
}

# --- les phrases au participe passé avec avoir (CM2) ----------------------------------------------------------
# (phrase avec « … », infinitif, le COD tel qu'il est dans la phrase, sa place, le genre et le nombre de ce qu'il désigne)
PHRASES_AVOIR = [
    ("Les tartes que nous avons … sont délicieuses.", "faire", "que (les tartes)", "avant", "f", "p"),
    ("La photo que tu as … est très belle.", "prendre", "que (la photo)", "avant", "f", "s"),
    ("Les films que nous avons … étaient drôles.", "voir", "que (les films)", "avant", "m", "p"),
    ("La chanson que la chorale a … était joyeuse.", "chanter", "que (la chanson)", "avant", "f", "s"),
    ("Les pommes que mon frère a … étaient sucrées.", "manger", "que (les pommes)", "avant", "f", "p"),
    ("Les histoires que nous avons … étaient longues.", "écouter", "que (les histoires)", "avant", "f", "p"),
    ("La robe que maman a … est bleue.", "choisir", "que (la robe)", "avant", "f", "s"),
    ("Les cadeaux que mes parents ont … sont dans le salon.", "acheter", "que (les cadeaux)", "avant", "m", "p"),
    ("Ces exercices, je les ai … hier.", "finir", "les (ces exercices)", "avant", "m", "p"),
    ("Cette maison, nous l'avons … de loin.", "voir", "l' (cette maison)", "avant", "f", "s"),
    ("Les verres que tu as … sont pleins.", "remplir", "que (les verres)", "avant", "m", "p"),
    ("Tes amies, je les ai … ce matin.", "appeler", "les (tes amies)", "avant", "f", "p"),
    ("Nous avons … des tartes aux pommes.", "faire", "des tartes aux pommes", "apres", "f", "p"),
    ("Tu as … une belle photo.", "prendre", "une belle photo", "apres", "f", "s"),
    ("La chorale a … une chanson joyeuse.", "chanter", "une chanson joyeuse", "apres", "f", "s"),
    ("Mon frère a … trois pommes.", "manger", "trois pommes", "apres", "f", "p"),
    ("Maman a … une robe bleue.", "choisir", "une robe bleue", "apres", "f", "s"),
    ("Mes parents ont … des cadeaux.", "acheter", "des cadeaux", "apres", "m", "p"),
    ("Ma sœur a … ses amies.", "appeler", "ses amies", "apres", "f", "p"),
    ("Les enfants ont … leurs verres.", "remplir", "leurs verres", "apres", "m", "p"),
    ("Elles ont … un film.", "voir", "un film", "apres", "m", "s"),
    ("Les filles ont … la radio.", "écouter", "la radio", "apres", "f", "s"),
]
FORME = {("m", "s"): 0, ("f", "s"): 1, ("m", "p"): 2, ("f", "p"): 3}

SOURCES_DET = {"programme": {
    "nom": "Programme de français pour le cycle 3 (annexe de l’arrêté du 10 avril 2025, BO n° 16 du 17 avril 2025), CM1 : "
           "« Retenir et restituer les variations des déterminants : articles, déterminants possessifs et démonstratifs » ; "
           "chaque forme comparée à Lexique 3.83",
    "url": "https://www.education.gouv.fr/bo/2025/Hebdo16/MENE2504620A", "consulte": "2026-12-22"}}
SOURCES_ADJ = {"lexique": {"nom": "Liste écrite pour le projet ; chaque forme, son genre et son nombre comparés à Lexique 3.83",
                           "url": "http://www.lexique.org", "consulte": "2026-12-22"}}
SOURCES_PART = {"verbiste": {"nom": "Verbiste (par verbecc 2.1.0) : chaque participe passé comparé, identique",
                             "url": "https://github.com/bretttolbert/verbecc", "consulte": "2026-12-22",
                             "licence": "LGPL (données de Verbiste) ; seules des formes de la langue sont reprises"}}
SOURCES_PHRASES = {"projet": {"nom": "Phrases écrites pour le projet, une à une, sans ambiguïté (décision 4 du 22/12) ; le "
                                     "participe passé lu dans la table des participes",
                              "url": "https://www.education.gouv.fr/bo/2025/Hebdo16/MENE2504620A", "consulte": "2026-12-22"}}


def ecrire(dossier: Path) -> None:
    tables = {
        "determinants": {
            "description": "Les déterminants du CM1 : l'article défini et indéfini, le déterminant démonstratif et le "
                           "possessif (à qui : moi, toi, lui ou elle, nous, vous, eux ou elles), selon le genre et le "
                           "nombre du nom, et s'il commence par une voyelle ou un h muet (« cet arbre », « mon école »).",
            "sources": SOURCES_DET,
            "proprietes": {"sorte": ["article_defini", "article_indefini", "demonstratif", "possessif"],
                           "personne": ["aucune", "moi", "toi", "lui", "nous", "vous", "eux"], "genre": ["m", "f"],
                           "nombre": ["s", "p"], "voyelle": ["oui", "non"], "forme": "texte"},
            "cle": ["sorte", "personne", "genre", "nombre", "voyelle"],
            "lignes": [{"sorte": s, "personne": p, "genre": g, "nombre": n, "voyelle": v, "forme": f, "source": "programme"}
                       for (s, p), formes in DETERMINANTS.items() for (g, n, v), f in formes.items()],
        },
        "adjectifs_cm": {
            "description": "Des adjectifs du CM1 aux accords particuliers (-f/-ve, -er/-ère, -et/-ette, -el/-elle, -c/-che, "
                           "-c/-que, -en/-enne, -on/-onne), quatre formes toutes différentes ; leur place (avant ou après "
                           "le nom) et les sortes de noms qu'ils qualifient, comme la table du cycle 2.",
            "sources": SOURCES_ADJ,
            "proprietes": {"ms": "texte", "fs": "texte", "mp": "texte", "fp": "texte", "place": ["avant", "apres"],
                           "pour": "texte"},
            "cle": ["ms"],
            "lignes": [{"ms": ms, "fs": fs, "mp": mp, "fp": fp, "place": place, "pour": pour, "source": "lexique"}
                       for ms, fs, mp, fp, place, pour in ADJECTIFS],
        },
        "participes": {
            "description": "Les quatre formes du participe passé (masculin et féminin, singulier et pluriel) des verbes "
                           "du programme, et leur auxiliaire : avec être, l'accord avec le sujet (CM1) ; avec avoir, "
                           "l'accord avec le COD placé avant le verbe (CM2).",
            "sources": SOURCES_PART,
            "proprietes": {"infinitif": "texte", "ms": "texte", "fs": "texte", "mp": "texte", "fp": "texte",
                           "auxiliaire": ["être", "avoir"]},
            "cle": ["infinitif"],
            "lignes": [{"infinitif": i, "ms": ms, "fs": fs, "mp": mp, "fp": fp, "auxiliaire": aux, "source": "verbiste"}
                       for i, (ms, fs, mp, fp, aux) in PARTICIPES.items()],
        },
        "participes_avoir": {
            "description": "Des phrases au passé composé avec avoir (CM2) : le COD placé avant le verbe (« que », « les »,"
                           " « l' » qui le reprennent) : le participe s'accorde avec lui ; placé après : il ne s'accorde pas. "
                           "Écrites une à une, sans ambiguïté.",
            "sources": SOURCES_PHRASES,
            "proprietes": {"phrase": "texte", "infinitif": "texte", "cod": "texte", "place": ["avant", "apres"],
                           "genre": ["m", "f"], "nombre": ["s", "p"], "reponse": "texte"},
            "cle": ["phrase"],
            "lignes": [{"phrase": ph, "infinitif": i, "cod": cod, "place": place, "genre": g, "nombre": n,
                        "reponse": PARTICIPES[i][FORME[(g, n)]] if place == "avant" else PARTICIPES[i][0],
                        "source": "projet"} for ph, i, cod, place, g, n in PHRASES_AVOIR],
        },
    }
    entete = ("# Table de référence (générateur procédural du français, lot 9, étape 9.5 : le CM1 et le CM2), écrite avec\n"
              "# scripts/accords/construire_accords_cm.py, puis comparée (verifier_accords_cm.py).\n"
              "# À relire par l'utilisateur : python -m generateur.procedural.tables relire francais/{nom} --par \"…\"\n")
    for nom, donnees in tables.items():
        texte = entete.format(nom=nom) + yaml.safe_dump(donnees, allow_unicode=True, sort_keys=False, width=120)
        (dossier / "francais" / f"{nom}.yaml").write_text(texte, encoding="utf-8")
        print(f"francais/{nom}.yaml : {len(donnees['lignes'])} lignes")


if __name__ == "__main__":
    ecrire(Path(sys.argv[1]))
