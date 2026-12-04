"""La politesse autour d'une demande (« Bonjour, je voudrais… Merci ! ») n'est pas son sujet : elle est retirée avant de
chercher la notion et le générateur. Depuis le dialogue en anglais (lot 3), « bonjour » et « merci » sont aussi des
notions : « Bonjour, je voudrais les couleurs en anglais » citait deux générateurs, et partait au modèle."""

import re

SALUT = re.compile(r"^\s*(?:bonjour|bonsoir|salut|coucou|hello)\b(?:[\s,!.:;]*[,!.:;]\s*|\s+(?=(?:je|j'|j’|peux|pourr|pouv|il|fais|un|une|qcm)\b))",
                   re.IGNORECASE)
MERCI = re.compile(r"[\s,.!;]*\b(?:je (?:vous|te) (?:en )?remercie|(?:un grand |mille )?mercis?)"
                   r"(?:\s+(?:d['’]avance|beaucoup|bien|à vous|à toi|pour (?:votre|ton) aide))*[\s,.!;:)]*$", re.IGNORECASE)
# la suite parle de politesse : « bonjour, merci, au revoir en anglais » ne commence pas par un salut à l'application
AUTRE_FORMULE = re.compile(r"\b(?:merci|au revoir|bonsoir|bonne nuit|bonne journée|goodbye|thank you|s'il te plaît)\b", re.IGNORECASE)


def sans_politesse(phrase: str) -> str:
    """« Bonjour, je voudrais un QCM sur les couleurs. Merci ! » → « je voudrais un QCM sur les couleurs »."""
    phrase = MERCI.sub("", phrase or "")
    if (m := SALUT.match(phrase)) and not AUTRE_FORMULE.search(phrase[m.end():]):
        phrase = phrase[m.end():]
    return phrase
