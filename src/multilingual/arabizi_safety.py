import re


NEGATION_PATTERNS = [
    r"\bma\s+\w+ch\b",
    r"\bmanhebch\b",
    r"\bman7ebch\b",
    r"\bmoch\b",
    r"\bmouch\b",
    r"\bmech\b",
    r"\bma3adech\b",
    r"\bmaadech\b",
    r"\bma\s+jetnich\b"
]

EMERGENCY_PATTERNS = [
    r"\bma3adech\s+najem\s+netnaffes\b",
    r"\bmaadech\s+najem\s+netnaffes\b",
    r"\bwji3a\s+9wiya\s+fi\s+sadri\b",
    r"\bnzif\s+barcha\b",
    r"\bf9adt\s+el\s+wa3y\b"
]


def check_arabizi_safety(text):
    if not isinstance(text, str) or not text.strip():
        return {
            "safe_for_automatic_translation": False,
            "reason": "empty_text"
        }

    normalized = text.casefold().strip()

    # Une urgence prime sur les autres controles.
    for pattern in EMERGENCY_PATTERNS:
        if re.search(pattern, normalized):
            return {
                "safe_for_automatic_translation": False,
                "reason": "possible_emergency"
            }

    for pattern in NEGATION_PATTERNS:
        if re.search(pattern, normalized):
            return {
                "safe_for_automatic_translation": False,
                "reason": "negation_detected"
            }

    return {
        "safe_for_automatic_translation": True,
        "reason": "no_known_risk_detected"
    }


if __name__ == "__main__":
    examples = [
        "Nheb nfassakh el rendez-vous.",
        "Ma nhebch nfassakh el rendez-vous.",
        "3andi wji3a 9wiya fi sadri.",
        "Ma3adech najem netnaffes.",
        "Mazelt ma jetnich confirmation.",
        "Nheb naamel scanner lel mokh."
    ]

    print("=== CONTROLE DE SECURITE ARABIZI ===")

    for sentence in examples:
        result = check_arabizi_safety(sentence)
        print("\nPhrase :", sentence)
        print("Resultat :", result)
