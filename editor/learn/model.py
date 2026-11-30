"""Chapter data for Learn Mode.

Edit this file for: the objects that store one chapter from West, and the
checks that keep a chapter file honest.

A chapter holds learnable items. Each item is a definition, theorem,
corollary, lemma, or proposition. It stores the statement, an optional proof,
and an animation script. The script is an ordered list of steps. A step says
how long to hold, which board actions to run, and which slices of the
statement to highlight.

This file does not open a window and does not touch the board. A later chunk
plays the script.

Board actions accumulate. remove_edge and remove_vertex delete those
objects from the picture. clear_board wipes the picture so a later step can
draw a different one. Names already used in the script stay used, so the new
picture needs new names.

Highlights do not accumulate, and they are not canvas actions. A step that
uses the span schema lists spans. Each span is a half-open character range
in the statement or the proof, a role (context or focus), a color group, and
the vertex and edge names that range refers to. The player paints from those
spans alone, so the words and the graph cannot drift. The context span is
the sentence being read: the player walks a yellow cursor through it, one
word at a time. A focus span is a phrase that names something on the graph.
Those words are blue, and the named vertices and edges are blue too, for the
whole step, including after the cursor has moved on. Blue covers yellow
where they overlap. The stored color group keeps one object in one group
while it stays in the picture. The player does not use that group as the
paint color. A later step that does not mention an object leaves it unpainted.

A step may set picture to an earlier step index. The board shown is the
picture after that earlier step, and the spans are painted on it. Picture
steps do not add vertices or edges.

An older step may still store highlight_ranges instead of spans. The player
keeps that path so a file can be migrated one chapter at a time. A script
does not mix the two.

An item may store proof_beats: phrases from the proof, each paired with a
step index. A beat's phrase has to occur in the proof, and its step has to
be one of the item's animation steps.

Coordinates are the board's world units. One grid square is GRID in
editor/widgets.py (50). Names in a script (ref, u, v, vertex) are local
names for that script. They are not the ids the board assigns at play time.
"""

from __future__ import annotations

import math
import re
from dataclasses import dataclass
from types import MappingProxyType
from typing import Any, Mapping


class LearnDataError(ValueError):
    """A chapter file or dict does not match the Learn Mode data model."""


ITEM_TYPES = ("definition", "theorem", "corollary", "lemma", "proposition")

# Ops the lesson player can run. Adding one here is how a later chapter
# draws, recolors, or deletes part of the picture.
CANVAS_OPS = (
    "add_vertex",
    "add_edge",
    "highlight_edges",
    "highlight_vertices",
    "clear_highlight",
    "set_label",
    "show_textbox",
    "set_vertex_fill",
    "remove_edge",
    "remove_vertex",
    "clear_board",
)

_IDENT = re.compile(r"[A-Za-z_][A-Za-z0-9_]*\Z")
_COLOR = re.compile(r"#[0-9A-Fa-f]{6}\Z")
_CLEAR_TARGETS = ("all", "edges", "vertices")

# highlight_edges, highlight_vertices, and clear_highlight are legacy canvas
# ops. A step with spans must not use them: the spans are the highlights.
HIGHLIGHT_OPS = ("highlight_edges", "highlight_vertices", "clear_highlight")

SPAN_SOURCES = ("statement", "proof")
SPAN_ROLES = ("context", "focus")
# One object in memory uses one group. Context is the light shade, focus the
# dark shade. Later groups are for a second object held at the same time.
COLOR_GROUPS = ("yellow", "orange", "green", "blue", "violet", "rose", "teal")

# (text background, graph stroke). Text colors stay light enough for black
# type. Graph strokes stay visible on the white board and on the night board.
HIGHLIGHT_SHADES = {
    "yellow": {"context": ("#FFF4B8", "#FFE14A"), "focus": ("#F0C84A", "#E39B00")},
    "orange": {"context": ("#FFE3C4", "#FFB15A"), "focus": ("#F5B06A", "#E07018")},
    "green": {"context": ("#DDF6DC", "#8FE09A"), "focus": ("#A8DCA8", "#2F9E4A")},
    "blue": {"context": ("#D9E7FF", "#8EBEFF"), "focus": ("#B3CFF8", "#3A74D4")},
    "violet": {"context": ("#F0E2FB", "#D7AEF5"), "focus": ("#D7B6EE", "#9448C8")},
    "rose": {"context": ("#FFE0EA", "#FF9BB8"), "focus": ("#F5B0C4", "#D4537E")},
    "teal": {"context": ("#D8F4F2", "#7EDCD4"), "focus": ("#A8E0DA", "#1F8F8A")},
}


def shade(group: str, role: str) -> tuple[str, str]:
    """Text background and graph stroke for one role of a color group."""
    return HIGHLIGHT_SHADES[group][role]


@dataclass(frozen=True)
class CanvasAction:
    """One board action inside a step. Extra fields live in `fields`."""

    op: str
    fields: Mapping[str, Any]

    def get(self, key: str, default: Any = None) -> Any:
        return self.fields.get(key, default)

    def to_dict(self) -> dict[str, Any]:
        data: dict[str, Any] = {"op": self.op}
        for key, value in self.fields.items():
            data[key] = list(value) if isinstance(value, tuple) else value
        return data


@dataclass(frozen=True)
class Span:
    """One highlighted phrase and the graph objects it names.

    source is "statement" or "proof". start:end is a half-open range in that
    text (the proof body, without a leading Proof label). role "context" is
    the light shade and role "focus" is the dark shade. group is the object
    the viewer is holding in mind.
    """

    source: str
    start: int
    end: int
    role: str
    group: str
    vertices: tuple[str, ...]
    edges: tuple[str, ...]

    def to_dict(self) -> dict[str, Any]:
        return {
            "source": self.source,
            "start": self.start,
            "end": self.end,
            "role": self.role,
            "group": self.group,
            "vertices": list(self.vertices),
            "edges": list(self.edges),
        }


@dataclass(frozen=True)
class AnimationStep:
    """One beat of a lesson.

    index is the 0-based position. Discrete playback can ignore duration_ms
    and advance by index. Timed playback holds the step for duration_ms.
    spans is the highlight source when the step uses the span schema.
    picture, when set, shows the board as it stood after that earlier step.
    """

    index: int
    duration_ms: int
    canvas_actions: tuple[CanvasAction, ...]
    highlight_ranges: tuple[tuple[int, int], ...]
    spans: tuple[Span, ...] = ()
    picture: int | None = None

    def highlighted_text(self, statement_text: str, proof_text: str | None = None) -> tuple[str, ...]:
        if self.spans:
            body = proof_body(proof_text)
            pieces = []
            for span in self.spans:
                source = statement_text if span.source == "statement" else body
                pieces.append(source[span.start:span.end])
            return tuple(pieces)
        return tuple(statement_text[start:end] for start, end in self.highlight_ranges)

    def to_dict(self) -> dict[str, Any]:
        data: dict[str, Any] = {
            "index": self.index,
            "duration_ms": self.duration_ms,
            "canvas_actions": [action.to_dict() for action in self.canvas_actions],
        }
        if self.spans:
            data["spans"] = [span.to_dict() for span in self.spans]
            if self.picture is not None:
                data["picture"] = self.picture
        else:
            data["highlight_ranges"] = [list(pair) for pair in self.highlight_ranges]
        return data


@dataclass(frozen=True)
class AnimationScript:
    steps: tuple[AnimationStep, ...]

    def to_dict(self) -> dict[str, Any]:
        return {"steps": [step.to_dict() for step in self.steps]}


@dataclass(frozen=True)
class LearnableItem:
    id: str
    type: str
    name: str
    statement_text: str
    proof_text: str | None
    animation_script: AnimationScript
    proof_beats: tuple[tuple[str, int], ...] = ()

    def to_dict(self) -> dict[str, Any]:
        data = {
            "id": self.id,
            "type": self.type,
            "name": self.name,
            "statement_text": self.statement_text,
            "proof_text": self.proof_text,
        }
        if self.proof_beats:
            data["proof_beats"] = [[phrase, step] for phrase, step in self.proof_beats]
        data["animation_script"] = self.animation_script.to_dict()
        return data


@dataclass(frozen=True)
class Chapter:
    number: int
    title: str
    items: tuple[LearnableItem, ...]

    def item_by_id(self, item_id: str) -> LearnableItem | None:
        for item in self.items:
            if item.id == item_id:
                return item
        return None

    def to_dict(self) -> dict[str, Any]:
        return {
            "number": self.number,
            "title": self.title,
            "items": [item.to_dict() for item in self.items],
        }


def chapter_from_dict(data: Any) -> Chapter:
    """Build a Chapter from a decoded JSON object. Raise LearnDataError."""
    loc = "chapter"
    _object(data, loc)
    _exact_keys(data, {"number", "title", "items"}, loc)
    number = _int(data["number"], f"{loc}.number", minimum=1)
    title = _nonempty_str(data["title"], f"{loc}.title")
    raw_items = data["items"]
    if not isinstance(raw_items, list):
        raise LearnDataError(f"{loc}.items: expected a list")
    items = tuple(
        _item_from_dict(raw, f"{loc}.items[{i}]") for i, raw in enumerate(raw_items)
    )
    seen: set[str] = set()
    for item in items:
        if item.id in seen:
            raise LearnDataError(f"{loc}.items: repeated id {item.id!r}")
        seen.add(item.id)
    return Chapter(number, title, items)


def proof_body(text: str | None) -> str:
    """Proof wording without a leading Proof label. The player adds its own."""
    body = (text or "").strip()
    for lead in ("Proof:", "Proof."):
        if body.startswith(lead):
            body = body[len(lead):].lstrip()
            break
    return body


def _item_from_dict(data: Any, loc: str) -> LearnableItem:
    _object(data, loc)
    _required_keys(
        data,
        {"id", "type", "name", "statement_text", "proof_text", "animation_script"},
        {"proof_beats"},
        loc,
    )
    item_id = _nonempty_str(data["id"], f"{loc}.id")
    item_type = data["type"]
    if item_type not in ITEM_TYPES:
        allowed = ", ".join(ITEM_TYPES)
        raise LearnDataError(f"{loc}.type: expected one of {allowed}")
    name = _nonempty_str(data["name"], f"{loc}.name")
    statement = _nonempty_str(data["statement_text"], f"{loc}.statement_text")
    proof = _optional_str(data["proof_text"], f"{loc}.proof_text")
    script = _script_from_dict(
        data["animation_script"], f"{loc}.animation_script", statement, proof,
    )
    beats = ()
    if "proof_beats" in data:
        beats = _beats_from_data(data["proof_beats"], proof, script, f"{loc}.proof_beats")
    script, beats = _keep_identity_steps(script, beats, statement, proof)
    return LearnableItem(item_id, item_type, name, statement, proof, script, beats)


# Ordinary prose keeps the split near 32 words already stored in the
# chapter. One equation may run to about 50 words. Splitting it at a
# comma or an operator leaves a slide that is only the formula.
_IDENTITY_WORDS = 50
_IDENTITY_MARK = re.compile(r"[=≤≥χ]")
_OPERATOR_TAIL = re.compile(r"[=+\-−–—≤≥]\s*$")
_CLAUSE_TAIL = re.compile(r"[,;]\s*$")
_MATH_TOKEN = re.compile(r"\d|[=+\-−–—≤≥^_()χκλΔ/<>]")


def _context_span(step):
    contexts = [span for span in step.spans if span.role == "context"]
    if len(contexts) != 1:
        return None
    return contexts[0]


def _identity_passage(text):
    """True when the passage is one formula, not a prose sentence that uses a symbol."""
    tokens = text.split()
    if len(tokens) < 4 or _IDENTITY_MARK.search(text) is None:
        return False
    mathy = sum(1 for token in tokens if _MATH_TOKEN.search(token))
    return mathy >= 3 and mathy * 4 >= len(tokens)


def _join_identity(previous, nxt, statement, body):
    """True when nxt continues one equation that previous split at a clause or operator."""
    if not previous.spans or not nxt.spans:
        return False
    if nxt.picture is not None:
        return False
    if any(action.op in {"clear_board", "remove_edge", "remove_vertex"} for action in nxt.canvas_actions):
        return False
    left = _context_span(previous)
    right = _context_span(nxt)
    if left is None or right is None or left.source != right.source:
        return False
    if right.start < left.end or right.start - left.end > 16:
        return False
    source = statement if left.source == "statement" else body
    gap = source[left.end:right.start]
    if re.search(r"[.?!]", gap):
        return False
    gap_words = gap.strip().lower()
    if gap_words and gap_words not in {"where", "and"}:
        return False
    joined = source[left.start:right.end]
    if len(joined.split()) > _IDENTITY_WORDS:
        return False
    tail = source[left.start:left.end].rstrip()
    if _OPERATOR_TAIL.search(tail):
        return not gap_words
    if _CLAUSE_TAIL.search(tail) and _identity_passage(joined):
        return True
    return False


def _merge_identity(group):
    """One step whose sentence is the union of the split equation."""
    first = group[0]
    actions = tuple(action for step in group for action in step.canvas_actions)
    contexts = []
    focuses = []
    for step in group:
        for span in step.spans:
            if span.role == "context":
                contexts.append(span)
            else:
                focuses.append(span)
    start = min(span.start for span in contexts)
    end = max(span.end for span in contexts)
    vertices = tuple(dict.fromkeys(name for span in contexts for name in span.vertices))
    edges = tuple(dict.fromkeys(name for span in contexts for name in span.edges))
    context = Span(contexts[0].source, start, end, "context", contexts[0].group, vertices, edges)
    spans = (context, *focuses)
    ranges = tuple((span.start, span.end) for span in spans)
    duration = max(step.duration_ms for step in group)
    return AnimationStep(first.index, duration, actions, ranges, spans, first.picture)


def _keep_identity_steps(script, beats, statement, proof):
    """Leave a single equation as one step, up to about 50 words.

    Ordinary prose keeps the shorter split already stored in the chapter.
    """
    steps = script.steps
    if len(steps) < 2 or not all(step.spans for step in steps):
        return script, beats
    body = proof_body(proof)
    groups = [[steps[0]]]
    for step in steps[1:]:
        if _join_identity(groups[-1][-1], step, statement, body):
            # The whole run, not only the latest pair, stays under the cap.
            trial = groups[-1] + [step]
            left = _context_span(trial[0])
            right = _context_span(trial[-1])
            source = statement if left.source == "statement" else body
            if len(source[left.start:right.end].split()) <= _IDENTITY_WORDS:
                groups[-1].append(step)
                continue
        groups.append([step])
    if all(len(group) == 1 for group in groups):
        return script, beats
    old_to_new = {}
    merged = []
    for new_index, group in enumerate(groups):
        for step in group:
            old_to_new[step.index] = new_index
        if len(group) == 1:
            step = group[0]
            picture = None if step.picture is None else old_to_new[step.picture]
            merged.append(AnimationStep(
                new_index, step.duration_ms, step.canvas_actions, step.highlight_ranges,
                step.spans, picture,
            ))
            continue
        step = _merge_identity(group)
        picture = None if step.picture is None else old_to_new[step.picture]
        merged.append(AnimationStep(
            new_index, step.duration_ms, step.canvas_actions,
            tuple((span.start, span.end) for span in step.spans),
            step.spans, picture,
        ))
    new_beats = tuple((phrase, old_to_new[index]) for phrase, index in beats)
    return AnimationScript(tuple(merged)), new_beats


def _beats_from_data(data: Any, proof: str | None, script: AnimationScript, loc: str) -> tuple[tuple[str, int], ...]:
    """Authored proof phrases. An empty list means the player splits the proof."""
    if not isinstance(data, list):
        raise LearnDataError(f"{loc}: expected a list of [phrase, step] pairs")
    if not data:
        return ()
    body = proof_body(proof)
    if not body:
        raise LearnDataError(f"{loc}: a proof beat needs proof text")
    steps = len(script.steps)
    if steps < 1:
        raise LearnDataError(f"{loc}: a proof beat needs an animation step")
    beats = []
    for index, pair in enumerate(data):
        pair_loc = f"{loc}[{index}]"
        if not isinstance(pair, (list, tuple)) or len(pair) != 2:
            raise LearnDataError(f"{pair_loc}: expected [phrase, step]")
        phrase = _nonempty_str(pair[0], f"{pair_loc}[0]")
        step = _int(pair[1], f"{pair_loc}[1]", minimum=0)
        if step >= steps:
            raise LearnDataError(f"{pair_loc}[1]: step {step} is past the last animation step {steps - 1}")
        if phrase not in body:
            raise LearnDataError(f"{pair_loc}: phrase is not in the proof")
        beats.append((phrase, step))
    return tuple(beats)


class _BoardSim:
    """Names introduced so far, and which of them are still on the board."""

    def __init__(self) -> None:
        self.refs: dict[str, str] = {}
        self.alive_v: set[str] = set()
        self.alive_e: set[str] = set()
        self.ends: dict[str, tuple[str, str]] = {}
        self.group_of: dict[str, str] = {}
        self.picture_groups: dict[int, dict[str, str]] = {}
        self.saved: dict[int, tuple[set[str], set[str], dict[str, str]]] = {}

    def snapshot(self) -> tuple[set[str], set[str], dict[str, str]]:
        return set(self.alive_v), set(self.alive_e), dict(self.group_of)

    def note(self, action: CanvasAction) -> None:
        op = action.op
        if op == "add_vertex":
            self.alive_v.add(action.get("ref"))
        elif op == "add_edge":
            ref = action.get("ref")
            self.alive_e.add(ref)
            self.ends[ref] = (action.get("u"), action.get("v"))
        elif op == "remove_edge":
            ref = action.get("edge")
            self.alive_e.discard(ref)
            self.ends.pop(ref, None)
        elif op == "remove_vertex":
            ref = action.get("vertex")
            self.alive_v.discard(ref)
            gone = [edge for edge, (u, v) in self.ends.items() if u == ref or v == ref]
            for edge in gone:
                self.alive_e.discard(edge)
                self.ends.pop(edge, None)
        elif op == "clear_board":
            self.alive_v.clear()
            self.alive_e.clear()
            self.ends.clear()
            self.group_of.clear()


def _script_from_dict(data: Any, loc: str, statement: str, proof: str | None) -> AnimationScript:
    _object(data, loc)
    _exact_keys(data, {"steps"}, loc)
    raw_steps = data["steps"]
    if not isinstance(raw_steps, list):
        raise LearnDataError(f"{loc}.steps: expected a list")
    sim = _BoardSim()
    proof_len = len(proof_body(proof))
    steps = tuple(
        _step_from_dict(raw, f"{loc}.steps[{i}]", i, statement, proof_len, sim)
        for i, raw in enumerate(raw_steps)
    )
    modes = {bool(step.spans) for step in steps}
    if len(modes) > 1:
        raise LearnDataError(f"{loc}.steps: a script uses spans on every step or on none")
    return AnimationScript(steps)


def _step_from_dict(
    data: Any,
    loc: str,
    position: int,
    statement: str,
    proof_len: int,
    sim: _BoardSim,
) -> AnimationStep:
    _object(data, loc)
    has_spans = "spans" in data
    if has_spans:
        _required_keys(
            data,
            {"index", "duration_ms", "canvas_actions", "spans"},
            {"picture"},
            loc,
        )
    else:
        _exact_keys(data, {"index", "duration_ms", "canvas_actions", "highlight_ranges"}, loc)
    index = _int(data["index"], f"{loc}.index", minimum=0)
    if index != position:
        raise LearnDataError(f"{loc}.index: expected {position}")
    duration = _int(data["duration_ms"], f"{loc}.duration_ms", minimum=0)
    picture = None
    if has_spans and "picture" in data:
        picture = _int(data["picture"], f"{loc}.picture", minimum=0)
        if picture >= index:
            raise LearnDataError(f"{loc}.picture: expected an earlier step")
        if picture not in sim.saved:
            raise LearnDataError(f"{loc}.picture: step {picture} is not a drawn step")
    raw_actions = data["canvas_actions"]
    if not isinstance(raw_actions, list):
        raise LearnDataError(f"{loc}.canvas_actions: expected a list")
    if picture is not None and raw_actions:
        raise LearnDataError(f"{loc}: a picture step has no canvas actions")
    actions = tuple(
        _action_from_dict(raw, f"{loc}.canvas_actions[{i}]", sim.refs)
        for i, raw in enumerate(raw_actions)
    )
    if has_spans:
        for action in actions:
            if action.op in HIGHLIGHT_OPS:
                raise LearnDataError(
                    f"{loc}: {action.op} is not used on a step with spans; put the highlight in spans"
                )
    for action in actions:
        sim.note(action)
    if has_spans:
        spans = _spans_from_data(
            data["spans"], f"{loc}.spans", statement, proof_len, sim, picture,
        )
        ranges = tuple((span.start, span.end) for span in spans)
        if picture is None:
            sim.saved[index] = sim.snapshot()
        return AnimationStep(index, duration, actions, ranges, spans, picture)
    ranges = _ranges(data["highlight_ranges"], f"{loc}.highlight_ranges", len(statement))
    if picture is None:
        sim.saved[index] = sim.snapshot()
    return AnimationStep(index, duration, actions, ranges)


def _spans_from_data(
    data: Any,
    loc: str,
    statement: str,
    proof_len: int,
    sim: _BoardSim,
    picture: int | None,
) -> tuple[Span, ...]:
    if not isinstance(data, list) or not data:
        raise LearnDataError(f"{loc}: expected a non-empty list of spans")
    if picture is None:
        alive_v, alive_e, group_of = sim.alive_v, sim.alive_e, sim.group_of
    else:
        alive_v, alive_e, group_of = sim.saved[picture]
    spans: list[Span] = []
    seen_role: set[tuple[str, str]] = set()
    ref_group: dict[str, str] = {}
    for i, raw in enumerate(data):
        span_loc = f"{loc}[{i}]"
        _object(raw, span_loc)
        _exact_keys(
            raw,
            {"source", "start", "end", "role", "group", "vertices", "edges"},
            span_loc,
        )
        source = raw["source"]
        if source not in SPAN_SOURCES:
            allowed = ", ".join(SPAN_SOURCES)
            raise LearnDataError(f"{span_loc}.source: expected one of {allowed}")
        limit = len(statement) if source == "statement" else proof_len
        if source == "proof" and proof_len == 0:
            raise LearnDataError(f"{span_loc}.source: this item has no proof text")
        start = _int(raw["start"], f"{span_loc}.start", minimum=0)
        end = _int(raw["end"], f"{span_loc}.end", minimum=0)
        if start >= end:
            raise LearnDataError(f"{span_loc}: start must be less than end")
        if end > limit:
            raise LearnDataError(f"{span_loc}: end {end} is past the {source} (length {limit})")
        role = raw["role"]
        if role not in SPAN_ROLES:
            allowed = ", ".join(SPAN_ROLES)
            raise LearnDataError(f"{span_loc}.role: expected one of {allowed}")
        group = raw["group"]
        if group not in COLOR_GROUPS:
            allowed = ", ".join(COLOR_GROUPS)
            raise LearnDataError(f"{span_loc}.group: expected one of {allowed}")
        # One context span is the sentence being read. A sentence may name
        # several graph objects, so more than one focus span may share a group.
        if role == "context":
            if (group, role) in seen_role:
                raise LearnDataError(f"{span_loc}: repeated {role} span for {group}")
            seen_role.add((group, role))
        vertices = _span_refs(raw["vertices"], f"{span_loc}.vertices", sim.refs, "vertex", alive_v)
        edges = _span_refs(raw["edges"], f"{span_loc}.edges", sim.refs, "edge", alive_e)
        if not vertices and not edges:
            raise LearnDataError(f"{span_loc}: a span names at least one vertex or edge")
        for ref in vertices + edges:
            previous = ref_group.get(ref)
            if previous is not None and previous != group:
                raise LearnDataError(f"{span_loc}: {ref} is already in group {previous}")
            ref_group[ref] = group
            sticky = group_of.get(ref)
            if sticky is None and picture is not None:
                sticky = sim.picture_groups.get(picture, {}).get(ref)
            if sticky is not None and sticky != group:
                raise LearnDataError(
                    f"{span_loc}: {ref} stays in group {sticky} while it remains in the picture"
                )
        spans.append(Span(source, start, end, role, group, vertices, edges))
    contexts = [span for span in spans if span.role == "context"]
    if not contexts:
        raise LearnDataError(f"{loc}: a step has a context span for the sentence being read")
    sentence = max(contexts, key=lambda span: (span.end - span.start, -span.start))
    for span in spans:
        if span.source != sentence.source:
            raise LearnDataError(f"{loc}: every span in a step reads the same text")
        if span.start < sentence.start or span.end > sentence.end:
            raise LearnDataError(f"{loc}: a span falls outside the sentence being read")
    if picture is None:
        for ref, group in ref_group.items():
            group_of[ref] = group
    else:
        bucket = sim.picture_groups.setdefault(picture, {})
        for ref, group in ref_group.items():
            bucket[ref] = group
    return tuple(spans)


def _span_refs(
    data: Any,
    loc: str,
    refs: dict[str, str],
    kind: str,
    alive: set[str],
) -> tuple[str, ...]:
    if not isinstance(data, list):
        raise LearnDataError(f"{loc}: expected a list of names")
    out = []
    seen = set()
    for i, raw in enumerate(data):
        name = _known(refs, _ident(raw, f"{loc}[{i}]"), kind, f"{loc}[{i}]")
        if name not in alive:
            raise LearnDataError(f"{loc}[{i}]: {name} is not on the board at this step")
        if name not in seen:
            seen.add(name)
            out.append(name)
    return tuple(out)


def _action_from_dict(data: Any, loc: str, refs: dict[str, str]) -> CanvasAction:
    _object(data, loc)
    if "op" not in data:
        raise LearnDataError(f"{loc}: missing op")
    op = data["op"]
    if op not in CANVAS_OPS:
        allowed = ", ".join(CANVAS_OPS)
        raise LearnDataError(f"{loc}: unknown op {op!r}. Expected one of {allowed}")
    if op == "add_vertex":
        fields = _take(data, loc, required=("ref", "x", "y"), optional=("label",))
        ref = _ident(fields["ref"], f"{loc}.ref")
        _introduce(refs, ref, "vertex", loc)
        stored = {
            "ref": ref,
            "x": _number(fields["x"], f"{loc}.x"),
            "y": _number(fields["y"], f"{loc}.y"),
        }
        if "label" in fields:
            stored["label"] = _str(fields["label"], f"{loc}.label")
        return _action(op, stored)
    if op == "add_edge":
        fields = _take(data, loc, required=("ref", "u", "v"), optional=("directed",))
        ref = _ident(fields["ref"], f"{loc}.ref")
        u = _known(refs, _ident(fields["u"], f"{loc}.u"), "vertex", f"{loc}.u")
        v = _known(refs, _ident(fields["v"], f"{loc}.v"), "vertex", f"{loc}.v")
        _introduce(refs, ref, "edge", loc)
        directed = False
        if "directed" in fields:
            directed = _bool(fields["directed"], f"{loc}.directed")
        return _action(op, {"ref": ref, "u": u, "v": v, "directed": directed})
    if op == "highlight_edges":
        fields = _take(data, loc, required=("edges",), optional=("color",))
        edges = _ref_list(fields["edges"], f"{loc}.edges", refs, "edge")
        stored: dict[str, Any] = {"edges": edges}
        if "color" in fields:
            stored["color"] = _color(fields["color"], f"{loc}.color")
        return _action(op, stored)
    if op == "highlight_vertices":
        fields = _take(data, loc, required=("vertices",), optional=("color",))
        vertices = _ref_list(fields["vertices"], f"{loc}.vertices", refs, "vertex")
        stored = {"vertices": vertices}
        if "color" in fields:
            stored["color"] = _color(fields["color"], f"{loc}.color")
        return _action(op, stored)
    if op == "clear_highlight":
        fields = _take(data, loc, required=(), optional=("target",))
        target = "all"
        if "target" in fields:
            target = fields["target"]
            if target not in _CLEAR_TARGETS:
                allowed = ", ".join(_CLEAR_TARGETS)
                raise LearnDataError(f"{loc}.target: expected one of {allowed}")
        stored = {} if target == "all" else {"target": target}
        return _action(op, stored)
    if op == "set_label":
        fields = _take(data, loc, required=("vertex", "label"), optional=())
        vertex = _known(refs, _ident(fields["vertex"], f"{loc}.vertex"), "vertex", f"{loc}.vertex")
        return _action(op, {"vertex": vertex, "label": _str(fields["label"], f"{loc}.label")})
    if op == "show_textbox":
        fields = _take(data, loc, required=("ref", "text"), optional=("x", "y"))
        ref = _ident(fields["ref"], f"{loc}.ref")
        text = _nonempty_str(fields["text"], f"{loc}.text")
        if ref in refs and refs[ref] != "textbox":
            raise LearnDataError(f"{loc}.ref: {ref!r} is already {_a(refs[ref])} {refs[ref]}")
        refs[ref] = "textbox"
        stored = {"ref": ref, "text": text}
        has_x = "x" in fields
        has_y = "y" in fields
        if has_x != has_y:
            raise LearnDataError(f"{loc}: x and y must be given together")
        if has_x:
            stored["x"] = _number(fields["x"], f"{loc}.x")
            stored["y"] = _number(fields["y"], f"{loc}.y")
        return _action(op, stored)
    if op == "set_vertex_fill":
        fields = _take(data, loc, required=("vertex", "color"), optional=())
        vertex = _known(refs, _ident(fields["vertex"], f"{loc}.vertex"), "vertex", f"{loc}.vertex")
        color = fields["color"]
        if color is None:
            return _action(op, {"vertex": vertex, "color": None})
        return _action(op, {"vertex": vertex, "color": _color(color, f"{loc}.color")})
    if op == "remove_edge":
        fields = _take(data, loc, required=("edge",), optional=())
        edge = _known(refs, _ident(fields["edge"], f"{loc}.edge"), "edge", f"{loc}.edge")
        return _action(op, {"edge": edge})
    if op == "remove_vertex":
        fields = _take(data, loc, required=("vertex",), optional=())
        vertex = _known(refs, _ident(fields["vertex"], f"{loc}.vertex"), "vertex", f"{loc}.vertex")
        return _action(op, {"vertex": vertex})
    if op == "clear_board":
        _take(data, loc, required=(), optional=())
        return _action(op, {})
    raise LearnDataError(f"{loc}: op {op!r} has no parser")


def _action(op: str, fields: dict[str, Any]) -> CanvasAction:
    return CanvasAction(op, MappingProxyType(fields))


def _ranges(data: Any, loc: str, statement_len: int) -> tuple[tuple[int, int], ...]:
    if not isinstance(data, list):
        raise LearnDataError(f"{loc}: expected a list of [start, end] pairs")
    ranges = []
    for i, pair in enumerate(data):
        pair_loc = f"{loc}[{i}]"
        if not isinstance(pair, (list, tuple)) or len(pair) != 2:
            raise LearnDataError(f"{pair_loc}: expected [start, end]")
        start = _int(pair[0], f"{pair_loc}[0]", minimum=0)
        end = _int(pair[1], f"{pair_loc}[1]", minimum=0)
        if start >= end:
            raise LearnDataError(f"{pair_loc}: start must be less than end")
        if end > statement_len:
            raise LearnDataError(
                f"{pair_loc}: end {end} is past the statement (length {statement_len})"
            )
        ranges.append((start, end))
    return tuple(ranges)


def _introduce(refs: dict[str, str], ref: str, kind: str, loc: str) -> None:
    if ref in refs:
        raise LearnDataError(f"{loc}: ref {ref!r} is already {_a(refs[ref])} {refs[ref]}")
    refs[ref] = kind


def _known(refs: dict[str, str], ref: str, kind: str, loc: str) -> str:
    got = refs.get(ref)
    if got is None:
        raise LearnDataError(f"{loc}: unknown ref {ref!r}")
    if got != kind:
        raise LearnDataError(f"{loc}: {ref!r} is {_a(got)} {got}, expected {_a(kind)} {kind}")
    return ref


def _a(word: str) -> str:
    return "an" if word[:1].lower() in "aeiou" else "a"


def _ref_list(data: Any, loc: str, refs: dict[str, str], kind: str) -> tuple[str, ...]:
    if not isinstance(data, list) or not data:
        raise LearnDataError(f"{loc}: expected a non-empty list of names")
    out = []
    for i, raw in enumerate(data):
        out.append(_known(refs, _ident(raw, f"{loc}[{i}]"), kind, f"{loc}[{i}]"))
    return tuple(out)


def _take(data: Mapping[str, Any], loc: str, required: tuple[str, ...], optional: tuple[str, ...]) -> dict[str, Any]:
    allowed = {"op", *required, *optional}
    unknown = sorted(set(data) - allowed)
    if unknown:
        raise LearnDataError(f"{loc}: unknown fields {', '.join(unknown)}")
    missing = [key for key in required if key not in data]
    if missing:
        raise LearnDataError(f"{loc}: missing {', '.join(missing)}")
    return dict(data)


def _object(data: Any, loc: str) -> None:
    if not isinstance(data, dict):
        raise LearnDataError(f"{loc}: expected an object")


def _exact_keys(data: Mapping[str, Any], keys: set[str], loc: str) -> None:
    _required_keys(data, keys, set(), loc)


def _required_keys(data: Mapping[str, Any], required: set[str], optional: set[str], loc: str) -> None:
    missing = sorted(required - set(data))
    unknown = sorted(set(data) - required - optional)
    if missing:
        raise LearnDataError(f"{loc}: missing {', '.join(missing)}")
    if unknown:
        raise LearnDataError(f"{loc}: unknown fields {', '.join(unknown)}")


def _ident(value: Any, loc: str) -> str:
    text = _nonempty_str(value, loc)
    if _IDENT.fullmatch(text) is None:
        raise LearnDataError(f"{loc}: {text!r} is not a name like v1 or left_end")
    return text


def _str(value: Any, loc: str) -> str:
    if not isinstance(value, str):
        raise LearnDataError(f"{loc}: expected text")
    return value


def _nonempty_str(value: Any, loc: str) -> str:
    text = _str(value, loc)
    if text.strip() == "":
        raise LearnDataError(f"{loc}: expected non-empty text")
    return text


def _optional_str(value: Any, loc: str) -> str | None:
    if value is None:
        return None
    text = _str(value, loc)
    if text.strip() == "":
        return None
    return text


def _bool(value: Any, loc: str) -> bool:
    if not isinstance(value, bool):
        raise LearnDataError(f"{loc}: expected true or false")
    return value


def _int(value: Any, loc: str, minimum: int | None = None) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise LearnDataError(f"{loc}: expected an integer")
    if minimum is not None and value < minimum:
        raise LearnDataError(f"{loc}: expected an integer >= {minimum}")
    return value


def _number(value: Any, loc: str) -> int | float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise LearnDataError(f"{loc}: expected a number")
    if isinstance(value, float):
        if not math.isfinite(value):
            raise LearnDataError(f"{loc}: expected a finite number")
        if value.is_integer():
            return int(value)
    return value


def _color(value: Any, loc: str) -> str:
    if not isinstance(value, str) or _COLOR.fullmatch(value) is None:
        raise LearnDataError(f"{loc}: expected a color like #e6c200")
    return value
