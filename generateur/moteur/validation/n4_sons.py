"""N4 pour les questions à sons fabriqués (lot 7, étape 7.5 : moteur/sons.py). Les sons sont faits de nombres : N4 les
relit et refait la réponse de son côté (le plus aigu : la plus haute fréquence ; le plus fort : le plus grand volume ; le
plus long : la plus longue durée ; le plus rapide : le plus petit écart entre les battements), sans rien prendre au
générateur. Une question qui annonce des sons et n'en a pas trois, ou des sons trop proches pour être distingués à
l'oreille, reste « à relire »."""

import re

from generateur.moteur.validation.n4_calcul import A_RELIRE, Verdict
from generateur.moteur.validation.n4_numeration import _selon

ENONCE = re.compile(r"^Écoute les trois sons\. Lequel est le plus (aigu|grave|fort|doux|long|court|rapide|lent) \?$")
# la grandeur qui décide, et le sens : le plus aigu, c'est la fréquence la plus grande ; le plus rapide, l'écart le plus petit
CRITERES = {"aigu": ("frequence", max), "grave": ("frequence", min), "fort": ("volume", max), "doux": ("volume", min),
            "long": ("duree", max), "court": ("duree", min), "rapide": ("ecart", min), "lent": ("ecart", max)}
ORDINAUX = {"le premier son": 0, "le deuxième son": 1, "le troisième son": 2}
# deux sons distincts à l'oreille d'un enfant : un rapport d'au moins 1,25 (une tierce majeure, un volume presque
# double, une durée qui change d'un quart)
ECART_MIN = 1.25


def verifier_question(n: int, q: dict) -> Verdict:
    m = ENONCE.match(q["enonce"].replace("’", "'"))
    if not m:
        return Verdict(A_RELIRE)
    sons = q.get("sons")
    if not isinstance(sons, list) or len(sons) != 3:
        return Verdict(A_RELIRE)  # l'énoncé parle de trois sons qui ne sont pas là
    grandeur, choisir = CRITERES[m[1]]
    valeurs = [float(s[grandeur]) for s in sons]
    rangees = sorted(valeurs)
    if min(b / a for a, b in zip(rangees, rangees[1:]) if a > 0) < ECART_MIN:
        return Verdict(A_RELIRE)  # trop proches pour être distingués
    attendu = valeurs.index(choisir(valeurs))
    lues = [ORDINAUX.get(p.strip()) for p in q["propositions"]]
    return _selon(n, q, lues, attendu, f"les sons donnent le {['premier', 'deuxième', 'troisième'][attendu]} son")


def verifier(instance: dict) -> list[Verdict]:
    return [verifier_question(n, q) for n, q in enumerate(instance["questions"], start=1)]
