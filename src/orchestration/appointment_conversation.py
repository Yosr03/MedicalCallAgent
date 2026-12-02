from src.orchestration.exam_conversation_router_v3 import (



    ExamConversationRouterV3



)



from src.appointment.availability import (



    search_dynamic_availability



)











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






    def _process_safety(self, text):

        from src.safety.pre_exam_safety import (

            PreExamSafety, interpret_safety_answer

        )

        from src.safety.multilingual_emergency import (

            detect_multilingual_emergency

        )

        from src.orchestration.confirmation_interruptions import (

            detect_confirmation_interruption

        )



        state = self.router.dialogue.state



        if getattr(self, "_safety_state", None) is not state:

            self._safety_state = state

            self._pre_exam_safety = None

            self._safety_slot = None



        def clear_safety():

            self._pre_exam_safety = None

            self._safety_slot = None

            self.selected_slot = None

            self.available_slots = []



        def handoff(reason):

            clear_safety()

            return self._handoff(reason)



        if state.stage == "human_transfer_required":

            clear_safety()

            return self._process_slot_selection(text)



        if isinstance(text, str) and text.strip():

            emergency = detect_multilingual_emergency(text)



            if emergency.get("emergency_detected"):

                clear_safety()

                return self._process_slot_selection(text)



            interruption = detect_confirmation_interruption(text)



            if interruption["action"] == "human_handoff":

                return handoff("explicit_human_request")



        safety = getattr(self, "_pre_exam_safety", None)



        if safety is not None:

            if (

                not state.confirmed

                or state.stage != "exam_confirmed"

                or not self._safety_slot

                or state.exam.get("exam_id")

                   != self._safety_slot["exam_id"]

            ):

                clear_safety()

                return {

                    "status": "needs_clarification",

                    "reason": "invalid_safety_context",

                    "booking_authorized": False,

                    "automatic_action_allowed": False,

                }



            if safety.status == "safety_script_completed":

                return {

                    "status": "waiting_final_confirmation",

                    "selected_slot": self._safety_slot.copy(),

                    "questionnaire_completed": True,

                    "booking_authorized": False,

                    "automatic_action_allowed": False,

                }



            decision = interpret_safety_answer(text)



            # Only exact questionnaire answers bypass intent routing.

            if decision == "unclear" and isinstance(text, str):

                if self._medical_scope_detected(text):

                    return handoff("medical_scope_safety")



                interruption = detect_confirmation_interruption(text)



                if interruption["action"] == "change_exam":

                    return handoff("exam_change_during_safety")



                if text.strip():

                    prediction = self._process_slot_selection(text)



                    if state.stage == "human_transfer_required":

                        clear_safety()

                        return prediction



            result = safety.process(text)



            if result["status"] == "human_transfer_required":

                return handoff(result["reason"])



            if result["status"] == "safety_script_completed":

                result["status"] = "waiting_final_confirmation"



            self.selected_slot = self._safety_slot.copy()



            return {

                **result,

                "selected_slot": self.selected_slot.copy(),

                "booking_authorized": False,

                "automatic_action_allowed": False,

            }



        result = self._process_slot_selection(text)



        if result.get("status") == "slot_selected":

            self._safety_slot = result["selected_slot"].copy()

            self._pre_exam_safety = PreExamSafety(

                language=state.language

            )



            return {

                **result,

                **self._pre_exam_safety.start(),

                "selected_slot": self._safety_slot.copy(),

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
                (slot_id, exam_id, patient_reference, status)
                VALUES (?, ?, ?, 'confirmed')
                """,
                (
                    slot["slot_id"],
                    slot["exam_id"],
                    patient_reference,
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

        if lexical["label"] == 1 or neural["label"] == 1:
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

        return attach(self._process_booking(text))
