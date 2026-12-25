from app.services.sarvam import (
    chunk_text,
    languages_differ,
    should_retry,
    speaker_for,
    translate,
)


def test_chunk_text_splits_on_sentence_boundary():
    text = ("Hari Om. " * 400).strip()
    chunks = chunk_text(text, 2000)
    assert chunks
    assert all(len(chunk) <= 2000 for chunk in chunks)
    assert "".join(chunks).replace(" ", "") == text.replace(" ", "")


def test_translate_skips_when_languages_match_or_source_unknown():
    assert translate("Keep this.", "en-IN", "en") == "Keep this."
    assert translate("Keep this.", "unknown", "hi-IN") == "Keep this."
    assert not languages_differ("hi-IN", "hi")
    assert languages_differ("hi-IN", "en-IN")


def test_retry_policy_does_not_spend_again_on_quota_or_bad_request():
    assert should_retry(429) is True
    assert should_retry(503) is True
    assert should_retry(402) is False
    assert should_retry(400) is False
    assert should_retry(403) is False
    assert should_retry(200, "insufficient_quota_error") is False


def test_bulbul_v4_speakers_are_persona_ids():
    assert speaker_for("hi-IN") == "shubh_hi_devotional"
    assert speaker_for("en-IN") == "girish_en_devotional"
    assert "_" in speaker_for("hi-IN")
