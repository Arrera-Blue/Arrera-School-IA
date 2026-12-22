"""Ce que couvre le générateur procédural (le mémoire, chapitre 6 : docs/memoire/06-generateur-procedural.md) : les
générateurs, leurs classes, leurs genres et leurs tables relues ; puis, matière par matière et classe par classe, les
attendus du programme officiel (relevés mot pour mot : generateur/programmes/) auxquels un genre de question est rattaché.

« Rattaché » veut dire qu'au moins un genre de question déclare travailler cet attendu (`ATTENDUS` de chaque
générateur) : pas que l'attendu est épuisé. Un attendu « QCM » est un attendu que le relevé juge évaluable par un QCM.

    python -m generateur.outils.couverture [--sortie fichier.md]
"""

import argparse
from collections import defaultdict
from pathlib import Path

import yaml

from generateur import procedural, programmes
from generateur.procedural import tables

NOMS = {"maths": "maths", "francais": "français", "sciences-et-technologie": "sciences et technologie",
        "histoire-geo": "histoire-géographie", "anglais": "anglais"}


def rattaches() -> dict[tuple[str, str], set[str]]:
    """{(matière, classe) : les attendus auxquels au moins un genre de question est rattaché}."""
    resultat = defaultdict(set)
    for module in procedural.notions().values():
        for par_classe in (getattr(module, "ATTENDUS", {}) or {}).values():
            for classe, ids in par_classe.items():
                resultat[(module.MATIERE, classe)].update(ids)
    return resultat


def section_generateurs() -> list[str]:
    lignes = ["| Matière | Générateur | Classes | Genres de questions | Tables | Relues |", "|---|---|---|---|---|---|"]
    total_genres = 0
    for matiere, paquet in procedural.matieres().items():
        for m in paquet.generateurs():
            noms = procedural.tables_du_module(m, toutes=True)
            total_genres += len(m.GENRES)
            # les tables de toutes ses classes ; « non » : celles qu'il lit partout ne sont pas relues (il n'est jamais
            # proposé) ; celles d'une classe (le CM1 et le CM2), dites à part
            communes = tuple(getattr(m, "TABLES", ()) or ())
            relue = "oui" if tables.relues(m.MATIERE, communes) else "**non**"
            if relue == "oui" and not tables.relues(m.MATIERE, tuple(t for t in noms if t not in communes)):
                relue += " (CM1-CM2 : à relire)"
            lignes.append(f"| {NOMS.get(matiere, matiere)} | {m.NOM} | {', '.join(m.NIVEAUX)} | {len(m.GENRES)} | "
                          f"{len(noms) or '— (calculé)'} | {relue if noms else '—'} |")
    toutes = tables.lister()
    lus = [yaml.safe_load(tables.chemin(mat, nom).read_text(encoding="utf-8")) for mat, nom in toutes]
    nombre_relues = sum(tables.relues(mat, (nom,)) for mat, nom in toutes)
    lignes += ["", f"**{len(procedural.notions())} générateurs, {total_genres} genres de questions ; {len(toutes)} tables "
                   f"de référence ({sum(len(d.get('lignes', [])) for d in lus)} lignes), {nombre_relues} relues.** "
                   "Un générateur dont une table n'est pas relue n'est jamais proposé."]
    return lignes


def section_couverture() -> list[str]:
    lies = rattaches()
    lignes = ["| Matière | Classe | Attendus du programme | dont « QCM » | Rattachés à un genre | « QCM » rattachés |",
              "|---|---|---|---|---|---|"]
    totaux = defaultdict(lambda: [0, 0, 0, 0])
    for matiere in procedural.matieres():
        for classe in programmes.NIVEAUX:
            tous = programmes.lister(matiere, classe)
            if not tous:
                continue
            qcm = [a for a in tous if a.qcm]
            lie = lies.get((matiere, classe), set())
            ligne = (len(tous), len(qcm), sum(a.id in lie for a in tous), sum(a.id in lie for a in qcm))
            lignes.append(f"| {NOMS.get(matiere, matiere)} | {classe} | " + " | ".join(map(str, ligne)) + " |")
            groupe = ("le cycle 2 (CP à CE2)" if programmes.cycle(classe) == 2 else
                      "le CM1 et le CM2" if classe in ("CM1", "CM2") else "le collège")
            totaux[groupe] = [t + v for t, v in zip(totaux[groupe], ligne)]
    lignes.append("")
    for groupe, (tous, qcm, lie, qcm_lie) in totaux.items():
        part = f"{round(100 * qcm_lie / qcm)} %" if qcm else "—"
        lignes.append(f"- **Pour {groupe}** : {qcm_lie} attendus « QCM » rattachés sur {qcm} ({part}) ; {lie} sur {tous} "
                      "en comptant tous les attendus.")
    return lignes


def rapport() -> str:
    return "\n".join(["# Ce que couvre le générateur procédural", "",
                      "> Écrit par `python -m generateur.outils.couverture`. « Rattaché » : au moins un genre de question "
                      "déclare travailler l'attendu, pas que l'attendu est épuisé. « QCM » : évaluable par un QCM selon le "
                      "relevé du programme.", "", "## Les générateurs", "", *section_generateurs(), "",
                      "## Les attendus du programme", "", *section_couverture(), ""])


def main() -> None:
    parser = argparse.ArgumentParser(description="Ce que couvre le générateur procédural.")
    parser.add_argument("--sortie", type=Path, help="écrire le rapport dans ce fichier (Markdown)")
    args = parser.parse_args()
    texte = rapport()
    if args.sortie:
        args.sortie.write_text(texte, encoding="utf-8")
        print(f"rapport écrit : {args.sortie}")
    else:
        print(texte)


if __name__ == "__main__":
    main()
