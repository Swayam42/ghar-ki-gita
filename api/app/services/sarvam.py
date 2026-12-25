from __future__ import annotations

import base64
import json
import tempfile
import threading
import time
from collections import deque
from pathlib import Path
from typing import Any, Callable

from app.config import get_settings

TTS_MODEL = "bulbul:v4-flash"
STT_MODEL = "saaras:v4"
TRANSLATE_MODEL = "sarvam-translate:v1"
# Calm devotional persona. Docs: pace 0.8–0.9 is the wellness range.
VERSE_SPEAKER = "ishita_hi_devotional"
VERSE_PACE = 0.85
VERSE_PITCH = -0.05
VERSE_TEMPERATURE = 0.25
TTS_MAX_CHARS = 2500
TRANSLATE_MAX_CHARS = 2000
BATCH_POLL_SECONDS = 5
BATCH_TIMEOUT_SECONDS = 600

# Stay under pay-as-you-go caps so one burst cannot empty the minute budget.
TTS_PER_MINUTE = 30
TRANSLATE_PER_MINUTE = 20
BATCH_PER_MINUTE = 10

RETRYABLE_STATUS = {429, 500, 502, 503}
NO_RETRY_STATUS = {400, 402, 403, 404, 413, 422}
NO_RETRY_CODES = {
    "insufficient_quota_error",
    "invalid_api_key_error",
    "invalid_request_error",
    "unprocessable_entity_error",
    "seat_budget_exhausted_error",
}

SPEAKERS = {
    "hi-IN": "shubh_hi_devotional",
    "en-IN": "girish_en_devotional",
    "bn-IN": "arnab_bn_conversation",
    "gu-IN": "bhavik_gu_conversation",
    "kn-IN": "chaitra_kn_narration",
    "mr-IN": "neha_mr_narration",
    "pa-IN": "anand_pa_conversation",
    "ta-IN": "gokul_ta_narration",
    "te-IN": "kavitha_te_narration",
}

_client_lock = threading.Lock()
_client = None
_client_key = None


class SarvamError(RuntimeError):
    def __init__(
        self,
        message: str,
        *,
        retryable: bool = False,
        status_code: int | None = None,
        error_code: str | None = None,
    ):
        super().__init__(message)
        self.retryable = retryable
        self.status_code = status_code
        self.error_code = error_code


class MinuteBucket:
    def __init__(self, limit: int):
        self.limit = limit
        self.hits: deque[float] = deque()
        self.lock = threading.Lock()

    def acquire(self) -> None:
        while True:
            with self.lock:
                now = time.time()
                while self.hits and now - self.hits[0] >= 60:
                    self.hits.popleft()
                if len(self.hits) < self.limit:
                    self.hits.append(now)
                    return
                wait = 60 - (now - self.hits[0]) + 0.05
            time.sleep(max(wait, 0.05))


_tts_bucket = MinuteBucket(TTS_PER_MINUTE)
_translate_bucket = MinuteBucket(TRANSLATE_PER_MINUTE)
_batch_bucket = MinuteBucket(BATCH_PER_MINUTE)


def sarvam_ready() -> bool:
    return bool(get_settings().sarvam_api_key)


def lang_to_bcp(code: str | None) -> str:
    mapping = {
        "en": "en-IN",
        "hi": "hi-IN",
        "or": "od-IN",
        "od": "od-IN",
        "bn": "bn-IN",
        "ta": "ta-IN",
        "te": "te-IN",
        "mr": "mr-IN",
        "gu": "gu-IN",
        "kn": "kn-IN",
        "ml": "ml-IN",
        "pa": "pa-IN",
    }
    if not code:
        return "hi-IN"
    if "-" in code:
        lowered = code.lower()
        if lowered.startswith("or-"):
            return "od-IN"
        return code
    if code.lower() in {"unknown", "auto"}:
        return code.lower()
    return mapping.get(code.lower(), "hi-IN")


def speaker_for(language_code: str) -> str:
    return SPEAKERS.get(language_code, "shubh_enhi_companion")


def tts_language(language_code: str) -> str:
    code = lang_to_bcp(language_code)
    return code if code in SPEAKERS else "hi-IN"


def languages_differ(source: str | None, target: str | None) -> bool:
    if not source or not target:
        return False
    return lang_to_bcp(source) != lang_to_bcp(target)


def chunk_text(text: str, limit: int) -> list[str]:
    cleaned = (text or "").strip()
    if not cleaned:
        return []
    if len(cleaned) <= limit:
        return [cleaned]

    parts: list[str] = []
    remaining = cleaned
    separators = ("\n\n", "\n", "। ", ". ", "? ", "! ", "।", ".", "?", "!", " ")
    while remaining:
        if len(remaining) <= limit:
            parts.append(remaining.strip())
            break
        window = remaining[:limit]
        cut = -1
        for sep in separators:
            idx = window.rfind(sep)
            if idx >= max(limit // 4, 1):
                cut = idx + len(sep)
                break
        if cut <= 0:
            cut = limit
        piece = remaining[:cut].strip()
        if piece:
            parts.append(piece)
        remaining = remaining[cut:].strip()
    return parts


def _error_code(body: Any) -> str | None:
    if isinstance(body, dict):
        err = body.get("error")
        if isinstance(err, dict):
            return err.get("code")
        return body.get("code")
    return None


def should_retry(status_code: int | None, error_code: str | None = None) -> bool:
    if error_code in NO_RETRY_CODES:
        return False
    if status_code in NO_RETRY_STATUS:
        return False
    return status_code in RETRYABLE_STATUS


def _client_or_raise():
    global _client, _client_key
    key = get_settings().sarvam_api_key
    if not key:
        raise SarvamError("SARVAM_API_KEY is not set", retryable=False)
    with _client_lock:
        if _client is None or _client_key != key:
            from sarvamai import SarvamAI

            _client = SarvamAI(api_subscription_key=key)
            _client_key = key
        return _client


def call_with_backoff(fn: Callable[[], Any], bucket: MinuteBucket, attempts: int = 6) -> Any:
    from sarvamai.core.api_error import ApiError

    delay = 1.0
    last_error: Exception | None = None
    for attempt in range(attempts):
        bucket.acquire()
        try:
            return fn()
        except ApiError as exc:
            status = getattr(exc, "status_code", None)
            code = _error_code(getattr(exc, "body", None))
            retryable = should_retry(status, code)
            last_error = SarvamError(
                f"Sarvam request failed ({status or 'unknown'})",
                retryable=retryable,
                status_code=status,
                error_code=code,
            )
            if not retryable or attempt == attempts - 1:
                raise last_error from exc
            time.sleep(delay)
            delay = min(delay * 2, 60)
        except SarvamError:
            raise
        except Exception as exc:
            last_error = SarvamError("Sarvam request failed", retryable=True)
            if attempt == attempts - 1:
                raise last_error from exc
            time.sleep(delay)
            delay = min(delay * 2, 60)
    raise last_error or SarvamError("Sarvam request failed", retryable=True)


def recite_text(sanskrit: str) -> str:
    """Devanagari lines with a pause between them. Bulbul has no SSML."""
    lines = []
    for raw in (sanskrit or "").replace("।", "\n").splitlines():
        line = raw.strip(" ।.\t")
        if line:
            lines.append(line)
    if not lines:
        return ""
    return "। ".join(lines) + "।"


def synthesize(
    text: str,
    language_code: str = "en-IN",
    *,
    speaker: str | None = None,
    pace: float = 1.0,
    pitch: float = 0.0,
    temperature: float = 0.6,
    preprocess: bool = True,
) -> bytes:
    if not sarvam_ready():
        raise SarvamError("SARVAM_API_KEY is not set", retryable=False)
    language = tts_language(language_code)
    chunks = chunk_text(text, TTS_MAX_CHARS)
    if not chunks:
        raise SarvamError("Nothing to speak", retryable=False)

    voice = speaker or speaker_for(language)
    client = _client_or_raise()
    audio_parts: list[bytes] = []
    for chunk in chunks:
        response = call_with_backoff(
            lambda piece=chunk: client.text_to_speech.convert(
                text=piece,
                language_code=language,
                model=TTS_MODEL,
                speaker=voice,
                pace=pace,
                pitch=pitch,
                temperature=temperature,
                output_audio_codec="mp3",
                speech_sample_rate=24000,
                enable_preprocessing=preprocess,
                enable_cached_responses=True,
            ),
            _tts_bucket,
        )
        audios = getattr(response, "audios", None) or []
        if not audios:
            raise SarvamError("Bulbul returned no audio", retryable=True)
        audio_parts.append(base64.b64decode(audios[0]))
    from app.audio_probe import concat_mp3

    return concat_mp3(audio_parts)


def synthesize_verse(sanskrit: str) -> bytes:
    """One Bulbul call for the Sanskrit verse. Meaning stays on the page."""
    return synthesize(
        recite_text(sanskrit),
        "hi-IN",
        speaker=VERSE_SPEAKER,
        pace=VERSE_PACE,
        pitch=VERSE_PITCH,
        temperature=VERSE_TEMPERATURE,
        preprocess=False,
    )


def translate(text: str, source: str, target: str) -> str:
    if not text.strip():
        return text
    # sarvam-translate:v1 needs an explicit source language. It does not accept auto.
    if not source or source.lower() in {"unknown", "auto"}:
        return text
    source_code = lang_to_bcp(source)
    target_code = lang_to_bcp(target)
    if source_code in {"unknown", "auto"} or source_code == target_code:
        return text
    if not sarvam_ready():
        raise SarvamError("SARVAM_API_KEY is not set", retryable=False)

    client = _client_or_raise()
    out: list[str] = []
    for chunk in chunk_text(text, TRANSLATE_MAX_CHARS):
        response = call_with_backoff(
            lambda piece=chunk: client.text.translate(
                input=piece,
                source_language_code=source_code,
                target_language_code=target_code,
                model=TRANSLATE_MODEL,
            ),
            _translate_bucket,
        )
        translated = getattr(response, "translated_text", None)
        out.append(translated or chunk)
    return " ".join(out).strip()


def _job_state(status: Any) -> str:
    if status is None:
        return ""
    if isinstance(status, dict):
        return str(status.get("job_state") or "")
    return str(getattr(status, "job_state", "") or "")


def _read_transcript(output_dir: Path) -> dict:
    files = sorted(output_dir.glob("*.json"))
    if not files:
        raise SarvamError("Batch job produced no transcript file", retryable=True)
    payload = json.loads(files[0].read_text(encoding="utf-8"))
    return {
        "transcript": payload.get("transcript"),
        "language_code": payload.get("language_code"),
    }


def transcribe_batch(
    audio: bytes,
    filename: str = "answer.webm",
    job_id: str | None = None,
    remember_job: Callable[[str], None] | None = None,
) -> dict:
    """Transcribe a family answer with Saaras Batch. REST is 30s only, so it is not used here."""
    if not sarvam_ready():
        return {"transcript": None, "language_code": None, "job_id": job_id}

    client = _client_or_raise()
    safe_name = Path(filename).name or "answer.webm"

    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        audio_path = tmp_path / safe_name
        audio_path.write_bytes(audio)
        output_dir = tmp_path / "out"
        output_dir.mkdir()

        job = None
        resume_upload = False
        if job_id:
            job = call_with_backoff(
                lambda: client.speech_to_text_job.get_job(job_id),
                _batch_bucket,
            )
            status = call_with_backoff(job.get_status, _batch_bucket)
            state = _job_state(status)
            if state == "Failed":
                job = None
                job_id = None
            elif state == "Accepted":
                # Same job, finish the upload. Do not create a second paid job.
                resume_upload = True

        if job is None:
            job = call_with_backoff(
                lambda: client.speech_to_text_job.create_job(
                    model=STT_MODEL,
                    mode="transcribe",
                    language_code="unknown",
                    with_diarization=False,
                ),
                _batch_bucket,
            )
            job_id = job.job_id
            if remember_job and job_id:
                remember_job(job_id)
            resume_upload = True

        if resume_upload:
            uploaded = call_with_backoff(
                lambda: job.upload_files([str(audio_path)]),
                _batch_bucket,
            )
            if uploaded is False:
                raise SarvamError("Batch upload failed", retryable=True)
            call_with_backoff(job.start, _batch_bucket)

        try:
            status = job.wait_until_complete(
                poll_interval=BATCH_POLL_SECONDS,
                timeout=BATCH_TIMEOUT_SECONDS,
            )
        except TimeoutError as exc:
            raise SarvamError("Batch job is still running", retryable=True) from exc

        if _job_state(status) != "Completed":
            raise SarvamError("Batch transcription failed", retryable=True)

        downloaded = call_with_backoff(
            lambda: job.download_outputs(str(output_dir)),
            _batch_bucket,
        )
        if downloaded is False:
            raise SarvamError("Batch download failed", retryable=True)
        result = _read_transcript(output_dir)
        result["job_id"] = job_id
        return result
