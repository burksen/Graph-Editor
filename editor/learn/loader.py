"""Read and write one chapter JSON file.

Edit this file for: loading a chapter from disk. The shape of the data
lives in model.py.
"""

from __future__ import annotations

import json
from pathlib import Path

from .model import Chapter, LearnDataError, chapter_from_dict


def sample_chapter_path() -> Path:
    """Chapter 1 file shipped with the editor."""
    return Path(__file__).resolve().parents[2] / "lessons" / "chapter_01.json"


def load_chapter(path: str | Path) -> Chapter:
    """Read a chapter JSON file. Raise LearnDataError if it cannot be used."""
    file_path = Path(path)
    try:
        text = file_path.read_text(encoding="utf-8")
    except OSError as err:
        raise LearnDataError(f"cannot read {file_path}: {err}") from err
    try:
        data = json.loads(text)
    except json.JSONDecodeError as err:
        raise LearnDataError(f"{file_path}: invalid JSON ({err})") from err
    try:
        return chapter_from_dict(data)
    except LearnDataError as err:
        raise LearnDataError(f"{file_path}: {err}") from err


def load_sample_chapter() -> Chapter:
    return load_chapter(sample_chapter_path())


def load_chapters_from_dir(path: str | Path | None = None) -> tuple[list[Chapter], list[str]]:
    """Load every chapter JSON in a folder.

    Returns the chapters that loaded, in chapter-number order, and a list of
    error strings for files that did not. One bad file does not drop the rest.
    """
    directory = Path(path) if path is not None else sample_chapter_path().parent
    if not directory.is_dir():
        return [], [f"cannot read {directory}: not a folder"]
    chapters: list[Chapter] = []
    errors: list[str] = []
    for file_path in sorted(directory.glob("*.json")):
        try:
            chapters.append(load_chapter(file_path))
        except LearnDataError as err:
            errors.append(str(err))
    chapters.sort(key=lambda chapter: (chapter.number, chapter.title.lower()))
    return chapters, errors


def save_chapter(chapter: Chapter, path: str | Path) -> None:
    """Write a chapter as JSON. The file is the canonical form from to_dict."""
    file_path = Path(path)
    file_path.parent.mkdir(parents=True, exist_ok=True)
    payload = json.dumps(chapter.to_dict(), indent=2) + "\n"
    file_path.write_text(payload, encoding="utf-8")
