"""Build the Chapter 4 quiz bank.

Run from the repository root:

    python3 quiz_mode/tools/build_ch4.py
"""

from __future__ import annotations

import math
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from quiz_mode.tools.emit import Bank, V, cycle_edges, edge, path_edges  # noqa: E402
from quiz_mode.tools.invariants import CHECKERS  # noqa: E402

POOL = [
    "loop",
    "chord",
    "digraph",
    "matching",
    "cover",
    "flow",
    "planar",
    "directed",
    "negative",
    "conjecture",
    "isolated",
    "weight",
    "proper",
    "multiple",
    "color",
    "bridge",
]


def _fit(prompt, blanks):
    if prompt.count("____") == len(blanks):
        return prompt
    return "Fill " + " ".join(["____"] * len(blanks)) + "."


# Short hard prompts whose blank count matches. One hint word when the statement is short.
HARD = {
    "c4s1-harary-even": "When ____, the distance is ____, namely ____.",
    "c4s1-cube-compute": "Fill ____ ____ ____.",
    "c4s2-drop-one": "____ changes it by ____ and affects ____.",
    "c4s2-expansion-proof": "Fill ____ ____ ____.",
    "c4s2-four": "Fill ____ ____ ____.",
    "c4s2-global-from-local": "Fill ____ ____ ____.",
    "c4s2-nonadjacent": "____ needs xy ____, else ____ remain.",
    "c4s2-two-k": "A ____ orientation makes the graph ____ via each ____.",
    "c4s2-whitney": "On ____, ____ means two ____.",
    "c4s2-delete": "Keep at least ____ and ____ for ____.",
    "c4s2-digraph-kappa": "Fill ____ ____ ____.",
    "c4s2-expansion": "From a ____ graph, add ____, and the ____ keeps that connectivity.",
    "c4s2-fan": "An ____ meets U at the ____ and paths ____.",
    "c4s2-global-edge": "On ____, minimize ____ over ____.",
    "c4s2-internal": "Fill ____ ____ ____.",
    "c4s2-line": "Fill ____ ____ ____.",
    "c4s2-strong-or": "A ____ directs ____ and is ____.",
    "c4s2-subdivision": "____ inserts a ____ on ____.",
    "c4s2-delete-compute": "Fill ____ ____ ____.",
    "c4s2-global-edge-compute": "Fill ____ ____ ____.",
    "c4s3-already": "The ____ shows X is ____ from the ____.",
    "c4s3-backward": "Go ____ and the update ____ on an ____.",
    "c4s3-cycles": "Cancel a ____ that sends flow ____ along ____.",
    "c4s3-dual-proof": "Value is ____ out of the ____, at most the ____.",
    "c4s3-from-flow": "Use ____ to get ____ paths and a ____.",
    "c4s3-from-menger": "For ____, use ____ of each ____.",
    "c4s3-network-build": "Fill ____ ____ ____.",
    "c4s3-not-maximum": "It is ____, yet another flow has ____, so compare each ____.",
    "c4s3-rational": "____ terminate; reals use a ____ set and a ____.",
    "c4s3-split": "Join ____ by ____ at each ____.",
    "c4s3-augment": "Each ____ stays under capacity, backward edges carry ____, on an ____.",
    "c4s3-baseball": "X is ____ when slack beats the ____, using ____.",
    "c4s3-contention": "X is ____ with ____ wins after the ____.",
    "c4s3-cut-example": "Vertices ____ give ____ on that ____.",
    "c4s3-cut": "Put the ____, add capacities ____, and that sum is the ____.",
    "c4s3-feasible": "Stay in ____, match ____, off the ____.",
    "c4s3-integral-max": "From ____ capacities, the flow is ____ and a ____.",
    "c4s3-label": "Grow the ____, then the ____, from the ____.",
    "c4s3-maximal": "Call it ____ unless another flow has a ____ while dominating this ____.",
    "c4s3-network": "Fill ____ ____ ____.",
    "c4s3-paths": "Sum unit flows on ____, as many as the ____, when capacities are ____.",
    "c4s3-raise": "A path of ____ raises the value ____ while ____.",
    "c4s3-setflow": "____ sums flow ____ and f-(U) sums flow ____.",
    "c4s3-two-values": "Fill ____ ____ ____.",
    "c4s3-value-formula": "Count flow ____ minus flow ____ at the ____.",
    "c4s3-cut-example-compute": "Fill ____ ____ ____.",
    "c4s3-dual-compute": "Fill ____ ____ ____.",
    "c4s3-integral-max-compute": "Fill ____ ____ ____.",
    "c4s3-iterations-compute": "Fill ____ ____ ____.",
    "c4s3-mfmc-compute": "Fill ____ ____ ____.",
    "c4s3-net-compute": "Fill ____ ____ ____.",
    "c4s3-paths-compute": "Fill ____ ____ ____.",
    "c4s3-two-values-compute": "Fill ____ ____ ____.",
}


def add_text(bank, kind, stem, section, lecture, source, term, statement, easy, medium, hard_prompt, hard, cited=None):
    hard_prompt = HARD.get(stem, hard_prompt)
    hard_prompt = _fit(hard_prompt, hard)
    if len(hard) <= len(medium):
        bank.errors.append(f"{stem} hard should have more blanks than medium")
        return
    bank.add_text(
        stem=stem,
        section=section,
        lecture=lecture,
        qtype=kind,
        source=source,
        term=term,
        statement=statement,
        easy_blank=easy,
        medium_blanks=list(medium),
        hard_prompt=hard_prompt,
        hard_blanks=list(hard),
        pool=POOL,
        cited=cited,
    )


def add_formula(
    bank,
    stem,
    section,
    lecture,
    source,
    term,
    statement,
    easy,
    medium,
    hard_prompt,
    hard,
    compute_statement,
    compute_easy,
    compute_medium,
    compute_hard_prompt,
    compute_hard,
    cited=None,
):
    hard_prompt = HARD.get(stem, hard_prompt)
    compute_hard_prompt = HARD.get(f"{stem}-compute", compute_hard_prompt)
    hard_prompt = _fit(hard_prompt, hard)
    compute_hard_prompt = _fit(compute_hard_prompt, compute_hard)
    if len(hard) <= len(medium) or len(compute_hard) <= len(compute_medium):
        bank.errors.append(f"{stem} hard should have more blanks than medium")
        return
    bank.add_formula(
        stem=stem,
        section=section,
        lecture=lecture,
        source=source,
        term=term,
        statement=statement,
        easy_blank=easy,
        medium_blanks=list(medium),
        hard_prompt=hard_prompt,
        hard_blanks=list(hard),
        pool=POOL,
        compute_statement=compute_statement,
        compute_easy=compute_easy,
        compute_medium=list(compute_medium),
        compute_hard_prompt=compute_hard_prompt,
        compute_hard_blanks=list(compute_hard),
        compute_pool=POOL,
        cited=cited,
    )


def add_ident(bank, stem, section, lecture, source, term, target, quads):
    names = ("easy", "medium", "hard", "extreme")
    levels = {}
    try:
        for name, quad in zip(names, quads):
            prompt, vertices, edges, reason, marked, built, board = quad
            spec = {
                "prompt": prompt,
                "vertices": vertices,
                "edges": edges,
                "reason": reason,
                "target": target,
            }
            question = {"graph": {"vertices": vertices, "edges": edges}}
            if marked:
                spec["marked"] = marked
                question["marked"] = marked
            if built:
                spec["built"] = built
                question["built"] = built
            if board:
                spec["board"] = board
            spec["expect"] = CHECKERS[term](question)
            levels[name] = spec
        bank.add_ident(
            stem=stem,
            section=section,
            lecture=lecture,
            source=source,
            term=term,
            levels=levels,
        )
    except Exception as exc:  # noqa: BLE001 - surface every identification failure
        bank.errors.append(f"{stem}: {exc}")


def circle(names, radius, cx=0, cy=0):
    verts = []
    count = len(names)
    for index, name in enumerate(names):
        angle = -math.pi / 2 + 2 * math.pi * index / count
        verts.append(V(name, round(cx + radius * math.cos(angle)), round(cy + radius * math.sin(angle))))
    return verts


def clique(names, cx, cy, radius=100):
    return circle(names, radius, cx, cy), [edge(a, b) for i, a in enumerate(names) for b in names[i + 1 :]]


def prompts(easy, term):
    medium = easy.replace("Identify ", "Find ").replace("Click ", "Find ")
    return [easy, medium, f"{term}.", "."]


def arc(u, v, eid, capacity, flow):
    return {
        "id": eid,
        "u": u,
        "v": v,
        "directed": True,
        "capacity": capacity,
        "flow": flow,
        "label": f"{flow}/{capacity}",
    }


def cap_arc(u, v, eid, capacity):
    return arc(u, v, eid, capacity, 0)


def direct(u, v, eid=None):
    if eid is None:
        eid = f"{u}>{v}"
    return {"id": eid, "u": u, "v": v, "directed": True}


# ---------------------------------------------------------------------------
# Text banks
# ---------------------------------------------------------------------------

def section_41_text(bank):
    s, lec = "4.1", 17
    rows = [
        ("c4s1-separating", "Definition 17.1", "Separating set",
         "A separating set, or vertex cut, is a set of vertices whose deletion leaves more than one component.",
         "separating set", ("separating set", "more than one component"),
         "A ____, also called a ____, leaves ____.",
         ("separating set", "vertex cut", "more than one component")),
        ("c4s1-connectivity", "Definition 17.1", "Connectivity",
         "The connectivity kappa(G) is the minimum size of a vertex set S such that G - S is disconnected or has only one vertex, and G is k-connected when that number is at least k.",
         "k-connected", ("kappa(G)", "k-connected"),
         "____ is that minimum size, the deletion leaves the graph ____, and ____ means the number is at least k.",
         ("kappa(G)", "disconnected or has only one vertex", "k-connected")),
        ("c4s1-deletion", "Definition 17.1", "Cut-vertex",
         "For a set S of vertices, G - S is the subgraph induced by the vertices that remain, and a cut-vertex is a vertex whose deletion increases the number of components.",
         "cut-vertex", ("G - S", "cut-vertex"),
         "____ keeps the ____, and a ____ increases the number of components.",
         ("G - S", "subgraph induced by the vertices that remain", "cut-vertex")),
        ("c4s1-harary-even", "Definition 17.7", "Even Harary graph",
         "When k = 2r is even, the Harary graph joins i and j exactly when the circular distance is an integer from 1 through r.",
         "circular distance", ("even", "circular distance"),
         "The case ____ uses circular distance ____.",
         ("2r is even", "circular distance", "1 through r")),
        ("c4s1-harary-half", "Definition 17.7", "Even-order Harary graph",
         "When k is odd and n is even, the Harary graph is the even graph on those vertices plus the edges that join i to i + n/2.",
         "i + n/2", ("odd and n is even", "i + n/2"),
         "____ adds the edges ____ to ____.",
         ("odd and n is even", "i + n/2", "the even graph")),
        ("c4s1-harary-odd", "Definition 17.7", "Odd Harary graph",
         "When k and n are both odd and h = (n - 1)/2, the Harary graph is the previous even graph plus the edges that join i to i + h for every i from 0 through h.",
         "both odd", ("both odd", "i + h"),
         "____ uses h = ____ and adds ____.",
         ("both odd", "(n - 1)/2", "i + h")),
        ("c4s1-disconnecting", "Definition 17.14", "Disconnecting set",
         "A disconnecting set of edges is a set F of edges such that G - F has more than one component.",
         "disconnecting set", ("disconnecting set", "more than one component"),
         "A ____ of ____ leaves ____.",
         ("disconnecting set", "edges", "more than one component")),
        ("c4s1-edge-connectivity", "Definition 17.14", "Edge-connectivity",
         "When the graph has at least two vertices, the edge-connectivity kappa'(G) is the minimum size of a disconnecting set.",
         "kappa'(G)", ("at least two vertices", "kappa'(G)"),
         "____ is required before ____ is the minimum size of a ____.",
         ("at least two vertices", "kappa'(G)", "disconnecting set")),
        ("c4s1-k-edge", "Definition 17.14", "k-edge-connected",
         "A graph is k-edge-connected when every disconnecting set has at least k edges.",
         "k-edge-connected", ("k-edge-connected", "at least k edges"),
         "____ means every ____ has ____.",
         ("k-edge-connected", "disconnecting set", "at least k edges")),
        ("c4s1-bracket", "Definition 17.14", "Bracket",
         "For vertex sets S and T, the bracket [S, T] is the set of edges with one end in S and the other end in T.",
         "[S, T]", ("[S, T]", "one end in S"),
         "____ collects edges with ____ and the ____.",
         ("[S, T]", "one end in S", "other end in T")),
        ("c4s1-edge-cut", "Definition 17.14", "Edge cut",
         "An edge cut is the bracket of S and the complement of S, where S is a nonempty set of vertices and S is not the entire vertex set.",
         "edge cut", ("edge cut", "nonempty"),
         "An ____ is the bracket of S and ____, and S is ____.",
         ("edge cut", "the complement of S", "nonempty")),
        ("c4s1-dipole", "Definition 17.7", "3-dipole",
         "The 3-dipole is the loopless graph on two vertices joined by three parallel edges.",
         "three parallel edges", ("3-dipole", "three parallel edges"),
         "The ____ has ____ joined by ____.",
         ("3-dipole", "two vertices", "three parallel edges")),
        ("c4s1-bond", "Definition 17.24", "Bond",
         "A bond is a minimal nonempty edge cut, so no proper nonempty subset of it is an edge cut.",
         "bond", ("bond", "minimal nonempty edge cut"),
         "A ____ is a ____, so no ____ of it is an edge cut.",
         ("bond", "minimal nonempty edge cut", "proper nonempty subset")),
        ("c4s1-block", "Definition 17.27", "Block",
         "A block of a graph is a maximal connected subgraph that has no cut-vertex of itself.",
         "block", ("block", "cut-vertex"),
         "A ____ is a ____ with no ____ of itself.",
         ("block", "maximal connected subgraph", "cut-vertex")),
        ("c4s1-block-kinds", "Proposition 17.29", "Block kinds",
         "The blocks of a loopless graph are its isolated vertices, its cut-edges, its blocks on two vertices formed by at least two parallel edges, and its maximal 2-connected subgraphs.",
         "cut-edges", ("isolated vertices", "cut-edges"),
         "The list is ____, ____, and ____.",
         ("isolated vertices", "cut-edges", "maximal 2-connected subgraphs")),
    ]
    for row in rows:
        add_text(bank, "definition", *row[:8], section=s, lecture=lec) if False else add_text(
            bank, "definition", row[0], s, lec, row[1], row[2], row[3], row[4], row[5], row[6], row[7]
        )

    formulas = [
        ("c4s1-order", "Remark 17.2", "Order bound",
         "The connectivity kappa(G) is at most n(G) - 1, and if two vertices are nonadjacent then kappa(G) is at most n(G) - 2.",
         "n(G) - 1", ("n(G) - 1", "nonadjacent"),
         "kappa is ____, and ____ vertices force ____.",
         ("n(G) - 1", "nonadjacent", "n(G) - 2"),
         "A graph on 6 vertices has connectivity at most 5, and if it has two nonadjacent vertices then its connectivity is at most 4.",
         "at most 5", ("at most 5", "at most 4"),
         "On ____ the connectivity is ____, and a ____ pair forces ____.",
         ("6 vertices", "at most 5", "nonadjacent", "at most 4")),
        ("c4s1-complete", "Example 17.3", "Complete connectivity",
         "The complete graph on n vertices has connectivity n - 1.",
         "n - 1", ("complete graph", "n - 1"),
         "A ____ on ____ has connectivity ____.",
         ("complete graph", "n vertices", "n - 1"),
         "The complete graph on 5 vertices has connectivity 4.",
         "connectivity 4", ("5 vertices", "connectivity 4"),
         "____ on ____ has ____.",
         ("The complete graph", "5 vertices", "connectivity 4")),
        ("c4s1-bipartite", "Example 17.3", "Bipartite connectivity",
         "The complete bipartite graph with part sizes m and n has connectivity equal to the minimum of m and n.",
         "minimum of m and n", ("complete bipartite", "minimum of m and n"),
         "A ____ with ____ has connectivity ____.",
         ("complete bipartite", "part sizes m and n", "minimum of m and n"),
         "The complete bipartite graph K3,3 has connectivity 3, so it is 3-connected and not 4-connected.",
         "connectivity 3", ("K3,3", "connectivity 3"),
         "____ has ____ and is ____.",
         ("K3,3", "connectivity 3", "not 4-connected")),
        ("c4s1-cube", "Example 17.4", "Cube connectivity",
         "The k-dimensional cube has connectivity k for every k at least 0.",
         "connectivity k", ("k-dimensional cube", "connectivity k"),
         "The ____ has ____ for every k ____.",
         ("k-dimensional cube", "connectivity k", "at least 0"),
         "The 3-dimensional cube has connectivity 3.",
         "connectivity 3", ("3-dimensional cube", "connectivity 3"),
         "Supply ____ ____ ____.",
         ("3-dimensional", "cube", "connectivity 3")),
        ("c4s1-degree", "Proposition 17.6", "Degree bound",
         "For every graph, the connectivity is at most the minimum degree, so a k-connected graph on n vertices has at least ceil(kn/2) edges.",
         "minimum degree", ("minimum degree", "ceil(kn/2)"),
         "Connectivity is ____, so a ____ graph has at least ____ edges.",
         ("at most the minimum degree", "k-connected", "ceil(kn/2)"),
         "A 3-connected graph on 5 vertices has at least 8 edges.",
         "8 edges", ("3-connected", "8 edges"),
         "A ____ graph on ____ has at least ____.",
         ("3-connected", "5 vertices", "8 edges")),
        ("c4s1-harary-size", "Lemma 17.8", "Harary degree",
         "If 2 is at most k and k is less than n, the Harary graph has minimum degree k and ceil(kn/2) edges, and when k and n are both odd the vertex h has degree k + 1.",
         "minimum degree k", ("minimum degree k", "ceil(kn/2)"),
         "The degree is ____, the size is ____, and h has ____.",
         ("minimum degree k", "ceil(kn/2)", "degree k + 1"),
         "The Harary graph H5,9 has minimum degree 5 and 23 edges, and its vertex h has degree 6.",
         "23 edges", ("minimum degree 5", "23 edges"),
         "____ has ____ and ____, and h has ____.",
         ("H5,9", "minimum degree 5", "23 edges", "degree 6")),
        ("c4s1-harary-kappa", "Theorem 17.10", "Harary connectivity",
         "If 2 is at most k and k is less than n, then the Harary graph has connectivity k and it has the fewest edges among k-connected graphs on n vertices.",
         "connectivity k", ("connectivity k", "fewest edges"),
         "____ gives ____ and the ____.",
         ("2 is at most k", "connectivity k", "fewest edges"),
         "The Harary graph H4,7 has connectivity 4.",
         "connectivity 4", ("H4,7", "connectivity 4"),
         "The ____ ____ has ____.",
         ("Harary graph", "H4,7", "connectivity 4")),
        ("c4s1-whitney", "Theorem 17.16", "Whitney inequality",
         "For every loopless graph on at least two vertices, the connectivity is at most the edge-connectivity, which is at most the minimum degree.",
         "edge-connectivity", ("loopless graph", "edge-connectivity"),
         "A ____ has connectivity at most ____ and that is at most ____.",
         ("loopless graph", "the edge-connectivity", "the minimum degree"),
         "In a loopless graph of minimum degree 3 on at least two vertices, the edge-connectivity is at most 3.",
         "at most 3", ("minimum degree 3", "at most 3"),
         "A loopless graph of ____ has ____ ____.",
         ("minimum degree 3", "edge-connectivity", "at most 3")),
        ("c4s1-examples", "Example 17.18", "Whitney examples",
         "Two disjoint copies of K_m have connectivity 0 and kappa' equal to 0, with minimum degree m - 1, while two copies of K_m that share one vertex have connectivity 1 and have both kappa' and the minimum degree equal to m - 1. Separately, some loopless graph has those three numbers equal to 1, 2, and 3 in that order, and no minimum edge cut isolates a vertex.",
         "connectivity 0", ("connectivity 0", "connectivity 1"),
         "Disjoint copies have ____ and ____, while a shared vertex gives ____.",
         ("connectivity 0", "kappa' equal to 0", "connectivity 1"),
         "Two disjoint copies of K4 have connectivity 0 and kappa' equal to 0, with minimum degree 3, while two copies of K4 that share one vertex have connectivity 1, kappa' equal to 3, and minimum degree 3.",
         "connectivity 0", ("connectivity 0", "connectivity 1"),
         "Disjoint copies of ____ have ____, and a shared vertex gives ____ and ____.",
         ("K4", "connectivity 0", "connectivity 1", "kappa' equal to 3")),
        ("c4s1-cubic", "Theorem 17.20", "Cubic connectivity",
         "A loopless 3-regular graph other than the 3-dipole has connectivity equal to its edge-connectivity.",
         "edge-connectivity", ("3-regular", "edge-connectivity"),
         "A ____ ____ graph other than the ____ has connectivity equal to its ____.",
         ("loopless", "3-regular", "3-dipole", "edge-connectivity"),
         "The complete graph K4 is simple and 3-regular, so its connectivity and its edge-connectivity are equal and both equal 3.",
         "both equal 3", ("K4", "both equal 3"),
         "____ is ____, so the two numbers ____.",
         ("K4", "3-regular", "both equal 3")),
        ("c4s1-leaving", "Proposition 17.22", "Edges leaving a set",
         "For every set S of vertices, the number of edges leaving S equals the degree sum of S minus twice the number of edges inside S.",
         "twice", ("leaving S", "twice"),
         "Edges ____ equal the ____ minus ____ the inside edges.",
         ("leaving S", "degree sum of S", "twice"),
         "If a set S has degree sum 10 and contains 3 edges, then 4 edges leave S.",
         "4 edges", ("degree sum 10", "4 edges"),
         "Degree sum ____ and ____ inside leave ____.",
         ("10", "3 edges", "4 edges")),
        ("c4s1-shore", "Corollary 17.23", "Shore size",
         "If a simple graph has a nonempty proper vertex set with fewer than delta edges leaving it, then that set has more than delta vertices.",
         "more than delta", ("simple graph", "more than delta"),
         "In a ____, ____ edges leaving force ____ vertices.",
         ("simple graph", "fewer than delta", "more than delta"),
         "If a simple graph of minimum degree 3 has a nonempty proper set with fewer than 3 edges leaving it, then that set has more than 3 vertices.",
         "more than 3", ("minimum degree 3", "more than 3"),
         "Minimum degree ____, ____ edges leaving, hence ____ vertices.",
         ("3", "fewer than 3", "more than 3")),
        ("c4s1-five", "Example 17.28", "Five blocks",
         "The block example has five blocks: three copies of K2, one copy of K3, and one copy of K4 minus an edge.",
         "five blocks", ("five blocks", "K4 minus an edge"),
         "There are ____, among them ____ and ____.",
         ("five blocks", "three copies of K2", "K4 minus an edge"),
         "That block example has exactly 5 blocks.",
         "5 blocks", ("block example", "5 blocks"),
         "The ____ has ____ ____.",
         ("block example", "exactly 5", "blocks")),
    ]
    for row in formulas:
        add_formula(bank, row[0], s, lec, row[1], row[2], row[3], row[4], row[5], row[6], row[7], row[8], row[9], row[10], row[11], row[12])

    concepts = [
        ("c4s1-one-vertex", "Remark 17.2", "One vertex",
         "The empty set shows that the connectivity of K1 is 0, and multiple edges never change the connectivity.",
         "K1", ("K1", "multiple edges"),
         "The ____ gives ____ connectivity 0, and ____ do not change it.",
         ("empty set", "K1", "multiple edges"), None),
        ("c4s1-part-argument", "Example 17.3", "Part argument",
         "In a complete bipartite graph, deleting the smaller part leaves an independent set, and every disconnecting vertex set contains one entire part.",
         "smaller part", ("smaller part", "entire part"),
         "Deleting the ____ leaves an ____, and a separating set contains an ____.",
         ("smaller part", "independent set", "entire part"), None),
        ("c4s1-cube-copy", "Example 17.4", "Cube copies",
         "For k at least 2 the cube is two copies of the previous cube joined by a perfect matching, and every separating set has at least k vertices.",
         "perfect matching", ("two copies", "perfect matching"),
         "The cube is ____ joined by a ____, so a separating set has ____ vertices.",
         ("two copies", "perfect matching", "at least k"), None),
        ("c4s1-degree-gap", "Proposition 17.6", "Degree gap",
         "The neighbors of a minimum-degree vertex form a set whose deletion disconnects the graph or leaves one vertex, but two disjoint copies of K_m have minimum degree m - 1 and connectivity 0.",
         "connectivity 0", ("minimum-degree vertex", "connectivity 0"),
         "Deleting the neighbors of a ____ disconnects the graph or leaves one vertex, yet the gap example has degree ____ and ____.",
         ("minimum-degree vertex", "m - 1", "connectivity 0"), None),
        ("c4s1-arc", "Lemma 17.9", "Arc lemma",
         "Deleting fewer than k vertices from the even Harary graph leaves it connected, and the odd cases are finished by added edges that join the two surviving runs.",
         "surviving runs", ("even Harary graph", "surviving runs"),
         "____ vertices stay connected in the ____, and odd cases use the ____.",
         ("fewer than k", "even Harary graph", "surviving runs"), None),
        ("c4s1-range", "Pitfall 17.11", "Harary range",
         "Harary's connectivity claim fails for k = 1 when n is at least 4, because that Harary graph is disconnected and a connected graph on n vertices needs at least n - 1 edges.",
         "disconnected", ("k = 1", "n - 1"),
         "The claim fails for ____, the graph is ____, and connectedness needs ____ edges.",
         ("k = 1", "disconnected", "n - 1"), None),
        ("c4s1-odd-cases", "Remark 17.12", "Odd cases",
         "West proves the even Harary case and leaves the odd case as an exercise that treats only even order, while these notes prove every parity.",
         "every parity", ("even order", "every parity"),
         "West proves the ____, the exercise treats only ____, and these notes prove ____.",
         ("even Harary case", "even order", "every parity"), None),
        ("c4s1-shrink", "Remark 17.13", "Exact cut size",
         "If the graph has a separating set smaller than k and k is less than the number of vertices, then it has a separating set of size exactly k - 1.",
         "k - 1", ("smaller than k", "k - 1"),
         "A ____ that is ____ can be enlarged to size ____.",
         ("separating set", "smaller than k", "k - 1"), None),
        ("c4s1-minimal", "Proposition 17.15", "Minimal disconnecting set",
         "Every minimal disconnecting set is an edge cut, but adding one extra edge can leave a disconnecting set outside that class.",
         "edge cut", ("minimal disconnecting set", "outside that class"),
         "A ____ is an edge cut, but ____ can leave a set ____.",
         ("minimal disconnecting set", "one extra edge", "outside that class"), None),
        ("c4s1-whitney-proof", "Remark 17.17", "Whitney cases",
         "Whitney's inequality needs only a loopless graph: fully joined shores give a cut of at least n - 1 edges, and a nonadjacent pair across the cut yields a separating set no larger than the cut.",
         "loopless", ("loopless", "n - 1"),
         "____ graphs suffice: ____ shores give at least n - 1 edges, and a nonadjacent pair gives a ____.",
         ("loopless", "fully joined", "separating set"), None),
        ("c4s1-isolate", "Proposition 17.19", "Isolating cut",
         "For a graph on at least two vertices, the edge-connectivity is less than the minimum degree exactly when no minimum edge cut isolates a vertex.",
         "isolates a vertex", ("less than the minimum degree", "isolates a vertex"),
         "On ____, edge-connectivity ____ exactly when no minimum edge cut ____.",
         ("at least two vertices", "less than the minimum degree", "isolates a vertex"), None),
        ("c4s1-dipole-gap", "Pitfall 17.21", "Dipole exception",
         "Every loopless 3-regular graph other than the 3-dipole has equal connectivity and edge-connectivity, while that exception has connectivity 1 and edge-connectivity 3.",
         "connectivity 1", ("3-dipole", "connectivity 1"),
         "Outside the ____, a ____ graph has equal numbers, but the exception has ____ and ____.",
         ("3-dipole", "3-regular", "connectivity 1", "edge-connectivity 3"), None),
        ("c4s1-shores", "Corollary 17.23", "Both shores",
         "When the edge-connectivity is less than the minimum degree, both shores of every minimum edge cut have more vertices than that degree.",
         "both shores", ("minimum degree", "both shores"),
         "If ____ is smaller, then ____ have ____.",
         ("edge-connectivity", "both shores", "more vertices than that degree"), None),
        ("c4s1-bond-two", "Proposition 17.25", "Bond components",
         "In a connected graph, an edge cut is a bond exactly when deleting it leaves two components.",
         "two components", ("bond", "two components"),
         "In a ____, a ____ leaves ____.",
         ("connected graph", "bond", "two components"), None),
        ("c4s1-block-edge", "Proposition 17.29", "Block or cut-edge",
         "A block on at least three vertices is 2-connected, and a single edge is a block exactly when that edge is a cut-edge.",
         "cut-edge", ("2-connected", "cut-edge"),
         "A block on ____ is ____, and a single edge is a block exactly when it is a ____.",
         ("at least three vertices", "2-connected", "cut-edge"),
         "Two or more parallel edges on two vertices form a block that is neither a cut-edge nor 2-connected."),
        ("c4s1-share", "Proposition 17.31", "One shared vertex",
         "Two distinct blocks share at most one vertex, and the two triangles of a bowtie share a cut-vertex.",
         "bowtie", ("at most one vertex", "cut-vertex"),
         "____ share ____, and a ____ shows a shared cut-vertex.",
         ("distinct blocks", "at most one vertex", "bowtie"), None),
        ("c4s1-partition", "Corollary 17.32", "Edge partition",
         "The blocks of a loopless graph partition the edges, and a vertex that lies in two blocks is a cut-vertex.",
         "partition the edges", ("partition the edges", "cut-vertex"),
         "In a ____ the blocks ____, and a vertex in ____ is a cut-vertex.",
         ("loopless graph", "partition the edges", "two blocks"), None),
    ]
    for row in concepts:
        add_text(bank, "concept", row[0], s, lec, row[1], row[2], row[3], row[4], row[5], row[6], row[7], cited=row[8])


def section_42_text(bank):
    s, lec = "4.2", 18
    rows = [
        ("c4s2-internal", "Definition 18.17", "Internally disjoint",
         "Two paths are internally disjoint when they share no internal vertex.",
         "internal vertex", ("internally disjoint", "internal vertex"),
         "Paths are ____ when they share no ____.",
         ("internally disjoint", "no internal vertex", "paths"), None),
        ("c4s2-subdivision", "Definition 18.4", "Subdivision",
         "Subdividing an edge uv replaces that edge by a path through a new vertex w from u to v.",
         "new vertex", ("Subdividing", "new vertex"),
         "____ an edge replaces it by a path through a ____ from u to v.",
         ("Subdividing", "new vertex", "uv"), None),
        ("c4s2-ear", "Definition 18.6", "Ear",
         "An ear is a maximal path whose internal vertices have degree 2 in the graph.",
         "degree 2", ("ear", "degree 2"),
         "An ____ is a ____ whose internal vertices have ____.",
         ("ear", "maximal path", "degree 2"), None),
        ("c4s2-ear-dec", "Definition 18.6", "Ear decomposition",
         "An ear decomposition starts with a cycle, and each later path has two distinct endpoints in the graph already built and has its internal vertices outside that graph.",
         "two distinct endpoints", ("cycle", "two distinct endpoints"),
         "The decomposition starts with a ____, and each later path has ____ with internal vertices ____.",
         ("cycle", "two distinct endpoints", "outside that graph"),
         "West's literal wording admits a pendant edge. These notes require both endpoints to lie in the graph already built."),
        ("c4s2-closed-ear", "Definition 18.10", "Closed ear",
         "A closed ear is a cycle that shares exactly one vertex with the graph already built.",
         "exactly one vertex", ("closed ear", "exactly one vertex"),
         "A ____ is a ____ sharing ____ with the graph already built.",
         ("closed ear", "cycle", "exactly one vertex"), None),
        ("c4s2-closed-dec", "Definition 18.10", "Closed-ear decomposition",
         "A closed-ear decomposition starts with a cycle, and each later piece is an open ear or a closed ear.",
         "open ear", ("cycle", "closed ear"),
         "It starts with a ____, and each later piece is an ____ or a ____.",
         ("cycle", "open ear", "closed ear"), None),
        ("c4s2-digraph-sep", "Definition 18.12", "Digraph separating set",
         "A separating set of a digraph is a vertex set whose deletion leaves a digraph that is not strongly connected.",
         "strongly connected", ("separating set", "strongly connected"),
         "A ____ of a digraph leaves a digraph that is not ____ after ____.",
         ("separating set", "deletion", "strongly connected"), None),
        ("c4s2-digraph-kappa", "Definition 18.12", "Digraph connectivity",
         "The connectivity of a digraph is the minimum size of a vertex set S such that deleting S leaves a digraph that is not strong or has only one vertex.",
         "only one vertex", ("not strong", "only one vertex"),
         "Digraph connectivity uses a set that leaves the digraph ____ or with ____.",
         ("not strong", "only one vertex", "minimum size"), None),
        ("c4s2-digraph-edge", "Definition 18.12", "Digraph edge-connectivity",
         "The edge-connectivity of a digraph is the minimum number of edges leaving a nonempty proper vertex set, and the digraph is k-edge-connected when every such set sends out at least k edges.",
         "k-edge-connected", ("nonempty proper vertex set", "k-edge-connected"),
         "Count edges ____ a ____; ____ means every such set sends out at least k.",
         ("leaving", "nonempty proper vertex set", "k-edge-connected"), None),
        ("c4s2-strong-or", "Theorem 18.15", "Strong orientation",
         "A strong orientation assigns a direction to every edge so that the resulting digraph is strongly connected.",
         "strongly connected", ("strong orientation", "strongly connected"),
         "A ____ directs every edge and the result is ____.",
         ("strong orientation", "every edge", "strongly connected"), None),
        ("c4s2-local-cut", "Definition 18.17", "Local cut",
         "An x,y-cut is a set of vertices, containing neither x nor y, whose deletion leaves no x,y-path, and the local connectivity is the minimum size of such a set.",
         "neither x nor y", ("x,y-cut", "neither x nor y"),
         "An ____ contains ____ and its deletion leaves no ____.",
         ("x,y-cut", "neither x nor y", "x,y-path"), None),
        ("c4s2-lambda", "Definition 18.17", "Path packing",
         "The path number lambda(x, y) is the maximum number of pairwise internally disjoint x,y-paths.",
         "internally disjoint", ("lambda(x, y)", "internally disjoint"),
         "____ counts pairwise ____ ____.",
         ("lambda(x, y)", "internally disjoint", "x,y-paths"), None),
        ("c4s2-xy-path", "Definition 18.17", "Bipartition path",
         "An X,Y-path has its first vertex in X, its last vertex in Y, and no other vertex in X or in Y.",
         "last vertex in Y", ("X,Y-path", "last vertex in Y"),
         "An ____ starts in X, ends with its ____, and has ____ in X or Y.",
         ("X,Y-path", "last vertex in Y", "no other vertex"), None),
        ("c4s2-edge-local", "Definition 18.21", "Local edge numbers",
         "The number lambda'(x, y) is the maximum number of pairwise edge-disjoint x,y-paths, and kappa'(x, y) is the minimum number of edges whose deletion leaves no x,y-path.",
         "edge-disjoint", ("lambda'(x, y)", "kappa'(x, y)"),
         "____ counts ____ paths, and ____ is the minimum number of edges that hit every x,y-path.",
         ("lambda'(x, y)", "edge-disjoint", "kappa'(x, y)"), None),
        ("c4s2-line", "Definition 18.21", "Line graph",
         "The line graph has a vertex for each edge of G, and two of those vertices are adjacent when the corresponding edges share an endpoint.",
         "share an endpoint", ("line graph", "share an endpoint"),
         "The ____ has a vertex per edge, and adjacency means the edges ____.",
         ("line graph", "each edge", "share an endpoint"), None),
        ("c4s2-fan", "Definition 18.27", "Fan",
         "An x,U-fan is a set of paths that start at x and end in U, that meet U only at the last vertex, and any two of which share only x.",
         "share only x", ("x,U-fan", "share only x"),
         "An ____ ends in U, meets U only at the last vertex, and the paths ____.",
         ("x,U-fan", "last vertex", "share only x"), None),
    ]
    for row in rows:
        add_text(bank, "definition", row[0], s, lec, row[1], row[2], row[3], row[4], row[5], row[6], row[7], cited=row[8])

    formulas = [
        ("c4s2-expansion", "Lemma 18.2", "Expansion Lemma",
         "If G is k-connected and a new vertex is given at least k neighbors in G, then the enlarged graph keeps that connectivity.",
         "k neighbors", ("k-connected", "k neighbors"),
         "A ____ graph plus ____ yields an ____ that stays k-connected.",
         ("k-connected", "at least k neighbors", "enlarged graph"),
         "A cycle on 4 vertices is 2-connected, and a new vertex with at least 2 neighbors keeps the connectivity from falling.",
         "at least 2", ("2-connected", "at least 2"),
         "A cycle on ____ is ____, and ____ neighbors preserve that connectivity.",
         ("4 vertices", "2-connected", "at least 2"), None),
        ("c4s2-local-ineq", "Definition 18.17", "Local inequality",
         "When x and y are nonadjacent, the local connectivity kappa(x, y) is at least the path number lambda(x, y).",
         "nonadjacent", ("nonadjacent", "lambda(x, y)"),
         "If x and y are ____, then ____ is at least ____.",
         ("nonadjacent", "kappa(x, y)", "lambda(x, y)"),
         "If xy is not an edge and there are 2 internally disjoint x,y-paths, then kappa(x, y) is at least 2.",
         "at least 2", ("not an edge", "at least 2"),
         "With ____ and ____ internally disjoint paths, kappa(x, y) is ____.",
         ("not an edge", "2", "at least 2"), None),
        ("c4s2-menger", "Theorem 18.19", "Menger",
         "If x and y are distinct and nonadjacent, then kappa(x, y) equals lambda(x, y).",
         "equals lambda(x, y)", ("nonadjacent", "equals lambda(x, y)"),
         "Distinct ____ vertices have kappa(x, y) ____ ____.",
         ("nonadjacent", "equals", "lambda(x, y)"),
         "On the 5-cycle, two nonadjacent vertices have kappa and lambda both equal to 2.",
         "equal to 2", ("nonadjacent", "equal to 2"),
         "On the ____, a ____ pair has both numbers ____.",
         ("5-cycle", "nonadjacent", "equal to 2"), None),
        ("c4s2-edge-menger", "Theorem 18.22", "Edge Menger",
         "For distinct vertices x and y of a graph or a digraph, kappa'(x, y) equals lambda'(x, y).",
         "lambda'(x, y)", ("graph or a digraph", "lambda'(x, y)"),
         "In a ____, ____ equals ____.",
         ("graph or a digraph", "kappa'(x, y)", "lambda'(x, y)"),
         "In K4 every vertex has degree 3, and two vertices have 3 edge-disjoint paths, so both local edge numbers equal 3.",
         "equal 3", ("degree 3", "equal 3"),
         "In ____ the degree is ____ and both local edge numbers ____.",
         ("K4", "degree 3", "equal 3"), None),
        ("c4s2-delete", "Lemma 18.24", "Edge deletion",
         "For every edge xy, kappa(G) - 1 is at most kappa(G - xy), and kappa(G - xy) is at most kappa(G).",
         "kappa(G) - 1", ("kappa(G) - 1", "at most kappa(G)"),
         "Deleting xy leaves connectivity at least ____ and ____.",
         ("kappa(G) - 1", "at most kappa(G)", "every edge"),
         "The connectivity of K4 is 3, and deleting one edge leaves connectivity 2.",
         "connectivity 2", ("connectivity of K4 is 3", "connectivity 2"),
         "Supply ____ ____ ____.",
         ("K4", "3", "connectivity 2"), None),
        ("c4s2-global-edge", "Theorem 18.25", "Global edge-connectivity",
         "For a graph or a digraph on at least two vertices, the edge-connectivity equals the minimum of lambda'(x, y) over distinct vertices x and y.",
         "lambda'(x, y)", ("at least two vertices", "lambda'(x, y)"),
         "On ____, edge-connectivity equals the minimum of ____.",
         ("at least two vertices", "lambda'(x, y)", "distinct vertices"),
         "A path on 3 vertices has edge-connectivity 1, which equals the minimum of lambda' over its vertex pairs.",
         "edge-connectivity 1", ("3 vertices", "edge-connectivity 1"),
         "A path on ____ has ____, matching the minimum of lambda'.",
         ("3 vertices", "edge-connectivity 1", "lambda'"), None),
        ("c4s2-global-vertex", "Theorem 18.25", "Global connectivity",
         "For a simple graph, the connectivity equals the minimum of lambda(x, y) over distinct vertices x and y.",
         "simple graph", ("simple graph", "lambda(x, y)"),
         "In a ____, connectivity equals the minimum of ____ over ____.",
         ("simple graph", "lambda(x, y)", "distinct vertices"),
         "The 5-cycle is simple and has connectivity 2, so the minimum of lambda(x, y) is 2.",
         "is 2", ("connectivity 2", "is 2"),
         "The ____ has ____, so the minimum of lambda ____.",
         ("5-cycle", "connectivity 2", "is 2"),
         "The equality can fail for a multigraph whose underlying simple graph is complete. The 3-dipole has lambda 3 and connectivity 1."),
        ("c4s2-leave", "Remark 18.13", "Leaving edges",
         "A graph or a digraph is k-edge-connected exactly when every nonempty proper vertex set has at least k edges leaving it.",
         "at least k", ("k-edge-connected", "at least k"),
         "____ means every ____ has ____ edges leaving it.",
         ("k-edge-connected", "nonempty proper vertex set", "at least k"),
         "A tree on 4 vertices is not 2-edge-connected, because some nonempty proper vertex set has only 1 edge leaving it.",
         "only 1 edge", ("not 2-edge-connected", "only 1 edge"),
         "A tree on ____ is ____ because some set has ____ leaving it.",
         ("4 vertices", "not 2-edge-connected", "only 1 edge"), None),
        ("c4s2-fan-lemma", "Theorem 18.28", "Fan Lemma",
         "A graph is k-connected exactly when it has at least k + 1 vertices and every vertex x has an x,U-fan of size k whenever U has at least k vertices other than x.",
         "k + 1", ("k + 1", "size k"),
         "k-connected means at least ____ vertices and a fan of ____ into every U of ____.",
         ("k + 1", "size k", "at least k"),
         "The 5-cycle is 2-connected and has 5 vertices, so every vertex has a fan of size 2 into every set of 2 other vertices.",
         "size 2", ("2-connected", "size 2"),
         "The ____ is ____ on 5 vertices and therefore has fans of ____.",
         ("5-cycle", "2-connected", "size 2"), None),
    ]
    for row in formulas:
        add_formula(
            bank, row[0], s, lec, row[1], row[2], row[3], row[4], row[5], row[6], row[7],
            row[8], row[9], row[10], row[11], row[12], cited=row[13],
        )

    concepts = [
        ("c4s2-whitney", "Theorem 18.1", "Whitney characterization",
         "A graph on at least 3 vertices is 2-connected exactly when every two vertices are joined by two internally disjoint paths.",
         "internally disjoint paths", ("at least 3 vertices", "internally disjoint paths"),
         "On ____, 2-connected means every two vertices have two ____.",
         ("at least 3 vertices", "2-connected", "internally disjoint paths"), None),
        ("c4s2-expansion-proof", "Lemma 18.2", "Expansion cases",
         "If the new vertex lies in a separating set, the rest of that set separates the old graph, and if the new vertex keeps a neighbor outside the set, the set has at least k vertices.",
         "at least k", ("separating set", "at least k"),
         "A ____ that contains the new vertex separates the old graph, and otherwise the set has ____ vertices.",
         ("separating set", "at least k", "neighbor"), None),
        ("c4s2-four", "Theorem 18.3", "Four conditions",
         "For a graph on at least 3 vertices, being 2-connected, having two internally disjoint paths between every pair, having a cycle through every pair of vertices, and having a cycle through every pair of edges are equivalent.",
         "pair of edges", ("2-connected", "pair of edges"),
         "The four equivalents are ____, internally disjoint paths, a cycle through every vertex pair, and a cycle through every ____.",
         ("2-connected", "pair of edges", "at least 3 vertices"), None),
        ("c4s2-subdivide-keep", "Corollary 18.5", "Subdivision keeps connectivity",
         "Subdividing an edge preserves the property of being 2-connected.",
         "2-connected", ("Subdividing", "2-connected"),
         "____ ____ preserves being ____.",
         ("Subdividing", "an edge", "2-connected"), None),
        ("c4s2-pendant", "Pitfall 18.7", "Pendant ear",
         "A 4-cycle plus a pendant edge is not an ear decomposition under the corrected definition, because that added edge has only one end in the cycle.",
         "pendant edge", ("4-cycle", "pendant edge"),
         "A ____ plus a ____ fails the corrected definition, since that edge has ____ in the cycle.",
         ("4-cycle", "pendant edge", "only one end"), None),
        ("c4s2-ear-thm", "Theorem 18.8", "Ear theorem",
         "A graph is 2-connected exactly when it has an ear decomposition, and the ear algorithm grows each later ear by a shortest path.",
         "shortest path", ("ear decomposition", "shortest path"),
         "____ graphs are those with an ____, and each later ear is a ____.",
         ("2-connected", "ear decomposition", "shortest path"), None),
        ("c4s2-bowtie", "Theorem 18.11", "Bowtie",
         "The bowtie, two triangles sharing a vertex, is 2-edge-connected but not 2-connected, and a graph on at least two vertices is 2-edge-connected exactly when it has a closed-ear decomposition.",
         "closed-ear decomposition", ("bowtie", "closed-ear decomposition"),
         "The ____ is ____, and the hypothesis uses ____.",
         ("bowtie", "2-edge-connected", "at least two vertices"),
         "The closed-ear proof quotes that an edge is a cut-edge exactly when it lies on no cycle, West's Theorem 1.2.14, already proved in Chapter 1."),
        ("c4s2-directed-ear", "Proposition 18.14", "Directed ear",
         "Adding a directed open ear between two vertices, or a directed closed ear through one vertex, keeps the digraph strong.",
         "strong", ("directed open ear", "strong"),
         "A ____ or a ____ keeps the digraph ____.",
         ("directed open ear", "directed closed ear", "strong"), None),
        ("c4s2-robbins", "Theorem 18.15", "Robbins",
         "A graph has a strong orientation exactly when it is 2-edge-connected, and the orientation algorithm directs a closed-ear decomposition.",
         "2-edge-connected", ("strong orientation", "2-edge-connected"),
         "A ____ exists exactly for a ____ graph, by directing a ____.",
         ("strong orientation", "2-edge-connected", "closed-ear decomposition"), None),
        ("c4s2-two-k", "Remark 18.16", "Orientation degree",
         "If an orientation is k-edge-connected, then every nonempty proper vertex set has at least k edges leaving it and at least k edges entering it, so the underlying graph is 2k-edge-connected.",
         "2k-edge-connected", ("k-edge-connected", "2k-edge-connected"),
         "A ____ orientation forces at least k edges each way, so the underlying graph is ____.",
         ("k-edge-connected", "2k-edge-connected", "nonempty proper vertex set"),
         "The converse is Nash-Williams' theorem. These notes cite it and do not prove it, so the converse is not asked."),
        ("c4s2-nonadjacent", "Definition 18.17", "Nonadjacent pair",
         "The local connectivity kappa(x, y) is defined only when xy is not an edge, because deleting other vertices cannot destroy the path that is the edge xy.",
         "not an edge", ("kappa(x, y)", "not an edge"),
         "____ is defined only when xy is ____, since the edge itself is a path that avoids every other vertex.",
         ("kappa(x, y)", "not an edge", "other vertices"), None),
        ("c4s2-menger-cases", "Remark 18.20", "Menger cases",
         "Menger's argument treats a minimum x,y-cut that is neither neighborhood by building two smaller graphs, and it treats separately the case in which every minimum x,y-cut is a neighborhood of x or of y.",
         "two smaller graphs", ("neither neighborhood", "two smaller graphs"),
         "One case builds ____ from a cut that is ____, and the other case is when every minimum cut is a ____.",
         ("two smaller graphs", "neither neighborhood", "neighborhood"), None),
        ("c4s2-key-lemma", "Remark 18.23", "Key Lemma",
         "Edge-disjoint x,y-paths correspond to internally disjoint paths in the line graph after a source and a sink are added, and the Key Lemma turns a walk there into an x,y-path.",
         "Key Lemma", ("line graph", "Key Lemma"),
         "Add a source and a sink, pass to the ____, and the ____ recovers an ____.",
         ("line graph", "Key Lemma", "x,y-path"), None),
        ("c4s2-drop-one", "Lemma 18.24", "Drop by one",
         "Deleting one edge lowers the connectivity by at most 1 and never raises it.",
         "at most 1", ("Deleting one edge", "at most 1"),
         "____ changes connectivity by ____ and does not raise it.",
         ("Deleting one edge", "at most 1", "connectivity"), None),
        ("c4s2-global-from-local", "Theorem 18.25", "Global from local",
         "The edge-connectivity is the minimum of the local numbers lambda', and in a simple graph the connectivity is the minimum of the local numbers lambda.",
         "simple graph", ("lambda'", "simple graph"),
         "Edge-connectivity minimizes ____, and connectivity minimizes lambda when the graph is ____.",
         ("lambda'", "simple graph", "minimum"), None),
        ("c4s2-dipole", "Pitfall 18.26", "Dipole local gap",
         "Equating connectivity with the minimum of lambda fails for the 3-dipole: lambda(x, y) is 3 while the connectivity is 1.",
         "connectivity is 1", ("3-dipole", "connectivity is 1"),
         "In the ____, lambda(x, y) is ____ but the ____.",
         ("3-dipole", "3", "connectivity is 1"), None),
        ("c4s2-fan-gap", "Pitfall 18.29", "Fan truncation",
         "A fan of size k is obtained by truncating internally disjoint paths at the first vertex of U, and the fan hypothesis is not applied to a vertex that already lies in U.",
         "first vertex of U", ("truncating", "first vertex of U"),
         "Build the fan by ____ each Menger path at the ____, and do not apply the hypothesis to a vertex already ____.",
         ("truncating", "first vertex of U", "in U"), None),
        ("c4s2-not-converse", "Theorem 18.11", "Not the converse",
         "Every 2-connected graph is 2-edge-connected, and the bowtie shows that the converse fails.",
         "bowtie", ("2-edge-connected", "bowtie"),
         "____ implies ____, and the ____ is the counterexample to the converse.",
         ("2-connected", "2-edge-connected", "bowtie"), None),
    ]
    for row in concepts:
        add_text(bank, "concept", row[0], s, lec, row[1], row[2], row[3], row[4], row[5], row[6], row[7], cited=row[8])


def section_43_text(bank):
    s, lec = "4.3", 19
    rows = [
        ("c4s3-network", "Definition 19.1", "Network",
         "A network is a loopless digraph with a nonnegative capacity on each edge, a source s, and a sink t distinct from s.",
         "distinct from s", ("nonnegative capacity", "distinct from s"),
         "A network is a loopless digraph with a ____, together with a source and a sink ____.",
         ("nonnegative capacity", "distinct from s", "each edge"), None),
        ("c4s3-flow", "Definition 19.1", "Flow",
         "A flow assigns a real number to each edge of the network.",
         "real number", ("flow", "real number"),
         "A ____ assigns a ____ to ____.",
         ("flow", "real number", "each edge"), None),
        ("c4s3-inout", "Definition 19.1", "Flow in and out",
         "For a vertex v, f+(v) is the total flow on edges leaving v and f-(v) is the total flow on edges entering v.",
         "f+(v)", ("f+(v)", "f-(v)"),
         "____ totals the flow ____, and ____ totals the flow entering v.",
         ("f+(v)", "leaving v", "f-(v)"), None),
        ("c4s3-feasible", "Definition 19.1", "Feasible flow",
         "A flow is feasible when the flow on each edge lies between 0 and its capacity and every vertex other than the source and the sink has flow in equal to flow out.",
         "flow out", ("0 and its capacity", "flow out"),
         "Feasibility keeps each edge between ____ and equates flow in with ____ off the source and the sink.",
         ("0 and its capacity", "flow out", "source and the sink"), None),
        ("c4s3-value", "Definition 19.1", "Value",
         "The value of a flow is the flow entering the sink minus the flow leaving the sink.",
         "entering the sink", ("value", "entering the sink"),
         "The ____ is the flow ____ minus the flow ____.",
         ("value", "entering the sink", "leaving the sink"), None),
        ("c4s3-maximum", "Definition 19.1", "Maximum flow",
         "A maximum flow is a feasible flow whose value is as large as possible.",
         "as large as possible", ("maximum flow", "as large as possible"),
         "A ____ is a ____ flow whose value is ____.",
         ("maximum flow", "feasible", "as large as possible"), None),
        ("c4s3-maximal", "Example 19.2", "Maximal flow",
         "A feasible flow is maximal when no other feasible flow is at least as large on every edge and has a strictly larger value.",
         "strictly larger value", ("maximal", "strictly larger value"),
         "____ means no feasible flow dominates it on every edge and has a ____.",
         ("maximal", "strictly larger value", "feasible flow"), None),
        ("c4s3-augment", "Definition 19.3", "Augmenting path",
         "An f-augmenting path is an s,t-path in the underlying graph on which every forward edge is below capacity and every backward edge carries positive flow.",
         "positive flow", ("forward edge", "positive flow"),
         "An augmenting path has each ____ below capacity and each backward edge carrying ____.",
         ("forward edge", "positive flow", "s,t-path"), None),
        ("c4s3-tolerance", "Definition 19.3", "Tolerance",
         "The tolerance of an augmenting path is the minimum of the residual capacity on its forward edges and the flow on its backward edges.",
         "residual capacity", ("tolerance", "residual capacity"),
         "The ____ is the minimum of the ____ on forward edges and the ____ on backward edges.",
         ("tolerance", "residual capacity", "flow"), None),
        ("c4s3-cut", "Definition 19.5", "Source/sink cut",
         "A source/sink cut partitions the vertices into S and T with the source in S and the sink in T, and its capacity is the total capacity of the edges from S to T.",
         "from S to T", ("source in S", "from S to T"),
         "Put the ____ and the sink in T, and add the capacities of the edges ____.",
         ("source in S", "from S to T", "capacity"), None),
        ("c4s3-setflow", "Definition 19.5", "Flow across a set",
         "For a vertex set U, f+(U) is the total flow on edges leaving U and f-(U) is the total flow on edges entering U.",
         "leaving U", ("f+(U)", "leaving U"),
         "____ sums the flow ____, and f-(U) sums the flow entering U.",
         ("f+(U)", "leaving U", "entering U"), None),
        ("c4s3-label", "Algorithm 19.1", "Labeling sets",
         "Ford-Fulkerson labeling grows a reached set that starts as the source alone, and it moves a reached vertex into the searched set after scanning the edges at that vertex.",
         "searched set", ("reached set", "searched set"),
         "The ____ starts as the source, and a scanned vertex moves into the ____.",
         ("reached set", "searched set", "source alone"), None),
        ("c4s3-integral", "Theorem 19.13", "Integral flow",
         "An integral flow assigns an integer to every edge.",
         "integer", ("integral flow", "integer"),
         "An ____ assigns an ____ to ____.",
         ("integral flow", "integer", "every edge"), None),
        ("c4s3-contention", "Definition 19.18", "In contention",
         "Team X is in contention when the remaining games among the other teams can be decided so that every other team finishes with at most W wins.",
         "at most W", ("in contention", "at most W"),
         "X is ____ when the other teams' remaining games can be decided so each finishes with ____ wins.",
         ("in contention", "at most W", "remaining games"), None),
    ]
    for row in rows:
        add_text(bank, "definition", row[0], s, lec, row[1], row[2], row[3], row[4], row[5], row[6], row[7], cited=row[8])

    formulas = [
        ("c4s3-value-formula", "Definition 19.1", "Value formula",
         "The value of a flow equals the flow entering the sink minus the flow leaving the sink.",
         "entering the sink", ("value", "entering the sink"),
         "Value equals flow ____ minus flow ____.",
         ("entering the sink", "leaving the sink", "sink"),
         "In the lecture flow of value 1, the sink has 1 unit entering and 0 units leaving.",
         "1 unit", ("value 1", "1 unit"),
         "The lecture flow of ____ has ____ entering the sink and ____ leaving it.",
         ("value 1", "1 unit", "0 units"), None),
        ("c4s3-raise", "Lemma 19.4", "Augmentation",
         "Augmenting along a path of tolerance z raises the value of the flow by z.",
         "by z", ("tolerance z", "by z"),
         "A path of ____ raises the value ____.",
         ("tolerance z", "by z", "Augmenting"),
         "Augmenting the lecture flow of value 1 along a path of tolerance 1 produces a flow of value 2.",
         "value 2", ("value 1", "value 2"),
         "Tolerance ____ raises the lecture flow from ____ to ____.",
         ("1", "value 1", "value 2"), None),
        ("c4s3-net", "Lemma 19.6", "Net flow",
         "For a feasible flow and a source/sink cut, the net flow out of the source side equals the value of the flow.",
         "source side", ("feasible flow", "source side"),
         "For a ____, net flow out of the ____ equals the ____.",
         ("feasible flow", "source side", "value"),
         "On the lecture flow of value 1, the net flow out of the source side of a minimum cut equals 1.",
         "equals 1", ("value 1", "equals 1"),
         "For the lecture flow of ____, that net flow ____.",
         ("value 1", "equals 1", "source side"), None),
        ("c4s3-dual", "Corollary 19.7", "Weak duality",
         "The value of a feasible flow is at most the capacity of every source/sink cut.",
         "at most", ("feasible flow", "at most"),
         "A ____ has value ____ the capacity of every ____.",
         ("feasible flow", "at most", "source/sink cut"),
         "The lecture flow of value 1 is at most the source/sink cut of capacity 2.",
         "capacity 2", ("value 1", "capacity 2"),
         "Supply ____ ____ ____.",
         ("value 1", "source/sink cut", "capacity 2"), None),
        ("c4s3-two-values", "Example 19.2", "Two flow values",
         "The lecture network has a feasible flow of value 1 that is not maximum and a feasible flow of value 2.",
         "value 2", ("value 1", "value 2"),
         "One feasible flow has ____ and a larger feasible flow has ____.",
         ("value 1", "value 2", "not maximum"),
         "On that network the zero flow has value 0, and the two displayed flows have values 1 and 2.",
         "values 1 and 2", ("value 0", "values 1 and 2"),
         "The zero flow has ____, and the displayed flows have ____.",
         ("value 0", "values 1 and 2", "network"), None),
        ("c4s3-cut-example", "Example 19.9", "Lecture cut",
         "The vertices s, u, and x form the source side of a source/sink cut of capacity 2.",
         "capacity 2", ("s, u, and x", "capacity 2"),
         "The source side ____ is a cut of ____.",
         ("s, u, and x", "capacity 2", "source side"),
         "That lecture cut has capacity 2, equal to the value of the larger lecture flow.",
         "equal to the value", ("capacity 2", "equal to the value"),
         "The cut of ____ is ____ of the larger flow.",
         ("capacity 2", "equal to the value", "larger lecture flow"), None),
        ("c4s3-iterations", "Lemma 19.8", "Labeling bound",
         "Ford-Fulkerson labeling finishes after at most n iterations, where n is the number of vertices.",
         "at most n", ("labeling", "at most n"),
         "____ finishes after ____ iterations, with n the ____.",
         ("labeling", "at most n", "number of vertices"),
         "On the lecture network of 6 vertices, labeling finishes after at most 6 iterations.",
         "at most 6", ("6 vertices", "at most 6"),
         "The lecture network has ____, so labeling finishes after ____ iterations.",
         ("6 vertices", "at most 6", "labeling"), None),
        ("c4s3-mfmc", "Theorem 19.10", "Max-flow min-cut",
         "In every network the maximum value of a feasible flow equals the minimum capacity of a source/sink cut.",
         "minimum capacity", ("maximum value", "minimum capacity"),
         "The ____ of a flow equals the ____ of a ____.",
         ("maximum value", "minimum capacity", "source/sink cut"),
         "On the lecture network the maximum value and the minimum cut capacity are both 2.",
         "both 2", ("maximum value", "both 2"),
         "On the lecture network the ____ and the minimum cut capacity are ____.",
         ("maximum value", "both 2", "lecture network"), None),
        ("c4s3-integral-max", "Proposition 19.11", "Integral maximum",
         "If every capacity is an integer, then some maximum flow is integral.",
         "integral", ("an integer", "integral"),
         "____ capacities yield an ____ maximum flow.",
         ("an integer", "integral", "maximum flow"),
         "The lecture capacities are integers, and the flow of value 2 is an integral maximum flow.",
         "integral maximum flow", ("integers", "integral maximum flow"),
         "Lecture capacities are ____, and the flow of value 2 is an ____.",
         ("integers", "integral maximum flow", "value 2"), None),
        ("c4s3-paths", "Theorem 19.13", "Path decomposition",
         "If every capacity is an integer, some integral maximum flow is the sum of that many unit flows along directed s,t-paths, the number of paths being the value.",
         "directed s,t-paths", ("an integer", "directed s,t-paths"),
         "Integer capacities give an integral maximum flow that is a sum of unit flows on ____, and the number of paths is the ____.",
         ("directed s,t-paths", "value", "an integer"),
         "The lecture flow of value 2 is the sum of 2 unit directed s,t-paths.",
         "2 unit", ("value 2", "2 unit"),
         "The lecture flow of ____ is the sum of ____ directed s,t-paths.",
         ("value 2", "2 unit", "directed"), None),
        ("c4s3-baseball", "Theorem 19.19", "Elimination inequality",
         "Team X is in contention exactly when every nonempty set of the other teams has the sum of W minus wi at least the sum of the remaining games inside that set.",
         "remaining games", ("in contention", "remaining games"),
         "X is ____ when every nonempty set has slack at least the ____ inside that set.",
         ("in contention", "remaining games", "W minus wi"),
         "If the slacks of two teams are 1 and 1 and 3 games remain between them, then that pair eliminates X because 2 is less than 3.",
         "less than 3", ("1 and 1", "less than 3"),
         "Slacks ____ and ____ remaining games eliminate X because 2 is ____.",
         ("1 and 1", "3 games", "less than 3"), None),
    ]
    for row in formulas:
        add_formula(
            bank, row[0], s, lec, row[1], row[2], row[3], row[4], row[5], row[6], row[7],
            row[8], row[9], row[10], row[11], row[12], cited=row[13],
        )

    concepts = [
        ("c4s3-not-maximum", "Example 19.2", "Maximal is not maximum",
         "A feasible flow can be maximal without being a maximum flow: the lecture flow of value 1 has that property, and another feasible flow has value 2.",
         "value 2", ("maximal", "value 2"),
         "The lecture flow of value 1 is ____ but not maximum, because another flow has ____.",
         ("maximal", "value 2", "feasible flow"), None),
        ("c4s3-backward", "Example 19.2", "Backward edge",
         "An augmenting path may traverse an edge backward, and the update then decreases the flow on that edge.",
         "decreases the flow", ("backward", "decreases the flow"),
         "Traversing an edge ____ ____ on that edge.",
         ("backward", "decreases the flow", "augmenting path"), None),
        ("c4s3-dual-proof", "Corollary 19.7", "Duality argument",
         "The value equals the net flow out of the source side, and that quantity is at most the total capacity of the edges that enter the sink side.",
         "net flow", ("net flow", "source side"),
         "Value equals the ____ out of the ____, which is at most the capacity of the edges into the sink side.",
         ("net flow", "source side", "capacity"), None),
        ("c4s3-certificate", "Lemma 19.8", "Cut certificate",
         "When labeling returns a cut, every edge leaving the reached set is saturated, every edge entering it has flow 0, and the capacity of the cut equals the value.",
         "flow 0", ("saturated", "flow 0"),
         "Edges leaving the reached set are ____, edges entering it have ____, and the cut capacity equals the ____.",
         ("saturated", "flow 0", "value"), None),
        ("c4s3-rational", "Proposition 19.11", "Rational and real",
         "Rational capacities make repeated augmentation terminate at a maximum flow and a minimum cut, and for real capacities a maximum flow exists because the set of feasible flows is nonempty and compact.",
         "compact", ("Rational capacities", "compact"),
         "____ make the algorithm terminate, and real capacities use that the feasible set is ____.",
         ("Rational capacities", "compact", "maximum flow"),
         "The Edmonds-Karp bound and the irrational non-terminating example are cited only and are not asked. Compactness is the existence argument; its analytic details are not asked."),
        ("c4s3-integer-proof", "Proposition 19.11", "Integrality steps",
         "With integer capacities the tolerance of every augmenting path is a positive integer, so the algorithm stays on integral flows and returns an integral maximum flow.",
         "positive integer", ("integer capacities", "positive integer"),
         "____ make each tolerance a ____, so the returned maximum flow is ____.",
         ("integer capacities", "positive integer", "integral"), None),
        ("c4s3-cycles", "Remark 19.14", "Cancel cycles",
         "Flow decomposition first decreases the flow around each directed cycle of positive edges, because a feasible flow may send a unit out of the sink around a cycle.",
         "out of the sink", ("directed cycle", "out of the sink"),
         "Cancel each ____ of positive edges before walking paths, since flow may leave ____.",
         ("directed cycle", "out of the sink", "positive edges"), None),
        ("c4s3-from-flow", "Proposition 19.15", "Menger from flows",
         "Giving every edge capacity 1 makes an integral maximum flow a packing of edge-disjoint directed paths and a minimum cut a minimum edge cut, so the two Menger edge numbers agree for a digraph.",
         "capacity 1", ("capacity 1", "edge-disjoint"),
         "Unit capacities, meaning ____, turn a maximum flow into ____ directed paths and prove the digraph edge form of Menger.",
         ("capacity 1", "edge-disjoint", "minimum cut"), None),
        ("c4s3-from-menger", "Proposition 19.16", "Flows from Menger",
         "The digraph edge form of Menger's theorem implies the max-flow min-cut theorem for rational capacities, by replacing each edge with as many parallel copies as its capacity.",
         "parallel copies", ("rational capacities", "parallel copies"),
         "For ____, replace each edge by ____ and apply the digraph edge form of Menger.",
         ("rational capacities", "parallel copies", "capacity"), None),
        ("c4s3-split", "Remark 19.17", "Vertex splitting",
         "Internally disjoint directed paths are modeled by replacing each intermediate vertex v with an edge from v- to v+ of capacity 1.",
         "capacity 1", ("v- to v+", "capacity 1"),
         "Split v into an edge from ____ of ____.",
         ("v- to v+", "capacity 1", "intermediate vertex"), None),
        ("c4s3-network-build", "Theorem 19.19", "Elimination network",
         "The elimination network sends an edge from the source to each team node with capacity W minus wi, and each pair node sends the number of remaining games to the sink.",
         "remaining games", ("W minus wi", "remaining games"),
         "Source edges have capacity ____, and pair nodes send the ____ to the sink.",
         ("W minus wi", "remaining games", "team node"), None),
        ("c4s3-already", "Remark 19.20", "Already eliminated",
         "If W is less than the current wins of some other team, the one-team set containing that team shows that X is already eliminated.",
         "already eliminated", ("one-team set", "already eliminated"),
         "When W is too small, the ____ shows that X is ____.",
         ("one-team set", "already eliminated", "current wins"), None),
    ]
    for row in concepts:
        add_text(bank, "concept", row[0], s, lec, row[1], row[2], row[3], row[4], row[5], row[6], row[7], cited=row[8])


# ---------------------------------------------------------------------------
# Identification
# ---------------------------------------------------------------------------

ARROWS = {"arrows": True}
LABELS = {"arrows": True, "labels": True}


def chain(names, y=0, gap=80, x0=0):
    return [V(name, x0 + index * gap, y) for index, name in enumerate(names)]


def join_cliques(left_names, right_names, bridges):
    left, le = clique(left_names, -360, 0, 110)
    right, re = clique(right_names, 360, 0, 110)
    extra = [edge(a, b, f"{a}~{b}") for a, b in bridges]
    return left + right, le + re + extra


def section_41_ident(bank):
    s, lec = "4.1", 17

    def cut_path(names):
        return chain(names), path_edges(names)

    # Cut-vertices: one on a short path, then more vertices with the same unique cut vertex diluted? 
    # Use several cut vertices whose fraction falls.
    bowtie_v = chain(["a", "b", "c"], y=0) + [V("d", 80, 120), V("e", 160, 0)]
    # a-b-c path positions collide with e. Rebuild.
    bowtie_v = [V("a", 0, 80), V("b", 0, 0), V("c", 0, -80), V("d", 140, 70), V("e", 140, -70)]
    bowtie_e = cycle_edges(["a", "b", "c"])[:2] + [edge("a", "c")] 
    # triangle a,b,c and triangle b,d,e sharing b. a-b, b-c, c-a and b-d, d-e, e-b.
    bowtie_e = [edge("a", "b"), edge("b", "c"), edge("c", "a"), edge("b", "d"), edge("d", "e"), edge("e", "b")]

    tri_chain_v = [
        V("a", 0, 60), V("b", 0, -60), V("c", 100, 0),
        V("d", 200, 60), V("e", 200, -60),
        V("f", 300, 60), V("g", 300, -60),
    ]
    tri_chain_e = [
        edge("a", "b"), edge("b", "c"), edge("c", "a"),
        edge("c", "d"), edge("d", "e"), edge("e", "c"),
        edge("e", "f"), edge("f", "g"), edge("g", "e"),
    ]
    long_v = bowtie_v + [V("p", 280, 70), V("q", 280, -70), V("r", 280, 180)]
    long_e = bowtie_e + [edge("d", "p"), edge("e", "q"), edge("d", "r")]

    quads = []
    graphs = [
        (chain(["w", "x", "a", "y"]), path_edges(["w", "x", "a", "y"])),
        (tri_chain_v, tri_chain_e),
        (bowtie_v, bowtie_e),
        (bowtie_v + [V("p", 280, 40), V("q", 280, -90), V("r", 420, 40)], bowtie_e + [edge("b", "p"), edge("b", "q"), edge("b", "r")]),
    ]
    reasons = [
        "Both internal vertices of a path on 4 vertices are cut-vertices.",
        "The two vertices where consecutive triangles meet are the cut-vertices.",
        "The shared vertex of the bowtie is the only cut-vertex.",
        "Leaves attached at the shared vertex do not create another cut-vertex.",
    ]
    texts = prompts("Identify every cut-vertex.", "Cut-vertex")
    for text, (vs, es), reason in zip(texts, graphs, reasons):
        quads.append((text, vs, es, reason, None, None, None))
    add_ident(bank, "c4s1-cut", s, lec, "Definition 17.1", "Cut-vertex", "vertex", quads)

    # Minimum edge cuts: unique 2-edge-cuts between cliques, ratio falling.
    quads = []
    texts = prompts("Identify the edges of the unique minimum edge cut.", "Minimum edge cut")
    reasons = [
        "Two copies of K4 joined by two edges have those two edges as the unique minimum edge cut.",
        "Replacing each copy by K5 keeps the same two-edge cut and adds edges inside the cliques.",
        "Two copies of K6 still have that unique cut of size 2.",
        "Two copies of K7 make the same cut a smaller share of the edges.",
    ]
    for text, size, reason in zip(texts, (4, 5, 6, 7), reasons):
        left = [f"L{i}" for i in range(size)]
        right = [f"R{i}" for i in range(size)]
        vs, es = join_cliques(left, right, [(left[0], right[0]), (left[1], right[1])])
        quads.append((text, vs, es, reason, None, None, None))
    add_ident(bank, "c4s1-mincut", s, lec, "Proposition 17.15", "Minimum edge cut", "edge", quads)

    # Bonds: bridges, with a non-bond star present.
    quads = []
    texts = prompts("Identify the edges of the unique bond of minimum size.", "Bond edge")
    reasons = [
        "The pendant edge is a bond. The three edges at the degree-3 triangle vertex leave more than two components, so that larger set is an edge cut but not a bond.",
        "The bridge between two triangles is the unique minimum bond. Deleting every edge at one end of the bridge leaves more than two components.",
        "The bridge between two copies of K4 is the unique minimum bond.",
        "The bridge between two copies of K5 is the unique minimum bond, and it is a smaller share of the edges.",
    ]
    # triangle + pendant
    vs = [V("a", 0, 0), V("b", 120, 0), V("c", 60, 110), V("d", 60, 230)]
    es = [edge("a", "b"), edge("b", "c"), edge("c", "a"), edge("c", "d")]
    g1 = (vs, es)
    vs = [V("a", 0, 40), V("b", 0, -80), V("c", 120, 40), V("m", 240, 0), V("d", 360, 40), V("e", 360, -80), V("f", 480, 40)]
    es = [edge("a", "b"), edge("b", "c"), edge("c", "a"), edge("c", "m"), edge("m", "d"), edge("d", "e"), edge("e", "m")]
    # c-m is the bridge between two triangles c,a,b and m,d,e. Wait c is in the left triangle and m connects to d,e,m triangle. Edge c-m is the bridge. Vertices: a,b,c and m,d,e. That's 6 vertices. I added f accidentally. Fix.
    vs = [V("a", 0, 80), V("b", 0, -40), V("c", 140, 20), V("m", 280, 20), V("d", 420, 80), V("e", 420, -40)]
    es = [edge("a", "b"), edge("b", "c"), edge("c", "a"), edge("c", "m"), edge("m", "d"), edge("d", "e"), edge("e", "m")]
    g2 = (vs, es)
    left, le = clique(["a", "b", "c", "d"], -300, 0, 100)
    right, re = clique(["p", "q", "r", "s"], 300, 0, 100)
    g3 = (left + right, le + re + [edge("d", "p", "d~p")])
    left, le = clique(["a", "b", "c", "d", "e"], -340, 0, 110)
    right, re = clique(["p", "q", "r", "s", "t"], 340, 0, 110)
    g4 = (left + right, le + re + [edge("e", "p", "e~p")])
    for text, graph, reason in zip(texts, (g1, g2, g3, g4), reasons):
        quads.append((text, graph[0], graph[1], reason, None, None, None))
    add_ident(bank, "c4s1-bond", s, lec, "Proposition 17.25", "Bond edge", "edge", quads)

    # Block vertices.
    quads = []
    texts = prompts("Identify the vertices that lie in a block on at least three vertices.", "Block vertex")
    reasons = [
        "The triangle is the only block on three or more vertices. The leaf lies only in a bridge block.",
        "A longer tail does not add another large block.",
        "The tail is longer still, so the triangle is a smaller share of the vertices.",
        "The only large block is a copy of K4, and the tail vertices lie outside it.",
    ]
    def tail_graph(block, tail):
        if len(block) == 3:
            vs = [V(block[0], 0, 0), V(block[1], 120, 0), V(block[2], 60, 110)]
            es = cycle_edges(block)
            anchor = block[2]
        else:
            vs, es = clique(block, 0, 0, 90)
            anchor = block[0]
        x, y = 60, 110
        prev = anchor
        for index, name in enumerate(tail):
            x = 60
            y = 110 + (index + 1) * 80
            # move tail to the right to avoid the clique
            vs.append(V(name, 220 + index * 80, 0))
            es.append(edge(prev, name))
            prev = name
        return vs, es
    graphs = [
        tail_graph(["a", "b", "c"], ["d"]),
        tail_graph(["a", "b", "c"], ["d", "e"]),
        tail_graph(["a", "b", "c"], ["d", "e", "f", "g", "h"]),
        tail_graph(["a", "b", "c", "d"], ["e", "f", "g", "h", "i", "j", "k", "m"]),
    ]
    for text, graph, reason in zip(texts, graphs, reasons):
        quads.append((text, graph[0], graph[1], reason, None, None, None))
    add_ident(bank, "c4s1-block", s, lec, "Example 17.28", "Block vertex", "vertex", quads)

    # Neighbor cuts in Harary graphs and the cube.
    quads = []
    texts = prompts("Identify the neighbors of the marked vertex. They form a minimum separating set.", "Neighbor cut")
    reasons = [
        "The marked vertex of the cube Q3, which is the Harary graph H3,8, has three neighbors, and they form a minimum separating set.",
        "In the cycle H2,10 the two neighbors of the marked vertex form a minimum separating set.",
        "In H3,16 the three neighbors of the marked vertex form a minimum separating set.",
        "In the cycle H2,20 the two neighbors of the marked vertex are a smaller share of the vertices.",
    ]
    harary_specs = [(3, 8), (2, 10), (3, 16), (2, 20)]
    for text, (k, n), reason in zip(texts, harary_specs, reasons):
        names = [f"v{i}" for i in range(n)]
        radius = max(90, int(48 / (2 * math.sin(math.pi / n)) + 2))
        vs = circle(names, radius)
        es = harary_edges(k, n, names)
        quads.append((text, vs, es, reason, ["v0"], None, None))
    add_ident(bank, "c4s1-neighbor", s, lec, "Theorem 17.10", "Neighbor cut", "vertex", quads)

    # Strict Whitney graph and larger shores: edges of the unique minimum edge cut
    # that does not isolate a vertex. Use the verified (1,2,3) pattern, then grow it.
    quads = []
    texts = prompts("Identify the edges of the unique minimum edge cut. It isolates no vertex.", "Minimum edge cut")
    reasons = [
        "The two edges from the right-hand K4 into the left-hand K4 are the unique minimum edge cut. The minimum degree is 3, so this cut of size 2 isolates no vertex.",
        "An extra vertex of degree 3 inside the right side keeps the same cut and lowers its share of the edges.",
        "A larger complete side keeps the cut of size 2 as the unique minimum.",
        "One more complete side makes that cut a still smaller share of the edges.",
    ]
    # This family would duplicate the K4-join family if I use the same checker and similar graphs.
    # The non-isolating property is the lesson. Use the same checker on the verified graph and larger analogues.
    built = []
    for text, left_n, right_n, reason in zip(
        texts,
        (4, 4, 5, 6),
        (4, 5, 5, 6),
        reasons,
    ):
        left = [f"a{i}" for i in range(left_n)]
        right = [f"b{i}" for i in range(right_n)]
        # Two crossing edges only, both sides complete and hence highly edge-connected.
        vs, es = join_cliques(left, right, [(left[0], right[0]), (left[1], right[1])])
        built.append((text, vs, es, reason, None, None, None))
    # The first of these matches c4s1-mincut easy. To keep the questions distinct, skip this
    # duplicate family and instead ask for block-cut vertices that are shared.
    # Replaced below.


def harary_edges(k, n, names):
    found = []
    seen = set()

    def add(i, j):
        if i == j:
            return
        a, b = sorted((names[i], names[j]))
        if (a, b) in seen:
            return
        seen.add((a, b))
        found.append(edge(a, b))

    r = k // 2
    for i in range(n):
        for step in range(1, r + 1):
            add(i, (i + step) % n)
    if k % 2 == 1 and n % 2 == 0:
        for i in range(n // 2):
            add(i, i + n // 2)
    elif k % 2 == 1 and n % 2 == 1:
        h = (n - 1) // 2
        for i in range(h + 1):
            add(i, i + h)
    return found


def section_41_ident_rest(bank):
    """Shared cut-vertices, a different vertex question from the cut-vertex path family."""
    s, lec = "4.1", 17
    # Vertices that lie in two blocks: the cut-vertices that blocks share.
    # Checker: articulation points that are in a large block and a bridge, i.e. all cut-vertices
    # in these graphs. Use Cut-vertex again only if the graphs differ.
    # Ask for vertices that belong to two blocks by using articulation points on the bowtie chain,
    # which is already the cut-vertex family. Skip a duplicate.
    #
    # Sixth family: vertices of the unique minimum separating set in the strict Whitney graph,
    # which is the single shared attachment pattern with connectivity 1.
    # The graph of two K4s joined by two edges is 2-connected, so the minimum separating set has size 2.
    # Use Neighbor cut? No.
    #
    # Use Cut-vertex on graphs already used? The sixth family is the strict example's cut vertex
    # when the two sides are joined by edges into one vertex only? That is a cut vertex.
    # Two K4s sharing a vertex: the shared vertex is the unique cut-vertex.
    texts = prompts("Identify every vertex that lies in two blocks.", "Cut-vertex")
    reasons = [
        "Two copies of K4 that share one vertex meet in that cut-vertex, and it is the only vertex in two blocks.",
        "A third block, a triangle on the shared vertex, adds no further cut-vertex.",
        "Pasting K5 onto the same vertex keeps a single shared cut-vertex.",
        "One more clique on the same vertex leaves that vertex as the only cut-vertex, now a smaller share.",
    ]
    quads = []
    builds = [
        (["a", "b", "c", "m"], ["m", "d", "e", "f"]),
        (["a", "b", "c", "m"], ["m", "d", "e", "f"], ["m", "g", "h"]),
        (["a", "b", "c", "d", "m"], ["m", "e", "f", "g", "h"]),
        (["a", "b", "c", "d", "m"], ["m", "e", "f", "g", "h"], ["m", "p", "q", "r", "s"]),
    ]
    for text, parts, reason in zip(texts, builds, reasons):
        vertices = []
        edges = []
        centers = [-420, 0, 420]
        for index, names in enumerate(parts):
            vs, es = clique(names, centers[index], 0, 100)
            vertices.extend(vs)
            edges.extend(es)
        # The shared name m is duplicated in vertex lists. Rebuild without duplicate vertices.
        vertices = []
        edges = []
        seen = set()
        for index, names in enumerate(parts):
            vs, es = clique(names, centers[index], 0, 100)
            for vertex in vs:
                if vertex["id"] not in seen:
                    vertices.append(vertex)
                    seen.add(vertex["id"])
            edges.extend(es)
        quads.append((text, vertices, edges, reason, None, None, None))
    add_ident(bank, "c4s1-shared", s, lec, "Lemma 17.33", "Cut-vertex", "vertex", quads)


def section_42_ident(bank):
    s, lec = "4.2", 18
    # Internally disjoint path edges. Start from two paths plus a chord, then add useless edges.
    texts = prompts("Identify the edges that lie on the two internally disjoint x,y-paths.", "Disjoint path")
    reasons = [
        "The unique maximum packing is the pair of paths x,a,y and x,b,y. The chord ab lies on neither.",
        "A pendant edge is on no x,y-path, so the same four edges remain the packing.",
        "Two pendant edges lower the share of the packing.",
        "Three pendant edges lower it further. The chord is still unused.",
    ]
    base_v = [V("x", 0, 0), V("a", 140, 80), V("b", 140, -80), V("y", 280, 0)]
    base_e = [edge("x", "a"), edge("a", "y"), edge("x", "b"), edge("b", "y"), edge("a", "b")]
    quads = []
    extras = [
        [],
        [("a", "p", 140, 200)],
        [("a", "p", 140, 200), ("b", "q", 140, -200)],
        [("a", "p", 140, 200), ("b", "q", 140, -200), ("y", "r", 420, 0)],
    ]
    for text, extra, reason in zip(texts, extras, reasons):
        vs = list(base_v)
        es = list(base_e)
        for u, name, x, y in extra:
            vs.append(V(name, x, y))
            es.append(edge(u, name))
        quads.append((text, vs, es, reason, ["x", "y"], None, None))
    add_ident(bank, "c4s2-paths", s, lec, "Theorem 18.1", "Disjoint path", "edge", quads)

    # Unique x,y-cut of size 1, diluted by vertices off the path.
    texts = prompts("Identify the vertices of the unique minimum x,y-cut.", "Local cut")
    reasons = [
        "Every x,y-path passes through a, so {a} is the unique minimum x,y-cut.",
        "Extra vertices adjacent only to y do not create another x,y-path, so the cut is still {a}.",
        "More vertices on the y side keep {a} as the unique minimum x,y-cut.",
        "The same cut is now a smaller share of the vertices.",
    ]
    quads = []
    for text, extra, reason in zip(texts, (0, 2, 4, 6), reasons):
        names = ["x", "a", "y"] + [f"p{i}" for i in range(extra)]
        vs = [V("x", 0, 0), V("a", 140, 0), V("y", 280, 0)]
        es = [edge("x", "a"), edge("a", "y")]
        for index in range(extra):
            vs.append(V(f"p{index}", 280, 100 + index * 80))
            es.append(edge("y", f"p{index}"))
        quads.append((text, vs, es, reason, ["x", "y"], None, None))
    add_ident(bank, "c4s2-vcut", s, lec, "Definition 18.17", "Local cut", "vertex", quads)

    # Ears: length 2, then a chord, then a directed chord.
    texts = prompts("Identify the edges of the next ear. Marked edges are already built.", "Ear edge")
    reasons = [
        "The two new edges are the unique ear off the built triangle.",
        "The two new edges are the unique ear off the built 5-cycle.",
        "The single new chord is the unique shortest ear off the built 8-cycle.",
        "The directed chord is the unique shortest ear off the built directed cycle.",
    ]
    quads = []
    # C3 + path a-d-c
    vs = [V("a", 0, 0), V("b", 140, 0), V("c", 70, 120), V("d", 220, 120)]
    es = cycle_edges(["a", "b", "c"]) + [edge("a", "d"), edge("d", "c")]
    built = [item["id"] for item in cycle_edges(["a", "b", "c"])]
    quads.append((texts[0], vs, es, reasons[0], None, built, None))
    names = [f"c{i}" for i in range(5)]
    vs = circle(names, 120) + [V("p", 0, 280)]
    es = cycle_edges(names) + [edge(names[0], "p"), edge("p", names[2])]
    built = [item["id"] for item in cycle_edges(names)]
    quads.append((texts[1], vs, es, reasons[1], None, built, None))
    names = [f"c{i}" for i in range(8)]
    vs = circle(names, 160)
    es = cycle_edges(names) + [edge(names[0], names[3])]
    built = [item["id"] for item in cycle_edges(names)]
    quads.append((texts[2], vs, es, reasons[2], None, built, None))
    names = [f"c{i}" for i in range(12)]
    vs = circle(names, 200)
    es = [direct(names[i], names[(i + 1) % 12], f"e{i}") for i in range(12)]
    es.append(direct(names[0], names[4], "chord"))
    built = [f"e{i}" for i in range(12)]
    quads.append((texts[3], vs, es, reasons[3], None, built, ARROWS))
    add_ident(bank, "c4s2-ear", s, lec, "Definition 18.6", "Ear edge", "edge", quads)

    # Local edge cut of size 3 against a vertex cut of size 2.
    texts = prompts("Identify the edges of the unique minimum x,y-edge-cut.", "Local edge cut")
    reasons = [
        "The three edges leaving x are the unique minimum x,y-edge-cut. The unique minimum x,y-vertex-cut has size 2, so the edge cut is strictly larger.",
        "A pendant at y does not separate x from y, and the same three edges remain the edge cut.",
        "Two pendants lower the share of that edge cut.",
        "Three pendants lower it further. The vertex cut still has size 2.",
    ]
    core = [
        ("x", "a"), ("a", "y"),
        ("x", "b"), ("b", "a"), ("a", "c"), ("c", "y"),
        ("x", "d"), ("d", "y"),
        ("c", "e"), ("e", "y"), ("d", "e"), ("b", "d"),
    ]
    spots = {"x": (0, 0), "a": (160, 80), "b": (160, -80), "c": (320, 120), "d": (160, 220), "e": (320, 240), "y": (480, 80)}
    quads = []
    for text, pendants, reason in zip(texts, (0, 1, 2, 3), reasons):
        vs = [V(name, xy[0], xy[1]) for name, xy in spots.items()]
        es = [edge(u, v) for u, v in core]
        for index in range(pendants):
            vs.append(V(f"p{index}", 480, 220 + index * 80))
            es.append(edge("y", f"p{index}"))
        quads.append((text, vs, es, reason, ["x", "y"], None, None))
    add_ident(bank, "c4s2-ecut", s, lec, "Theorem 18.22", "Local edge cut", "edge", quads)

    # Cut-edges, drawn as an orientation so the board will show arrows.
    texts = prompts("Identify every edge that blocks a strong orientation.", "Cut-edge")
    reasons = [
        "The pendant arrow is a bridge of the underlying graph, so no orientation is strong.",
        "The single arrow between the two directed triangles is a bridge.",
        "The bridge between two directed copies of K4 is the unique edge that blocks a strong orientation.",
        "The bridge between two directed copies of K5 is that edge, and it is a smaller share of the arrows.",
    ]
    quads = []
    # directed triangle + pendant
    vs = [V("a", 0, 0), V("b", 140, 0), V("c", 70, 120), V("d", 70, 240)]
    es = [direct("a", "b"), direct("b", "c"), direct("c", "a"), direct("c", "d")]
    quads.append((texts[0], vs, es, reasons[0], None, None, ARROWS))
    vs = [V("a", 0, 60), V("b", 0, -60), V("c", 140, 0), V("m", 300, 0), V("d", 440, 60), V("e", 440, -60)]
    es = [direct("a", "c"), direct("c", "b"), direct("b", "a"), direct("c", "m"), direct("m", "d"), direct("d", "e"), direct("e", "m")]
    quads.append((texts[1], vs, es, reasons[1], None, None, ARROWS))
    for text, size, reason, shift in (
        (texts[2], 4, reasons[2], 300),
        (texts[3], 5, reasons[3], 340),
    ):
        left = [f"L{i}" for i in range(size)]
        right = [f"R{i}" for i in range(size)]
        lv, _ = clique(left, -shift, 0, 100)
        rv, _ = clique(right, shift, 0, 100)
        es = []
        for i, a in enumerate(left):
            for b in left[i + 1 :]:
                es.append(direct(a, b, f"{a}>{b}"))
        for i, a in enumerate(right):
            for b in right[i + 1 :]:
                es.append(direct(a, b, f"{a}>{b}"))
        es.append(direct(left[-1], right[0], "bridge"))
        quads.append((text, lv + rv, es, reason, None, None, ARROWS))
    add_ident(bank, "c4s2-bridge", s, lec, "Theorem 18.15", "Cut-edge", "edge", quads)

    # Fans.
    texts = prompts("Identify the edges of the x,U-fan. The marked vertices are x and then U.", "Fan edge")
    reasons = [
        "The two edges from x to U form a fan of size 2. The extra edge inside U is not part of the fan.",
        "An extra edge off U lowers the share of the fan.",
        "The fan now has three edges, and several edges of the host are not in it.",
        "A larger host makes the three fan edges a smaller share.",
    ]
    quads = []
    fans = [
        (["u", "w"], [("u", "w")], []),
        (["u", "w"], [("u", "w"), ("u", "z")], [("z", 300, 0)]),
        (["u", "w", "z"], [("u", "w"), ("w", "z"), ("z", "p")], [("p", 360, 0)]),
        (["u", "w", "z"], [("u", "w"), ("w", "z"), ("z", "p"), ("p", "q"), ("u", "q")], [("p", 360, 80), ("q", 360, -80)]),
    ]
    for text, (targets, extra_edges, extra_vertices), reason in zip(texts, fans, reasons):
        vs = [V("x", 0, 0)]
        es = []
        for index, name in enumerate(targets):
            vs.append(V(name, 180, -120 + index * 120))
            es.append(edge("x", name))
        for name, x, y in extra_vertices:
            vs.append(V(name, x, y))
        for a, b in extra_edges:
            es.append(edge(a, b))
        quads.append((text, vs, es, reason, ["x", *targets], None, None))
    add_ident(bank, "c4s2-fan", s, lec, "Theorem 18.28", "Fan edge", "edge", quads)


def lecture_flow(extra=None):
    vs = [
        V("s", 0, 0), V("u", 160, -110), V("v", 340, -110),
        V("t", 520, 0), V("x", 160, 110), V("y", 340, 110),
    ]
    es = [
        arc("s", "u", "su", 2, 1),
        arc("u", "v", "uv", 1, 1),
        arc("v", "t", "vt", 2, 0),
        arc("s", "x", "sx", 2, 0),
        arc("v", "x", "vx", 2, 1),
        arc("x", "y", "xy", 1, 1),
        arc("y", "t", "yt", 2, 1),
    ]
    if extra:
        es.extend(extra)
    return vs, es


def section_43_ident(bank):
    s, lec = "4.3", 19
    texts = prompts("Identify every saturated edge.", "Saturated edge")
    reasons = [
        "In the lecture flow of value 1, uv and xy are the saturated edges. The backward edge vx still has residual capacity.",
        "Two added edges of flow 0 are unsaturated, so the same two edges remain saturated.",
        "Two further unsaturated edges lower the share.",
        "The lecture saturated edges are now a smaller share of a larger network.",
    ]
    extras = [
        [],
        [arc("u", "x", "ux", 2, 0), arc("s", "v", "sv", 2, 0)],
        [arc("u", "x", "ux", 2, 0), arc("s", "v", "sv", 2, 0), arc("u", "y", "uy", 2, 0), arc("x", "t", "xt", 3, 0)],
        [
            arc("u", "x", "ux", 2, 0), arc("s", "v", "sv", 2, 0), arc("u", "y", "uy", 2, 0),
            arc("x", "t", "xt", 3, 0), arc("y", "v", "yv", 2, 0), arc("s", "y", "sy", 2, 0),
        ],
    ]
    quads = []
    for text, extra, reason in zip(texts, extras, reasons):
        vs, es = lecture_flow(extra)
        quads.append((text, vs, es, reason, ["s", "t"], None, LABELS))
    add_ident(bank, "c4s3-saturated", s, lec, "Example 19.2", "Saturated edge", "edge", quads)

    texts = prompts("Identify the edges of the f-augmenting path.", "Augmenting edge")
    reasons = [
        "The only residual s,t-path has two edges. The spur from s does not reach t.",
        "The only augmenting path in the lecture flow is s, x, v, t. It uses vx backward.",
        "The two-edge residual path is the only augmenting path in this larger network.",
        "The three-edge residual path is the only augmenting path here.",
    ]
    quads = []

    def path_net(length, side):
        names = ["s"] + [f"a{i}" for i in range(length - 1)] + ["t"]
        vs = chain(names, gap=110)
        es = [arc(names[index], names[index + 1], f"p{index}", 2, 0) for index in range(len(names) - 1)]
        vs.append(V("z", 0, 180))
        es.append(arc("s", "z", "sz", 2, 0))
        for index in range(side):
            vs.append(V(f"q{index}", 140 + index * 110, 180))
            es.append(arc("z", f"q{index}", f"z{index}", 2, 0))
        return vs, es

    vs, es = path_net(2, 0)
    quads.append((texts[0], vs, es, reasons[0], ["s", "t"], None, LABELS))
    vs, es = lecture_flow()
    quads.append((texts[1], vs, es, reasons[1], ["s", "t"], None, LABELS))
    vs, es = path_net(2, 4)
    quads.append((texts[2], vs, es, reasons[2], ["s", "t"], None, LABELS))
    vs, es = path_net(3, 8)
    quads.append((texts[3], vs, es, reasons[3], ["s", "t"], None, LABELS))
    add_ident(bank, "c4s3-augment", s, lec, "Definition 19.3", "Augmenting edge", "edge", quads)

    texts = prompts("Identify the edges that leave the source side of the unique minimum cut.", "Min cut edge")
    reasons = [
        "The unique minimum cut is the pair uv, xy of capacity 2. The source side is {s, u, x}. Cuts that use more edges of the lecture network have larger capacity.",
        "A high-capacity detour on the sink side does not change the unique minimum cut uv, xy.",
        "Two sink-side detours still leave uv, xy as the unique minimum cut.",
        "Four sink-side detours make that cut a smaller share of the edges. Each detour has capacity 5, so it is not a cheaper cut.",
    ]
    quads = []
    vs, es = lecture_flow()
    quads.append((texts[0], vs, es, reasons[0], ["s", "t"], None, LABELS))
    for text, extra_n, reason in (
        (texts[1], 1, reasons[1]),
        (texts[2], 2, reasons[2]),
        (texts[3], 4, reasons[3]),
    ):
        vs, es = lecture_flow()
        for index in range(extra_n):
            vs.append(V(f"q{index}", 700, -120 + index * 90))
            es.append(arc("y", f"q{index}", f"yq{index}", 5, 0))
            es.append(arc(f"q{index}", "t", f"qt{index}", 5, 0))
        quads.append((text, vs, es, reason, ["s", "t"], None, LABELS))
    add_ident(bank, "c4s3-mincut", s, lec, "Example 19.9", "Min cut edge", "edge", quads)

    texts = prompts("Identify the edges used backward on the augmenting path.", "Backward edge")
    reasons = [
        "The only augmenting path is s, b, a, t, and it uses ab backward. The edge sa is saturated, and bz only balances the flow into b.",
        "On the lecture path s, x, v, t the edge vx is traversed backward.",
        "The same one-edge backward step is a smaller share once dead-end edges are added.",
        "The only augmenting path uses two backward edges, ap and ba.",
    ]
    quads = []

    def one_back(extra):
        vs = [V("s", 0, 0), V("a", 200, -150), V("b", 200, 150), V("t", 420, 0)]
        es = [
            arc("s", "b", "sb", 2, 0),
            arc("a", "b", "ab", 2, 1),
            arc("a", "t", "at", 2, 0),
            arc("s", "a", "sa", 1, 1),
            arc("b", "t", "bt", 1, 1),
        ]
        for index in range(extra):
            vs.append(V(f"q{index}", 40 + index * 100, -320))
            es.append(arc("s", f"q{index}", f"sq{index}", 2, 0))
        return vs, es

    vs, es = one_back(0)
    quads.append((texts[0], vs, es, reasons[0], ["s", "t"], None, LABELS))
    vs, es = lecture_flow()
    quads.append((texts[1], vs, es, reasons[1], ["s", "t"], None, LABELS))
    vs, es = one_back(4)
    quads.append((texts[2], vs, es, reasons[2], ["s", "t"], None, LABELS))
    vs = [V("s", 0, 0), V("p", 180, 0), V("a", 180, 170), V("b", 380, 170), V("t", 560, 0), V("z", 380, 340)]
    es = [
        arc("s", "p", "sp", 2, 0),
        arc("a", "p", "ap", 2, 1),
        arc("b", "a", "ba", 2, 1),
        arc("b", "t", "bt", 2, 0),
        arc("s", "b", "sb", 1, 1),
        arc("p", "z", "pz", 1, 1),
        arc("z", "t", "zt", 1, 1),
    ]
    for index in range(12):
        vs.append(V(f"q{index}", 40 + (index % 4) * 100, -180 - (index // 4) * 90))
        es.append(arc("z", f"q{index}", f"zq{index}", 2, 0))
    quads.append((texts[3], vs, es, reasons[3], ["s", "t"], None, LABELS))
    add_ident(bank, "c4s3-backward", s, lec, "Example 19.9", "Backward edge", "edge", quads)

    texts = prompts("Identify the vertices on the source side of the unique minimum cut.", "Source shore")
    reasons = [
        "Labeling the lecture flow returns the source side {s, u, x}, the unique minimum cut, of capacity 2.",
        "An extra sink-side vertex does not change that source side.",
        "Two extra sink-side vertices leave {s, u, x} as the source side.",
        "Three extra sink-side vertices make that shore a smaller share of the vertices.",
    ]
    quads = []
    for text, extra, reason in zip(texts, (0, 1, 2, 3), reasons):
        vs, es = lecture_flow()
        for index in range(extra):
            vs.append(V(f"q{index}", 340, 230 + index * 80))
            es.append(arc("y", f"q{index}", f"yq{index}", 4, 0))
            es.append(arc(f"q{index}", "t", f"q{index}t", 4, 0))
        quads.append((text, vs, es, reason, ["s", "t"], None, LABELS))
    add_ident(bank, "c4s3-shore", s, lec, "Example 19.9", "Source shore", "vertex", quads)

    texts = prompts("Identify the teams in the eliminating set Z.", "Eliminating set")
    reasons = [
        "Teams x1 and x2 have slack 1 each and 3 games between them, so 2 < 3. No other nonempty set violates the inequality.",
        "An innocent team with slack 5 and no games does not join the violating set.",
        "Two innocent teams stay outside Z.",
        "Four innocent teams make Z a smaller share of the vertices.",
    ]
    quads = []
    for text, innocent, reason in zip(texts, (0, 1, 2, 4), reasons):
        teams = ["x1", "x2", "x3"] + [f"n{i}" for i in range(innocent)]
        vs = [V("s", 0, 0), V("t", 520, 0), V("y", 340, 0)]
        es = []
        slacks = {"x1": 1, "x2": 1, "x3": 5}
        for index, name in enumerate(teams):
            vs.append(V(name, 160, -160 + index * 80))
            es.append(cap_arc("s", name, f"s{name}", slacks.get(name, 5)))
        es.append(cap_arc("x1", "y", "x1y", 9))
        es.append(cap_arc("x2", "y", "x2y", 9))
        es.append(cap_arc("y", "t", "yt", 3))
        quads.append((text, vs, es, reason, ["s", "t"], None, LABELS))
    add_ident(bank, "c4s3-baseball", s, lec, "Theorem 19.19", "Eliminating set", "vertex", quads)


def assert_examples():
    import networkx as nx

    graph = nx.Graph()
    left = ["a", "b", "c", "d"]
    right = ["m", "e", "f", "g"]
    graph.add_nodes_from(left + right)
    graph.add_edges_from([(left[i], left[j]) for i in range(4) for j in range(i + 1, 4)])
    graph.add_edges_from([("m", "a"), ("m", "b")])
    side = ["m", "e", "f", "g"]
    graph.add_edges_from([(side[i], side[j]) for i in range(4) for j in range(i + 1, 4)])
    delta = min(dict(graph.degree()).values())
    assert (nx.node_connectivity(graph), nx.edge_connectivity(graph), delta) == (1, 2, 3)

    complete = nx.complete_graph(4)
    complete.remove_edge(0, 1)
    assert nx.node_connectivity(complete) == 2

    def harary_count(k, n):
        names = list(range(n))
        edges = harary_edges(k, n, names)
        return len(edges)

    assert harary_count(5, 9) == 23
    assert harary_count(4, 7) == 14  # ceil(28/2) = 14


def review_blanks(root):
    import json

    problems = []
    for path in sorted((root / "quiz_mode" / "chapter_4").rglob("*.json")):
        data = json.loads(path.read_text(encoding="utf-8"))
        blanks = data.get("blanks")
        if not blanks:
            continue
        folded = [blank.casefold() for blank in blanks]
        if len(folded) != len(set(folded)):
            problems.append(f"{data['id']} blanks differ only by case or repeat: {blanks}")
        if data.get("difficulty") != "extreme":
            prompt = data.get("prompt", "")
            for blank in blanks:
                if blank and blank in prompt:
                    problems.append(f"{data['id']} still shows blank {blank!r}")
        for blank in blanks:
            if blank.strip() != blank or "  " in blank:
                problems.append(f"{data['id']} blank spacing {blank!r}")
    return problems


def main():
    assert_examples()
    bank = Bank()
    section_41_text(bank)
    section_42_text(bank)
    section_43_text(bank)
    section_41_ident(bank)
    section_41_ident_rest(bank)
    section_42_ident(bank)
    section_43_ident(bank)
    if bank.errors:
        print(f"{len(bank.errors)} build errors")
        for error in bank.errors:
            print("-", error)
        return 1
    target = ROOT / "quiz_mode" / "chapter_4"
    if target.exists():
        shutil.rmtree(target)
    count = bank.write()
    problems = review_blanks(ROOT)
    if problems:
        print(f"{len(problems)} blank problems")
        for problem in problems:
            print("-", problem)
        return 1
    print(f"wrote {count} question files")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
