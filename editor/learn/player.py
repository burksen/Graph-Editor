"""Lesson player.

Edit this file for: playing an animation script on the Learn Mode board,
the statement box and its highlights, and putting the user's drawing back
when the lesson ends.

The playback buttons live in transport.py. They call this player.
During a lesson the board is locked. Physics does not run.
The statement box shows the whole item, titled by its kind, and stays at the
start of that text. The lesson is a row of slides. An arrow opens the next
or previous slide. Play, rewind, and fast-forward stay inside the open slide.
A reading mark moves through ordinary words one at a time, and through a
run of formula symbols as a single beat. A phrase that names
a graph object has no object color until the mark enters it. Then the
phrase and that object take the same color, and the color stays for the
rest of the step. The graph changes when the mark reaches the words that
describe the picture, and the slide then waits.
The statement slides come first. The arrow after the last of them pans down
to the proof. remove_edge, remove_vertex, and clear_board change the picture.
Proof beats are read from the chapter file, not from this module.
"""

from __future__ import annotations

import re
import time
import tkinter as tk
import tkinter.font as tkfont
from copy import deepcopy

from ..widgets import GRID, VERTEX_R
from .mention import COLORS, MENTION_INK, color_category, cursor_reached, mention_for, outranks
from .model import COLOR_GROUPS, LearnableItem, proof_body, shade


HIGHLIGHT = "#ffe14a"
READ_MARK = "#f4e7b2"
# Learn mode only. Yellow is the read-along cursor. Object colors live in
# mention.py: the same hex is the phrase chip and the graph stroke.
READ_YELLOW = "#ffe14a"
EDGE_GOLD = "#e6c200"
PAN_MS = 1800
PROOF_BEAT_MS = 1900
BLANK_GAP = 220
# A careful technical pace, about 125 words a minute, then a still moment.
MS_PER_WORD = 480
TELEGRAPH_MS = 520
DWELL_MS = 2300
STEP_FLOOR_MS = 1200
LEAD_WORDS = 16
# Pixels kept between a vertex disk and a proof caption tucked above the bar.
CAPTION_GAP = 6

TYPE_TITLES = {
    "definition": "Definition",
    "theorem": "Theorem",
    "proposition": "Proposition",
    "corollary": "Corollary",
    "lemma": "Lemma",
}

class Slide:
    """One claim the viewer can sit with."""

    def __init__(self, kind, title, steps, snap_step, read_text, read_start, read_end, anchors, events):
        self.kind = kind
        self.title = title
        self.steps = steps
        self.snap_step = snap_step
        self.read_text = read_text
        self.read_start = read_start
        self.read_end = read_end
        self.anchors = anchors
        self.events = events

    @property
    def anchor_start(self):
        if not self.anchors:
            return self.read_start
        return min(start for start, _end in self.anchors)

    @property
    def anchor_end(self):
        if not self.anchors:
            return self.read_start
        return max(end for _start, end in self.anchors)


def _short_title(text):
    words = " ".join((text or "").replace("\n", " ").split())
    if len(words) <= 46:
        return words or "Picture"
    cut = words[:46].rsplit(" ", 1)[0]
    return (cut or words[:46]).rstrip(".,;") + "…"


_MATH_CHAR = re.compile(r"\d|[^\w\s'’\-]")
_VOWEL = re.compile(r"[AEIOUYaeiouy]")


def _ordinary_word(token):
    """A prose word. A symbol, a numeral, or a lone variable is a formula token."""
    core = token.strip(".,;:!?\"“”‘’()[]{}")
    if not core or _MATH_CHAR.search(core):
        return False
    letters = re.sub(r"[^A-Za-z]", "", core)
    if len(letters) <= 1:
        return letters.lower() == "a" or letters == "I"
    if re.fullmatch(r"K[a-z]?", core):
        return False
    return _VOWEL.search(letters) is not None


def _word_ends(text, start, end):
    """End offset of each beat inside text[start:end].

    An ordinary word is one beat, at the usual pace. A contiguous run of
    formula tokens is one beat, so a formula already on the slide is not
    read symbol by symbol. Fast-forward uses the same beats.
    """
    if end <= start:
        return []
    tokens = list(re.finditer(r"\S+", text[start:end]))
    beats = []
    index = 0
    while index < len(tokens):
        if _ordinary_word(tokens[index].group()):
            beats.append(start + tokens[index].end())
            index += 1
            continue
        index += 1
        while index < len(tokens) and not _ordinary_word(tokens[index].group()):
            index += 1
        beats.append(start + tokens[index - 1].end())
    return beats


def _lead_start(text, anchor, max_words=LEAD_WORDS):
    """Where the reading mark begins: a short run of words before the phrase."""
    if anchor <= 0:
        return 0
    words = list(re.finditer(r"\S+", text[:anchor]))
    if len(words) <= max_words:
        start = 0
    else:
        start = words[-max_words].start()
    window = text[start:anchor]
    dot = max(window.rfind(". "), window.rfind("? "), window.rfind("! "))
    if dot >= 0:
        start = start + dot + 2
    return start


def _timeline(kind, read_text, read_start, read_end, anchors, step_holds):
    """Script times for one slide. The picture waits until the anchor words."""
    anchor_start = min((start for start, _end in anchors), default=read_start)
    anchor_end = max((end for _start, end in anchors), default=read_start)
    if anchor_start < read_start:
        anchor_start = read_start
    events = []
    moment = 0
    for end in _word_ends(read_text, read_start, anchor_start):
        moment += MS_PER_WORD
        events.append((moment, "read", end))
    moment += TELEGRAPH_MS
    events.append((moment, "reveal", None))
    if step_holds:
        for _index, hold in step_holds:
            events.append((moment, "step", _index))
            moment += hold
    else:
        moment += 700
    for end in _word_ends(read_text, anchor_end, read_end):
        moment += MS_PER_WORD
        events.append((moment, "read", end))
    moment += DWELL_MS
    events.append((moment, "settle", None))
    return tuple(events)


def _statement_groups(item):
    """Group drawing steps into claims. A caption or a new picture starts one."""
    groups = []
    current = []
    for step in item.animation_script.steps:
        ops = [action.op for action in step.canvas_actions]
        has_note = any(action.op == "show_textbox" and action.get("text") for action in step.canvas_actions)
        if current and (has_note or "clear_board" in ops):
            groups.append(tuple(current))
            current = []
        current.append(step.index)
    if current:
        groups.append(tuple(current))
    return groups


def _group_title(item, indexes):
    steps = item.animation_script.steps
    for index in indexes:
        for action in steps[index].canvas_actions:
            if action.op == "show_textbox" and action.get("text"):
                return _short_title(action.get("text"))
    for index in indexes:
        for start, end in steps[index].highlight_ranges:
            phrase = item.statement_text[start:end].strip()
            if phrase:
                return _short_title(phrase)
    return "Picture"


def _slides_for(item):
    """Statement claims first, then one slide for each sentence of the proof."""
    steps = item.animation_script.steps
    if steps and all(step.spans for step in steps):
        return _slides_for_spans(item)
    statement = item.statement_text or ""
    slides = []
    for indexes in _statement_groups(item):
        ranges = []
        holds = []
        for index in indexes:
            ranges.extend(tuple(pair) for pair in steps[index].highlight_ranges)
            holds.append((index, max(STEP_FLOOR_MS, int(steps[index].duration_ms))))
        anchors = tuple(ranges)
        anchor_start = min((start for start, _end in anchors), default=0)
        anchor_end = max((end for _start, end in anchors), default=0)
        read_start = _lead_start(statement, anchor_start) if anchors else 0
        read_end = anchor_end if anchors else 0
        slides.append(Slide(
            "statement", _group_title(item, indexes), tuple(indexes), None,
            statement, read_start, read_end, anchors,
            _timeline("statement", statement, read_start, read_end, anchors, holds),
        ))
    body = _proof_body(item.proof_text or "")
    beats = _beats_for(item)
    cursor = 0
    for beat_index, (phrase, snap_step) in enumerate(beats):
        at = body.find(phrase, cursor)
        if at < 0:
            at = body.find(phrase)
        if at < 0:
            continue
        anchor = ((at, at + len(phrase)),)
        read_start = cursor if at >= cursor else at
        read_end = len(body) if beat_index == len(beats) - 1 else at + len(phrase)
        slides.append(Slide(
            "proof", _short_title(phrase), (), snap_step,
            body, read_start, read_end, anchor,
            _timeline("proof", body, read_start, read_end, anchor, ()),
        ))
        cursor = at + len(phrase)
    return tuple(slides)


def _read_timeline(text, read_start, read_end, step_index):
    """Walk the current step one word at a time, at one steady pace."""
    events = [(0, "reveal", None), (0, "step", step_index)]
    moment = 0
    for end in _word_ends(text, read_start, read_end):
        moment += MS_PER_WORD
        events.append((moment, "read", end))
    if moment == 0:
        moment = STEP_FLOOR_MS
    moment += DWELL_MS
    events.append((moment, "settle", None))
    return tuple(events)


def _slides_for_spans(item):
    """One slide per step. The sentence and the graph marks come from its spans."""
    statement = item.statement_text or ""
    body = _proof_body(item.proof_text or "")
    slides = []
    for step in item.animation_script.steps:
        contexts = [span for span in step.spans if span.role == "context"]
        sentence = max(contexts, key=lambda span: (span.end - span.start, -span.start))
        text = statement if sentence.source == "statement" else body
        read_start, read_end = sentence.start, sentence.end
        anchors = ((read_start, read_end),)
        slides.append(Slide(
            sentence.source, _short_title(text[read_start:read_end]), (step.index,), step.picture,
            text, read_start, read_end, anchors,
            _read_timeline(text, read_start, read_end, step.index),
        ))
    return tuple(slides)


def _span_tag(group, role):
    return f"sp_{group}_{role[0]}"


def lesson_player(editor):
    """The one player for this editor window."""
    player = getattr(editor, "_lesson_player", None)
    if player is None:
        player = LessonPlayer(editor)
        editor._lesson_player = player
    return player


class LessonPlayer:
    """Plays one learnable item on an editor window.

    speed 1 holds each step for its duration_ms. speed 2 holds it for half
    that long. Listeners are called as listener(player, event). The event
    that matters for the next chunk is "complete".
    """

    def __init__(self, editor):
        self.editor = editor
        self.listeners = []
        self.speed = 1.0
        self.state = "idle"
        self.item = None
        self.user_board = None
        self.refs = {}
        self.step_index = -1
        self.highlight_ranges = ()
        self.statement = None
        self.phase = "statement"
        self._prefix_len = 0
        self._snapshots = []
        self._beats = ()
        self.proof_index = -1
        self.proof_box = None
        self._proof_display = ""
        self._proof_body = ""
        self.proof_wx = None
        self.proof_wy = None
        self._proof_shift = 0.0
        self._proof_scale = 1.0
        self._proof_dx = 0.0
        self._proof_band = None
        self._lane_text_full = False
        self._active_dy = 0.0
        self._picture_dy = {}
        self._proof_w_world = 0.0
        self._proof_h_world = 0.0
        self._lower_vids = set()
        self._lower_eids = set()
        self._lower_tids = set()
        self._statement_anchored = False
        self._statement_wx = None
        self._statement_wy = None
        self._pan_from_y = 0.0
        self._pan_to_y = 0.0
        self._pan_left_ms = 0
        self._pan_span_ms = 1
        self._pan_t0 = None
        self._pan_dest_index = None
        self._slides = ()
        self.slide_index = -1
        self._span_mode = False
        self._span_paint = ()
        self._mention_slices = ()
        self._seen_end = False
        self._elapsed_ms = 0
        self._applied = 0
        self._clock_t0 = None
        self._revealed = False
        self._read_pos = 0
        self._job = None
        self._hold_ms = 0
        self._remaining_ms = 0
        self._scheduled_at = None
        editor._paint_lesson = self._paint_statement

    def add_listener(self, callback):
        self.listeners.append(callback)

    def play(self, item: LearnableItem):
        """Hide the user's board if needed, then play this item from the start."""
        self._cancel_job()
        self._destroy_proof()
        if self.user_board is None:
            self._capture_user_board()
        self._restore_lesson_view()
        self._quiet_physics()
        self._hide_board()
        self._lower_vids = set()
        self._lower_eids = set()
        self._lower_tids = set()
        self._statement_anchored = False
        self.editor._lesson_lock = True
        self.editor._lesson_complete = False
        self.item = item
        self.refs = {}
        self.step_index = -1
        self.proof_index = -1
        self.highlight_ranges = ()
        self.phase = "statement"
        self._snapshots = []
        self._beats = _beats_for(item)
        self._span_mode = bool(item.animation_script.steps) and all(
            step.spans for step in item.animation_script.steps
        )
        self._span_paint = ()
        self._mention_slices = ()
        self._slides = _slides_for(item)
        self.slide_index = -1
        self._seen_end = False
        self._pan_dest_index = None
        self.speed = 1.0
        self._ensure_statement(item)
        self._picture_dy = self._statement_shifts(item)
        self._active_dy = 0.0
        self._set_highlights(())
        self._show_statement_box()
        try:
            self.editor.lift()
        except tk.TclError:
            pass
        if not self._slides:
            self.editor.redraw()
            self._finish()
            return
        self._open_slide(0, autoplay=True)

    def pause(self):
        if self.state != "playing":
            return
        if self.phase == "panning":
            self._freeze_pan()
        else:
            self._freeze_clock()
        self._cancel_job()
        self.state = "paused"
        if self.item is not None:
            self.editor.status.config(text=f"Paused: {self.item.name}")
        self._emit("pause")

    def resume(self):
        if self.state != "paused" or self.item is None:
            return
        self.state = "playing"
        self.editor.status.config(text=self._status_line())
        self._emit("play")
        if self.phase == "panning":
            self._start_pan_clock()
            return
        self._start_chunk_clock()

    def replay_slide(self):
        """Play the open slide again from its first moment."""
        if self.item is None or self.slide_index < 0:
            return
        self._cancel_job()
        self._open_slide(self.slide_index, autoplay=True)

    def next_slide(self):
        """Open the next slide. Playback never does this on its own."""
        if self.item is None or not self._slides:
            return
        if self.phase == "panning" and self._pan_dest_index is not None:
            dest = self._pan_dest_index
            self._cancel_job()
            self.speed = 1.0
            self.editor.pan_y = self._pan_to_y
            self._hide_statement_box()
            self._open_slide(dest, autoplay=True)
            return
        if self.slide_index < 0 or self.slide_index + 1 >= len(self._slides):
            return
        dest = self.slide_index + 1
        self._cancel_job()
        self.speed = 1.0
        leaving_statement = (
            not self._span_mode
            and self._slides[self.slide_index].kind == "statement"
            and self._slides[dest].kind == "proof"
        )
        if leaving_statement:
            self._begin_pan_into_proof(dest)
            return
        self._open_slide(dest, autoplay=True)

    def previous_slide(self):
        """Show the previous slide already finished."""
        if self.item is None:
            return
        if self.phase == "panning":
            self._cancel_job()
            self.speed = 1.0
            self._open_slide(max(self.slide_index, 0), autoplay=False)
            return
        if self.slide_index <= 0:
            return
        self._cancel_job()
        self.speed = 1.0
        self._open_slide(self.slide_index - 1, autoplay=False)

    def slide_count(self):
        return len(self._slides)

    def slide_title(self):
        if self.phase == "panning":
            return "Proof"
        if self.slide_index < 0 or self.slide_index >= len(self._slides):
            return ""
        return self._slides[self.slide_index].title

    def slide_position(self):
        if self.phase == "panning" and self._pan_dest_index is not None:
            return self._pan_dest_index
        return self.slide_index

    def set_speed(self, factor):
        """Speed up or slow down the open slide. The next slide starts slow again."""
        factor = float(factor)
        if factor <= 0:
            raise ValueError("speed must be positive")
        if self.state == "playing" and self.phase == "panning":
            self._freeze_pan()
            self.speed = factor
            self._start_pan_clock()
            return
        if self.state == "playing":
            self._freeze_clock()
            self.speed = factor
            self._start_chunk_clock()
            return
        self.speed = factor

    def rewind_to_start(self):
        """Return to 1× and the first moment of the open slide."""
        if self.item is None or self.slide_index < 0:
            return
        was_playing = self.state == "playing"
        self._cancel_job()
        self.speed = 1.0
        if self.phase == "panning":
            self._open_slide(self.slide_index, autoplay=False)
            self._emit("rewind")
            return
        self._open_slide(self.slide_index, autoplay=was_playing, rewind_pause=not was_playing)
        self._emit("rewind")

    def _rewind_statement(self, was_playing):
        """Back to the first frame of the statement animation."""
        self._destroy_proof()
        self._drop_lower()
        self._restore_lesson_view()
        self._hide_board()
        self.refs = {}
        self.step_index = -1
        self.proof_index = -1
        self.phase = "statement"
        self._snapshots = []
        self._lower_vids = set()
        self._lower_eids = set()
        self._lower_tids = set()
        self._statement_anchored = False
        self._remaining_ms = 0
        self.highlight_ranges = ()
        self._ensure_statement(self.item)
        self._set_highlights(())
        self._show_statement_box()
        self.editor.redraw()
        if was_playing:
            self.state = "playing"
            self.editor.status.config(text=f"Playing: {self.item.name}")
            self._emit("rewind")
            if not self.item.animation_script.steps:
                self._finish()
                return
            self._show_step(0)
            return
        self.state = "paused"
        self.editor.status.config(text=f"Paused: {self.item.name}")
        self._emit("rewind")

    def stop(self):
        """Stop the clock. The picture stays where it is."""
        if self.state not in ("playing", "paused"):
            return
        self._cancel_job()
        self.state = "stopped"
        if self.item is not None:
            self.editor.status.config(text=f"Stopped: {self.item.name}")
        self._emit("stop")

    def exit_lesson(self):
        """Drop the lesson picture and put the user's board back."""
        if self.state == "idle" and self.user_board is None:
            return
        self._cancel_job()
        self._restore_user_board()
        self._close_session(keep_statement=False)
        self.editor.redraw()
        self._emit("exit")

    def exit_with_notes(self):
        """Put the user's board back and set the lesson picture beside it.

        The statement box stays. The lesson drawing is shifted to the right
        of the user's drawing so the two do not overlap.
        """
        if self.state == "idle" and self.user_board is None:
            return
        self._pin_statement_start()
        picture = self._lesson_picture()
        self._cancel_job()
        restored = self._restore_user_board()
        if restored:
            self._lay_picture_beside(picture)
        self._close_session(keep_statement=True)
        self.editor.redraw()
        self._emit("exit")

    def highlighted_text(self) -> tuple[str, ...]:
        text = ""
        if self.phase == "proof" and self._proof_body:
            text = self._proof_body
        elif self.item is not None:
            text = self.item.statement_text
        elif self.statement is not None:
            try:
                text = self.statement.get("1.0", "end-1c")
            except tk.TclError:
                text = ""
        return tuple(text[start:end] for start, end in self.highlight_ranges)

    def _show_step(self, index: int):
        step = self.item.animation_script.steps[index]
        self.step_index = index
        self._run_actions(step)
        # The phrase and the picture change together, including after rewind.
        self._set_highlights(step.highlight_ranges)
        if self.phase == "statement":
            self._snapshots.append(_capture_snap(self.editor))
        self.editor.redraw()
        self._emit("step")
        self._schedule_hold(step.duration_ms)

    def _finish(self):
        self._cancel_job()
        self.state = "complete"
        self.editor._lesson_complete = True
        if self.item is not None:
            self.editor.status.config(text=f"Lesson complete: {self.item.name}")
        self._emit("complete")

    def _emit(self, event: str):
        for callback in list(self.listeners):
            callback(self, event)

    def _capture_user_board(self):
        editor = self.editor
        self.user_board = {
            "graph": editor.snapshot(),
            "paint_verts": deepcopy(editor.paint_verts),
            "paint_edges": deepcopy(editor.paint_edges),
            "yellow_v": set(editor.yellow_v),
            "selected_v": set(editor.selected_v),
            "selected_e": set(editor.selected_e),
            "selected_t": set(editor.selected_t),
            "selected_d": set(editor.selected_d),
            "physics_on": editor.physics_on,
            "physics_paused": editor.physics_paused,
            "physics_pinned": set(editor.physics_pinned),
            "physics_scope": set(editor.physics_scope),
            "physics_vel": deepcopy(editor.physics_vel),
            "tool": editor.tool,
        }

    def _quiet_physics(self):
        editor = self.editor
        editor.physics_on = False
        editor.physics_paused = False
        if editor.physics_job is not None:
            try:
                editor.after_cancel(editor.physics_job)
            except tk.TclError:
                pass
            editor.physics_job = None

    def _hide_board(self):
        editor = self.editor
        if editor.text_edit is not None:
            editor._end_text_edit(commit=False, redraw=False)
        editor.vertices = []
        editor.edges = []
        editor.texts = []
        editor.drawings = []
        editor.selected_v = set()
        editor.selected_e = set()
        editor.selected_t = set()
        editor.selected_d = set()
        editor.paint_verts = []
        editor.paint_edges = []
        editor.yellow_v = set()
        editor.pending = None
        editor.marquee = None
        editor.drag = None
        editor._stroke = None
        editor._vindex = None
        editor.physics_pinned = set()
        editor.physics_scope = set()
        editor.physics_vel = {}
        self._quiet_physics()

    def _run_actions(self, step):
        self._active_dy = self._picture_dy.get(step.index, 0.0)
        self._apply_actions(step.canvas_actions)

    def _statement_shifts(self, item):
        """Drop a picture just enough to clear the statement box.

        Captions stay where they were drawn. A picture that already sits
        below the statement is left alone.
        """
        editor = self.editor
        zoom = editor.zoom or 1
        pan = editor.pan_y
        canvas_h = editor.canvas.winfo_height() or 680
        statement_h = 48
        if self.statement is not None:
            try:
                self.statement.update_idletasks()
                statement_h = self.statement.winfo_height() or statement_h
            except tk.TclError:
                pass
        top_screen = statement_h + 8 + VERTEX_R
        bottom_screen = canvas_h - 100 - VERTEX_R
        groups = []
        current = None
        for step in item.animation_script.steps:
            ops = [action.op for action in step.canvas_actions]
            if current is None or "clear_board" in ops:
                current = []
                groups.append(current)
            current.append(step)
        shifts = {}
        for group in groups:
            ys = []
            cap_tops = []
            for step in group:
                for action in step.canvas_actions:
                    if action.op == "add_vertex":
                        ys.append(float(action.get("y", 0)))
                    elif action.op == "show_textbox" and action.get("text"):
                        cap_tops.append(float(action.get("y", -90)) + 18)
            dy = 0.0
            if ys:
                y_max = max(ys)
                y_min = min(ys)
                upper = (pan - top_screen) / zoom - y_max
                lower = (pan - bottom_screen) / zoom - y_min
                if cap_tops:
                    lower = max(lower, max(cap_tops) + 20 - y_min)
                if upper < 0:
                    dy = upper
                    if dy < lower:
                        dy = lower
                    if dy > 0:
                        dy = 0.0
            for step in group:
                shifts[step.index] = dy
        return shifts

    def _apply_actions(self, actions):
        for action in actions:
            op = action.op
            if op == "add_vertex":
                self._add_vertex(action)
            elif op == "add_edge":
                self._add_edge(action)
            elif op == "highlight_edges":
                if not self._span_mode:
                    self._highlight("edge", action.get("edges", ()), action.get("color", EDGE_GOLD))
            elif op == "highlight_vertices":
                if not self._span_mode:
                    self._highlight("vertex", action.get("vertices", ()), action.get("color", EDGE_GOLD))
            elif op == "clear_highlight":
                if not self._span_mode:
                    self._clear_highlight(action.get("target", "all"))
            elif op == "set_label":
                self._set_label(action)
            elif op == "show_textbox":
                self._show_textbox(action)
            elif op == "set_vertex_fill":
                self._set_fill(action)
            elif op == "remove_edge":
                self._remove_edge(action)
            elif op == "remove_vertex":
                self._remove_vertex(action)
            elif op == "clear_board":
                self._clear_board()

    def _add_vertex(self, action):
        editor = self.editor
        label = action.get("label")
        vertex = {
            "id": editor.next_vid,
            "x": float(action.get("x", 0)),
            "y": float(action.get("y", 0)) + self._active_dy,
            "label": label if label else None,
            "kind": "name" if label else None,
        }
        editor.next_vid += 1
        editor.vertices.append(vertex)
        editor._assign_sig(vertex, vertex.get("label") or "")
        editor._vindex = None
        self.refs[action.get("ref")] = ("vertex", vertex["id"])

    def _add_edge(self, action):
        editor = self.editor
        u = self._id(action.get("u"), "vertex")
        v = self._id(action.get("v"), "vertex")
        before = editor.next_eid
        editor._add_edge(u, v, bool(action.get("directed", False)))
        self.refs[action.get("ref")] = ("edge", before)

    def _highlight(self, kind, names, color):
        editor = self.editor
        pile = editor.paint_verts if kind == "vertex" else editor.paint_edges
        alive = editor.vertices if kind == "vertex" else editor.edges
        for name in names:
            found = self.refs.get(name)
            if found is None or found[0] != kind:
                continue
            ident = found[1]
            if not any(item["id"] == ident for item in alive):
                continue
            pile[:] = [entry for entry in pile if entry[0] != ident]
            pile.append((ident, color))

    def _remove_edge(self, action):
        editor = self.editor
        found = self.refs.get(action.get("edge"))
        if found is None or found[0] != "edge":
            return
        eid = found[1]
        editor.edges = [edge for edge in editor.edges if edge["id"] != eid]
        editor.paint_edges = [entry for entry in editor.paint_edges if entry[0] != eid]
        editor.selected_e.discard(eid)

    def _remove_vertex(self, action):
        editor = self.editor
        found = self.refs.get(action.get("vertex"))
        if found is None or found[0] != "vertex":
            return
        vid = found[1]
        gone = {edge["id"] for edge in editor.edges if edge["u"] == vid or edge["v"] == vid}
        editor.edges = [edge for edge in editor.edges if edge["id"] not in gone]
        editor.vertices = [vertex for vertex in editor.vertices if vertex["id"] != vid]
        editor.paint_verts = [entry for entry in editor.paint_verts if entry[0] != vid]
        editor.paint_edges = [entry for entry in editor.paint_edges if entry[0] not in gone]
        editor.selected_v.discard(vid)
        editor.selected_e -= gone
        editor.yellow_v.discard(vid)
        editor._vindex = None

    def _clear_board(self):
        """Drop the lesson picture. The statement box stays."""
        self._hide_board()
        self.refs = {}

    def _clear_highlight(self, target):
        editor = self.editor
        if target in ("all", "vertices"):
            editor.paint_verts = []
        if target in ("all", "edges"):
            editor.paint_edges = []

    def _set_label(self, action):
        editor = self.editor
        vertex = editor.v_by_id(self._id(action.get("vertex"), "vertex"))
        if vertex is None:
            return
        label = action.get("label") or ""
        vertex["label"] = label or None
        vertex["kind"] = "name" if label else None
        editor._assign_sig(vertex, label)

    def _set_fill(self, action):
        vertex = self.editor.v_by_id(self._id(action.get("vertex"), "vertex"))
        if vertex is not None:
            vertex["fill"] = action.get("color")

    def _show_textbox(self, action):
        editor = self.editor
        ref = action.get("ref")
        text = action.get("text") or ""
        existing = self.refs.get(ref)
        if existing is not None and existing[0] == "textbox":
            box = editor._text_by_id(existing[1])
            if box is not None:
                box["text"] = text
                if "x" in action.fields and "y" in action.fields:
                    box["x"] = float(action.get("x"))
                    box["y"] = float(action.get("y"))
                self._size_text(box, text)
                return
        x = float(action.get("x", 0))
        y = float(action.get("y", -90))
        box = {
            "id": editor.next_tid,
            "x": x,
            "y": y,
            "text": text,
            "size": 14,
            "font": "Helvetica",
            "fill": editor._palette()["fg"],
            "w": 4 * GRID,
            "h": GRID,
            "lock_w": True,
        }
        editor.next_tid += 1
        self._size_text(box, text)
        editor.texts.append(box)
        self.refs[ref] = ("textbox", box["id"])

    def _size_text(self, box, text):
        font = self.editor._font_for("Helvetica", 14)
        measured = font.measure(text) + 24
        width = min(320, max(90, measured))
        lines = max(1, -(-measured // width))
        box["w"] = width
        box["h"] = lines * (font.metrics("linespace") + 2) + 16

    def _id(self, name, kind):
        found = self.refs.get(name)
        if found is None or found[0] != kind:
            raise KeyError(name)
        return found[1]

    def _open_slide(self, index, autoplay, rewind_pause=False):
        """Show one slide. autoplay runs it once and then waits."""
        self.slide_index = index
        self._pan_dest_index = None
        self._elapsed_ms = 0
        self._applied = 0
        self._clock_t0 = None
        self._revealed = False
        slide = self._slides[index]
        self._prepare_view(slide)
        if autoplay:
            self._show_prelude()
            self.state = "playing"
            self.editor.status.config(text=self._status_line())
            self._emit("play")
            self._start_chunk_clock()
            return
        if rewind_pause:
            self._show_prelude()
            self.state = "paused"
            if self.item is not None:
                self.editor.status.config(text=f"Paused: {self.item.name}")
            self._emit("slide")
            return
        self._show_final()
        self._mark_resting()

    def _prepare_view(self, slide):
        if self._span_mode:
            self._prepare_span_view(slide)
            return
        if slide.kind == "statement":
            self.phase = "statement"
            self._statement_anchored = False
            self._restore_lesson_view()
            self._show_statement_box()
            if self.proof_box is not None:
                self.proof_box.place_forget()
            self._drop_lower()
            return
        self.phase = "proof"
        self._ensure_snapshots()
        if self.proof_box is None:
            self._layout_proof()
        self._hide_statement_box()
        self.editor.pan_y = self._pan_to_y
        self._place_proof()

    def _show_prelude(self):
        """The picture from earlier slides, before this slide's own change."""
        if self._span_mode:
            slide = self._slides[self.slide_index]
            self._read_pos = slide.read_start
            self._pose_span(False)
            self.editor.redraw()
            return
        slide = self._slides[self.slide_index]
        self._revealed = False
        self.highlight_ranges = ()
        self._read_pos = slide.read_start
        if slide.kind == "statement":
            before = slide.steps[0] - 1 if slide.steps else -1
            self._rebuild_statement(before)
        else:
            self._rebuild_statement(self._last_statement_step())
            previous = self._previous_proof_slide()
            if previous is not None and previous.snap_step is not None:
                self._show_proof_picture(previous.snap_step)
        self._paint_marks(False)
        self.editor.redraw()
        self._place_proof()

    def _show_final(self):
        """The slide as it looks after its build has finished."""
        if self._span_mode:
            slide = self._slides[self.slide_index]
            self._read_pos = slide.read_end
            self._pose_span(True)
            self.editor.redraw()
            return
        slide = self._slides[self.slide_index]
        self._revealed = True
        self.highlight_ranges = slide.anchors
        self._read_pos = slide.read_end
        if slide.kind == "statement":
            last = slide.steps[-1] if slide.steps else -1
            self._rebuild_statement(last)
        else:
            self._rebuild_statement(self._last_statement_step())
            if slide.snap_step is not None:
                self._show_proof_picture(slide.snap_step)
        self._paint_marks(True)
        self.editor.redraw()
        self._place_proof()

    def _begin_pan_into_proof(self, dest_index):
        self._pan_dest_index = dest_index
        self._ensure_snapshots()
        if self.proof_box is None:
            self._layout_proof()
        self._anchor_statement_for_pan()
        self.phase = "panning"
        self._pan_from_y = self.editor.pan_y
        distance = abs(self._pan_to_y - self._pan_from_y)
        self._pan_left_ms = max(PAN_MS, int(distance * 2.4))
        self.state = "playing"
        self.editor.status.config(text=self._status_line())
        self._emit("slide")
        self._start_pan_clock()

    def _last_statement_step(self):
        last = -1
        for slide in self._slides:
            if slide.kind != "statement":
                break
            if slide.steps:
                last = slide.steps[-1]
        return last

    def _previous_proof_slide(self):
        for index in range(self.slide_index - 1, -1, -1):
            if self._slides[index].kind == "proof":
                return self._slides[index]
        return None

    def _ensure_snapshots(self):
        steps = self.item.animation_script.steps if self.item is not None else ()
        if len(self._snapshots) >= len(steps):
            return
        self._rebuild_statement(len(steps) - 1)

    def _rebuild_statement(self, last_index):
        """Replay statement steps through last_index. -1 leaves the board empty."""
        self._drop_lower()
        self._hide_board()
        self.refs = {}
        self.step_index = -1
        if self.item is None or last_index < 0:
            self.editor.redraw()
            return
        for step in self.item.animation_script.steps:
            if step.index > last_index:
                break
            self._run_actions(step)
            self.step_index = step.index
            if len(self._snapshots) == step.index:
                self._snapshots.append(_capture_snap(self.editor))
        if self.phase == "statement":
            self._lift_texts_above_bar(self.editor.texts, self.editor.vertices)
        self.editor.redraw()

    def _show_proof_picture(self, snap_step):
        if not self._snapshots:
            return
        snap = self._snapshots[min(snap_step, len(self._snapshots) - 1)]
        self._show_lower(snap)

    def _start_chunk_clock(self):
        self._clock_t0 = time.monotonic()
        self._job = self.editor.after(32, self._on_chunk_tick)

    def _freeze_clock(self):
        if self._clock_t0 is None:
            return
        self._elapsed_ms += (time.monotonic() - self._clock_t0) * 1000 * self.speed
        self._clock_t0 = None

    def _elapsed_script_ms(self):
        extra = 0.0
        if self._clock_t0 is not None:
            extra = (time.monotonic() - self._clock_t0) * 1000 * self.speed
        return self._elapsed_ms + extra

    def _on_chunk_tick(self):
        self._job = None
        try:
            if not self.editor.winfo_exists():
                return
        except tk.TclError:
            return
        if self.state != "playing" or self.phase == "panning":
            return
        self._apply_until(self._elapsed_script_ms())
        if self.state != "playing":
            return
        self._job = self.editor.after(32, self._on_chunk_tick)

    def _apply_until(self, elapsed):
        if self.slide_index < 0:
            return
        slide = self._slides[self.slide_index]
        paint_dirty = False
        while self._applied < len(slide.events):
            when, kind, payload = slide.events[self._applied]
            if when > elapsed:
                break
            self._applied += 1
            if kind == "read":
                self._read_pos = payload
                self._paint_marks(self._revealed)
                if self._span_mode and self._revealed:
                    paint_dirty = True
            elif kind == "reveal":
                self._revealed = True
                if self._span_mode:
                    # The graph is already up. The yellow cursor starts at the first word.
                    self._read_pos = slide.read_start
                else:
                    self._read_pos = max(self._read_pos, slide.anchor_end)
                    self.highlight_ranges = slide.anchors
                    if slide.kind == "proof":
                        self._show_proof_picture(slide.snap_step)
                        self.editor.redraw()
                    self._paint_marks(True)
                    self._place_proof()
            elif kind == "step":
                self._apply_one_step(payload)
            elif kind == "settle":
                self._on_slide_settled()
                return
        if paint_dirty:
            try:
                self.editor.redraw()
            except tk.TclError:
                pass

    def _apply_one_step(self, index):
        if self._span_mode:
            self._pose_span(True)
            self.editor.redraw()
            self._emit("step")
            return
        step = self.item.animation_script.steps[index]
        self.step_index = index
        self._run_actions(step)
        if len(self._snapshots) == index:
            self._snapshots.append(_capture_snap(self.editor))
        self.editor.redraw()
        self._place_proof()
        self._paint_marks(True)
        self._emit("step")

    def _current_step(self):
        if self.item is None or not (0 <= self.slide_index < len(self._slides)):
            return None
        index = self._slides[self.slide_index].steps[0]
        return self.item.animation_script.steps[index]

    def _previous_build_index(self, index):
        previous = -1
        for step in self.item.animation_script.steps:
            if step.index >= index:
                break
            if step.picture is None:
                previous = step.index
        return previous

    def _pose_span(self, final):
        """Show one span slide. final paints that step's spans; otherwise the board waits."""
        step = self._current_step()
        slide = self._slides[self.slide_index]
        self._revealed = bool(final)
        if not final:
            self._read_pos = slide.read_start
        if step.picture is not None:
            last = step.picture
        elif final:
            last = step.index
        else:
            last = self._previous_build_index(step.index)
        self._replay_build(last)
        self.step_index = step.index
        if final:
            self._apply_reached(step)
        else:
            self._clear_paints()
            self.highlight_ranges = ()
            self._span_paint = ()
            self._mention_slices = ()
            self._paint_span_text(None)

    def _replay_build(self, last):
        """Replay drawn steps through last. Picture steps are slides, not drawings."""
        self._drop_lower()
        self._hide_board()
        self.refs = {}
        self.step_index = -1
        if self.item is None or last < 0:
            self._clear_paints()
            return
        for step in self.item.animation_script.steps:
            if step.index > last:
                break
            if step.picture is not None:
                continue
            self._run_actions(step)
            self.step_index = step.index
        self._clear_paints()

    def _clear_paints(self):
        self.editor.paint_verts = []
        self.editor.paint_edges = []

    def _prepare_span_view(self, slide):
        """The proof reads in the same top band as the statement. The graph stays put."""
        self.phase = slide.kind
        if slide.kind == "statement":
            self._show_statement_box()
            if self.proof_box is not None:
                self.proof_box.place_forget()
            return
        self._ensure_proof_inline()
        self._hide_statement_box()
        self._place_proof_inline()

    def _ensure_proof_inline(self):
        if self.proof_box is not None or self.item is None:
            return
        editor = self.editor
        body = _proof_body(self.item.proof_text or "")
        self._proof_body = body
        self._proof_display = "Proof:\n" + body
        box = tk.Text(
            editor.canvas, height=4, wrap="word", font=("Helvetica", 14),
            relief="solid", bd=1, padx=8, pady=6, highlightthickness=0,
            insertwidth=0, cursor="arrow", takefocus=0, undo=False,
        )
        box.tag_configure("title", font=("Helvetica", 14, "bold"))
        box.bind("<Key>", lambda _event: "break")
        box.insert("1.0", self._proof_display)
        box.tag_add("title", "1.0", "2.0")
        box.configure(state="disabled")
        self.proof_box = box
        self._configure_span_tags(box)
        self._place_proof_inline()
        self._fit_proof_inline()

    def _place_proof_inline(self):
        box = self.proof_box
        if box is None:
            return
        try:
            if not box.winfo_exists():
                return
        except tk.TclError:
            return
        box.place(relx=0.5, x=0, rely=0.0, y=8, anchor="n", relwidth=0.72)

    def _fit_proof_inline(self):
        """Show the proof, capped so the graph underneath stays on screen."""
        box = self.proof_box
        if box is None:
            return
        try:
            if not box.winfo_exists():
                return
            if box.winfo_width() < 40:
                return
            counted = box.count("1.0", "end-1c", "displaylines")
        except tk.TclError:
            return
        if not counted:
            return
        lines = counted[0] if isinstance(counted, tuple) else counted
        box.configure(height=self._capped_lines(box, lines))

    def _span_source_text(self, step):
        source = step.spans[0].source
        if source == "proof":
            return self._proof_body or ""
        if self.item is None:
            return ""
        return self.item.statement_text or ""

    def _apply_reached(self, step):
        """Color phrases the cursor has entered, and the objects they name.

        A later phrase upgrades a shared object only when it is more
        specific. A later "edges" or "path" does not repaint a cut, a
        component, a tree, a matching, a face, or a flow. A vertex named
        as a vertex stays dark blue. Moving the cursor back drops whatever
        it has not entered yet.
        """
        self._clear_paints()
        if step is None or not step.spans:
            self.highlight_ranges = ()
            self._mention_slices = ()
            self._span_paint = ()
            self._paint_span_text(step)
            return
        source = self._span_source_text(step)
        editor = self.editor
        chosen = {}
        ranges = []
        slices = []
        for span in step.spans:
            if span.role != "focus":
                continue
            if not cursor_reached(self._read_pos, span.start):
                continue
            phrase = source[span.start:span.end]
            mention = mention_for(phrase, span.vertices, span.edges)
            ranges.append((span.start, span.end))
            for lo, hi, category in mention.slices:
                slices.append((span.start + lo, span.start + hi, category))
            for kind, names, color in (
                ("vertex", mention.vertices, mention.vertex_color),
                ("edge", mention.edges, mention.edge_color),
            ):
                if not color:
                    continue
                category = color_category(color)
                if category is None:
                    continue
                alive = editor.vertices if kind == "vertex" else editor.edges
                for name in names:
                    found = self.refs.get(name)
                    if found is None or found[0] != kind:
                        continue
                    ident = found[1]
                    if not any(obj["id"] == ident for obj in alive):
                        continue
                    key = (kind, name)
                    previous = chosen.get(key)
                    if previous is not None and not outranks(category, previous[3], kind):
                        continue
                    chosen[key] = (color, span.role, ident, category)
        painted = []
        for (kind, name), (color, role, ident, category) in chosen.items():
            pile = editor.paint_verts if kind == "vertex" else editor.paint_edges
            pile.append((ident, color))
            painted.append({
                "kind": kind,
                "ref": name,
                "id": ident,
                "group": category,
                "role": role,
                "color": color,
            })
        self._span_paint = tuple(painted)
        self.highlight_ranges = tuple(ranges)
        self._mention_slices = tuple(slices)
        self._paint_span_text(step)

    def _configure_span_tags(self, box):
        for group in COLOR_GROUPS:
            for role in ("context", "focus"):
                text_color, _graph_color = shade(group, role)
                box.tag_configure(
                    _span_tag(group, role), background=text_color, foreground="#111111",
                )
        for group in COLOR_GROUPS:
            box.tag_raise(_span_tag(group, "focus"))

    def _paint_span_text(self, step):
        boxes = []
        if self.statement is not None:
            boxes.append((self.statement, self._prefix_len, "statement"))
        if self.proof_box is not None:
            boxes.append((self.proof_box, len("Proof:\n"), "proof"))
        active = None
        offset = 0
        if step is not None and step.spans:
            source = step.spans[0].source
            for box, box_offset, kind in boxes:
                if kind == source:
                    active = box
                    offset = box_offset
        for box, _box_offset, _kind in boxes:
            try:
                box.configure(state="normal")
                for group in COLOR_GROUPS:
                    box.tag_remove(_span_tag(group, "context"), "1.0", "end")
                    box.tag_remove(_span_tag(group, "focus"), "1.0", "end")
                box.tag_remove("hit", "1.0", "end")
                box.tag_remove("read", "1.0", "end")
                box.tag_remove("mention", "1.0", "end")
                for category in COLORS:
                    box.tag_remove(f"obj_{category}", "1.0", "end")
            except tk.TclError:
                continue
        if active is None or step is None:
            for box, _box_offset, _kind in boxes:
                try:
                    box.configure(state="disabled")
                except tk.TclError:
                    pass
            return
        try:
            active.tag_configure("read", background=READ_YELLOW, foreground="#111111")
            for category, color in COLORS.items():
                active.tag_configure(
                    f"obj_{category}", background=color, foreground=MENTION_INK,
                )
            sentence = max(
                (span for span in step.spans if span.role == "context"),
                key=lambda span: (span.end - span.start, -span.start),
            )
            # Yellow is only the part of this step that has been read so far.
            cursor = min(sentence.end, max(sentence.start, self._read_pos))
            if cursor > sentence.start:
                active.tag_add(
                    "read",
                    f"1.0+{sentence.start + offset}c",
                    f"1.0+{cursor + offset}c",
                )
            for start, end, category in self._mention_slices:
                active.tag_add(
                    f"obj_{category}",
                    f"1.0+{start + offset}c",
                    f"1.0+{end + offset}c",
                )
                active.tag_add(
                    "mention",
                    f"1.0+{start + offset}c",
                    f"1.0+{end + offset}c",
                )
            # A reached name keeps its object color over the yellow cursor.
            for category in COLORS:
                active.tag_raise(f"obj_{category}")
            active.see(f"1.0+{max(sentence.start, cursor - 1) + offset}c")
        except tk.TclError:
            pass
        finally:
            for box, _box_offset, _kind in boxes:
                try:
                    box.configure(state="disabled")
                except tk.TclError:
                    pass

    def _on_slide_settled(self):
        self._cancel_job()
        self._clock_t0 = None
        self._show_final()
        self._mark_resting()

    def _mark_resting(self):
        last = self.slide_index == len(self._slides) - 1
        if last:
            self._seen_end = True
            self.state = "complete"
            self.editor._lesson_complete = True
            if self.item is not None:
                self.editor.status.config(text=f"Lesson complete: {self.item.name}")
            self._emit("complete")
        else:
            self.state = "settled"
            if self.item is not None:
                self.editor.status.config(text=self.slide_title() or self.item.name)
            self._emit("slide")
        # Exit packs after the picture is drawn, so the last slide is tucked again.
        if self._tuck_visible_captions():
            self.editor.redraw()

    def _paint_marks(self, strong):
        if self._span_mode:
            step = self._current_step() if (strong or self._revealed) else None
            if step is not None and step.spans and self._revealed:
                self._apply_reached(step)
            else:
                self._clear_paints()
                self.highlight_ranges = ()
                self._mention_slices = ()
                self._paint_span_text(None)
            return
        slide = self._slides[self.slide_index] if 0 <= self.slide_index < len(self._slides) else None
        if slide is None:
            return
        if slide.kind == "proof":
            box, offset = self.proof_box, len("Proof:\n")
        else:
            box, offset = self.statement, self._prefix_len
        if box is None:
            return
        try:
            box.configure(state="normal")
            box.tag_remove("read", "1.0", "end")
            box.tag_remove("hit", "1.0", "end")
            box.tag_configure("read", background=READ_MARK, foreground="#111111")
            box.tag_configure("hit", background=HIGHLIGHT, foreground="#111111")
            if self._read_pos > slide.read_start:
                box.tag_add(
                    "read",
                    f"1.0+{slide.read_start + offset}c",
                    f"1.0+{self._read_pos + offset}c",
                )
            if strong:
                for start, end in slide.anchors:
                    box.tag_add("hit", f"1.0+{start + offset}c", f"1.0+{end + offset}c")
            box.tag_raise("hit")
            self._scroll_read_box(box, offset)
        except tk.TclError:
            try:
                box.configure(state="disabled")
            except tk.TclError:
                pass

    def _status_line(self):
        name = self.item.name if self.item is not None else ""
        if self.phase in ("proof", "panning"):
            return f"Proof: {name}"
        return f"Playing: {name}"

    def _restore_lesson_view(self):
        board = self.user_board
        if not board:
            return
        graph = board["graph"]
        editor = self.editor
        editor.pan_x = graph.get("pan_x", editor.pan_x)
        editor.pan_y = graph.get("pan_y", editor.pan_y)
        editor.zoom = graph.get("zoom", editor.zoom)

    def _show_statement_box(self):
        if self.statement is None:
            return
        self._statement_anchored = False
        self.statement.place(relx=0.5, x=0, rely=0.0, y=8, anchor="n", relwidth=0.72)
        self._pin_statement_start()

    def _hide_statement_box(self):
        self._statement_anchored = False
        if self.statement is not None:
            self.statement.place_forget()

    def _pin_statement_start(self):
        """Keep the statement scrolled to its first line."""
        box = self.statement
        if box is None:
            return
        try:
            if not box.winfo_exists():
                return
            box.configure(state="normal")
            box.mark_set("insert", "1.0")
            box.yview_moveto(0)
            box.configure(state="disabled")
            box.yview_moveto(0)
        except tk.TclError:
            try:
                box.configure(state="disabled")
            except tk.TclError:
                pass

    def _anchor_statement_for_pan(self):
        """Pin the statement to the canvas so the pan carries it off the top."""
        box = self.statement
        if box is None:
            self._statement_anchored = False
            return
        width = self.editor.canvas.winfo_width() or 900
        self._statement_wx, self._statement_wy = self.editor.to_world(width / 2, 8)
        self._statement_anchored = True
        self._place_statement_world()

    def _place_statement_world(self):
        box = self.statement
        if not self._statement_anchored or box is None or self._statement_wx is None:
            return
        try:
            if not box.winfo_exists():
                return
        except tk.TclError:
            return
        sx, sy = self.editor.to_screen(self._statement_wx, self._statement_wy)
        box.place(relx=0, x=sx, rely=0, y=sy, anchor="n", relwidth=0.72)

    def _rewind_proof(self, was_playing):
        """Back to the first frame of the proof animation, not the statement."""
        self._cancel_job()
        if self.proof_box is None:
            self._layout_proof()
        self.editor.pan_y = self._pan_to_y
        self._place_proof()
        self._statement_anchored = False
        self._hide_statement_box()
        self.phase = "proof"
        self._show_proof_beat(0)
        self.editor.redraw()
        self._place_proof()
        if was_playing:
            self.state = "playing"
            self.editor.status.config(text=self._status_line())
            self._emit("rewind")
            self._schedule_hold(PROOF_BEAT_MS)
            return
        self.state = "paused"
        self._remaining_ms = PROOF_BEAT_MS
        self.editor.status.config(text=f"Paused: {self.item.name}")
        self._emit("rewind")

    def _begin_proof(self):
        proof = (self.item.proof_text or "").strip() if self.item is not None else ""
        if not self._beats or not self._snapshots or not proof:
            self._finish()
            return
        self._layout_proof()
        self._anchor_statement_for_pan()
        self.phase = "panning"
        self.proof_index = 0
        self._show_proof_beat(0)
        self._pan_from_y = self.editor.pan_y
        distance = abs(self._pan_to_y - self._pan_from_y)
        self._pan_left_ms = max(PAN_MS, int(distance * 2.0))
        self.editor.redraw()
        self._place_proof()
        self._place_statement_world()
        self.editor.status.config(text=self._status_line())
        self._start_pan_clock()

    def _layout_proof(self):
        editor = self.editor
        body = _proof_body(self.item.proof_text or "")
        self._proof_body = body
        self._proof_display = "Proof:\n" + body
        self._destroy_proof()
        box = tk.Text(
            editor.canvas, height=4, wrap="word", font=("Helvetica", 14),
            relief="solid", bd=1, padx=8, pady=6, highlightthickness=0,
            insertwidth=0, cursor="arrow", takefocus=0, undo=False,
        )
        box.tag_configure("title", font=("Helvetica", 14, "bold"))
        box.tag_configure("hit", background=HIGHLIGHT, foreground="#111111")
        box.bind("<Key>", lambda _event: "break")
        box.insert("1.0", self._proof_display)
        box.tag_add("title", "1.0", "2.0")
        box.configure(state="disabled")
        self.proof_box = box
        self._paint_proof()
        width = max(420, min(760, (editor.canvas.winfo_width() or 900) - 48))
        box.place(x=0, y=-4000, width=width)
        box.update_idletasks()
        lines = _display_lines(box)
        box.configure(height=max(1, lines))
        box.update_idletasks()
        pixel_h = max(box.winfo_reqheight(), lines * 22)
        zoom = editor.zoom or 1
        self._proof_w_world = width / zoom
        self._proof_h_world = pixel_h / zoom
        bounds = _union_bounds(self._snapshots)
        if bounds is None:
            center_x, bottom = 0.0, -40.0
            top = 40.0
        else:
            center_x = (bounds[0] + bounds[2]) / 2
            bottom = bounds[1]
            top = bounds[3]
        self.proof_wx = center_x
        canvas_h = editor.canvas.winfo_height() or 680
        canvas_w = editor.canvas.winfo_width() or 900
        content_bottom_screen = editor.pan_y - bottom * zoom
        proof_screen = max(canvas_h + 24, content_bottom_screen + BLANK_GAP)
        self.proof_wy = (editor.pan_y - proof_screen) / zoom
        graph_top = self.proof_wy - self._proof_h_world - (36 + VERTEX_R)
        self._proof_shift = graph_top - top
        self._pan_to_y = 28 + self.proof_wy * zoom
        self._proof_scale = 1.0
        self._proof_dx = 0.0
        self._proof_band = None
        # A long proof would push the picture below the window. Cap the text
        # and fit each picture into the band that remains.
        if bounds is not None and not self._proof_pictures_fit(canvas_w, canvas_h):
            pixel_h = self._cap_proof_height(box, pixel_h, lines, canvas_h)
            self._proof_h_world = pixel_h / zoom
            graph_top = self.proof_wy - self._proof_h_world - (36 + VERTEX_R)
            self._proof_shift = graph_top - top
            self._proof_band = self._picture_band(pixel_h, canvas_h, canvas_w)
        self._place_proof()
        self._pin_proof_start()

    def _show_proof_beat(self, index):
        self.proof_index = index
        phrase, step_index = self._beats[index]
        snap = self._snapshots[min(step_index, len(self._snapshots) - 1)]
        self._show_lower(snap)
        self.highlight_ranges = _phrase_ranges(self._proof_body, phrase)
        self._paint_proof_highlight()
        self._place_proof()

    def _scroll_read_box(self, box, offset):
        """Keep the statement at its first line. Scroll a capped proof to the mark."""
        try:
            if box is self.proof_box and self._proof_band is not None:
                box.see(f"1.0+{max(self._read_pos, 0) + offset}c")
            else:
                box.mark_set("insert", "1.0")
                box.yview_moveto(0)
            box.configure(state="disabled")
            if box is self.proof_box and self._proof_band is not None:
                box.see(f"1.0+{max(self._read_pos, 0) + offset}c")
            else:
                box.yview_moveto(0)
        except tk.TclError:
            try:
                box.configure(state="disabled")
            except tk.TclError:
                pass

    def _cap_proof_height(self, box, pixel_h, lines, canvas_h):
        room = canvas_h - 28 - 100
        max_proof = max(120, int(room * 0.42))
        if pixel_h <= max_proof:
            return pixel_h
        line_px = max(18.0, pixel_h / max(lines, 1))
        show = max(4, int(max_proof / line_px))
        box.configure(height=show)
        box.update_idletasks()
        fitted = box.winfo_height() or box.winfo_reqheight() or max_proof
        return min(fitted, max_proof)

    def _picture_band(self, pixel_h, canvas_h, canvas_w):
        top = 28 + pixel_h + 36 + VERTEX_R
        bottom = canvas_h - 100
        if bottom < top + 80:
            bottom = top + 80
        left = 16 + VERTEX_R
        right = canvas_w - 16 - VERTEX_R
        if right < left + 40:
            right = left + 40
        return (left, top, right, bottom)

    def _proof_pictures_fit(self, canvas_w, canvas_h):
        editor = self.editor
        zoom = editor.zoom or 1
        proof_bottom = 28 + self._proof_h_world * zoom
        return all(
            self._snap_on_screen(
                snap, editor.pan_x, self._pan_to_y, zoom, self._proof_shift, 0.0, 1.0,
                canvas_w, proof_bottom + 4, canvas_h - 96, texts=False,
            )
            for snap in self._snapshots
        )

    def _lower_transform(self, snap):
        self._lane_text_full = False
        if self._proof_band is None:
            fitted = (1.0, 0.0, self._proof_shift)
        else:
            fitted = self._fit_proof_band(snap)
        return self._open_caption_lane(snap, *fitted)

    def _fit_proof_band(self, snap):
        editor = self.editor
        zoom = editor.zoom or 1
        canvas_w = editor.canvas.winfo_width() or 900
        band_l, band_t, band_r, band_b = self._proof_band
        on_screen = lambda texts: self._snap_on_screen(
            snap, editor.pan_x, editor.pan_y, zoom, self._proof_shift, 0.0, 1.0,
            canvas_w, band_t - 4, band_b + 4, texts=texts,
        )
        if on_screen(False):
            if on_screen(True):
                return 1.0, 0.0, self._proof_shift
            full = _snap_bounds(snap, zoom, texts=True)
            if full is not None and self._band_scale(full, zoom) >= 0.84:
                return self._transform_into_band(full, zoom)
            return 1.0, 0.0, self._proof_shift
        bounds = _snap_bounds(snap, zoom, texts=True)
        vertex_bounds = _snap_bounds(snap, zoom, texts=False)
        if bounds is None:
            return 1.0, 0.0, self._proof_shift
        if vertex_bounds is not None and self._band_scale(bounds, zoom) < 0.72:
            bounds = vertex_bounds
        return self._transform_into_band(bounds, zoom)

    def _caption_limit(self, canvas_h):
        """Screen y the bottom of a proof caption must stay above."""
        limit = canvas_h - 96
        if self._proof_band is not None:
            limit = min(limit, self._proof_band[3])
        return limit

    def _open_caption_lane(self, snap, scale, dx, dy):
        """Keep a proof caption above the playback bar.

        A caption that already clears the bar stays where it is. When the gap
        under the graph can hold the caption, only the caption moves. When the
        graph fills that strip, the graph scales about its top just enough to
        open the strip, and the caption keeps its size.
        """
        texts = [box for box in (snap.get("texts") or ()) if box.get("text")]
        vertices = snap.get("vertices") or ()
        if not texts or not vertices:
            return scale, dx, dy
        editor = self.editor
        zoom = editor.zoom or 1.0
        canvas_h = editor.canvas.winfo_height() or 680
        limit = self._caption_limit(canvas_h)

        def screen_y(y, sc, ddy):
            return editor.pan_y - (float(y) * sc + ddy) * zoom

        ys = [float(vertex["y"]) for vertex in vertices]
        y_top = max(ys)
        y_bot = min(ys)
        low = screen_y(y_bot, scale, dy)
        pending = []
        for box in texts:
            stored = float(box.get("h") or 0)
            half = (stored * scale if scale != 1.0 else stored) / 2
            sy = screen_y(float(box["y"]), scale, dy)
            if sy + half <= limit - 2:
                continue
            pending.append((box, half, stored))
        if not pending:
            return scale, dx, dy
        half = max(entry[1] for entry in pending)
        tall = max(entry[2] for entry in pending)
        target = limit - 4 - half
        floor = low + VERTEX_R + CAPTION_GAP + half
        if floor <= target + 1:
            return scale, dx, dy
        sy_top = screen_y(y_top, scale, dy)
        span_now = low - sy_top
        if span_now < 1.0:
            lift = min(floor - target, max(0.0, sy_top - self._caption_ceiling(zoom)))
            if lift <= 0.5:
                return scale, dx, dy
            return scale, dx, dy + lift / zoom
        # The caption stays at its authored size, so the graph opens a full line.
        room = limit - 4 - VERTEX_R - CAPTION_GAP - tall - sy_top
        factor = room / span_now
        if factor >= 1.0 - 1e-4:
            return scale, dx, dy
        fitted = min(scale - 1e-4, max(0.55, scale * factor))
        self._lane_text_full = True
        anchor_x = float(pending[0][0]["x"]) if len(texts) == 1 else (
            min(float(vertex["x"]) for vertex in vertices)
            + max(float(vertex["x"]) for vertex in vertices)
        ) / 2
        return (
            fitted,
            dx + anchor_x * (scale - fitted),
            dy + y_top * (scale - fitted),
        )

    def _caption_ceiling(self, zoom):
        """Highest screen y a lifted vertex center may use."""
        if self._proof_band is not None:
            return self._proof_band[1]
        return 28 + self._proof_h_world * zoom + 36 + VERTEX_R

    def _band_scale(self, bounds, zoom):
        if self._proof_band is None:
            return 1.0
        left, bottom, right, top = bounds
        band_l, band_t, band_r, band_b = self._proof_band
        return min(
            1.0,
            (max(band_r - band_l, 1) / zoom) / max(right - left, 1),
            (max(band_b - band_t, 1) / zoom) / max(top - bottom, 1),
        )

    def _transform_into_band(self, bounds, zoom):
        editor = self.editor
        left, bottom, right, top = bounds
        band_l, band_t, band_r, band_b = self._proof_band
        scale = self._band_scale(bounds, zoom)
        center_x = (left + right) / 2
        band_cx = (band_l + band_r) / 2
        dx = (band_cx - editor.pan_x) / zoom - center_x * scale
        dy = (editor.pan_y - band_t) / zoom - top * scale
        return scale, dx, dy

    def _snap_on_screen(self, snap, pan_x, pan_y, zoom, dy, dx, scale, canvas_w, top_limit, bot_limit, texts=True):
        for vertex in snap["vertices"]:
            sx = pan_x + (float(vertex["x"]) * scale + dx) * zoom
            sy = pan_y - (float(vertex["y"]) * scale + dy) * zoom
            if sx < VERTEX_R - 2 or sx > canvas_w - VERTEX_R + 2 or sy < top_limit - 2 or sy > bot_limit + 2:
                return False
        if not texts:
            return True
        for box in snap.get("texts") or ():
            sx = pan_x + (float(box["x"]) * scale + dx) * zoom
            sy = pan_y - (float(box["y"]) * scale + dy) * zoom
            half_w = float(box.get("w") or 0) * scale / 2
            half_h = float(box.get("h") or 0) * scale / 2
            if (
                sx - half_w < -2
                or sx + half_w > canvas_w + 2
                or sy - half_h < top_limit - 2
                or sy + half_h > bot_limit + 2
            ):
                return False
        return True

    def _show_lower(self, snap):
        self._drop_lower()
        editor = self.editor
        scale, dx, dy = self._lower_transform(snap)
        vid_map = {}
        for vertex in snap["vertices"]:
            copy = deepcopy(vertex)
            copy["x"] = float(vertex["x"]) * scale + dx
            copy["y"] = float(vertex["y"]) * scale + dy
            old = copy["id"]
            copy["id"] = editor.next_vid
            editor.next_vid += 1
            vid_map[old] = copy["id"]
            editor.vertices.append(copy)
            self._lower_vids.add(copy["id"])
        eid_map = {}
        for edge in snap["edges"]:
            copy = deepcopy(edge)
            copy["u"] = vid_map.get(copy["u"], copy["u"])
            copy["v"] = vid_map.get(copy["v"], copy["v"])
            if scale == 1.0 and dx == 0.0:
                copy["loop_hy"] = float(edge.get("loop_hy", 0)) + dy
            else:
                if "loop_hx" in edge:
                    copy["loop_hx"] = float(edge.get("loop_hx", 0)) * scale + dx
                copy["loop_hy"] = float(edge.get("loop_hy", 0)) * scale + dy
            old = copy["id"]
            copy["id"] = editor.next_eid
            editor.next_eid += 1
            eid_map[old] = copy["id"]
            editor.edges.append(copy)
            self._lower_eids.add(copy["id"])
        for box in snap.get("texts") or ():
            copy = deepcopy(box)
            copy["x"] = float(box["x"]) * scale + dx
            copy["y"] = float(box["y"]) * scale + dy
            if scale != 1.0 and not self._lane_text_full:
                copy["w"] = float(box.get("w") or 0) * scale
                copy["h"] = float(box.get("h") or 0) * scale
            copy["id"] = editor.next_tid
            editor.next_tid += 1
            editor.texts.append(copy)
            self._lower_tids.add(copy["id"])
        for ident, color in snap["paint_verts"]:
            mapped = vid_map.get(ident)
            if mapped is not None:
                editor.paint_verts.append((mapped, color))
        for ident, color in snap["paint_edges"]:
            mapped = eid_map.get(ident)
            if mapped is not None:
                editor.paint_edges.append((mapped, color))
        editor._vindex = None
        self._tuck_captions()

    def _tuck_captions(self):
        """Pull a proof caption up when it would sit under the playback bar."""
        editor = self.editor
        if not self._lower_tids:
            return
        zoom = editor.zoom or 1
        canvas_h = editor.canvas.winfo_height() or 680
        limit = self._caption_limit(canvas_h)
        lows = []
        for vertex in editor.vertices:
            if vertex["id"] in self._lower_vids:
                _sx, sy = editor.to_screen(vertex["x"], vertex["y"])
                lows.append(sy)
        low = max(lows) if lows else 0.0
        for box in editor.texts:
            if box["id"] not in self._lower_tids:
                continue
            _sx, sy = editor.to_screen(box["x"], box["y"])
            half_h = float(box.get("h") or 0) / 2
            if sy + half_h <= limit - 2:
                continue
            target = limit - 4 - half_h
            floor = low + VERTEX_R + CAPTION_GAP + half_h
            if floor > target + 1:
                continue
            box["y"] = (editor.pan_y - target) / zoom
        boxes = [box for box in editor.texts if box["id"] in self._lower_tids]
        verts = [vertex for vertex in editor.vertices if vertex["id"] in self._lower_vids]
        self._lift_texts_above_bar(boxes, verts)

    def _playback_bar_top(self):
        """Screen y of the playback bar, or None when it is not on screen."""
        transport = getattr(self.editor, "_lesson_transport", None)
        frame = getattr(transport, "frame", None) if transport is not None else None
        if frame is None:
            return None
        try:
            if not frame.winfo_ismapped():
                return None
            frame.update_idletasks()
            top = frame.winfo_y()
        except tk.TclError:
            return None
        if top <= 40:
            return None
        return top

    def _lift_texts_above_bar(self, boxes, vertices):
        """Move captions that still cross the live playback bar.

        A caption already above that bar stays. The caption moves only when
        the gap under the vertices can hold it. Vertices stay where they are.
        """
        if not boxes or not vertices:
            return False
        bar = self._playback_bar_top()
        if bar is None:
            return False
        editor = self.editor
        zoom = editor.zoom or 1
        line = bar - 4
        low = None
        for vertex in vertices:
            _sx, sy = editor.to_screen(vertex["x"], vertex["y"])
            if low is None or sy > low:
                low = sy
        moved = False
        for box in boxes:
            if not box.get("text"):
                continue
            _sx, sy = editor.to_screen(box["x"], box["y"])
            half_h = float(box.get("h") or 0) / 2
            if sy + half_h <= line:
                continue
            target = line - half_h
            floor = low + VERTEX_R + CAPTION_GAP + half_h
            if floor > target + 1:
                continue
            box["y"] = (editor.pan_y - target) / zoom
            moved = True
        return moved

    def _tuck_visible_captions(self):
        """Lift the captions on screen once the playback bar has its final height."""
        editor = self.editor
        if self.phase == "statement":
            return self._lift_texts_above_bar(editor.texts, editor.vertices)
        if self.phase == "proof":
            boxes = [box for box in editor.texts if box["id"] in self._lower_tids]
            verts = [vertex for vertex in editor.vertices if vertex["id"] in self._lower_vids]
            return self._lift_texts_above_bar(boxes, verts)
        return False

    def _drop_lower(self):
        editor = self.editor
        if not self._lower_vids and not self._lower_eids and not self._lower_tids:
            return
        vids, eids, tids = self._lower_vids, self._lower_eids, self._lower_tids
        editor.vertices = [vertex for vertex in editor.vertices if vertex["id"] not in vids]
        editor.edges = [edge for edge in editor.edges if edge["id"] not in eids]
        editor.texts = [box for box in editor.texts if box["id"] not in tids]
        editor.paint_verts = [entry for entry in editor.paint_verts if entry[0] not in vids]
        editor.paint_edges = [entry for entry in editor.paint_edges if entry[0] not in eids]
        self._lower_vids = set()
        self._lower_eids = set()
        self._lower_tids = set()
        editor._vindex = None

    def _place_proof(self):
        box = self.proof_box
        if box is None or self.proof_wx is None:
            return
        try:
            if not box.winfo_exists():
                return
        except tk.TclError:
            return
        sx, sy = self.editor.to_screen(self.proof_wx, self.proof_wy)
        width = max(420, min(760, (self.editor.canvas.winfo_width() or 900) - 48))
        box.place(x=sx, y=sy, anchor="n", width=width)

    def _pin_proof_start(self):
        box = self.proof_box
        if box is None:
            return
        try:
            box.configure(state="normal")
            box.mark_set("insert", "1.0")
            box.yview_moveto(0)
        except tk.TclError:
            return
        finally:
            try:
                box.configure(state="disabled")
            except tk.TclError:
                pass

    def _paint_proof_highlight(self):
        box = self.proof_box
        if box is None:
            return
        try:
            box.configure(state="normal")
            box.tag_remove("hit", "1.0", "end")
            box.tag_configure("hit", background=HIGHLIGHT, foreground="#111111")
            offset = len("Proof:\n")
            for start, end in self.highlight_ranges:
                box.tag_add("hit", f"1.0+{start + offset}c", f"1.0+{end + offset}c")
            self._scroll_read_box(box, offset)
        except tk.TclError:
            return
        finally:
            try:
                box.configure(state="disabled")
            except tk.TclError:
                pass

    def _paint_proof(self):
        box = self.proof_box
        if box is None:
            return
        try:
            if not box.winfo_exists():
                return
        except tk.TclError:
            return
        pal = self.editor._palette()
        box.configure(bg=pal["paper"], fg=pal["fg"])
        box.tag_configure("read", background=READ_MARK, foreground="#111111")
        box.tag_configure("hit", background=HIGHLIGHT, foreground="#111111")
        box.tag_configure("title", font=("Helvetica", 14, "bold"))
        box.tag_raise("hit")

    def _start_pan_clock(self):
        self._pan_t0 = time.monotonic()
        self._pan_span_ms = max(1, self._pan_left_ms)
        self._job = self.editor.after(16, self._on_pan_tick)

    def _freeze_pan(self):
        if self._pan_t0 is None:
            return
        elapsed = (time.monotonic() - self._pan_t0) * 1000 * self.speed
        done = min(1.0, elapsed / max(1, self._pan_span_ms))
        smooth = done * done * (3 - 2 * done)
        self.editor.pan_y = self._pan_from_y + (self._pan_to_y - self._pan_from_y) * smooth
        self._pan_from_y = self.editor.pan_y
        self._pan_left_ms = max(0, self._pan_span_ms - elapsed)
        self._pan_t0 = None

    def _on_pan_tick(self):
        self._job = None
        try:
            if not self.editor.winfo_exists():
                return
        except tk.TclError:
            return
        if self.state != "playing" or self.phase != "panning":
            return
        elapsed = (time.monotonic() - self._pan_t0) * 1000 * self.speed
        done = min(1.0, elapsed / max(1, self._pan_span_ms))
        smooth = done * done * (3 - 2 * done)
        self.editor.pan_y = self._pan_from_y + (self._pan_to_y - self._pan_from_y) * smooth
        self.editor.redraw()
        self._place_proof()
        self._place_statement_world()
        if done >= 1:
            self.editor.pan_y = self._pan_to_y
            self._hide_statement_box()
            self._place_proof()
            dest = self._pan_dest_index
            self.speed = 1.0
            if dest is None:
                self._finish()
                return
            self._open_slide(dest, autoplay=True)
            return
        self._job = self.editor.after(16, self._on_pan_tick)

    def _ensure_statement(self, item: LearnableItem):
        title = TYPE_TITLES.get(item.type, item.type.capitalize())
        prefix = f"{title}: "
        self._prefix_len = len(prefix)
        text = prefix + item.statement_text
        if self.statement is None:
            box = tk.Text(
                self.editor.canvas, height=3, wrap="word", font=("Helvetica", 14),
                relief="solid", bd=1, padx=8, pady=6, highlightthickness=0,
                insertwidth=0, cursor="arrow", takefocus=0, undo=False,
            )
            box.place(relx=0.5, x=0, rely=0.0, y=8, anchor="n", relwidth=0.72)
            box.tag_configure("hit", background=HIGHLIGHT, foreground="#111111")
            box.tag_configure("title", font=("Helvetica", 14, "bold"))
            box.bind("<Key>", lambda _event: "break")
            self.statement = box
            self._watch_statement_width()
            self._paint_statement()
        box = self.statement
        box.place(relx=0.5, x=0, rely=0.0, y=8, anchor="n", relwidth=0.72)
        box.configure(state="normal")
        try:
            box.delete("1.0", "end")
            box.insert("1.0", text)
            box.tag_remove("hit", "1.0", "end")
            box.tag_add("title", "1.0", f"1.0+{len(prefix) - 1}c")
            box.mark_set("insert", "1.0")
            box.yview_moveto(0)
        finally:
            box.configure(state="disabled")
        self._fit_statement()
        self._pin_statement_start()
        self.editor.after_idle(self._fit_statement)

    def _set_highlights(self, ranges):
        self.highlight_ranges = tuple(ranges)
        box = self.statement
        if box is None:
            return
        box.configure(state="normal")
        try:
            box.tag_remove("hit", "1.0", "end")
            box.tag_configure("hit", background=HIGHLIGHT, foreground="#111111")
            offset = self._prefix_len
            for start, end in ranges:
                box.tag_add("hit", f"1.0+{start + offset}c", f"1.0+{end + offset}c")
            box.mark_set("insert", "1.0")
            box.yview_moveto(0)
        finally:
            box.configure(state="disabled")
        self._pin_statement_start()

    def _fit_statement(self, settle=True):
        """Size the statement so the graph underneath stays reachable."""
        box = self.statement
        if box is None:
            return
        try:
            if not box.winfo_exists():
                return
        except tk.TclError:
            return
        if settle:
            box.update_idletasks()
        if box.winfo_width() < 40:
            return
        try:
            counted = box.count("1.0", "end-1c", "displaylines")
        except tk.TclError:
            return
        if not counted:
            return
        lines = counted[0] if isinstance(counted, tuple) else counted
        box.configure(height=self._capped_lines(box, lines))
        self._pin_statement_start()

    def _capped_lines(self, box, lines):
        """Keep the reading box on screen and leave a band for the graph.

        A long statement used to grow until the yellow sentence sat below
        the window, with no way to scroll to it. The box now stops short
        of the playback bar and follows the cursor.
        """
        try:
            canvas_h = int(self.editor.canvas.winfo_height() or 0)
        except tk.TclError:
            canvas_h = 0
        if canvas_h < 80:
            canvas_h = 680
        try:
            font = tkfont.Font(font=box.cget("font"))
            line_px = max(1, int(font.metrics("linespace")) + 4)
        except tk.TclError:
            line_px = 22
        room = max(line_px * 4, canvas_h - 260)
        cap = max(4, room // line_px)
        return max(1, min(int(lines) or 1, cap))

    def _watch_statement_width(self):
        editor = self.editor
        if getattr(editor, "_statement_width_watch", False):
            return
        editor._statement_width_watch = True

        def fit(_event, player=self):
            player._fit_statement(settle=False)
            player._fit_proof_inline()

        editor.canvas.bind("<Configure>", fit, add="+")

    def _paint_statement(self):
        box = self.statement
        if box is None:
            return
        try:
            if not box.winfo_exists():
                return
        except tk.TclError:
            return
        pal = self.editor._palette()
        box.configure(bg=pal["paper"], fg=pal["fg"])
        box.tag_configure("read", background=READ_MARK, foreground="#111111")
        box.tag_configure("hit", background=HIGHLIGHT, foreground="#111111")
        box.tag_configure("title", font=("Helvetica", 14, "bold"))
        box.tag_raise("hit")
        self._paint_proof()
        self._place_proof()
        if self._statement_anchored:
            self._place_statement_world()
        if self._span_mode:
            if self.phase == "proof":
                self._place_proof_inline()
            if self._revealed:
                step = self._current_step()
                if step is not None and step.spans:
                    self._apply_reached(step)

    def _schedule_hold(self, duration_ms: int):
        self._cancel_job()
        self._hold_ms = max(0, int(duration_ms))
        self._remaining_ms = self._hold_ms
        self._scheduled_at = time.monotonic()
        wait = max(1, int(self._hold_ms / self.speed))
        self._job = self.editor.after(wait, self._on_hold_done)

    def _remember_remaining(self):
        if self._scheduled_at is None:
            return
        elapsed_ms = (time.monotonic() - self._scheduled_at) * 1000
        consumed = elapsed_ms * self.speed
        self._remaining_ms = max(0, self._hold_ms - consumed)

    def _on_hold_done(self):
        """Old step timer. Slides advance only from the arrow, so this does not."""
        self._job = None
        self._scheduled_at = None

    def _cancel_job(self):
        if self._job is None:
            return
        try:
            self.editor.after_cancel(self._job)
        except tk.TclError:
            pass
        self._job = None
        self._scheduled_at = None

    def _lesson_picture(self):
        editor = self.editor
        picture = {
            "vertices": deepcopy(editor.vertices),
            "edges": deepcopy(editor.edges),
            "texts": deepcopy(editor.texts),
            "drawings": deepcopy(editor.drawings),
            "paint_verts": deepcopy(editor.paint_verts),
            "paint_edges": deepcopy(editor.paint_edges),
        }
        if self.proof_box is not None and self._proof_display and self.proof_wx is not None:
            picture["texts"].append({
                "id": -1,
                "x": float(self.proof_wx),
                "y": float(self.proof_wy) - self._proof_h_world / 2,
                "text": self._proof_display,
                "size": 14,
                "font": "Helvetica",
                "fill": editor._palette()["fg"],
                "w": max(self._proof_w_world, 40),
                "h": max(self._proof_h_world, 20),
                "lock_w": True,
            })
        return picture

    def _restore_user_board(self):
        board = self.user_board
        if board is None:
            return False
        editor = self.editor
        editor.restore(board["graph"])
        editor.paint_verts = deepcopy(board["paint_verts"])
        editor.paint_edges = deepcopy(board["paint_edges"])
        editor.yellow_v = set(board["yellow_v"])
        editor.selected_v = set(board["selected_v"])
        editor.selected_e = set(board["selected_e"])
        editor.selected_t = set(board["selected_t"])
        editor.selected_d = set(board["selected_d"])
        editor.physics_on = board["physics_on"]
        editor.physics_paused = board["physics_paused"]
        editor.physics_pinned = set(board["physics_pinned"])
        editor.physics_scope = set(board["physics_scope"])
        editor.physics_vel = deepcopy(board["physics_vel"])
        editor.tool = board["tool"]
        editor._vindex = None
        editor._paint_tools()
        if editor.physics_on and not editor.physics_paused:
            editor._physics_tick()
        return True

    def _lay_picture_beside(self, picture):
        editor = self.editor
        pad = VERTEX_R / max(editor.zoom, 0.25)
        user_box = _world_box(
            editor.vertices, editor.edges, editor.texts, editor.drawings, pad,
        )
        lesson_box = _world_box(
            picture["vertices"], picture["edges"], picture["texts"], picture["drawings"], pad,
        )
        if user_box is not None and lesson_box is not None:
            dx = (user_box[2] + GRID) - lesson_box[0]
            if dx > 0:
                _shift_picture(picture, dx)
        self._append_picture(picture)

    def _append_picture(self, picture):
        editor = self.editor
        vid_map = {}
        for vertex in picture["vertices"]:
            old = vertex["id"]
            vertex["id"] = editor.next_vid
            editor.next_vid += 1
            vid_map[old] = vertex["id"]
            editor.vertices.append(vertex)
        eid_map = {}
        for edge in picture["edges"]:
            edge["u"] = vid_map.get(edge["u"], edge["u"])
            edge["v"] = vid_map.get(edge["v"], edge["v"])
            old = edge["id"]
            edge["id"] = editor.next_eid
            editor.next_eid += 1
            eid_map[old] = edge["id"]
            editor.edges.append(edge)
        for box in picture["texts"]:
            box["id"] = editor.next_tid
            editor.next_tid += 1
            editor.texts.append(box)
        for drawing in picture["drawings"]:
            if drawing.get("kind") == "vhl" and drawing.get("vid") in vid_map:
                drawing["vid"] = vid_map[drawing["vid"]]
            if drawing.get("kind") == "ehl" and drawing.get("eid") in eid_map:
                drawing["eid"] = eid_map[drawing["eid"]]
            drawing["id"] = editor.next_did
            editor.next_did += 1
            editor.drawings.append(drawing)
        for ident, color in picture["paint_verts"]:
            editor.paint_verts.append((vid_map.get(ident, ident), color))
        for ident, color in picture["paint_edges"]:
            editor.paint_edges.append((eid_map.get(ident, ident), color))
        editor._vindex = None

    def _close_session(self, keep_statement):
        editor = self.editor
        self._destroy_proof()
        self._statement_anchored = False
        self._lower_vids = set()
        self._lower_eids = set()
        self._lower_tids = set()
        self.user_board = None
        self.refs = {}
        self.step_index = -1
        self.proof_index = -1
        self.phase = "statement"
        self.slide_index = -1
        self._slides = ()
        self._seen_end = False
        self._pan_dest_index = None
        self._remaining_ms = 0
        self.state = "idle"
        self.item = None
        editor._lesson_lock = False
        editor._lesson_complete = False
        if not keep_statement:
            self.highlight_ranges = ()
            self._destroy_statement()
        else:
            self._show_statement_box()
        try:
            editor._status()
        except tk.TclError:
            pass

    def _destroy_proof(self):
        box = self.proof_box
        self.proof_box = None
        if box is None:
            return
        try:
            box.destroy()
        except tk.TclError:
            pass

    def _destroy_statement(self):
        box = self.statement
        self.statement = None
        if box is None:
            return
        try:
            box.destroy()
        except tk.TclError:
            pass


def _world_box(vertices, edges, texts, drawings, pad):
    """Axis-aligned bounds in world units, or None when nothing is drawn."""
    xs = []
    ys = []
    for vertex in vertices:
        xs.extend((vertex["x"] - pad, vertex["x"] + pad))
        ys.extend((vertex["y"] - pad, vertex["y"] + pad))
    for edge in edges:
        if edge.get("u") == edge.get("v"):
            xs.append(edge.get("loop_hx", 0))
            ys.append(edge.get("loop_hy", 0))
    for box in texts:
        half_w = box.get("w", 0) / 2
        half_h = box.get("h", 0) / 2
        xs.extend((box["x"] - half_w, box["x"] + half_w))
        ys.extend((box["y"] - half_h, box["y"] + half_h))
    for drawing in drawings:
        if drawing.get("kind") != "stroke":
            continue
        for x, y in drawing.get("points") or []:
            xs.append(x)
            ys.append(y)
    if not xs:
        return None
    return min(xs), min(ys), max(xs), max(ys)


def _proof_body(text):
    """Proof wording without a leading Proof label. The box adds its own."""
    return proof_body(text)


def _beats_for(item):
    """Phrases to highlight, each paired with the statement step that matches it.

    Authored beats live on the item, in the chapter file. A proof with none
    is split into paragraphs and spread across the statement steps.
    """
    if not (item.proof_text and str(item.proof_text).strip()):
        return ()
    if item.proof_beats:
        return item.proof_beats
    body = _proof_body(item.proof_text)
    parts = [part.strip() for part in body.split("\n\n") if part.strip()] or [body]
    steps = max(1, len(item.animation_script.steps))
    beats = []
    for index, part in enumerate(parts):
        if len(parts) > 1:
            step = min(steps - 1, round(index * (steps - 1) / (len(parts) - 1)))
        else:
            step = 0
        beats.append((part[:80], step))
    return tuple(beats)


def _phrase_ranges(body, phrase):
    at = body.find(phrase)
    if at < 0:
        return ()
    return ((at, at + len(phrase)),)


def _capture_snap(editor):
    return {
        "vertices": deepcopy(editor.vertices),
        "edges": deepcopy(editor.edges),
        "texts": deepcopy(editor.texts),
        "paint_verts": list(editor.paint_verts),
        "paint_edges": list(editor.paint_edges),
    }


def _snap_bounds(snap, zoom, texts=True):
    """World bounds of one picture, padded so vertex disks fit in a band."""
    pad = VERTEX_R / max(zoom, 0.25)
    xs = []
    ys = []
    for vertex in snap["vertices"]:
        xs.extend((float(vertex["x"]) - pad, float(vertex["x"]) + pad))
        ys.extend((float(vertex["y"]) - pad, float(vertex["y"]) + pad))
    if texts:
        for box in snap.get("texts") or ():
            half_w = float(box.get("w") or 0) / 2
            half_h = float(box.get("h") or 0) / 2
            xs.extend((float(box["x"]) - half_w, float(box["x"]) + half_w))
            ys.extend((float(box["y"]) - half_h, float(box["y"]) + half_h))
    if not xs:
        return None
    return min(xs), min(ys), max(xs), max(ys)


def _union_bounds(snaps):
    xs = []
    ys = []
    for snap in snaps:
        for vertex in snap["vertices"]:
            xs.append(float(vertex["x"]))
            ys.append(float(vertex["y"]))
        for box in snap.get("texts") or ():
            half_w = float(box.get("w") or 0) / 2
            half_h = float(box.get("h") or 0) / 2
            xs.extend((float(box["x"]) - half_w, float(box["x"]) + half_w))
            ys.extend((float(box["y"]) - half_h, float(box["y"]) + half_h))
    if not xs:
        return None
    return min(xs), min(ys), max(xs), max(ys)


def _display_lines(box):
    try:
        counted = box.count("1.0", "end-1c", "displaylines")
    except tk.TclError:
        return 1
    if not counted:
        return 1
    lines = counted[0] if isinstance(counted, tuple) else counted
    return max(1, int(lines) or 1)


def _shift_picture(picture, dx):
    for vertex in picture["vertices"]:
        vertex["x"] += dx
    for edge in picture["edges"]:
        if "loop_hx" in edge:
            edge["loop_hx"] += dx
    for box in picture["texts"]:
        box["x"] += dx
    for drawing in picture["drawings"]:
        if drawing.get("kind") == "stroke":
            drawing["points"] = [(x + dx, y) for x, y in drawing.get("points") or []]
