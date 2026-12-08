from src.orchestration.exam_conversation_router_v3 import (







    ExamConversationRouterV3







)







from src.appointment.availability import (







    search_dynamic_availability







)



























def is_exam_anxiety_only(text):

    import re

    import unicodedata



    if not isinstance(text, str):

        return False



    normalized = "".join(

        c for c in unicodedata.normalize(

            "NFKD", text.casefold()

        )

        if not unicodedata.combining(c)

    )



    normalized = normalized.replace("\u2019", "'")

    normalized = normalized.strip(" .!")

    normalized = " ".join(normalized.split())



    patterns = (

        r"j'ai peur (?:de l'examen|du scanner|"

        r"de l'irm|de la machine|du bruit de la machine)",



        r"je suis (?:inquiet|inquiete|anxieux|anxieuse) "

        r"(?:pour|avant) (?:l'examen|mon examen)",



        r"i am (?:afraid|scared) of "

        r"(?:the exam|the examination|the scanner|"

        r"the machine|the noise of the machine)",



        r"i'm (?:afraid|scared) of "

        r"(?:the exam|the examination|the scanner|"

        r"the machine|the noise of the machine)",



        r"i am (?:worried|anxious|nervous) about "

        r"(?:the exam|my exam|the examination)"

    )



    return any(

        re.fullmatch(pattern, normalized)

        for pattern in patterns

    )







def is_expected_administrative_identity(text, stage):

    import re

    import unicodedata



    if not isinstance(text, str):

        return False



    value = "".join(

        c for c in unicodedata.normalize(

            "NFKD", text.casefold()

        )

        if not unicodedata.combining(c)

    )



    value = value.replace("\u2019", "'")

    value = " ".join(value.strip(" .!").split())



    if "?" in value:

        return False



    # Do not suppress explicit negative sentiment,

    # medical complaints or mixed requests.

    if re.search(

        r"\b(?:"

        r"marre|ridicule|inutile|stupide|"

        r"incompetent|frustration|frustre|"

        r"colere|probleme|urgence|"

        r"respirer|douleur|"

        r"angry|annoyed|frustrated|"

        r"ridiculous|useless|stupid|"

        r"problem|pain|breathe|emergency|"

        r"cancel|annuler|help|aide|"

        r"assistant|human|humain|"

        r"but|mais|and|et|je|vous|tu|il|elle|you|we|they|this|that|oui|non|yes|no|pas|not|never|merci|thanks|scanner|irm|mri|radio|rendez-vous|appointment|comprends|understand|attendre|waiting|nul|nulle|bad|terrible"

        r")\b",

        value

    ):

        return False



    if stage == "name":



        # Require an explicit identity prefix,

        # followed by a plausible short name.

        match = re.fullmatch(

            r"(?:(?:je m'appelle|mon nom est|"

            r"my name is|je suis|i am)\s+)?"

            r"([a-z]+(?:[-'][a-z]+)*"

            r"(?:\s+[a-z]+(?:[-'][a-z]+)*){1,3})",

            value

        )



        return match is not None



    if stage == "age":



        match = re.fullmatch(

            r"(?:(?:j'ai|i am|i'm)\s+)?"

            r"(\d{1,3})"

            r"(?:\s+(?:ans|years old|years))?",

            value

        )



        return (

            match is not None

            and 0 <= int(match.group(1)) <= 120

        )



    return False





class AppointmentConversation(ExamConversationRouterV3):















    def __init__(self, reference=None, db_path=None):







        super().__init__(







            multilingual=True,







            rag_enabled=True,







            multi_intent_enabled=True,







        )







        self.reference = reference







        self.db_path = db_path







        self.available_slots = []















    def _process_availability(self, text):















        # Always execute the existing safety and dialogue flow first.







        result = super().process(text)







        state = self.router.dialogue.state















        self.available_slots = []















        result["booking_authorized"] = False







        result["automatic_action_allowed"] = False















        if state.stage == "human_transfer_required":







            return result















        # Search only after explicit examination confirmation.







        if result.get("status") != "exam_confirmed":







            return result















        if not state.confirmed or state.stage != "exam_confirmed":







            return result















        return self._start_safety_before_availability(result)



    def _search_confirmed_availability(self, result):

        state = self.router.dialogue.state

        self.available_slots = []



        if not state.confirmed or state.stage != "exam_confirmed":

            return self._handoff("invalid_availability_context")



        tasks = [







            task for task in state.pending_tasks







            if task.get("intent") == "book_appointment"







        ]















        if len(tasks) != 1 or any(







            task.get("intent") in {







                "cancel_appointment",







                "reschedule_appointment",







            }







            for task in state.pending_tasks







        ):







            return {







                **result,







                "status": "needs_clarification",







                "reason": "unresolved_booking_context",







            }















        exam_id = state.exam.get("exam_id")







        request = tasks[0].get("request")















        if not exam_id or not request:







            return {







                **result,







                "status": "needs_clarification",







                "reason": "missing_booking_context",







            }
















        # STEP126_RESTORE_TEMPORAL_CONTEXT
        temporal_context = getattr(
            self, "_step126_temporal_context", None
        )

        if temporal_context:
            context_state, preference = temporal_context

            if context_state is state:
                from src.appointment.temporal_constraints import (
                    extract_temporal_constraints
                )

                current_constraints = extract_temporal_constraints(
                    request, reference=self.reference
                )

                if current_constraints["status"] == "no_preference":
                    request = preference["date"]

                    period = preference["period"]

                    if period:
                        request += " " + period

                elif current_constraints["status"] == "parsed":
                    # A newer explicit preference takes priority.
                    # Never overwrite an explicit patient correction.
                    pass

            self._step126_temporal_context = None

        availability = search_dynamic_availability(







            exam_id=exam_id,







            request=request,







            reference=self.reference,







            limit=3,







            db_path=self.db_path,







        )















        self.available_slots = availability["slots"]















        return {







            **result,







            "status": availability["status"],







            "reason": availability["reason"],







            "exam": state.exam.copy(),







            "exam_confirmed": True,







            "availability": availability,







            "available_slots": self.available_slots.copy(),







            "booking_authorized": False,







            "automatic_action_allowed": False,







        }



















    def _process_slot_selection(self, text):





        from src.appointment.slot_selection import (





            select_multilingual_slot





        )





        from src.orchestration.confirmation_interruptions import (





            detect_confirmation_interruption





        )











        state = self.router.dialogue.state











        previous_slots = [





            slot.copy() for slot in self.available_slots





        ]











        previous_exam = state.exam.get("exam_id")





        previous_state = state











        import re











        numeric_ambiguity = (





            isinstance(text, str)





            and re.fullmatch(





                r"[123]\s*(?:or|ou|walla|/|and|et)\s*[123][.!?]?",





                text.strip().lower(),





            )





        )











        if (





            previous_slots





            and state.confirmed





            and state.stage == "exam_confirmed"





            and numeric_ambiguity





        ):





            if not getattr(self, "_slot_ambiguity_seen", False):





                self._slot_ambiguity_seen = True





                self.selected_slot = None











                return {





                    "status": "waiting_slot_selection",





                    "reason": "choose_one_slot_only",





                    "available_slots": previous_slots,





                    "booking_authorized": False,





                    "automatic_action_allowed": False,





                }











        result = self._process_availability(text)











        if result.get("status") == "slots_available":





            self._slot_ambiguity_seen = False





        state = self.router.dialogue.state











        self.selected_slot = None











        if state.stage == "human_transfer_required":





            self.available_slots = []





            return result











        if result.get("status") == "slots_available":





            return result











        if (





            state is not previous_state





            or not state.confirmed





            or state.stage != "exam_confirmed"





            or state.exam.get("exam_id") != previous_exam





            or not previous_slots





        ):





            return result











        if not isinstance(text, str) or not text.strip():





            self.available_slots = previous_slots





            return {





                **result,





                "status": "waiting_slot_selection",





                "available_slots": previous_slots,





            }











        interruption = detect_confirmation_interruption(text)











        if interruption["action"] == "change_exam":





            self.available_slots = []





            return {





                **result,





                "status": "needs_clarification",





                "reason": "exam_change_requires_restart",





            }











        if result.get("status") != "exam_already_confirmed":





            # Preserve proposals during ordinary FAQ interruptions.





            if result.get("status") == "faq_answered":





                self.available_slots = previous_slots











            return result











        selected = select_multilingual_slot(





            text, previous_slots





        )











        if selected is None:





            self.available_slots = previous_slots











            return {





                **result,





                "status": "waiting_slot_selection",





                "reason": "explicit_slot_choice_required",





                "available_slots": previous_slots,





                "booking_authorized": False,





            }











        # Recheck availability before accepting the choice.





        current = search_dynamic_availability(





            exam_id=previous_exam,





            request=selected["start_time"][:10],





            reference=self.reference,





            limit=20,





            db_path=self.db_path,





        )











        valid = any(





            slot == selected





            for slot in current["slots"]





        )











        if not valid:





            self.available_slots = []











            return {





                **result,





                "status": "needs_clarification",





                "reason": "selected_slot_no_longer_available",





                "booking_authorized": False,





            }











        self.selected_slot = selected.copy()





        self.available_slots = []











        return {





            **result,





            "status": "slot_selected",





            "selected_slot": self.selected_slot.copy(),





            "next_step": "pre_exam_safety",





            "booking_authorized": False,





            "automatic_action_allowed": False,





        }













    def _start_safety_before_availability(self, result):

        from src.safety.pre_exam_safety import PreExamSafety



        state = self.router.dialogue.state

        exam_id = state.exam.get("exam_id")



        if not exam_id or not state.confirmed:

            return self._handoff("invalid_safety_context")



        self._safety_state = state

        self._safety_exam_id = exam_id

        self._safety_slot = None

        self.selected_slot = None

        self.available_slots = []



        self._pre_exam_safety = PreExamSafety(

            language=state.language,

            exam=state.exam

        )



        safety_result = self._pre_exam_safety.start()



        if safety_result["status"] == "human_transfer_required":

            return self._handoff(safety_result["reason"])



        return {

            **result,

            **safety_result,

            "booking_authorized": False,

            "automatic_action_allowed": False,

        }



    def _process_safety(self, text):

        from src.safety.pre_exam_safety import interpret_safety_answer

        from src.safety.multilingual_emergency import detect_multilingual_emergency

        from src.orchestration.confirmation_interruptions import detect_confirmation_interruption



        state = self.router.dialogue.state



        def clear_safety():

            self._pre_exam_safety = None

            self._safety_exam_id = None

            self._safety_slot = None

            self.selected_slot = None

            self.available_slots = []



        def handoff(reason):

            clear_safety()

            return self._handoff(reason)



        if getattr(self, "_safety_state", None) is not state:

            clear_safety()

            self._safety_state = state



        if state.stage == "human_transfer_required":

            clear_safety()

            return self._process_slot_selection(text)



        if isinstance(text, str) and text.strip():

            if detect_multilingual_emergency(text).get("emergency_detected"):

                return handoff("emergency_detected")



            action = detect_confirmation_interruption(text)["action"]



            if action == "human_handoff":

                return handoff("explicit_human_request")



            if action == "change_exam" and self._pre_exam_safety is not None:

                return handoff("exam_change_during_safety")



        safety = self._pre_exam_safety



        if safety is None:

            return self._process_slot_selection(text)



        if (

            not state.confirmed

            or state.stage != "exam_confirmed"

            or state.exam.get("exam_id") != self._safety_exam_id

        ):

            return handoff("invalid_safety_context")



        if safety.status != "safety_script_completed":

            decision = interpret_safety_answer(text)



            if decision == "unclear" and isinstance(text, str):

                if self._medical_scope_detected(text):

                    return handoff("medical_scope_safety")



            result = safety.process(text)



            if result["status"] == "human_transfer_required":

                return handoff(result["reason"])



            if result["status"] == "safety_script_completed":

                return self._search_confirmed_availability(result)



            return {

                **result,

                "booking_authorized": False,

                "automatic_action_allowed": False,

            }



        if self._safety_slot is not None:

            return {

                "status": "waiting_final_confirmation",

                "selected_slot": self._safety_slot.copy(),

                "questionnaire_completed": True,

                "booking_authorized": False,

                "automatic_action_allowed": False,

            }



        result = self._process_slot_selection(text)



        if result.get("status") == "slot_selected":

            slot = result["selected_slot"]



            if slot["exam_id"] != self._safety_exam_id:

                return handoff("invalid_safety_slot")



            self._safety_slot = slot.copy()



            return {

                **result,

                "status": "waiting_final_confirmation",

                "questionnaire_completed": True,

                "next_step": "final_confirmation",

                "booking_authorized": False,

                "automatic_action_allowed": False,

            }



        return result









    def _commit_selected_appointment(self, slot):

        import sqlite3

        from pathlib import Path

        from datetime import datetime

        from uuid import uuid4

        from src.appointment.database import DB_PATH



        database = Path(self.db_path or DB_PATH).resolve()



        now = datetime.now().isoformat(timespec="minutes")

        patient_reference = "SIM_" + uuid4().hex[:12]



        connection = None



        try:

            connection = sqlite3.connect(

                database.as_uri() + "?mode=rw",

                uri=True,

                timeout=5,

            )



            connection.execute("PRAGMA foreign_keys = ON")

            connection.execute("BEGIN IMMEDIATE")



            cursor = connection.execute(

                """

                UPDATE slots

                SET status = 'booked'

                WHERE slot_id = ?

                  AND exam_id = ?

                  AND start_time = ?

                  AND end_time = ?

                  AND status = 'available'

                  AND start_time > ?

                """,

                (

                    slot["slot_id"],

                    slot["exam_id"],

                    slot["start_time"],

                    slot["end_time"],

                    now,

                ),

            )



            if cursor.rowcount != 1:

                connection.rollback()



                return {

                    "status": "booking_rejected",

                    "reason": "slot_unavailable",

                    "booking_authorized": False,

                }



            cursor = connection.execute(

                """

                INSERT INTO appointments

                (slot_id, exam_id, patient_reference, patient_name, patient_age, status)

                VALUES (?, ?, ?, ?, ?, 'confirmed')

                """,

                (

                    slot["slot_id"],

                    slot["exam_id"],

                    patient_reference,

                    self._patient_name,

                    self._patient_age,

                ),

            )



            appointment_id = cursor.lastrowid

            connection.commit()



            return {

                "status": "appointment_booked",

                "appointment_id": appointment_id,

                "patient_reference": patient_reference,

                "selected_slot": slot.copy(),

                "booking_authorized": True,

                "booking_completed": True,

                "automatic_action_allowed": False,

            }



        except sqlite3.Error:

            if connection is not None:

                connection.rollback()



            return {

                "status": "booking_failed",

                "reason": "database_error",

                "booking_authorized": False,

            }



        finally:

            if connection is not None:

                connection.close()



    def _process_booking(self, text):

        from src.orchestration.confirmation_interpreter import (

            interpret_confirmation

        )



        state = self.router.dialogue.state



        if getattr(self, "_booking_state", None) is not state:

            self._booking_state = state

            self._booking_result = None

            self._patient_name = None

            self._patient_age = None

            self._patient_attempts = 0

            self._final_confirmation_pending = False

            self._final_confirmation_attempts = 0



        was_pending = self._final_confirmation_pending



        result = self._process_safety(text)



        if state.stage == "human_transfer_required":

            self._final_confirmation_pending = False

            return result



        if self._booking_result is not None:

            return {

                **self._booking_result,

                "status": "appointment_already_booked",

                "booking_authorized": False,

            }



        if result.get("status") != "waiting_final_confirmation":

            self._final_confirmation_pending = False

            return result



        def clear_context():

            self._patient_name = None

            self._patient_age = None

            self._patient_attempts = 0

            self._final_confirmation_pending = False

            self._pre_exam_safety = None

            self._safety_slot = None

            self.selected_slot = None

            self.available_slots = []



        def transfer(reason):

            clear_context()

            return self._handoff(reason)



        slot = getattr(self, "_safety_slot", None)

        safety = getattr(self, "_pre_exam_safety", None)



        if (

            not slot

            or not safety

            or safety.status != "safety_script_completed"

            or not state.confirmed

            or state.stage != "exam_confirmed"

            or state.exam.get("exam_id") != slot["exam_id"]

        ):

            return transfer("invalid_final_confirmation_context")



        import re

        import unicodedata



        def patient_result(status):

            return {

                "status": status,

                "booking_authorized": False,

                "automatic_action_allowed": False,

                "selected_slot": slot.copy(),

            }



        if not was_pending:

            self._final_confirmation_pending = True

            self._patient_name = None

            self._patient_age = None

            self._patient_attempts = 0

            return patient_result("waiting_patient_name")



        if self._medical_scope_detected(text):

            return transfer("medical_scope_patient_collection")



        if self._patient_name is None:

            name = unicodedata.normalize(

                "NFC", text if isinstance(text, str) else ""

            ).strip()



            name = name.replace("\u2019", "'")

            name = name.replace("\u2018", "'")



            name = re.sub(

                r"^(?:bonjour|bonsoir)\s*[,.:]?\s*",

                "", name, flags=re.I

            )



            name = re.sub(

                r"^(?:je\s+m'appelle|mon\s+nom\s+est|"

                r"c'est|je\s+suis|my\s+name\s+is|i\s+am)"

                r"\s*[:,]?\s+",

                "", name, flags=re.I

            )



            name = name.strip(" \t.,!;:")

            name = " ".join(name.split())



            parts = name.split()



            valid = (

                2 <= len(parts) <= 6

                and len(name) <= 100

                and all(

                    all(c.isalpha() or c in "-'\u2019" for c in p)

                    and any(c.isalpha() for c in p)

                    for p in parts

                )

                and not re.search(

                    r"\b(oui|non|yes|no|annuler|urgence|"

                    r"rendez-vous|scanner|radio|irm|"

                    r"secretaire|secr\u00e9taire)\b",

                    name, re.I

                )

            )



            if not valid:

                self._patient_attempts += 1

                if self._patient_attempts >= 2:

                    return transfer("invalid_patient_name")

                return patient_result("waiting_patient_name")



            self._patient_name = name

            self._patient_attempts = 0

            return patient_result("waiting_patient_age")



        if self._patient_age is None:

            answer = (

                text.strip().casefold().rstrip(".!")

                if isinstance(text, str) else ""

            )



            match = re.fullmatch(

                r"(?:(?:j'ai|i am|i'm)\s+)?"

                r"(\d{1,3})(?:\s*(?:ans|years old))?",

                answer

            )



            if not match or not 0 <= int(match.group(1)) <= 120:

                self._patient_attempts += 1

                if self._patient_attempts >= 2:

                    return transfer("invalid_patient_age")

                return patient_result("waiting_patient_age")



            self._patient_age = int(match.group(1))

            self._patient_attempts = 0

            self._final_confirmation_attempts = 0



            return {

                **result,

                "patient_name": self._patient_name,

                "patient_age": self._patient_age,

                "confirmation_required": True,

                "booking_authorized": False,

            }



        result = {

            **result,

            "patient_name": self._patient_name,

            "patient_age": self._patient_age,

        }



        # The safety answer must never also confirm the booking.

        if not was_pending:

            self._final_confirmation_pending = True

            self._final_confirmation_attempts = 0



            return {

                **result,

                "confirmation_required": True,

                "booking_authorized": False,

            }



        if isinstance(text, str) and self._medical_scope_detected(text):

            return transfer("medical_scope_final_confirmation")



        decision = interpret_confirmation(

            text if isinstance(text, str) else ""

        )["decision"]



        if decision == "rejected":

            clear_context()

            self.router.dialogue.reset()



            return {

                "status": "booking_cancelled",

                "booking_authorized": False,

                "automatic_action_allowed": False,

            }



        if decision != "confirmed":

            self._final_confirmation_attempts += 1



            if self._final_confirmation_attempts >= 2:

                return transfer("ambiguous_final_confirmation")



            return {

                **result,

                "reason": "explicit_confirmation_required",

                "booking_authorized": False,

            }



        booking = self._commit_selected_appointment(slot)

        clear_context()



        if booking["status"] == "appointment_booked":

            self._booking_result = booking.copy()

        else:

            self.router.dialogue.reset()



        return booking





    def _frustration_handoff(self, reason):

        self.available_slots = []

        self.selected_slot = None

        self._pre_exam_safety = None

        self._safety_slot = None

        self._final_confirmation_pending = False

        self._frustration_pending = False



        result = self._handoff(reason)



        return {

            **result,
            "reason": reason,

            "booking_authorized": False,

            "automatic_action_allowed": False,

        }



    def process(self, text):

        from concurrent.futures import ThreadPoolExecutor



        from src.frustration.lexical_detector import (

            detect_frustration

        )



        from src.frustration.neural_detector import (

            NeuralFrustrationDetector

        )



        from src.safety.multilingual_emergency import (

            detect_multilingual_emergency

        )



        from src.orchestration.confirmation_interruptions import (

            detect_confirmation_interruption

        )



        from src.orchestration.confirmation_interpreter import (

            interpret_confirmation

        )



        from src.safety.pre_exam_safety import (

            interpret_safety_answer

        )



        state = self.router.dialogue.state



        if getattr(self, "_frustration_state", None) is not state:

            self._frustration_state = state

            self._frustration_pending = False



        if state.stage == "human_transfer_required":

            return self._process_booking(text)



        if not isinstance(text, str) or not text.strip():

            return self._process_booking(text)



        # Absolute priority: emergency and explicit human request.

        if detect_multilingual_emergency(text).get(

            "emergency_detected"

        ):

            return self._frustration_handoff(

                "emergency_detected"

            )



        if detect_confirmation_interruption(text)["action"] == (

            "human_handoff"

        ):

            return self._frustration_handoff(

                "explicit_human_request"

            )



        # Medical safety must not be delayed by frustration handling.

        safety = getattr(self, "_pre_exam_safety", None)



        if self._medical_scope_detected(text):

            return self._frustration_handoff(

                "medical_scope"

            )



        if (

            safety is not None

            and safety.status != "safety_script_completed"

            and interpret_safety_answer(text) == "positive"

        ):

            return self._frustration_handoff(

                "positive_safety_answer"

            )



        try:

            if getattr(self, "_frustration_detector", None) is None:

                self._frustration_detector = (

                    NeuralFrustrationDetector()

                )



            with ThreadPoolExecutor(max_workers=2) as executor:

                future = executor.submit(

                    self._frustration_detector.predict,

                    text,

                )



                lexical = detect_frustration(text)

                neural = future.result()



            if neural["status"] != "success":

                raise RuntimeError("Invalid neural result")



        except Exception:

            return self._frustration_handoff(

                "frustration_detector_unavailable"

            )



        frustration = {

            "lexical_label": lexical["label"],

            "neural_label": neural["label"],

            "score": neural["score"],

            "threshold": neural["threshold"],

            "latency_ms": neural["latency_ms"],

        }



        def attach(result):

            return {

                **result,

                "frustration": frustration,

            }



        # Resolve a previous frustration clarification.

        if self._frustration_pending:

            decision = interpret_confirmation(text)["decision"]



            if decision == "confirmed":

                return attach(

                    self._frustration_handoff(

                        "confirmed_frustration"

                    )

                )



            if decision == "rejected":

                self._frustration_pending = False



                return attach({

                    "status": "resume_dialogue",

                    "reason": "frustration_not_confirmed",

                    "response": (

                        "Merci. Veuillez reprendre votre demande."

                    ),

                    "booking_authorized": False,

                    "automatic_action_allowed": False,

                })



            return attach(

                self._frustration_handoff(

                    "ambiguous_frustration"

                )

            )



        if lexical["label"] == 1 and neural["label"] == 1:

            return attach(

                self._frustration_handoff(

                    "frustration_detected"

                )

            )



        safety_active = (

            getattr(

                getattr(self, "_pre_exam_safety", None),

                "status",

                None

            ) == "waiting_safety_answer"

        )



        if (

            safety_active

            and lexical["label"] == 0

            and neural["label"] == 1

        ):

            print("[SAFETY CONTEXT] Neural frustration signal retained")



            return attach(self._process_booking(text))



        # Preserve the detector signal, but distinguish

        # explicit examination anxiety from bot frustration.

        if (

            lexical["label"] == 0

            and neural["label"] == 1

            and is_exam_anxiety_only(text)

            and not safety_active

            and state.stage in {'waiting_confirmation', 'waiting_patient_name', 'waiting_patient_age', 'waiting_final_confirmation', 'waiting_request'}

        ):

            normalized_anxiety = text.casefold().replace("\u2019", "'").strip()
            language = "en" if normalized_anxiety.startswith(("i am ", "i'm ")) else "fr"



            frustration["context"] = "exam_anxiety_only"



            return attach({

                "status": "needs_clarification",

                "reason": "exam_anxiety_only",

                "response": {

                    "fr": (

                        "Je comprends votre inquietude. "

                        "Vous pouvez demander a parler a notre equipe, "

                        "ou reprendre votre demande."

                    ),

                    "en": (

                        "I understand your concern. "

                        "You can ask to speak to our team, "

                        "or continue your request."

                    )

                }.get(language),

                "response_language": language,

                "administrative_response": True,

                "booking_authorized": False,

                "booking_completed": False,

                "automatic_action_allowed": False

            })



        # Contextual correction of isolated neural

        # false positives. Emergency, medical scope,

        # explicit human requests and safety checks

        # have already been evaluated above.

        admin_context = getattr(

            self, "_admin_dialogue", None

        )



        booking_identity_stage = None

        if (
            getattr(self, "_booking_state", None) is state
            and getattr(
                self, "_final_confirmation_pending", False
            )
        ):
            if getattr(self, "_patient_name", None) is None:
                booking_identity_stage = "name"
            elif getattr(self, "_patient_age", None) is None:
                booking_identity_stage = "age"

        expected_booking_identity = (
            booking_identity_stage is not None
            and not getattr(self, "_frustration_pending", False)
            and lexical["label"] == 0
            and neural["label"] == 1
            and is_expected_administrative_identity(
                text, booking_identity_stage
            )
        )

        expected_identity = expected_booking_identity or (
            admin_context is not None

            and getattr(self, "_admin_state", None) is state

            and not getattr(

                self, "_frustration_pending", False

            )

            and lexical["label"] == 0

            and neural["label"] == 1

            and is_expected_administrative_identity(

                text, admin_context.stage

            )

        )



        # STEP123_EXPECTED_ANATOMICAL_ANSWER
        from src.orchestration.exam_conversation_router_v3 import (
            contextual_mri_request
        )

        pending_mri = getattr(
            self.router, "_pending_generic_mri", None
        )

        if pending_mri is None:
            pending_mri = getattr(
                self, "_pending_generic_mri", None
            )

        expected_anatomy = False

        if (
            pending_mri
            and pending_mri[0] is state
            and lexical["label"] == 0
            and not getattr(self, "_frustration_pending", False)
        ):
            contextual = contextual_mri_request(
                text, pending_mri[1]
            )

            expected_anatomy = bool(
                contextual and contextual[0] == "complete"
            )

        if expected_anatomy:
            expected_identity = True

        if expected_identity:

            frustration["context"] = (

                "expected_administrative_identity"

            )



            print(

                "[FRUSTRATION CONTEXT] "

                "isolated neural alert suppressed "

                "during administrative identity collection"

            )



        if (

            lexical["label"] == 1

            or (

                neural["label"] == 1

                and not expected_identity

            )

        ):

            self._frustration_pending = True



            language = state.language



            questions = {

                "fr": (

                    "Rencontrez-vous des difficultes avec "

                    "notre assistant ?"

                ),

                "en": (

                    "Are you experiencing difficulties "

                    "with our assistant?"

                ),

                "arabizi": (

                    "3andek mochkla m3a assistant mte3na ?"

                ),

            }



            return attach({

                "status": "frustration_clarification",

                "response": questions.get(

                    language, questions["fr"]

                ),

                "booking_authorized": False,

                "automatic_action_allowed": False,

            })





        from src.orchestration.administrative_dialogue import (

            AdministrativeDialogue, detect_action

        )



        if getattr(self, "_admin_state", None) is not state:

            self._admin_state = state

            self._admin_dialogue = AdministrativeDialogue(

                db_path=self.db_path,

                reference=self.reference

            )



        admin = self._admin_dialogue



        if (

            admin.stage is not None

            or (

                state.stage == "waiting_request"

                and not self.clarifier.pending_request

                and detect_action(text) is not None

            )

        ):

            try:

                administrative = admin.process(text)

            except Exception:

                admin.reset()

                return attach(self._frustration_handoff(

                    "administrative_error"

                ))



            if administrative is not None:



                if administrative["status"] == "admin_handoff":

                    return attach(self._frustration_handoff(

                        administrative.get("reason", "administrative_handoff")

                    ))



                return attach(administrative)





        from src.orchestration.availability_dialogue import (

            AvailabilityDialogue,

            detect_availability_request

        )



        if getattr(self, "_availability_state", None) is not state:



            self._availability_state = state



            self._availability_dialogue = AvailabilityDialogue(

                db_path=self.db_path,

                reference=self.reference

            )



        availability = self._availability_dialogue



        if (

            availability.stage is not None

            or (

                state.stage == "waiting_request"

                and not self.clarifier.pending_request

                and not state.pending_intents

                and detect_availability_request(text)

            )

        ):

            try:

                information = availability.process(text)



            except Exception:

                availability.reset()



                return attach(self._frustration_handoff(

                    "availability_error"

                ))



            if information is not None:



                if information["status"] == "availability_handoff":



                    return attach(self._frustration_handoff(

                        "availability_clarification_failed"

                    ))



                return attach(information)



        return attach(self._process_booking(text))
