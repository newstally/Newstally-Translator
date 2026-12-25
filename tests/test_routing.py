import pytest

from newstally_translator.languages import normalize_language
from newstally_translator.routing import MODELS, select_model


def test_language_alias_and_official_code():
    assert normalize_language("hin") == "hin_Deva"
    assert normalize_language("eng_Latn") == "eng_Latn"
    assert normalize_language("KAS-ARAB") == "kas_Arab"
    assert normalize_language("gom") == "gom_Deva"


def test_english_to_indic_route():
    assert select_model("eng", "hin").key == "en_indic"


def test_indic_to_english_route():
    assert select_model("tam", "eng").key == "indic_en"


def test_indic_to_indic_route():
    assert select_model("hin", "ben").key == "indic_indic"


def test_same_language_is_rejected():
    with pytest.raises(ValueError, match="different"):
        select_model("hin", "hin")


def test_unknown_language_is_rejected():
    with pytest.raises(ValueError, match="Unsupported language"):
        normalize_language("xx")


def test_all_model_revisions_are_full_commit_ids():
    assert all(len(model.revision) == 40 for model in MODELS.values())


def test_all_scheduled_indic_languages_are_present():
    from newstally_translator.languages import LANGUAGES

    indic_language_ids = {code for code in LANGUAGES.values() if code != "eng_Latn"}
    # 22 scheduled languages; Kashmiri, Manipuri and Sindhi have two script IDs.
    assert len(indic_language_ids) == 25
    assert "gom_Deva" in indic_language_ids
