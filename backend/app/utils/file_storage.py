import os
import re
import uuid
from pathlib import Path
from app.config import get_settings

settings = get_settings()


def ensure_upload_dir() -> Path:
    upload_path = Path(settings.UPLOAD_DIR)
    upload_path.mkdir(parents=True, exist_ok=True)
    return upload_path


def sanitize_filename(filename: str) -> str:
    """Strip directory components and unsafe characters from an uploaded filename."""
    base = os.path.basename(filename or "resume")
    cleaned = re.sub(r"[^a-zA-Z0-9._-]", "_", base)
    return cleaned[:200] or "resume"


def save_uploaded_file(content: bytes, original_filename: str) -> str:
    """Save uploaded bytes under a random UUID filename and return the stored filename."""
    upload_dir = ensure_upload_dir()
    ext = Path(original_filename).suffix.lower()
    stored_name = f"{uuid.uuid4().hex}{ext}"
    file_path = upload_dir / stored_name
    with open(file_path, "wb") as f:
        f.write(content)
    return stored_name


def secure_delete_file(stored_filename: str | None) -> None:
    """Overwrite file bytes before unlinking to securely remove resume files."""
    if not stored_filename:
        return
    upload_dir = ensure_upload_dir()
    file_path = (upload_dir / os.path.basename(stored_filename)).resolve()
    if not str(file_path).startswith(str(upload_dir.resolve())):
        return
    if file_path.exists() and file_path.is_file():
        try:
            size = file_path.stat().st_size
            if size > 0:
                with open(file_path, "r+b") as f:
                    f.write(b"\x00" * size)
                    f.flush()
            file_path.unlink(missing_ok=True)
        except OSError:
            file_path.unlink(missing_ok=True)
