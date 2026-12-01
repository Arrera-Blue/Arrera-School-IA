"""Le second contrôle des tables du vocabulaire anglais (lot 3, étape 3.2) : les 9 tables du générateur « Les mots
familiers en anglais » confrontées aux pages qui les fondent, téléchargées à part :

- le Wiktionnaire, l'entrée de chaque mot anglais (fr/<mot>.txt, section « Anglais ») : le mot français de la table
  est dans une définition (source `wiktionnaire`) ;
- le Wiktionary, l'entrée de chaque mot anglais (en/<mot>.txt, section « English ») : elle existe (la graphie) ; pour
  la source `wiktionary`, le mot français est dans ses traductions ;
- le programme (le PDF du BO n° 12 du 19 mars 2026) : chaque citation d'une note (« programme (p. 19, CP) : « Head,
  shoulders… » ») est à cette page, sous une compétence de cette classe.

Usage (depuis Arrera-School-IA) :
python -I scripts/anglais/verifier_mots.py <dossier des wikitextes> <bo12.pdf>
où le dossier contient fr/<mot>.txt et en/<mot>.txt (le wikitexte des entrées, par l'API de Wikimedia)."""
import re
import sys
import unicodedata
from pathlib import Path

from pypdf import PdfReader

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))  # le dépôt : -I n'y met pas le dossier courant
from generateur.procedural import tables  # noqa: E402
from generateur.procedural.anglais import mots  # noqa: E402

dossier, pdf = Path(sys.argv[1]), Path(sys.argv[2])
ecarts = []


def section(texte: str, motif: str) -> str:
    """La section d'une langue : du titre « == {{langue|en}} == » (ou « ==English== ») au titre de langue suivant."""
    m = re.search(motif + r"(.*?)(?=\n==[^=]|\Z)", texte, re.S)
    return m.group(1) if m else ""


def plat(texte: str) -> str:
    """Pour comparer une citation au texte du PDF : minuscules, apostrophes droites, sans ponctuation ni espaces en
    trop (un vers du programme coupé sur deux lignes se retrouve)."""
    texte = unicodedata.normalize("NFC", texte).replace("’", "'").lower()
    return " ".join(re.sub(r"[^\w']+", " ", texte).split())


# --- le programme, page par page, et la classe de chaque ligne ----------------------------------------------
CODE = re.compile(r"\((?:CO|EOC|EOI|CE|EE|M) ?-\s?(CP|CE1|CE2)\)")
pages: dict[int, list[tuple[str, str | None]]] = {}
classe = None
lecteur = PdfReader(pdf)
for numero in range(14, 48):  # l'annexe 1 : pages 14 à 47 du BO
    lignes = []
    for ligne in lecteur.pages[numero - 1].extract_text().splitlines():
        if numero > 15 and (m := CODE.search(ligne)):  # après le sommaire
            classe = m[1]
        lignes.append((plat(ligne), classe))
    pages[numero] = lignes


def classe_de(page: int, citation: str) -> str | None:
    """La classe de la compétence sous laquelle la citation est à cette page ; None : pas à cette page."""
    lignes = pages.get(page, [])
    texte, debuts = "", []
    for ligne, c in lignes:
        debuts.append((len(texte), c))
        texte += ligne + " "
    position = texte.find(plat(citation))
    if position < 0:
        return None
    return [c for debut, c in debuts if debut <= position][-1]


CITATION = re.compile(r"programme \(p\. (\d+), (CP|CE1|CE2)[^)]*\) : (?:le jeu )?« (.+?) »")
lus = {"wiktionnaire": 0, "wiktionary": 0, "programme": 0}
for theme in mots.TABLES:
    for l in tables.charger("anglais", theme).lignes:
        en, fr = l["anglais"], l["francais"]
        entree_en = dossier / "en" / f"{en}.txt"
        if not entree_en.exists() or "{{en-" not in section(entree_en.read_text(encoding="utf-8"), r"==English=="):
            ecarts.append(f"{theme}/{en} : pas d'entrée anglaise au Wiktionary")
        if l["source"] == "wiktionnaire":
            entree = section((dossier / "fr" / f"{en}.txt").read_text(encoding="utf-8"), r"== \{\{langue\|en\}\} ==")
            definitions = "\n".join(d for d in entree.splitlines() if re.match(r"#[^*:#]", d))
            if not re.search(rf"\[\[{re.escape(fr)}(?:#fr[-\w]*)?(?:\||\]\])|\{{\{{lien\|{re.escape(fr)}\|", definitions,
                             re.I):
                ecarts.append(f"{theme}/{en} : « {fr} » absent des définitions du Wiktionnaire")
        else:
            traductions = re.findall(r"\{\{t\+?\|fr\|([^|}]+)", section(entree_en.read_text(encoding="utf-8"),
                                                                       r"==English=="))
            if fr not in traductions:
                ecarts.append(f"{theme}/{en} : « {fr} » absent des traductions du Wiktionary ({traductions[:6]})")
        lus[l["source"]] += 1
        for page, classe_citee, citation in CITATION.findall(l.get("note", "")):
            for morceau in filter(None, (m.strip(" ,") for m in citation.split("…"))):
                trouvee = classe_de(int(page), morceau)
                if trouvee != classe_citee:
                    ecarts.append(f"{theme}/{en} : « {morceau} » " + (f"pas à la page {page}" if trouvee is None else
                                                                     f"au {trouvee}, pas au {classe_citee}"))
            lus["programme"] += 1

assert len(pages) == 34 and lus["wiktionnaire"] > 50, "pages mal lues"
print(f"lu : {sum(len(tables.charger('anglais', t).lignes) for t in mots.TABLES)} lignes dans {len(mots.TABLES)} "
      f"tables ; {lus['wiktionnaire']} sens confrontés au Wiktionnaire, {lus['wiktionary']} au Wiktionary ; "
      f"{lus['programme']} citations du programme retrouvées à leur page et dans leur classe")
for e in ecarts:
    print("  ✗", e)
print("aucun écart" if not ecarts else f"{len(ecarts)} écart(s)")
sys.exit(1 if ecarts else 0)
