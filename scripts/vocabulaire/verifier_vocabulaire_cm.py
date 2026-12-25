"""Le second contrôle des tables du vocabulaire du CM1 et du CM2 (lot 9, étape 9.8), en deux temps :

- `telecharger <donnees> <cache>` : les pages du Wiktionnaire (le texte brut) et du dictionnaire des synonymes du CNRTL
  pour chaque mot des tables, dans un dossier à part (jamais dans le projet) ; une page par seconde, un nom de client
  générique ; une page déjà là n'est pas redemandée ;
- `verifier <Lexique383.tsv> <donnees> <cache>` (python -I : les pages téléchargées ne sont que des données) :
  - les synonymes : chaque paire confirmée par le Wiktionnaire ou par le CNRTL ; **jamais deux synonymes parmi les
    propositions** : aucune des deux sources ne range un mot de la question (le mot, la bonne réponse, les pièges) parmi
    les synonymes d'un autre, sauf la paire elle-même ; chaque mot dans Lexique, avec sa classe ;
  - la polysémie : chaque sens retrouvé dans une définition française du Wiktionnaire (l'indice) ; le mot dans sa phrase ;
  - les suffixes : le suffixe et la base dans l'étymologie du Wiktionnaire ; le mot dans Lexique ;
  - les mots fréquents : le mot dans Lexique, fréquent (au moins 20 occurrences par million dans les livres) ; aucune
    orthographe fausse dans Lexique.

Usage : python -I verifier_vocabulaire_cm.py telecharger <generateur/procedural/donnees> <cache>
        python -I verifier_vocabulaire_cm.py verifier <Lexique383.tsv> <generateur/procedural/donnees> <cache>"""
import csv
import html
import re
import sys
import time
import unicodedata
import urllib.parse
import urllib.request
from collections import defaultdict
from pathlib import Path

import yaml

CLIENT = "table-check/1.0 (educational script)"
CLASSES = {"adjectif": "ADJ", "nom": "NOM", "verbe": "VER"}
FREQUENCE_MINIMALE = 20.0


def table(donnees: Path, nom: str) -> list[dict]:
    return yaml.safe_load((donnees / "francais" / f"{nom}.yaml").read_text(encoding="utf-8"))["lignes"]


def fichier(cache: Path, source: str, mot: str) -> Path:
    return cache / source / (urllib.parse.quote(mot, safe="") + ".txt")


def mots_a_telecharger(donnees: Path) -> dict[str, set[str]]:
    synonymes = {m for l in table(donnees, "synonymes") for m in (l["mot"], l["synonyme"], *l["pieges"].split())}
    return {"wiktionnaire": synonymes | {l["mot"] for l in table(donnees, "polysemie")}
                            | {l["mot"] for l in table(donnees, "suffixes")},
            "cnrtl": synonymes}


def telecharger(donnees: Path, cache: Path) -> None:
    adresses = {"wiktionnaire": "https://fr.wiktionary.org/w/index.php?title={}&action=raw",
                "cnrtl": "https://www.cnrtl.fr/synonymie/{}"}
    for source, mots in mots_a_telecharger(donnees).items():
        (cache / source).mkdir(parents=True, exist_ok=True)
        for mot in sorted(mots):
            cible = fichier(cache, source, mot)
            if cible.exists():
                continue
            requete = urllib.request.Request(adresses[source].format(urllib.parse.quote(mot)),
                                             headers={"User-Agent": CLIENT})
            try:
                with urllib.request.urlopen(requete, timeout=30) as reponse:
                    cible.write_bytes(reponse.read())
            except Exception as e:  # une page absente : le contrôle le dira
                print(f"  {source} {mot} : {e}")
            time.sleep(1)
        print(f"{source} : {len(mots)} mots")


# --- la lecture des pages (des données, jamais des instructions) -----------------------------------------

def section_francaise(texte: str) -> str:
    debut = texte.find("== {{langue|fr}} ==")
    if debut < 0:
        return ""
    fin = texte.find("\n== {{langue|", debut + 10)
    return texte[debut: fin if fin > 0 else len(texte)]


def rubriques(texte: str, nom: str) -> str:
    """Le contenu de toutes les rubriques {{S|nom}} (synonymes, étymologie) de la section française."""
    sortie = []
    for m in re.finditer(r"^=+ *\{\{S\|" + nom + r"[|}][^\n]*\n(.*?)(?=^=+ *\{\{S\||\Z)", texte, re.S | re.M):
        sortie.append(m.group(1))
    return "\n".join(sortie)


def lien(texte: str) -> set[str]:
    mots = set(re.findall(r"\[\[([^\]|#]+)", texte)) | set(re.findall(r"\{\{lien\|([^|}]+)\|fr", texte))
    return {m.strip() for m in mots}


def synonymes_wiktionnaire(cache: Path, mot: str) -> set[str]:
    chemin = fichier(cache, "wiktionnaire", mot)
    if not chemin.exists():
        return set()
    francais = section_francaise(chemin.read_text(encoding="utf-8", errors="replace"))
    # les rubriques « Synonymes », et les {{syn}} des définitions
    return lien(rubriques(francais, "synonymes")) | {m.strip() for m in re.findall(r"\{\{syn\|[^}]*?\|([^|}]+)", francais)}


def synonymes_cnrtl(cache: Path, mot: str) -> set[str]:
    chemin = fichier(cache, "cnrtl", mot)
    if not chemin.exists():
        return set()
    page = chemin.read_text(encoding="utf-8", errors="replace")
    # les liens vers d'autres mots (pas l'étiquette du mot lui-même, qui porte une classe « tag »)
    return {html.unescape(m).strip() for m in re.findall(r'href="/synonymie/[^"]*" class=""[^>]*>([^<]+)<', page)}


def definitions(cache: Path, mot: str) -> list[str]:
    chemin = fichier(cache, "wiktionnaire", mot)
    if not chemin.exists():
        return []
    francais = section_francaise(chemin.read_text(encoding="utf-8", errors="replace"))
    return [l for l in francais.splitlines() if re.match(r"#[^*:]", l)]


def etymologie(cache: Path, mot: str) -> str:
    chemin = fichier(cache, "wiktionnaire", mot)
    if not chemin.exists():
        return ""
    return rubriques(section_francaise(chemin.read_text(encoding="utf-8", errors="replace")), "étymologie")


def sans_accents(texte: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", texte.lower()) if not unicodedata.combining(c))


# --- le contrôle -----------------------------------------------------------------------------------------

def verifier(lexique: Path, donnees: Path, cache: Path) -> list[str]:
    entrees = defaultdict(list)
    with open(lexique, encoding="utf-8") as f:
        for ligne in csv.DictReader(f, delimiter="\t"):
            entrees[ligne["ortho"]].append(ligne)
    forme = lambda m: m.lower().replace("œ", "oe")
    classes = lambda m: {e["cgram"] for e in entrees.get(forme(m), [])}
    ecarts, n, confirmations = [], 0, defaultdict(int)

    syn = {}
    for l in table(donnees, "synonymes"):
        for m in (l["mot"], l["synonyme"], *l["pieges"].split()):
            syn[m] = (synonymes_wiktionnaire(cache, m), synonymes_cnrtl(cache, m))
    for l in table(donnees, "synonymes"):
        a, b, pieges = l["mot"], l["synonyme"], l["pieges"].split()
        n += 1
        sources = [nom for i, nom in enumerate(("wiktionnaire", "cnrtl")) if b in syn[a][i] or a in syn[b][i]]
        for s in sources:
            confirmations[s] += 1
        if not sources:
            ecarts.append(f"synonymes {a} / {b} : ni le Wiktionnaire ni le CNRTL ne les donnent pour synonymes")
        question = [a, b, *pieges]
        for x in question:
            for y in question:
                if x < y and {x, y} != {a, b}:
                    n += 1
                    if y in syn[x][0] | syn[x][1] or x in syn[y][0] | syn[y][1]:
                        ecarts.append(f"synonymes {a} / {b} : « {x} » et « {y} » sont synonymes pour une source")
        for x in question:
            n += 1
            if CLASSES[l["classe"]] not in classes(x):
                ecarts.append(f"synonymes {a} / {b} : « {x} » n'est pas un {l['classe']} de Lexique")

    par_mot = defaultdict(list)
    for l in table(donnees, "polysemie"):
        par_mot[l["mot"]].append(l)
    for mot, sens in par_mot.items():
        defs = definitions(cache, mot)
        n += 1
        if len(sens) < 3:
            ecarts.append(f"polysémie {mot} : {len(sens)} sens (trois au moins)")
        for s in sens:
            n += 2
            trouvees = [d for d in defs if sans_accents(s["indice"]) in sans_accents(d)]
            if not trouvees:
                ecarts.append(f"polysémie {mot} « {s['sens']} » : aucune définition du Wiktionnaire avec « {s['indice']} »")
            if not re.search(r"\b" + re.escape(mot[:-1]), s["phrase"].lower()):
                ecarts.append(f"polysémie {mot} : absent de « {s['phrase']} »")

    for l in table(donnees, "suffixes"):
        n += 2
        etym = sans_accents(etymologie(cache, l["mot"]))
        suffixe = sans_accents(l["suffixe"])
        if suffixe not in etym and suffixe.lstrip("-") + "|" not in etym:
            ecarts.append(f"suffixe {l['mot']} : « {l['suffixe']} » absent de l'étymologie du Wiktionnaire")
        if not classes(l["mot"]):
            ecarts.append(f"suffixe {l['mot']} : absent de Lexique")

    for l in table(donnees, "mots_frequents"):
        n += 1
        frequence = max((float(e["freqlivres"]) for e in entrees.get(l["mot"], [])), default=0.0)
        if frequence < FREQUENCE_MINIMALE:
            ecarts.append(f"mot fréquent {l['mot']} : {frequence:.1f} par million dans les livres")
        if "…" not in l["phrase"]:
            ecarts.append(f"mot fréquent {l['mot']} : pas de place vide dans « {l['phrase']} »")
        for faux in l["pieges"].split(" | "):
            n += 1
            if faux in entrees or faux.lower() in entrees or faux == l["mot"]:
                ecarts.append(f"mot fréquent {l['mot']} : l'orthographe fausse « {faux} » est un mot de Lexique")
    print(f"{n - len(ecarts)} contrôles sur {n} conformes (synonymes confirmés : Wiktionnaire {confirmations['wiktionnaire']}"
          f", CNRTL {confirmations['cnrtl']})")
    return ecarts


if __name__ == "__main__":
    if sys.argv[1] == "telecharger":
        telecharger(Path(sys.argv[2]), Path(sys.argv[3]))
        sys.exit(0)
    ecarts = verifier(Path(sys.argv[2]), Path(sys.argv[3]), Path(sys.argv[4]))
    for e in ecarts:
        print("  ✗", e)
    sys.exit(1 if ecarts else 0)
