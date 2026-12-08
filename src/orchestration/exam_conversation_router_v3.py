import re

from src.orchestration.exam_conversation_router_v2 import (

    ExamConversationRouterV2

)

from src.orchestration.laterality_clarification import (

    LateralityClarification

)

from src.orchestration.confirmation_interruptions import (

    detect_confirmation_interruption

)






# STEP112_5_12_3_CONTEXTUAL_EXAM_CONFIRMATION
def contextual_exam_confirmation(text):
    import re
    import unicodedata

    if not isinstance(text, str) or not text.strip():
        return None

    if any(mark in text for mark in ('?', '"', '\u201c', '\u201d')):
        return None

    value = unicodedata.normalize("NFKD", text.casefold())

    value = "".join(
        c for c in value
        if not unicodedata.combining(c)
    )

    value = re.sub(r"[^\w\s]", " ", value)
    value = " ".join(value.split())

    positive = {
        "oui c est bien cet examen",
        "oui c est le bon examen",
        "oui je confirme cet examen",
        "je confirme cet examen",
        "je confirme l examen",
        "oui c est correct",
        "oui c est exact",
        "oui tout a fait",
        "yes that s correct",
        "yes that is correct",
        "yes that s the right exam",
        "yes that is the right exam",
        "yes i confirm this examination",
        "i confirm this examination",
        "i confirm this exam",
        "yes that s the examination i need"
    }

    negative = {
        "non ce n est pas le bon examen",
        "non ce n est pas cet examen",
        "ce n est pas le bon examen",
        "je ne confirme pas cet examen",
        "non c est incorrect",
        "non ce n est pas correct",
        "no that s not the right exam",
        "no that is not the right exam",
        "that is not the right examination",
        "i do not confirm this examination",
        "i don t confirm this exam",
        "no that s incorrect"
    }

    ambiguous_appointment = {
        "je confirme mon rendez vous",
        "oui je confirme mon rendez vous",
        "je confirme le rendez vous",
        "i confirm my appointment",
        "yes i confirm my appointment",
        "i confirm the appointment"
    }

    if value in positive:
        return "confirmed"

    if value in negative:
        return "rejected"

    if value in ambiguous_appointment:
        return "clarify_exam"

    return None


class ExamConversationRouterV3(ExamConversationRouterV2):



    def __init__(
        self,
        multilingual=False,
        rag_enabled=False,
        multi_intent_enabled=False,
    ):
        super().__init__()
        self.clarifier = LateralityClarification()
        self.multilingual_enabled = multilingual
        self.multilingual_pipeline = None

        if rag_enabled and not multilingual:
            raise ValueError(
                "RAG integration requires multilingual mode"
            )

        if multi_intent_enabled and not (
            multilingual and rag_enabled
        ):
            raise ValueError(
                "Multi-intent integration requires multilingual RAG"
            )

        self.multi_intent_enabled = multi_intent_enabled
        self.separator = None

        if multi_intent_enabled:

            from src.orchestration.multi_intent_separator import (
                MultiIntentSeparator
            )

            self.separator = MultiIntentSeparator()

        self.rag_enabled = rag_enabled
        self.faq_handler = None

        if rag_enabled:

            from src.orchestration.faq_task_handler import (
                FAQTaskHandler
            )

            self.faq_handler = FAQTaskHandler()


        if multilingual:
            from src.multilingual.multilingual_pipeline import (
                MultilingualPipeline
            )

            self.multilingual_pipeline = MultilingualPipeline(
                classifier=self.router.intent_router.classifier
            )



    def _process_legacy(self, text):

        dialogue = self.router.dialogue

        state = dialogue.state



        # Un transfert reste bloquant.

        if state.stage == "human_transfer_required":

            return {

                "status": "human_handoff",

                "handoff_reason": getattr(

                    state, "handoff_reason", "unknown"

                ),

                "booking_authorized": False,

            }



        # Urgence prioritaire a chaque tour.

        if isinstance(text, str) and dialogue.check_emergency(text):

            self.clarifier.pending_request = None

            state.handoff_reason = "emergency"



            return {

                "status": "emergency_handoff",

                "handoff_reason": "emergency",

                "booking_authorized": False,

            }




        # GLOBAL_ML_SAFETY_GUARD
        # Controler les urgences ML dans les etats
        # qui peuvent contourner le routeur d'intentions.

        if (
            isinstance(text, str)
            and text.strip()
            and (
                state.stage in {
                    "waiting_confirmation",
                    "exam_confirmed",
                }
                or self.clarifier.pending_request is not None
            )
        ):

            prediction = (
                self.router.intent_router.classifier.predict(text)
            )

            if (
                prediction.get("status") == "emergency_handoff"
                or "emergency" in prediction.get("intents", [])
            ):

                state.stage = "human_transfer_required"
                state.exam = {}
                state.laterality = None
                state.confirmed = False
                state.handoff_reason = "emergency"

                self.clarifier.pending_request = None

                return {
                    "status": "emergency_handoff",
                    "handoff_reason": "emergency",
                    "booking_authorized": False,
                    "automatic_action_allowed": False,
                }

        # Transfert humain prioritaire dans tous les etats.

        if isinstance(text, str):

            interruption = detect_confirmation_interruption(text)



            if interruption["action"] == "human_handoff":

                state.stage = "human_transfer_required"

                state.exam = {}

                state.laterality = None

                state.confirmed = False

                state.handoff_reason = "human_request"

                self.clarifier.pending_request = None



                return {

                    "status": "human_handoff_requested",

                    "handoff_reason": "human_request",

                    "booking_authorized": False,

                }



        # Clarification de lateralite en cours.

        if self.clarifier.pending_request is not None:



            if isinstance(text, str):

                lowered = text.lower()



                new_exam_requested = (

                    bool(re.search(r"\b(mri|scan)\b", lowered))

                    and bool(re.search(

                        r"\b(instead|actually|change)\b",

                        lowered

                    ))

                )



                if new_exam_requested:

                    self.clarifier.pending_request = None



                    result = self.exam_adapter.process(

                        text,

                        dialogue=dialogue,

                    )



                    if (

                        result.get("status") == "clarification"

                        and result.get("reason")

                        == "Latéralité à préciser"

                    ):

                        return self.clarifier.start(text)



                    return {

                        **result,

                        "booking_authorized": False,

                    }



            resolved = self.clarifier.resolve(text)



            if resolved["status"] != "laterality_resolved":

                return resolved



            result = self.exam_adapter.process(

                resolved["completed_request"],

                dialogue=dialogue,

            )



            return {

                **result,

                "booking_authorized": False,

            }



        # Conserver les autres parcours.

        result = super().process(text)



        if (

            result.get("status") == "clarification"

            and result.get("reason") == "Latéralité à préciser"

        ):

            return self.clarifier.start(text)



        return result



    def _process_before_context_initialization(self, text):

        if self.multi_intent_enabled:

            from src.safety.multilingual_emergency import (
                detect_multilingual_emergency
            )

            state = self.router.dialogue.state

            if (
                state.stage != "human_transfer_required"
                and isinstance(text, str)
                and text.strip()
            ):

                # Emergency retains the highest priority.

                if detect_multilingual_emergency(text)[
                    "emergency_detected"
                ]:
                    return self._handoff("emergency")

                if self._medical_scope_detected(text):
                    return self._handoff("medical_question")

        if not self.multilingual_enabled:
            return self._process_legacy(text)

        result = self._process_multilingual(text)

        if self.rag_enabled:
            return self.faq_handler.process(self, result)

        return result

    def _handoff(self, reason):
        self.router.dialogue.require_human_transfer(reason)
        self.clarifier.pending_request = None

        return {
            "status": (
                "emergency_handoff"
                if reason == "emergency"
                else "human_handoff_requested"
            ),
            "handoff_reason": reason,
            "routes": ["human_handoff"],
            "booking_authorized": False,
            "automatic_action_allowed": False,
        }

    def _context_metadata(self):

        state = self.router.dialogue.state

        return {
            "language": state.language,
            "intents": list(state.pending_intents),
            "pending_intents": list(state.pending_intents),
            "pending_tasks": [
                {
                    key: value
                    for key, value in task.items()
                    if not key.startswith("_")
                }
                for task in state.pending_tasks
            ],
            "normalized_request": state.normalized_request,
            "routes": list(dict.fromkeys(
                task["route"]
                for task in state.pending_tasks
            )),
            "booking_authorized": False,
            "automatic_action_allowed": False,
        }

    def _append_faq(self, normalized, language):

        state = self.router.dialogue.state

        if "ask_information" not in state.pending_intents:
            state.pending_intents.append("ask_information")

        duplicate = any(
            task["intent"] == "ask_information"
            and task["request"].strip().casefold()
            == normalized.strip().casefold()
            for task in state.pending_tasks
        )

        if not duplicate:

            state.pending_tasks.append({
                "intent": "ask_information",
                "route": "faq_flow",
                "status": "pending",
                "request": normalized,
                "language": language,
            })



    def _medical_scope_detected(self, text):

        import re
        import unicodedata

        if not isinstance(text, str):
            return False

        normalized = "".join(
            char
            for char in unicodedata.normalize(
                "NFKD", text.casefold()
            )
            if not unicodedata.combining(char)
        )

        patterns = [
            # English
            r"\b(?:pregnant|pregnancy|pacemaker)\b",
            r"\b(?:allergic|allergy|allergies)\b",
            r"\b(?:contraindications?|side effects?)\b",
            r"\b(?:medical advice|diagnosis)\b",
            r"\b(?:safe for me|dangerous for me)\b",
            r"\b(?:contrast|injection)\b.{0,60}\b(?:safe|risk|dangerous)\b",
            r"\b(?:safe|risk|dangerous)\b.{0,60}\b(?:contrast|injection)\b",

            # French
            r"\b(?:enceinte|grossesse|pacemaker)\b",
            r"\b(?:allergie|allergique|allergies)\b",
            r"\bcontre[- ]?indications?\b",
            r"\beffets? secondaires?\b",
            r"\b(?:avis medical|diagnostic)\b",
            r"\b(?:dangereux|risque)\b.{0,60}\b(?:injection|contraste)\b",
            r"\b(?:injection|contraste)\b.{0,60}\b(?:dangereux|risque)\b",

            # Controlled Tunisian Arabizi
            r"\b(?:7amla|hamla|7amela|hamela)\b",
            r"\b(?:allergie|7assasiya|hassasiya)\b",
            r"\b(?:pacemaker|contre indication)\b",
        ]

        return any(
            re.search(pattern, normalized)
            for pattern in patterns
        )


    def separator_has_boundary(self, text):

        from src.orchestration.multi_intent_separator import (
            SEPARATOR
        )

        return SEPARATOR.search(text) is not None

    def _process_separated_request(
        self, text, normalized, intents, result
    ):

        dialogue = self.router.dialogue
        state = dialogue.state

        separated = self.separator.separate(
            normalized, intents
        )

        status = separated["status"]

        if status == "emergency_handoff":
            return self._handoff("emergency")

        if status == "human_handoff_requested":
            return self._handoff(
                separated.get("reason")
                or "human_request"
            )

        if status != "separated":

            return {
                **result,
                **self._context_metadata(),
                "status": "needs_clarification",
                "reason": separated.get("reason"),
                "separation": separated,
            }

        tasks = separated["tasks"]

        # Preflight all FAQ segments before exam matching.
        # No administrative action is executed here.

        for task in tasks:

            if task["intent"] != "ask_information":
                continue

            document = self.faq_handler.retriever.retrieve(
                task["request"]
            )

            if document["status"] == "emergency_handoff":
                return self._handoff("emergency")

            if document["status"] == "human_transfer":

                return {
                    **self._handoff(
                        document.get("reason")
                        or "faq_outside_scope"
                    ),
                    "faq_results": [document],
                }

            if document["status"] not in {
                "answered",
                "availability_required",
            }:

                return {
                    **result,
                    **self._context_metadata(),
                    "status": "needs_clarification",
                    "reason": "unresolved_faq_segment",
                }

            task["_validated_faq"] = document

        state.language = result.get("language")
        state.patient_request = text
        state.normalized_request = normalized

        state.pending_tasks = [
            {
                **task,
                "language": state.language,
            }
            for task in tasks
        ]

        state.pending_intents = list(dict.fromkeys(
            task["intent"]
            for task in tasks
        ))

        administrative = [
            task for task in state.pending_tasks
            if task["intent"] != "ask_information"
        ]

        output = {
            **result,
            **self._context_metadata(),
            "separation_status": "separated",
            "separation_latency_ms": separated["latency_ms"],
        }

        # Existing appointment actions remain pending.
        # Never cancel, reschedule or book automatically.

        if (
            len(administrative) != 1
            or administrative[0]["intent"]
            != "book_appointment"
        ):

            output["status"] = (
                "confirmation_required"
                if administrative
                else "classified"
            )

            return output

        booking_task = administrative[0]

        booking_request = booking_task["request"]

        state.normalized_request = booking_request
        state.original_request = booking_request

        exam_result = self.exam_adapter.process(
            booking_request,
            dialogue=dialogue,
        )

        if state.stage == "human_transfer_required":
            return self._handoff(
                state.handoff_reason or "emergency"
            )

        if (
            exam_result.get("status") == "clarification"
            and exam_result.get("reason")
            == "Lat\u00e9ralit\u00e9 \u00e0 pr\u00e9ciser"
        ):

            exam_result = self.clarifier.start(
                booking_request
            )

        if state.exam:

            booking_task["exam_id"] = state.exam.get(
                "exam_id"
            )

        output = {
            **output,
            **exam_result,
            **self._context_metadata(),
            "separation_status": "separated",
        }

        return output


    def _process_multilingual(self, text):
        from src.orchestration.intent_router import ROUTES

        dialogue = self.router.dialogue
        state = dialogue.state

        if state.stage == "human_transfer_required":
            return {
                "status": "human_handoff",
                "handoff_reason": state.handoff_reason,
                "booking_authorized": False,
                "automatic_action_allowed": False,
            }

        if not isinstance(text, str) or not text.strip():
            return {
                "status": "needs_clarification",
                "booking_authorized": False,
                "automatic_action_allowed": False,
            }

        if dialogue.check_emergency(text):
            return self._handoff("emergency")

        interruption = detect_confirmation_interruption(text)

        if interruption["action"] == "human_handoff":
            return self._handoff("human_request")

        from src.multilingual.arabizi_medical_normalizer import (
            ArabiziMedicalNormalizer
        )

        safety = ArabiziMedicalNormalizer().normalize(text)

        if safety.get("status") == "emergency_handoff":
            return self._handoff("emergency")

        if safety.get("status") in {
            "human_handoff",
            "human_handoff_requested",
            "human_transfer",
        }:
            return self._handoff("human_request")

        from src.orchestration.confirmation_interpreter import (
            interpret_confirmation
        )


        # Interpret only complete, controlled answers
        # while an examination is awaiting confirmation.
        if (
            state.stage == "waiting_confirmation"
            and state.exam
            and self.clarifier.pending_request is None
        ):
            decision = contextual_exam_confirmation(text)

            if decision is not None:
                # Keep the original utterance for ML safety.
                prediction = (
                    self.router.intent_router.classifier.predict(text)
                )

                if (
                    prediction.get("status") == "emergency_handoff"
                    or "emergency" in prediction.get("intents", [])
                ):
                    return self._handoff("emergency")

                if "human_transfer" in prediction.get("intents", []):
                    return self._handoff("human_request")

                if decision == "clarify_exam":
                    return {
                        **self._context_metadata(),
                        "status": "exam_confirmation_clarification",
                        "reason": "exam_not_appointment_confirmation",
                        "booking_authorized": False,
                        "booking_completed": False,
                        "automatic_action_allowed": False,
                    }

                # Reuse the existing confirmation/rejection flow.
                text = "yes" if decision == "confirmed" else "no"

        contextual = (
            state.stage != "waiting_request"
            or self.clarifier.pending_request is not None
        )

        explicit_confirmation = (
            interpret_confirmation(text)["decision"]
            in {"confirmed", "rejected"}
        )

        # Short confirmations and laterality replies
        # remain in the validated contextual flow.

        recognized_short_faq = (
            self.multi_intent_enabled
            and safety.get("status") == "normalized"
            and safety.get("reason") in {
                "controlled_faq",
                "controlled_faq_alias",
            }
            and bool(safety.get("translated"))
        )

        short_laterality = (
            self.clarifier.pending_request is not None
            and len(text.split()) <= 4
            and not re.search(r"[?]", text)
            and not recognized_short_faq
        )

        if (
            contextual
            and not explicit_confirmation
            and not short_laterality
            and interruption["action"] != "change_exam"
        ):

            # Preserve the existing raw ML safety guard.
            raw_prediction = (
                self.router.intent_router.classifier.predict(text)
            )

            if (
                raw_prediction.get("status") == "emergency_handoff"
                or "emergency" in raw_prediction.get("intents", [])
            ):
                return self._handoff("emergency")

            contextual_result = (
                self.multilingual_pipeline.process(text)
            )

            contextual_intents = contextual_result.get(
                "intents", []
            )

            contextual_status = contextual_result.get("status")

            contextual_normalized = (
                contextual_result.get("normalized_text") or ""
            )

            if (
                contextual_status == "emergency_handoff"
                or "emergency" in contextual_intents
            ):
                return self._handoff("emergency")

            if (
                contextual_status == "human_handoff_requested"
                or "human_transfer" in contextual_intents
            ):
                return self._handoff("human_request")

            if (
                self.multi_intent_enabled
                and contextual_normalized
                and self._medical_scope_detected(
                    contextual_normalized
                )
            ):
                return self._handoff("medical_question")

            if (
                contextual_status == "classified"
                and contextual_intents == ["ask_information"]
                and contextual_result.get("normalized_text")
            ):

                faq_requests = [
                    contextual_result["normalized_text"]
                ]

                if (
                    self.multi_intent_enabled
                    and self.separator_has_boundary(
                        contextual_normalized
                    )
                ):

                    separated = self.separator.separate(
                        contextual_normalized,
                        ["ask_information"],
                    )

                    separation_status = separated.get("status")

                    if separation_status == "emergency_handoff":
                        return self._handoff("emergency")

                    if separation_status == "human_handoff_requested":
                        return self._handoff(
                            separated.get("reason")
                            or "human_request"
                        )

                    if separation_status != "separated":
                        return {
                            **self._context_metadata(),
                            "status": "needs_clarification",
                            "reason": separated.get("reason"),
                            "resume_stage": (
                                "waiting_laterality"
                                if self.clarifier.pending_request
                                is not None
                                else state.stage
                            ),
                        }

                    tasks = separated.get("tasks", [])

                    if not tasks or any(
                        task.get("intent") != "ask_information"
                        for task in tasks
                    ):
                        return {
                            **self._context_metadata(),
                            "status": "needs_clarification",
                            "reason": "invalid_contextual_faq_tasks",
                        }

                    faq_requests = [
                        task["request"]
                        for task in tasks
                    ]

                for question in faq_requests:

                    self._append_faq(
                        question,
                        contextual_result.get("language"),
                    )

                return {
                    **contextual_result,
                    **self._context_metadata(),
                    "status": "faq_pending",
                    "language": contextual_result.get("language") or state.language,
                    "faq_response_language": contextual_result.get("language"),
                    "reason": "contextual_faq_preserved",
                    "resume_stage": (
                        "waiting_laterality"
                        if self.clarifier.pending_request is not None
                        else state.stage
                    ),
                }

            # Do not overwrite an active examination
            # with an unresolved administrative interruption.

            if any(
                intent in {
                    "cancel_appointment",
                    "reschedule_appointment",
                }
                for intent in contextual_intents
            ):

                return {
                    **self._context_metadata(),
                    "status": "needs_clarification",
                    "reason": "administrative_interruption_requires_resolution",
                }

        # Preserve validated contextual behaviour.
        if (
            state.stage != "waiting_request"
            or self.clarifier.pending_request is not None
        ):
            result = self._process_legacy(text)

            if state.stage == "human_transfer_required":
                reason = state.handoff_reason or "emergency"
                return self._handoff(reason)

            status = result.get("status")

            if status == "exam_rejected":

                state.pending_intents = [
                    intent for intent in state.pending_intents
                    if intent != "book_appointment"
                ]

                state.pending_tasks = [
                    task for task in state.pending_tasks
                    if task["intent"] != "book_appointment"
                ]

                state.normalized_request = ""
                state.patient_request = ""
                state.original_request = ""

                self.clarifier.pending_request = None

            elif status in {
                "waiting_confirmation",
                "waiting_laterality",
            }:

                updated_request = (
                    self.clarifier.pending_request
                    if status == "waiting_laterality"
                    else state.original_request
                )

                if updated_request:

                    state.normalized_request = updated_request
                    state.original_request = updated_request

                    for task in state.pending_tasks:

                        if task["intent"] == "book_appointment":

                            task["request"] = updated_request
                            task["status"] = "pending"

                            if state.exam:

                                task["exam_id"] = state.exam.get(
                                    "exam_id"
                                )

                            else:

                                task.pop("exam_id", None)

            elif status == "exam_confirmed":

                for task in state.pending_tasks:

                    if task["intent"] == "book_appointment":

                        task["status"] = "exam_confirmed"
                        task["exam_id"] = state.exam.get(
                            "exam_id"
                        )

            return {
                **result,
                "pending_intents": list(state.pending_intents),
                "pending_tasks": [
                    task.copy()
                    for task in state.pending_tasks
                ],
                "booking_authorized": False,
                "automatic_action_allowed": False,
            }

        # STEP121_CONTEXTUAL_MRI
        if not state.pending_intents and not state.exam:

            pending_mri = getattr(
                self, "_pending_generic_mri", None
            )

            pending_language = (
                pending_mri[1]
                if pending_mri and pending_mri[0] is state
                else None
            )

            mri_action = contextual_mri_request(
                text, pending_language
            )

            if mri_action and mri_action[0] == "clarify":

                state.language = mri_action[1]

                self._pending_generic_mri = (
                    state, state.language
                )

                self._pending_generic_ct_state = None

                return {
                    "status": "needs_clarification",
                    "reason": "ct_region_required",
                    "language": state.language,
                    "booking_authorized": False,
                    "automatic_action_allowed": False,
                }

            if mri_action and mri_action[0] == "complete":

                text = mri_action[1]
                self._pending_generic_mri = None

            elif pending_language:

                self._pending_generic_mri = None

        # STEP111_CONTEXTUAL_CT
        import unicodedata

        request_key = unicodedata.normalize(
            "NFKD", text.casefold()
        )

        request_key = "".join(
            c for c in request_key
            if not unicodedata.combining(c)
        )

        request_key = " ".join(
            request_key.strip().rstrip(".!").split()
        )

        ct_pending = getattr(
            self, "_pending_generic_ct_state", None
        ) is state

        region_replies = {
            "thorax": "I want to book a chest CT scan",
            "le thorax": "I want to book a chest CT scan",
            "thoracique": "I want to book a chest CT scan",
            "chest": "I want to book a chest CT scan",
            "the chest": "I want to book a chest CT scan",
            "abdomen": "I want to book an abdominal CT scan",
            "l'abdomen": "I want to book an abdominal CT scan",
            "abdominal": "I want to book an abdominal CT scan",
            "the abdomen": "I want to book an abdominal CT scan",
        }

        generic_fr = re.fullmatch(
            r"(?:bonjour\s*,?\s*)?"
            r"(?:je voudrais|je souhaite|je veux)"
            r"\s+(?:faire|passer)\s+un\s+scanner",
            request_key
        )

        generic_en = re.fullmatch(
            r"(?:i need|i want|i would like|"
            r"i would like to have|i want to book)"
            r"\s+a\s+ct scan",
            request_key
        )

        if not state.pending_intents and not state.exam:

            if generic_fr or generic_en:

                state.language = "fr" if generic_fr else "en"

                self._pending_generic_ct_state = state

                return {
                    "status": "needs_clarification",
                    "reason": "ct_region_required",
                    "language": state.language,
                    "booking_authorized": False,
                    "automatic_action_allowed": False,
                }

            if ct_pending and request_key in region_replies:

                original_language = state.language

                if request_key in {
                    "thorax", "le thorax", "thoracique"
                }:
                    text = "Je voudrais faire un scanner thoracique"

                elif request_key in {
                    "l'abdomen", "abdominal"
                } or (
                    request_key == "abdomen"
                    and original_language == "fr"
                ):
                    text = "Je voudrais faire un scanner abdominal"

                else:
                    text = region_replies[request_key]

                self._pending_generic_ct_state = None

            elif ct_pending:

                # Do not silently combine arbitrary requests.
                self._pending_generic_ct_state = None

        # New requests use the multilingual pipeline.
        result = self.multilingual_pipeline.process(text)

        status = result.get("status")
        intents = result.get("intents", [])

        if status == "emergency_handoff" or "emergency" in intents:
            return self._handoff("emergency")

        if (
            status == "human_handoff_requested"
            or "human_transfer" in intents
        ):
            return self._handoff("human_request")

        if status not in {
            "classified",
            "confirmation_required",
        }:
            return {
                **result,
                "booking_authorized": False,
                "automatic_action_allowed": False,
            }

        normalized = result.get("normalized_text")

        if not normalized:
            return {
                "status": "needs_clarification",
                "reason": "missing_normalized_request",
                "booking_authorized": False,
                "automatic_action_allowed": False,
            }

        # A precise booking request may complete a pending
        # booking + information request.

        pending_set = set(state.pending_intents)

        if (
            state.stage == "waiting_request"
            and pending_set in (
                {"book_appointment", "ask_information"},
                {"ask_information"},
            )
            and intents == ["book_appointment"]
            and not state.exam
        ):

            exam_result = self.exam_adapter.process(
                normalized,
                dialogue=dialogue,
            )

            if state.stage == "human_transfer_required":
                return self._handoff(
                    state.handoff_reason or "emergency"
                )

            if (
                exam_result.get("status") == "clarification"
                and exam_result.get("reason")
                == "Lat\u00e9ralit\u00e9 \u00e0 pr\u00e9ciser"
            ):

                exam_result = self.clarifier.start(normalized)

            if exam_result.get("status") in {
                "waiting_confirmation",
                "waiting_laterality",
            }:

                state.language = result.get("language")
                state.patient_request = text
                state.normalized_request = normalized
                state.original_request = normalized

                if "book_appointment" not in state.pending_intents:

                    state.pending_intents.append(
                        "book_appointment"
                    )

                if not any(
                    task["intent"] == "book_appointment"
                    for task in state.pending_tasks
                ):

                    state.pending_tasks.append({
                        "intent": "book_appointment",
                        "route": "booking_flow",
                        "status": "pending",
                        "request": normalized,
                    })

                for task in state.pending_tasks:

                    if task["intent"] == "book_appointment":

                        task["request"] = normalized
                        task["status"] = "pending"

                        if state.exam:

                            task["exam_id"] = state.exam.get(
                                "exam_id"
                            )

                        else:

                            task.pop("exam_id", None)

            return {
                **exam_result,
                **self._context_metadata(),
            }

        # A new FAQ may be retained without replacing
        # unresolved administrative requests.

        if (
            state.pending_intents
            and intents == ["ask_information"]
            and status == "classified"
        ):

            self._append_faq(
                normalized,
                result.get("language"),
            )

            return {
                **result,
                **self._context_metadata(),
                "status": "faq_pending",
                "reason": "additional_faq_preserved",
            }

        # Do not overwrite an unresolved administrative request.
        if state.pending_intents:
            return {
                "status": "needs_clarification",
                "reason": "pending_request_requires_resolution",
                "pending_intents": list(state.pending_intents),
                "booking_authorized": False,
                "automatic_action_allowed": False,
            }

        if (
            self.multi_intent_enabled
            and self._medical_scope_detected(normalized)
        ):
            return self._handoff("medical_question")

        if self.multi_intent_enabled and (
            len(intents) > 1
            or (
                intents == ["ask_information"]
                and self.separator_has_boundary(normalized)
            )
        ):

            return self._process_separated_request(
                text, normalized, intents, result
            )

        state.language = result.get("language")
        state.patient_request = text
        state.normalized_request = normalized
        state.pending_intents = list(intents)

        routes = [
            ROUTES[intent]
            for intent in intents
            if intent in ROUTES
        ]

        state.pending_tasks = [
            {
                "intent": intent,
                "route": ROUTES[intent],
                "status": "pending",
                "request": normalized,
            }
            for intent in intents
            if intent in ROUTES
        ]

        metadata = {
            "language": state.language,
            "intents": list(state.pending_intents),
            "pending_intents": list(state.pending_intents),
            "pending_tasks": [
                {
                    key: value
                    for key, value in task.items()
                    if not key.startswith("_")
                }
                for task in state.pending_tasks
            ],
            "normalized_request": normalized,
            "routes": routes,
            "booking_authorized": False,
            "automatic_action_allowed": False,
        }

        # Only an isolated booking request enters matching.
        # Mixed requests are retained without executing actions.
        if intents != ["book_appointment"]:
            return {
                **result,
                **metadata,
            }

        exam_result = self.exam_adapter.process(
            normalized,
            dialogue=dialogue,
        )

        if state.stage == "human_transfer_required":
            return self._handoff(
                state.handoff_reason or "emergency"
            )

        if (
            exam_result.get("status") == "clarification"
            and exam_result.get("reason")
            == "Lat\u00e9ralit\u00e9 \u00e0 pr\u00e9ciser"
        ):
            exam_result = self.clarifier.start(normalized)

        # Release failed isolated requests for clarification.
        if exam_result.get("status") not in {
            "waiting_confirmation",
            "waiting_laterality",
        }:
            state.pending_intents.clear()
            state.pending_tasks.clear()
            metadata["pending_intents"] = []
            metadata["pending_tasks"] = []

        return {
            **exam_result,
            **metadata,
        }


    def process(self, text):
        result = self._process_before_context_initialization(text)

        if (
            self.multi_intent_enabled
            and result.get("status") == "waiting_laterality"
            and self.clarifier.pending_request
        ):
            state = self.router.dialogue.state

            if not state.original_request:
                state.original_request = (
                    self.clarifier.pending_request
                )

        return result

def contextual_mri_request(text, pending_language=None):
    import re
    import unicodedata

    key = unicodedata.normalize("NFKD", text.casefold())
    key = "".join(
        c for c in key
        if not unicodedata.combining(c)
    )
    key = key.replace("\u2019", "'")
    key = " ".join(key.strip(" .!?").split())

    french = re.fullmatch(
        r"(?:bonjour[, ]+)?"
        r"(?:(?:je voudrais|je souhaite|je veux|"
        r"j'aimerais) +)?"
        r"(?:(?:faire|passer) +)?"
        r"(?:une +)?irm",
        key
    )

    english = re.fullmatch(
        r"(?:(?:i need|i want|i would like|"
        r"i would like to have|i want to book) +)?"
        r"(?:an? +)?mri(?: scan)?",
        key
    )

    if french:
        return "clarify", "fr"

    if english:
        return "clarify", "en"

    if pending_language not in {"fr", "en"}:
        return None

    region = re.sub(
        r"^(?:du |de la |de l'|des |"
        r"le |la |les |l'|of the |the )",
        "",
        key
    ).strip()

    regions = {
        "cerveau": ("cerebrale", "brain"),
        "cerebrale": ("cerebrale", "brain"),
        "brain": ("cerebrale", "brain"),
        "genou": ("du genou", "knee"),
        "knee": ("du genou", "knee"),
        "epaule": ("de l'epaule", "shoulder"),
        "shoulder": ("de l'epaule", "shoulder"),
        "abdomen": ("abdominale", "abdomen"),
        "abdominale": ("abdominale", "abdomen"),
        "pelvis": ("pelvienne", "pelvis"),
        "pelvienne": ("pelvienne", "pelvis"),
        "rachis lombaire": ("lombaire", "lumbar spine"),
        "lombaire": ("lombaire", "lumbar spine"),
        "lumbar spine": ("lombaire", "lumbar spine"),
        "rachis cervical": ("cervicale", "cervical spine"),
        "cervical spine": ("cervicale", "cervical spine")
    }

    region = re.sub(
        r"^(?:une irm |irm |an mri |mri )",
        "",
        region
    )
    region = re.sub(
        r"^(?:du |de la |de l'|of the |of |the )",
        "",
        region
    ).strip()

    if region not in regions:
        return None

    fr_region, en_region = regions[region]

    if pending_language == "fr":
        return "complete", "Je voudrais faire une IRM " + fr_region

    return "complete", "I would like to book an MRI of the " + en_region
