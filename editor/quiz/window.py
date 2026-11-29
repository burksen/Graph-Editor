"""Quiz Mode window.

Chapter list on the left, the board in the middle, and the score beside the
board. There is no tool panel. Opening Quiz Mode again raises this window.
"""

from __future__ import annotations

import random
import re
import tkinter as tk
from datetime import date
from tkinter import messagebox

from ..widgets import flat_button
from .bank import PROJECT, chapter_section_label, load_bank
from .board import QuizBoard
from .grade import (
    STYLE_LABELS,
    blank_matches,
    card_blanks,
    correct_text,
    format_user_blanks,
    grade_card,
    grade_choice,
    grade_ident,
    is_numeric_token,
    numeric_value,
    shown_prompt,
)
from .session import DEFAULT_AMOUNT, KIND_LABEL, Attempt, Session, make_attempt


TITLES = {
    "definition": "Def",
    "formula": "Formula",
    "concept": "Concept",
    "identification": "Identify",
}
HINTS = {
    "vertex": "Click a vertex, then press Enter.",
    "edge": "Click an edge, then press Enter.",
    "face": "Click inside a face, then press Enter. The blank margin is the outer face.",
    "point": "Click a marked point (a diamond), then press Enter.",
    "route": "Click a route, or its name below, then press Enter. Where routes share an edge, the shorter one is selected.",
}
TYPE_CHECKS = (
    ("definition", "Definitions (fill in the blank, multiple choice, free response)"),
    ("identification", "Identification"),
    ("concept", "Concept Questions"),
    ("formula", "Formulas (fill in the blank, multiple choice, free response)"),
)


def open_quiz_window(master):
    """Open Quiz Mode, or bring the existing window forward."""
    root = master
    while not getattr(root, "_is_root_editor", False):
        parent = getattr(root, "master", None)
        if parent is None:
            break
        root = parent
    existing = getattr(root, "_quiz_window", None)
    if existing is not None:
        try:
            if existing.winfo_exists():
                existing.deiconify()
                existing.lift()
                existing.focus_force()
                return existing
        except tk.TclError:
            pass
    window = QuizWindow(root)
    root._quiz_window = window
    return window


def ident_message(attempt):
    if not attempt.right:
        return "Incorrect."
    extra = attempt.question.count - len(attempt.found_ids)
    if extra <= 0:
        return "Correct."
    verb = "is" if extra == 1 else "are"
    return f"Correct. There {verb} {extra} more."


def legend_lines(question):
    if question is None or question.type != "identification":
        return []
    lines = []
    if any(edge.get("directed") for edge in question.edges):
        lines.append("Arrows run from tail to head.")
    if any(edge.get("label") or edge.get("color") or "capacity" in edge for edge in question.edges):
        lines.append("Colors and labels are drawn on the edges.")
    if question.marked:
        lines.append("A gold ring is marked. The double ring is the special vertex.")
    if question.built:
        lines.append("A gray halo is an edge already built.")
    if question.points:
        lines.append("Diamonds are marked points, not vertices.")
    if question.dual:
        lines.append("Purple, dashed, is the dual.")
    if question.target == "face":
        lines.append("Shaded regions are the bounded faces.")
    return lines


def _partial_number(proposed):
    """True while a number or fraction is only partly typed, such as '8/' or '1.'."""
    return re.fullmatch(r"[+-]?(?:\d+\.?\d*|\.\d*)?(?:\s*/\s*[+-]?\d*)?", proposed or "") is not None


class QuizWindow(tk.Toplevel):
    def __init__(self, master):
        super().__init__(master)
        self.title("Quiz Mode")
        self._quiz_mode = True
        self.bank = load_bank()
        self.session = None
        self.shown = None
        self.results_root = PROJECT
        self.today = None
        self.rng = random.Random()
        self.open_chapter = None
        self.setup_dialog = None
        self._saved_note = ""
        self._busy = False
        self._resize_job = None
        self._pan = None
        self._left_on = False
        self._right_on = False
        self.entries = []
        self.chips = []
        self.status_label = None
        self.tell = lambda title, message, **kwargs: messagebox.showinfo(title, message, **kwargs)
        self.minsize(1000, 520)
        try:
            origin_x = master.winfo_rootx() + 40
            origin_y = master.winfo_rooty() + 40
        except tk.TclError:
            origin_x, origin_y = 40, 40
        self.geometry(f"1280x760+{origin_x}+{origin_y}")
        self._build()
        self.protocol("WM_DELETE_WINDOW", self._close)
        self._show_welcome()
        self.lift()
        try:
            self.focus_force()
        except tk.TclError:
            pass

    def _close(self):
        root = self.master
        while not getattr(root, "_is_root_editor", False):
            parent = getattr(root, "master", None)
            if parent is None:
                break
            root = parent
        if getattr(root, "_quiz_window", None) is self:
            root._quiz_window = None
        self.destroy()

    def _build(self):
        self.configure(bg="#ececec")
        self._build_chapters()
        self.score_frame = tk.Frame(self, width=176, bg="#ececec")
        self.score_frame.pack(side="right", fill="y")
        self.score_frame.pack_propagate(False)
        self._build_score()
        self.board_frame = tk.Frame(self, bg="white")
        self.board_frame.pack(side="left", fill="both", expand=True)
        self.canvas = tk.Canvas(
            self.board_frame, bg="white", highlightthickness=1, highlightbackground="#888",
        )
        self.canvas.pack(fill="both", expand=True, padx=8, pady=8)
        self.board = QuizBoard(self.canvas)
        self.card = tk.Frame(
            self.board_frame, bg="white", highlightbackground="#888888", highlightthickness=1,
        )
        self.found_label = tk.Label(
            self.board_frame, text="", bg="white", fg="#1f3b57", font=("Helvetica", 11, "bold"),
        )
        self.submit_btn = flat_button(
            self.board_frame, text="Submit", command=self.submit,
            font=("Helvetica", 11, "bold"), padx=12, pady=4,
        )
        self.reveal_btn = flat_button(
            self.board_frame, text="Reveal all", command=self.reveal,
            font=("Helvetica", 11), padx=8, pady=4,
        )
        self.submit_btn.place(x=20, rely=1.0, y=-16, anchor="sw")
        self.nav = tk.Frame(self.board_frame, bg="white")
        self.nav.place(relx=1.0, rely=1.0, x=-16, y=-16, anchor="se")
        self.prev_btn = flat_button(
            self.nav, text="◀", command=lambda: self._go(-1),
            font=("Helvetica", 14), padx=8, pady=2,
        )
        self.prev_btn.pack(side="left", padx=2)
        self.next_btn = flat_button(
            self.nav, text="▶", command=lambda: self._go(1),
            font=("Helvetica", 14), padx=8, pady=2,
        )
        self.next_btn.pack(side="left", padx=2)
        self.canvas.bind("<Button-1>", self._on_click)
        self.canvas.bind("<MouseWheel>", self._on_wheel)
        self.canvas.bind("<Button-4>", self._on_wheel)
        self.canvas.bind("<Button-5>", self._on_wheel)
        self.canvas.bind("<Button-2>", self._pan_down)
        self.canvas.bind("<B2-Motion>", self._pan_drag)
        self.bind("<Return>", self._on_enter)
        self.bind("<KP_Enter>", self._on_enter)
        self.bind("<Left>", self._on_left)
        self.bind("<Right>", self._on_right)
        for digit in ("1", "2", "3", "4", "5", "6", "7", "8", "9"):
            self.bind(digit, self._on_digit)
            self.bind(f"<KP_{digit}>", self._on_digit)
        self.bind("r", self._on_mark_key)
        self.bind("R", self._on_mark_key)
        self.bind("w", self._on_mark_key)
        self.bind("W", self._on_mark_key)
        self.board_frame.bind("<Configure>", self._on_board_configure)

    def _build_score(self):
        frame = self.score_frame
        tk.Label(
            frame, text="Score", bg="#ececec", fg="black", font=("Helvetica", 12, "bold"),
        ).pack(anchor="w", padx=12, pady=(12, 0))
        self.score_value = tk.Label(
            frame, text="—", bg="#ececec", fg="black", font=("Helvetica", 26, "bold"),
        )
        self.score_value.pack(anchor="w", padx=12)
        self.progress_label = tk.Label(
            frame, text="", bg="#ececec", fg="black", font=("Helvetica", 10),
            justify="left", anchor="w", wraplength=152,
        )
        self.progress_label.pack(anchor="w", padx=12, pady=(8, 0))
        self.scope_value = tk.Label(
            frame, text="", bg="#ececec", fg="black", font=("Helvetica", 10),
            justify="left", anchor="w", wraplength=152,
        )
        self.scope_value.pack(anchor="w", padx=12, pady=(8, 0))
        self.legend = tk.Label(
            frame, text="", bg="#ececec", fg="#333333", font=("Helvetica", 8),
            justify="left", anchor="w", wraplength=152,
        )
        self.legend.pack(side="bottom", anchor="w", padx=12, pady=12)

    def _build_chapters(self):
        bar = tk.Frame(self, width=210, bg="#ececec")
        bar.pack(side="left", fill="y")
        bar.pack_propagate(False)
        tk.Label(
            bar, text="Chapters", bg="#ececec", fg="black", font=("Helvetica", 11, "bold"),
        ).pack(side="top", pady=(8, 4))
        self.exam_btn = flat_button(
            bar, text="Exam", command=self._begin_exam,
            font=("Helvetica", 11, "bold"), padx=8, pady=6,
        )
        self.exam_btn.pack(side="bottom", fill="x", padx=8, pady=(4, 10))
        self.chapter_status = tk.Label(
            bar, text="", bg="#ececec", fg="black", justify="left", anchor="w",
            wraplength=190, font=("Helvetica", 8),
        )
        self.chapter_status.pack(side="bottom", fill="x", padx=8, pady=(2, 4))
        wrap = tk.Frame(bar, bg="#ececec")
        wrap.pack(side="top", fill="both", expand=True)
        scroll = tk.Scrollbar(wrap, orient="vertical")
        canvas = tk.Canvas(
            wrap, bg="#ececec", highlightthickness=0, yscrollcommand=scroll.set, width=180,
        )
        scroll.config(command=canvas.yview)
        scroll.pack(side="right", fill="y")
        canvas.pack(side="left", fill="both", expand=True)
        inner = tk.Frame(canvas, bg="#ececec")
        window_id = canvas.create_window((0, 0), window=inner, anchor="nw")

        def fit_inner(_event=None):
            box = canvas.bbox("all")
            if box is not None:
                canvas.configure(scrollregion=box)

        def fit_width(event):
            canvas.itemconfigure(window_id, width=event.width)

        inner.bind("<Configure>", fit_inner)
        canvas.bind("<Configure>", fit_width)
        self._chapter_canvas = canvas
        self._chapter_list = inner
        self._rebuild_chapters()

    def _rebuild_chapters(self):
        inner = self._chapter_list
        for child in inner.winfo_children():
            child.destroy()
        if self.bank.errors and not self.bank.questions:
            tk.Label(
                inner, text="The question bank did not load.", bg="#ececec", fg="#7a1f1f",
                wraplength=180, justify="left",
            ).pack(anchor="w", padx=6, pady=6)
        for number in self.bank.chapter_numbers:
            selected = self.open_chapter == number
            button = flat_button(
                inner, text=f"Chapter {number}", anchor="w",
                font=("Helvetica", 11, "bold" if selected else "normal"),
                padx=6, pady=4,
                command=lambda n=number: self._toggle_chapter(n),
            )
            if selected:
                button.configure(relief="sunken", bg="#d7d7d7")
            button.pack(fill="x", padx=6, pady=(6, 1))
            self._bind_wheel(button)
            if not selected:
                continue
            for section in self.bank.sections_of(number):
                section_button = flat_button(
                    inner, text=f"Section {section.split('.')[-1]}", anchor="w",
                    font=("Helvetica", 10), padx=6, pady=3,
                    command=lambda s=section: self._begin_quiz(s),
                )
                section_button.pack(fill="x", padx=(18, 6), pady=1)
                self._bind_wheel(section_button)
            test_button = flat_button(
                inner, text="Chapter Test", anchor="w",
                font=("Helvetica", 10, "bold"), padx=6, pady=4,
                command=lambda n=number: self._begin_test(n),
            )
            test_button.pack(fill="x", padx=(18, 6), pady=(2, 4))
            self._bind_wheel(test_button)
        self._chapter_list.update_idletasks()
        box = self._chapter_canvas.bbox("all")
        if box is not None:
            self._chapter_canvas.configure(scrollregion=box)
        count = len(self.bank.chapter_numbers)
        self.chapter_status.configure(
            text=f"{count} chapters" if count != 1 else "1 chapter"
        )

    def _bind_wheel(self, widget):
        canvas = self._chapter_canvas

        def wheel(event):
            delta = getattr(event, "delta", 0) or 0
            if delta:
                steps = int(-delta / 120) or (-1 if delta > 0 else 1)
            elif getattr(event, "num", None) == 4:
                steps = -1
            elif getattr(event, "num", None) == 5:
                steps = 1
            else:
                return
            canvas.yview_scroll(steps, "units")
            return "break"

        widget.bind("<MouseWheel>", wheel)
        widget.bind("<Button-4>", wheel)
        widget.bind("<Button-5>", wheel)

    def _toggle_chapter(self, number):
        self.open_chapter = None if self.open_chapter == number else number
        self._rebuild_chapters()

    def _begin_quiz(self, section):
        self._open_setup(
            kind="quiz",
            title=f"QUIZ MODE: {chapter_section_label(section)}",
            sections=[section],
            chapters=[int(section.split(".")[0])],
            scope_label=chapter_section_label(section),
            section=section,
        )

    def _begin_test(self, chapter):
        self._open_setup(
            kind="test",
            title=f"QUIZ MODE: Chapter {chapter} Test",
            sections=self.bank.sections_of(chapter),
            chapters=[chapter],
            scope_label=f"Chapter {chapter}",
            section=None,
        )

    def _begin_exam(self):
        self.exam_dialog = ExamPicker(self, self.bank.chapter_numbers, self._exam_chosen)

    def _exam_chosen(self, chapters):
        sections = []
        for chapter in chapters:
            sections.extend(self.bank.sections_of(chapter))
        label = "Chapters " + ", ".join(str(number) for number in chapters)
        self._open_setup(
            kind="exam",
            title="QUIZ MODE: Exam",
            sections=sections,
            chapters=list(chapters),
            scope_label=label,
            section=None,
        )

    def _open_setup(self, *, kind, title, sections, chapters, scope_label, section):
        def pool_fn(types, difficulty):
            return self.bank.matching(sections, types, difficulty)

        def on_confirm(pool, amount, difficulty):
            self.start_round(
                kind=kind, pool=pool, amount=amount, difficulty=difficulty,
                scope_label=scope_label, section=section, chapters=chapters, title=title,
            )

        self.setup_dialog = SetupDialog(
            self, title=title, pool_fn=pool_fn,
            default_amount=DEFAULT_AMOUNT[kind], on_confirm=on_confirm,
        )

    def start_round(self, *, kind, pool, amount, difficulty, scope_label, section, chapters, title):
        rng = self.rng or random.Random()
        chosen = rng.sample(list(pool), int(amount))
        attempts = [make_attempt(question, rng) for question in chosen]
        self.session = Session(
            kind=kind, attempts=attempts, difficulty=difficulty, scope_label=scope_label,
            section=section, chapters=chapters, results_root=self.results_root,
            today=self.today or date.today(), title=title,
        )
        self._saved_note = ""
        self._render_attempt(self.session.current)

    def load_session(self, session):
        """Show a session built by a test, or any caller that already chose the questions."""
        session.results_root = self.results_root
        self.session = session
        self._saved_note = ""
        self._render_attempt(session.current)

    def preview(self, question, style=None):
        """Draw one bank file without starting a scored round."""
        if self._resize_job is not None:
            try:
                self.after_cancel(self._resize_job)
            except tk.TclError:
                pass
            self._resize_job = None
        if question.type == "identification":
            style = None
        elif style is None:
            style = (question.styles or ["response"])[0]
        self.session = None
        self._render_attempt(Attempt(question, style))

    def _show_welcome(self):
        self.session = None
        self.shown = None
        self.board.clear()
        self._clear_card()
        tk.Label(
            self.card, text="Quiz Mode", bg="white", fg="black",
            font=("Helvetica", 16, "bold"), anchor="w",
        ).pack(fill="x", padx=12, pady=(10, 2))
        tk.Label(
            self.card,
            text="Choose a section, a chapter test, or an exam.\n"
                 "Answers are submitted with Enter, or with Submit.",
            bg="white", fg="black", justify="left", anchor="w", wraplength=460,
        ).pack(fill="x", padx=12, pady=(0, 10))
        self._place_card()
        self._update_chrome()
        self._update_score(None)

    def _clear_card(self):
        for child in self.card.winfo_children():
            child.destroy()
        self.entries = []
        self.chips = []
        self.status_label = None

    def _wrap(self):
        width = self.board_frame.winfo_width()
        if width < 80:
            width = 720
        return max(280, width - 80)

    def _render_attempt(self, attempt):
        self.shown = attempt
        self._clear_card()
        question = attempt.question
        self._heading(question, attempt)
        if question.type == "identification":
            self._build_ident(attempt)
        elif attempt.style == "blank":
            self._build_blank(attempt)
        elif attempt.style == "choice":
            self._build_choice(attempt)
        else:
            self._build_response(attempt)
        self._feedback(attempt)
        self._place_card()
        if question.type == "identification":
            self.board.set_question(question)
            self._fit_board()
            self._repaint()
            self.found_label.configure(text=f"Found {len(attempt.found_ids)} of {question.count}")
            self.found_label.place(x=20, rely=1.0, y=-56, anchor="sw")
            self.found_label.lift()
        else:
            self.board.clear()
            self.found_label.place_forget()
        self._update_chrome()
        self._update_score(attempt)
        self.submit_btn.lift()
        self.nav.lift()

    def _heading(self, question, attempt):
        prefix = TITLES.get(question.type, question.type.title())
        tk.Label(
            self.card, text=f"{prefix}: {question.term}", bg="white", fg="black",
            font=("Helvetica", 14, "bold"), anchor="w", justify="left", wraplength=self._wrap(),
        ).pack(fill="x", padx=10, pady=(8, 0))
        if question.source:
            tk.Label(
                self.card, text=question.source, bg="white", fg="#666666",
                font=("Helvetica", 9), anchor="w",
            ).pack(fill="x", padx=10)
        style = STYLE_LABELS.get(attempt.style or "")
        if style:
            tk.Label(
                self.card, text=style.capitalize(), bg="white", fg="#444444",
                font=("Helvetica", 9, "italic"), anchor="w",
            ).pack(fill="x", padx=10)

    def _build_ident(self, attempt):
        question = attempt.question
        tk.Label(
            self.card, text=shown_prompt(question, None), bg="white", fg="black",
            wraplength=self._wrap(), justify="left", anchor="w",
        ).pack(fill="x", padx=10, pady=(6, 2))
        if attempt.phase == "open":
            tk.Label(
                self.card, text=HINTS.get(question.target, "Click the answer, then press Enter."),
                bg="white", fg="#555555", font=("Helvetica", 9), anchor="w", wraplength=self._wrap(),
            ).pack(fill="x", padx=10)
        if question.target != "route":
            return
        for route in question.routes:
            text = f"{route.get('id')}: {'–'.join(route.get('vertices') or [])}"
            chip = flat_button(
                self.card, text=text, anchor="w", justify="left", wraplength=self._wrap(),
                command=lambda rid=str(route.get("id")): self._choose(rid),
            )
            chip.pack(fill="x", padx=10, pady=2)
            self.chips.append((str(route.get("id")), chip))
        self._paint_route_chips(attempt)

    def _build_blank(self, attempt):
        question = attempt.question
        tk.Label(
            self.card, text=shown_prompt(question, "blank"), bg="white", fg="black",
            wraplength=self._wrap(), justify="left", anchor="w",
        ).pack(fill="x", padx=10, pady=(6, 4))
        locked = attempt.phase == "locked"
        stored = list(attempt.blank_values) if getattr(attempt, "blank_values", None) else list(attempt.draft or [])
        answers = card_blanks(question)
        for index, expected in enumerate(answers):
            row = tk.Frame(self.card, bg="white")
            row.pack(fill="x", padx=10, pady=2)
            numeric = question.type == "formula" and is_numeric_token(expected)
            if numeric:
                caption = "Number"
            elif len(answers) > 1:
                caption = f"Blank {index + 1}"
            else:
                caption = "Answer"
            tk.Label(row, text=caption, bg="white", fg="black", width=8, anchor="w").pack(side="left")
            entry = tk.Entry(row, font=("Helvetica", 12), bg="white", fg="black")
            if numeric:
                entry.configure(
                    width=12, validate="key",
                    validatecommand=(self.register(self._numeric_ok), "%P"),
                )
            else:
                entry.configure(width=46)
            if index < len(stored) and stored[index]:
                entry.insert(0, stored[index])
            this_value = stored[index] if index < len(stored) else ""
            this_right = locked and blank_matches(expected, this_value, question)
            if locked:
                entry.configure(
                    state="readonly",
                    readonlybackground="#e5f6ec" if attempt.right or this_right else "#fde8e8",
                )
            else:
                entry.bind("<Return>", self._on_enter)
                entry.bind("<KP_Enter>", self._on_enter)
            entry.pack(side="left", fill="x", expand=True, padx=(4, 0))
            self.entries.append(entry)
            if locked and not attempt.right and not this_right:
                tk.Label(row, text=str(expected), bg="white", fg="#1f7a3a", anchor="w").pack(side="left", padx=6)

    def _build_choice(self, attempt):
        question = attempt.question
        tk.Label(
            self.card, text=shown_prompt(question, "choice"), bg="white", fg="black",
            wraplength=self._wrap(), justify="left", anchor="w",
        ).pack(fill="x", padx=10, pady=(6, 4))
        if attempt.phase == "open":
            tk.Label(
                self.card, text="Press 1 through 4, or click an answer, then Enter.",
                bg="white", fg="#555555", font=("Helvetica", 9), anchor="w",
            ).pack(fill="x", padx=10)
        for index, text in enumerate(question.choices):
            chip = flat_button(
                self.card, text=text, anchor="w", justify="left", wraplength=self._wrap(),
                command=lambda i=index: self._choose_choice(i),
            )
            chip.pack(fill="x", padx=10, pady=2)
            self.chips.append((index, chip))
        self._paint_choice_chips(attempt)

    def _build_response(self, attempt):
        tk.Label(
            self.card, text=attempt.prompt_used, bg="white", fg="black",
            wraplength=self._wrap(), justify="left", anchor="w",
        ).pack(fill="x", padx=10, pady=(6, 4))
        entry = tk.Entry(self.card, font=("Helvetica", 12), bg="white", fg="black")
        text = attempt.user_text or (attempt.draft[0] if attempt.draft else "")
        if text:
            entry.insert(0, text)
        if attempt.phase == "open":
            entry.bind("<Return>", self._on_enter)
            entry.bind("<KP_Enter>", self._on_enter)
        else:
            entry.configure(state="readonly", readonlybackground="#f7f7f7")
        entry.pack(fill="x", padx=10, pady=2)
        self.entries.append(entry)
        if attempt.phase not in ("self_grade", "locked"):
            return
        tk.Label(
            self.card, text="Reference answer", bg="white", fg="black",
            font=("Helvetica", 10, "bold"), anchor="w",
        ).pack(fill="x", padx=10, pady=(6, 0))
        tk.Label(
            self.card, text=attempt.question.response_answer, bg="#f7f4ea", fg="black",
            wraplength=self._wrap(), justify="left", anchor="w",
        ).pack(fill="x", padx=10, pady=2)
        row = tk.Frame(self.card, bg="white")
        row.pack(fill="x", padx=10, pady=4)
        right = flat_button(row, text="Right", command=lambda: self._mark_self(True), padx=10, pady=3)
        right.pack(side="left", padx=(0, 6))
        wrong = flat_button(row, text="Wrong", command=lambda: self._mark_self(False), padx=10, pady=3)
        wrong.pack(side="left")
        self.chips.append((True, right))
        self.chips.append((False, wrong))
        self._paint_self_chips(attempt)

    def _feedback(self, attempt):
        parts = []
        if attempt.phase == "locked":
            if attempt.question.type == "identification":
                parts.append(ident_message(attempt))
                if attempt.question.reason:
                    parts.append(attempt.question.reason)
            elif attempt.right:
                parts.append("Correct.")
            else:
                parts.append("Incorrect.")
            if attempt.question.cited:
                parts.append(attempt.question.cited)
            if self.session and self.session.can_move(1):
                parts.append("Press Enter or ▶ for the next question.")
            elif self.session and self.session.finished:
                parts.append(f"Saved to {self._saved_note}")
        elif attempt.phase == "self_grade":
            parts.append("Compare your answer. Mark right or wrong. R is right, W is wrong, then press Enter.")
        self.status_label = tk.Label(
            self.card, text="\n".join(parts), bg="white", fg="#1f3b57",
            wraplength=self._wrap(), justify="left", anchor="w",
        )
        self.status_label.pack(fill="x", padx=10, pady=(4, 8))

    def _set_status(self, text):
        if self.status_label is not None:
            try:
                if self.status_label.winfo_exists():
                    self.status_label.configure(text=text)
            except tk.TclError:
                pass

    def _place_card(self):
        width = self.board_frame.winfo_width()
        if width < 80:
            width = 760
        self.card.place(x=16, y=16, width=max(280, width - 32))
        self.card.lift()

    def _fit_board(self):
        self.update_idletasks()
        width = self.canvas.winfo_width()
        height = self.canvas.winfo_height()
        if width < 40:
            width = 800
        if height < 40:
            height = 600
        top = 24
        try:
            if self.card.winfo_ismapped():
                top = max(24, self.card.winfo_height() + 18)
        except tk.TclError:
            top = 24
        self.board.fit(width, height, top, 78)

    def _repaint(self):
        attempt = self.shown
        if attempt is None or self.board.question is None:
            return
        found = list(attempt.found_ids)
        wrong = []
        if attempt.phase == "locked" and not attempt.right and attempt.tentative:
            wrong = [str(attempt.tentative)]
        revealed = []
        if attempt.revealed:
            found_set = set(found)
            revealed = [item for item in attempt.question.correct if item not in found_set]
        tentative = attempt.tentative if attempt.phase == "open" else None
        self.board.paint(
            tentative=tentative, found_ids=found, wrong_ids=wrong, revealed_ids=revealed,
        )

    def _on_board_configure(self, event):
        if event.widget is not self.board_frame:
            return
        self._place_card()
        if self._resize_job is not None:
            try:
                self.after_cancel(self._resize_job)
            except tk.TclError:
                pass
        self._resize_job = self.after(80, self._refit_if_graph)

    def _refit_if_graph(self):
        self._resize_job = None
        if self.board.question is None or self.shown is None:
            return
        if self.shown.question.id != self.board.question.id:
            return
        self._fit_board()
        self._repaint()

    def _update_chrome(self):
        session = self.session
        attempt = session.current if session is not None else None
        self._left_on = bool(session and session.can_move(-1))
        self._right_on = bool(session and session.can_move(1))
        self.prev_btn.configure(fg="#111111" if self._left_on else "#b0b0b0")
        self.next_btn.configure(fg="#111111" if self._right_on else "#b0b0b0")
        active = bool(attempt and attempt.phase != "locked")
        self.submit_btn.configure(fg="#111111" if active else "#b0b0b0")
        show_reveal = bool(
            attempt and attempt.question.type == "identification" and attempt.phase == "locked"
        )
        if show_reveal:
            self.reveal_btn.configure(
                text="Revealed" if attempt.revealed else "Reveal all",
                fg="#888888" if attempt.revealed else "#111111",
            )
            self.reveal_btn.place(x=118, rely=1.0, y=-16, anchor="sw")
            self.reveal_btn.lift()
        else:
            self.reveal_btn.place_forget()

    def _update_score(self, attempt):
        if self.session is None:
            self.score_value.configure(text="—")
            self.progress_label.configure(text="No round yet")
            self.scope_value.configure(text="Choose a section,\na chapter test,\nor an exam.")
            self.legend.configure(text="")
            return
        session = self.session
        self.score_value.configure(text=f"{session.score} / {session.total}")
        self.progress_label.configure(text=f"Question {session.index + 1} of {session.total}")
        lines = [session.scope_label, str(session.difficulty).capitalize(), KIND_LABEL.get(session.kind, "")]
        if self._saved_note:
            lines.append(f"Saved to {self._saved_note}")
        self.scope_value.configure(text="\n".join(line for line in lines if line))
        self.legend.configure(text="\n".join(legend_lines(attempt.question if attempt else None)))

    def _paint_choice_chips(self, attempt):
        question = attempt.question
        for key, button in self.chips:
            bg, relief = "#ffffff", "raised"
            if attempt.phase == "locked":
                if key == question.choice_index:
                    bg = "#bfe8cf"
                if key == attempt.tentative and key != question.choice_index:
                    bg = "#f5c2c2"
                if key == attempt.tentative or key == question.choice_index:
                    relief = "sunken"
            elif key == attempt.tentative:
                bg, relief = "#ffe1b3", "sunken"
            button.configure(bg=bg, relief=relief)

    def _paint_route_chips(self, attempt):
        correct = set(attempt.question.correct)
        found = set(map(str, attempt.found_ids))
        for key, button in self.chips:
            bg, relief = "#ffffff", "raised"
            if attempt.phase == "locked":
                if key in found:
                    bg, relief = "#bfe8cf", "sunken"
                elif attempt.revealed and key in correct:
                    bg = "#ffe59a"
                elif str(attempt.tentative) == key and not attempt.right:
                    bg, relief = "#f5c2c2", "sunken"
            elif str(attempt.tentative) == key:
                bg, relief = "#ffe1b3", "sunken"
            button.configure(bg=bg, relief=relief)

    def _paint_self_chips(self, attempt):
        for key, button in self.chips:
            bg, relief = "#ffffff", "raised"
            if attempt.self_mark is key:
                bg = "#bfe8cf" if key else "#f5c2c2"
                relief = "sunken"
            button.configure(bg=bg, relief=relief)

    def _choose(self, object_id):
        if self.session is None:
            return
        attempt = self.session.current
        if attempt.phase != "open":
            return
        attempt.tentative = str(object_id)
        if attempt.question.target == "route":
            self._paint_route_chips(attempt)
        self._repaint()

    def _choose_choice(self, index):
        if self.session is None:
            return
        attempt = self.session.current
        if attempt.phase != "open":
            return
        attempt.tentative = index
        self._paint_choice_chips(attempt)

    def _mark_self(self, mark):
        if self.session is None:
            return
        attempt = self.session.current
        if attempt.phase != "self_grade":
            return
        attempt.self_mark = bool(mark)
        self._paint_self_chips(attempt)

    def _on_click(self, event):
        if self.session is None:
            return
        attempt = self.session.current
        if attempt.phase != "open" or attempt.question.type != "identification":
            return
        object_id = self.board.hit(event.x, event.y)
        if object_id:
            self._choose(object_id)

    def _typing(self):
        """True while a blank or response is being typed, so arrows stay in the box."""
        widget = self.focus_get()
        if widget is None:
            return False
        try:
            if widget.winfo_class() != "Entry":
                return False
            return str(widget.cget("state")) != "readonly"
        except tk.TclError:
            return False

    def _on_left(self, _event=None):
        if self._typing():
            return
        self._go(-1)
        return "break"

    def _on_right(self, _event=None):
        if self._typing():
            return
        self._go(1)
        return "break"

    def _on_digit(self, event):
        if self._typing() or self.session is None:
            return
        attempt = self.session.current
        if attempt.phase != "open" or attempt.style != "choice":
            return
        try:
            number = int(event.keysym[-1])
        except (TypeError, ValueError):
            return
        index = number - 1
        if index < 0 or index >= len(attempt.question.choices):
            return
        self._choose_choice(index)
        return "break"

    def _on_mark_key(self, event):
        if self._typing() or self.session is None:
            return
        attempt = self.session.current
        if attempt.phase != "self_grade":
            return
        key = (event.keysym or "").lower()
        if key == "r":
            self._mark_self(True)
        elif key == "w":
            self._mark_self(False)
        else:
            return
        return "break"

    def _on_enter(self, _event=None):
        self.submit(advance=True)
        return "break"

    def submit(self, advance=False):
        if self._busy:
            return
        self._busy = True
        try:
            self._submit(advance=advance)
        finally:
            self._busy = False

    def _submit(self, advance=False):
        if self.session is None or self.shown is None:
            return
        attempt = self.session.current
        if self.shown is not attempt:
            return
        if attempt.phase == "locked":
            # Enter moves on. The Submit button does not, so a review stays put.
            if advance:
                self._go(1)
            return
        if attempt.question.type == "identification":
            self._submit_ident(attempt)
        elif attempt.style == "blank":
            self._submit_blank(attempt)
        elif attempt.style == "choice":
            self._submit_choice(attempt)
        else:
            self._submit_response(attempt)

    def _submit_ident(self, attempt):
        object_id = attempt.tentative
        if not object_id:
            self._set_status("Select an object, then press Enter.")
            return
        right = grade_ident(attempt.question, object_id)
        found = [str(object_id)] if right else []
        self.session.lock_current(
            right=right, user_answer=str(object_id),
            correct_answer=correct_text(attempt.question, None), found_ids=found,
        )
        self._after_answer()

    def _submit_blank(self, attempt):
        values = [entry.get() for entry in self.entries]
        empty = [str(index + 1) for index, value in enumerate(values) if not str(value).strip()]
        if empty:
            if len(empty) == len(values):
                self._set_status("Type an answer, then press Enter.")
            elif len(empty) == 1:
                self._set_status(f"Blank {empty[0]} is empty. Fill it in, then press Enter.")
            else:
                listed = ", ".join(empty)
                self._set_status(f"Blanks {listed} are empty. Fill them in, then press Enter.")
            return
        attempt.blank_values = values
        right = grade_card(attempt.question, values)
        self.session.lock_current(
            right=right, user_answer=format_user_blanks(values),
            correct_answer=correct_text(attempt.question, "blank"),
        )
        self._after_answer()

    def _submit_choice(self, attempt):
        if not isinstance(attempt.tentative, int):
            self._set_status("Select an answer, then press Enter.")
            return
        index = attempt.tentative
        text = ""
        if 0 <= index < len(attempt.question.choices):
            text = attempt.question.choices[index]
        self.session.lock_current(
            right=grade_choice(attempt.question, index), user_answer=text,
            correct_answer=correct_text(attempt.question, "choice"),
        )
        self._after_answer()

    def _submit_response(self, attempt):
        if attempt.phase == "open":
            text = self.entries[0].get() if self.entries else ""
            if not str(text).strip():
                self._set_status("Type an answer, then press Enter.")
                return
            attempt.user_text = text
            attempt.draft = [text]
            attempt.phase = "self_grade"
            self._render_attempt(attempt)
            return
        if attempt.self_mark is None:
            self._set_status("Mark right or wrong, then press Enter.")
            return
        self.session.lock_current(
            right=bool(attempt.self_mark), user_answer=attempt.user_text,
            correct_answer=correct_text(attempt.question, "response"),
        )
        self._after_answer()

    def _after_answer(self):
        path = None
        if self.session.complete and not self.session.finished:
            path = self.session.write_report()
            try:
                self._saved_note = str(path.relative_to(self.results_root))
            except ValueError:
                self._saved_note = str(path)
        self._render_attempt(self.session.current)
        if path is not None:
            score = f"Score {self.session.score} / {self.session.total}"
            self.tell("Quiz complete", f"{score}\nSaved to {self._saved_note}", parent=self)

    def reveal(self):
        if self.session is None:
            return
        attempt = self.session.current
        if attempt.question.type != "identification" or attempt.phase != "locked" or attempt.revealed:
            return
        attempt.revealed = True
        self._render_attempt(attempt)

    def _capture_draft(self):
        if self.session is None:
            return
        attempt = self.session.current
        if attempt.phase == "locked" or not self.entries:
            return
        if attempt.style in ("blank", "response") and attempt.phase == "open":
            attempt.draft = [entry.get() for entry in self.entries]
            if attempt.style == "response" and attempt.draft:
                attempt.user_text = attempt.draft[0]

    def _go(self, delta):
        if self.session is None or not self.session.can_move(delta):
            return
        self._capture_draft()
        self.session.move(delta)
        self._render_attempt(self.session.current)

    def _on_wheel(self, event):
        if self.board.question is None:
            return
        delta = getattr(event, "delta", 0) or 0
        if not delta:
            delta = 120 if getattr(event, "num", 0) == 4 else -120
        world_x, world_y = self.board.to_world(event.x, event.y)
        factor = 1.1 if delta > 0 else 1 / 1.1
        self.board.zoom = min(4.0, max(0.05, self.board.zoom * factor))
        self.board.pan_x = event.x - world_x * self.board.zoom
        self.board.pan_y = event.y + world_y * self.board.zoom
        self._repaint()

    def _pan_down(self, event):
        self._pan = (event.x, event.y, self.board.pan_x, self.board.pan_y)

    def _pan_drag(self, event):
        if not self._pan or self.board.question is None:
            return
        origin_x, origin_y, pan_x, pan_y = self._pan
        self.board.pan_x = pan_x + (event.x - origin_x)
        self.board.pan_y = pan_y + (event.y - origin_y)
        self._repaint()

    @staticmethod
    def _numeric_ok(proposed):
        """Allow a number while it is being typed, including a fraction such as 8/2."""
        if proposed in ("", "+", "-", ".", "+.", "-.", "/", "+/", "-/"):
            return True
        if is_numeric_token(proposed):
            return True
        return numeric_value(proposed) is not None or _partial_number(proposed)


class SetupDialog(tk.Toplevel):
    """Type checkboxes, one difficulty, and a question-amount slider."""

    def __init__(self, master, *, title, pool_fn, default_amount, on_confirm):
        super().__init__(master)
        self.title(title)
        self.transient(master)
        self.configure(bg="#f6f6f6")
        self.pool_fn = pool_fn
        self.default_amount = default_amount
        self.on_confirm = on_confirm
        self._pool = []
        self._touched = False
        self._adjusting = False
        self._confirm_on = False
        tk.Label(
            self, text=title, bg="#f6f6f6", fg="black", font=("Helvetica", 13, "bold"),
            wraplength=460, justify="left",
        ).pack(anchor="w", padx=14, pady=(12, 6))
        tk.Label(
            self, text="Select", bg="#f6f6f6", fg="black", font=("Helvetica", 10, "bold"),
        ).pack(anchor="w", padx=14)
        self.vars = {}
        for key, label in TYPE_CHECKS:
            var = tk.BooleanVar(value=True)
            self.vars[key] = var
            tk.Checkbutton(
                self, text=label, variable=var, command=self._refresh,
                bg="#f6f6f6", fg="black", anchor="w", justify="left", wraplength=440,
                font=("Helvetica", 10),
            ).pack(anchor="w", padx=18, pady=1)
        tk.Label(
            self, text="Difficulty", bg="#f6f6f6", fg="black", font=("Helvetica", 10, "bold"),
        ).pack(anchor="w", padx=14, pady=(8, 0))
        self.difficulty = tk.StringVar(value="easy")
        row = tk.Frame(self, bg="#f6f6f6")
        row.pack(anchor="w", padx=14)
        for name in ("easy", "medium", "hard", "extreme"):
            tk.Radiobutton(
                row, text=name.capitalize(), variable=self.difficulty, value=name,
                command=self._refresh, bg="#f6f6f6", fg="black", font=("Helvetica", 10),
            ).pack(side="left", padx=(0, 8))
        tk.Label(
            self, text="Question Amount", bg="#f6f6f6", fg="black", font=("Helvetica", 10, "bold"),
        ).pack(anchor="w", padx=14, pady=(8, 0))
        self.amount = tk.IntVar(value=default_amount)
        self.scale = tk.Scale(
            self, from_=1, to=10, orient="horizontal", resolution=1, length=420,
            variable=self.amount, command=self._on_scale, bg="#f6f6f6",
            highlightthickness=0, troughcolor="#dddddd",
        )
        self.scale.pack(anchor="w", padx=14)
        self.count_label = tk.Label(
            self, text="", bg="#f6f6f6", fg="black", font=("Helvetica", 9),
            wraplength=440, justify="left",
        )
        self.count_label.pack(anchor="w", padx=14, pady=(0, 6))
        buttons = tk.Frame(self, bg="#f6f6f6")
        buttons.pack(anchor="e", padx=14, pady=(4, 12))
        flat_button(buttons, text="Cancel", command=self.destroy, padx=10, pady=4).pack(side="right")
        self.confirm_btn = flat_button(
            buttons, text="Confirm", command=self._confirm,
            font=("Helvetica", 11, "bold"), padx=12, pady=4,
        )
        self.confirm_btn.pack(side="right", padx=(0, 8))
        self._refresh()
        self.update_idletasks()
        try:
            self.grab_set()
        except tk.TclError:
            pass
        self.bind("<Escape>", lambda _event: self.destroy())
        self.resizable(False, False)

    def _on_scale(self, _value=None):
        if self._adjusting:
            return
        self._touched = True
        self._refresh_caption()

    def _selected_types(self):
        return {key for key, var in self.vars.items() if var.get()}

    def _refresh(self):
        from .session import amount_bounds
        pool = self.pool_fn(self._selected_types(), self.difficulty.get())
        self._pool = list(pool)
        size = len(self._pool)
        low, high, default_value = amount_bounds(size, self.default_amount)
        self._adjusting = True
        current_from = float(self.scale.cget("from"))
        current_to = float(self.scale.cget("to"))
        wide_low = min(current_from, low)
        wide_high = max(current_to, high, wide_low + 1)
        self.scale.configure(from_=wide_low, to=wide_high)
        if high <= 0:
            self.scale.configure(from_=0, to=0)
            self.amount.set(0)
            self._confirm_on = False
        else:
            self.scale.configure(from_=low, to=high)
            current = default_value if not self._touched else int(float(self.amount.get() or low))
            self.amount.set(min(max(current, low), high))
            self._confirm_on = True
        self._adjusting = False
        self.confirm_btn.configure(fg="#111111" if self._confirm_on else "#aaaaaa")
        self._refresh_caption()

    def _refresh_caption(self):
        size = len(self._pool)
        amount = int(self.amount.get() or 0)
        if size <= 0:
            self.count_label.configure(text="No matching questions. Choose a type that this section has.")
            return
        self.count_label.configure(text=f"{size} matching questions. This round asks {amount}.")

    def _confirm(self):
        if not self._confirm_on or not self._pool:
            return
        amount = int(self.amount.get())
        pool = list(self._pool)
        difficulty = self.difficulty.get()
        self.on_confirm(pool, amount, difficulty)
        self.destroy()


class ExamPicker(tk.Toplevel):
    """Checklist of chapters. Continue opens the same setup as a quiz."""

    def __init__(self, master, chapters, on_continue):
        super().__init__(master)
        self.title("Exam")
        self.transient(master)
        self.configure(bg="#f6f6f6")
        self.on_continue = on_continue
        self.vars = {}
        tk.Label(
            self, text="Exam", bg="#f6f6f6", fg="black", font=("Helvetica", 13, "bold"),
        ).pack(anchor="w", padx=14, pady=(12, 2))
        tk.Label(
            self, text="Choose the chapters to include.", bg="#f6f6f6", fg="black",
        ).pack(anchor="w", padx=14, pady=(0, 6))
        for number in chapters:
            var = tk.BooleanVar(value=False)
            self.vars[number] = var
            tk.Checkbutton(
                self, text=f"Chapter {number}", variable=var, bg="#f6f6f6", fg="black",
                anchor="w", font=("Helvetica", 11),
            ).pack(anchor="w", padx=18)
        self.note = tk.Label(self, text="", bg="#f6f6f6", fg="#7a1f1f", font=("Helvetica", 9))
        self.note.pack(anchor="w", padx=14, pady=(4, 0))
        buttons = tk.Frame(self, bg="#f6f6f6")
        buttons.pack(anchor="e", padx=14, pady=12)
        flat_button(buttons, text="Cancel", command=self.destroy, padx=10, pady=4).pack(side="right")
        flat_button(
            buttons, text="Continue", command=self._continue,
            font=("Helvetica", 11, "bold"), padx=12, pady=4,
        ).pack(side="right", padx=(0, 8))
        self.update_idletasks()
        try:
            self.grab_set()
        except tk.TclError:
            pass
        self.bind("<Escape>", lambda _event: self.destroy())
        self.resizable(False, False)

    def _continue(self):
        chosen = sorted(number for number, var in self.vars.items() if var.get())
        if not chosen:
            self.note.configure(text="Choose at least one chapter.")
            return
        callback = self.on_continue
        self.destroy()
        callback(chosen)
