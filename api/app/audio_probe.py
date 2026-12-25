from __future__ import annotations

import json
import shutil
import subprocess
import tempfile
from pathlib import Path


ALLOWED_PREFIXES = (
    "audio/",
    "video/webm",
    "application/ogg",
)


def probe_audio(data: bytes, content_type: str | None) -> dict:
    if content_type and not any(content_type.startswith(p) for p in ALLOWED_PREFIXES):
        if content_type not in ("application/octet-stream", ""):
            raise ValueError("That file is not an audio recording")

    ffprobe = shutil.which("ffprobe")
    if not ffprobe:
        return {"duration_s": None, "codec": None, "format": content_type}

    with tempfile.NamedTemporaryFile(suffix=".bin", delete=False) as tmp:
        tmp.write(data)
        tmp_path = tmp.name
    try:
        result = subprocess.run(
            [
                ffprobe,
                "-v",
                "error",
                "-show_entries",
                "format=duration,format_name",
                "-show_streams",
                "-of",
                "json",
                tmp_path,
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        if result.returncode != 0:
            raise ValueError("Could not read that recording")
        info = json.loads(result.stdout or "{}")
        streams = info.get("streams") or []
        audio_streams = [s for s in streams if s.get("codec_type") == "audio"]
        if not audio_streams:
            raise ValueError("That file is not an audio recording")
        duration = info.get("format", {}).get("duration")
        duration_s = int(float(duration)) if duration else None
        return {
            "duration_s": duration_s,
            "codec": audio_streams[0].get("codec_name"),
            "format": info.get("format", {}).get("format_name"),
        }
    finally:
        Path(tmp_path).unlink(missing_ok=True)


def concat_mp3(parts: list[bytes]) -> bytes:
    if not parts:
        return b""
    if len(parts) == 1:
        return parts[0]
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        return b"".join(parts)
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        listing = []
        for index, part in enumerate(parts):
            path = root / f"part-{index}.mp3"
            path.write_bytes(part)
            listing.append(f"file '{path.as_posix()}'")
        list_path = root / "list.txt"
        list_path.write_text("\n".join(listing), encoding="utf-8")
        dest = root / "joined.mp3"
        result = subprocess.run(
            [
                ffmpeg,
                "-y",
                "-f",
                "concat",
                "-safe",
                "0",
                "-i",
                str(list_path),
                "-c",
                "copy",
                str(dest),
            ],
            capture_output=True,
            check=False,
        )
        if result.returncode == 0 and dest.exists():
            return dest.read_bytes()
    return b"".join(parts)


def make_playback_copy(source: Path, dest: Path) -> bool:
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        return False
    dest.parent.mkdir(parents=True, exist_ok=True)
    result = subprocess.run(
        [
            ffmpeg,
            "-y",
            "-i",
            str(source),
            "-vn",
            "-acodec",
            "aac",
            "-b:a",
            "64k",
            str(dest),
        ],
        capture_output=True,
        check=False,
    )
    return result.returncode == 0 and dest.exists()
