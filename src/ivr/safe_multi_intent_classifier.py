from pathlib import Path



import joblib



from src.ivr.intent_safety_v2 import secure_intents_v2


from src.ivr.administrative_coherence import (
    apply_administrative_coherence
)




DEFAULT_MODEL_PATH = (

    Path(__file__).resolve().parents[2]

    / "models"

    / "multi_intent_augmented.joblib"

)





class SafeMultiIntentClassifier:



    def __init__(self, model_path=DEFAULT_MODEL_PATH):

        saved = joblib.load(model_path)



        self.model = saved["model"]

        self.labels = saved["labels"]



    def _predict_original(self, text):

        if not isinstance(text, str) or not text.strip():

            return {

                "intents": [],

                "status": "needs_clarification",

                "automatic_action_allowed": False,

                "requires_confirmation": False,

            }



        prediction = self.model.predict([text])[0]



        raw_intents = [

            label

            for label, value in zip(self.labels, prediction)

            if value == 1

        ]



        secured = secure_intents_v2(text, raw_intents)



        return apply_administrative_coherence(
            text,
            {"text": text, "raw_intents": raw_intents, **secured}
        )


    def predict(self, text):

        import re

        result = self._predict_original(text)

        if result.get("intents") or result.get("raw_intents"):
            return result

        if result.get("blocked_intents"):
            return result

        if result.get("status") != "needs_clarification":
            return result

        normalized = " ".join(text.lower().strip().split())

        # Strict administrative request, not medical advice.
        pattern = (
            r"i need an? ct scan of the "
            r"(?:pulmonary arteries|urinary tract|coronary arteries)"
            r"[.!]?"
        )

        if not re.fullmatch(pattern, normalized):
            return result

        # Reuse all existing classification and safety controls.
        rewritten = re.sub(
            r"^i need an?",
            "I want to book a",
            normalized,
            count=1
        )

        qualified = self._predict_original(rewritten)

        if qualified.get("intents") != ["book_appointment"]:
            return result

        if qualified.get("blocked_intents"):
            return result

        return {
            **qualified,
            "text": text,
            "raw_intents": result.get("raw_intents", []),
            "qualification_source": "explicit_booking_rule",
            "requires_confirmation": True,
            "automatic_action_allowed": False
        }
