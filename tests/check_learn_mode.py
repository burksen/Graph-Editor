#!/usr/bin/env python3
"""Headless check for Learn Mode and the fixes around it.

Run with a display, for example:
    xvfb-run -a python3 tests/check_learn_mode.py

The lesson player walks every item in chapters 1-7, including the proof pan
when a proof is stored. Chapter files are validated by the loader.
"""

from __future__ import annotations

import re
import sys
import time
import traceback
import tkinter as tk
from pathlib import Path

CALLBACK_ERRORS = []


def _record_callback_error(exc_type, exc, _tb):
    CALLBACK_ERRORS.append(f"{exc_type.__name__}: {exc}")


ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from editor.app import GraphEditor
from editor.learn.loader import load_chapters_from_dir
from editor.learn.model import LearnDataError, chapter_from_dict, proof_body
from editor.learn.pdfview import INSTALL_MESSAGE, notes_for_chapter, render_pdf_page, render_pdf_pages
from editor.learn.mention import COLORS, color_category, cursor_reached, mention_for, outranks
from editor.learn.player import MS_PER_WORD, READ_YELLOW, _ordinary_word, _slides_for, _word_ends, lesson_player
from editor.learn.sections import placement_for
from editor.matrix import OrbitCamera


def check_camera():
    cam = OrbitCamera()
    width, height = 800, 600
    for yaw, pitch in ((0.2, 0.2), (1.1, -0.8), (2.4, 1.1), (-0.5, 0.0)):
        cam.yaw = yaw
        cam.pitch = pitch
        cam.distance = 6
        cam.target = [0.0, 0.0, 0.0]
        origin_x, origin_y, _origin_z = cam.project((0.0, 0.0, 0.0), width, height)
        if abs(origin_x - width / 2) > 1.5 or abs(origin_y - height / 2) > 1.5:
            raise AssertionError(f"origin left the center at yaw {yaw} pitch {pitch}: {origin_x}, {origin_y}")
        for end in ((1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0)):
            end_x, end_y, _end_z = cam.project(end, width, height)
            neg = tuple(-coord for coord in end)
            neg_x, neg_y, _neg_z = cam.project(neg, width, height)
            cross = (end_x - origin_x) * (neg_y - origin_y) - (end_y - origin_y) * (neg_x - origin_x)
            if abs(cross) > 3.0:
                raise AssertionError(f"axis missed the origin ({cross}) at yaw {yaw} pitch {pitch}")
    cam.reset()
    world = (0.35, 0.15, -0.25)
    screen_x, screen_y, _depth = cam.project(world, width, height)
    cam.zoom_toward(screen_x, screen_y, width, height, 0.75)
    zoom_x, zoom_y, _depth = cam.project(world, width, height)
    if abs(screen_x - zoom_x) > 1.5 or abs(screen_y - zoom_y) > 1.5:
        raise AssertionError(f"zoom left the pointer: {(screen_x, screen_y)} -> {(zoom_x, zoom_y)}")
    cam.zoom_toward(screen_x, screen_y, width, height, 1.35)
    back_x, back_y, _depth = cam.project(world, width, height)
    if abs(screen_x - back_x) > 2.0 or abs(screen_y - back_y) > 2.0:
        raise AssertionError(f"zoom out left the pointer: {(screen_x, screen_y)} -> {(back_x, back_y)}")
    cam.reset()
    cam.pan(50, -20, width, height)
    moved_x, moved_y, _depth = cam.project((0.0, 0.0, 0.0), width, height)
    if abs(moved_x - width / 2) < 5 and abs(moved_y - height / 2) < 5:
        raise AssertionError("pan did not move the origin")
    cam.reset()
    home_x, home_y, _depth = cam.project((0.0, 0.0, 0.0), width, height)
    if abs(home_x - width / 2) > 1.5 or abs(home_y - height / 2) > 1.5:
        raise AssertionError("reset did not put the origin back")


def check_notes():
    found = {}
    for number in range(1, 8):
        files = notes_for_chapter(number)
        if not files:
            raise AssertionError(f"chapter {number} notes were not found")
        for path in files:
            if not Path(path).is_file():
                raise AssertionError(f"missing notes file {path}")
        found[number] = len(files)
        for path in files:
            png = render_pdf_page(path, 1, 120)
            if not png or not png.startswith(b"\x89PNG"):
                raise AssertionError(f"first page did not render: {path}")
    pages = render_pdf_pages(notes_for_chapter(1)[0], 120)
    if not pages or not pages[0].startswith(b"\x89PNG"):
        raise AssertionError("chapter 1 notes did not render to PNG")
    return found


def check_model_rejects_a_bad_beat():
    chapters, errors = load_chapters_from_dir()
    if errors or len(chapters) != 7:
        raise AssertionError(f"chapter load failed: {errors}")
    for chapter in chapters:
        for item in chapter.items:
            _check_step_text(item)
            _check_read_pace(item)
            for step in item.animation_script.steps:
                if not step.spans:
                    raise AssertionError(f"{item.id} step {step.index} has no spans")
    sample = chapters[5].item_by_id("thm_6_1_t1")
    if sample is None or len(sample.proof_beats) < 3:
        raise AssertionError("thm_6_1_t1 has no authored proof beats")
    payload = chapters[0].to_dict()
    payload["items"][0]["proof_beats"] = [["not in the proof", 0]]
    try:
        chapter_from_dict(payload)
    except LearnDataError:
        return chapters
    raise AssertionError("a proof beat outside the proof was accepted")


_FILLER = re.compile(
    r"^(suppose|otherwise|then|hence|thus|therefore|so|now|and|but|if|when|"
    r"since|because|moreover|furthermore|also|next|finally|indeed|however)\.?$",
    re.IGNORECASE,
)


def _check_step_text(item):
    """Each slide is a sentence or a clause, not a connective by itself."""
    statement = item.statement_text or ""
    body = proof_body(item.proof_text)
    for step in item.animation_script.steps:
        contexts = [span for span in step.spans if span.role == "context"]
        if len(contexts) != 1:
            raise AssertionError(f"{item.id} step {step.index} has {len(contexts)} context spans")
        ctx = contexts[0]
        source = statement if ctx.source == "statement" else body
        text = " ".join(source[ctx.start:ctx.end].split())
        words = text.split()
        if len(words) < 4:
            raise AssertionError(f"{item.id} step {step.index} is only {text!r}")
        if _FILLER.match(text.rstrip(".")):
            raise AssertionError(f"{item.id} step {step.index} is a filler slide: {text!r}")
        for span in step.spans:
            if span.role != "focus":
                continue
            if not (span.vertices or span.edges):
                raise AssertionError(f"{item.id} step {step.index} blue phrase names nothing")
            snippet = source[span.start:span.end]
            before = source[span.start - 1] if span.start else ""
            after = source[span.end] if span.end < len(source) else ""
            if (before.isalnum() and snippet[:1].isalnum()) or (after.isalnum() and snippet[-1:].isalnum()):
                raise AssertionError(f"{item.id} step {step.index} blue phrase cuts a word ({snippet!r})")


def _check_read_pace(item):
    """The yellow cursor advances one word at a time, at the same pace on every slide."""
    for slide in _slides_for(item):
        reads = [event for event in slide.events if event[1] == "read"]
        if not reads:
            raise AssertionError(f"{item.id} slide has nothing to read")
        if reads[-1][2] != slide.read_end:
            raise AssertionError(f"{item.id} cursor stops before the end of the step")
        gaps = [right[0] - left[0] for left, right in zip(reads, reads[1:])]
        if any(gap != MS_PER_WORD for gap in gaps):
            raise AssertionError(f"{item.id} read pace is not steady: {gaps[:4]}")
        if reads[0][0] != MS_PER_WORD:
            raise AssertionError(f"{item.id} first word is not at the usual pace")


def check_placement(chapters):
    """Every item is in one section, and the sections match the quiz layout."""
    quiz_ids = set()
    for chapter_dir in sorted((ROOT / "quiz_mode").glob("chapter_*")):
        if not chapter_dir.is_dir():
            continue
        for child in chapter_dir.iterdir():
            if child.is_dir() and child.name[:1].isdigit():
                quiz_ids.add(child.name)
    learn_ids = set()
    for chapter in chapters:
        placed = placement_for(chapter)
        if placed.unplaced or placed.missing_ids:
            names = [item.id for item in placed.unplaced]
            raise AssertionError(
                f"chapter {chapter.number} unplaced {names} missing {placed.missing_ids}"
            )
        flat = []
        for section in placed.sections:
            learn_ids.add(section.section_id)
            if not section.items:
                raise AssertionError(f"section {section.section_id} has no items")
            if not section.notes or not Path(section.notes[0][0]).is_file():
                raise AssertionError(f"section {section.section_id} notes are missing")
            flat.extend(item.id for item in section.items)
        if flat != [item.id for item in chapter.items]:
            raise AssertionError(f"chapter {chapter.number} items are not the section list in order")
        _check_inventory(chapter, placed)
    if learn_ids != quiz_ids:
        raise AssertionError(f"section ids {sorted(learn_ids)} != quiz folders {sorted(quiz_ids)}")
    return learn_ids


def _check_inventory(chapter, placed):
    by_id = {section.section_id: section for section in placed.sections}
    folder = ROOT / "quiz_mode" / f"chapter_{chapter.number}"
    for section in placed.sections:
        inventory = folder / section.section_id / "inventory.md"
        text = inventory.read_text(encoding="utf-8")
        source = re.search(r"Source:\s+`([^`]+)`", text)
        if source is None:
            raise AssertionError(f"{inventory} has no notes source")
        pdf_name = Path(source.group(1)).name
        names = {Path(path).name for path, _first, _last in section.notes}
        if pdf_name not in names:
            raise AssertionError(f"section {section.section_id} notes {names} omit {pdf_name}")
        line = ""
        for raw in text.splitlines():
            if "Stored lessons" in raw or "Lesson items already stored" in raw:
                line = raw
                break
        ids = re.findall(r"`((?:def|thm|lemma|lem|prop|cor)_[A-Za-z0-9_]+)`", line)
        got = [item.id for item in section.items]
        if "through" in line and len(ids) >= 2:
            order = [item.id for item in chapter.items]
            expect = order[order.index(ids[0]):order.index(ids[1]) + 1]
            if got != expect:
                raise AssertionError(f"section {section.section_id} span {got[0]}..{got[-1]} != {ids[0]}..{ids[1]}")
        elif len(ids) >= 3 and got != ids:
            raise AssertionError(f"section {section.section_id} items != inventory list")
        elif len(ids) == 1 and ids[0] not in got:
            raise AssertionError(f"section {section.section_id} is missing {ids[0]}")
    borders = {
        "5.1": "thm_5_1_brooks",
        "5.2": "def_5_2_mycielski",
        "5.3": "def_5_3_count",
        "7.1": "def_7_1_line",
        "7.2": "def_7_2_hamilton",
    }
    for section_id, item_id in borders.items():
        if chapter.number != int(section_id.split(".")[0]):
            continue
        if item_id not in {item.id for item in by_id[section_id].items}:
            raise AssertionError(f"{item_id} is not in section {section_id}")


def _window_labels(widget):
    found = []
    for child in widget.winfo_children():
        if child.winfo_class() == "Label":
            found.append(child.cget("text"))
        found.extend(_window_labels(child))
    return found


def check_missing_pymupdf(root):
    import editor.learn.pdfview as pdfview
    original = pdfview._pymupdf
    pdfview._pymupdf = lambda: None
    win = tk.Toplevel(root)
    try:
        viewer = pdfview.PdfViewer(win)
        viewer.pack(fill="both", expand=True)
        viewer.set_files((notes_for_chapter(1)[0],))
        root.update()
        if INSTALL_MESSAGE not in viewer.status.cget("text"):
            raise AssertionError(f"missing PyMuPDF said {viewer.status.cget('text')!r}")
        if viewer._photo is not None:
            raise AssertionError("a page was drawn without PyMuPDF")
    finally:
        pdfview._pymupdf = original
        win.destroy()
        root.update()


def _assert_page_drawn(viewer, label):
    root_update = viewer.winfo_toplevel()
    root_update.update()
    if viewer._photo is None:
        raise AssertionError(f"{label} did not draw a page: {viewer.status.cget('text')!r}")
    if viewer._photo.width() < 40 or viewer._photo.height() < 40:
        raise AssertionError(f"{label} page is {viewer._photo.width()}x{viewer._photo.height()}")
    text = viewer.page_label.cget("text")
    if re.fullmatch(r"1 / [1-9][0-9]*", text) is None:
        raise AssertionError(f"{label} page label is {text!r}")
    if "could not be drawn" in viewer.status.cget("text").lower():
        raise AssertionError(f"{label} status: {viewer.status.cget('text')}")
    region = viewer.view.cget("scrollregion").split()
    if len(region) != 4:
        raise AssertionError(f"{label} has no scroll region")
    page_h = float(region[3])
    view_h = float(viewer.view.winfo_height() or 0)
    shown = viewer.view.yview()
    if page_h > view_h + 2 and shown[1] >= 0.999:
        raise AssertionError(f"{label} page is taller than the pane and does not scroll")


def check_section_windows(root):
    """Open every chapter List view and every section popup, and draw each first page."""
    import pymupdf

    from editor.learn.window import _open_section, _toggle_chapter

    learn = root.open_learn_mode()
    root.update()
    learn.update()
    seen = []
    opened = 0
    try:
        if len(learn.chapters) != 7:
            raise AssertionError(f"Learn Mode loaded {len(learn.chapters)} chapters")
        first_row = learn._chapter_rows[0]
        first_row["button"].event_generate("<Button-1>")
        learn.update()
        if learn._chapter_open != first_row["chapter"].number:
            raise AssertionError("clicking a chapter did not expand it")
        if not first_row["sections"] and not learn._chapter_rows[0]["sections"]:
            raise AssertionError("the expanded chapter has no section buttons")
        _toggle_chapter(learn, learn.chapters[1])
        learn.update()
        if learn._chapter_open != learn.chapters[1].number:
            raise AssertionError("the second chapter did not expand")
        if learn._chapter_rows[0]["sections"]:
            raise AssertionError("the first chapter stayed expanded")
        _toggle_chapter(learn, learn.chapters[1])
        learn.update()
        for chapter in learn.chapters:
            _toggle_chapter(learn, chapter)
            learn.update()
            row = next(entry for entry in learn._chapter_rows if entry["chapter"] is chapter)
            placed = row["placement"]
            if len(row["sections"]) != len(placed.sections):
                raise AssertionError(f"chapter {chapter.number} section buttons do not match")
            if any("Play runs the lesson" in text or "Notes are the lecture PDFs" in text for text in _window_labels(learn)):
                raise AssertionError("the chapter list still has the notes introduction")
            for button, section in zip(row["sections"], placed.sections):
                button.event_generate("<Button-1>")
                learn.update()
                popup = learn._expand_windows.get(("section", section.section_id))
                if popup is None or not popup.winfo_exists():
                    raise AssertionError(f"section {section.section_id} did not open")
                again = _open_section(learn, chapter, section)
                learn.update()
                if again is not popup:
                    raise AssertionError(f"section {section.section_id} opened a second window")
                popup.deiconify()
                _assert_page_drawn(popup._pdf, f"section {section.section_id}")
                shown = list(popup._item_blocks)
                expect = [item.id for item in section.items]
                if shown != expect:
                    raise AssertionError(f"section {section.section_id} shows {shown} != {expect}")
                plays = [widget.cget("text") for widget in popup._buttons if "Play" in widget.cget("text")]
                proofs = [widget.cget("text") for widget in popup._buttons if widget.cget("text") == "Show proof"]
                if len(plays) != len(expect) or len(proofs) != len(expect):
                    raise AssertionError(f"section {section.section_id} cards are incomplete")
                labels = "\n".join(_window_labels(popup))
                if "Play runs the lesson" in labels or "Notes are the lecture PDFs" in labels:
                    raise AssertionError(f"section {section.section_id} still has the notes introduction")
                seen.extend(shown)
                opened += 1
            row["plus"].event_generate("<Button-1>")
            learn.update()
            listed = learn._expand_windows.get(("chapter", chapter.number))
            if listed is None or not listed.winfo_exists():
                raise AssertionError(f"chapter {chapter.number} List did not open")
            listed.iconify()
            learn.update()
            row["plus"].event_generate("<Button-1>")
            learn.update()
            if learn._expand_windows.get(("chapter", chapter.number)) is not listed:
                raise AssertionError(f"chapter {chapter.number} List opened a second window")
            if listed.state() != "normal":
                raise AssertionError(f"chapter {chapter.number} List stayed minimized")
            _assert_page_drawn(listed._pdf, f"chapter {chapter.number}")
            if list(listed._item_blocks) != [item.id for item in chapter.items]:
                raise AssertionError(f"chapter {chapter.number} List is not the full chapter")
            if tuple(listed._pdf._files) != notes_for_chapter(chapter.number):
                raise AssertionError(f"chapter {chapter.number} notes files changed")
            total = 0
            for path in listed._pdf._files:
                doc = pymupdf.open(path)
                try:
                    total += int(doc.page_count)
                finally:
                    doc.close()
            if len(listed._pdf._sequence) != total or total < 1:
                raise AssertionError(f"chapter {chapter.number} shows {len(listed._pdf._sequence)} pages, notes have {total}")
            labels = "\n".join(_window_labels(listed))
            if "Play runs the lesson" in labels or "Notes are the lecture PDFs" in labels:
                raise AssertionError(f"chapter {chapter.number} List still has the notes introduction")
            opened += 1
            if chapter.number == 1 and len(listed._pdf._sequence) > 1:
                width = listed._pdf._photo.width()
                listed._pdf._zoom_by(1)
                learn.update()
                if listed._pdf._photo is None or listed._pdf._photo.width() <= width:
                    raise AssertionError("zoom did not enlarge the page")
                if listed._pdf.zoom_label.cget("text") == "100%":
                    raise AssertionError("zoom label stayed at 100%")
                listed._pdf._forward()
                learn.update()
                if not listed._pdf.page_label.cget("text").startswith("2 / "):
                    raise AssertionError(f"Next stayed on {listed._pdf.page_label.cget('text')}")
                listed._pdf._back()
                learn.update()
                if not listed._pdf.page_label.cget("text").startswith("1 / "):
                    raise AssertionError("Back did not return to the first page")
        if len(seen) != len(set(seen)):
            raise AssertionError("an item is in more than one section popup")
        chapter_ids = [item.id for chapter in learn.chapters for item in chapter.items]
        if sorted(seen) != sorted(chapter_ids):
            missing = sorted(set(chapter_ids) - set(seen))
            extra = sorted(set(seen) - set(chapter_ids))
            raise AssertionError(f"section popups missing {missing} extra {extra}")
        _check_chapter3_split(learn)
    finally:
        try:
            learn.destroy()
        except Exception:
            pass
        root.update()
    if CALLBACK_ERRORS:
        raise AssertionError(f"Tk callback errors: {CALLBACK_ERRORS[:3]}")
    return opened


def _check_chapter3_split(learn):
    import pymupdf

    early = learn._expand_windows.get(("section", "3.2"))
    late = learn._expand_windows.get(("section", "3.3"))
    if early is None or late is None:
        raise AssertionError("chapter 3 section windows are missing")
    first = [(path, index) for path, index in early._pdf._sequence]
    second = [(path, index) for path, index in late._pdf._sequence]
    if not first or not second:
        raise AssertionError("chapter 3 section notes have no pages")
    if first[0][0] != second[0][0]:
        raise AssertionError("sections 3.2 and 3.3 are not the shared notes PDF")
    if first[-1][1] + 1 != second[0][1]:
        raise AssertionError("section 3.3 does not start on the page after section 3.2")
    doc = pymupdf.open(first[0][0])
    try:
        count = int(doc.page_count)
        # The cover names both lectures. Lecture 16 itself starts the §3.3 pages.
        early_body = "\n".join(doc[index].get_text("text") for _path, index in first[1:])
        late_text = doc[second[0][1]].get_text("text")
    finally:
        doc.close()
    indexes = [index for _path, index in first + second]
    if indexes != list(range(count)):
        raise AssertionError("sections 3.2 and 3.3 do not cover their PDF once")
    if "Lecture 16" in early_body or "Lecture 16" not in late_text:
        raise AssertionError("the chapter 3 page split is not at Lecture 16")


def check_complete_handlers(editor):
    if editor._an_is_complete == editor._an_complete_analysis:
        raise AssertionError("Complete Graph? and Complete Analysis are the same function")
    editor.vertices = [{
        "id": 1, "x": 0.0, "y": 0.0, "label": "1", "kind": "integer",
    }, {
        "id": 2, "x": 80.0, "y": 0.0, "label": "2", "kind": "integer",
    }]
    editor.edges = []
    editor.next_vid = 3
    editor._an_is_complete()
    editor.update()
    window = editor._tool_windows.get("result:Complete Graph?")
    if window is None or not window.winfo_exists():
        raise AssertionError("Complete Graph? did not open a result")
    text = _window_text(window)
    if "No" not in text:
        raise AssertionError(f"two isolated vertices were called complete: {text!r}")
    editor.edges = [{
        "id": 1, "u": 1, "v": 2, "directed": False, "user_weight": None,
        "loop_hx": 40.0, "loop_hy": 40.0,
    }]
    editor._an_is_complete()
    editor.update()
    text = _window_text(editor._tool_windows["result:Complete Graph?"])
    if "Yes" not in text:
        raise AssertionError(f"K2 was not complete: {text!r}")
    editor._an_complete_analysis()
    editor.update()
    report = editor._tool_windows.get("report:Complete Analysis")
    if report is None or not report.winfo_exists():
        raise AssertionError("Complete Analysis did not open its report")
    if "Total Vertex Amount" not in _window_text(report):
        raise AssertionError("Complete Analysis did not report the vertex count")
    again = editor.analyze_dialog()
    editor.update()
    if editor.analyze_dialog() is not again:
        raise AssertionError("Analyze opened a second window")


def _window_text(window) -> str:
    chunks = []
    for child in window.winfo_children():
        if child.winfo_class() == "Text":
            chunks.append(child.get("1.0", "end"))
        elif child.winfo_class() == "Label":
            chunks.append(child.cget("text"))
    return "\n".join(chunks)


def _seed_user_vertex(editor):
    editor.vertices = [{
        "id": 7, "x": -200.0, "y": -40.0, "label": "U", "kind": "name",
    }]
    editor.edges = []
    editor.texts = []
    editor.drawings = []
    editor.paint_verts = []
    editor.paint_edges = []
    editor.selected_v = set()
    editor.next_vid = 8
    editor.redraw()


def _drain(player, root, item_id, seconds=8):
    deadline = time.monotonic() + seconds
    idle = 0
    while time.monotonic() < deadline:
        if player.state == "playing" and player.speed < 1e6:
            player.set_speed(1e6)
        root.update()
        if player.state != "playing":
            idle += 1
            if idle >= 2:
                return
        else:
            idle = 0
        time.sleep(0.02)
    raise TimeoutError(f"{item_id} stayed {player.state} on slide {player.slide_index}")


class SpanWatch:
    """Checks one settled slide against the step's spans."""

    def __init__(self):
        self.group_of = {}

    def check(self, player):
        item = player.item
        if item is None or player.slide_index < 0:
            return
        slides = player._slides
        if not slides:
            return
        if not slides[player.slide_index].steps:
            return
        step = item.animation_script.steps[slides[player.slide_index].steps[0]]
        if not step.spans:
            return
        if not player._revealed:
            raise AssertionError(f"{item.id} step {step.index} settled with the sentence hidden")
        self._check_groups(item, step)
        self._check_graph(player, item, step)
        self._check_text(player, item, step)

    def _check_groups(self, item, step):
        if step.picture is not None:
            target = item.animation_script.steps[step.picture]
            expected = {}
            for span in target.spans:
                for ref in span.vertices + span.edges:
                    expected[ref] = span.group
            for span in step.spans:
                for ref in span.vertices + span.edges:
                    if ref in expected and expected[ref] != span.group:
                        raise AssertionError(
                            f"{item.id} step {step.index}: {ref} left group {expected[ref]} for {span.group}"
                        )
            return
        if any(action.op == "clear_board" for action in step.canvas_actions):
            self.group_of = {}
        for span in step.spans:
            for ref in span.vertices + span.edges:
                sticky = self.group_of.get(ref)
                if sticky is not None and sticky != span.group:
                    raise AssertionError(
                        f"{item.id} step {step.index}: {ref} changed from {sticky} to {span.group}"
                    )
                self.group_of[ref] = span.group

    def _check_graph(self, player, item, step):
        text = _step_text(player, item, step)
        expected = {}
        categories = {}
        for span in step.spans:
            if span.role != "focus":
                continue
            if not cursor_reached(player._read_pos, span.start):
                raise AssertionError(f"{item.id} step {step.index} settled before the cursor entered a phrase")
            phrase = text[span.start:span.end]
            mention = mention_for(phrase, span.vertices, span.edges)
            paints = []
            if mention.vertex_color:
                paints.append(("vertex", mention.vertices, mention.vertex_color))
            if mention.edge_color:
                paints.append(("edge", mention.edges, mention.edge_color))
            for kind, names, color in paints:
                category = color_category(color)
                for name in names:
                    key = (kind, name)
                    previous = categories.get(key)
                    if previous is not None and not outranks(category, previous, kind):
                        continue
                    categories[key] = category
                    expected[key] = color
        painted = {}
        editor = player.editor
        by_id = {}
        for name, (kind, ident) in player.refs.items():
            by_id[(kind, ident)] = name
        for ident, color in editor.paint_verts:
            name = by_id.get(("vertex", ident))
            if name is None:
                raise AssertionError(f"{item.id} step {step.index}: painted vertex {ident} has no name")
            painted[("vertex", name)] = color
        for ident, color in editor.paint_edges:
            name = by_id.get(("edge", ident))
            if name is None:
                raise AssertionError(f"{item.id} step {step.index}: painted edge {ident} has no name")
            painted[("edge", name)] = color
        if set(painted) != set(expected):
            extra = set(painted) - set(expected)
            missing = set(expected) - set(painted)
            raise AssertionError(
                f"{item.id} step {step.index}: highlights drifted, extra {sorted(extra)}, missing {sorted(missing)}"
            )
        for key, color in expected.items():
            if painted[key] != color:
                raise AssertionError(
                    f"{item.id} step {step.index}: {key} painted {painted[key]}, expected {color}"
                )
            found = player.refs.get(key[1])
            if found is None or found[0] != key[0]:
                raise AssertionError(f"{item.id} step {step.index}: {key} is not on the board")
            alive = editor.vertices if key[0] == "vertex" else editor.edges
            if not any(obj["id"] == found[1] for obj in alive):
                raise AssertionError(f"{item.id} step {step.index}: {key} was highlighted after it was removed")

    def _check_text(self, player, item, step):
        source = step.spans[0].source
        if source == "proof":
            box = player.proof_box
            offset = len("Proof:\n")
            text = player._proof_body
        else:
            box = player.statement
            offset = player._prefix_len
            text = item.statement_text
        if box is None:
            raise AssertionError(f"{item.id} step {step.index}: the {source} box is missing")
        context = max((span for span in step.spans if span.role == "context"), key=lambda span: span.end - span.start)
        focuses = [span for span in step.spans if span.role == "focus"]
        for span in step.spans:
            if not (span.vertices or span.edges):
                raise AssertionError(f"{item.id} step {step.index}: a text span names no graph object")
            snippet = text[span.start:span.end]
            if not snippet.strip():
                raise AssertionError(f"{item.id} step {step.index}: empty highlighted text")
        yellow = _tag_ranges(box, "read", offset)
        if yellow != [(context.start, context.end)]:
            raise AssertionError(
                f"{item.id} step {step.index}: yellow {yellow} is not the current step {(context.start, context.end)}"
            )
        if box.tag_cget("read", "background").lower() != READ_YELLOW.lower():
            raise AssertionError(f"{item.id} step {step.index}: the read cursor is not yellow")
        want = {category: [] for category in COLORS}
        for span in focuses:
            phrase = text[span.start:span.end]
            mention = mention_for(phrase, span.vertices, span.edges)
            for lo, hi, category in mention.slices:
                want[category].append((span.start + lo, span.start + hi))
        for category, ranges in want.items():
            got = _merge_ranges(_tag_ranges(box, f"obj_{category}", offset))
            expected = _merge_ranges(ranges)
            if got != expected:
                raise AssertionError(
                    f"{item.id} step {step.index}: {category} text {got} != {expected}"
                )
            if expected and box.tag_cget(f"obj_{category}", "background").lower() != COLORS[category].lower():
                raise AssertionError(f"{item.id} step {step.index}: {category} chip is not {COLORS[category]}")
        # A phrase only colors objects that the step actually shows.
        named = set()
        for span in focuses:
            phrase = text[span.start:span.end]
            mention = mention_for(phrase, span.vertices, span.edges)
            for name in mention.vertices:
                named.add(("vertex", name))
            for name in mention.edges:
                named.add(("edge", name))
        shown = set()
        for span in step.spans:
            for name in span.vertices:
                shown.add(("vertex", name))
            for name in span.edges:
                shown.add(("edge", name))
        if not named <= shown:
            raise AssertionError(f"{item.id} step {step.index}: colored text names objects the step does not show")


def _check_view_keeps_highlights(player, item_id):
    """Zoom and pan redraw the same marks. They are stored on the objects, not the screen."""
    editor = player.editor
    before = (list(editor.paint_verts), list(editor.paint_edges), tuple(player.highlight_ranges))
    zoom, pan_x, pan_y = editor.zoom, editor.pan_x, editor.pan_y
    editor.zoom = min(max(zoom * 1.4, 0.4), 2.5)
    editor.pan_x = pan_x + 36
    editor.pan_y = pan_y - 24
    editor.redraw()
    after = (list(editor.paint_verts), list(editor.paint_edges), tuple(player.highlight_ranges))
    if after != before:
        raise AssertionError(f"{item_id} lost highlights after zoom and pan")
    if (editor.paint_verts or editor.paint_edges) and not editor.canvas.find_all():
        raise AssertionError(f"{item_id} zoom left the board blank")
    editor.zoom, editor.pan_x, editor.pan_y = zoom, pan_x, pan_y
    editor.redraw()


def _step_text(player, item, step):
    source = step.spans[0].source
    if source == "proof":
        return player._proof_body
    return item.statement_text


def _merge_ranges(ranges):
    """Join ranges that touch, the way a text tag reports them."""
    merged = []
    for start, end in sorted(ranges):
        if merged and start <= merged[-1][1]:
            merged[-1] = (merged[-1][0], max(merged[-1][1], end))
        else:
            merged.append((start, end))
    return merged


def _tag_ranges(box, tag, offset):
    raw = box.tag_ranges(tag)
    got = []
    for start, end in zip(raw[0::2], raw[1::2]):
        got.append((_text_offset(box, start) - offset, _text_offset(box, end) - offset))
    return got


def _text_offset(box, index):
    counted = box.count("1.0", index, "chars")
    if not counted:
        return 0
    return counted[0] if isinstance(counted, tuple) else counted


def _play_item(player, root, item):
    watch = SpanWatch()
    player.play(item)
    root.update()
    if player.state == "playing":
        player.pause()
        if player.state != "paused":
            raise AssertionError(f"{item.id} did not pause")
        player.resume()
        if player.state != "playing":
            raise AssertionError(f"{item.id} did not resume")
        # The read is one word at a time. The check does not wait out that pace.
        player.set_speed(1e6)
    _drain(player, root, item.id)
    watch.check(player)
    _check_view_keeps_highlights(player, item.id)
    if player.item is None:
        raise AssertionError(f"{item.id} lost its item")
    player.rewind_to_start()
    root.update()
    if player.speed != 1.0:
        raise AssertionError(f"{item.id} rewind did not return to 1×")
    if player.state == "paused":
        player.resume()
    _drain(player, root, item.id)
    watch.check(player)
    seen = 0
    for _step in range(500):
        if player.state == "complete":
            return seen + 1
        before = (player.slide_index, player.phase, player.state)
        player.next_slide()
        root.update()
        if player.state == "playing":
            player.set_speed(1e6)
        _drain(player, root, item.id)
        if player.slide_index > 0:
            player.previous_slide()
            root.update()
            player.next_slide()
            root.update()
            if player.state == "playing":
                player.set_speed(1e6)
            _drain(player, root, item.id)
        watch.check(player)
        after = (player.slide_index, player.phase, player.state)
        seen += 1
        if player.state == "complete":
            return seen + 1
        if after == before and player.state != "playing":
            raise AssertionError(f"{item.id} did not advance from {before}")
    raise AssertionError(f"{item.id} has more slides than the check allows")


def _paint_map(player):
    by_id = {}
    for name, (kind, ident) in player.refs.items():
        by_id[(kind, ident)] = name
    found = {}
    for ident, color in player.editor.paint_verts:
        found[("vertex", by_id[("vertex", ident)])] = color.lower()
    for ident, color in player.editor.paint_edges:
        found[("edge", by_id[("edge", ident)])] = color.lower()
    return found


def check_phrase_classes(chapters):
    """Every focus phrase in the 263 lessons has a category, and the spot checks hold."""
    items = [item for chapter in chapters for item in chapter.items]
    if len(items) != 263:
        raise AssertionError(f"expected 263 lessons, found {len(items)}")
    counts = {}
    for item in items:
        statement = item.statement_text or ""
        body = proof_body(item.proof_text)
        for step in item.animation_script.steps:
            for span in step.spans:
                if span.role != "focus":
                    continue
                source = statement if span.source == "statement" else body
                phrase = source[span.start:span.end]
                mention = mention_for(phrase, span.vertices, span.edges)
                if mention.category not in COLORS and mention.category != "mixed":
                    raise AssertionError(f"{item.id} phrase {phrase!r} has no category")
                if not mention.slices:
                    raise AssertionError(f"{item.id} phrase {phrase!r} colors no words")
                counts[mention.category] = counts.get(mention.category, 0) + 1
                if mention.category == "vertex" and mention.edges:
                    raise AssertionError(f"{item.id} vertex phrase {phrase!r} paints edges")
                if mention.category == "edge" and mention.vertices and span.edges:
                    raise AssertionError(f"{item.id} edge phrase {phrase!r} paints endpoints")
    # Locked after reading the lessons. Mixed phrases name two objects at once.
    expect = {
        "edge": 779, "vertex": 624, "tree": 69, "matching": 70,
        "face": 56, "component": 43, "cut": 34, "flow": 1, "mixed": 12,
    }
    if counts != expect:
        raise AssertionError(f"phrase counts {counts} != {expect}")
    samples = {
        ("def_2_1", "vertices"): "vertex",
        ("def_2_1", "path"): "edge",
        ("def_2_1", "walk"): "edge",
        ("def_1_1", "tree"): "tree",
        ("def_1_1", "forest"): "tree",
        ("def_3_1_match", "matching"): "matching",
        ("def_6_1_drawing", "face"): "face",
        ("thm_5_3", "cut-edge"): "cut",
        ("def_4_1", "components"): "component",
        ("prop_4_3_menger", "unit flows on directed paths"): "flow",
        ("cor_10_6", "vertex path"): "edge",
        ("def_1_1", "leaf"): "vertex",
        ("prop_4_1_share", "cut-vertex"): "vertex",
    }
    seen = set()
    for item in items:
        statement = item.statement_text or ""
        body = proof_body(item.proof_text)
        for step in item.animation_script.steps:
            for span in step.spans:
                if span.role != "focus":
                    continue
                source = statement if span.source == "statement" else body
                phrase = " ".join(source[span.start:span.end].split())
                key = (item.id, phrase)
                if key not in samples:
                    continue
                mention = mention_for(source[span.start:span.end], span.vertices, span.edges)
                if mention.category != samples[key]:
                    raise AssertionError(f"{item.id} {phrase!r} is {mention.category}, expected {samples[key]}")
                seen.add(key)
    if seen != set(samples):
        raise AssertionError(f"spot checks missing {set(samples) - seen}")
    _check_repaired_phrases(chapters)
    # A path phrase does not color its endpoints. A later vertex phrase does.
    path = mention_for("path P", ["u", "v"], ["uv"])
    if path.category != "edge" or path.vertices or path.edges != ("uv",):
        raise AssertionError(f"path endpoints were colored: {path}")
    named = mention_for("vertex u", ["u"], [])
    if named.category != "vertex" or named.vertices != ("u",) or named.edges:
        raise AssertionError(f"named vertex was not blue: {named}")
    both = mention_for("neither a vertex nor an edge", ["u", "v"], ["uv"])
    if both.vertex_color != COLORS["vertex"] or both.edge_color != COLORS["edge"]:
        raise AssertionError(f"mixed phrase lost a side: {both}")
    print("OK phrase classes", counts)


def _focus_phrase(item, step, phrase):
    source = item.statement_text if step.spans[0].source == "statement" else proof_body(item.proof_text)
    for span in step.spans:
        if span.role == "focus" and source[span.start:span.end] == phrase:
            return span
    return None


def _check_repaired_phrases(chapters):
    """Phrases that used to turn blue in the text and leave the graph plain."""
    by_id = {item.id: item for chapter in chapters for item in chapter.items}
    expected = {
        ("prop_6_1_not_outerplanar", 0, "vertex"): {"s"},
        ("lemma_2_3_oddpaths", 2, "another odd vertex b."): {"b"},
        ("thm_2_3_postman", 1, "exactly two odd vertices"): {"pa", "pc"},
        ("thm_2_3_postman", 3, "pair all the odd vertices"): {"a", "b", "c", "f", "g", "j", "k", "l"},
        ("prop_4_1_isolate", 0, "single vertex"): {"fm"},
        ("prop_4_1_isolate", 1, "minimum-degree vertex"): {"c0"},
        ("prop_6_1_outer_degree", 2, "two nonadjacent vertices of degree at most 2"): {"b", "d"},
    }
    for (item_id, index, phrase), verts in expected.items():
        span = _focus_phrase(by_id[item_id], by_id[item_id].animation_script.steps[index], phrase)
        if span is None or set(span.vertices) != verts:
            raise AssertionError(f"{item_id} step {index} {phrase!r} names {None if span is None else span.vertices}")
        mention = mention_for(phrase, span.vertices, span.edges)
        if set(mention.vertices) != verts or mention.vertex_color != COLORS["vertex"]:
            raise AssertionError(f"{item_id} {phrase!r} paints {mention.vertices}")
    bridges = by_id["thm_5_3"].animation_script.steps[2]
    source = by_id["thm_5_3"].statement_text
    for span in bridges.spans:
        if span.role == "focus" and source[span.start:span.end] == "cycle":
            raise AssertionError("the two bridges were colored as a cycle")
    tree = by_id["cor_4_1"].animation_script.steps[6]
    tree_text = proof_body(by_id["cor_4_1"].proof_text) if tree.spans[0].source == "proof" else by_id["cor_4_1"].statement_text
    for span in tree.spans:
        if span.role == "focus" and tree_text[span.start:span.end].strip().lower() == "cycle":
            raise AssertionError("the tree edges were colored as a cycle")
    join = by_id["prop_7_2_path_join"]
    if len(join.animation_script.steps) != 4:
        raise AssertionError("the repeated sentence about w is still a slide")
    print("OK repaired phrases")


def check_reading_room(root, chapters):
    """A long statement stays above the graph, and night mode keeps the cursor readable."""
    item = None
    for chapter in chapters:
        item = chapter.item_by_id("def_7_2_hamilton")
        if item is not None:
            break
    if item is None:
        raise AssertionError("def_7_2_hamilton is missing")
    player = lesson_player(root)
    player.play(item)
    root.update()
    player.pause()
    box = player.statement
    canvas_h = root.canvas.winfo_height()
    if canvas_h < 200:
        raise AssertionError(f"canvas is {canvas_h}px")
    if box.winfo_height() > canvas_h - 180:
        raise AssertionError(f"statement is {box.winfo_height()}px on a {canvas_h}px canvas")
    root._toggle_night()
    root.update()
    paper = root._palette()["paper"].lower()
    if str(box.cget("bg")).lower() != paper:
        raise AssertionError(f"night statement background is {box.cget('bg')}")
    if box.tag_cget("read", "foreground").lower() not in {"#111111", "#111"}:
        raise AssertionError("night mode lightened the type on the yellow cursor")
    root._toggle_night()
    root.update()
    player.exit_lesson()
    root.update()
    print("OK reading room")


def check_lesson_keys(root):
    """Space pauses, and the arrow keys move between slides."""
    learn = root.open_learn_mode()
    root.update()
    learn.update()
    player = lesson_player(learn)
    player.play(learn.chapters[0].items[0])
    learn.update()
    if player.state != "playing":
        raise AssertionError(f"lesson keys started in {player.state}")
    learn.event_generate("<space>")
    learn.update()
    if player.state != "paused":
        raise AssertionError(f"space left the lesson {player.state}")
    before = player.slide_index
    learn.event_generate("<Right>")
    learn.update()
    if player.slide_index != before + 1:
        raise AssertionError(f"right arrow stayed on slide {player.slide_index}")
    learn.event_generate("<Left>")
    learn.update()
    if player.slide_index != before:
        raise AssertionError(f"left arrow landed on slide {player.slide_index}")
    player.exit_lesson()
    learn.update()
    print("OK lesson keys")


def check_progressive_reveal(root):
    """Colors wait for the cursor, accumulate, and leave when the cursor does."""
    statement = "The path P meets vertex u here. The edge uv is drawn next."
    first = statement.find(".") + 1
    path_at = statement.find("path P")
    vertex_at = statement.find("vertex u")
    edge_at = statement.find("edge uv")
    payload = {
        "number": 1,
        "title": "Reveal",
        "items": [{
            "id": "reveal_pace",
            "type": "definition",
            "name": "Reveal pace",
            "statement_text": statement,
            "proof_text": None,
            "animation_script": {"steps": [
                {
                    "index": 0,
                    "duration_ms": 300,
                    "canvas_actions": [
                        {"op": "add_vertex", "ref": "u", "x": -40, "y": 0, "label": "u"},
                        {"op": "add_vertex", "ref": "v", "x": 40, "y": 0, "label": "v"},
                        {"op": "add_edge", "ref": "uv", "u": "u", "v": "v"},
                    ],
                    "spans": [
                        {
                            "source": "statement", "start": 0, "end": first,
                            "role": "context", "group": "yellow",
                            "vertices": ["u", "v"], "edges": ["uv"],
                        },
                        {
                            "source": "statement", "start": path_at, "end": path_at + len("path P"),
                            "role": "focus", "group": "yellow",
                            "vertices": ["u", "v"], "edges": ["uv"],
                        },
                        {
                            "source": "statement", "start": vertex_at, "end": vertex_at + len("vertex u"),
                            "role": "focus", "group": "yellow",
                            "vertices": ["u"], "edges": [],
                        },
                    ],
                },
                {
                    "index": 1,
                    "duration_ms": 300,
                    "canvas_actions": [],
                    "spans": [
                        {
                            "source": "statement", "start": first, "end": len(statement),
                            "role": "context", "group": "yellow",
                            "vertices": [], "edges": ["uv"],
                        },
                        {
                            "source": "statement", "start": edge_at, "end": edge_at + len("edge uv"),
                            "role": "focus", "group": "yellow",
                            "vertices": ["u", "v"], "edges": ["uv"],
                        },
                    ],
                },
            ]},
        }],
    }
    item = chapter_from_dict(payload).items[0]
    player = lesson_player(root)
    player.play(item)
    player.pause()
    root.update()
    editor = player.editor
    if player.state != "paused":
        raise AssertionError(f"reveal test did not pause, state {player.state}")
    if editor.paint_verts or editor.paint_edges:
        raise AssertionError("colors were showing before the step was read")
    player._apply_until(0)
    if editor.paint_verts or editor.paint_edges:
        raise AssertionError("colors were showing at the first moment of the step")
    reads = [event for event in player._slides[0].events if event[1] == "read"]
    if statement[reads[1][2] - 4:reads[1][2]] != "path":
        raise AssertionError(f"second word is not path: {statement[:reads[1][2]]!r}")
    if statement[reads[4][2] - 6:reads[4][2]] != "vertex":
        raise AssertionError(f"fifth word is not vertex: {statement[:reads[4][2]]!r}")
    player._apply_until(reads[0][0])
    if _paint_map(player):
        raise AssertionError(f"the word before the path colored the graph: {_paint_map(player)}")
    player._apply_until(reads[1][0])
    edge = COLORS["edge"].lower()
    blue = COLORS["vertex"].lower()
    if _paint_map(player) != {("edge", "uv"): edge}:
        raise AssertionError(f"path phrase colored {_paint_map(player)}")
    held = (list(editor.paint_verts), list(editor.paint_edges), player._read_pos)
    root.update()
    if (list(editor.paint_verts), list(editor.paint_edges), player._read_pos) != held:
        raise AssertionError("pause did not hold the colors")
    zoom, pan_x, pan_y = editor.zoom, editor.pan_x, editor.pan_y
    editor.zoom = min(zoom * 1.4, 2.5)
    editor.pan_x = pan_x + 30
    editor.pan_y = pan_y - 16
    editor.redraw()
    if (list(editor.paint_verts), list(editor.paint_edges)) != held[:2]:
        raise AssertionError("zoom changed the colors")
    editor.zoom, editor.pan_x, editor.pan_y = zoom, pan_x, pan_y
    editor.redraw()
    player._apply_until(reads[4][0])
    both = _paint_map(player)
    if both != {("edge", "uv"): edge, ("vertex", "u"): blue}:
        raise AssertionError(f"vertex phrase did not accumulate: {both}")
    if ("vertex", "v") in both:
        raise AssertionError("the other end of the path was colored")
    player._read_pos = reads[1][2]
    player._apply_reached(player._current_step())
    if _paint_map(player) != {("edge", "uv"): edge}:
        raise AssertionError(f"rewinding the cursor left { _paint_map(player)}")
    player.rewind_to_start()
    root.update()
    if editor.paint_verts or editor.paint_edges:
        raise AssertionError("rewind left colors on the graph")
    player._apply_until(10**9)
    if player.state != "settled":
        raise AssertionError(f"first step ended in {player.state}")
    if _paint_map(player).get(("vertex", "u")) != blue or _paint_map(player).get(("edge", "uv")) != edge:
        raise AssertionError(f"settled step lost a color: {_paint_map(player)}")
    editor._toggle_night()
    root.update()
    read_box = player.statement
    if str(read_box.cget("bg")).lower() != editor._palette()["paper"].lower():
        raise AssertionError(f"night paper is {read_box.cget('bg')}")
    if read_box.tag_cget("read", "background").lower() != READ_YELLOW.lower():
        raise AssertionError("night mode changed the yellow cursor")
    if read_box.tag_cget("read", "foreground").lower() not in {"#111111", "#111"}:
        raise AssertionError("type on the yellow cursor is not dark")
    if read_box.tag_cget("obj_edge", "foreground").lower() not in {"#ffffff", "white"}:
        raise AssertionError("the edge chip lost its white type")
    editor._toggle_night()
    root.update()
    player.next_slide()
    player.pause()
    root.update()
    if editor.paint_verts or editor.paint_edges:
        raise AssertionError("the next step started with the previous colors")
    player.exit_lesson()
    root.update()
    if editor.paint_verts or editor.paint_edges:
        raise AssertionError("exit left lesson colors on the board")
    print("OK progressive reveal")


def check_span_engine(root):
    """A hand-built item: sentence, focus, a later sentence that clears, then a proof frame."""
    statement = "A path P joins u to v. The edge uv is the whole path."
    first = statement.find(".") + 1
    second = statement.find("The edge")
    proof_body = "P uses the edge uv."
    path_at = statement.find("path P")
    edge_words = statement.find("edge uv")
    edge_at = proof_body.find("edge uv")
    payload = {
        "number": 1,
        "title": "Span engine",
        "items": [{
            "id": "span_engine",
            "type": "definition",
            "name": "Span engine",
            "statement_text": statement,
            "proof_text": "Proof. " + proof_body,
            "animation_script": {"steps": [
                {
                    "index": 0,
                    "duration_ms": 300,
                    "canvas_actions": [
                        {"op": "add_vertex", "ref": "u", "x": -40, "y": 0, "label": "u"},
                        {"op": "add_vertex", "ref": "v", "x": 40, "y": 0, "label": "v"},
                        {"op": "add_edge", "ref": "uv", "u": "u", "v": "v"},
                    ],
                    "spans": [
                        {
                            "source": "statement", "start": 0, "end": first,
                            "role": "context", "group": "yellow",
                            "vertices": ["u", "v"], "edges": ["uv"],
                        },
                        {
                            "source": "statement", "start": path_at, "end": path_at + len("path P"),
                            "role": "focus", "group": "yellow",
                            "vertices": ["u", "v"], "edges": ["uv"],
                        },
                    ],
                },
                {
                    "index": 1,
                    "duration_ms": 300,
                    "canvas_actions": [],
                    "spans": [
                        {
                            "source": "statement", "start": second, "end": len(statement),
                            "role": "context", "group": "yellow",
                            "vertices": [], "edges": ["uv"],
                        },
                        {
                            "source": "statement", "start": edge_words, "end": edge_words + len("edge uv"),
                            "role": "focus", "group": "yellow",
                            "vertices": [], "edges": ["uv"],
                        },
                    ],
                },
                {
                    "index": 2,
                    "duration_ms": 300,
                    "picture": 0,
                    "canvas_actions": [],
                    "spans": [
                        {
                            "source": "proof", "start": 0, "end": len(proof_body),
                            "role": "context", "group": "yellow",
                            "vertices": ["u", "v"], "edges": ["uv"],
                        },
                        {
                            "source": "proof", "start": edge_at, "end": edge_at + len("edge uv"),
                            "role": "focus", "group": "yellow",
                            "vertices": [], "edges": ["uv"],
                        },
                    ],
                },
            ]},
        }],
    }
    item = chapter_from_dict(payload).items[0]
    player = lesson_player(root)
    _play_item(player, root, item)
    if player.state != "complete":
        raise AssertionError(f"span engine ended in {player.state}")
    player.exit_lesson()
    root.update()


def check_lessons(root):
    learn = root.open_learn_mode()
    root.update()
    learn.update()
    if len(getattr(learn, "chapters", ())) != 7:
        raise AssertionError(f"Learn Mode loaded {len(getattr(learn, 'chapters', ()))} chapters")
    player = lesson_player(learn)
    totals = []
    for chapter in learn.chapters:
        from editor.learn.expand import open_expand_chapter
        popup = open_expand_chapter(learn, chapter)
        learn.update()
        popup.update()
        if not chapter.items:
            popup.close()
            continue
        first = chapter.items[0]
        if not popup.show_item(first.id):
            raise AssertionError(f"could not scroll to {first.id}")
        if not popup._proof_open.get(first.id):
            raise AssertionError(f"show_item did not open the proof for {first.id}")
        popup._toggle_proof(first)
        files = tuple(popup._pdf._files)
        expected = notes_for_chapter(chapter.number)
        if files != expected:
            raise AssertionError(f"chapter {chapter.number} notes list {files} != {expected}")
        popup.close()
        learn.update()
        kept_notes = False
        for index, item in enumerate(chapter.items):
            _seed_user_vertex(learn)
            user_ids = {vertex["id"] for vertex in learn.vertices}
            slides = _play_item(player, learn, item)
            if player.state != "complete":
                raise AssertionError(f"{item.id} ended in {player.state}")
            highlights = player.highlighted_text()
            rest = item.animation_script.steps[player._slides[player.slide_index].steps[0]]
            resting_focus = [span for span in rest.spans if span.role == "focus"]
            if resting_focus and not any(highlights):
                raise AssertionError(f"{item.id} finished with no highlight")
            if index == 0:
                player.exit_with_notes()
                learn.update()
                ids = {vertex["id"] for vertex in learn.vertices}
                if not user_ids <= ids:
                    raise AssertionError(f"{item.id} Exit With Notes dropped the user's vertex")
                drew = any(action.op == "add_vertex" for step in item.animation_script.steps for action in step.canvas_actions)
                if drew and ids == user_ids and not learn.texts:
                    raise AssertionError(f"{item.id} Exit With Notes kept nothing from the lesson")
                kept_notes = True
                if player.state != "idle":
                    raise AssertionError(f"{item.id} stayed busy after Exit With Notes")
            player.exit_lesson() if player.state != "idle" else None
            _seed_user_vertex(learn)
            player.play(item)
            learn.update()
            _drain(player, learn, item.id)
            player.exit_lesson()
            learn.update()
            ids = {vertex["id"] for vertex in learn.vertices}
            if ids != user_ids:
                raise AssertionError(f"{item.id} Exit restored {ids}, expected {user_ids}")
            if learn.paint_verts or learn.paint_edges:
                raise AssertionError(f"{item.id} left lesson highlights on the board")
            if player.proof_box is not None:
                raise AssertionError(f"{item.id} left the proof box up")
            if player.state != "idle":
                raise AssertionError(f"{item.id} stayed busy after Exit")
            totals.append((chapter.number, item.id, slides))
        if not kept_notes:
            raise AssertionError(f"chapter {chapter.number} did not keep a lesson")
        print(f"chapter {chapter.number}: {len(chapter.items)} items", flush=True)
    learn.destroy()
    root.update()
    return totals


def check_constraints(chapters):
    """Equation slides stay whole, formula runs are one beat, and colors do not get broader."""
    if outranks("edge", "cut", "edge") or outranks("edge", "component", "edge"):
        raise AssertionError("a later edge phrase repainted a more specific object")
    if not outranks("cut", "edge", "edge") or not outranks("cut", "tree", "edge"):
        raise AssertionError("specificity did not upgrade a broader color")
    if outranks("edge", "vertex", "vertex") or outranks("tree", "vertex", "vertex"):
        raise AssertionError("a later phrase repainted a vertex")
    if not outranks("component", "tree", "edge"):
        raise AssertionError("a component did not outrank a tree")
    by_id = {item.id: item for chapter in chapters for item in chapter.items}
    identity = by_id["prop_5_3_minus_edge"]
    if len(identity.animation_script.steps) != 1:
        raise AssertionError("the chromatic-polynomial identity was split")
    statement = identity.statement_text
    context = next(span for span in identity.animation_script.steps[0].spans if span.role == "context")
    shown = statement[context.start:context.end]
    if shown != statement or not 32 < len(shown.split()) <= 50:
        raise AssertionError(f"prop_5_3_minus_edge is {len(shown.split())} words, not the whole identity")
    if "," not in shown or "k_(n)" not in shown:
        raise AssertionError("the identity lost the clause that introduces the formula")
    whitney = by_id["thm_5_3_whitney"]
    bodies = []
    for step in whitney.animation_script.steps:
        ctx = next(span for span in step.spans if span.role == "context")
        source = whitney.statement_text if ctx.source == "statement" else proof_body(whitney.proof_text)
        bodies.append(source[ctx.start:ctx.end])
    if not any("k^(n − i), where every" in text for text in bodies):
        raise AssertionError("Whitney's identity is still split at the comma")
    if any(text.rstrip().endswith("k^(n − i),") for text in bodies):
        raise AssertionError("Whitney's identity still ends on the formula's comma")
    tokens = list(re.finditer(r"\S+", statement))
    beats = _word_ends(statement, 0, len(statement))
    if len(beats) >= len(tokens):
        raise AssertionError("the formula was still read one symbol at a time")
    if beats[-1] != tokens[-1].end():
        raise AssertionError("the last beat does not land on the last token")
    # A run of symbols is one beat. The words around it stay separate.
    sample = "For n ≥ 2 and any edge e of Kn, χ(G) = k."
    ends = _word_ends(sample, 0, len(sample))
    pieces = []
    cursor = 0
    for end in ends:
        pieces.append(sample[cursor:end].strip())
        cursor = end
    if pieces[0] != "For" or pieces[1] != "n ≥ 2" or "χ(G) = k." not in pieces[-1]:
        raise AssertionError(f"formula beats {pieces}")
    if any(not _ordinary_word(word) for word in ("For", "and", "edge", "a", "I")):
        raise AssertionError("an ordinary word was treated as a formula")
    slides = _slides_for(identity)
    reads = [event for event in slides[0].events if event[1] == "read"]
    gaps = [right[0] - left[0] for left, right in zip(reads, reads[1:])]
    if reads[0][0] != MS_PER_WORD or any(gap != MS_PER_WORD for gap in gaps):
        raise AssertionError("fast-forward would not share the formula's beat")
    print("OK constraints", f"beats {len(beats)}/{len(tokens)}")


def main():
    check_camera()
    notes = check_notes()
    chapters = check_model_rejects_a_bad_beat()
    check_constraints(chapters)
    check_phrase_classes(chapters)
    sections = check_placement(chapters)
    root = GraphEditor()
    root.report_callback_exception = _record_callback_error
    root.update()
    try:
        check_complete_handlers(root)
        check_progressive_reveal(root)
        check_reading_room(root, chapters)
        check_lesson_keys(root)
        check_span_engine(root)
        check_missing_pymupdf(root)
        opened = check_section_windows(root)
        played = check_lessons(root)
        if CALLBACK_ERRORS:
            raise AssertionError(f"Tk callback errors: {CALLBACK_ERRORS[:3]}")
    finally:
        try:
            root.destroy()
        except Exception:
            pass
    items = sum(len(chapter.items) for chapter in chapters)
    print(
        f"OK chapters={len(chapters)} items={items} sections={len(sections)} "
        f"opened={opened} played={len(played)} notes={notes}"
    )


if __name__ == "__main__":
    try:
        main()
    except Exception:
        traceback.print_exc()
        sys.exit(1)
