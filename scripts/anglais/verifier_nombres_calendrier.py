"""Le second contrôle des tables de l'anglais (lot 3, étape 3.1) : `anglais/nombres` et `anglais/calendrier`
confrontées aux pages qui les fondent, téléchargées à part (leur wikitexte, par l'API de Wikimedia) :

- Wiktionary, « Appendix:English numerals » : le cardinal et l'ordinal de chaque ligne de `nombres` ;
- Wiktionnaire, « Annexe:Nombres en anglais » : **chaque nombre de 1 à 99 formé par le générateur**
  (`anglais.nombres.en_lettres` : la dizaine, un trait d'union, l'unité), et les lignes de la table ;
- Wiktionary, « Appendix:Days of the week » et « Appendix:Months of the year », ligne « English » : la graphie des
  jours et des mois, dans l'ordre, avec la majuscule ;
- Wiktionnaire, l'entrée de chaque mot anglais (Monday.txt…, section « Anglais ») : le sens en français.

Usage (depuis Arrera-School-IA) :
python -I scripts/anglais/verifier_nombres_calendrier.py <dossier des wikitextes>
où le dossier contient en-numerals.txt, fr-nombres.txt, en-days.txt, en-months.txt et fr/<Mot>.txt."""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))  # le dépôt : -I n'y met pas le dossier courant
from generateur.procedural import tables  # noqa: E402
from generateur.procedural.anglais import nombres  # noqa: E402

dossier = Path(sys.argv[1])
ecarts = []


def lire(nom: str) -> str:
    return (dossier / nom).read_text(encoding="utf-8")


# --- les nombres ---------------------------------------------------------------------------------------
en = lire("en-numerals.txt")
# les tableaux « ! 14 | [[fourteen]] | [[fourteenth]] » ; hundred : « | 100 | [[hundred]] | [[hundredth]] »
lignes_en = {int(m[1].replace(",", "")): (m[2], m[3]) for m in re.finditer(
    r"^[!|] ?([\d,]+)\s*\n\| \[\[([a-z]+)\]\]\s*\n\| \[\[([a-z]+)\]\]", en, re.M)}
for ligne in tables.charger("anglais", "nombres").lignes:
    n = ligne["nombre"]
    cardinal, ordinal = lignes_en.get(n, (None, None))
    if n == 100:  # « one hundred » : le multiplicateur « hundred », précédé de « one » (la ligne « one hundred »)
        cardinal, ordinal = ("one " + cardinal, "one " + ordinal) if cardinal else (None, None)
        if "| one hundred\n" not in en:
            ecarts.append("100 : « one hundred » absent de l'appendice")
    if (ligne["cardinal"], ligne["ordinal"]) != (cardinal, ordinal):
        ecarts.append(f"{n} : la table dit {ligne['cardinal']}, {ligne['ordinal']} ; Wiktionary {cardinal}, {ordinal}")
if "twenty-first ('''not''' twentieth first)" not in en:
    ecarts.append("la règle des ordinaux composés (« twenty-first ») absente de l'appendice")

fr = lire("fr-nombres.txt")
formes_fr = {int(m[1]): m[2] for m in re.finditer(r"!\s*(\d+)\s*\n\|\s*\{\{lien\|([a-z-]+)\|en\}\}", fr)}
for n in range(1, 100):
    if formes_fr.get(n) != nombres.en_lettres(n):
        ecarts.append(f"{n} : le générateur écrit {nombres.en_lettres(n)} ; le Wiktionnaire {formes_fr.get(n)}")
# les ordinaux formés de 21 à 31 (les dates) : le cardinal de la dizaine, un trait d'union, l'ordinal de l'unité
for n in range(21, 32):
    if n % 10 and nombres.ordinal(n) != f"{lignes_en[n - n % 10][0]}-{lignes_en[n % 10][1]}":
        ecarts.append(f"{n} : ordinal {nombres.ordinal(n)}")

# --- le calendrier ---------------------------------------------------------------------------------------
calendrier = tables.charger("anglais", "calendrier")


def ligne_english(texte: str) -> list[str]:
    """Les mots de la ligne « English » d'un appendice, dans l'ordre (« '''[[Monday]]''' »…)."""
    debut = texte.index("[[English]]")
    bloc = texte[debut:texte.index("|-", debut)]
    return re.findall(r"'''\[\[([A-Z][a-z]+)\]\]'''", bloc)


jours_en = ligne_english(lire("en-days.txt"))  # du dimanche au samedi
mois_en = ligne_english(lire("en-months.txt"))[:6]  # la première moitié de l'année, puis la seconde
mois_en += ligne_english(lire("en-months.txt")[lire("en-months.txt").index("==July to December=="):])[:6]
for suite, attendus in (("jour", jours_en[1:] + jours_en[:1]), ("mois", mois_en)):
    table = [l["anglais"] for l in sorted(calendrier.filtrer(suite=suite), key=lambda l: l["rang"])]
    if table != attendus:
        ecarts.append(f"{suite} : la table dit {table} ; Wiktionary {attendus}")
for l in calendrier.lignes:
    entree = lire(f"fr/{l['anglais']}.txt")
    anglais = re.search(r"== \{\{langue\|en\}\} ==(.*?)(?:\n== \{\{langue|\Z)", entree, re.S).group(1)
    definition = next(d for d in anglais.splitlines() if re.match(r"#[^*:#]", d))
    if not re.search(rf"\[\[{re.escape(l['francais'])}(?:#fr)?\|", definition, re.I) and \
            f"[[{l['francais']}]]" not in definition:
        ecarts.append(f"{l['anglais']} : la table dit {l['francais']} ; le Wiktionnaire « {definition} »")

assert len(lignes_en) >= 28 and len(formes_fr) >= 99 and len(jours_en) == 7 and len(mois_en) == 12, "pages mal lues"
print(f"lu : {len(lignes_en)} lignes de l'appendice des nombres, {len(formes_fr)} nombres du Wiktionnaire, "
      f"{len(jours_en)} jours, {len(mois_en)} mois")
print(f"nombres : {len(tables.charger('anglais', 'nombres').lignes)} lignes et les nombres de 1 à 99 formés, "
      f"confrontés ; calendrier : {len(calendrier.lignes)} lignes confrontées")
for e in ecarts:
    print("  ✗", e)
print("aucun écart" if not ecarts else f"{len(ecarts)} écart(s)")
sys.exit(1 if ecarts else 0)
