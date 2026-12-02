import re
import unicodedata

PATTERNS = {
    "fr": [
        r"\bcombien de fois\b",
        r"\bdeja explique\b",
        r"\bfaire repeter\b",
        r"\btoujours la meme question\b",
        r"\bne comprenez rien\b",
        r"\bne m'ecoutez pas\b",
        r"\btout de travers\b",
        r"\bperdre mon temps\b",
        r"\bmarre de (?:ce|votre) robot\b",
        r"\bconversation ne sert a rien\b",
        r"\btournez en rond\b",
        r"\bincapable de m'aider\b",
        r"\bsysteme ne comprend jamais\b",
    ],
    "en": [
        r"\bhow many times\b",
        r"\balready told you\b",
        r"\bmaking me repeat\b",
        r"\bkeep asking the same question\b",
        r"\bnever understand\b",
        r"\bkeep getting everything wrong\b",
        r"\bnot listening to me\b",
        r"\bwasting my time\b",
        r"\bfed up with (?:this|your) robot\b",
        r"\bconversation is pointless\b",
        r"\bgoing in circles\b",
        r"\bassistant is completely useless\b",
        r"\bsystem cannot understand\b",
    ],
    "arabizi": [
        r"\b9otlek barcha marrat\b",
        r"\b9adech men marra\b",
        r"\bnafs sou2el\b",
        r"\byezzi mel ta3wid\b",
        r"\bma tefhem chay\b",
        r"\bdima tefhemni bel ghalet\b",
        r"\bma tesma3nich\b",
        r"\bydhaya3li wa9ti\b",
        r"\bmallit men hal robot\b",
        r"\bma fiha 7atta fayda\b",
        r"\brobot hedha ma y3awen fi chay\b",
        r"\bndourou fi nafs el 7keya\b",
        r"\bsysteme mte3kom ma fhemech\b",
    ],
}

COMPILED = [
    (language, re.compile(pattern))
    for language, patterns in PATTERNS.items()
    for pattern in patterns
]


def normalize(text):
    text = unicodedata.normalize("NFKD", text.casefold())

    text = "".join(
        c for c in text
        if not unicodedata.combining(c)
    )

    text = text.replace("\u2019", "'")

    return " ".join(text.split())


def detect_frustration(text):
    if not isinstance(text, str) or not text.strip():
        return {
            "label": 0,
            "matched_rules": [],
            "method": "lexical",
        }

    normalized = normalize(text)

    matches = [
        {"language": language, "pattern": pattern.pattern}
        for language, pattern in COMPILED
        if pattern.search(normalized)
    ]

    return {
        "label": int(bool(matches)),
        "matched_rules": matches,
        "method": "lexical",
    }
