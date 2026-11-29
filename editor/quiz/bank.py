"""Load the quiz bank. Question files are read only; nothing here writes them."""

from __future__ import annotations

import json
from pathlib import Path


PROJECT = Path(__file__).resolve().parents[2]
BANK_ROOT = PROJECT / "quiz_mode"

TYPE_FOLDERS = {
    "definition": "definitions",
    "identification": "identification",
    "concept": "concept",
    "formula": "formulas",
}
DIFFICULTIES = ("easy", "medium", "hard", "extreme")


class Question:
    """One bank file. Fields the player reads are copied off the JSON dict."""

    def __init__(self, data, path):
        self.data = data
        self.path = Path(path)
        self.id = data["id"]
        self.section = str(data.get("section") or "")
        chapter, _, rest = self.section.partition(".")
        self.chapter = int(chapter) if chapter.isdigit() else 0
        self.section_number = int(rest) if rest.isdigit() else 0
        self.type = data.get("type") or ""
        self.difficulty = data.get("difficulty") or ""
        self.source = data.get("source") or ""
        self.term = data.get("term") or ""
        self.prompt = data.get("prompt") or ""
        self.styles = list(data.get("styles") or [])
        self.blanks = [str(item) for item in (data.get("blanks") or [])]
        self.statement = data.get("statement") or ""
        self.choices = [str(item) for item in (data.get("choices") or [])]
        self.choice_index = data.get("choice_index")
        self.response_prompt = data.get("response_prompt") or self.prompt
        self.response_answer = data.get("response_answer") or self.statement
        self.compute = bool(data.get("compute"))
        self.cited = data.get("cited") or ""
        self.target = data.get("target")
        graph = data.get("graph") or {}
        self.vertices = list(graph.get("vertices") or [])
        self.edges = list(graph.get("edges") or [])
        self.routes = list(graph.get("routes") or [])
        self.correct = [str(item) for item in (data.get("correct") or [])]
        self.count = int(data.get("count") or len(self.correct))
        self.found_limit = data.get("found_limit", 1)
        self.reason = data.get("reason") or ""
        self.marked = [str(item) for item in (data.get("marked") or [])]
        self.built = [str(item) for item in (data.get("built") or [])]
        self.points = list(data.get("points") or [])
        self.dual = data.get("dual")
        self.board_flags = dict(data.get("board") or {})

    def __repr__(self):
        return f"Question({self.id})"


class Bank:
    def __init__(self, questions, errors=None):
        self.questions = list(questions)
        self.errors = list(errors or [])
        self._by_section = {}
        for question in self.questions:
            self._by_section.setdefault(question.section, []).append(question)

    @property
    def chapter_numbers(self):
        return sorted({question.chapter for question in self.questions if question.chapter})

    def sections_of(self, chapter):
        found = {question.section for question in self.questions if question.chapter == chapter}
        return sorted(found, key=lambda section: [int(part) for part in section.split(".") if part.isdigit()])

    def matching(self, sections, types, difficulty):
        wanted = set(sections)
        kinds = set(types)
        return [
            question for question in self.questions
            if question.section in wanted
            and question.type in kinds
            and question.difficulty == difficulty
        ]


def chapter_section_label(section_id):
    """'6.1' -> 'Chapter 6, Section 1'."""
    chapter, _, rest = str(section_id).partition(".")
    if rest:
        return f"Chapter {int(chapter)}, Section {int(rest)}"
    return f"Chapter {chapter}"


def load_bank(root=None):
    """Read every question file under quiz_mode/. Tools and notes are skipped."""
    folder = Path(root) if root is not None else BANK_ROOT
    questions = []
    errors = []
    if not folder.is_dir():
        return Bank([], [(folder, "quiz bank folder is missing")])
    for path in sorted(folder.rglob("*.json")):
        if "tools" in path.parts:
            continue
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            questions.append(Question(data, path))
        except (OSError, json.JSONDecodeError, KeyError, TypeError, ValueError) as exc:
            errors.append((path, str(exc)))
    return Bank(questions, errors)
