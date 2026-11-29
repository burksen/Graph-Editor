"""A quiz, chapter test, or exam: the questions, the score, and the study report."""

from __future__ import annotations

from datetime import date
from pathlib import Path

from .grade import STYLE_LABELS, correct_text, shown_prompt


DEFAULT_AMOUNT = {"quiz": 10, "test": 25, "exam": 40}
RESULT_DIR = {"quiz": "quiz_results", "test": "test_results", "exam": "exam_results"}
KIND_LABEL = {"quiz": "Quiz", "test": "Chapter Test", "exam": "Exam"}


def amount_bounds(pool_size, default):
    """Slider min, max, and the clamped default. Min is 5, or the bank size when smaller."""
    size = int(pool_size)
    if size <= 0:
        return 0, 0, 0
    low = min(5, size)
    high = size
    value = min(max(int(default), low), high)
    return low, high, value


def unique_result_path(directory, stem):
    """stem.txt, then stem_2.txt, stem_3.txt, ... when the name is already taken."""
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    first = directory / f"{stem}.txt"
    if not first.exists():
        return first
    number = 2
    while True:
        candidate = directory / f"{stem}_{number}.txt"
        if not candidate.exists():
            return candidate
        number += 1


class Attempt:
    """One question inside a round, including a locked answer once it is submitted."""

    def __init__(self, question, style):
        self.question = question
        self.style = style
        self.phase = "open"  # open, self_grade, locked
        self.tentative = None
        self.self_mark = None
        self.user_answer = ""
        self.correct_answer = ""
        self.right = None
        self.found_ids = []
        self.revealed = False
        self.draft = []
        self.user_text = ""
        self.blank_values = []

    @property
    def prompt_used(self):
        return shown_prompt(self.question, self.style)


class Session:
    def __init__(
        self, *, kind, attempts, difficulty, scope_label, section, chapters,
        results_root, today=None, title="",
    ):
        self.kind = kind
        self.attempts = list(attempts)
        self.difficulty = difficulty
        self.scope_label = scope_label
        self.section = section
        self.chapters = list(chapters)
        self.results_root = Path(results_root)
        self.today = today or date.today()
        self.title = title
        self.index = 0
        self.score = 0
        self.results_path = None
        self.finished = False
        self.live_index = 0

    @property
    def total(self):
        return len(self.attempts)

    @property
    def current(self):
        return self.attempts[self.index]

    @property
    def complete(self):
        return bool(self.attempts) and all(attempt.phase == "locked" for attempt in self.attempts)

    def _sync_live(self):
        for index, attempt in enumerate(self.attempts):
            if attempt.phase != "locked":
                self.live_index = index
                return
        self.live_index = max(0, self.total - 1)

    def can_move(self, delta):
        target = self.index + delta
        if target < 0 or target >= self.total:
            return False
        # Already-answered questions, plus the one still open. Nothing past that.
        return target <= self.live_index

    def move(self, delta):
        if not self.can_move(delta):
            return False
        self.index += delta
        return True

    def lock_current(self, *, right, user_answer, correct_answer, found_ids=None):
        attempt = self.current
        if attempt.phase == "locked":
            return
        attempt.phase = "locked"
        attempt.right = bool(right)
        attempt.user_answer = user_answer
        attempt.correct_answer = correct_answer
        if found_ids is not None:
            attempt.found_ids = list(found_ids)
        if right:
            self.score += 1
        self._sync_live()

    def filename_stem(self):
        stamp = self.today.strftime("%m-%d-%y")
        if self.kind == "quiz":
            return f"{self.section}_{stamp}"
        if self.kind == "test":
            return f"{self.chapters[0]}_{stamp}"
        numbers = "_".join(str(number) for number in sorted(set(self.chapters)))
        return f"{numbers}_{stamp}"

    def results_dir(self):
        return self.results_root / RESULT_DIR[self.kind]

    def report_text(self):
        lines = [
            "Graph Editor study report",
            f"Mode: {KIND_LABEL.get(self.kind, self.kind)}",
            f"Scope: {self.scope_label}",
            f"Difficulty: {str(self.difficulty).capitalize()}",
            f"Date: {self.today.strftime('%m-%d-%y')}",
            f"Questions: {self.total}",
            f"Score: {self.score} / {self.total}",
            "",
        ]
        for number, attempt in enumerate(self.attempts, 1):
            question = attempt.question
            lines.append(f"{number}. {question.id}")
            lines.append(f"   Type: {question.type}")
            lines.append(f"   Term: {question.term}")
            if attempt.style:
                lines.append(f"   Style: {STYLE_LABELS.get(attempt.style, attempt.style)}")
            if question.type == "identification":
                lines.append(f"   Target: {question.target}")
            lines.append(f"   Prompt: {attempt.prompt_used}")
            lines.append(f"   Your answer: {attempt.user_answer}")
            lines.append(f"   Correct answer: {attempt.correct_answer}")
            lines.append(f"   Result: {'right' if attempt.right else 'wrong'}")
            if question.type == "identification":
                lines.append(f"   Found: {len(attempt.found_ids)} of {question.count}")
                if attempt.revealed:
                    lines.append("   Revealed: yes (revealed objects were not counted)")
            if question.reason and attempt.phase == "locked":
                lines.append(f"   Reason: {question.reason}")
            if question.cited:
                lines.append(f"   Cited: {question.cited}")
            lines.append("")
        lines.append(f"Final score: {self.score} / {self.total}")
        lines.append("")
        return "\n".join(lines)

    def write_report(self):
        path = unique_result_path(self.results_dir(), self.filename_stem())
        path.write_text(self.report_text(), encoding="utf-8")
        self.results_path = path
        self.finished = True
        return path


def make_attempt(question, rng):
    """Pick a style at random when the file allows more than one."""
    if question.type == "identification":
        return Attempt(question, None)
    styles = list(question.styles) or ["response"]
    return Attempt(question, rng.choice(styles))


def correct_answer_for(attempt):
    return correct_text(attempt.question, attempt.style)
