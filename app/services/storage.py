"""Storage abstraction for pipeline artifacts.

Artifacts are stored on the local filesystem under ``settings.data_dir``.
"""
from __future__ import annotations

from pathlib import Path
from typing import Any

from app.config import settings
from app.core.exceptions import StorageError
from app.utils import file_utils


class LocalStorage:
    """Local-filesystem artifact store rooted at ``settings.data_dir``."""

    def __init__(self, root: Path | None = None) -> None:
        self.root = root or settings.data_dir
        try:
            settings.ensure_directories()
        except OSError as exc:  # pragma: no cover - environment dependent
            raise StorageError(f"Could not initialise data directories: {exc}") from exc

    # -- uploads ----------------------------------------------------------- #
    def save_upload(self, filename: str, data: bytes) -> Path:
        path = settings.uploads_dir / filename
        return file_utils.write_bytes(path, data)

    # -- extracted text ---------------------------------------------------- #
    def save_text(self, name: str, text: str) -> Path:
        path = settings.extracted_text_dir / name
        return file_utils.write_text(path, text)

    # -- extracted images -------------------------------------------------- #
    def save_inspection_image(self, name: str, data: bytes) -> Path:
        return file_utils.write_bytes(settings.inspection_images_dir / name, data)

    def save_thermal_image(self, name: str, data: bytes) -> Path:
        return file_utils.write_bytes(settings.thermal_images_dir / name, data)

    # -- intermediate json ------------------------------------------------- #
    def save_json(self, name: str, payload: Any) -> Path:
        return file_utils.write_json(settings.intermediate_json_dir / name, payload)

    def load_json(self, name: str) -> Any:
        path = settings.intermediate_json_dir / name
        if not path.is_file():
            raise StorageError(f"Artifact not found: {path}")
        return file_utils.read_json(path)

    # -- reports ----------------------------------------------------------- #
    def report_path(self, name: str) -> Path:
        file_utils.ensure_dir(settings.generated_reports_dir)
        return settings.generated_reports_dir / name

    def rel(self, path: Path) -> str:
        return file_utils.relative_to(path, self.root)


def get_storage() -> LocalStorage:
    """Factory returning the local storage backend."""
    return LocalStorage()
