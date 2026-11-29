"""What a Learn Mode phrase points at.

The yellow read-along cursor is not one of these colors. A phrase stays
uncolored until the cursor enters it. Then the phrase and the matching
graph objects take the color below. One hex is the text chip and the
graph stroke. White type sits on the chip. Each hex stays readable on the
white page, on the night canvas, and next to the yellow cursor.

Vertex, and a set of vertices, is dark blue. An edge, path, walk, trail,
or cycle is green: a path or a cycle is drawn as its edges, and the
endpoints stay uncolored unless a phrase names them as vertices.

Other phrases that name a different object get their own color, so two
mentions in one sentence do not look the same:

- tree, forest: olive
- matching: purple
- face: orange
- cut, bond, bridge: crimson
- component: magenta
- flow: cyan

A block or other subgraph is green when the phrase is backed by edges, and
blue when it is backed only by vertices.
"""

from __future__ import annotations

import re
from dataclasses import dataclass


# Text chip and graph stroke. White type on the chip.
COLORS = {
    "vertex": "#2A62D0",
    "edge": "#0E7A32",
    "tree": "#5A7800",
    "matching": "#8450DC",
    "face": "#C25404",
    "cut": "#D02040",
    "component": "#C21878",
    "flow": "#00809A",
}

MENTION_INK = "#ffffff"

# Edge-like categories draw edges. Vertex draws vertices.
# When one phrase names two edge-like objects, the more specific one
# colors the shared edges. A path or a cycle stays in "edge".
_EDGE_RANK = ("flow", "face", "matching", "cut", "component", "tree", "edge")

# Across a whole step, a later phrase may upgrade a shared object and may
# not paint over it with a broader one. Cut and bond and bridge sit above
# a component, which sits above a tree, a matching, a face, or a flow.
# Those sit above an ordinary edge, path, walk, trail, or cycle.
# A vertex named as a vertex stays dark blue.
_STEP_RANK = {
    "cut": 40,
    "component": 30,
    "tree": 20,
    "matching": 20,
    "face": 20,
    "flow": 20,
    "edge": 10,
    "vertex": 10,
}

_KEYWORDS = (
    ("flow", re.compile(r"\bflows?\b", re.I)),
    ("face", re.compile(r"\bfaces?\b", re.I)),
    ("matching", re.compile(r"\bmatchings?\b", re.I)),
    ("component", re.compile(r"\bcomponents?\b", re.I)),
    ("tree", re.compile(r"\btrees?\b|\bforests?\b", re.I)),
    ("edge", re.compile(
        r"\bpaths?\b|\bwalks?\b|\btrails?\b|\bcycles?\b|\bcircuits?\b|"
        r"\bchords?\b|\bloops?\b|\bfactors?\b|\btriangles?\b|\bears?\b|"
        r"\bedges?\b",
        re.I,
    )),
    ("vertex", re.compile(
        r"\bvertices\b|\bvertex\b|\bdegrees?\b|\bneighbors?\b|\bneighbours?\b",
        re.I,
    )),
    ("cut", re.compile(
        r"\bseparating sets?\b|\bvertex[-\s]cuts?\b|\bedge[-\s]cuts?\b",
        re.I,
    )),
)


def cursor_reached(cursor: int, start: int) -> bool:
    """True once the read-along cursor has entered the phrase."""
    return cursor > start


def outranks(proposed: str, previous: str, kind: str) -> bool:
    """True when a later phrase may replace the color already on this object.

    A broader phrase does not repaint a more specific one. On a vertex, dark
    blue stays once a phrase has named that vertex as a vertex.
    """
    if kind == "vertex":
        if previous == "vertex":
            return False
        if proposed == "vertex":
            return True
    return _STEP_RANK.get(proposed, 0) > _STEP_RANK.get(previous, 0)


def color_category(color: str | None) -> str | None:
    """The object name for a chip hex, or None when the color is not one of ours."""
    if not color:
        return None
    wanted = str(color).lower()
    for name, hex_color in COLORS.items():
        if hex_color.lower() == wanted:
            return name
    return None


@dataclass(frozen=True)
class Mention:
    """How one focus phrase is colored.

    slices are half-open ranges inside the phrase, each with a category.
    A single-object phrase is one slice covering the whole phrase.
    vertices and edges are the refs to paint; the color fields are None
    when that side stays neutral.
    """

    category: str
    slices: tuple[tuple[int, int, str], ...]
    vertices: tuple[str, ...]
    edges: tuple[str, ...]
    vertex_color: str | None
    edge_color: str | None


def mention_for(phrase: str, vertices, edges) -> Mention:
    """Classify one focus phrase and choose which of its refs light up."""
    vertices = tuple(vertices or ())
    edges = tuple(edges or ())
    forced = _compound(phrase, vertices, edges)
    if forced is not None:
        slices = ((0, len(phrase), forced),)
        return _paint(forced, slices, vertices, edges, single=True)
    found = _keyword_hits(phrase, vertices, edges)
    if not found:
        found = ((0, len(phrase), _fallback(phrase, vertices, edges)),)
        return _paint(found[0][2], found, vertices, edges, single=True)
    categories = list(dict.fromkeys(cat for _a, _b, cat in found))
    if len(categories) == 1:
        cat = categories[0]
        slices = ((0, len(phrase), cat),)
        return _paint(cat, slices, vertices, edges, single=True)
    return _paint(categories[-1], found, vertices, edges, single=False)


def _paint(category, slices, vertices, edges, single) -> Mention:
    slices = tuple(slices)
    if single:
        if category == "vertex":
            return Mention(category, slices, vertices, (), COLORS["vertex"], None)
        if edges:
            return Mention(category, slices, (), edges, None, COLORS[category])
        return Mention(category, slices, vertices, (), COLORS[category], None)
    # Several objects in one phrase. Vertices named as vertices are blue.
    # Shared edges take the more specific object, so a matching stays purple
    # when the same phrase also says "edges".
    kinds = list(dict.fromkeys(cat for _a, _b, cat in slices))
    edge_kinds = [cat for cat in kinds if cat != "vertex"]
    v_refs: tuple[str, ...] = ()
    e_refs: tuple[str, ...] = ()
    v_color = None
    e_color = None
    if "vertex" in kinds and vertices:
        v_refs = vertices
        v_color = COLORS["vertex"]
    winner = _best_edge(edge_kinds)
    if winner and edges:
        e_refs = edges
        e_color = COLORS[winner]
    elif winner and not edges and not v_refs and vertices:
        v_refs = vertices
        v_color = COLORS[winner]
    label = kinds[0] if len(kinds) == 1 else "mixed"
    return Mention(label, slices, v_refs, e_refs, v_color, e_color)


def _best_edge(kinds) -> str | None:
    for category in _EDGE_RANK:
        if category in kinds:
            return category
    return None


def _compound(phrase: str, vertices, edges) -> str | None:
    """One object, even when the wording borrows a second noun."""
    if re.search(r"\bcut[-\s]?vertices\b|\bcut[-\s]?vertex\b", phrase, re.I):
        return "vertex"
    if re.search(r"\bcut[-\s]?edges?\b|\bbonds?\b|\bbridges?\b", phrase, re.I):
        return "cut"
    if re.search(r"\bcuts?\b", phrase, re.I):
        return "cut"
    if re.search(r"\bflows?\b", phrase, re.I):
        return "flow"
    if re.search(r"\bface\s+vertices\b|\bvertices\s+of\s+each\s+face\b", phrase, re.I):
        return "vertex"
    if re.search(r"\bvertex\s+for\s+each\s+face\b", phrase, re.I):
        return "vertex"
    if re.search(r"\bmatchings?\s+edges?\b", phrase, re.I):
        return "matching"
    # A path is a run of edges, including a tree path or an n-vertex path.
    if re.search(r"\b(?:tree|forest|vertex|edge)\s+paths?\b", phrase, re.I):
        return "edge"
    if re.search(r"\bblocks?\b|\bsubgraphs?\b", phrase, re.I):
        return "edge" if edges else "vertex"
    if _leaf_noun(phrase):
        return "vertex"
    return None


def _leaf_noun(phrase: str) -> bool:
    """'leaf' as a vertex, not the verb in 'the edge leaves'."""
    words = re.findall(r"[A-Za-z0-9]+", phrase.lower())
    if not words or len(words) > 3:
        return False
    if not any(word in {"leaf", "leaves"} for word in words):
        return False
    blocked = {
        "edge", "edges", "path", "paths", "cycle", "cycles", "walk", "walks",
        "component", "components", "tree", "trees", "forest", "forests",
        "matching", "face", "faces",
    }
    return not any(word in blocked for word in words)


def _keyword_hits(phrase, vertices, edges):
    found = []
    for category, pattern in _KEYWORDS:
        for match in pattern.finditer(phrase):
            found.append((match.start(), match.end(), category))
    if re.search(r"\bblocks?\b|\bsubgraphs?\b", phrase, re.I):
        cat = "edge" if edges else "vertex"
        for match in re.finditer(r"\bblocks?\b|\bsubgraphs?\b", phrase, re.I):
            found.append((match.start(), match.end(), cat))
    found.sort(key=lambda item: (item[0], -(item[1] - item[0])))
    kept = []
    last = -1
    for start, end, category in found:
        if start < last:
            continue
        kept.append((start, end, category))
        last = end
    return tuple(kept)


def _fallback(phrase: str, vertices, edges) -> str:
    """A name, a list of names, or a clause with no object noun."""
    tokens = re.findall(r"[A-Za-z0-9]+", phrase)
    vnames = {name.lower() for name in vertices}
    enames = {name.lower() for name in edges}

    def edge_token(token: str) -> bool:
        low = token.lower()
        if low in enames:
            return True
        for cut in range(1, len(low)):
            if low[:cut] in vnames and low[cut:] in vnames:
                return True
        return False

    def vertex_token(token: str) -> bool:
        return token.lower() in vnames

    if tokens and any(edge_token(token) for token in tokens) and not any(
        vertex_token(token) and not edge_token(token) for token in tokens
    ):
        return "edge"
    if tokens and any(vertex_token(token) for token in tokens):
        return "vertex"
    if edges and not vertices:
        return "edge"
    if vertices and not edges:
        return "vertex"
    if edges:
        return "edge"
    return "vertex"
