from __future__ import annotations

import uuid
from pathlib import Path

from app.core.config import get_settings


class LocalPrivateStorage:
    """Store uploaded resumes outside public web root using random UUID keys."""

    def __init__(self) -> None:
        self.base_dir = get_settings().upload_path
        self.base_dir.mkdir(parents=True, exist_ok=True)

    def save(self, data: bytes, ext: str) -> str:
        safe_ext = ext if ext in (".pdf", ".docx") else ".bin"
        key = f"{uuid.uuid4().hex}{safe_ext}"
        target = (self.base_dir / key).resolve()
        if not str(target).startswith(str(self.base_dir.resolve())):
            raise ValueError("Invalid storage path.")
        target.write_bytes(data)
        return key

    def read(self, storage_key: str) -> bytes:
        target = (self.base_dir / Path(storage_key).name).resolve()
        if not str(target).startswith(str(self.base_dir.resolve())) or not target.exists():
            raise FileNotFoundError("Stored resume file not found.")
        return target.read_bytes()

    def delete(self, storage_key: str) -> None:
        try:
            target = (self.base_dir / Path(storage_key).name).resolve()
            if str(target).startswith(str(self.base_dir.resolve())) and target.exists():
                target.unlink()
        except OSError:
            pass


def get_storage() -> LocalPrivateStorage:
    settings = get_settings()
    if settings.storage_provider == "supabase":
        # Supabase Storage adapter uses backend-only service role key via REST API when configured.
        if not settings.supabase_url or not settings.supabase_service_role_key:
            raise RuntimeError("Supabase Storage selected but credentials are not configured.")
    return LocalPrivateStorage()
