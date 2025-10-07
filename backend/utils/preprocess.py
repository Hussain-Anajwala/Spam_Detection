import re
import string

_URL_PATTERN = re.compile(r"https?://\S+|www\.\S+", re.IGNORECASE)
_HTML_TAG_PATTERN = re.compile(r"<.*?>", re.IGNORECASE)
_NON_ASCII_PATTERN = re.compile(r"[^\x00-\x7F]+")


def preprocess_email_text(text: str) -> str:
    if not text:
        return ""
    lowered = text.lower()
    lowered = _URL_PATTERN.sub(" ", lowered)
    lowered = _HTML_TAG_PATTERN.sub(" ", lowered)
    lowered = _NON_ASCII_PATTERN.sub(" ", lowered)
    # Remove punctuation but keep basic sentence separators as spaces
    translator = str.maketrans(string.punctuation, " " * len(string.punctuation))
    lowered = lowered.translate(translator)
    # Collapse whitespace
    lowered = re.sub(r"\s+", " ", lowered).strip()
    return lowered






