"""Build the Chapter 7 quiz bank (sections 7.1 and 7.2).

The branch starts from the Chapter 6 branch, because that pull request is not merged
and Chapter 7 reuses its validator changes.

    python3 quiz_mode/tools/build_ch7.py
"""

from __future__ import annotations

import json
import math
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from quiz_mode.tools.build_ch4 import add_formula, add_text, prompts  # noqa: E402
from quiz_mode.tools.emit import V, cycle_edges, edge  # noqa: E402
from quiz_mode.tools.invariants import CHECKERS  # noqa: E402

LABELS = {"labels": True}
INK = {
    "red": "#c23b3b",
    "blue": "#2f6fdb",
    "green": "#2f9e44",
    "gold": "#d4a017",
    "purple": "#7a4cc2",
}


def recall(blanks):
    return "Recall " + " ".join("____" for _ in blanks) + "."


def lab(u, v, name):
    item = edge(u, v)
    item["label"] = name
    item["color"] = INK.get(name, "#444444")
    return item


def circle(names, radius, cx=0, cy=0):
    verts = []
    count = len(names)
    for index, name in enumerate(names):
        angle = -math.pi / 2 + 2 * math.pi * index / count
        verts.append(V(name, round(cx + radius * math.cos(angle)), round(cy + radius * math.sin(angle))))
    return verts


def add_level(bank, stem, section, lecture, source, term, target, easy_prompt, reason, drawings):
    texts = prompts(easy_prompt, term)
    levels = {}
    for name, text, drawing in zip(("easy", "medium", "hard", "extreme"), texts, drawings):
        spec = {
            "prompt": text,
            "vertices": drawing["vertices"],
            "edges": drawing["edges"],
            "reason": reason,
            "target": target,
            "board": LABELS if any("label" in item for item in drawing["edges"]) else None,
        }
        if spec["board"] is None:
            del spec["board"]
        question = {"graph": {"vertices": drawing["vertices"], "edges": drawing["edges"]}}
        if drawing.get("marked"):
            spec["marked"] = drawing["marked"]
            question["marked"] = drawing["marked"]
        if drawing.get("built"):
            spec["built"] = drawing["built"]
            question["built"] = drawing["built"]
        spec["expect"] = CHECKERS[term](question)
        levels[name] = spec
    bank.add_ident(stem=stem, section=section, lecture=lecture, source=source, term=term, levels=levels)


def row_graph(names, pairs):
    verts = [V(name, index * 90, 0 if index < 8 else 120) for index, name in enumerate(names)]
    # keep a single row when it fits; wrap after 8
    verts = [V(name, (index % 8) * 100, (index // 8) * 140) for index, name in enumerate(names)]
    return verts, [lab(a, b, label) if isinstance(label, str) else edge(a, b) for a, b, *rest in ((p[0], p[1], p[2]) for p in pairs) for label in [rest[0] if False else pairs]]


def colored_path(count, singleton=False, conflict=False, extra=0):
    names = [f"p{i}" for i in range(count + extra + 2)]
    verts = [V(name, (index % 8) * 110, (index // 8) * 150) for index, name in enumerate(names)]
    edges = []
    if singleton:
        edges.append(lab("p0", "p1", "red"))
        for index in range(count - 1):
            edges.append(lab(f"p{index + 1}", f"p{index + 2}", "blue"))
    elif conflict:
        edges.append(lab("p0", "p1", "red"))
        edges.append(lab("p1", "p2", "red"))
        for index in range(extra):
            edges.append(lab(f"p{index + 3}", f"p{index + 4}", "blue"))
    return {"vertices": verts[: max(n + 1 for n in range(len(edges) + 1))], "edges": edges}


def singleton_drawings():
    drawings = []
    for blues in (2, 3, 5, 7):
        names = [f"p{i}" for i in range(blues + 2)]
        verts = [V(name, index * 110, 0) for index, name in enumerate(names)]
        edges = [lab("p0", "p1", "red")]
        edges.extend(lab(f"p{i}", f"p{i + 1}", "blue") for i in range(1, blues + 1))
        drawings.append({"vertices": verts, "edges": edges})
    return drawings


def conflict_drawings():
    drawings = []
    for extras in (1, 2, 4, 6):
        names = [f"p{i}" for i in range(4 + 2 * extras)]
        verts = [V(name, (index % 6) * 120, (index // 6) * 160) for index, name in enumerate(names)]
        edges = [lab("p0", "p1", "red"), lab("p1", "p2", "red")]
        for index in range(extras):
            edges.append(lab(f"p{3 + 2 * index}", f"p{4 + 2 * index}", "blue"))
        drawings.append({"vertices": verts, "edges": edges})
    return drawings


def inverse_of_two(modulus):
    for candidate in range(modulus):
        if (2 * candidate) % modulus == 1:
            return candidate
    raise ValueError("2 has no inverse")


def round_robin(order):
    """Proper 1-factorization of K_{2·order}. Color of infinity–x is x."""
    modulus = 2 * order - 1
    inverse = inverse_of_two(modulus)
    finite = [str(index) for index in range(modulus)]
    verts = circle(finite, 230) + [V("inf", 0, 0)]
    edges = []
    ids = finite + ["inf"]
    for left in range(len(ids)):
        for right in range(left + 1, len(ids)):
            a, b = ids[left], ids[right]
            if "inf" in (a, b):
                color = a if b == "inf" else b
            else:
                color = str(((int(a) + int(b)) * inverse) % modulus)
            item = edge(a, b)
            item["label"] = color
            item["color"] = INK[["red", "blue", "green", "gold", "purple"][int(color) % 5]]
            edges.append(item)
    return {"vertices": verts, "edges": edges, "marked": ["inf", "0"]}


def missing_drawing(triangles):
    """A properly 3-edge-colored K4, one gold pendant, and extra green-red-blue triangles."""
    verts = [V("a", 0, 0), V("b", 200, 0), V("c", 200, 200), V("d", 0, 200), V("p", -180, 0)]
    edges = [
        lab("a", "b", "red"),
        lab("c", "d", "red"),
        lab("a", "c", "blue"),
        lab("b", "d", "blue"),
        lab("a", "d", "green"),
        lab("b", "c", "green"),
        lab("a", "p", "gold"),
    ]
    if triangles == 0:
        # triangle a,b and a new vertex, plus the pendant: rebuild smaller
        verts = [V("a", 0, 0), V("b", 200, 0), V("c", 100, 180), V("p", -180, 0)]
        edges = [lab("a", "b", "red"), lab("b", "c", "blue"), lab("c", "a", "green"), lab("a", "p", "gold")]
        return {"vertices": verts, "edges": edges}
    for index in range(triangles):
        base = 500 + index * 320
        names = [f"t{index}{suffix}" for suffix in "abc"]
        verts.extend([V(names[0], base, 0), V(names[1], base + 200, 0), V(names[2], base + 100, 180)])
        edges.extend(
            [
                lab(names[0], names[1], "red"),
                lab(names[1], names[2], "blue"),
                lab(names[2], names[0], "green"),
            ]
        )
    return {"vertices": verts, "edges": edges}


def split_drawing(order, chords):
    outer = [f"a{i}" for i in range(order)]
    inner = [f"b{i}" for i in range(order)]
    verts = circle(outer, 260) + circle(inner, 110)
    edges = cycle_edges(outer) + cycle_edges(inner)
    edges.extend(edge(outer[i], inner[i]) for i in range(order))
    for index in range(chords):
        edges.append(edge(outer[index], outer[(index + 2) % order]))
    return {"vertices": verts, "edges": edges}


def alternating_drawing(extras):
    names = ["a", "b", "c", "d", "e"] + [f"x{i}" for i in range(extras + 1)]
    verts = [V(name, index * 110, 0) for index, name in enumerate(names)]
    edges = [
        lab("a", "b", "red"),
        lab("b", "c", "blue"),
        lab("c", "d", "red"),
        lab("d", "e", "blue"),
    ]
    for index in range(extras):
        edges.append(lab(f"x{index}", f"x{index + 1}", "green"))
    return {"vertices": verts, "edges": edges, "marked": ["b"]}


def clique_edges(names):
    return [edge(names[i], names[j]) for i in range(len(names)) for j in range(i + 1, len(names))]


def violator(side):
    center = "c"
    left = [f"l{i}" for i in range(side)]
    right = [f"r{i}" for i in range(side)]
    verts = [V(center, 0, 0)]
    verts.extend(circle(left, 180, cx=-280))
    verts.extend(circle(right, 180, cx=280))
    edges = clique_edges([center] + left) + clique_edges([center] + right)
    return {"vertices": verts, "edges": edges}


def ear_graph(order):
    names = [f"k{i}" for i in range(order)]
    verts = circle(names, 180)
    edges = clique_edges(names)
    verts.append(V("e", 0, -360))
    edges.extend([edge(names[0], "e"), edge(names[1], "e")])
    return {"vertices": verts, "edges": edges}


def complete_minus(order):
    names = [f"k{i}" for i in range(order)]
    verts = circle(names, 200)
    edges = [item for item in clique_edges(names) if not (item["u"] == names[0] and item["v"] == names[1])]
    return {"vertices": verts, "edges": edges}


def chorded_cycle(order):
    names = [f"c{i}" for i in range(order)]
    return {"vertices": circle(names, 200), "edges": cycle_edges(names) + [edge(names[0], names[2])]}


def closure_drawing(order):
    """The complete graph, with every edge except one built. The closure adds that edge."""
    names = [f"k{i}" for i in range(order)]
    verts = circle(names, 200)
    edges = clique_edges(names)
    missing = edge(names[0], names[1])
    built = [item["id"] for item in edges if item["id"] != missing["id"]]
    return {"vertices": verts, "edges": edges, "built": built}


def closure_cycle():
    names = ["a", "b", "c", "d"]
    verts = [V("a", 0, 0), V("b", 220, 0), V("c", 220, 220), V("d", 0, 220)]
    cycle = cycle_edges(names)
    diagonals = [edge("a", "c"), edge("b", "d")]
    edges = cycle + diagonals
    return {"vertices": verts, "edges": edges, "built": [item["id"] for item in cycle]}


def g_n_1(order):
    """(K1 + K_{n-2}) joined to K1. The disjoint K1 is the unique degree-1 vertex."""
    apex, low = "h", "low"
    middle = [f"m{i}" for i in range(order - 2)]
    verts = [V(apex, 0, 0), V(low, -240, 0)] + circle(middle, 180, cx=220)
    edges = [edge(apex, low)] + [edge(apex, name) for name in middle] + clique_edges(middle)
    return {"vertices": verts, "edges": edges}


def text_71(bank):
    section, lecture = "7.1", 26
    definitions = [
        ("c7s1-line", "Definition 26.1", "Line graph",
         "The line graph L(G) has a vertex for each edge of G, and two of those vertices are adjacent when the edges share an endpoint.",
         "share an endpoint", ("line graph", "share an endpoint"),
         ("line graph", "vertex for each edge", "share an endpoint")),
        ("c7s1-edge-color", "Definition 26.2", "Edge coloring",
         "A k-edge-coloring assigns each edge a color from a set of k colors.",
         "k-edge-coloring", ("k-edge-coloring", "k colors"),
         ("k-edge-coloring", "each edge", "k colors")),
        ("c7s1-proper-edge", "Definition 26.2", "Proper edge coloring",
         "An edge coloring is proper when edges that share a vertex receive different colors.",
         "different colors", ("proper", "different colors"),
         ("proper", "share a vertex", "different colors")),
        ("c7s1-index", "Definition 26.2", "Chromatic index",
         "The chromatic index chi'(G) is the least k such that G has a proper k-edge-coloring.",
         "chromatic index", ("chromatic index", "chi'(G)"),
         ("chi'(G)", "proper k-edge-coloring", "chromatic index")),
        ("c7s1-multiplicity", "Definition 26.3", "Multiplicity",
         "The multiplicity mu(xy) is the number of edges with endpoints x and y, and mu(G) is the largest of those numbers.",
         "mu(G)", ("multiplicity", "mu(G)"),
         ("multiplicity", "mu(xy)", "mu(G)")),
        ("c7s1-fat", "Example 26.3", "Fat triangle",
         "The fat triangle F_k has three vertices and k parallel edges between each pair.",
         "three vertices", ("fat triangle", "three vertices"),
         ("fat triangle", "k parallel edges", "three vertices")),
        ("c7s1-factor", "Definition 26.8", "1-factorization",
         "A 1-factorization is a decomposition of a regular graph into 1-factors, and a graph that has one is 1-factorable.",
         "1-factorable", ("1-factorization", "1-factorable"),
         ("1-factorization", "1-factors", "1-factorable")),
        ("c7s1-missing", "Theorem 26.10", "Missing colors",
         "In a partial edge coloring, M(x) is the set of colors that appear on no edge at x.",
         "M(x)", ("partial edge coloring", "M(x)"),
         ("partial edge coloring", "no edge at x", "M(x)")),
        ("c7s1-fan", "Theorem 26.10", "Vizing fan",
         "A Vizing fan at an uncolored edge uv is a maximal sequence of neighbors whose colors shift along the colored edges at u.",
         "Vizing fan", ("Vizing fan", "uncolored edge"),
         ("Vizing fan", "uncolored edge", "neighbors")),
        ("c7s1-class", "Definition 26.13", "Class 1 and Class 2",
         "A simple graph is Class 1 when its chromatic index equals its maximum degree, and Class 2 when the index is one larger.",
         "Class 2", ("Class 1", "Class 2"),
         ("Class 1", "maximum degree", "Class 2")),
        ("c7s1-overfull", "Definition 26.14", "Overfull subgraph",
         "A subgraph H of a simple graph G is overfull when H has an odd number of vertices and twice its number of edges exceeds Delta(G) times n(H) minus 1.",
         "overfull", ("overfull", "odd number of vertices"),
         ("overfull", "odd number of vertices", "twice its number of edges")),
        ("c7s1-round", "Example 26.4", "Round-robin matching",
         "In the round-robin coloring of K_{2n}, the color of the edge joining two finite vertices is 2 inverse times their sum, modulo 2n minus 1.",
         "modulo 2n minus 1", ("round-robin coloring", "modulo 2n minus 1"),
         ("round-robin coloring", "2 inverse", "modulo 2n minus 1")),
    ]
    for item in definitions:
        add_text(bank, "definition", item[0], section, lecture, item[1], item[2], item[3], item[4], item[5], recall(item[6]), item[6])

    formulas = [
        ("c7s1-alpha", "Definition 26.1", "Matching number of the line graph",
         "The matching number of G equals the independence number of L(G).",
         "independence number of L(G)", ("matching number", "independence number of L(G)"),
         ("matching number", "L(G)", "independence number of L(G)"),
         "A matching of two edges gives an independent set of two vertices in the line graph.",
         "two vertices", ("two edges", "two vertices"),
         ("matching of two edges", "line graph", "two vertices")),
        ("c7s1-chi-line", "Definition 26.2", "Index and the line graph",
         "The chromatic index of G equals the chromatic number of L(G), and that number is at least the maximum degree of G.",
         "maximum degree of G", ("chromatic index", "maximum degree of G"),
         ("chromatic index", "chromatic number of L(G)", "maximum degree of G"),
         "A star with three edges has chromatic index 3, equal to its maximum degree.",
         "chromatic index 3", ("three edges", "chromatic index 3"),
         ("star", "three edges", "chromatic index 3")),
        ("c7s1-fat-chi", "Example 26.3", "Chromatic index of a fat triangle",
         "F_k has chromatic index 3k, maximum degree 2k and multiplicity k, so the index equals 3 Delta over 2 and also Delta plus mu.",
         "3k", ("chromatic index 3k", "maximum degree 2k"),
         ("chromatic index 3k", "maximum degree 2k", "multiplicity k"),
         "F_1 is a triangle, with chromatic index 3 and maximum degree 2.",
         "maximum degree 2", ("chromatic index 3", "maximum degree 2"),
         ("F_1", "chromatic index 3", "maximum degree 2")),
        ("c7s1-round-chi", "Proposition 26.5", "Coloring the even complete graph",
         "The chromatic index of K_{2n} is 2n minus 1.",
         "2n minus 1", ("K_{2n}", "2n minus 1"),
         ("chromatic index", "K_{2n}", "2n minus 1"),
         "K4 has chromatic index 3, and 2 times 2 minus 1 is 3.",
         "is 3", ("chromatic index 3", "is 3"),
         ("K4", "chromatic index 3", "is 3")),
        ("c7s1-greedy", "Proposition 26.6", "Greedy edge coloring",
         "Greedy coloring of the line graph uses at most 2 Delta minus 1 colors, so the chromatic index is at most that number.",
         "2 Delta minus 1", ("Greedy coloring", "2 Delta minus 1"),
         ("line graph", "Greedy coloring", "2 Delta minus 1"),
         "A graph of maximum degree 3 has chromatic index at most 5 by the greedy bound.",
         "at most 5", ("maximum degree 3", "at most 5"),
         ("maximum degree 3", "greedy bound", "at most 5")),
        ("c7s1-konig", "Theorem 26.7", "König's theorem",
         "Every bipartite graph, with multiple edges allowed, has chromatic index equal to its maximum degree.",
         "maximum degree", ("bipartite graph", "maximum degree"),
         ("bipartite graph", "multiple edges allowed", "maximum degree"),
         "An even cycle is bipartite of maximum degree 2, so its chromatic index is 2.",
         "chromatic index is 2", ("even cycle", "chromatic index is 2"),
         ("even cycle", "maximum degree 2", "chromatic index is 2")),
        ("c7s1-factorable", "Definition 26.8", "Regular graphs and 1-factors",
         "A k-regular loopless graph has chromatic index k if and only if it is 1-factorable.",
         "1-factorable", ("k-regular", "1-factorable"),
         ("k-regular", "chromatic index k", "1-factorable"),
         "An even cycle is 2-regular and 1-factorable, and its chromatic index is 2.",
         "chromatic index is 2", ("2-regular", "chromatic index is 2"),
         ("even cycle", "2-regular", "chromatic index is 2")),
        ("c7s1-petersen", "Example 26.9", "The Petersen graph",
         "The Petersen graph has chromatic index 4, and every 2-factor is two 5-cycles.",
         "two 5-cycles", ("chromatic index 4", "two 5-cycles"),
         ("Petersen graph", "chromatic index 4", "two 5-cycles"),
         "The drawing that colors each 5-cycle with three colors and the spokes with a fourth color is a proper 4-edge-coloring.",
         "proper 4-edge-coloring", ("fourth color", "proper 4-edge-coloring"),
         ("5-cycle", "spokes", "proper 4-edge-coloring")),
        ("c7s1-vizing", "Theorem 26.10", "Vizing's theorem",
         "Every simple graph has chromatic index at most one more than its maximum degree. Each fan in the proof has at most Delta plus 1 edges.",
         "Delta plus 1", ("simple graph", "Delta plus 1"),
         ("simple graph", "one more than its maximum degree", "Delta plus 1"),
         "A simple graph of maximum degree 3 has chromatic index 3 or 4.",
         "3 or 4", ("maximum degree 3", "3 or 4"),
         ("simple graph", "maximum degree 3", "3 or 4")),
        ("c7s1-classes", "Definition 26.13", "Which graphs are Class 1",
         "Bipartite graphs and K_{2n} are Class 1. Odd cycles, K_{2n+1} and the Petersen graph are Class 2.",
         "Class 2", ("Class 1", "Class 2"),
         ("Bipartite graphs", "K_{2n}", "Class 2"),
         "A 5-cycle has maximum degree 2 and chromatic index 3, so it is Class 2.",
         "Class 2", ("chromatic index 3", "Class 2"),
         ("5-cycle", "maximum degree 2", "Class 2")),
        ("c7s1-overfull-chi", "Proposition 26.15", "Overfull graphs are Class 2",
         "A simple graph that has an overfull subgraph is Class 2.",
         "Class 2", ("overfull subgraph", "Class 2"),
         ("simple graph", "overfull subgraph", "Class 2"),
         "K5 has 10 edges and maximum degree 4. Twice 10 exceeds 4 times 4, and 5 is odd, so K5 is overfull and Class 2.",
         "Class 2", ("10 edges", "Class 2"),
         ("K5", "maximum degree 4", "Class 2")),
    ]
    for item in formulas:
        add_formula(
            bank, item[0], section, lecture, item[1], item[2], item[3], item[4], item[5], recall(item[6]), item[6],
            item[7], item[8], item[9], recall(item[10]), item[10],
        )
    concepts = [
        ("c7s1-loop", "Definition 26.2", "Loops and parallel edges",
         "A loop has no proper edge coloring, because it meets itself at its vertex. Parallel edges are adjacent in the line graph.",
         "no proper edge coloring", ("loop", "no proper edge coloring"),
         ("loop", "Parallel edges", "line graph"), None),
        ("c7s1-euler", "Definition 26.1", "An Eulerian circuit in the line graph",
         "An Eulerian circuit of G gives a spanning cycle of L(G), by reading the edges in the order of the circuit.",
         "spanning cycle", ("Eulerian circuit", "spanning cycle"),
         ("Eulerian circuit", "L(G)", "spanning cycle"), None),
        ("c7s1-not-enough", "Example 26.3", "More than Delta plus 1",
         "With multiple edges, Delta plus 1 colors need not suffice: the fat triangle F_k needs 3k colors and its maximum degree is 2k.",
         "3k colors", ("multiple edges", "3k colors"),
         ("fat triangle", "maximum degree is 2k", "3k colors"), None),
        ("c7s1-invert", "Proposition 26.5", "Why 2 is invertible",
         "The round-robin proof uses that 2 has an inverse modulo 2n minus 1, because that modulus is odd.",
         "modulus is odd", ("inverse", "modulus is odd"),
         ("round-robin proof", "2n minus 1", "modulus is odd"), None),
        ("c7s1-blocked", "Proposition 26.6", "How many colors are blocked",
         "When an edge is colored greedily, at most Delta minus 1 other edges are already colored at each end, so at most 2 Delta minus 2 colors are blocked.",
         "2 Delta minus 2", ("each end", "2 Delta minus 2"),
         ("greedily", "Delta minus 1", "2 Delta minus 2"), None),
        ("c7s1-regularize", "Theorem 26.7", "Regularizing a bipartite graph",
         "König's proof first adds vertices and edges until the bipartite graph is regular of degree Delta. The two sides then have the same number of vertices, because both degree sums equal Delta times that number.",
         "the same number of vertices", ("regular of degree Delta", "the same number of vertices"),
         ("König's proof", "regular of degree Delta", "the same number of vertices"), None),
        ("c7s1-peel", "Algorithm 26.2", "Peeling 1-factors",
         "A regular bipartite graph has a perfect matching, and deleting it leaves a regular graph of degree one less. Repeating peels a 1-factorization.",
         "degree one less", ("perfect matching", "degree one less"),
         ("regular bipartite graph", "perfect matching", "degree one less"), None),
        ("c7s1-underlying", "Theorem 26.7", "Matchings in a multigraph",
         "A matching in a bipartite multigraph is a matching of the underlying simple graph after extra copies of an edge are deleted, and the index is still the maximum degree.",
         "underlying simple graph", ("bipartite multigraph", "underlying simple graph"),
         ("matching", "bipartite multigraph", "underlying simple graph"), None),
        ("c7s1-two-factor", "Example 26.9", "Even cycles from a 3-edge-coloring",
         "A proper 3-edge-coloring of the Petersen graph would leave, after one color is deleted, a 2-factor of even cycles. Every 2-factor is two 5-cycles, so no such coloring exists.",
         "two 5-cycles", ("even cycles", "two 5-cycles"),
         ("Petersen graph", "even cycles", "two 5-cycles"), None),
        ("c7s1-spokes", "Example 26.9", "Spokes in a 2-factor",
         "The five spokes of the Petersen graph form an edge cut. A cycle crosses that cut an even number of times, so a 2-factor uses 0, 2, or 4 spokes.",
         "0, 2, or 4", ("edge cut", "0, 2, or 4"),
         ("five spokes", "edge cut", "0, 2, or 4"), None),
        ("c7s1-cases", "Example 26.9", "The three spoke counts",
         "Zero spokes leaves the outer and inner 5-cycles. Two spokes force a vertex of degree 3 in the 2-factor. Four spokes also close into two 5-cycles.",
         "two 5-cycles", ("Two spokes", "two 5-cycles"),
         ("Zero spokes", "Two spokes", "two 5-cycles"), None),
        ("c7s1-nonempty", "Theorem 26.10", "A missing color",
         "With Delta plus 1 colors, every vertex of a simple graph misses a color, because its degree is at most Delta.",
         "misses a color", ("Delta plus 1 colors", "misses a color"),
         ("simple graph", "Delta plus 1 colors", "misses a color"), None),
        ("c7s1-rules", "Theorem 26.10", "Fan rules",
         "Along a Vizing fan the colors at u are distinct, the color shifted onto each later edge was missing at that neighbor, and the fan index increases.",
         "fan index increases", ("colors at u are distinct", "fan index increases"),
         ("Vizing fan", "colors at u are distinct", "fan index increases"), None),
        ("c7s1-shift", "Lemma 26.11", "The shift",
         "Uncoloring the fan edges and shifting each color one step toward the uncolored edge keeps the coloring proper.",
         "keeps the coloring proper", ("shifting each color", "keeps the coloring proper"),
         ("Uncoloring the fan edges", "shifting each color", "keeps the coloring proper"), None),
        ("c7s1-order", "Remark 26.12", "Switch, then shift",
         "In the augmentation, the two-colored path is switched before the fan is shifted. Reversing that order can color an edge with a color still present at its other end.",
         "before the fan is shifted", ("two-colored path", "before the fan is shifted"),
         ("augmentation", "two-colored path", "before the fan is shifted"), None),
        ("c7s1-simple", "Theorem 26.10", "Why simplicity is used",
         "Vizing's theorem is stated for simple graphs. A repeated edge at the uncolored pair would be a second edge of a color the fan treats as missing.",
         "simple graphs", ("Vizing's theorem", "simple graphs"),
         ("Vizing's theorem", "repeated edge", "simple graphs"), None),
        ("c7s1-match-bound", "Proposition 26.15", "Matchings in an odd subgraph",
         "In a proper Delta-edge-coloring, each color meets an odd subgraph H in a matching of at most (n(H) minus 1) over 2 edges.",
         "(n(H) minus 1) over 2", ("odd subgraph", "(n(H) minus 1) over 2"),
         ("proper Delta-edge-coloring", "matching", "(n(H) minus 1) over 2"), None),
        ("c7s1-k5-over", "Proposition 26.15", "The odd complete graph is overfull",
         "K_{2n+1} is overfull: twice the number of edges is 2n times 2n plus 1, which is greater than 2n times 2n.",
         "greater than 2n times 2n", ("K_{2n+1}", "greater than 2n times 2n"),
         ("K_{2n+1}", "twice the number of edges", "greater than 2n times 2n"), None),
    ]
    for item in concepts:
        add_text(bank, "concept", item[0], section, lecture, item[1], item[2], item[3], item[4], item[5], recall(item[6]), item[6], cited=item[7])


def text_72(bank):
    section, lecture = "7.2", 27
    definitions = [
        ("c7s2-cycle", "Definition 27.1", "Hamiltonian cycle",
         "A Hamiltonian cycle is a spanning cycle, and a graph that has one is Hamiltonian.",
         "spanning cycle", ("Hamiltonian cycle", "spanning cycle"),
         ("Hamiltonian cycle", "spanning cycle", "Hamiltonian")),
        ("c7s2-path", "Definition 27.1", "Hamiltonian path",
         "A Hamiltonian path is a spanning path through every vertex.",
         "spanning path", ("Hamiltonian path", "spanning path"),
         ("Hamiltonian path", "spanning path", "every vertex")),
        ("c7s2-closure", "Definition 27.8", "Hamiltonian closure",
         "The closure C(G) is obtained by repeatedly adding an edge between nonadjacent vertices whose current degrees sum to at least n, until no such pair remains.",
         "closure", ("closure", "C(G)"),
         ("closure", "nonadjacent vertices", "at least n")),
        ("c7s2-closed", "Theorem 27.11", "Closed graph",
         "A graph is closed when it equals its Hamiltonian closure.",
         "closed", ("closed", "Hamiltonian closure"),
         ("closed", "equals", "Hamiltonian closure")),
        ("c7s2-chvatal", "Theorem 27.11", "Chvátal's condition",
         "Chvátal's condition says that for every i with 1 at most i and i less than n over 2, the ith degree exceeds i or the degree in position n minus i is at least n minus i.",
         "n over 2", ("Chvátal's condition", "n over 2"),
         ("Chvátal's condition", "ith degree", "n over 2")),
        ("c7s2-dominate", "Example 27.13", "Termwise domination",
         "A degree sequence dominates another termwise when its entries, written in nondecreasing order, are at least as large in every position.",
         "termwise", ("dominates", "termwise"),
         ("degree sequence", "nondecreasing order", "termwise")),
        ("c7s2-extremal", "Example 27.13", "The extremal graph",
         "The extremal graph G_{n,i} is the join of K_i with the disjoint union of K_i and K_{n minus 2i}.",
         "G_{n,i}", ("extremal graph", "G_{n,i}"),
         ("extremal graph", "join", "G_{n,i}")),
        ("c7s2-simple", "Definition 27.1", "Simple graphs in this section",
         "In this section a graph is Hamiltonian exactly when the simple graph obtained by deleting loops and extra copies of edges is Hamiltonian.",
         "deleting loops", ("simple graph", "deleting loops"),
         ("Hamiltonian", "simple graph", "deleting loops")),
    ]
    for item in definitions:
        add_text(bank, "definition", item[0], section, lecture, item[1], item[2], item[3], item[4], item[5], recall(item[6]), item[6])
    formulas = [
        ("c7s2-connected", "Definition 27.1", "Necessary connectivity",
         "A Hamiltonian graph on at least 3 vertices is 2-connected. A Hamiltonian bipartite graph has its two parts of equal size.",
         "equal size", ("2-connected", "equal size"),
         ("at least 3 vertices", "2-connected", "equal size"),
         "A bipartite graph with parts of sizes 2 and 3 has no spanning cycle.",
         "no spanning cycle", ("sizes 2 and 3", "no spanning cycle"),
         ("bipartite graph", "sizes 2 and 3", "no spanning cycle")),
        ("c7s2-segments", "Proposition 27.2", "Components after deletion",
         "If G is Hamiltonian, then for every nonempty set S of vertices the graph G minus S has at most as many components as the size of S.",
         "the size of S", ("nonempty set S", "the size of S"),
         ("Hamiltonian", "nonempty set S", "the size of S"),
         "Deleting one vertex of a cycle leaves a path, which is one component.",
         "one component", ("one vertex", "one component"),
         ("cycle", "one vertex", "one component")),
        ("c7s2-example", "Example 27.3", "The condition is not sufficient",
         "A bipartite graph with two parts of size 10 can fail the component condition at a set of two vertices and therefore is not Hamiltonian. The Petersen graph meets the condition and is non-Hamiltonian as well.",
         "not Hamiltonian", ("two parts of size 10", "not Hamiltonian"),
         ("two parts of size 10", "Petersen graph", "not Hamiltonian"),
         "Deleting the two vertices a and b of that bipartite example leaves three components.",
         "three components", ("two vertices a and b", "three components"),
         ("a and b", "bipartite example", "three components")),
        ("c7s2-sharp", "Example 27.5", "Sharpness of the degree bound",
         "Two cliques that share one vertex, of orders floor of (n plus 1) over 2 and ceil of (n plus 1) over 2, give a non-Hamiltonian graph of minimum degree floor of (n minus 1) over 2.",
         "non-Hamiltonian", ("share one vertex", "non-Hamiltonian"),
         ("Two cliques", "share one vertex", "non-Hamiltonian"),
         "For odd n, the complete bipartite graph with parts (n minus 1) over 2 and (n plus 1) over 2 is another non-Hamiltonian example.",
         "non-Hamiltonian example", ("odd n", "non-Hamiltonian example"),
         ("odd n", "complete bipartite graph", "non-Hamiltonian example")),
        ("c7s2-dirac", "Theorem 27.6", "Dirac's theorem",
         "A simple graph on at least 3 vertices with minimum degree at least n over 2 is Hamiltonian.",
         "n over 2", ("simple graph", "n over 2"),
         ("simple graph", "at least 3 vertices", "n over 2"),
         "K3 has minimum degree 2, and 2 is at least 3 over 2.",
         "3 over 2", ("minimum degree 2", "3 over 2"),
         ("K3", "minimum degree 2", "3 over 2")),
        ("c7s2-ore", "Lemma 27.7", "Ore's lemma",
         "If u and v are nonadjacent and the sum of their degrees is at least n, then G is Hamiltonian if and only if G plus the edge uv is Hamiltonian. The sets S and T of path indices then meet.",
         "S and T", ("at least n", "S and T"),
         ("nonadjacent", "at least n", "S and T"),
         "On 4 vertices, two nonadjacent vertices of degree 2 have degree sum 4.",
         "degree sum 4", ("4 vertices", "degree sum 4"),
         ("4 vertices", "degree 2", "degree sum 4")),
        ("c7s2-bondy", "Theorem 27.10", "Bondy–Chvátal",
         "A simple graph is Hamiltonian if and only if its closure is Hamiltonian.",
         "its closure is Hamiltonian", ("simple graph", "its closure is Hamiltonian"),
         ("simple graph", "Hamiltonian", "its closure is Hamiltonian"),
         "The closure of a 4-cycle is K4, which is Hamiltonian, so the 4-cycle is Hamiltonian.",
         "the 4-cycle is Hamiltonian", ("K4", "the 4-cycle is Hamiltonian"),
         ("4-cycle", "K4", "the 4-cycle is Hamiltonian")),
        ("c7s2-chvatal-thm", "Theorem 27.11", "Chvátal's theorem",
         "A simple graph on at least 3 vertices that satisfies Chvátal's condition is Hamiltonian.",
         "Hamiltonian", ("Chvátal's condition", "Hamiltonian"),
         ("at least 3 vertices", "Chvátal's condition", "Hamiltonian"),
         "K3 has degrees 2, 2, 2. The only index below 3 over 2 is 1, and the first degree 2 exceeds 1.",
         "exceeds 1", ("degrees 2, 2, 2", "exceeds 1"),
         ("K3", "degrees 2, 2, 2", "exceeds 1")),
        ("c7s2-sequence", "Example 27.13", "The extreme sequence",
         "If Chvátal's condition fails at i, the termwise largest such degree sequence is realized only by G_{n,i}. Deleting the clique of i universal vertices leaves i plus 1 components.",
         "i plus 1 components", ("G_{n,i}", "i plus 1 components"),
         ("Chvátal's condition fails at i", "G_{n,i}", "i plus 1 components"),
         "For n = 5 and i = 1, deleting the one universal vertex leaves 2 components.",
         "2 components", ("n = 5 and i = 1", "2 components"),
         ("n = 5 and i = 1", "universal vertex", "2 components")),
        ("c7s2-join-path", "Remark 27.15", "Paths and a new vertex",
         "For a graph on at least 2 vertices, G has a Hamiltonian path if and only if the join of G with K1 is Hamiltonian.",
         "Hamiltonian path", ("at least 2 vertices", "Hamiltonian path"),
         ("at least 2 vertices", "join of G with K1", "Hamiltonian path"),
         "A single edge, joined to a new vertex adjacent to both ends, becomes a triangle.",
         "a triangle", ("single edge", "a triangle"),
         ("single edge", "new vertex", "a triangle")),
        ("c7s2-path-cond", "Theorem 27.16", "A degree condition for paths",
         "If for every i with 1 at most i and i less than (n plus 1) over 2, the ith degree is at least i or the degree in position n plus 1 minus i is at least n minus i, then G has a Hamiltonian path.",
         "Hamiltonian path", ("(n plus 1) over 2", "Hamiltonian path"),
         ("ith degree", "(n plus 1) over 2", "Hamiltonian path"),
         "A path on 3 vertices has a Hamiltonian path, and the join with K1 is a fan on 4 vertices.",
         "fan on 4 vertices", ("path on 3 vertices", "fan on 4 vertices"),
         ("path on 3 vertices", "Hamiltonian path", "fan on 4 vertices")),
        ("c7s2-erdos", "Theorem 27.17", "Chvátal–Erdős",
         "If the connectivity of G is at least its independence number, and G is not K2, then G is Hamiltonian.",
         "not K2", ("connectivity", "not K2"),
         ("connectivity", "independence number", "not K2"),
         "K3 has connectivity 2 and independence number 1, so the theorem applies.",
         "independence number 1", ("connectivity 2", "independence number 1"),
         ("K3", "connectivity 2", "independence number 1")),
    ]
    for item in formulas:
        add_formula(
            bank, item[0], section, lecture, item[1], item[2], item[3], item[4], item[5], recall(item[6]), item[6],
            item[7], item[8], item[9], recall(item[10]), item[10],
        )
    concepts = [
        ("c7s2-count", "Proposition 27.2", "Counting segments",
         "Deleting S from a Hamiltonian cycle leaves at most as many paths as the size of S, and every component of G minus S contains one of those paths.",
         "the size of S", ("Hamiltonian cycle", "the size of S"),
         ("Deleting S", "Hamiltonian cycle", "the size of S"), None),
        ("c7s2-forced", "Example 27.3", "Degree 2 forces edges",
         "Three vertices of degree 2 can force all six of their edges into every Hamiltonian cycle, and three of those edges can meet one vertex. The component condition can hold and the graph can still fail to be Hamiltonian.",
         "one vertex", ("degree 2", "one vertex"),
         ("degree 2", "six of their edges", "one vertex"), None),
        ("c7s2-petersen", "Example 27.3", "Petersen is not Hamiltonian",
         "A Hamiltonian cycle of the Petersen graph would be a 2-factor isomorphic to a 10-cycle. Every 2-factor is two 5-cycles, by the edge-coloring argument of Lecture 26.",
         "two 5-cycles", ("10-cycle", "two 5-cycles"),
         ("Petersen graph", "10-cycle", "two 5-cycles"), None),
        ("c7s2-counter", "Theorem 27.6", "From Ore to Dirac",
         "A non-Hamiltonian graph of minimum degree at least n over 2 can be edged up to a maximal counterexample. That graph is not complete, and some nonadjacent pair has degree sum at least n, so Ore's lemma applies.",
         "Ore's lemma", ("maximal counterexample", "Ore's lemma"),
         ("minimum degree", "maximal counterexample", "Ore's lemma"), None),
        ("c7s2-k2", "Theorem 27.6", "Why at least 3 vertices",
         "Dirac's hypothesis needs at least 3 vertices. K2 has minimum degree equal to n over 2 and has no cycle.",
         "no cycle", ("K2", "no cycle"),
         ("at least 3 vertices", "K2", "no cycle"), None),
        ("c7s2-crossover", "Algorithm 27.1", "The crossover",
         "Given a spanning path from u to v and an index in both S and T, the cycle uses the edge from u to the next path vertex, jumps along the path to v, and returns along the earlier path edge to v. The path edge between those two indices is dropped.",
         "is dropped", ("spanning path", "is dropped"),
         ("spanning path", "both S and T", "is dropped"), None),
        ("c7s2-four", "Lemma 27.7", "Why at least 4 vertices",
         "Ore's lemma uses at least 4 vertices: the nonadjacent vertices have degree at most n minus 2, and those degrees already sum to at least n.",
         "n minus 2", ("at least 4 vertices", "n minus 2"),
         ("Ore's lemma", "at least 4 vertices", "n minus 2"), None),
        ("c7s2-order", "Lemma 27.9", "The closure is well defined",
         "The closure does not depend on the order of the added edges. An edge added in one run still has degree sum at least n in the graph produced by the other run.",
         "does not depend", ("does not depend", "order of the added edges"),
         ("closure", "order of the added edges", "does not depend"), None),
        ("c7s2-undo", "Algorithm 27.2", "Undoing the closure",
         "If the closure is complete, any cyclic order is a Hamiltonian cycle of that complete graph. Deleting the added edges in reverse order and applying the crossover produces a Hamiltonian cycle of the original graph.",
         "crossover", ("reverse order", "crossover"),
         ("closure is complete", "reverse order", "crossover"), None),
        ("c7s2-preserve", "Theorem 27.11", "The condition survives edges",
         "Adding an edge does not decrease any term of the sorted degree sequence, so a graph that satisfies Chvátal's condition still satisfies it after the closure edges are added.",
         "sorted degree sequence", ("Adding an edge", "sorted degree sequence"),
         ("Adding an edge", "Chvátal's condition", "sorted degree sequence"), None),
        ("c7s2-closed-case", "Pitfall 27.12", "A closed graph that is not complete",
         "A closed graph other than the complete graph fails Chvátal's condition. If the minimum degree is 0, the failure is at i = 1, not at i = 0, where the condition says nothing.",
         "i = 1", ("minimum degree is 0", "i = 1"),
         ("closed graph", "minimum degree is 0", "i = 1"), None),
        ("c7s2-monotone", "Pitfall 27.14", "The monotone reading",
         "The sequence 2, 2, 2, 2, 2 fails Chvátal's condition, but its only realization is the 5-cycle, which is Hamiltonian. The proved reading is monotone: a sequence satisfies the condition exactly when every graph with a larger sorted degree sequence is Hamiltonian.",
         "the 5-cycle", ("fails Chvátal's condition", "the 5-cycle"),
         ("2, 2, 2, 2, 2", "fails Chvátal's condition", "the 5-cycle"), None),
        ("c7s2-join-proof", "Theorem 27.16", "Degrees of the join",
         "The path theorem joins G to one extra vertex. Every old degree increases by 1, and that vertex has degree n. The resulting sequence satisfies Chvátal's condition.",
         "increases by 1", ("extra vertex", "increases by 1"),
         ("path theorem", "extra vertex", "increases by 1"), None),
        ("c7s2-neighbor", "Theorem 27.17", "No successor meets the component",
         "If a longest cycle misses a component H, no successor of a neighbor of H is adjacent to H. Otherwise a path through H would lengthen the cycle.",
         "lengthen the cycle", ("successor", "lengthen the cycle"),
         ("longest cycle", "successor", "lengthen the cycle"), None),
        ("c7s2-independent", "Theorem 27.17", "The successors are independent",
         "Those successors are pairwise nonadjacent. An edge between two of them, together with a path through H, would again lengthen the cycle. The successors plus a vertex of H then exceed the independence number.",
         "independence number", ("pairwise nonadjacent", "independence number"),
         ("successors", "pairwise nonadjacent", "independence number"), None),
        ("c7s2-algorithm", "Algorithm 27.3", "Cycle or certificate",
         "The extension algorithm lengthens a cycle or stops with a separating set U and an independent set of size one more than the size of U. In the second case the connectivity is less than the independence number.",
         "independence number", ("separating set U", "independence number"),
         ("extension algorithm", "separating set U", "independence number"), None),
    ]
    for item in concepts:
        add_text(bank, "concept", item[0], section, lecture, item[1], item[2], item[3], item[4], item[5], recall(item[6]), item[6], cited=item[7])


def ident_71(bank):
    section, lecture = "7.1", 26
    add_level(
        bank, "c7s1-single", section, lecture, "Definition 26.2", "Singleton color", "edge",
        "Identify the edges of the color that is used only once.",
        "One edge is red and the path edges are blue, so red is the only color used once.",
        singleton_drawings(),
    )
    add_level(
        bank, "c7s1-conflict", section, lecture, "Definition 26.2", "Conflicting color", "edge",
        "Identify the edges that share both a vertex and a color.",
        "The two red edges share a vertex. Each blue edge is a matching edge of its own color class.",
        conflict_drawings(),
    )
    add_level(
        bank, "c7s1-class", section, lecture, "Proposition 26.5", "Color class", "edge",
        "Identify every edge of the color on the edge joining the two marked vertices.",
        "The marked vertices are the infinity vertex and vertex 0. Their color class is a 1-factor of the round-robin coloring.",
        [round_robin(order) for order in (2, 3, 4, 5)],
    )
    add_level(
        bank, "c7s1-missing", section, lecture, "Theorem 26.10", "Missing color", "vertex",
        "Identify the vertex that misses the most colors.",
        "The pendant vertex sees only gold. Every other vertex sees more of the palette.",
        [missing_drawing(triangles) for triangles in (0, 1, 2, 4)],
    )
    add_level(
        bank, "c7s1-split", section, lecture, "Example 26.9", "Split matching", "edge",
        "Identify the unique perfect matching whose deletion leaves two equal components.",
        "The spokes join the two cycles. Deleting them leaves those cycles, and no other perfect matching does.",
        [split_drawing(order, chords) for order, chords in ((3, 0), (4, 1), (5, 2), (6, 4))],
    )
    add_level(
        bank, "c7s1-alternate", section, lecture, "Remark 26.12", "Alternating edges", "edge",
        "Identify the edges in the two-colored component of the marked vertex.",
        "The marked vertex sees red and blue. Those edges form one path, and the green edges use a third color.",
        [alternating_drawing(extras) for extras in (2, 4, 6, 8)],
    )


def ident_72(bank):
    section, lecture = "7.2", 27
    add_level(
        bank, "c7s2-violate", section, lecture, "Proposition 27.2", "Violating set", "vertex",
        "Identify the vertices of the unique minimal set S with more components in G minus S than the size of S.",
        "The shared vertex of the two cliques is a cut-vertex. Deleting it leaves two components.",
        [violator(side) for side in (2, 3, 4, 5)],
    )
    add_level(
        bank, "c7s2-forced", section, lecture, "Example 27.3", "Degree-2 edge", "edge",
        "Identify the edges incident to a degree-2 vertex.",
        "The ear vertex has degree 2. Its two edges are the edges forced by that degree, except on the triangle where the third vertex also has degree 2.",
        [ear_graph(order) for order in (3, 4, 5, 6)],
    )
    add_level(
        bank, "c7s2-ore", section, lecture, "Lemma 27.7", "Ore pair", "vertex",
        "Identify the unique nonadjacent pair whose degrees sum to at least n.",
        "The graph is a complete graph minus one edge. That missing edge joins the only pair to which Ore's hypothesis applies.",
        [complete_minus(order) for order in (4, 5, 6, 8)],
    )
    add_level(
        bank, "c7s2-cycle", section, lecture, "Definition 27.1", "Off-cycle edge", "edge",
        "Identify the edges that lie on no Hamiltonian cycle.",
        "The graph is a cycle plus one chord. The cycle is the only Hamiltonian cycle, so the chord lies on none.",
        [chorded_cycle(order) for order in (4, 5, 7, 9)],
    )
    add_level(
        bank, "c7s2-closure", section, lecture, "Definition 27.8", "Closure edge", "edge",
        "Identify the edges that the closure adds. The built edges are the original graph.",
        "The built edges are the graph before the closure. The remaining edges are exactly the ones the degree-sum rule adds.",
        [closure_cycle(), closure_drawing(4), closure_drawing(5), closure_drawing(6)],
    )
    add_level(
        bank, "c7s2-low", section, lecture, "Example 27.13", "Low degree", "vertex",
        "Identify the unique vertex of minimum degree in G_{n,1}.",
        "G_{n,1} joins K1 to a disjoint K1 plus a clique. The disjoint vertex has degree 1, and every other degree is larger.",
        [g_n_1(order) for order in (5, 6, 8, 11)],
    )


def review():
    problems = []
    for path in sorted((ROOT / "quiz_mode" / "chapter_7").rglob("*.json")):
        data = json.loads(path.read_text(encoding="utf-8"))
        blanks = data.get("blanks")
        if not blanks:
            continue
        folded = [blank.casefold() for blank in blanks]
        if len(folded) != len(set(folded)):
            problems.append(f"{data['id']} repeated blank {blanks}")
        if data.get("difficulty") != "extreme":
            for blank in blanks:
                if blank and blank in data.get("prompt", ""):
                    problems.append(f"{data['id']} still shows {blank!r}")
    return problems


def main():
    bank = __import__("quiz_mode.tools.emit", fromlist=["Bank"]).Bank()
    text_71(bank)
    text_72(bank)
    ident_71(bank)
    ident_72(bank)
    if bank.errors:
        print(f"{len(bank.errors)} build errors")
        for error in bank.errors[:40]:
            print("-", error)
        return 1
    target = ROOT / "quiz_mode" / "chapter_7"
    if target.exists():
        shutil.rmtree(target)
    count = bank.write()
    problems = review()
    if problems:
        print(f"{len(problems)} blank problems")
        for problem in problems[:40]:
            print("-", problem)
        return 1
    print(f"wrote {count} question files")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
