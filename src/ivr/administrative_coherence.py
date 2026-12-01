import re





ADMINISTRATIVE = {

    "book_appointment",

    "cancel_appointment",

    "reschedule_appointment",

}





BOOK_PATTERNS = [



    r"\b(?:book|schedule|arrange|get|make|request)\s+(?:\w+[\s-]+){0,5}(?:appointment|mri|scan|x-ray|ultrasound|mammogram|examination)\b",



    r"\b(?:want|need|would like)\s+(?:an?|another|a new)\s+(?:\w+[\s-]+){0,5}appointment\b",



    r"\b(?:want|need|would like)\s+(?:an?|another)\s+(?:brain mri|knee mri|mri|scan|x-ray|ultrasound|mammogram)\b",



]





CANCEL_PATTERNS = [



    r"\b(?:cancel|delete|remove|call off)\s+(?:\w+\s+){0,5}(?:appointment|reservation|booking|scan|examination)\b",



]





RESCHEDULE_PATTERNS = [



    r"\b(?:reschedule|postpone|move|change|delay|bring forward)\s+(?:\w+\s+){0,5}(?:appointment|reservation|booking|scan|examination)\b",



    r"\b(?:appointment|booking|reservation)\b.{0,100}\b(?:come later|come earlier|another date|change it|postpone it)\b",



]





INFORMATION_PATTERNS = [



    r"\b(?:price|prices|cost|costs|fees|tariff)\b",



    r"\b(?:opening hours|closing time|opening time|business hours)\b",



    r"\b(?:directions|clinic address|centre address|center address)\b",



    r"\b(?:preparation|documents|papers|instructions)\b",



    r"\b(?:cancellation policy|how cancellations work)\b",



    r"\b(?:where is|where are|how much|what time)\b",



]

INFORMATION_PATTERNS = list(INFORMATION_PATTERNS) + [
    '\\b(?:know|check|find out|learn about|tell me)\\s+your\\s+(?:opening\\s+hours|hours|schedules?)\\b',
]





NEGATION_PATTERNS = {



    "cancel_appointment": [



        r"\b(?:do not|don't|never|not)\s+(?:want to\s+)?cancel\b",



        r"\b(?:keep|retain)\s+my\s+appointment\b",



    ],



    "book_appointment": [



        r"\b(?:do not|don't|not)\s+(?:want to\s+)?(?:book|make a booking|request another appointment)\b",



        r"\bnot\s+making\s+a\s+booking\b",



        r"\bnot\s+requesting\s+another\s+appointment\b",



    ],



    "reschedule_appointment": [



        r"\b(?:do not|don't|not)\s+(?:want to\s+)?(?:reschedule|postpone|change|move)\b",



    ],



}





POLITENESS_PATTERN = (



    r"^(?:thank you|thanks|many thanks|thank you very much)"

    r"(?:\s+for\s+(?:your\s+)?(?:help|assistance|time))?"

    r"[.! ]*$"



)





def matches(text, patterns):



    return any(

        re.search(pattern, text)

        for pattern in patterns

    )





def apply_administrative_coherence(text, result):



    output = dict(result)



    normalized = re.sub(

        r"\s+",

        " ",

        text.casefold().replace("\u2019", "'")

    ).strip()



    intents = set(

        result.get("intents", [])

    )



    # Ne jamais annuler une decision de securite.

    if (

        result.get("status") == "emergency_handoff"

        or "emergency" in intents

    ):



        return output



    if "human_transfer" in intents:



        return output



    output["automatic_action_allowed"] = False



    corrections = []





    # ADMINISTRATIVE_SCOPE_GUARD



    # Les actions hypothetiques ne sont pas

    # des demandes d'execution.



    hypothetical = bool(



        re.search(

            r"\b(?:what happens|what would happen|what if)\b"

            r".{0,100}\b(?:cancel|reschedule|postpone|change|book)\b",

            normalized

        )



        or re.search(

            r"\b(?:can you explain|could you explain|tell me)\b"

            r".{0,100}\b(?:how to|what happens if)\b"

            r".{0,100}\b(?:cancel|reschedule|book)\b",

            normalized

        )



    )



    historical = bool(



        re.search(

            r"\b(?:already|previously|yesterday)\s+"

            r"(?:cancelled|canceled|rescheduled|booked|postponed)\b",

            normalized

        )



        or re.search(

            r"\b(?:cancelled|canceled|rescheduled|booked|postponed)\b"

            r".{0,50}\b(?:yesterday|last week|last month)\b",

            normalized

        )



    )



    # Detecter les demandes potentiellement mixtes.

    # Une clarification est preferable a une

    # suppression silencieuse d'une intention.



    mixed_scope = bool(



        re.search(

            r"\b(?:but|however|instead|although)\b",

            normalized

        )



    )



    conflicting_targets = bool(



        re.search(

            r"\b(?:first|second|third|other|another)\b",

            normalized

        )



        and re.search(

            r"\b(?:do not|don't|not|never)\b",

            normalized

        )



        and mixed_scope



    )



    if conflicting_targets:



        output["intents"] = []

        output["status"] = "needs_clarification"

        output["requires_confirmation"] = False



        output["coherence_corrections"] = [

            "conflicting_appointment_targets"

        ]



        return output



    if hypothetical:



        output["intents"] = ["ask_information"]



        output["status"] = (

            "needs_clarification"

            if mixed_scope

            else "classified"

        )



        output["requires_confirmation"] = False



        output["coherence_corrections"] = [

            "hypothetical_action"

        ]



        return output



    if historical:



        output["intents"] = []

        output["status"] = "needs_clarification"

        output["requires_confirmation"] = False



        output["coherence_corrections"] = [

            "historical_action"

        ]



        return output







    # Remerciement sans autre demande.

    if re.fullmatch(

        POLITENESS_PATTERN,

        normalized

    ):



        output["intents"] = []

        output["status"] = "no_action"

        output["requires_confirmation"] = False

        output["coherence_corrections"] = [

            "politeness_only"

        ]



        return output



    evidence = {



        "book_appointment": matches(

            normalized,

            BOOK_PATTERNS

        ),



        "cancel_appointment": matches(

            normalized,

            CANCEL_PATTERNS

        ),



        "reschedule_appointment": matches(

            normalized,

            RESCHEDULE_PATTERNS

        ),



        "ask_information": matches(

            normalized,

            INFORMATION_PATTERNS

        ),



    }



    # Les indices negatifs restent prioritaires.

    negated = {



        intent



        for intent, patterns

        in NEGATION_PATTERNS.items()



        if matches(normalized, patterns)



    }



    # Une demande purement informative ne doit

    # pas devenir une action administrative.

    information_only = bool(



        re.search(

            r"\b(?:only|just)\s+(?:want to know|asking about|want to ask|need to know)\b",

            normalized

        )



        or re.search(

            r"\b(?:cancellation policy|how cancellations work)\b",

            normalized

        )



    )



    if information_only:



        # Ne pas effacer silencieusement une autre

        # demande administrative explicite.

        if any(

            evidence[intent]

            and intent not in negated

            for intent in ADMINISTRATIVE

        ):



            output["status"] = "needs_clarification"

            output["requires_confirmation"] = True

            output["coherence_corrections"] = [

                "mixed_information_scope"

            ]



            return output



        intents -= ADMINISTRATIVE



        intents.add("ask_information")



        corrections.append(

            "information_only"

        )



    else:



        for intent, detected in evidence.items():



            if detected and intent not in negated:



                if intent not in intents:



                    corrections.append(

                        "added:" + intent

                    )



                intents.add(intent)



        # Une nouvelle reservation avec une date

        # n'est pas automatiquement une modification.

        if (

            evidence["book_appointment"]

            and not evidence["reschedule_appointment"]

            and not re.search(

                r"\b(?:existing|current|old|previous|my)\s+(?:appointment|booking|reservation)\b",

                normalized

            )

        ):



            if "reschedule_appointment" in intents:



                intents.discard(

                    "reschedule_appointment"

                )



                corrections.append(

                    "removed:unsupported_reschedule"

                )



    for intent in negated:



        intents.discard(intent)



        corrections.append(

            "negated:" + intent

        )



    # Garder un ordre stable.

    order = [



        "book_appointment",

        "cancel_appointment",

        "reschedule_appointment",

        "ask_information",

        "human_transfer",

        "emergency",



    ]



    output["intents"] = [



        intent for intent in order

        if intent in intents



    ]



    output["requires_confirmation"] = bool(

        intents & ADMINISTRATIVE

    )



    # Ne pas effacer une clarification existante

    # sans preuve suffisante.

    if not intents:



        output["status"] = "needs_clarification"



    elif intents & ADMINISTRATIVE:



        if (

            result.get("status") != "needs_clarification"

            or all(

                evidence.get(intent, False)

                for intent in intents & ADMINISTRATIVE

            )

        ):



            output["status"] = "confirmation_required"



    elif intents == {"ask_information"}:



        output["status"] = "classified"



    output["coherence_corrections"] = corrections



    return output




# Contextual schedule information.
# Do not confuse schedule as a verb with opening hours.

INFORMATION_PATTERNS.extend([

    r"\b(?:know|check|see|find out|ask about|tell me|learn about)\s+(?:about\s+)?(?:your|the)\s+(?:(?:opening|business|working)\s+)?(?:schedule|hours)\b",

    r"\b(?:what is|what's|what are)\s+(?:your|the)\s+(?:(?:opening|business|working)\s+)?(?:schedule|hours)\b",

    r"\b(?:opening|business|working)\s+schedule\b",

])


# Explicitly negated information requests.

NEGATION_PATTERNS["ask_information"] = [

    r"\b(?:do not|don't|never)\s+(?:want|need)\s+to\s+(?:know|check|see|ask about|learn about)\s+(?:your|the)\s+(?:(?:opening|business|working)\s+)?(?:schedule|hours)\b",

    r"\b(?:do not|don't)\s+(?:want|need)\s+(?:any\s+)?(?:preparation information|information about preparation|opening hours|business hours)\b",

]




# AVAILABILITY_ADMINISTRATIVE_GUARD

BOOK_PATTERNS.extend([

    r"\b(?:want|need|would like|'d like)\s+"
    r"(?:an?|another)\s+"
    r"(?:(?:left|right|cerebral|brain|knee|head|"
    r"chest|abdominal|pelvic|shoulder|ankle|"
    r"wrist|spinal|lumbar|cervical)\s+){1,3}"
    r"(?:mri|ct scan|scan|x-ray|ultrasound|"
    r"mammogram)\b",

    r"\bi'd like\s+(?:an?|another)\s+"
    r"(?:mri|ct scan|scan|x-ray|ultrasound|"
    r"mammogram)\b",

])

NEGATION_PATTERNS["book_appointment"].extend([

    r"\b(?:do not|don't|never|not)\s+"
    r"(?:want|need)\s+(?:an?|another)\s+"
    r"(?:\w+\s+){0,3}"
    r"(?:mri|ct scan|scan|x-ray|ultrasound|"
    r"mammogram)\b",

])


_AVAILABILITY_QUESTION = re.compile(

    r"^(?:is|are|do you have|have you got|"
    r"can you tell me|could you tell me|"
    r"when is|when are|what)\b"
    r".{0,160}\b"
    r"(?:available|availability|free slots?)\b"

)


_EXISTING_APPOINTMENT = re.compile(

    r"\b(?:i already have|i have already got|"
    r"i currently have)\s+"
    r"(?:an?|my)\s+"
    r"(?:\w+\s+){0,5}"
    r"(?:appointment|booking|reservation)\b"

)


_previous_administrative_coherence = (
    apply_administrative_coherence
)


def apply_administrative_coherence(text, result):

    output = _previous_administrative_coherence(
        text, result
    )

    normalized = re.sub(
        r"\s+",
        " ",
        text.casefold().replace("\u2019", "'")
    ).strip()

    original_intents = set(
        result.get("intents", [])
    )

    intents = set(output.get("intents", []))

    if (
        result.get("status") == "emergency_handoff"
        or output.get("status") == "emergency_handoff"
        or original_intents & {
            "emergency", "human_transfer"
        }
        or intents & {
            "emergency", "human_transfer"
        }
    ):
        return output

    def update(new_intents, status, correction):

        output["intents"] = new_intents
        output["status"] = status
        output["requires_confirmation"] = False
        output["automatic_action_allowed"] = False

        output["coherence_corrections"] = [
            *output.get("coherence_corrections", []),
            correction,
        ]

        return output

    # Do not silently resolve complex or mixed scope.

    complex_scope = bool(re.search(

        r"\b(?:and|but|however|instead|unless|"
        r"although|or|if|not|never|without)\b"
        r"|n't\b|;",

        normalized

    ))

    if _EXISTING_APPOINTMENT.search(normalized):

        if not (
            intents & {
                "cancel_appointment",
                "reschedule_appointment",
            }
        ):

            return update(
                [],
                "needs_clarification",
                "existing_appointment_requires_qualification"
            )

    if _AVAILABILITY_QUESTION.search(normalized):

        if complex_scope:
            return update(
                [],
                "needs_clarification",
                "complex_availability_scope"
            )

        if re.search(
            r"\b(?:pregnant|pregnancy|pacemaker|"
            r"allergy|allergic|contraindication|"
            r"dangerous|medical advice)\b",
            normalized
        ):
            return update(
                ["human_transfer"],
                "classified",
                "medical_availability_question"
            )

        if re.search(
            r"\b(?:book|reserve|cancel|reschedule|"
            r"postpone|change)\b",
            normalized
        ):
            return update(
                [],
                "needs_clarification",
                "mixed_availability_action"
            )

        return update(
            ["ask_information"],
            "classified",
            "availability_information"
        )

    return output
