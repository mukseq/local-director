"""Checks for files people upload: what the bytes really are, how big, and how much a project may hold."""
import os
from pathlib import Path

MAX_FILE_MB = int(os.environ.get("CLAPBOARD_MAX_UPLOAD_MB", "200"))
MAX_PROJECT_MB = int(os.environ.get("CLAPBOARD_MAX_PROJECT_MB", "20000"))  # 0 turns the project limit off


class UploadError(ValueError):
    pass


def sniff(head: bytes):
    """('image'|'audio'|'video'|'', extension) from the first bytes of a file, ignoring its name."""
    if head[:8] == b"\x89PNG\r\n\x1a\n":
        return "image", ".png"
    if head[:3] == b"\xff\xd8\xff":
        return "image", ".jpg"
    if head[:4] == b"RIFF" and head[8:12] == b"WEBP":
        return "image", ".webp"
    if head[:6] in (b"GIF87a", b"GIF89a"):
        return "image", ".gif"
    if head[:4] == b"RIFF" and head[8:12] == b"WAVE":
        return "audio", ".wav"
    if head[:4] == b"fLaC":
        return "audio", ".flac"
    if head[:4] == b"OggS":
        return "audio", ".ogg"
    if head[:3] == b"ID3" or (len(head) > 1 and head[0] == 0xFF and head[1] & 0xE0 == 0xE0):
        return "audio", ".mp3"
    if head[4:8] == b"ftyp":
        return "video", ".mp4"
    if head[:4] == b"\x1aE\xdf\xa3":
        return "video", ".webm"
    return "", ""


def project_bytes(folder: Path) -> int:
    total = 0
    for root, _dirs, files in os.walk(folder):
        for n in files:
            try:
                total += (Path(root) / n).stat().st_size
            except OSError:
                pass
    return total


def check(f, kind: str, allowed_ext, project_folder: Path = None) -> str:
    """Validate a werkzeug FileStorage. Returns the extension to save it under. Raises UploadError."""
    ext = Path(f.filename or "").suffix.lower()
    if ext not in allowed_ext:
        raise UploadError("That file type isn't accepted here.")
    stream = f.stream
    head = stream.read(16)
    stream.seek(0, os.SEEK_END)
    size = stream.tell()
    stream.seek(0)
    if size == 0:
        raise UploadError("That file is empty.")
    if size > MAX_FILE_MB * 1024 * 1024:
        raise UploadError(f"That file is {size // (1024 * 1024)} MB. The limit is {MAX_FILE_MB} MB.")
    if project_folder is not None and MAX_PROJECT_MB and project_folder.exists():
        if project_bytes(project_folder) + size > MAX_PROJECT_MB * 1024 * 1024:
            raise UploadError(f"This project is over its {MAX_PROJECT_MB} MB limit. Delete old takes or raise CLAPBOARD_MAX_PROJECT_MB.")
    seen, real = sniff(head)
    if kind == "image":
        if seen != "image" or real not in (".png", ".jpg", ".webp"):
            raise UploadError("That isn't a real png / jpg / webp picture (its contents don't match its name).")
        return real if ext not in (".jpg", ".jpeg") else ext  # the real type wins over a wrong extension
    if kind == "audio":
        if seen == "audio" or (ext == ".m4a" and head[4:8] == b"ftyp"):
            return ext
        raise UploadError("That isn't a real sound file (its contents don't match its name).")
    raise UploadError("Unknown upload type.")
