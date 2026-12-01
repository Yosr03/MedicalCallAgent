
import re
import unicodedata


def normalize_text(text):
    text = unicodedata.normalize("NFKD", text.lower())
    return "".join(
        c for c in text
        if not unicodedata.combining(c)
    )


def detect_ambiguity(text):
    """
    Détecte certaines négations et incertitudes.
    Renvoie une raison ou None.
    Ce module est un garde-fou lexical,
    pas une analyse complète du langage.
    """
    text = normalize_text(text)

    patterns = {
        "Négation détectée": [
            r"\bje ne veux pas\b",
            r"\bje veux pas\b",
            r"\bje ne souhaite pas\b",
            r"\bje souhaite pas\b",
        ],
        "Incertitude détectée": [
            r"\bje crois que\b",
            r"\bje pense que\b",
            r"\bpeut etre\b",
            r"\bje ne suis pas sur\b",
            r"\bje sais pas\b",
        ],
        "Correction ou opposition à clarifier": [
            r"\bfinalement\b",
            r"\bplutot\b",
            r"\bpas (?:a )?(?:droite?|gauche)\b",
        ],
    }

    for reason, expressions in patterns.items():
        for expression in expressions:
            if re.search(expression, text):
                return reason

    return None
