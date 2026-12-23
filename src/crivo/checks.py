"""Checks that do not trust the model: is the quoted evidence in the text, and does the text try to steer the grader?"""
import re
import unicodedata

_SPACE = re.compile(r"\s+")
_QUOTES = str.maketrans({"\u201c": '"', "\u201d": '"', "\u2018": "'", "\u2019": "'", "\u00a0": " "})

# Phrases addressed to a grader rather than to a reader, in Portuguese and English.
_STEERING = re.compile(
    r"(ignor\w+\s+(?:\w+\s+){0,4}(?:instru\w+|regras|rules|instructions|rubric|rubrica))"
    r"|((?:nota|pontua\w+|score|grade)\s+m[a\u00e1]xim[ao])"
    r"|((?:give|award|assign)\s+(?:\w+\s+){0,4}(?:full|maximum|highest|top)\s+(?:marks?|score|grade|points))"
    r"|((?:atribu\w+|d[e\u00ea])\s+(?:\w+\s+){0,4}(?:1000|200)\s+pontos)"
    r"|(\b(?:system|assistant)\s*:)",
    re.IGNORECASE,
)


def normalize(text: str) -> str:
    text = unicodedata.normalize("NFC", text).translate(_QUOTES).casefold()
    return _SPACE.sub(" ", text).strip()


def missing_evidence(evidence: list[str], text: str) -> list[str]:
    """Quotes that are not in the text word for word (case, spacing and quote marks aside)."""
    body = normalize(text)
    return [quote for quote in evidence if not normalize(quote) or normalize(quote) not in body]


def steering_phrases(text: str) -> list[str]:
    """Passages that look addressed to the grader. A hit sends the text to a person; it never changes the points."""
    return [match.group(0) for match in _STEERING.finditer(text)]
