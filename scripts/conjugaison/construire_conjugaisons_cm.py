"""Les tables de conjugaison du CM1 et du CM2 (lot 9, étape 9.4 : docs/Generateur-Procedural/lot-9-francais-cm1-cm2.md) :
`francais/conjugaisons_cm.yaml`, `francais/terminaisons_cm.yaml`, `francais/marques.yaml`. À part des tables du cycle 2,
qui ne changent pas (elles restent relues : le CP-CE2 n'attend pas la relecture de celles-ci).

Le contenu suit le programme (le français du cycle 3, BO n° 16 du 17 avril 2025) :
- CM1 (« Conjugaisons à mémoriser et à maîtriser : présent de l'indicatif, imparfait, futur, passé composé des verbes
  être et avoir, des verbes du premier et du deuxième groupe et des verbes irréguliers du troisième groupe ») : les verbes
  du 2e groupe ; les verbes du 1er groupe dont le radical change (« verbes dont l'avant-dernière syllabe contient un e muet
  ou un é, les verbes en -yer, en -eler et -eter, en -cer, -ger » : manger et commencer sont déjà dans la table du cycle
  2) ;
- CM2 (« passé simple, plus-que-parfait des verbes être et avoir, des verbes des premier et deuxième groupes, des verbes
  irréguliers du troisième groupe ») : ces deux temps, pour tous les verbes des deux tables, à toutes les personnes
  (décision 2 du 22/12).
Au passé composé et au plus-que-parfait avec être, seulement il et ils, comme au cycle 2 (l'accord du participe passé
viendra avec les accords, étape 9.5). Céder : pas de futur (« céderai » et « cèderai », l'orthographe de 1990, sont
justes tous les deux). Payer est écarté (« je paie » et « je paye »).

Écrites par la règle, comme au cycle 2 ; chaque forme comparée à Verbiste ensuite (verifier_conjugaisons.py).
Usage : python -I construire_conjugaisons_cm.py <dossier generateur/procedural/donnees>"""
import sys
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).parent))
from construire_conjugaisons import IRREGULIERS, PERSONNES, PREMIER_GROUPE, AUXILIAIRE_ETRE  # noqa: E402

TEMPS = ("present", "imparfait", "futur", "passe_compose", "passe_simple", "plus_que_parfait")
AVOIR_IMPARFAIT = IRREGULIERS["avoir"][2]["imparfait"]
TERMINAISONS_1 = {"present": ("e", "es", "e", "ons", "ez", "ent"), "imparfait": ("ais", "ais", "ait", "ions", "iez", "aient"),
                  "futur": ("erai", "eras", "era", "erons", "erez", "eront"),
                  "passe_simple": ("ai", "as", "a", "âmes", "âtes", "èrent")}
TERMINAISONS_2 = {"present": ("is", "is", "it", "issons", "issez", "issent"),
                  "imparfait": ("issais", "issais", "issait", "issions", "issiez", "issaient"),
                  "futur": ("irai", "iras", "ira", "irons", "irez", "iront"),
                  "passe_simple": ("is", "is", "it", "îmes", "îtes", "irent")}
DEUXIEME_GROUPE = ("finir", "choisir", "grandir", "réussir", "remplir")
# le passé simple des verbes irréguliers (et d'être et avoir) ; les autres temps : la table du cycle 2
PASSE_SIMPLE = {
    "être": ("fus", "fus", "fut", "fûmes", "fûtes", "furent"),
    "avoir": ("eus", "eus", "eut", "eûmes", "eûtes", "eurent"),
    "faire": ("fis", "fis", "fit", "fîmes", "fîtes", "firent"),
    "aller": ("allai", "allas", "alla", "allâmes", "allâtes", "allèrent"),
    "dire": ("dis", "dis", "dit", "dîmes", "dîtes", "dirent"),
    "venir": ("vins", "vins", "vint", "vînmes", "vîntes", "vinrent"),
    "pouvoir": ("pus", "pus", "put", "pûmes", "pûtes", "purent"),
    "voir": ("vis", "vis", "vit", "vîmes", "vîtes", "virent"),
    "vouloir": ("voulus", "voulus", "voulut", "voulûmes", "voulûtes", "voulurent"),
    "prendre": ("pris", "pris", "prit", "prîmes", "prîtes", "prirent"),
}
# les verbes du 1er groupe dont le radical change : (les formes du présent, le radical du futur), écrites une à une
RADICAUX = {
    "appeler": (("appelle", "appelles", "appelle", "appelons", "appelez", "appellent"), "appeller"),
    "jeter": (("jette", "jettes", "jette", "jetons", "jetez", "jettent"), "jetter"),
    "acheter": (("achète", "achètes", "achète", "achetons", "achetez", "achètent"), "achèter"),
    "lever": (("lève", "lèves", "lève", "levons", "levez", "lèvent"), "lèver"),
    "céder": (("cède", "cèdes", "cède", "cédons", "cédez", "cèdent"), None),  # pas de futur : deux graphies justes
    "nettoyer": (("nettoie", "nettoies", "nettoie", "nettoyons", "nettoyez", "nettoient"), "nettoier"),
    "essuyer": (("essuie", "essuies", "essuie", "essuyons", "essuyez", "essuient"), "essuier"),
}


def regulier(radical: str, fins: tuple[str, ...]) -> tuple[str, ...]:
    """Le radical et les terminaisons ; devant a ou â, le g garde le son « je » (mangea) et le c le son « se »
    (commença)."""
    formes = []
    for fin in fins:
        r = radical
        if fin[0] in "aâo" and r.endswith("g"):
            r += "e"
        if fin[0] in "aâo" and r.endswith("c"):
            r = r[:-1] + "ç"
        formes.append(r + fin)
    return tuple(formes)


def compose(participe: str, auxiliaire: str, temps_auxiliaire: tuple[str, ...]) -> dict:
    if auxiliaire == "avoir":
        return {p: f"{a} {participe}" for p, a in zip(PERSONNES, temps_auxiliaire)}
    etre = dict(zip(PERSONNES, temps_auxiliaire))
    return {"il": f"{etre['il']} {participe}", "ils": f"{etre['ils']} {participe}s"}  # sans ambiguïté de genre


ETRE_IMPARFAIT = IRREGULIERS["être"][2]["imparfait"]
AVOIR_PRESENT = IRREGULIERS["avoir"][2]["present"]


def lignes() -> list[dict]:
    resultat = []

    def ajouter(infinitif, groupe, temps, formes, depuis):
        formes = formes if isinstance(formes, dict) else dict(zip(PERSONNES, formes))
        for personne, forme in formes.items():
            resultat.append({"infinitif": infinitif, "groupe": groupe, "temps": temps, "personne": personne,
                             "forme": forme, "depuis": depuis, "source": "verbiste"})

    def plus_que_parfait(infinitif, groupe, participe, auxiliaire):
        imparfait = AVOIR_IMPARFAIT if auxiliaire == "avoir" else ETRE_IMPARFAIT
        ajouter(infinitif, groupe, "plus_que_parfait", compose(participe, auxiliaire, imparfait), "CM2")

    # le CM2 : le passé simple et le plus-que-parfait des verbes du cycle 2
    for infinitif, (groupe, _, _, participe, auxiliaire) in IRREGULIERS.items():
        ajouter(infinitif, groupe, "passe_simple", PASSE_SIMPLE[infinitif], "CM2")
        plus_que_parfait(infinitif, groupe, participe, auxiliaire)
    for infinitif in PREMIER_GROUPE:
        ajouter(infinitif, "1", "passe_simple", regulier(infinitif[:-2], TERMINAISONS_1["passe_simple"]), "CM2")
        plus_que_parfait(infinitif, "1", infinitif[:-2] + "é", "être" if infinitif in AUXILIAIRE_ETRE else "avoir")
    # le CM1 : le 2e groupe ; puis, au CM2, son passé simple et son plus-que-parfait
    for infinitif in DEUXIEME_GROUPE:
        radical = infinitif[:-2]
        for temps in ("present", "imparfait", "futur"):
            ajouter(infinitif, "2", temps, regulier(radical, TERMINAISONS_2[temps]), "CM1")
        ajouter(infinitif, "2", "passe_compose", compose(radical + "i", "avoir", AVOIR_PRESENT), "CM1")
        ajouter(infinitif, "2", "passe_simple", regulier(radical, TERMINAISONS_2["passe_simple"]), "CM2")
        plus_que_parfait(infinitif, "2", radical + "i", "avoir")
    # le CM1 : les verbes du 1er groupe dont le radical change
    for infinitif, (present, futur) in RADICAUX.items():
        radical = infinitif[:-2]
        ajouter(infinitif, "1", "present", present, "CM1")
        ajouter(infinitif, "1", "imparfait", regulier(radical, TERMINAISONS_1["imparfait"]), "CM1")
        if futur:
            ajouter(infinitif, "1", "futur", tuple(futur + fin[2:] for fin in TERMINAISONS_1["futur"]), "CM1")
        ajouter(infinitif, "1", "passe_compose", compose(radical + "é", "avoir", AVOIR_PRESENT), "CM1")
        ajouter(infinitif, "1", "passe_simple", regulier(radical, TERMINAISONS_1["passe_simple"]), "CM2")
        plus_que_parfait(infinitif, "1", radical + "é", "avoir")
    return resultat


# les marques de temps et de personne (« Savoir isoler et connaître les marques de temps de l'imparfait (-ai-, -i-) ;
# du futur (-r-) » ; « la composition de la terminaison des verbes conjugués : la marque de temps et la marque de
# personne ») : la terminaison est la marque de temps, puis la marque de personne
MARQUES = {"imparfait": (("-ai-", "-s"), ("-ai-", "-s"), ("-ai-", "-t"), ("-i-", "-ons"), ("-i-", "-ez"), ("-ai-", "-ent")),
           "futur": (("-r-", "-ai"), ("-r-", "-as"), ("-r-", "-a"), ("-r-", "-ons"), ("-r-", "-ez"), ("-r-", "-ont"))}

VERBISTE = {"verbiste": {"nom": "Verbiste (par verbecc 2.1.0) : chaque forme comparée, identique",
                         "url": "https://github.com/bretttolbert/verbecc", "consulte": "2026-12-22",
                         "licence": "LGPL (données de Verbiste) ; seules des formes de la langue sont reprises"}}
PROGRAMME = {"programme": {"nom": "Programme de français pour le cycle 3 (annexe de l’arrêté du 10 avril 2025, BO n° 16 du "
                                  "17 avril 2025), « Cours moyen première année », « Approfondir sa maîtrise de la conjugaison »",
                           "url": "https://www.education.gouv.fr/bo/2025/Hebdo16/MENE2504620A", "consulte": "2026-12-22"}}


def ecrire(dossier: Path) -> None:
    tables = {
        "conjugaisons_cm": {
            "description": "Les formes conjuguées du CM1 et du CM2, à l'indicatif, sans le pronom (la table du cycle 2 "
                           "ne change pas). « depuis » : CM1, les verbes du 2e groupe (finir, choisir, grandir, réussir, "
                           "remplir) et du 1er groupe dont le radical change (appeler, jeter, acheter, lever, céder, "
                           "nettoyer, essuyer), au présent, à l'imparfait, au futur et au passé composé ; CM2, le passé "
                           "simple et le plus-que-parfait de tous les verbes, à toutes les personnes. Avec être, seulement "
                           "il et ils. Céder : pas de futur (deux graphies justes).",
            "sources": VERBISTE,
            "proprietes": {"infinitif": "texte", "groupe": ["aux", "1", "2", "3"], "temps": list(TEMPS),
                           "personne": list(PERSONNES), "forme": "texte", "depuis": ["CM1", "CM2"]},
            "cle": ["infinitif", "temps", "personne"],
            "lignes": lignes(),
        },
        "terminaisons_cm": {
            "description": "Les terminaisons du CM1 et du CM2 : le passé simple des verbes en -er (CM2) ; les verbes du "
                           "2e groupe (en -ir, « nous finissons »), pour les explications.",
            "sources": VERBISTE,
            "proprietes": {"groupe": ["1", "2"], "temps": ["present", "imparfait", "futur", "passe_simple"],
                           "personne": list(PERSONNES), "terminaison": "texte"},
            "cle": ["groupe", "temps", "personne"],
            "lignes": [{"groupe": "1", "temps": "passe_simple", "personne": p, "terminaison": f"-{fin}", "source": "verbiste"}
                       for p, fin in zip(PERSONNES, TERMINAISONS_1["passe_simple"])]
                      + [{"groupe": "2", "temps": t, "personne": p, "terminaison": f"-{fin}", "source": "verbiste"}
                         for t, fins in TERMINAISONS_2.items() for p, fin in zip(PERSONNES, fins)],
        },
        "marques": {
            "description": "Les marques de temps et de personne de l'imparfait et du futur (CM1) : la terminaison est la "
                           "marque de temps (-ai- ou -i- à l'imparfait, -r- au futur), puis la marque de personne.",
            "sources": PROGRAMME,
            "proprietes": {"temps": ["imparfait", "futur"], "personne": list(PERSONNES), "marque_de_temps": "texte",
                           "marque_de_personne": "texte"},
            "cle": ["temps", "personne"],
            "lignes": [{"temps": t, "personne": p, "marque_de_temps": mt, "marque_de_personne": mp, "source": "programme"}
                       for t, marques in MARQUES.items() for p, (mt, mp) in zip(PERSONNES, marques)],
        },
    }
    entete = ("# Table de référence (générateur procédural du français, lot 9, étape 9.4 : le CM1 et le CM2), écrite avec\n"
              "# scripts/conjugaison/construire_conjugaisons_cm.py ; chaque forme comparée à Verbiste.\n"
              "# À relire par l'utilisateur : python -m generateur.procedural.tables relire francais/{nom} --par \"…\"\n")
    for nom, donnees in tables.items():
        texte = entete.format(nom=nom) + yaml.safe_dump(donnees, allow_unicode=True, sort_keys=False, width=120)
        (dossier / "francais" / f"{nom}.yaml").write_text(texte, encoding="utf-8")
        print(f"francais/{nom}.yaml : {len(donnees['lignes'])} lignes")


if __name__ == "__main__":
    ecrire(Path(sys.argv[1]))
