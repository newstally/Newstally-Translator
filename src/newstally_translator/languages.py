"""Language aliases mapped to the official IndicTrans2 language-script IDs."""

from __future__ import annotations

LANGUAGES: dict[str, str] = {
    "asm": "asm_Beng",       # Assamese
    "ben": "ben_Beng",       # Bengali
    "brx": "brx_Deva",       # Bodo
    "doi": "doi_Deva",       # Dogri
    "eng": "eng_Latn",       # English
    "kas-arab": "kas_Arab",  # Kashmiri (Arabic script)
    "kas-deva": "kas_Deva",  # Kashmiri (Devanagari script)
    "pan": "pan_Guru",       # Punjabi
    "san": "san_Deva",       # Sanskrit
    "mai": "mai_Deva",       # Maithili
    "mal": "mal_Mlym",       # Malayalam
    "sat": "sat_Olck",       # Santali
    "snd-arab": "snd_Arab",  # Sindhi (Arabic script)
    "snd-deva": "snd_Deva",  # Sindhi (Devanagari script)
    "mar": "mar_Deva",       # Marathi
    "mni-beng": "mni_Beng",  # Manipuri (Bengali script)
    "tam": "tam_Taml",       # Tamil
    "mni-mtei": "mni_Mtei",  # Manipuri (Meitei script)
    "tel": "tel_Telu",       # Telugu
    "gom": "gom_Deva",       # Konkani
    "guj": "guj_Gujr",       # Gujarati
    "hin": "hin_Deva",       # Hindi
    "npi": "npi_Deva",       # Nepali
    "urd": "urd_Arab",       # Urdu
    "kan": "kan_Knda",       # Kannada
    "ory": "ory_Orya",       # Odia
}

_CODE_TO_ALIAS = {code: alias for alias, code in LANGUAGES.items()}
DISPLAY_NAMES: dict[str, str] = {
    "asm": "Assamese", "ben": "Bengali", "brx": "Bodo", "doi": "Dogri",
    "eng": "English", "kas-arab": "Kashmiri (Arabic)", "kas-deva": "Kashmiri (Devanagari)",
    "pan": "Punjabi", "san": "Sanskrit", "mai": "Maithili", "mal": "Malayalam",
    "sat": "Santali", "snd-arab": "Sindhi (Arabic)", "snd-deva": "Sindhi (Devanagari)",
    "mar": "Marathi", "mni-beng": "Manipuri (Bengali)", "tam": "Tamil",
    "mni-mtei": "Manipuri (Meitei)", "tel": "Telugu", "gom": "Konkani", "guj": "Gujarati",
    "hin": "Hindi", "npi": "Nepali", "urd": "Urdu", "kan": "Kannada", "ory": "Odia",
}


def normalize_language(value: str) -> str:
    """Return an official IndicTrans2 language ID from an alias or exact ID."""
    candidate = value.strip()
    if candidate in LANGUAGES.values():
        return candidate
    alias = candidate.lower().replace("_", "-")
    try:
        return LANGUAGES[alias]
    except KeyError as exc:
        supported = ", ".join(sorted(LANGUAGES))
        raise ValueError(f"Unsupported language '{value}'. Use one of: {supported}") from exc


def language_alias(value: str) -> str:
    """Return the configured short alias for a supported language ID."""
    code = normalize_language(value)
    return _CODE_TO_ALIAS[code]
