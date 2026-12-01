import re


class LateralityClarification:

    def __init__(self):
        self.pending_request = None

    def start(self, original_request):
        self.pending_request = original_request

        return {
            "status": "waiting_laterality",
            "message": "Is it your right knee or your left knee?",
            "booking_authorized": False,
        }

    def resolve(self, patient_answer):

        if self.pending_request is None:
            return {
                "status": "no_pending_clarification",
                "booking_authorized": False,
            }

        if not isinstance(patient_answer, str):
            return {
                "status": "waiting_laterality",
                "message": "Please specify right or left.",
                "booking_authorized": False,
            }

        text = patient_answer.lower().strip()
        text = re.sub(r"[^\w\s]", " ", text)
        text = re.sub(r"\s+", " ", text).strip()

        right_answers = {
            "limin", "lymin", "ymin", "imin",
            "rokba limin", "rekba limin",
            "el limin", "el ymin"
        }

        left_answers = {
            "lisar", "lissar", "ysar", "isar",
            "rokba lisar", "rekba lisar",
            "el lisar", "el ysar"
        }

        if text in right_answers:
            text = "right"

        elif text in left_answers:
            text = "left"

        allowed_answers = {
            "right", "left",
            "droit", "droite", "gauche",
            "my right knee", "my left knee",
            "right knee", "left knee",
            "genou droit", "genou gauche",
            "le genou droit", "le genou gauche",
            "a droite", "a gauche",
            "à droite", "à gauche"
        }

        if text not in allowed_answers:

            return {
                "status": "waiting_laterality",
                "message": "Please specify only one side: right or left.",
                "booking_authorized": False,
            }

        right = bool(re.search(r"\b(right|droit|droite)\b", text))
        left = bool(re.search(r"\b(left|gauche)\b", text))

        if right == left:
            return {
                "status": "waiting_laterality",
                "message": "Please specify only one side: right or left.",
                "booking_authorized": False,
            }

        side = "right" if right else "left"

        original = self.pending_request.lower()

        # Reconstruction limitee au cas valide :
        # IRM du genou en anglais.
        has_knee = bool(re.search(r"\bknee\b", original))
        has_mri = bool(re.search(r"\bmri\b", original))

        if not (has_knee and has_mri):
            return {
                "status": "waiting_laterality",
                "message": "Please repeat the full examination request.",
                "booking_authorized": False,
            }

        if re.search(
            r"\b(right|left)\b",
            original
        ):

            return {
                "status": "waiting_laterality",
                "message": "Please repeat the full examination request.",
                "booking_authorized": False,
            }

        completed_request = re.sub(
            r"\bknee\b",
            f"{side} knee",
            self.pending_request,
            count=1,
            flags=re.IGNORECASE
        )

        self.pending_request = None

        return {
            "status": "laterality_resolved",
            "laterality": side,
            "completed_request": completed_request,
            "booking_authorized": False,
        }
