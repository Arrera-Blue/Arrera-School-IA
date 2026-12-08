"""Ce que couvre le générateur procédural (generateur/outils/couverture.py), pour le chapitre 6 du mémoire : des
invariants sur les vraies données (ils tiennent quand un lot s'ajoute), et le calcul sur un générateur inventé."""

import re
from types import SimpleNamespace

from generateur import procedural, programmes
from generateur.outils import couverture


def test_chaque_attendu_rattache_existe_dans_le_programme():
    lies = couverture.rattaches()
    assert lies and all(programmes.existe(i) for ids in lies.values() for i in ids)
    # rangé à sa matière et à sa classe
    assert all(programmes.attendu(i).matiere == matiere and programmes.attendu(i).niveau == classe
               for (matiere, classe), ids in lies.items() for i in ids)


def test_les_totaux_sont_ceux_des_lignes():
    lignes = [l for l in couverture.section_couverture() if re.match(r"\| [^M|-][^|]* \| (CP|CE1|CE2|6e|5e|4e|3e) \|", l)]
    cycle_2 = [list(map(int, l.strip("|").split("|")[2:])) for l in lignes if re.search(r"\| (CP|CE1|CE2) \|", l)]
    qcm, qcm_lies = sum(c[1] for c in cycle_2), sum(c[3] for c in cycle_2)
    texte = "\n".join(couverture.section_couverture())
    assert f"**Pour le cycle 2 (CP à CE2)** : {qcm_lies} attendus « QCM » rattachés sur {qcm} " in texte
    assert all(c[3] <= c[1] <= c[0] and c[3] <= c[2] <= c[0] for c in cycle_2)


def test_les_generateurs_et_leurs_tables():
    texte = "\n".join(couverture.section_generateurs())
    assert texte.count("\n| ") == len(procedural.notions())  # une ligne par générateur (l'en-tête ouvre le texte)
    # « non » : exactement les générateurs dont une table attend la relecture (ils ne sont pas proposés)
    from generateur.procedural import tables
    en_attente = {n for n, m in procedural.notions().items() if not tables.relues(m.MATIERE, getattr(m, "TABLES", ()))}
    assert {l.split("|")[2].strip() for l in texte.splitlines() if "**non**" in l} == en_attente
    total = re.search(r"\*\*(\d+) générateurs, (\d+) genres de questions ; (\d+) tables", texte)
    assert int(total[1]) == len(procedural.notions())
    assert int(total[2]) == sum(len(m.GENRES) for m in procedural.notions().values())


def test_un_generateur_invente(monkeypatch):
    attendus = programmes.lister("francais", "CE1")
    qcm = [a for a in attendus if a.qcm][:2]
    faux = SimpleNamespace(NOM="essai", MATIERE="francais", NIVEAUX=("CE1",), GENRES=(lambda rng: None,),
                           ATTENDUS={"un_genre": {"CE1": (qcm[0].id, qcm[1].id)}, "autre": {"CE1": (qcm[0].id,)}})
    monkeypatch.setattr(procedural, "notions", lambda: {"essai": faux})
    assert couverture.rattaches() == {("francais", "CE1"): {qcm[0].id, qcm[1].id}}
    ligne = next(l for l in couverture.section_couverture() if l.startswith("| français | CE1 |"))
    assert ligne == f"| français | CE1 | {len(attendus)} | {sum(a.qcm for a in attendus)} | 2 | 2 |"


def test_le_rapport():
    texte = couverture.rapport()
    assert texte.startswith("# Ce que couvre le générateur procédural")
    assert "## Les générateurs" in texte and "## Les attendus du programme" in texte
