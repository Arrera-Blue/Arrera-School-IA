"""Le second contrôle des tables du dialogue en anglais (lot 3, étape 3.3) : les 2 tables du générateur « Le dialogue
en anglais » confrontées aux pages qui les fondent, téléchargées à part (comme verifier_mots.py pour le vocabulaire) :

- le Wiktionnaire, l'entrée de chaque formule ou question anglaise (fr/<titre>.txt, section « Anglais ») : le sens
  en français de la table est un lien d'une définition (source `wiktionnaire`) ;
- le Wiktionary, la même entrée (en/<titre>.txt, section « English ») : elle existe ; pour la source `wiktionary`, le
  sens en français est dans ses traductions ; une « autre forme » (« what's your name ») renvoie à l'entrée principale ;
  la réponse « I'm fine » y a la sienne (« Conventional response to "how are you?" ») ;
- le programme (le PDF du BO n° 12 du 19 mars 2026) : chaque citation d'une note (« programme (p. 17, CP) : « Hello!
  Goodbye! Thank you! » ») est à cette page, sous une compétence de cette classe.

Usage (depuis Arrera-School-IA) :
python -I scripts/anglais/verifier_dialogue.py <dossier des wikitextes> <bo12.pdf>
où le dossier contient fr/<titre>.txt et en/<titre>.txt (le wikitexte des entrées, par l'API de Wikimedia ; le titre
en minuscules, sans point d'interrogation : « how old are you »)."""
import re
import sys
import unicodedata
from pathlib import Path

from pypdf import PdfReader

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))  # le dépôt : -I n'y met pas le dossier courant
from generateur.procedural import tables  # noqa: E402

dossier, pdf = Path(sys.argv[1]), Path(sys.argv[2])
ecarts = []


def section(texte: str, motif: str) -> str:
    """La section d'une langue : du titre « == {{langue|en}} == » (ou « ==English== ») au titre de langue suivant."""
    m = re.search(motif + r"(.*?)(?=\n==[^=]|\Z)", texte, re.S)
    return m.group(1) if m else ""


def plat(texte: str) -> str:
    """Pour comparer : minuscules, apostrophes droites, sans ponctuation ni espaces en trop."""
    texte = unicodedata.normalize("NFC", texte).replace("’", "'").lower()
    return " ".join(re.sub(r"[^\w']+", " ", texte).split())


def entree(langue: str, titre: str) -> str:
    """Le wikitexte d'une entrée (l'apostrophe droite ou typographique : « you’re welcome » au Wiktionnaire)."""
    titre = titre.lower().removesuffix("?").strip()
    for nom in (titre, titre.replace("'", "’")):
        if (fichier := dossier / langue / f"{nom}.txt").exists():
            return fichier.read_text(encoding="utf-8")
    return ""


def anglais(titre: str) -> str:
    """La section « English » du Wiktionary ; une « autre forme » renvoie à l'entrée principale."""
    texte = section(entree("en", titre), r"==English==")
    if m := re.search(r"\{\{alternative form of\|en\|([^}|]+)", texte):
        texte += section(entree("en", m[1]), r"==English==")
    return texte


def dans_les_definitions(titre: str, francais: str) -> bool:
    """Le sens est un lien d'une définition de l'entrée du Wiktionnaire (« [[merci#fr-interj|Merci]] »)."""
    definitions = "\n".join(d for d in section(entree("fr", titre), r"== \{\{langue\|en\}\} ==").splitlines()
                            if re.match(r"#[^*:#]", d))
    cibles = re.findall(r"\[\[([^]|#]+)", definitions)
    return plat(francais) in {plat(c) for c in cibles}


def dans_les_traductions(titre: str, francais: str) -> bool:
    return plat(francais) in {plat(t) for t in re.findall(r"\{\{t\+?\|fr\|([^|}]+)", anglais(titre))}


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
    texte, debuts = "", []
    for ligne, c in pages.get(page, []):
        debuts.append((len(texte), c))
        texte += ligne + " "
    position = texte.find(plat(citation))
    if position < 0:
        return None
    return [c for debut, c in debuts if debut <= position][-1]


CITATION = re.compile(r"programme \(p\. (\d+), (CP|CE1|CE2)[^)]*\) : « (.+?) »")
lus = {"wiktionnaire": 0, "wiktionary": 0, "programme": 0}


def citations(ident: str, note: str) -> None:
    for page, classe_citee, citation in CITATION.findall(note):
        trouvee = classe_de(int(page), citation)
        if trouvee != classe_citee:
            ecarts.append(f"{ident} : « {citation} » " + (f"pas à la page {page}" if trouvee is None else
                                                          f"au {trouvee}, pas au {classe_citee}"))
        lus["programme"] += 1


for l in tables.charger("anglais", "formules").lignes:
    en, fr = l["anglais"], l["francais"]
    if not re.search(r"\{\{(?:en-|head\|en\|)", anglais(en)):
        ecarts.append(f"formules/{en} : pas d'entrée anglaise au Wiktionary")
    if l["source"] == "wiktionnaire" and not dans_les_definitions(en, fr):
        ecarts.append(f"formules/{en} : « {fr} » absent des définitions du Wiktionnaire")
    if l["source"] == "wiktionary" and not dans_les_traductions(en, fr):
        ecarts.append(f"formules/{en} : « {fr} » absent des traductions du Wiktionary")
    lus[l["source"]] += 1
    citations(f"formules/{en}", l.get("note", ""))

for l in tables.charger("anglais", "questions").lignes:
    question, francais = l["question"], l["francais"].removesuffix(" ?")
    if not re.search(r"\{\{(?:en-|head\|en\|)", anglais(question)):
        ecarts.append(f"questions/{question} : pas d'entrée anglaise au Wiktionary")
    if l["source"] == "wiktionnaire" and not dans_les_definitions(question, francais):
        ecarts.append(f"questions/{question} : « {francais} » absent des définitions du Wiktionnaire")
    if l["source"] == "wiktionary" and not dans_les_traductions(question, francais):
        ecarts.append(f"questions/{question} : « {francais} » absent des traductions du Wiktionary")
    lus[l["source"]] += 1
    citations(f"questions/{question}", l.get("note", ""))
# la seule réponse qui a son entrée : « I'm fine », la réponse convenue à « how are you? »
if "how are you" not in anglais("I'm fine").lower():
    ecarts.append("questions/How are you? : « I'm fine » n'est pas, au Wiktionary, la réponse à « how are you? »")

assert len(pages) == 34 and lus["programme"] > 15, "pages mal lues"
print(f"lu : {lus['wiktionnaire'] + lus['wiktionary']} lignes dans 2 tables ; {lus['wiktionnaire']} sens confrontés "
      f"au Wiktionnaire, {lus['wiktionary']} au Wiktionary ; {lus['programme']} citations du programme retrouvées à "
      "leur page et dans leur classe")
for e in ecarts:
    print("  ✗", e)
print("aucun écart" if not ecarts else f"{len(ecarts)} écart(s)")
sys.exit(1 if ecarts else 0)
