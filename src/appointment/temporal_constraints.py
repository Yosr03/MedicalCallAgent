
from datetime import date, datetime, timedelta
import re
import unicodedata


def normalize_text(text):

    text = unicodedata.normalize(
        "NFKD", text.casefold()
    )

    text = "".join(
        c for c in text
        if not unicodedata.combining(c)
    )

    text = text.replace("\u2019", "'")

    return re.sub(r"\s+", " ", text).strip()


DATE_PATTERNS = [
    (
        "day_after_tomorrow",
        r"\b(?:day after tomorrow|apres[- ]demain|ba3d ghodwa|baad ghodwa)\b",
    ),
    (
        "tomorrow",
        r"\b(?:tomorrow|demain|ghodwa|ghodwaa)\b",
    ),
    (
        "today",
        r"\b(?:today|aujourd'hui|aujourd hui|lyoum|elyoum)\b",
    ),
    (
        "next_week",
        r"\b(?:next week|semaine prochaine|jem3a jeya|jem3a jaya|semaine jeya)\b",
    ),
    (
        "this_week",
        r"\b(?:this week|cette semaine|jem3a hedhi)\b",
    ),
]


PERIOD_PATTERNS = {
    "morning": (
        r"\b(?:morning|matin|matinee|sbe7|sbeh|sbah)\b"
    ),
    "afternoon": (
        r"\b(?:afternoon|apres[- ]midi|ba3d edhohr|ba3d dohr)\b"
    ),
    "evening": (
        r"\b(?:evening|soir|soiree|lil|3chiya|3cheya)\b"
    ),
}


PERIOD_BOUNDS = {
    "morning": ("08:00", "12:00"),
    "afternoon": ("12:00", "18:00"),
    "evening": ("18:00", "23:59"),
}


NEGATION_PATTERN = re.compile(
    r"\b(?:not|never|except|without|cannot|"
    r"pas|jamais|sauf|sans|"
    r"moch|mouch|mahouch|"
    r"instead|plutot|"
    r"before|after|avant|apres)\b"
)


PAST_PATTERN = re.compile(
    r"\b(?:yesterday|hier|elbare7|bare7|"
    r"last week|semaine derniere|"
    r"last month|mois dernier)\b"
)


UNSUPPORTED_PATTERN = re.compile(
    r"\b(?:monday|tuesday|wednesday|thursday|"
    r"friday|saturday|sunday|"
    r"lundi|mardi|mercredi|jeudi|"
    r"vendredi|samedi|dimanche|"
    r"next month|mois prochain|"
    r"weekend|week-end|"
    r"next year|annee prochaine|"
    r"tonight|ce soir|"
    r"later|plus tard|"
    r"in two days|dans deux jours)\b"
)


EXACT_TIME_PATTERN = re.compile(
    r"\b(?:\d{1,2}:\d{2}|"
    r"\d{1,2}\s*(?:am|pm|h))\b"
)


ISO_DATE_PATTERN = re.compile(
    r"\b\d{4}-\d{2}-\d{2}\b"
)


OTHER_DATE_PATTERN = re.compile(
    r"\b\d{1,2}[/.-]\d{1,2}(?:[/.-]\d{2,4})?\b"
)


def extract_temporal_constraints(text, reference=None):

    if reference is None:
        reference = datetime.now()

    if isinstance(reference, datetime):
        today = reference.date()
    elif isinstance(reference, date):
        today = reference
    else:
        raise TypeError("Invalid reference date")

    result = {
        "status": "no_preference",
        "reason": None,
        "date_from": None,
        "date_to": None,
        "period": None,
        "time_from": None,
        "time_to": None,
        "reference_date": today.isoformat(),
        "booking_authorized": False,
        "automatic_action_allowed": False,
    }

    def clarification(reason):

        return {
            **result,
            "status": "needs_clarification",
            "reason": reason,
        }

    if not isinstance(text, str) or not text.strip():
        return clarification("empty_request")

    normalized = normalize_text(text)

    if PAST_PATTERN.search(normalized):
        return clarification("past_date")

    remaining = normalized

    date_matches = []

    # Longer expressions are consumed first.
    # "day after tomorrow" must not also match
    # "tomorrow".

    for label, pattern in DATE_PATTERNS:

        if re.search(pattern, remaining):

            date_matches.append(label)

            remaining = re.sub(
                pattern, " ", remaining
            )

    explicit_dates = ISO_DATE_PATTERN.findall(
        remaining
    )

    remaining = ISO_DATE_PATTERN.sub(
        " ", remaining
    )

    if OTHER_DATE_PATTERN.search(remaining):
        return clarification("unsupported_date_format")

    if len(date_matches) + len(explicit_dates) > 1:
        return clarification("multiple_dates")

    periods = []

    for label, pattern in PERIOD_PATTERNS.items():

        if re.search(pattern, remaining):

            periods.append(label)

            remaining = re.sub(
                pattern, " ", remaining
            )

    if len(periods) > 1:
        return clarification("multiple_periods")

    if EXACT_TIME_PATTERN.search(remaining):
        return clarification("exact_time_not_supported")

    if UNSUPPORTED_PATTERN.search(remaining):
        return clarification("unsupported_temporal_expression")

    has_temporal_preference = bool(
        date_matches or explicit_dates or periods
    )

    if (
        has_temporal_preference
        and NEGATION_PATTERN.search(remaining)
    ):
        return clarification("ambiguous_temporal_scope")

    start = None
    end = None

    if explicit_dates:

        try:

            start = date.fromisoformat(
                explicit_dates[0]
            )

        except ValueError:

            return clarification("invalid_date")

        end = start

    elif date_matches:

        label = date_matches[0]

        if label == "today":

            start = today
            end = today

        elif label == "tomorrow":

            start = today + timedelta(days=1)
            end = start

        elif label == "day_after_tomorrow":

            start = today + timedelta(days=2)
            end = start

        elif label == "next_week":

            monday = today - timedelta(
                days=today.weekday()
            )

            start = monday + timedelta(days=7)
            end = start + timedelta(days=6)

        elif label == "this_week":

            start = today

            end = today + timedelta(
                days=6 - today.weekday()
            )

    if start is not None and start < today:
        return clarification("past_date")

    if start is not None:

        result["date_from"] = start.isoformat()
        result["date_to"] = end.isoformat()

    if periods:

        period = periods[0]

        result["period"] = period

        result["time_from"], result["time_to"] = (
            PERIOD_BOUNDS[period]
        )

    if has_temporal_preference:

        result["status"] = "parsed"

    return result
