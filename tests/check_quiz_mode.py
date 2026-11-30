#!/usr/bin/env python3
"""Headless check for Quiz Mode.

Run with a display, for example:
    xvfb-run -a python3 tests/check_quiz_mode.py

Every question file is drawn on the player. Each question type is then
answered once correctly and once incorrectly. File names and the study
report are checked against a temporary results folder.
"""

from __future__ import annotations

import re
import sys
import traceback
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from editor.app import GraphEditor
from editor.quiz.bank import load_bank
from editor.quiz.grade import (
    blank_matches,
    card_blanks,
    gap_answers,
    grade_blanks,
    grade_card,
    grade_choice,
    grade_ident,
    is_numeric_token,
    shown_prompt,
)
from editor.quiz.session import (
    Attempt,
    Session,
    amount_bounds,
    unique_result_path,
)
from quiz_mode.tools.planar import trace_faces


WHEN = date(2026, 11, 25)
CALLBACK_ERRORS = []


def _hook(exc, val, tb):
    CALLBACK_ERRORS.append("".join(traceback.format_exception(exc, val, tb)))


def _wrong_ident(question):
    correct = set(question.correct)
    if question.target == "vertex":
        ids = [str(vertex["id"]) for vertex in question.vertices]
    elif question.target == "edge":
        ids = [str(edge["id"]) for edge in question.edges]
    elif question.target == "point":
        ids = [str(point["id"]) for point in question.points]
    elif question.target == "route":
        ids = [str(route["id"]) for route in question.routes]
    elif question.target == "face":
        ids = [face["id"] for face in trace_faces(question.vertices, question.edges)]
    else:
        raise AssertionError(f"{question.id} target {question.target}")
    for object_id in ids:
        if object_id not in correct:
            return object_id
    raise AssertionError(f"{question.id} has no incorrect {question.target}")


def check_amount_and_names(tmp):
    if amount_bounds(0, 10) != (0, 0, 0):
        raise AssertionError("empty pool")
    if amount_bounds(3, 10) != (3, 3, 3):
        raise AssertionError("pool smaller than 5")
    if amount_bounds(8, 25) != (5, 8, 8):
        raise AssertionError("default was not clamped to the pool")
    if amount_bounds(80, 10) != (5, 80, 10):
        raise AssertionError("quiz default")
    if amount_bounds(80, 40) != (5, 80, 40):
        raise AssertionError("exam default")
    quiz = Session(
        kind="quiz", attempts=[], difficulty="easy", scope_label="Chapter 6, Section 1",
        section="6.1", chapters=[6], results_root=tmp, today=WHEN,
    )
    test = Session(
        kind="test", attempts=[], difficulty="medium", scope_label="Chapter 6",
        section=None, chapters=[6], results_root=tmp, today=WHEN,
    )
    exam = Session(
        kind="exam", attempts=[], difficulty="hard", scope_label="Chapters 4, 5, 6",
        section=None, chapters=[6, 4, 5], results_root=tmp, today=WHEN,
    )
    if quiz.filename_stem() != "6.1_11-25-26":
        raise AssertionError(quiz.filename_stem())
    if test.filename_stem() != "6_11-25-26":
        raise AssertionError(test.filename_stem())
    if exam.filename_stem() != "4_5_6_11-25-26":
        raise AssertionError(exam.filename_stem())
    first = unique_result_path(tmp / "quiz_results", quiz.filename_stem())
    first.write_text("taken\n", encoding="utf-8")
    second = unique_result_path(tmp / "quiz_results", quiz.filename_stem())
    third_name = unique_result_path(tmp / "quiz_results", quiz.filename_stem())
    if first.name != "6.1_11-25-26.txt" or second.name != "6.1_11-25-26_2.txt":
        raise AssertionError(f"{first.name} {second.name}")
    if third_name.name != "6.1_11-25-26_2.txt":
        raise AssertionError("empty _2 should be reused until it exists")
    second.write_text("taken\n", encoding="utf-8")
    third = unique_result_path(tmp / "quiz_results", quiz.filename_stem())
    if third.name != "6.1_11-25-26_3.txt":
        raise AssertionError(third.name)
    if "/" in quiz.filename_stem() or "\\" in quiz.filename_stem():
        raise AssertionError("date used a slash")


def check_grade_all(bank):
    if bank.errors:
        raise AssertionError(f"bank failed to load: {bank.errors[:5]}")
    if len(bank.questions) < 1000:
        raise AssertionError(f"only {len(bank.questions)} questions loaded")
    seen = set()
    for question in bank.questions:
        seen.add(question.type)
        if question.type == "identification":
            if not grade_ident(question, question.correct[0]):
                raise AssertionError(f"{question.id} rejected a correct id")
            if grade_ident(question, _wrong_ident(question)):
                raise AssertionError(f"{question.id} accepted a wrong id")
            continue
        if not grade_blanks(question, list(question.blanks)):
            raise AssertionError(f"{question.id} rejected its blanks")
        if grade_blanks(question, ["___wrong___"] * len(question.blanks)):
            raise AssertionError(f"{question.id} accepted a wrong blank")
        if not grade_choice(question, question.choice_index):
            raise AssertionError(f"{question.id} rejected its choice")
        if grade_choice(question, (question.choice_index + 1) % 4):
            raise AssertionError(f"{question.id} accepted the next choice")
        if question.blanks and not is_numeric_token(question.blanks[0]):
            swapped = [question.blanks[0].swapcase(), *question.blanks[1:]]
            if not grade_blanks(question, swapped):
                raise AssertionError(f"{question.id} is case sensitive")
        if question.blanks and all(is_numeric_token(blank) for blank in question.blanks):
            equivalent = [f"{float(blank):.1f}" for blank in question.blanks]
            if not grade_blanks(question, equivalent):
                raise AssertionError(f"{question.id} rejected an equivalent number")
            if all(float(blank).is_integer() for blank in question.blanks):
                halves = [f"{int(float(blank)) * 2}/2" for blank in question.blanks]
                if not grade_blanks(question, halves):
                    raise AssertionError(f"{question.id} rejected a fraction")
        if question.blanks:
            padded = [f"  {blank}  " for blank in question.blanks]
            if not grade_blanks(question, padded):
                raise AssertionError(f"{question.id} rejected surrounding space")
            empty = [""] * len(question.blanks)
            if grade_blanks(question, empty) or grade_blanks(question, ["   "] * len(question.blanks)):
                raise AssertionError(f"{question.id} accepted an empty blank")
            junk = ["???"] * len(question.blanks)
            if grade_blanks(question, junk):
                raise AssertionError(f"{question.id} accepted ???")
            for index, blank in enumerate(question.blanks):
                if blank.strip() in {"delta(G)", "Delta(G)"}:
                    swapped = list(question.blanks)
                    swapped[index] = "Delta(G)" if blank.strip() == "delta(G)" else "delta(G)"
                    if grade_blanks(question, swapped):
                        raise AssertionError(f"{question.id} treated delta and Delta as the same")
        if question.type == "identification":
            prompt = shown_prompt(question, None)
        else:
            prompt = shown_prompt(question, (question.styles or ["response"])[0])
        if not prompt.strip() or prompt.strip() in {".", "____.", "Recall ____ ____ ____."}:
            raise AssertionError(f"{question.id} prompt is not answerable: {prompt!r}")
        if prompt.startswith("Write the statement"):
            raise AssertionError(f"{question.id} still asks the student to write the whole statement")
        if "____ (" in prompt and question.blanks:
            for index in range(len(question.blanks)):
                number = index + 1
                if f"____ ({number})" not in prompt and f"Blank {number}" not in prompt:
                    raise AssertionError(f"{question.id} cloze is missing blank {number}")
        played = card_blanks(question)
        if question.type != "identification" and not grade_card(question, played):
            raise AssertionError(f"{question.id} rejected the answers on its card")
    if seen != {"definition", "formula", "concept", "identification"}:
        raise AssertionError(f"types {seen}")
    spaced = blank_matches("k+1", "k + 1")
    if not spaced or not blank_matches("u,v-path", "u, v-path"):
        raise AssertionError("spacing around symbols was rejected")
    if not blank_matches("{w, x, z}", "{z,x,w}"):
        raise AssertionError("a set was order-sensitive")
    if not blank_matches("centre", "center") or not blank_matches("neighbour", "neighbor"):
        raise AssertionError("an equivalent spelling was rejected")
    for expected, given in (
        ("coloring", "colouring"),
        ("colorings", "colourings"),
        ("colorable", "colourable"),
        ("uncolored", "uncoloured"),
        ("neighborhood", "neighbourhood"),
        ("neighboring", "neighbouring"),
        ("centered", "centred"),
    ):
        if not blank_matches(expected, given) or not blank_matches(given, expected):
            raise AssertionError(f"{given} was not accepted for {expected}")
    if blank_matches("max{k, 1}", "max{1, k}"):
        raise AssertionError("max swapped its arguments")
    _check_rewritten_prompts(bank)
    _check_path_order(bank)


def _session(question, style, results):
    attempt = Attempt(question, style)
    return Session(
        kind="quiz", attempts=[attempt], difficulty=question.difficulty,
        scope_label="Chapter 1, Section 1", section=question.section,
        chapters=[question.chapter], results_root=results, today=WHEN,
    )


def _press_enter(window):
    window.event_generate("<Return>")
    window.update()


def _press_submit(window):
    window.submit_btn.event_generate("<Button-1>")
    window.update()


def _load(window, question, style, results):
    session = _session(question, style, results)
    window.results_root = results
    window.tell = lambda *_args, **_kwargs: None
    window.load_session(session)
    window.update()
    return session


def _select_ident(window, question, object_id):
    width = max(window.canvas.winfo_width(), 1)
    height = max(window.canvas.winfo_height(), 1)
    point = window.board.locate(str(object_id), width, height)
    if point is not None and window.board.hit(point[0], point[1]) == str(object_id):
        window.canvas.event_generate("<Button-1>", x=int(point[0]), y=int(point[1]))
        window.update()
    else:
        matched = False
        for key, button in window.chips:
            if key == str(object_id):
                button.event_generate("<Button-1>")
                window.update()
                matched = True
                break
        if not matched:
            raise AssertionError(f"{question.id} has no way to select {object_id}")
    if str(window.session.current.tentative) != str(object_id):
        raise AssertionError(
            f"{question.id} click selected {window.session.current.tentative!r}, not {object_id!r}"
        )


def _finish_ident(window, question, object_id, expect_right):
    session = window.session
    before = session.score
    _select_ident(window, question, object_id)
    _press_submit(window)
    attempt = session.current
    if attempt.phase != "locked" or attempt.right is not expect_right:
        raise AssertionError(f"{question.id} locked={attempt.phase} right={attempt.right}")
    if session.score != before + (1 if expect_right else 0):
        raise AssertionError(f"{question.id} score {session.score} from {before}")
    if expect_right and attempt.found_ids != [str(object_id)]:
        raise AssertionError(f"{question.id} found {attempt.found_ids}")
    if not expect_right and attempt.found_ids:
        raise AssertionError(f"{question.id} counted a miss")
    # A second submit cannot change the score.
    _press_enter(window)
    if session.score != before + (1 if expect_right else 0):
        raise AssertionError(f"{question.id} accepted a reattempt")
    if not window.canvas.find_withtag("correct" if expect_right else "wrong"):
        raise AssertionError(f"{question.id} did not mark the drawing")
    found_text = window.found_label.cget("text")
    expected_found = f"Found {1 if expect_right else 0} of {question.count}"
    if found_text != expected_found:
        raise AssertionError(f"{question.id} counter {found_text!r}")
    if "Reveal all" not in window.reveal_btn.cget("text"):
        raise AssertionError(f"{question.id} did not offer Reveal all")
    window.reveal_btn.event_generate("<Button-1>")
    window.update()
    if not attempt.revealed or len(attempt.found_ids) != (1 if expect_right else 0):
        raise AssertionError(f"{question.id} reveal changed the found count")
    if session.score != before + (1 if expect_right else 0):
        raise AssertionError(f"{question.id} reveal changed the score")
    if question.count > len(attempt.found_ids) and not window.canvas.find_withtag("revealed"):
        raise AssertionError(f"{question.id} reveal did not draw the remaining objects")
    zoom, pan_x, pan_y = window.board.zoom, window.board.pan_x, window.board.pan_y
    window.board.zoom = min(zoom * 1.35, 3.0)
    window.board.pan_x = pan_x + 20
    window.board.pan_y = pan_y - 16
    window._repaint()
    if not window.canvas.find_withtag("correct" if expect_right else "wrong"):
        raise AssertionError(f"{question.id} lost its mark after zoom and pan")
    window.board.zoom, window.board.pan_x, window.board.pan_y = zoom, pan_x, pan_y


def _answer_blank(window, question, values, expect_right, results):
    session = _load(window, question, "blank", results)
    expected = card_blanks(question)
    if len(window.entries) != len(expected):
        raise AssertionError(f"{question.id} built {len(window.entries)} boxes for {len(expected)} blanks")
    numeric = question.type == "formula" and all(is_numeric_token(blank) for blank in expected)
    for entry, value in zip(window.entries, values):
        if numeric and str(entry.cget("validate")) != "key":
            raise AssertionError(f"{question.id} numeric blank is not a number box")
        entry.delete(0, "end")
        entry.insert(0, value)
    _press_enter(window)
    attempt = session.current
    if attempt.right is not expect_right or session.score != (1 if expect_right else 0):
        raise AssertionError(f"{question.id} blank right={attempt.right} score={session.score} values={values}")
    if str(window.entries[0].cget("state")) != "readonly":
        raise AssertionError(f"{question.id} answer stayed editable")
    _press_submit(window)
    if session.score != (1 if expect_right else 0):
        raise AssertionError(f"{question.id} blank reattempt changed the score")
    return session


def _answer_choice(window, question, index, expect_right, results):
    session = _load(window, question, "choice", results)
    for key, button in window.chips:
        if key == index:
            button.event_generate("<Button-1>")
            window.update()
            break
    else:
        raise AssertionError(f"{question.id} missing choice {index}")
    _press_enter(window)
    if session.current.right is not expect_right or session.score != (1 if expect_right else 0):
        raise AssertionError(f"{question.id} choice right={session.current.right}")
    _press_enter(window)
    if session.score != (1 if expect_right else 0):
        raise AssertionError(f"{question.id} choice reattempt")
    return session


def _widget_text(widget):
    texts = []
    for child in widget.winfo_children():
        try:
            texts.append(str(child.cget("text")))
        except Exception:
            pass
        texts.extend(_widget_text(child))
    return texts


def _answer_response(window, question, mark_right, results):
    session = _load(window, question, "response", results)
    window.entries[0].insert(0, "a student answer")
    _press_enter(window)
    attempt = session.current
    if attempt.phase != "self_grade" or session.score != 0:
        raise AssertionError(f"{question.id} showed the reference too late or scored early")
    if question.response_answer not in "\n".join(_widget_text(window.card)):
        raise AssertionError(f"{question.id} did not show the reference answer")
    for key, button in window.chips:
        if key is mark_right:
            button.event_generate("<Button-1>")
            window.update()
            break
    _press_submit(window)
    if attempt.right is not mark_right or session.score != (1 if mark_right else 0):
        raise AssertionError(f"{question.id} self-grade right={attempt.right} score={session.score}")
    return session


def check_answers(window, bank, results):
    by_id = {question.id: question for question in bank.questions}
    definition = by_id["def-5.1-cut-vertex-easy"]
    _answer_blank(window, definition, ["components"], True, results)
    _answer_blank(window, definition, ["edges"], False, results)
    _answer_choice(window, definition, definition.choice_index, True, results)
    _answer_choice(window, definition, (definition.choice_index + 1) % 4, False, results)
    _answer_response(window, definition, True, results)
    _answer_response(window, definition, False, results)

    multi = by_id["def-5.1-cut-vertex-hard"]
    _answer_blank(window, multi, list(multi.blanks), True, results)
    wrong_multi = list(multi.blanks)
    wrong_multi[-1] = "___wrong___"
    _answer_blank(window, multi, wrong_multi, False, results)

    formula = by_id["formula-9.1-path-compute-easy"]
    _answer_blank(window, formula, list(formula.blanks), True, results)
    wrong_number = "0" if formula.blanks != ["0"] else "1"
    _answer_blank(window, formula, [wrong_number], False, results)
    concept = by_id["concept-adjacent-connected-easy"]
    _answer_choice(window, concept, concept.choice_index, True, results)
    _answer_choice(window, concept, (concept.choice_index + 1) % 4, False, results)
    _answer_response(window, concept, True, results)

    symbolic = by_id["formula-9.1-path-easy"]
    _answer_blank(window, symbolic, ["K"], True, results)  # blank is "k"
    _answer_blank(window, symbolic, ["nope"], False, results)

    targets = {
        "vertex": "ident-cut-vertex-path-easy",
        "edge": "ident-c5s1-path-easy",
        "face": "ident-c6s1-four-easy",
        "point": "ident-c6s1-inside-easy",
        "route": "ident-path-easy",
    }
    for target, file_id in targets.items():
        question = by_id[file_id]
        if question.target != target:
            raise AssertionError(f"{file_id} is {question.target}")
        _load(window, question, None, results)
        _finish_ident(window, question, question.correct[0], True)
        _load(window, question, None, results)
        _finish_ident(window, question, _wrong_ident(question), False)


def _check_rewritten_prompts(bank):
    """A stub keeps the sentence and hides only the answers, in the right places."""
    by_id = {question.id: question for question in bank.questions}
    sample = by_id["formula-c3s1-c5-compute-extreme"]
    prompt = shown_prompt(sample, "blank")
    if prompt != "On the 5-cycle the two optimal sizes are ____ and ____.":
        raise AssertionError(f"cycle gap prompt {prompt!r}")
    if card_blanks(sample) != ["2", "3"]:
        raise AssertionError(f"cycle gap answers {card_blanks(sample)}")
    if not grade_card(sample, ["2", "3"]) or grade_card(sample, ["3", "2"]):
        raise AssertionError("cycle gap did not grade 2 and 3 in that order")
    # The stored file is still the one-blank stub the validator counts.
    if sample.prompt.strip() != "____." or sample.blanks != [sample.statement]:
        raise AssertionError("the stored extreme prompt was rewritten on disk")
    restored = 0
    nested = 0
    for question in bank.questions:
        if question.type == "identification":
            continue
        styles = []
        if (question.prompt or "").strip() == "____.":
            styles.append("blank")
        if (question.response_prompt or "").lower().startswith("recall"):
            styles.append("response")
        for style in styles:
            sentence = shown_prompt(question, style)
            head = sentence
            for marker in (" The longer blank includes ", " The longer blanks include "):
                at = head.find(marker)
                if at >= 0:
                    nested += 1
                    head = head[:at]
            answers = gap_answers(question, style)
            if not answers or head.count("____") != len(answers):
                raise AssertionError(f"{question.id} {style} gaps do not match its answers")
            filled = head
            for answer in answers:
                filled = filled.replace("____", answer, 1)
            # A space is inserted only when two answers touch, so the gaps stay separate.
            if filled != question.statement and filled.replace(" ", "") != question.statement.replace(" ", ""):
                raise AssertionError(f"{question.id} {style} does not restore the statement")
            restored += 1
    if restored < 800 or nested < 3:
        raise AssertionError(f"rewrote {restored} prompts, nested notes {nested}")


def _check_path_order(bank):
    """An undirected u,v-path may be written the other way. A directed one may not."""
    by_id = {question.id: question for question in bank.questions}
    sample = by_id["def-4.1-connected-easy"]
    if "u,v-path" not in sample.blanks:
        raise AssertionError("def-4.1-connected-easy no longer asks for a u,v-path")
    if not blank_matches("u,v-path", "v,u-path", sample):
        raise AssertionError("an undirected v,u-path was rejected")
    if not blank_matches("u,v-path", "u, v-path", sample):
        raise AssertionError("spacing around an undirected path was rejected")
    form = re.compile(r"^[A-Za-z]+\s*,\s*[A-Za-z]+-paths?$")
    ordered = [
        blank for question in bank.questions for blank in question.blanks
        if form.fullmatch(blank.strip())
    ]
    if len(ordered) < 11:
        raise AssertionError(f"expected the u,v-path blanks, found {len(ordered)}")
    directed = type("Q", (), {"edges": [{"directed": True}], "prompt": "", "statement": ""})()
    if blank_matches("u,v-path", "v,u-path", directed):
        raise AssertionError("a directed graph accepted the reversed path")
    if blank_matches("directed s,t-path", "directed t,s-path", sample):
        raise AssertionError("a directed path notation accepted the reversed order")


def _wrong_values(question):
    values = []
    for blank in card_blanks(question):
        if is_numeric_token(blank) and float(blank) == 0:
            values.append("1")
        elif is_numeric_token(blank):
            values.append("0")
        else:
            values.append("???")
    return values


def _fill_entries(window, values):
    if len(window.entries) != len(values):
        raise AssertionError(f"expected {len(values)} boxes, found {len(window.entries)}")
    for entry, value in zip(window.entries, values):
        entry.delete(0, "end")
        entry.insert(0, value)


def _exercise_question(window, question, style, results):
    """One question, through the card: empty input, a wrong answer, then a right one."""
    session = _load(window, question, style, results)
    prompt = shown_prompt(question, style)
    if prompt not in "\n".join(_widget_text(window.card)):
        raise AssertionError(f"{question.id} card omitted the prompt")
    if question.type == "identification":
        _press_enter(window)
        if session.current.phase != "open":
            raise AssertionError(f"{question.id} locked with nothing selected")
        if "Select" not in window.status_label.cget("text"):
            raise AssertionError(f"{question.id} empty click said {window.status_label.cget('text')!r}")
        session.current.tentative = "???"
        _press_enter(window)
        if session.current.phase != "locked" or session.current.right:
            raise AssertionError(f"{question.id} accepted ???")
        session = _load(window, question, style, results)
        session.current.tentative = question.correct[0]
        _press_enter(window)
        if session.current.phase != "locked" or not session.current.right:
            raise AssertionError(f"{question.id} rejected {question.correct[0]}")
        return
    if style == "blank":
        _press_enter(window)
        if session.current.phase != "open":
            raise AssertionError(f"{question.id} locked an empty blank")
        if "Enter" not in window.status_label.cget("text"):
            raise AssertionError(f"{question.id} empty blank said {window.status_label.cget('text')!r}")
        _fill_entries(window, _wrong_values(question))
        _press_enter(window)
        if session.current.phase != "locked" or session.current.right:
            raise AssertionError(f"{question.id} accepted a wrong blank")
        session = _load(window, question, style, results)
        _fill_entries(window, card_blanks(question))
        _press_enter(window)
        if session.current.phase != "locked" or not session.current.right:
            raise AssertionError(f"{question.id} rejected its own blanks")
        return
    if style == "choice":
        _press_enter(window)
        if session.current.phase != "open":
            raise AssertionError(f"{question.id} locked with no choice")
        if "Select" not in window.status_label.cget("text"):
            raise AssertionError(f"{question.id} empty choice said {window.status_label.cget('text')!r}")
        wrong = (question.choice_index + 1) % len(question.choices)
        session.current.tentative = wrong
        _press_enter(window)
        if session.current.phase != "locked" or session.current.right:
            raise AssertionError(f"{question.id} accepted choice {wrong}")
        session = _load(window, question, style, results)
        session.current.tentative = question.choice_index
        _press_enter(window)
        if session.current.phase != "locked" or not session.current.right:
            raise AssertionError(f"{question.id} rejected its choice")
        return
    _press_enter(window)
    if session.current.phase != "open":
        raise AssertionError(f"{question.id} locked an empty response")
    if "Type an answer" not in window.status_label.cget("text"):
        raise AssertionError(f"{question.id} empty response said {window.status_label.cget('text')!r}")
    window.entries[0].insert(0, "???")
    _press_enter(window)
    if session.current.phase != "self_grade":
        raise AssertionError(f"{question.id} did not show the reference")
    _press_enter(window)
    if session.current.phase != "self_grade":
        raise AssertionError(f"{question.id} locked a response before it was marked")
    if "Mark right or wrong" not in window.status_label.cget("text"):
        raise AssertionError(f"{question.id} unmarked response said {window.status_label.cget('text')!r}")
    session.current.self_mark = False
    _press_enter(window)
    if session.current.phase != "locked" or session.current.right:
        raise AssertionError(f"{question.id} a marked-wrong response scored")
    session = _load(window, question, style, results)
    window.entries[0].insert(0, "a student answer")
    _press_enter(window)
    session.current.self_mark = True
    _press_enter(window)
    if session.current.phase != "locked" or not session.current.right:
        raise AssertionError(f"{question.id} a marked-right response did not score")


def check_every_question(window, bank, results):
    """Every question, in every style it offers, with a blank, a wrong, and a right answer."""
    window.tell = lambda *_args, **_kwargs: None
    folder = results / "every"
    folder.mkdir()
    total = 0
    for index, question in enumerate(bank.questions):
        styles = [None] if question.type == "identification" else list(question.styles or ["response"])
        for style in styles:
            _exercise_question(window, question, style, folder)
            total += 1
        if index and index % 400 == 0:
            print(f"answered {index} / {len(bank.questions)}", flush=True)
            window.update_idletasks()
    return total


def check_navigation_and_report(window, bank, results):
    results = results / "navigation"
    results.mkdir()
    first = next(question for question in bank.questions if question.id == "def-5.1-cut-vertex-easy")
    second = next(question for question in bank.questions if question.id == "def-4.4-isolated-easy")
    session = Session(
        kind="quiz",
        attempts=[Attempt(first, "blank"), Attempt(second, "choice")],
        difficulty="easy", scope_label="Chapter 1, Section 1", section="1.1",
        chapters=[1], results_root=results, today=WHEN,
    )
    window.results_root = results
    told = []
    window.tell = lambda title, message, **_kwargs: told.append((title, message))
    window.load_session(session)
    window.update()
    window.entries[0].insert(0, "components")
    _press_enter(window)
    if session.score != 1 or session.index != 0 or not window._right_on:
        raise AssertionError("the next arrow did not open after a correct answer")
    window.next_btn.event_generate("<Button-1>")
    window.update()
    if session.index != 1 or session.current.question.id != second.id:
        raise AssertionError("right arrow did not open the next question")
    # Pick the wrong choice.
    wrong_index = (second.choice_index + 1) % 4
    for key, button in window.chips:
        if key == wrong_index:
            button.event_generate("<Button-1>")
            break
    _press_enter(window)
    if session.score != 1 or not session.complete:
        raise AssertionError(f"wrong second answer changed the score to {session.score}")
    if not told or "Saved to" not in told[-1][1]:
        raise AssertionError(f"completion did not say where the report went: {told}")
    path = session.results_path
    if path is None or path.name != "1.1_11-25-26.txt":
        raise AssertionError(f"quiz report name {path}")
    text = path.read_text(encoding="utf-8")
    for piece in (
        "def-5.1-cut-vertex-easy", "def-4.4-isolated-easy",
        "Your answer: components", "Correct answer:", "Result: right", "Result: wrong",
        "Final score: 1 / 2",
    ):
        if piece not in text:
            raise AssertionError(f"report missing {piece!r}\n{text}")
    window.prev_btn.event_generate("<Button-1>")
    window.update()
    if session.index != 0 or session.current.right is not True:
        raise AssertionError("left arrow did not return to the locked answer")
    _press_submit(window)
    if session.score != 1:
        raise AssertionError("reviewing a locked answer changed the score")
    if str(window.entries[0].cget("state")) != "readonly":
        raise AssertionError("a reviewed answer was editable")
    # A second completion on the same date adds _2.
    again = Session(
        kind="test", attempts=[Attempt(first, "blank")], difficulty="easy",
        scope_label="Chapter 1", section=None, chapters=[1], results_root=results, today=WHEN,
    )
    again.attempts[0].phase = "locked"
    again.attempts[0].right = False
    again.attempts[0].user_answer = "nope"
    again.attempts[0].correct_answer = "components"
    again.score = 0
    written = again.write_report()
    if written.parent.name != "test_results" or written.name != "1_11-25-26.txt":
        raise AssertionError(str(written))
    exam = Session(
        kind="exam", attempts=[Attempt(first, "blank")], difficulty="hard",
        scope_label="Chapters 4, 5, 6", section=None, chapters=[6, 4, 5],
        results_root=results, today=WHEN,
    )
    exam.attempts[0].phase = "locked"
    exam.attempts[0].right = True
    exam.attempts[0].user_answer = "components"
    exam.attempts[0].correct_answer = "components"
    exam.score = 1
    exam_path = exam.write_report()
    if exam_path.parent.name != "exam_results" or exam_path.name != "4_5_6_11-25-26.txt":
        raise AssertionError(str(exam_path))


def check_render_all(window):
    problems = []
    total = len(window.bank.questions)
    for index, question in enumerate(window.bank.questions):
        style = None
        if question.styles:
            style = question.styles[index % len(question.styles)]
        try:
            window.preview(question, style=style)
            if question.type == "identification":
                window.update_idletasks()
                if not window.canvas.find_withtag("vertex") and question.vertices:
                    problems.append(f"{question.path}: vertices were not drawn")
                if question.edges and not window.canvas.find_withtag("edge"):
                    problems.append(f"{question.path}: edges were not drawn")
                if question.points and not window.canvas.find_withtag("point"):
                    problems.append(f"{question.path}: points were not drawn")
                if question.dual and not window.canvas.find_withtag("dual"):
                    problems.append(f"{question.path}: dual was not drawn")
                if question.target == "face" and not window.canvas.find_withtag("face"):
                    problems.append(f"{question.path}: faces were not drawn ({window.board.face_error})")
                if any(edge.get("directed") for edge in question.edges) and not window.canvas.find_withtag("edge"):
                    problems.append(f"{question.path}: directed edges were not drawn")
            else:
                texts = []
                for child in window.card.winfo_children():
                    try:
                        texts.append(child.cget("text"))
                    except Exception:
                        pass
                blob = "\n".join(texts)
                if question.term not in blob and question.prompt not in blob:
                    problems.append(f"{question.path}: prompt was not shown")
            if window.board.warnings:
                problems.append(f"{question.path}: {window.board.warnings}")
        except Exception:
            problems.append(f"{question.path}\n{traceback.format_exc()}")
        if index and index % 400 == 0:
            print(f"rendered {index} / {total}", flush=True)
            window.update_idletasks()
    window.update()
    if problems:
        preview = "\n".join(problems[:12])
        raise AssertionError(f"{len(problems)} questions failed to render\n{preview}")


def check_setup(window):
    window._begin_quiz("1.1")
    window.update()
    dialog = window.setup_dialog
    if dialog.title() != "QUIZ MODE: Chapter 1, Section 1":
        raise AssertionError(dialog.title())
    dialog.vars["identification"].set(False)
    dialog.vars["concept"].set(False)
    dialog.vars["formula"].set(False)
    dialog.difficulty.set("easy")
    dialog._touched = False
    dialog._refresh()
    if int(float(dialog.scale.cget("from"))) != 5:
        raise AssertionError("slider min is not 5")
    if int(float(dialog.amount.get())) != 10:
        raise AssertionError(f"quiz default {dialog.amount.get()}")
    dialog.confirm_btn.event_generate("<Button-1>")
    window.update()
    session = window.session
    if session is None or session.kind != "quiz" or session.total != 10:
        raise AssertionError("confirm did not start a 10-question quiz")
    if any(item.question.type != "definition" or item.question.section != "1.1" for item in session.attempts):
        raise AssertionError("the quiz was not limited to section 1.1 definitions")
    if any(item.question.difficulty != "easy" for item in session.attempts):
        raise AssertionError("difficulty filter failed")
    styles = {item.style for item in session.attempts}
    if not styles <= {"blank", "choice", "response"} or len(styles) < 2:
        raise AssertionError(f"styles were not mixed: {styles}")

    window._begin_test(1)
    window.update()
    dialog = window.setup_dialog
    if "Chapter 1 Test" not in dialog.title():
        raise AssertionError(dialog.title())
    if int(float(dialog.amount.get())) != 25:
        raise AssertionError(f"chapter test default {dialog.amount.get()}")
    dialog.destroy()

    window._begin_exam()
    window.update()
    picker = window.exam_dialog
    for number in (6, 4, 5):
        picker.vars[number].set(True)
    picker._continue()
    window.update()
    dialog = window.setup_dialog
    if dialog.title() != "QUIZ MODE: Exam":
        raise AssertionError(dialog.title())
    if int(float(dialog.amount.get())) != 40:
        raise AssertionError(f"exam default {dialog.amount.get()}")
    dialog.destroy()

    tiny = window.bank.matching(["6.1"], {"identification"}, "easy")[:3]
    seen = {}

    def pool_fn(_types, _difficulty):
        return tiny

    def on_confirm(pool, amount, _difficulty):
        seen["amount"] = amount
        seen["pool"] = len(pool)

    from editor.quiz.window import SetupDialog
    dialog = SetupDialog(
        window, title="QUIZ MODE: Chapter 6, Section 1", pool_fn=pool_fn,
        default_amount=10, on_confirm=on_confirm,
    )
    window.update()
    if int(float(dialog.scale.cget("from"))) != 3 or int(float(dialog.scale.cget("to"))) != 3:
        raise AssertionError("a bank of 3 did not clamp the slider")
    dialog.confirm_btn.event_generate("<Button-1>")
    window.update()
    if seen.get("amount") != 3 or seen.get("pool") != 3:
        raise AssertionError(f"small bank confirm {seen}")


def check_keyboard(window, bank, results):
    """Number keys, R and W, and the arrows, without stealing a blank that is being typed."""
    choice = next(question for question in bank.questions if question.id == "def-5.1-cut-vertex-easy")
    other = next(question for question in bank.questions if question.id == "def-4.4-isolated-easy")
    session = Session(
        kind="quiz",
        attempts=[Attempt(choice, "choice"), Attempt(other, "blank")],
        difficulty="easy", scope_label="Chapter 1, Section 1", section="1.1",
        chapters=[1], results_root=results, today=WHEN,
    )
    window.results_root = results
    window.tell = lambda *_args, **_kwargs: None
    window.load_session(session)
    window.update()
    window.event_generate("<Key-2>")
    window.update()
    if session.current.tentative != 1:
        raise AssertionError(f"2 selected {session.current.tentative}")
    window.event_generate("<Return>")
    window.update()
    if session.current.phase != "locked" or session.index != 0:
        raise AssertionError("the first Enter did not lock the choice")
    window.event_generate("<Return>")
    window.update()
    if session.index != 1:
        raise AssertionError("Enter did not open the next question")
    window.event_generate("<Left>")
    window.update()
    if session.index != 0 or session.current.phase != "locked":
        raise AssertionError("Left did not return to the locked choice")

    blank = _session(other, "blank", results)
    window.load_session(blank)
    window.update()
    window.entries[0].focus_set()
    window.update()
    window.entries[0].insert(0, "x")
    window.event_generate("<Right>")
    window.update()
    if blank.index != 0 or blank.current.phase != "open":
        raise AssertionError("Right arrow left a blank that was being typed")

    concept = next(question for question in bank.questions if question.id == "concept-adjacent-connected-easy")
    response = _session(concept, "response", results)
    window.load_session(response)
    window.update()
    window.entries[0].insert(0, "a student answer")
    window.event_generate("<Return>")
    window.update()
    if response.current.phase != "self_grade":
        raise AssertionError("the response did not reach self-grading")
    window.event_generate("<Key-w>")
    window.update()
    if response.current.self_mark is not False:
        raise AssertionError("W did not mark the answer wrong")
    window.event_generate("<Key-r>")
    window.update()
    if response.current.self_mark is not True:
        raise AssertionError("R did not mark the answer right")

    route = next(question for question in bank.questions if question.id == "ident-path-easy")
    window.load_session(_session(route, None, results))
    window.update()
    width = max(window.canvas.winfo_width(), 800)
    height = max(window.canvas.winfo_height(), 600)
    window.board.fit(width, height, 80, 78)
    point = window.board.locate("path", width, height)
    if point is None or window.board.hit(point[0], point[1]) != "path":
        raise AssertionError(f"the path route could not be clicked, hit {None if point is None else window.board.hit(*point)}")
    print("OK keyboard")


def check_window(root, window):
    again = root.open_quiz_mode()
    if again is not window:
        raise AssertionError("Quiz Mode opened a second window")
    labels = []

    def walk(widget):
        for child in widget.winfo_children():
            try:
                labels.append(child.cget("text"))
            except Exception:
                pass
            walk(child)

    walk(window)
    if "Tools" in labels:
        raise AssertionError("Quiz Mode built a tool panel")
    if "Score" not in labels or "Exam" not in labels or "Chapters" not in labels:
        raise AssertionError(f"quiz chrome missing: {labels[:12]}")
    button = None

    def find_quiz(widget):
        nonlocal button
        for child in widget.winfo_children():
            try:
                if child.cget("text") == "Quiz Mode":
                    button = child
            except Exception:
                pass
            find_quiz(child)

    find_quiz(root)
    if button is None:
        raise AssertionError("the main window has no Quiz Mode button")


def _raise_callbacks():
    if CALLBACK_ERRORS:
        raise AssertionError("Tk callback errors:\n" + "\n".join(CALLBACK_ERRORS[:4]))


def main():
    import tempfile
    bank = load_bank()
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        check_amount_and_names(folder)
        check_grade_all(bank)
        print(f"graded {len(bank.questions)} questions", flush=True)
        root = GraphEditor()
        root.report_callback_exception = _hook
        root.geometry("1100x720")
        try:
            window = root.open_quiz_mode()
            window.geometry("1200x800")
            root.update()
            window.update()
            check_window(root, window)
            check_render_all(window)
            print(f"rendered {len(window.bank.questions)} questions", flush=True)
            _raise_callbacks()
            check_answers(window, bank, folder)
            answered = check_every_question(window, bank, folder)
            print(f"answered {answered} question styles", flush=True)
            check_navigation_and_report(window, bank, folder)
            check_keyboard(window, bank, folder)
            check_setup(window)
            window.update()
            _raise_callbacks()
        finally:
            try:
                root.destroy()
            except Exception:
                pass
    print(f"OK questions={len(bank.questions)}")


if __name__ == "__main__":
    try:
        main()
    except Exception:
        traceback.print_exc()
        sys.exit(1)
