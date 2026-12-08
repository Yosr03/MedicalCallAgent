from src.ivr.qualification import (

    get_ivr_message,

    qualify_ivr_choice

)









def detect_pending_booking_abandonment(text):

    import re

    import unicodedata



    if not isinstance(text, str) or "?" in text:

        return None



    normalized = "".join(

        c for c in unicodedata.normalize(

            "NFKD", text.casefold()

        )

        if not unicodedata.combining(c)

    )



    normalized = normalized.replace("\u2019", "'")

    normalized = normalized.strip(" .!")

    normalized = " ".join(normalized.split())



    french = {

        "je voudrais annuler ma demande",

        "je veux annuler ma demande",

        "je souhaite abandonner cette demande",

        "je ne souhaite plus prendre rendez-vous",

        "je ne veux plus prendre rendez-vous",

        "je ne souhaite plus continuer",

        "je voudrais arreter cette reservation"

    }



    english = {

        "i would like to cancel my request",

        "i want to cancel my request",

        "i want to abandon this booking request",

        "i no longer want to book an appointment",

        "i do not want to continue",

        "i don't want to continue",

        "i would like to stop this booking"

    }



    if normalized in french:

        return "fr"



    if normalized in english:

        return "en"



    return None







def normalize_ivr_request(text):

    import re

    import unicodedata



    value = "".join(

        c for c in unicodedata.normalize(

            "NFKD", text.casefold()

        )

        if not unicodedata.combining(c)

    )



    value = re.sub(r"[^a-z0-9\s]", " ", value)



    return " ".join(value.split())





def controlled_ivr_faq(text):



    value = normalize_ivr_request(text)



    aliases = {

        "quand est ce que votre centre est ouvert":

            ("fr", "Quels sont vos horaires d'ouverture ?"),



        "quand votre centre ouvre":

            ("fr", "Quels sont vos horaires d'ouverture ?"),



        "when is your centre open":

            ("en", "What are your opening hours?"),



        "when is your center open":

            ("en", "What are your opening hours?"),



        "quels examens proposez vous":

            ("fr", "Quels types d'examens faites-vous ?"),



        "quels examens faites vous":

            ("fr", "Quels types d'examens faites-vous ?"),



        "quels sont les examens disponibles dans votre centre":

            ("fr", "Quels types d'examens faites-vous ?"),



        "quels sont les examens proposes dans votre centre":

            ("fr", "Quels types d'examens faites-vous ?")

    }



    import re

    french = re.fullmatch(
        r"(?:(?:est ce que) )?"
        r"(?:vous etes|etes vous|vous serez|"
        r"le centre est|votre centre est)"
        r" ouvert(?:e|s|es)?"
        r" (?:le |les )?dimanches?",
        value
    )

    french_short = re.fullmatch(
        r"(?:vous ouvrez|ouvrez vous)"
        r" (?:le |les )?dimanches?",
        value
    )

    english = re.fullmatch(
        r"(?:are you|is your centre|is your center)"
        r" open (?:on )?sundays?",
        value
    )

    english_short = re.fullmatch(
        r"do you open (?:on )?sundays?",
        value
    )

    if french or french_short:
        return (
            "fr",
            "Quels sont vos horaires d'ouverture ?"
        )

    if english or english_short:
        return (
            "en",
            "What are your opening hours?"
        )

    return aliases.get(value)





def _controlled_diagnostic_language_original(text):

    import re



    value = normalize_ivr_request(text)



    french = [

        r"(?:pouvez vous|pourriez vous|peux tu)"

        r" me dire si j ai .+",



        r"(?:pouvez vous|pourriez vous)"

        r" diagnostiquer ma maladie",



        r"quel est mon diagnostic"

    ]



    english = [

        r"(?:can|could|would) you diagnose"

        r" (?:my illness|my condition|me)",



        r"(?:can|could) you tell me if i have .+",



        r"what is my diagnosis"

    ]



    if any(re.fullmatch(p, value) for p in french):

        return "fr"



    if any(re.fullmatch(p, value) for p in english):

        return "en"



    return None




def controlled_diagnostic_language(text):
    import re
    normalized = normalize_ivr_request(text)

    administrative = re.fullmatch(
        r"(?:pouvez vous|pourriez vous|peux tu) "
        r"me dire si j ai "
        r"(?:un rendez vous|un rdv|une reservation)"
        r"(?: confirme[e]?)?",
        normalized
    ) or re.fullmatch(
        r"(?:can|could|would) you tell me if i have "
        r"(?:an appointment|a booking|"
        r"a confirmed appointment|a confirmed booking)",
        normalized
    )

    if administrative:
        return None

    return _controlled_diagnostic_language_original(text)






def _controlled_handoff_language_previous(text):



    value = normalize_ivr_request(text)



    english = {

        "i cannot breathe",

        "i can t breathe",

        "i want to speak to a human",

        "i would like to speak to a human",

        "i want to speak to a human agent",

        "i need to speak to a human",

        "i want to speak to a receptionist"

    }



    french = {

        "je n arrive pas a respirer",

        "je ne peux pas respirer",

        "je voudrais parler a une secretaire",

        "je veux parler a une secretaire",

        "je voudrais parler a un agent humain",

        "je veux parler a un agent humain"

    }



    if value in english:

        return "en"



    if value in french:

        return "fr"



    return None

def explicit_human_language(text):
    import re

    if not isinstance(text, str):
        return None

    value = normalize_ivr_request(text)

    value = re.sub(
        r"^(?:bonjour|bonsoir|hello|hi|please) ",
        "", value
    )

    value = re.sub(
        r" (?:s il vous plait|please|merci|thank you)$",
        "", value
    )

    french = (
        r"(?:(?:je veux|je voudrais|je souhaite|"
        r"j aimerais|puis je|est ce que je peux|"
        r"je peux|je souhaiterais|"
        r"je voudrais bien|"
        r"je souhaite pouvoir|"
        r"pourrais je) )?"
        r"(?:parler|etre transfere|etre transferee) "
        r"(?:a|avec|vers) "
        r"(?:un|une|le|la) "
        r"(?:agent humain|agent|humain|personne|"
        r"secretaire|secretariat|conseiller|"
        r"conseillere|operateur|operatrice)"
    )

    english = (
        r"(?:(?:i want to|i would like to|"
        r"i d like to|i need to|can i|could i|"
        r"may i) )?"
        r"(?:speak|talk) (?:to|with) "
        r"(?:a|an|the) "
        r"(?:human|human agent|real person|"
        r"person|receptionist|secretary|"
        r"operator|agent)"
    )

    english_transfer = (
        r"(?:(?:can you|could you|would you) )?"
        r"(?:transfer|connect|put) me "
        r"(?:through )?(?:to|with) "
        r"(?:a|an|the) "
        r"(?:human|human agent|real person|"
        r"person|receptionist|operator|agent)"
    )

    if re.fullmatch(french, value):
        return "fr"

    if (
        re.fullmatch(english, value)
        or re.fullmatch(english_transfer, value)
    ):
        return "en"

    return None


def controlled_handoff_language(text):
    return (
        explicit_human_language(text)
        or _controlled_handoff_language_previous(text)
    )


def short_ivr_clarification(language):
    messages = {
        "fr": (
            "Pouvez-vous preciser votre demande ? "
            "Rendez-vous, information ou agent humain ?"
        ),
        "en": (
            "Could you clarify your request? "
            "Appointment, information or human agent?"
        ),
        "arabizi": get_ivr_message("arabizi")
    }

    return messages.get(language, messages["fr"])





class IVRConversation:



    def __init__(self, agent=None, language="fr"):

        if agent is None:

            from src.orchestration.llm_appointment_conversation import (

                LLMAppointmentConversation

            )

            agent = LLMAppointmentConversation()



        self.agent = agent

        self.language = language

        self.branch = None

        self.invalid_choices = 0



    def start(self):

        self.language = "fr"

        self._additional_help = False

        self._continuing_call = False

        self._call_ended = False

        self.agent.router.dialogue.reset()

        self.agent.clarifier.pending_request = None

        self.branch = None

        self.invalid_choices = 0



        return {

            "status": "waiting_ivr_choice",

            "response": {

                "fr": (

                    "Bonjour, bienvenue au centre d'imagerie "

                    "m\u00e9dicale Imago Sant\u00e9. "

                    "Comment puis-je vous aider aujourd'hui ?"

                ),

                "en": (

                    "Hello, welcome to Imago Sante medical imaging centre. "

                    "How can I help you today?"

                ),

                "arabizi": (

                    "Aslema, marhba bik fi Imago Sante. "

                    "Kifech najjem n3awnek elyoum?"

                )

            }.get(self.language, get_ivr_message(self.language)),

            "llm_calls_this_turn": 0,

            "booking_authorized": False

        }



    def process(self, text):





        import re

        import unicodedata



        human_text = "".join(

            c for c in unicodedata.normalize(

                "NFKD", text.casefold()

            )

            if not unicodedata.combining(c)

        )



        human_text = " ".join(

            human_text.replace("\u2019", "'").split()

        ).strip(" .!?")



        explicit_human = re.fullmatch(

            r"(?:(?:bonjour|bonsoir)[, ]+)?"

            r"(?:(?:je veux|je voudrais|je souhaite|"

            r"j'aimerais|puis-je|est-ce que je peux)"

            r"\s+)?"

            r"(?:parler|etre transfere|etre transferee)"

            r"\s+(?:a|avec|vers)\s+"

            r"(?:un|une|le|la)\s+"

            r"(?:secretaire|secretariat|agent humain|"

            r"conseiller|personne)"

            r"(?:\s+s'il vous plait)?",

            human_text

        )



        # Preserve the active language for known

        # bilingual emergency and human requests.

        if (

            not getattr(self, "_call_ended", False)

            and self.branch != "human_transfer"

        ):

            handoff_language = controlled_handoff_language(text)



            if handoff_language:

                self.language = handoff_language




        if not getattr(self, "_call_ended", False):
            explicit_language = explicit_human_language(text)

            if explicit_language or explicit_human:
                from src.safety.multilingual_emergency import (
                    detect_multilingual_emergency
                )

                if explicit_language:
                    self.language = explicit_language

                reason = (
                    "emergency"
                    if detect_multilingual_emergency(text)[
                        "emergency_detected"
                    ]
                    else "explicit_human_request"
                )

                return self._handoff(reason)



        if self.branch == "human_transfer":

            return self._handoff("previous_handoff")



        import re

        import unicodedata



        if getattr(self, "_call_ended", False):

            return {

                "status": "call_ended",

                "response": {

                    "fr": "Au revoir et a bientot.",

                    "en": "Goodbye and see you soon.",

                    "arabizi": "Beslema."

                }.get(self.language, "Au revoir."),

                "response_language": self.language,

                "booking_authorized": False,

                "booking_completed": False,

                "llm_calls_this_turn": 0

            }



        from src.safety.multilingual_emergency import (

            detect_multilingual_emergency

        )

        from src.orchestration.confirmation_interruptions import (

            detect_confirmation_interruption

        )



        if detect_multilingual_emergency(text)["emergency_detected"]:

            return self._handoff("emergency")



        if detect_confirmation_interruption(text)["action"] == "human_handoff":

            return self._handoff("explicit_human_request")



        diagnostic_language = controlled_diagnostic_language(text)



        if diagnostic_language:

            self.language = diagnostic_language

            return self._handoff("medical_scope_diagnostic")



        if getattr(self, "_additional_help", False):

            from src.safety.multilingual_emergency import (

                detect_multilingual_emergency

            )

            from src.orchestration.confirmation_interruptions import (

                detect_confirmation_interruption

            )



            if (

                detect_multilingual_emergency(text)["emergency_detected"]

                or detect_confirmation_interruption(text)["action"]

                == "human_handoff"

            ):

                return self._handoff("safety_request")



            answer = unicodedata.normalize("NFKD", text.casefold())

            answer = "".join(

                c for c in answer

                if not unicodedata.combining(c)

            )

            answer = answer.replace("\u2019", "'")

            answer = re.sub(r"[.,!;:]", " ", answer)

            answer = " ".join(answer.split())



            negative = {

                "non", "non merci", "non c'est tout",

                "non merci c'est tout", "c'est tout",

                "non je vous remercie", "non pas besoin",

                "merci au revoir", "au revoir",

                "no", "no thanks", "no thank you",

                "le", "le merci"

            }



            positive = {

                "oui", "oui merci", "oui s'il vous plait",

                "oui bien sur", "yes", "yes please", "ey"

            }



            self._additional_help = False





            farewell = answer.strip(" .!?")

            farewell = farewell.replace("'", " ")

            farewell = re.sub(r"[,;:.!?]+", " ", farewell)

            farewell = " ".join(farewell.split())



            natural_negative = bool(re.fullmatch(

                r"(?:non|no|le|la)"

                r"(?:\s+(?:merci(?: beaucoup)?|"

                r"thank you|thanks|"

                r"c est tout|"

                r"je vous remercie|"

                r"je n ai besoin de rien d autre|"

                r"je n ai plus besoin de rien|"

                r"je n ai pas d autres questions|"

                r"je n ai rien d autre a demander|"

                r"je n ai pas besoin d autre chose|"

                r"pas besoin|"

                r"rien d autre|"

                r"bonne journee|bonne soiree|"

                r"au revoir|a bientot|"

                r"that s all|nothing else|"

                r"have a nice day|goodbye|"

                r"3aychek|barakallah fik|"

                r"beslema|besslema|"

                r"ma fama chay e5er))*",

                farewell

            ))



            natural_goodbye = bool(re.fullmatch(

                r"(?:(?:merci(?: beaucoup)?|"

                r"je vous remercie|thank you|thanks|"

                r"3aychek)\s+)?"

                r"(?:bonne journee|bonne soiree|"

                r"au revoir|a bientot|"

                r"goodbye|have a nice day|"

                r"beslema|besslema)"

                r"(?:\s+(?:au revoir|a bientot|goodbye|"

                r"bonne journee|merci))*",

                farewell

            ))



            if answer in negative or natural_negative or natural_goodbye:

                self._call_ended = True

                return {

                    "status": "call_ended",



                    "response": {

                        "fr": (

                            "Je vous en prie. Merci d'avoir contact\u00e9 "

                            "Imago Sant\u00e9. Bonne journ\u00e9e et au revoir !"

                        ),

                        "en": (

                            "Thank you for contacting Imago Sante. "

                            "Have a wonderful day. Goodbye!"

                        ),

                        "arabizi": (

                            "3aychek, nharek zin. Beslema!"

                        )

                    }.get(self.language, "Au revoir."),

                    "response_language": self.language,

                    "booking_authorized": False,

                    "booking_completed": False,

                    "llm_calls_this_turn": 0

                }



            self.agent.router.dialogue.reset()

            self.agent.clarifier.pending_request = None



            for attribute in (

                "_admin_dialogue",

                "_availability_dialogue"

            ):

                dialogue = getattr(self.agent, attribute, None)



                if dialogue is not None:

                    dialogue.reset()



            self.agent._frustration_pending = False



            self.branch = None

            self.invalid_choices = 0

            self._continuing_call = True



            if answer in positive:

                return {

                    "status": "waiting_additional_request",

                    "response": {

                        "fr": (

                            "Bien s\u00fbr, je vous \u00e9coute. "

                            "Comment puis-je vous aider ?"

                        ),

                        "en": (

                            "Of course. How can I help you?"

                        ),

                        "arabizi": (

                            "Ey, netfadhel. Kifech najjem n3awnek?"

                        )

                    }[self.language],

                    "response_language": self.language,

                    "booking_authorized": False,

                    "booking_completed": False,

                    "llm_calls_this_turn": 0

                }







        from src.safety.multilingual_emergency import (

            detect_multilingual_emergency

        )

        from src.orchestration.confirmation_interruptions import (

            detect_confirmation_interruption

        )



        if detect_multilingual_emergency(text)["emergency_detected"]:

            return self._handoff("emergency")



        if detect_confirmation_interruption(text)["action"] == "human_handoff":

            return self._handoff("explicit_human_request")



        # This block is after emergency and human

        # transfer checks, before administrative routing.

        state = self.agent.router.dialogue.state



        abandonment_language = (

            detect_pending_booking_abandonment(text)

        )



        if (

            abandonment_language

            and self.branch == "new_appointment"

            and state.stage in {

                "waiting_request",

                "waiting_confirmation",

                "waiting_laterality",

                "waiting_slot_selection",

                "waiting_patient_name",

                "waiting_patient_age",

                "waiting_final_confirmation"

            }

        ):

            self.language = abandonment_language



            # End the pending call without touching SQLite.

            # No existing appointment is cancelled.

            self._call_ended = True

            self._additional_help = False



            return {

                "status": "call_ended",

                "reason": "pending_booking_abandoned",

                "response": {

                    "fr": (

                        "Votre demande en cours est abandonnee. "

                        "Merci et au revoir."

                    ),

                    "en": (

                        "Your current booking request has "

                        "been abandoned. Thank you and goodbye."

                    )

                }[self.language],

                "response_language": self.language,

                "booking_authorized": False,

                "booking_completed": False,

                "automatic_action_allowed": False,

                "llm_calls_this_turn": 0

            }



        # STEP121_FINAL_MRI_CONTEXT
        from src.orchestration.exam_conversation_router_v3 import (
            contextual_mri_request
        )

        router = self.agent.router
        pending = getattr(router, "_pending_generic_mri", None)

        pending_language = (
            pending[1]
            if pending and pending[0] is state
            else None
        )

        if (
            self.branch in {None, "new_appointment"}
            and state.stage == "waiting_request"
            and not state.exam
            and not state.pending_intents
        ):
            mri = contextual_mri_request(
                text, pending_language
            )

            if mri and mri[0] == "clarify":
                self.language = mri[1]
                self.branch = "new_appointment"

            elif mri and mri[0] == "complete":
                self.language = pending_language
                self.branch = "new_appointment"
                text = mri[1]
                router._pending_generic_mri = None


        # STEP125_CONTROLLED_COMPOUND_DISPATCH

        if (
            self.branch in {None, "general_information"}
            and state.stage == "waiting_request"
            and not state.exam
            and not state.pending_intents
            and not self.agent.clarifier.pending_request
        ):
            compound = split_controlled_compound_request(text)

            if compound:
                self.language = compound["language"]
                self.branch = "general_information"

                answers = []
                total_calls = 0
                faq_success = True

                for question in compound["faq"]:

                    faq_result = self.agent.process(question)

                    total_calls += int(
                        faq_result.get("llm_calls_this_turn") or 0
                    )

                    if (
                        faq_result.get("handoff_reason")
                        or "handoff" in faq_result.get("status", "")
                        or self.agent.router.dialogue.state.stage
                        == "human_transfer_required"
                    ):
                        self.branch = "human_transfer"
                        return {
                            **faq_result,
                            "llm_calls_this_turn": total_calls
                        }

                    if (
                        faq_result.get("status") != "faq_answered"
                        or not faq_result.get("response")
                        or total_calls > 0
                    ):
                        faq_success = False
                        break

                    answers.append(faq_result["response"])

                if not faq_success:
                    return {
                        **faq_result,
                        "llm_calls_this_turn": total_calls,
                        "booking_authorized": False,
                        "automatic_action_allowed": False
                    }

                if compound["booking"]:
                    self.branch = "new_appointment"
                    self._additional_help = False

                    booking_result = self.process(
                        compound["booking"]
                    )

                    total_calls += int(
                        booking_result.get(
                            "llm_calls_this_turn"
                        ) or 0
                    )

                    if (
                        booking_result.get("handoff_reason")
                        or "handoff" in booking_result.get("status", "")
                    ):
                        return booking_result

                    return {
                        **booking_result,
                        "response": " ".join(
                            answers + [
                                booking_result.get("response", "")
                            ]
                        ),
                        "multi_intent_processed": True,
                        "llm_calls_this_turn": total_calls,
                        "booking_authorized": False,
                        "automatic_action_allowed": False
                    }

                self._additional_help = True

                closing = (
                    " Is there anything else I can help you with?"
                    if self.language == "en"
                    else " Puis-je vous aider pour autre chose ?"
                )

                return {
                    "status": "waiting_additional_help",
                    "response": " ".join(answers) + closing,
                    "response_language": self.language,
                    "ivr_branch": self.branch,
                    "multi_intent_processed": True,
                    "llm_calls_this_turn": total_calls,
                    "booking_authorized": False,
                    "booking_completed": False,
                    "automatic_action_allowed": False
                }


        # STEP126_TEMPORAL_BOOKING_CONTEXT
        if (
            self.branch in {None, "new_appointment"}
            and state.stage == "waiting_request"
            and not state.exam
            and not state.pending_intents
            and not self.agent.clarifier.pending_request
            and not getattr(self.agent, "_frustration_pending", False)
        ):
            temporal_booking = parse_booking_before_exam(
                text,
                reference=getattr(self.agent, "reference", None)
            )

            if temporal_booking:
                self.language = temporal_booking["language"]
                self.branch = "new_appointment"
                self.invalid_choices = 0
                state.language = self.language

                self.agent._step126_temporal_context = (
                    state, temporal_booking
                )

                from datetime import date

                day = date.fromisoformat(
                    temporal_booking["date"]
                )

                weekdays_fr = [
                    "lundi", "mardi", "mercredi",
                    "jeudi", "vendredi", "samedi", "dimanche"
                ]

                months_fr = [
                    "janvier", "fevrier", "mars", "avril",
                    "mai", "juin", "juillet", "aout",
                    "septembre", "octobre", "novembre",
                    "decembre"
                ]

                weekdays_en = [
                    "Monday", "Tuesday", "Wednesday",
                    "Thursday", "Friday", "Saturday", "Sunday"
                ]

                months_en = [
                    "January", "February", "March", "April",
                    "May", "June", "July", "August",
                    "September", "October", "November", "December"
                ]

                period = temporal_booking["period"]

                if self.language == "fr":
                    day_label = (
                        weekdays_fr[day.weekday()] + " "
                        + str(day.day) + " "
                        + months_fr[day.month - 1]
                    )

                    period_label = {
                        "morning": " le matin",
                        "afternoon": " l'apres-midi",
                        "evening": " le soir",
                        None: ""
                    }[period]

                    response = (
                        "D'accord, pour " + day_label
                        + period_label
                        + ". Quel type d'examen souhaitez-vous effectuer ?"
                    )

                else:
                    day_label = (
                        weekdays_en[day.weekday()] + ", "
                        + months_en[day.month - 1] + " "
                        + str(day.day)
                    )

                    period_label = {
                        "morning": " in the morning",
                        "afternoon": " in the afternoon",
                        "evening": " in the evening",
                        None: ""
                    }[period]

                    response = (
                        "Of course, for " + day_label
                        + period_label
                        + ". Which examination would you like to book?"
                    )

                return {
                    "status": "ivr_qualified",
                    "response": response,
                    "response_language": self.language,
                    "ivr_branch": self.branch,
                    "temporal_constraints": temporal_booking["constraints"],
                    "llm_calls_this_turn": 0,
                    "booking_authorized": False,
                    "booking_completed": False,
                    "automatic_action_allowed": False
                }

        # Controlled FAQ aliases must be resolved

        # before availability detection and IVR menus.

        if self.branch is None:

            controlled_faq = controlled_ivr_faq(text)



            if controlled_faq is not None:

                self.language, text = controlled_faq

                self.branch = "general_information"



        from src.orchestration.administrative_dialogue import detect_action





        from src.orchestration.availability_dialogue import (

            detect_availability_request

        )



        if (

            self.branch is None

            and detect_availability_request(text)

        ):

            self.branch = "general_information"



        if self.branch is None and detect_action(text):

            self.branch = "existing_appointment"





        # Recognize direct French questions and human requests.

        import re

        import unicodedata



        direct_text = "".join(

            c for c in unicodedata.normalize(

                "NFKD", text.casefold()

            )

            if not unicodedata.combining(c)

        )



        direct_text = direct_text.replace("\u2019", "'")

        direct_text = " ".join(direct_text.split())



        if self.branch is None:



            direct_faq = bool(re.search(

                r"^(?:quels? sont|quelles? sont|"

                r"quelle est|ou se trouve|"

                r"ou etes-vous|a quelle heure|"

                r"est-ce que vous etes ouvert)\b",

                direct_text

            )) and bool(re.search(

                r"\b(?:horaires?|adresse|centre|"

                r"ouvert|ouverts|ouverture|"

                r"fermeture|parking|stationnement)\b",

                direct_text

            ))



            if direct_faq:

                self.branch = "general_information"




        # STEP112_INITIAL_IVR_FR_EN
        from src.orchestration.appointment_conversation import (
            is_exam_anxiety_only
        )

        if self.branch is None and is_exam_anxiety_only(text):
            result = self.agent.process(text)

            if result.get("response_language") in {"fr", "en"}:
                self.language = result["response_language"]

            if (
                self.agent.router.dialogue.state.stage
                == "human_transfer_required"
            ):
                self.branch = "human_transfer"

            if result.get("reason") == "exam_anxiety_only":
                self.invalid_choices = 0

            return {
                **result,
                "booking_authorized": False,
                "automatic_action_allowed": False
            }

        if self.branch is None:
            generic_booking = normalize_ivr_request(text)

            if generic_booking in {
                "i would like to book an appointment",
                "i want to book an appointment",
                "i need an appointment",
                "i would like to make an appointment",
                "i want to make an appointment",
                "i would like to schedule an appointment"
            }:
                self.language = "en"
                self.branch = "new_appointment"
                self.invalid_choices = 0

                self.agent.router.dialogue.state.language = "en"

                return {
                    "status": "ivr_qualified",
                    "response": (
                        "Of course. Which examination would "
                        "you like to book?"
                    ),
                    "response_language": "en",
                    "ivr_branch": "new_appointment",
                    "llm_calls_this_turn": 0,
                    "booking_authorized": False,
                    "booking_completed": False,
                    "automatic_action_allowed": False
                }

        if self.branch is None:



            choice = qualify_ivr_choice(text)



            if (

                getattr(self, "_continuing_call", False)

                and choice["reason"] == "unrecognized_choice"

                and self.invalid_choices == 0

            ):

                # Let the existing multilingual agent classify

                # the new request instead of repeating the IVR.

                choice = {

                    **choice,

                    "branch": "general_information",

                    "reason": "natural_detailed_request"

                }



            if choice["reason"] in (

                "unrecognized_choice", "empty_choice"

            ):

                self.invalid_choices += 1



                if self.invalid_choices < 2:

                    return {

                        "status": "waiting_ivr_choice",

                        "response": (

                            short_ivr_clarification(self.language)

                        ),

                        "llm_calls_this_turn": 0,

                        "booking_authorized": False,

                        "booking_completed": False

                    }



            self.branch = choice["branch"]



            if self.branch == "human_transfer":

                return self._handoff(choice["reason"])



            if choice["reason"] != "natural_detailed_request":

                prompts = {

                    "new_appointment": {

                        "fr": "Bien s\u00fbr. Pour quel examen souhaitez-vous prendre rendez-vous ?",

                        "en": "Which examination would you like to book?",

                        "arabizi": "Chneya el examen elli t7eb ta3mlou ?"

                    },

                    "existing_appointment": {

                        "fr": "Bien s\u00fbr. Comment puis-je vous aider concernant votre rendez-vous ?",

                        "en": "How can we help with your existing appointment?",

                        "arabizi": "Chneya t7eb ta3mel bel rendez-vous mte3ek ?"

                    },

                    "general_information": {

                        "fr": "Bien s\u00fbr, je vous \u00e9coute.",

                        "en": "What information would you like?",

                        "arabizi": "Chneya t7eb ta3ref ?"

                    }

                }



                messages = prompts[self.branch]



                return {

                    "status": "ivr_qualified",

                    "branch": self.branch,

                    "response": messages.get(

                        self.language, messages["fr"]

                    ),

                    "response_language": self.language,

                    "llm_calls_this_turn": 0,

                    "booking_authorized": False

                }



        pipeline = getattr(

            self.agent, "multilingual_pipeline", None

        )



        if pipeline is None:

            result = self.agent.process(text)

        else:

            previous_context = getattr(

                pipeline, "_ivr_booking_context", False

            )



            pipeline._ivr_booking_context = (

                self.branch == "new_appointment"

                and self.agent.router.dialogue.state.stage

                == "waiting_request"

                and not self.agent.clarifier.pending_request

                and not self.agent.router.dialogue.state.pending_intents

            )



            try:

                result = self.agent.process(text)

            finally:

                pipeline._ivr_booking_context = previous_context





        detected_language = result.get("response_language")



        if detected_language in {"fr", "en", "arabizi"}:

            self.language = detected_language



        if self.agent.router.dialogue.state.stage == "human_transfer_required":

            self.branch = "human_transfer"



        if (
            result.get("status") == "faq_answered"
            and self.branch == "new_appointment"
            and result.get("resume_stage") in {
                "waiting_confirmation",
                "waiting_laterality",
                "waiting_slot_selection",
                "waiting_patient_name",
                "waiting_patient_age",
                "waiting_final_confirmation",
            }
        ):
            self._additional_help = False

            resume_message = (
                " Please continue with your pending appointment request."
                if self.language == "en"
                else " Reprenons votre demande de rendez-vous en cours."
            )

            booking_language = self.agent.router.dialogue.state.language

            if booking_language in {"fr", "en"}:
                self.language = booking_language
            return {
                **result,
                "response": result.get("response", "") + resume_message,
                "booking_authorized": False,
                "automatic_action_allowed": False,
            }

        if (

            self.branch != "human_transfer"

            and (

                result.get("status") in {

                    "faq_answered",

                    "appointment_cancelled",

                    "appointment_rescheduled",

                    "admin_operation_abandoned",

                    "availability_answered"

                }

                or (

                    result.get("status") == "appointment_booked"

                    and result.get("booking_completed") is True

                    and result.get("appointment_id")

                )

            )

            and result.get("response")

        ):

            self._additional_help = True



            result = {

                **result,

                "status": "waiting_additional_help",

                "response": (

                    result["response"]

                    + {

                        "fr": (

                            " Merci pour votre confiance. "

                            "Puis-je vous aider pour autre chose ?"

                        ),

                        "en": (

                            " Thank you. "

                            "Is there anything else I can help you with?"

                        ),

                        "arabizi": (

                            " 3aychek. "

                            "Fama haja o5ra najjem n3awnek fiha?"

                        )

                    }[self.language]

                ),

                "booking_authorized": False

            }



        return {

            **result,

            "response_language": self.language,

            "ivr_branch": self.branch

        }



    def _handoff(self, reason):



        self.branch = "human_transfer"



        self.agent.router.dialogue.require_human_transfer(reason)



        messages = {

            "fr": "Votre demande n\u00e9cessite l'intervention d'un membre de notre \u00e9quipe.",

            "en": "Your request requires a human agent.",

            "arabizi": "Talbek yesta7a9 intervention mta3 agent."

        }



        return {

            "status": "human_handoff_requested",

            "branch": self.branch,

            "reason": reason,

            "response": messages.get(

                self.language, messages["fr"]

            ),

            "response_language": self.language,

            "llm_calls_this_turn": 0,

            "booking_authorized": False,

            "booking_completed": False

        }

# STEP125_CONTROLLED_COMPOUND_REQUEST

def split_controlled_compound_request(text):
    import re
    import unicodedata

    if not isinstance(text, str):
        return None

    value = "".join(
        c for c in unicodedata.normalize(
            "NFKD", text.casefold()
        )
        if not unicodedata.combining(c)
    )

    value = value.replace("\u2019", "'")
    value = " ".join(value.split()).strip(" .!?")

    if re.search(
        r"\b(?:urgence|urgent|emergency|"
        r"annuler|cancel|modifier|reschedule|"
        r"douleur|pain|respirer|breathing|"
        r"enceinte|pregnant|allergie|allergy|"
        r"secretaire|secretary|agent|"
        r"mais|but|sans|without|"
        r"ne|not|never|cannot|pas)\b",
        value
    ):
        return None

    parts = re.split(
        r"\s*,?\s+\b(?:et|and)\b\s+"
        r"|[;?]\s*",
        value
    )

    parts = [
        x.strip(" ,.!?")
        for x in parts if x.strip(" ,.!?")
    ]

    if len(parts) not in {2, 3}:
        return None

    faq = []
    booking = None
    language = None

    for part in parts:


        # STEP126_SUNDAY_COMPOUND_FAQ
        sunday_fr = re.fullmatch(
            r"(?:(?:est-ce que|est ce que)\s+)?"
            r"(?:(?:vous etes|etes-vous|etes vous|"
            r"le centre est|est-il|est il)\s+)"
            r"ouvert(?:s|e|es)?\s+"
            r"(?:le\s+)?dimanche",
            part
        )

        sunday_en = re.fullmatch(
            r"(?:are you|is the centre|"
            r"is the center)\s+"
            r"open\s+(?:on\s+)?sundays?",
            part
        )

        if sunday_fr or sunday_en:

            current_language = (
                "fr" if sunday_fr else "en"
            )

            if language and language != current_language:
                return None

            language = current_language

            question = (
                "Quels sont vos horaires d'ouverture ?"
                if language == "fr"
                else "What are your opening hours?"
            )

            if question not in faq:
                faq.append(question)

            continue

        fr = re.fullmatch(
            r"(?:(?:quels sont|quelle est|"
            r"connaitre|savoir|"
            r"je voudrais connaitre|"
            r"je souhaite connaitre|"
            r"je veux connaitre)\s+)?"
            r"(?:(?:vos|votre|les|la)\s+)?"
            r"(horaires(?: d'ouverture)?|adresse)",
            part
        )

        en = re.fullmatch(
            r"(?:(?:what are|what is|"
            r"know|tell me|"
            r"i would like to know|"
            r"i want to know)\s+)?"
            r"(?:(?:your|the)\s+)?"
            r"(opening hours|business hours|hours|address)",
            part
        )

        if fr or en:
            current_language = "fr" if fr else "en"

            if language and language != current_language:
                return None

            language = current_language

            topic = (fr or en).group(1)

            kind = (
                "address"
                if topic in {"adresse", "address"}
                else "hours"
            )

            questions = {
                "fr": {
                    "hours": "Quels sont vos horaires d'ouverture ?",
                    "address": "Quelle est votre adresse ?"
                },
                "en": {
                    "hours": "What are your opening hours?",
                    "address": "What is your address?"
                }
            }

            question = questions[language][kind]

            if question not in faq:
                faq.append(question)

            continue

        fr_booking = re.fullmatch(
            r"(?:je voudrais|je veux|je souhaite|"
            r"j'aimerais)\s+"
            r"(?:(?:prendre|fixer|reserver)\s+"
            r"(?:un\s+)?rendez[- ]vous\s+pour\s+)?"
            r"(?:(?:faire|passer)\s+)?"
            r"(?:un|une)\s+"
            r"(?:scanner|irm|radiographie|"
            r"echographie|mammographie)"
            r"(?:\s+[a-z'-]+){0,5}",
            part
        )

        en_booking = re.fullmatch(
            r"(?:i would like|i want|i need)\s+"
            r"(?:(?:to book|to make|to schedule)\s+"
            r"an appointment for\s+)?"
            r"(?:(?:to have|to get)\s+)?"
            r"(?:a|an)\s+"
            r"(?:ct scan|mri|x-ray|"
            r"ultrasound|mammogram)"
            r"(?:\s+[a-z'-]+){0,5}",
            part
        )

        if fr_booking or en_booking:

            if booking is not None:
                return None

            current_language = (
                "fr" if fr_booking else "en"
            )

            if language and language != current_language:
                return None

            language = current_language
            booking = part
            continue

        return None

    if not faq:
        return None

    if not booking and len(faq) < 2:
        return None

    return {
        "language": language,
        "faq": faq,
        "booking": booking
    }

# STEP126_TEMPORAL_BOOKING_PARSER

def parse_booking_before_exam(text, reference=None):
    import re
    from src.appointment.temporal_constraints import (
        normalize_text,
        extract_temporal_constraints
    )

    if not isinstance(text, str):
        return None

    value = normalize_text(text).strip(" .!?")

    fr = re.fullmatch(
        r"(?:bonjour[,]?\s+)?"
        r"(?:je voudrais|je veux|je souhaite|"
        r"j'aimerais)\s+"
        r"(?:(?:prendre|fixer|reserver|avoir)\s+)?"
        r"un\s+(?:rendez[- ]vous|rdv)\s+"
        r"(?:pour\s+)?"
        r"(aujourd'hui|demain|apres[- ]demain)"
        r"(?:\s+(matin|matinee|apres[- ]midi|soir))?",
        value
    )

    en = re.fullmatch(
        r"(?:hello[,]?\s+)?"
        r"(?:i would like|i want|i need)\s+"
        r"(?:(?:to book|to make|to schedule|to have)\s+)?"
        r"an appointment\s+"
        r"(?:for\s+)?"
        r"(today|tomorrow|the day after tomorrow|day after tomorrow)"
        r"(?:\s+(morning|afternoon|evening))?",
        value
    )

    match = fr or en

    if not match:
        return None

    constraints = extract_temporal_constraints(
        value, reference=reference
    )

    if constraints["status"] != "parsed":
        return None

    if not constraints["date_from"]:
        return None

    return {
        "language": "fr" if fr else "en",
        "date": constraints["date_from"],
        "period": constraints["period"],
        "constraints": constraints
    }
