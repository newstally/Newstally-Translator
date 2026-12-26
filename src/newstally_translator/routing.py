"""Pinned model selection for supported source/target pairs."""

from __future__ import annotations

from dataclasses import dataclass

from .languages import normalize_language


@dataclass(frozen=True)
class ModelSpec:
    key: str
    repo_id: str
    revision: str
    direction: str


MODELS: dict[str, ModelSpec] = {
    "en_indic": ModelSpec(
        key="en_indic",
        repo_id="ai4bharat/indictrans2-en-indic-dist-200M",
        revision="a905303e32b8af14ec00c35afd92f2aa3c9f3b2c",
        direction="English to an Indic language",
    ),
    "indic_en": ModelSpec(
        key="indic_en",
        repo_id="ai4bharat/indictrans2-indic-en-dist-200M",
        revision="f22d80633d88f8790f77f26765c6c7a111f17a04",
        direction="An Indic language to English",
    ),
    "indic_indic": ModelSpec(
        key="indic_indic",
        repo_id="ai4bharat/indictrans2-indic-indic-dist-320M",
        revision="939b3a86050b5192c3628f1aa7e381d100f2a7db",
        direction="One Indic language to another Indic language",
    ),
}

ENGLISH_ID = "eng_Latn"


def select_model(source_language: str, target_language: str) -> ModelSpec:
    """Select the official distilled checkpoint needed for a translation direction."""
    source = normalize_language(source_language)
    target = normalize_language(target_language)
    if source == target:
        raise ValueError("Source and target languages must be different.")
    if source == ENGLISH_ID:
        return MODELS["en_indic"]
    if target == ENGLISH_ID:
        return MODELS["indic_en"]
    return MODELS["indic_indic"]
