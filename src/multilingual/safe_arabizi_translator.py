try:
    from src.multilingual.arabizi_safety import check_arabizi_safety
    from src.multilingual.arabizi_translator import ArabiziTranslator
except ModuleNotFoundError:
    from arabizi_safety import check_arabizi_safety
    from arabizi_translator import ArabiziTranslator


class SafeArabiziTranslator:
    """Prototype de traduction avec controle prealable."""

    def __init__(self):
        self.translator = ArabiziTranslator()

    def translate(self, text):
        safety = check_arabizi_safety(text)

        if safety["reason"] == "possible_emergency":
            return {
                "original": text,
                "translated": None,
                "status": "emergency_handoff",
                "reason": safety["reason"],
                "automatic_action_allowed": False
            }

        if not safety["safe_for_automatic_translation"]:
            return {
                "original": text,
                "translated": None,
                "status": "needs_clarification",
                "reason": safety["reason"],
                "automatic_action_allowed": False
            }

        result = self.translator.translate(text)

        # Une similarite textuelle ne valide jamais une action.
        result["automatic_action_allowed"] = False

        return result


if __name__ == "__main__":
    translator = SafeArabiziTranslator()

    examples = [
        "Nheb naamel IRM lel rokba.",
        "Ma nhebch nfassakh el rendez-vous.",
        "Mazelt ma jetnich confirmation.",
        "3andi wji3a 9wiya fi sadri.",
        "Nheb naamel scanner lel mokh."
    ]

    print("=== TEST TRADUCTEUR ARABIZI SECURISE ===")

    for sentence in examples:
        result = translator.translate(sentence)

        print("\nPhrase :", sentence)
        print("Statut :", result["status"])
        print("Traduction :", result.get("translated"))
        print(
            "Action automatique autorisee :",
            result["automatic_action_allowed"]
        )
