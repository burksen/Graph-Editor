"""Build the Chapter 5 quiz bank.

Run from the repository root:

    python3 quiz_mode/tools/build_ch5.py
"""

from __future__ import annotations

import json
import math
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from quiz_mode.tools.build_ch4 import (  # noqa: E402
    ARROWS,
    add_formula,
    add_ident,
    add_text,
    prompts,
)
from quiz_mode.tools.emit import V, cycle_edges, edge  # noqa: E402

DIRECT = {"arrows": True}


def recall(blanks):
    return "Recall " + " ".join("____" for _ in blanks) + "."


def grid(names, gap=110, columns=5):
    return [V(name, (index % columns) * gap, (index // columns) * gap) for index, name in enumerate(names)]


def circle(names, radius, cx=0, cy=0):
    verts = []
    count = len(names)
    for index, name in enumerate(names):
        angle = -math.pi / 2 + 2 * math.pi * index / count
        verts.append(V(name, round(cx + radius * math.cos(angle)), round(cy + radius * math.sin(angle))))
    return verts


def cycle_plus_tail(length, tail):
    names = [f"c{i}" for i in range(length)]
    radius = max(120, int(50 / (2 * math.sin(math.pi / length)) + 2))
    verts = circle(names, radius)
    edges = cycle_edges(names)
    previous = names[0]
    for index in range(tail):
        name = f"t{index}"
        verts.append(V(name, -radius - 160 - index * 100, 0))
        edges.append(edge(previous, name))
        previous = name
    return verts, edges


def clique_plus_tail(size, tail):
    names = [f"k{i}" for i in range(size)]
    verts = circle(names, 110)
    edges = [edge(a, b) for i, a in enumerate(names) for b in names[i + 1 :]]
    previous = names[0]
    for index in range(tail):
        name = f"t{index}"
        verts.append(V(name, -280 - index * 100, 0))
        edges.append(edge(previous, name))
        previous = name
    return verts, edges


def tournament(order):
    names = [f"v{i}" for i in range(order)]
    verts = [V(name, index * 90, 0) for index, name in enumerate(names)]
    edges = []
    for left in range(order):
        for right in range(left + 1, order):
            edges.append(
                {
                    "id": f"{names[left]}>{names[right]}",
                    "u": names[left],
                    "v": names[right],
                    "directed": True,
                }
            )
    return verts, edges


def mycielski(order):
    """Mycielski graph of K_order. Vertices v, u, and w."""
    original = [f"v{i}" for i in range(order)]
    copies = [f"u{i}" for i in range(order)]
    names = original + copies + ["w"]
    verts = grid(names, gap=120, columns=order)
    edges = [edge(original[i], original[j]) for i in range(order) for j in range(i + 1, order)]
    for index, vertex in enumerate(original):
        for other in original:
            if other != vertex:
                edges.append(edge(copies[index], other))
        edges.append(edge(copies[index], "w"))
    return verts, edges


def complete_multipartite(parts):
    names = []
    groups = []
    for index, size in enumerate(parts):
        group = [f"p{index}v{j}" for j in range(size)]
        groups.append(group)
        names.extend(group)
    verts = []
    for index, group in enumerate(groups):
        verts.extend(circle(group, 70 + 12 * len(group), cx=index * 420, cy=0))
    edges = []
    for left in range(len(groups)):
        for right in range(left + 1, len(groups)):
            for a in groups[left]:
                for b in groups[right]:
                    edges.append(edge(a, b))
    return verts, edges


def independent_host(clique):
    """Two nonadjacent vertices, both joined to every vertex of a clique."""
    verts = [V("a", 0, 0), V("b", 0, 200)]
    edges = []
    for index in range(clique):
        name = f"k{index}"
        verts.append(V(name, 240, index * 90))
        edges.append(edge("a", name))
        edges.append(edge("b", name))
    for left in range(clique):
        for right in range(left + 1, clique):
            edges.append(edge(f"k{left}", f"k{right}"))
    return verts, edges


def path_graph(length):
    names = [f"p{i}" for i in range(length)]
    return [V(name, index * 90, 0) for index, name in enumerate(names)], [
        edge(names[i], names[i + 1]) for i in range(length - 1)
    ]


def far_tree(arm):
    """Root x, a long arm of `arm` extra vertices, and one short stub."""
    verts = [V("x", 0, 0), V("s", 0, 140)]
    edges = [edge("x", "s")]
    previous = "x"
    for index in range(arm):
        name = f"a{index}"
        verts.append(V(name, (index + 1) * 110, 0))
        edges.append(edge(previous, name))
        previous = name
    return verts, edges


def subdivide_k4(times):
    """K4 with every edge subdivided `times` times. Branch vertices stay degree 3."""
    branch = ["a", "b", "c", "d"]
    verts = circle(branch, 160)
    edges = []
    pairs = [(branch[i], branch[j]) for i in range(4) for j in range(i + 1, 4)]
    for index, (left, right) in enumerate(pairs):
        previous = left
        for step in range(times):
            name = f"s{index}_{step}"
            # park subdivision vertices away from the branch circle
            verts.append(V(name, -420 + index * 70, 220 + step * 80))
            edges.append(edge(previous, name))
            previous = name
        edges.append(edge(previous, right))
    return verts, edges


# ---------------------------------------------------------------------------
# Text
# ---------------------------------------------------------------------------

def section_51_text(bank):
    section, lecture = "5.1", 20
    rows = [
        ("c5s1-coloring", "Definition 20.1", "k-coloring",
         "A k-coloring is a map from the vertices to a set of k colors, and the vertices of one color form a color class.",
         "color class", ("k-coloring", "color class"),
         ("k-coloring", "k colors", "color class")),
        ("c5s1-proper", "Definition 20.1", "Proper coloring",
         "A coloring is proper when adjacent vertices receive different colors.",
         "different colors", ("proper", "different colors"),
         ("proper", "adjacent vertices", "different colors")),
        ("c5s1-chi", "Definition 20.1", "Chromatic number",
         "A graph is k-colorable when it has a proper k-coloring, and the chromatic number chi(G) is the least such k.",
         "chi(G)", ("k-colorable", "chi(G)"),
         ("k-colorable", "proper k-coloring", "chi(G)")),
        ("c5s1-partite", "Definition 20.1", "k-partite",
         "A graph is k-colorable exactly when its vertices are a union of k independent sets, so k-colorable and k-partite mean the same thing.",
         "k-partite", ("k independent sets", "k-partite"),
         ("k independent sets", "k-colorable", "k-partite")),
        ("c5s1-chromatic", "Definition 20.2", "k-chromatic",
         "A graph is k-chromatic when chi(G) equals k, and a proper coloring that uses exactly those k colors is called optimal.",
         "optimal", ("k-chromatic", "optimal"),
         ("k-chromatic", "chi(G) equals k", "optimal")),
        ("c5s1-critical", "Definition 20.2", "k-critical",
         "A graph is k-critical when its chromatic number is k and every proper subgraph has a strictly smaller chromatic number.",
         "k-critical", ("k-critical", "proper subgraph"),
         ("k-critical", "chromatic number is k", "proper subgraph")),
        ("c5s1-omega", "Definition 20.5", "Clique number",
         "The clique number omega(G) is the maximum size of a set of pairwise adjacent vertices.",
         "omega(G)", ("clique number", "pairwise adjacent"),
         ("clique number", "omega(G)", "pairwise adjacent")),
        ("c5s1-product", "Definition 20.8", "Cartesian product",
         "In the cartesian product, (u, v) is adjacent to (u', v') when the first coordinates agree and the second coordinates are adjacent, or the second coordinates agree and the first coordinates are adjacent.",
         "cartesian product", ("cartesian product", "first coordinates agree"),
         ("cartesian product", "first coordinates agree", "second coordinates agree")),
        ("c5s1-greedy", "Algorithm 20.2", "Greedy coloring",
         "Greedy coloring along an ordering gives each vertex the least positive integer that is not a color of an earlier neighbor.",
         "earlier neighbor", ("Greedy coloring", "earlier neighbor"),
         ("Greedy coloring", "least positive integer", "earlier neighbor")),
        ("c5s1-intervals", "Definition 20.13", "Interval representation",
         "An interval representation assigns each vertex a closed real interval so that distinct vertices are adjacent exactly when their intervals intersect.",
         "closed real interval", ("interval representation", "intervals intersect"),
         ("interval representation", "closed real interval", "intervals intersect")),
        ("c5s1-interval-graph", "Definition 20.13", "Interval graph",
         "A graph that has an interval representation is an interval graph.",
         "interval graph", ("interval representation", "interval graph"),
         ("interval representation", "interval graph", "has an interval representation")),
        ("c5s1-ell", "Theorem 20.19", "Longest path length",
         "For a digraph D, ell(D) is the number of edges in a longest directed path.",
         "longest directed path", ("ell(D)", "longest directed path"),
         ("ell(D)", "number of edges", "longest directed path")),
        ("c5s1-orientation", "Theorem 20.19", "Orientation",
         "An orientation of a loopless graph assigns one direction to each edge.",
         "one direction", ("orientation", "one direction"),
         ("orientation", "loopless graph", "one direction")),
    ]
    for stem, source, term, statement, easy, medium, hard in rows:
        add_text(bank, "definition", stem, section, lecture, source, term, statement, easy, medium, recall(hard), hard)

    formulas = [
        ("c5s1-three", "Example 20.3", "Three-chromatic examples",
         "The 5-cycle and the Petersen graph both have chromatic number 3.",
         "chromatic number 3", ("5-cycle", "chromatic number 3"),
         ("5-cycle", "Petersen graph", "chromatic number 3"),
         "Each of the 5-cycle and the Petersen graph has an odd cycle, and each has a proper coloring with 3 colors.",
         "3 colors", ("odd cycle", "3 colors"),
         ("odd cycle", "proper coloring", "3 colors")),
        ("c5s1-small-critical", "Example 20.4", "Small critical graphs",
         "K1 is the only 1-critical graph, and K2 is the only 2-critical graph.",
         "2-critical", ("1-critical", "2-critical"),
         ("K1", "1-critical", "2-critical"),
         "A second edge parallel to the single edge of K2 keeps the chromatic number at 2, so that multigraph is not 2-critical.",
         "not 2-critical", ("chromatic number at 2", "not 2-critical"),
         ("parallel", "chromatic number at 2", "not 2-critical")),
        ("c5s1-bounds", "Proposition 20.6", "Clique and cover bounds",
         "For every graph with at least one vertex, the chromatic number is at least the clique number and at least n(G) divided by the independence number.",
         "clique number", ("chromatic number", "clique number"),
         ("at least one vertex", "clique number", "independence number"),
         "The complete graph K4 meets both bounds with chromatic number 4, clique number 4, and independence number 1.",
         "independence number 1", ("chromatic number 4", "independence number 1"),
         ("K4", "chromatic number 4", "independence number 1")),
        ("c5s1-join", "Example 20.7", "Odd cycle joined to a clique",
         "For r at least 2 and s at least 1, the join of a cycle of length 2r + 1 with Ks has clique number s + 2 and chromatic number s + 3.",
         "s + 3", ("clique number s + 2", "s + 3"),
         ("2r + 1", "clique number s + 2", "s + 3"),
         "The join of the 5-cycle with K1 has clique number 3 and chromatic number 4.",
         "chromatic number 4", ("clique number 3", "chromatic number 4"),
         ("5-cycle", "clique number 3", "chromatic number 4")),
        ("c5s1-box", "Proposition 20.9", "Product chromatic number",
         "The chromatic number of a cartesian product equals the larger of the chromatic numbers of the factors.",
         "larger", ("cartesian product", "larger"),
         ("chromatic number", "cartesian product", "larger"),
         "The cartesian product of the 5-cycle with K2 has chromatic number 3.",
         "chromatic number 3", ("5-cycle", "chromatic number 3"),
         ("cartesian product", "K2", "chromatic number 3")),
        ("c5s1-delta", "Proposition 20.11", "Degree plus one",
         "Every loopless graph has chromatic number at most one more than its maximum degree.",
         "maximum degree", ("chromatic number", "maximum degree"),
         ("loopless graph", "chromatic number", "maximum degree"),
         "A 3-regular loopless graph has chromatic number at most 4.",
         "at most 4", ("3-regular", "at most 4"),
         ("3-regular", "loopless graph", "at most 4")),
        ("c5s1-welsh", "Proposition 20.12", "Welsh-Powell bound",
         "If the degrees are d1 at least d2 and so on down to dn, then the chromatic number is at most 1 plus the maximum of min{di, i - 1}.",
         "min{di, i - 1}", ("chromatic number", "min{di, i - 1}"),
         ("d1 at least d2", "chromatic number", "min{di, i - 1}"),
         "On the 5-cycle every degree is 2, and the Welsh-Powell bound equals 3.",
         "equals 3", ("degree is 2", "equals 3"),
         ("5-cycle", "degree is 2", "equals 3")),
        ("c5s1-interval-chi", "Proposition 20.15", "Interval chromatic number",
         "An interval graph has chromatic number equal to its clique number, and greedy coloring by left endpoints is optimal.",
         "clique number", ("interval graph", "clique number"),
         ("interval graph", "clique number", "left endpoints"),
         "The register intervals a through h have chromatic number 3, equal to the clique number, because b, c, and d form a triangle.",
         "chromatic number 3", ("chromatic number 3", "clique number"),
         ("register intervals", "clique number", "chromatic number 3")),
        ("c5s1-critical-degree", "Lemma 20.17", "Critical minimum degree",
         "Every k-critical graph has minimum degree at least k - 1.",
         "k - 1", ("k-critical", "k - 1"),
         ("k-critical", "minimum degree", "k - 1"),
         "Every 3-critical graph has minimum degree at least 2, and an odd cycle meets the bound.",
         "at least 2", ("3-critical", "at least 2"),
         ("3-critical", "minimum degree", "at least 2")),
        ("c5s1-szekeres", "Theorem 20.18", "Szekeres-Wilf bound",
         "The chromatic number is at most 1 plus the largest minimum degree of a subgraph.",
         "minimum degree", ("chromatic number", "minimum degree"),
         ("chromatic number", "1 plus", "minimum degree"),
         "For the Petersen graph the Szekeres-Wilf bound equals 4, while the chromatic number is 3.",
         "equals 4", ("Petersen graph", "equals 4"),
         ("Petersen graph", "equals 4", "chromatic number is 3")),
        ("c5s1-grv", "Theorem 20.19", "Gallai-Roy-Vitaver",
         "If D is an orientation of a loopless graph G, then the chromatic number of G is at most 1 plus ell(D), and some orientation attains equality.",
         "ell(D)", ("chromatic number", "ell(D)"),
         ("orientation", "chromatic number", "ell(D)"),
         "Orienting every edge of a bipartite graph that has an edge from one part toward the other gives ell(D) = 1.",
         "ell(D) = 1", ("bipartite graph", "ell(D) = 1"),
         ("bipartite graph", "one part toward the other", "ell(D) = 1")),
        ("c5s1-brooks", "Theorem 20.22", "Brooks bound",
         "A connected simple graph that is neither complete nor an odd cycle has chromatic number at most its maximum degree.",
         "maximum degree", ("odd cycle", "maximum degree"),
         ("connected simple graph", "odd cycle", "maximum degree"),
         "The Petersen graph is connected, simple, and 3-regular, and it is neither complete nor an odd cycle, so its chromatic number is at most 3.",
         "at most 3", ("3-regular", "at most 3"),
         ("Petersen graph", "3-regular", "at most 3")),
    ]
    for row in formulas:
        add_formula(bank, row[0], section, lecture, row[1], row[2], row[3], row[4], row[5], recall(row[6]), row[6], row[7], row[8], row[9], recall(row[10]), row[10])

    concepts = [
        ("c5s1-bfs", "Algorithm 20.1", "Bipartiteness test",
         "Breadth-first search 2-colors a component by the parity of distance from a root, and equal parity on an edge produces an odd cycle.",
         "odd cycle", ("parity of distance", "odd cycle"),
         ("Breadth-first search", "parity of distance", "odd cycle"), None),
        ("c5s1-odd-critical", "Example 20.4", "Odd cycles are critical",
         "The 3-critical graphs are exactly the odd cycles, and a pair of parallel edges is not critical.",
         "odd cycles", ("3-critical", "parallel edges"),
         ("3-critical", "odd cycles", "parallel edges"), None),
        ("c5s1-gap", "Example 20.7", "Chromatic number above the clique",
         "For r at least 2 the join of a cycle of length 2r + 1 with a clique has chromatic number one larger than its clique number.",
         "one larger", ("2r + 1", "one larger"),
         ("r at least 2", "2r + 1", "one larger"), None),
        ("c5s1-mod", "Pitfall 20.10", "Modular coloring",
         "The product coloring g(u) + h(v) modulo k is proper because the two relevant colors differ by an integer from 1 to k - 1, not by k.",
         "k - 1", ("modulo k", "k - 1"),
         ("g(u) + h(v)", "modulo k", "k - 1"), None),
        ("c5s1-greedy-count", "Algorithm 20.2", "Earlier neighbors",
         "When a vertex has d earlier neighbors, greedy coloring uses a color at most d + 1.",
         "d + 1", ("earlier neighbors", "d + 1"),
         ("greedy coloring", "earlier neighbors", "d + 1"), None),
        ("c5s1-welsh-order", "Proposition 20.12", "Welsh-Powell order",
         "Welsh-Powell runs greedy coloring on a nonincreasing degree order, and the resulting bound never exceeds one more than the maximum degree.",
         "nonincreasing degree order", ("greedy coloring", "maximum degree"),
         ("Welsh-Powell", "nonincreasing degree order", "maximum degree"), None),
        ("c5s1-closed", "Remark 20.16", "Closed intervals",
         "The left-endpoint proof that an interval graph has equal chromatic and clique numbers uses closed intervals.",
         "closed intervals", ("left-endpoint", "closed intervals"),
         ("interval graph", "left-endpoint", "closed intervals"), None),
        ("c5s1-registers", "Example 20.14", "Register allocation",
         "The minimum number of registers is the chromatic number of the interval graph of the variables, and the order a through h uses 3 colors while one other order uses 4.",
         "3 colors", ("chromatic number", "3 colors"),
         ("registers", "chromatic number", "3 colors"), None),
        ("c5s1-has-critical", "Lemma 20.17", "Critical subgraph",
         "Every k-chromatic graph has a k-critical subgraph, obtained by taking a minimal subgraph that still needs k colors.",
         "k-critical subgraph", ("k-chromatic", "k-critical subgraph"),
         ("k-chromatic", "minimal subgraph", "k-critical subgraph"), None),
        ("c5s1-degree-proof", "Lemma 20.17", "Why the degree is high",
         "A k-critical graph minus one vertex has a proper coloring with k - 1 colors, so a vertex of smaller degree would receive a missing color.",
         "missing color", ("k - 1 colors", "missing color"),
         ("k-critical", "k - 1 colors", "missing color"), None),
        ("c5s1-induced", "Theorem 20.18", "Induced subgraphs",
         "The Szekeres-Wilf maximum can be taken over induced subgraphs, and it is at most the maximum degree, so the bound improves on one more than the maximum degree.",
         "induced subgraphs", ("Szekeres-Wilf", "induced subgraphs"),
         ("Szekeres-Wilf", "induced subgraphs", "maximum degree"), None),
        ("c5s1-acyclic", "Theorem 20.19", "Acyclic subdigraph",
         "Gallai-Roy-Vitaver colors a vertex by one plus the longest path that ends there in a maximal acyclic spanning subdigraph, and that color increases along every arc of the subdigraph.",
         "acyclic spanning subdigraph", ("longest path", "acyclic spanning subdigraph"),
         ("Gallai-Roy-Vitaver", "longest path", "acyclic spanning subdigraph"), None),
        ("c5s1-equality", "Theorem 20.19", "An orientation that is tight",
         "Orienting each edge from the smaller color to the larger color in an optimal coloring produces an orientation whose longest directed path has chi(G) - 1 edges.",
         "chi(G) - 1", ("optimal coloring", "chi(G) - 1"),
         ("smaller color", "optimal coloring", "chi(G) - 1"), None),
        ("c5s1-tree-order", "Lemma 20.21", "Tree ordering",
         "Reversing a breadth-first search order puts the root last, and every other vertex has a later neighbor, so it has at most one fewer earlier neighbor than its degree.",
         "later neighbor", ("breadth-first search", "later neighbor"),
         ("root last", "breadth-first search", "later neighbor"), None),
        ("c5s1-brooks-cases", "Theorem 20.22", "Brooks cases",
         "Brooks' proof treats a nonregular graph by rooting at a low-degree vertex, a cut-vertex by coloring the blocks through that vertex, and the 2-connected regular case by a triple v1, v2, vn.",
         "cut-vertex", ("nonregular graph", "cut-vertex"),
         ("nonregular graph", "cut-vertex", "v1, v2, vn"), None),
        ("c5s1-leaf-block", "Remark 20.24", "Leaf-block neighbor",
         "In the 2-connected regular case, a neighbor of the root inside a leaf block of G minus the root must be chosen off that block's cut-vertex.",
         "cut-vertex", ("leaf block", "cut-vertex"),
         ("leaf block", "off that block's cut-vertex", "root"), None),
        ("c5s1-multi", "Pitfall 20.23", "Brooks for multigraphs",
         "Brooks' theorem is stated for simple graphs, and the loopless multigraph case follows because the chromatic number equals that of the underlying simple graph while the maximum degree does not fall.",
         "underlying simple graph", ("simple graphs", "underlying simple graph"),
         ("simple graphs", "chromatic number", "underlying simple graph"), None),
        ("c5s1-petersen-brooks", "Remark 20.24", "Petersen from Brooks",
         "Brooks' theorem implies that the Petersen graph is 3-colorable, because it is a connected simple 3-regular graph and it is neither complete nor an odd cycle.",
         "3-colorable", ("Petersen graph", "3-colorable"),
         ("Brooks' theorem", "Petersen graph", "3-colorable"), None),
    ]
    for stem, source, term, statement, easy, medium, hard, cited in concepts:
        add_text(bank, "concept", stem, section, lecture, source, term, statement, easy, medium, recall(hard), hard, cited=cited)


def section_52_text(bank):
    section, lecture = "5.2", 21
    rows = [
        ("c5s2-mycielski", "Definition 21.1", "Mycielski construction",
         "Mycielski's construction adds a copy ui of each vertex vi and one further vertex w, joins ui to the neighbors of vi and to w, and produces a graph on 2n + 1 vertices.",
         "2n + 1", ("Mycielski's construction", "2n + 1"),
         ("copy ui", "neighbors of vi", "2n + 1")),
        ("c5s2-triangle-free", "Theorem 21.2", "Triangle-free",
         "A graph is triangle-free when it contains no clique of three vertices.",
         "three vertices", ("triangle-free", "three vertices"),
         ("triangle-free", "clique", "three vertices")),
        ("c5s2-grotzsch", "Theorem 21.2", "Grotzsch graph",
         "The Grotzsch graph is the Mycielski graph of the 5-cycle.",
         "5-cycle", ("Grotzsch graph", "5-cycle"),
         ("Grotzsch graph", "Mycielski graph", "5-cycle")),
        ("c5s2-multipartite", "Definition 21.5", "Complete multipartite",
         "A complete multipartite graph joins two vertices exactly when they lie in different parts of a vertex partition.",
         "different parts", ("complete multipartite", "different parts"),
         ("complete multipartite", "vertex partition", "different parts")),
        ("c5s2-turan", "Example 21.6", "Turan graph",
         "The Turan graph T_n,r is the complete r-partite graph on n vertices whose part sizes differ by at most 1.",
         "at most 1", ("Turan graph", "at most 1"),
         ("Turan graph", "complete r-partite", "at most 1")),
        ("c5s2-edge-critical", "Remark 21.9", "Critical by edges",
         "If a graph has no isolated vertex, then it is color-critical exactly when deleting any one edge lowers the chromatic number.",
         "no isolated vertex", ("no isolated vertex", "color-critical"),
         ("no isolated vertex", "color-critical", "any one edge")),
        ("c5s2-lobe", "Definition 21.13", "S-lobe",
         "An S-lobe is the subgraph induced by S together with the vertices of one component of G - S.",
         "G - S", ("S-lobe", "G - S"),
         ("S-lobe", "induced by S", "G - S")),
        ("c5s2-subdivision", "Definition 21.15", "Subdivision of a graph",
         "An H-subdivision is obtained by replacing the edges of H with pairwise internally disjoint paths.",
         "internally disjoint paths", ("H-subdivision", "internally disjoint paths"),
         ("H-subdivision", "edges of H", "internally disjoint paths")),
        ("c5s2-branch", "Definition 21.15", "Branch vertex",
         "The branch vertices of an H-subdivision are the vertices that correspond to the vertices of H.",
         "branch vertices", ("branch vertices", "H-subdivision"),
         ("branch vertices", "H-subdivision", "vertices of H")),
    ]
    for stem, source, term, statement, easy, medium, hard in rows:
        add_text(bank, "definition", stem, section, lecture, source, term, statement, easy, medium, recall(hard), hard)

    formulas = [
        ("c5s2-mycielski-chi", "Theorem 21.2", "Mycielski chromatic number",
         "If G is a k-chromatic triangle-free simple graph, then the Mycielski graph G' is (k + 1)-chromatic, still has no triangle, and has 2n(G) + 1 vertices.",
         "k + 1", ("triangle-free", "k + 1"),
         ("k-chromatic", "triangle-free", "k + 1"),
         "Starting from K2, the Mycielski iterates have 5, 11, and 23 vertices and chromatic numbers 3, 4, and 5.",
         "23 vertices", ("K2", "chromatic numbers 3, 4, and 5"),
         ("K2", "5, 11, and 23 vertices", "chromatic numbers 3, 4, and 5")),
        ("c5s2-grotzsch-size", "Theorem 21.2", "Grotzsch order",
         "The Grotzsch graph has 11 vertices and 20 edges.",
         "20 edges", ("11 vertices", "20 edges"),
         ("Grotzsch graph", "11 vertices", "20 edges"),
         "The Mycielski graph of K2 is the 5-cycle, which has 5 vertices and 5 edges.",
         "5 edges", ("5-cycle", "5 edges"),
         ("K2", "5-cycle", "5 edges")),
        ("c5s2-edges", "Proposition 21.4", "Edges in a k-chromatic graph",
         "Every k-chromatic graph has at least k(k - 1)/2 edges, with equality for Kk plus isolated vertices.",
         "k(k - 1)/2", ("k-chromatic", "k(k - 1)/2"),
         ("k-chromatic", "k(k - 1)/2", "isolated vertices"),
         "Every 3-chromatic graph has at least 3 edges, and K3 meets the bound.",
         "at least 3", ("3-chromatic", "at least 3"),
         ("3-chromatic", "at least 3", "K3")),
        ("c5s2-unique-turan", "Lemma 21.7", "Unique r-colorable maximum",
         "Among r-colorable simple graphs on n vertices, the Turan graph is the unique graph with the most edges.",
         "most edges", ("r-colorable", "most edges"),
         ("Turan graph", "r-colorable", "most edges"),
         "Among bipartite simple graphs on 5 vertices, the unique graph with the most edges is K2,3, which has 6 edges.",
         "6 edges", ("K2,3", "6 edges"),
         ("5 vertices", "K2,3", "6 edges")),
        ("c5s2-turan-thm", "Theorem 21.8", "Turan theorem",
         "Among n-vertex simple graphs with no clique of order r + 1, the Turan graph T_n,r has the most edges.",
         "most edges", ("no clique of order r + 1", "most edges"),
         ("T_n,r", "no clique of order r + 1", "most edges"),
         "Among triangle-free simple graphs on 5 vertices, K2,3 has the most edges, namely 6.",
         "namely 6", ("triangle-free", "namely 6"),
         ("5 vertices", "K2,3", "namely 6")),
        ("c5s2-delete-edge", "Proposition 21.10", "Deleting an edge",
         "Deleting one edge lowers the chromatic number by at most 1.",
         "at most 1", ("Deleting one edge", "at most 1"),
         ("Deleting one edge", "chromatic number", "at most 1"),
         "Deleting one edge of K4 leaves a graph of chromatic number 3, one less than 4.",
         "chromatic number 3", ("K4", "chromatic number 3"),
         ("K4", "one less than 4", "chromatic number 3")),
        ("c5s2-kainen", "Lemma 21.11", "Kainen cut",
         "If the chromatic number exceeds k and the two sides of a partition are k-colorable, then at least k edges cross the partition.",
         "at least k", ("k-colorable", "at least k"),
         ("chromatic number exceeds k", "k-colorable", "at least k"),
         "On the 5-cycle, two adjacent vertices and the complementary path have exactly 2 edges between them.",
         "exactly 2", ("5-cycle", "exactly 2"),
         ("5-cycle", "two adjacent vertices", "exactly 2")),
        ("c5s2-dirac-edge", "Theorem 21.12", "Dirac edge-connectivity",
         "A k-critical graph is (k - 1)-edge-connected for each positive k.",
         "(k - 1)-edge-connected", ("k-critical", "(k - 1)-edge-connected"),
         ("k-critical", "(k - 1)-edge-connected", "positive k"),
         "K4 is 4-critical and 3-edge-connected.",
         "3-edge-connected", ("4-critical", "3-edge-connected"),
         ("K4", "4-critical", "3-edge-connected")),
        ("c5s2-k4-sub", "Theorem 21.16", "Forced K4-subdivision",
         "Every graph of chromatic number at least 4 has a K4-subdivision inside it.",
         "K4-subdivision", ("chromatic number at least 4", "K4-subdivision"),
         ("chromatic number at least 4", "K4-subdivision", "inside it"),
         "K4 itself is a K4-subdivision, and its chromatic number is 4.",
         "chromatic number is 4", ("K4-subdivision", "chromatic number is 4"),
         ("K4", "K4-subdivision", "chromatic number is 4")),
    ]
    for row in formulas:
        # The Dirac symbolic statement does not contain "k at least 2"; fix that blank.
        add_formula(bank, row[0], section, lecture, row[1], row[2], row[3], row[4], row[5], recall(row[6]), row[6], row[7], row[8], row[9], recall(row[10]), row[10])

    concepts = [
        ("c5s2-recolor", "Pitfall 21.3", "Mycielski recoloring",
         "If a k-coloring of the Mycielski graph uses color k only at the apex, those original vertices are recolored with the color of their copies, and no triangle contains the apex because its neighborhood is independent.",
         "neighborhood is independent", ("color k", "neighborhood is independent"),
         ("apex", "recolored", "neighborhood is independent"), None),
        ("c5s2-merge", "Proposition 21.4", "Merging color classes",
         "In an optimal coloring of a k-chromatic graph, every pair of color classes has an edge between them, since otherwise the two classes could be merged.",
         "merged", ("color classes", "merged"),
         ("optimal coloring", "color classes", "merged"), None),
        ("c5s2-move", "Lemma 21.7", "Moving a vertex",
         "In a complete multipartite graph, moving a vertex from a part of size at least two larger than another part to the smaller part increases the number of edges.",
         "increases the number of edges", ("complete multipartite", "increases the number of edges"),
         ("complete multipartite", "smaller part", "increases the number of edges"), None),
        ("c5s2-neighborhood", "Theorem 21.8", "Turan induction",
         "Turan's proof takes a vertex x of maximum degree and applies induction to the subgraph induced by the neighbors of x.",
         "neighbors of x", ("maximum degree", "neighbors of x"),
         ("Turan's proof", "maximum degree", "neighbors of x"), None),
        ("c5s2-no-isolate", "Remark 21.9", "No isolated vertices",
         "Without isolated vertices, color-critical means that every edge deletion lowers the chromatic number, because a proper subgraph that keeps every edge would have to drop a vertex and that vertex would be isolated.",
         "edge deletion", ("isolated vertices", "edge deletion"),
         ("isolated vertices", "edge deletion", "chromatic number"), None),
        ("c5s2-only-at-v", "Proposition 21.10", "A private color",
         "In a k-critical graph, each vertex v has a proper k-coloring in which the color of v appears nowhere else and every other color appears on a neighbor of v.",
         "nowhere else", ("k-critical", "nowhere else"),
         ("k-critical", "nowhere else", "neighbor of v"), None),
        ("c5s2-same-color", "Proposition 21.10", "Endpoints share a color",
         "In a k-critical graph, every proper coloring of G minus an edge gives the two ends of that edge the same color.",
         "same color", ("k-critical", "same color"),
         ("k-critical", "G minus an edge", "same color"), None),
        ("c5s2-kainen-match", "Lemma 21.11", "Kainen matching",
         "Kainen's proof builds a bipartite graph on the color classes of the two sides and invokes the Konig-Egervary theorem to find a matching that would k-color G.",
         "Konig-Egervary", ("bipartite graph", "Konig-Egervary"),
         ("color classes", "bipartite graph", "Konig-Egervary"),
         "Konig-Egervary is the Chapter 3 theorem that a bipartite graph has a matching as large as a minimum vertex cover."),
        ("c5s2-connected", "Theorem 21.12", "Critical graphs are connected",
         "A k-critical graph is connected, because a component of chromatic number k would be a proper subgraph that still needs k colors.",
         "connected", ("k-critical", "connected"),
         ("k-critical", "component", "connected"), None),
        ("c5s2-no-clique-cut", "Proposition 21.14", "No clique cut",
         "A k-critical graph has no separating set that is a clique, and a separating pair of vertices is therefore nonadjacent.",
         "nonadjacent", ("separating set", "nonadjacent"),
         ("k-critical", "separating set", "nonadjacent"), None),
        ("c5s2-two-cut", "Theorem 21.16", "Replacing the added edge",
         "When the 4-critical subgraph has connectivity 2, a K4-subdivision that uses the added edge xy is repaired by a path through another lobe.",
         "another lobe", ("connectivity 2", "another lobe"),
         ("4-critical", "connectivity 2", "another lobe"), None),
        ("c5s2-fan-case", "Pitfall 21.17", "Fan inside the critical subgraph",
         "When the 4-critical subgraph is at least 3-connected, three paths from a vertex x of that subgraph to a cycle form a K4-subdivision, and x must be one of its vertices.",
         "3-connected", ("3-connected", "K4-subdivision"),
         ("4-critical subgraph", "3-connected", "K4-subdivision"), None),
    ]
    for stem, source, term, statement, easy, medium, hard, cited in concepts:
        add_text(bank, "concept", stem, section, lecture, source, term, statement, easy, medium, recall(hard), hard, cited=cited)


def section_53_text(bank):
    section, lecture = "5.3", 22
    rows = [
        ("c5s3-count", "Definition 22.1", "Counting function",
         "For a positive integer k, chi(G; k) is the number of proper colorings of the vertices with colors from 1 through k.",
         "proper colorings", ("chi(G; k)", "proper colorings"),
         ("chi(G; k)", "proper colorings", "1 through k")),
        ("c5s3-falling", "Proposition 22.3", "Falling factorial",
         "The falling factorial k_(r) is the product k(k - 1) through (k - r + 1), and k_(0) equals 1.",
         "k_(0) equals 1", ("falling factorial", "k_(0) equals 1"),
         ("falling factorial", "k(k - 1)", "k_(0) equals 1")),
        ("c5s3-partition", "Proposition 22.4", "Partition count",
         "p_r(G) is the number of partitions of the vertex set into r nonempty independent sets.",
         "nonempty independent sets", ("p_r(G)", "nonempty independent sets"),
         ("p_r(G)", "vertex set", "nonempty independent sets")),
        ("c5s3-polynomial", "Proposition 22.4", "Chromatic polynomial",
         "For a graph with at least one vertex, chi(G; k) is given by a polynomial in k of degree n(G) with leading coefficient 1, called the chromatic polynomial.",
         "chromatic polynomial", ("degree n(G)", "chromatic polynomial"),
         ("degree n(G)", "leading coefficient 1", "chromatic polynomial")),
        ("c5s3-contract", "Theorem 22.6", "Contraction",
         "Contracting an edge identifies its ends and discards any parallel edges that the identification creates, so the result is simple when the original graph is simple.",
         "parallel edges", ("Contracting an edge", "parallel edges"),
         ("Contracting an edge", "identifies its ends", "parallel edges")),
        ("c5s3-span", "Theorem 22.11", "Spanning subgraph",
         "For an edge set S, G angle S is the spanning subgraph with edge set S, and c(G angle S) is its number of components.",
         "number of components", ("spanning subgraph", "number of components"),
         ("edge set S", "spanning subgraph", "number of components")),
        ("c5s3-simplicial", "Definition 22.14", "Simplicial vertex",
         "A vertex is simplicial when its neighborhood is a clique.",
         "neighborhood is a clique", ("simplicial", "neighborhood is a clique"),
         ("simplicial", "neighborhood", "clique")),
        ("c5s3-elimination", "Definition 22.14", "Elimination ordering",
         "A simplicial elimination ordering deletes vertices so that each deleted vertex is simplicial in the subgraph induced by the vertices that have not yet been deleted.",
         "not yet been deleted", ("simplicial elimination ordering", "not yet been deleted"),
         ("simplicial elimination ordering", "simplicial", "not yet been deleted")),
        ("c5s3-chord", "Definition 22.17", "Chord",
         "A chord of a cycle is an edge that is not on the cycle and joins two vertices of the cycle.",
         "not on the cycle", ("chord", "not on the cycle"),
         ("chord", "not on the cycle", "two vertices of the cycle")),
        ("c5s3-chordal", "Definition 22.17", "Chordal",
         "A chordless cycle has length at least 4 and no chord, and a graph is chordal when it is simple and has no such cycle.",
         "chordal", ("chordless cycle", "chordal"),
         ("length at least 4", "chordless cycle", "chordal")),
        ("c5s3-separator", "Lemma 22.18", "Pair separator",
         "An x,y-separating set is a set of vertices, containing neither x nor y, whose deletion puts x and y in different components.",
         "different components", ("x,y-separating set", "different components"),
         ("neither x nor y", "x,y-separating set", "different components")),
        ("c5s3-perfect", "Definition 22.22", "Perfect graph",
         "A graph is perfect when every induced subgraph has chromatic number equal to its clique number.",
         "induced subgraph", ("perfect", "induced subgraph"),
         ("perfect", "chromatic number", "clique number")),
        ("c5s3-theta", "Definition 22.22", "Clique cover",
         "The clique cover number theta(G) is the minimum number of cliques that cover every vertex.",
         "cover every vertex", ("clique cover number", "cover every vertex"),
         ("theta(G)", "clique cover number", "cover every vertex")),
        ("c5s3-hereditary", "Definition 22.23", "Hereditary family",
         "A family of graphs is hereditary when every induced subgraph of a member is again a member.",
         "hereditary", ("hereditary", "induced subgraph"),
         ("family of graphs", "induced subgraph", "hereditary")),
    ]
    for stem, source, term, statement, easy, medium, hard in rows:
        add_text(bank, "definition", stem, section, lecture, source, term, statement, easy, medium, recall(hard), hard)

    formulas = [
        ("c5s3-complete-empty", "Example 22.2", "Empty and complete counts",
         "The edgeless graph on n vertices has chi(G; k) = k to the n, and the complete graph on n vertices has chi(G; k) = k_(n).",
         "k_(n)", ("k to the n", "k_(n)"),
         ("edgeless graph", "k to the n", "k_(n)"),
         "Counting K3 gives chi(K3; 3) = 6 and also chi(K3; 4) = 24.",
         "24", ("chi(K3; 3) = 6", "24"),
         ("Counting K3", "chi(K3; 3) = 6", "chi(K3; 4) = 24")),
        ("c5s3-tree", "Proposition 22.3", "Trees",
         "A tree on n vertices, with n at least 1, has chi(T; k) = k(k - 1) to the power n - 1.",
         "n - 1", ("tree", "n - 1"),
         ("tree", "n at least 1", "n - 1"),
         "A tree on 4 vertices has k(k - 1) cubed proper k-colorings, which equals 2 when k = 2.",
         "equals 2", ("4 vertices", "equals 2"),
         ("4 vertices", "k = 2", "equals 2")),
        ("c5s3-sum", "Proposition 22.4", "Partition expansion",
         "chi(G; k) equals the sum over r of p_r(G) times the falling factorial k_(r).",
         "k_(r)", ("p_r(G)", "k_(r)"),
         ("chi(G; k)", "p_r(G)", "k_(r)"),
         "The partition of all vertices into singletons is the unique partition into n(G) blocks, so the leading coefficient is 1.",
         "leading coefficient is 1", ("singletons", "leading coefficient is 1"),
         ("singletons", "n(G) blocks", "leading coefficient is 1")),
        ("c5s3-c4", "Example 22.5", "The 4-cycle polynomial",
         "For the 4-cycle, p1 = 0, p2 = 1, p3 = 2, and p4 = 1, and chi(C4; k) = k(k - 1)(k squared - 3k + 3).",
         "k squared - 3k + 3", ("p2 = 1", "k squared - 3k + 3"),
         ("p1 = 0", "p3 = 2", "k squared - 3k + 3"),
         "The 4-cycle satisfies chi(C4; 2) = 2.",
         "chi(C4; 2) = 2", ("4-cycle", "chi(C4; 2) = 2"),
         ("The 4-cycle", "satisfies", "chi(C4; 2) = 2")),
        ("c5s3-recurrence", "Theorem 22.6", "Deletion-contraction",
         "If G is simple and e is an edge, then chi(G; k) = chi(G - e; k) - chi(G dot e; k).",
         "chi(G dot e; k)", ("simple", "chi(G dot e; k)"),
         ("simple", "chi(G - e; k)", "chi(G dot e; k)"),
         "Deleting an edge of the 4-cycle leaves a tree on 4 vertices, and contracting that edge leaves K3.",
         "leaves K3", ("tree on 4 vertices", "leaves K3"),
         ("4-cycle", "tree on 4 vertices", "leaves K3")),
        ("c5s3-whitney", "Theorem 22.8", "Whitney coefficients",
         "For a simple graph, the chromatic polynomial has the form sum (-1) to the i times a_i k to the n - i, with a0 = 1 and a1 equal to the number of edges.",
         "a0 = 1", ("simple graph", "a0 = 1"),
         ("simple graph", "a0 = 1", "number of edges"),
         "A simple graph with 5 edges has -5 as the coefficient of k to the n - 1.",
         "coefficient of k to the n - 1", ("5 edges", "coefficient of k to the n - 1"),
         ("simple graph", "5 edges", "-5")),
        ("c5s3-double", "Pitfall 22.9", "A double edge",
         "Two vertices joined by two parallel edges have chi(G; k) = k squared - k, so the second coefficient is not minus the number of edges.",
         "k squared - k", ("two parallel edges", "k squared - k"),
         ("two parallel edges", "k squared - k", "number of edges"),
         "For two colors that count is 2, the same count as a single edge.",
         "count is 2", ("two colors", "count is 2"),
         ("two colors", "single edge", "count is 2")),
        ("c5s3-kn-minus", "Example 22.10", "Complete graph minus an edge",
         "For n at least 2, chi(Kn - e; k) = k_(n - 1) times (k - n + 2).",
         "k - n + 2", ("Kn - e", "k - n + 2"),
         ("n at least 2", "k_(n - 1)", "k - n + 2"),
         "K3 minus an edge is a path on 3 vertices, and the count is k(k - 1) squared.",
         "k(k - 1) squared", ("path on 3 vertices", "k(k - 1) squared"),
         ("K3 minus an edge", "path on 3 vertices", "k(k - 1) squared")),
        ("c5s3-subset", "Theorem 22.11", "Subset expansion",
         "For every loopless graph, chi(G; k) equals the sum over edge sets S of (-1) to the size of S times k to the number of components of the spanning subgraph S.",
         "loopless graph", ("loopless graph", "edge sets S"),
         ("loopless graph", "(-1) to the size of S", "number of components"),
         "The empty edge set contributes k to the n, because the edgeless spanning subgraph has n components.",
         "n components", ("empty edge set", "n components"),
         ("empty edge set", "k to the n", "n components")),
        ("c5s3-kite", "Example 22.13", "The kite",
         "The graph K4 minus one edge has chromatic polynomial k(k - 1)(k - 2) squared.",
         "(k - 2) squared", ("K4 minus one edge", "(k - 2) squared"),
         ("K4 minus one edge", "k(k - 1)", "(k - 2) squared"),
         "For 3 colors that kite polynomial equals 6.",
         "equals 6", ("3 colors", "equals 6"),
         ("kite polynomial", "3 colors", "equals 6")),
        ("c5s3-product", "Proposition 22.15", "Elimination product",
         "Along a simplicial elimination ordering, chi(G; k) equals the product of (k - d(i)), where d(i) is the number of earlier neighbors of the ith vertex.",
         "k - d(i)", ("simplicial elimination ordering", "k - d(i)"),
         ("simplicial elimination ordering", "earlier neighbors", "k - d(i)"),
         "A tree's leaf-deletion ordering gives the product k(k - 1) to the power n - 1.",
         "n - 1", ("leaf-deletion ordering", "n - 1"),
         ("tree", "leaf-deletion ordering", "n - 1")),
        ("c5s3-example", "Example 22.16", "A six-vertex elimination",
         "The six-vertex elimination example has d values 0, 1, 1, 2, 3, 2 and chromatic polynomial k(k - 1) squared (k - 2) squared (k - 3).",
         "(k - 3)", ("d values 0, 1, 1, 2, 3, 2", "(k - 3)"),
         ("six-vertex", "d values 0, 1, 1, 2, 3, 2", "(k - 3)"),
         "Substituting k = 3 into that polynomial gives 0, so the graph is not 3-colorable? Wait, (k-3) is a factor so chi at 3 is 0. Check: d includes 3, so a vertex has 3 earlier neighbors and needs a fourth color. Yes chi >= 4, so chi(G;3)=0. Good.",
         "gives 0", ("k = 3", "gives 0"),
         ("k = 3", "factor (k - 3)", "gives 0")),
        ("c5s3-line-numbers", "Example 22.25", "Line graph of a bipartite graph",
         "If G is bipartite, then the clique number of L(G) equals the maximum degree of G, and the clique cover number of L(G) equals the vertex-cover number of G.",
         "maximum degree of G", ("clique number of L(G)", "maximum degree of G"),
         ("bipartite", "clique number of L(G)", "vertex-cover number of G"),
         "A 3-regular bipartite graph has clique number 3 in its line graph.",
         "clique number 3", ("3-regular", "clique number 3"),
         ("3-regular", "bipartite graph", "clique number 3")),
        ("c5s3-chordal-chi", "Theorem 22.26", "Chordal coloring",
         "Greedy coloring along the reverse of a simplicial elimination ordering of a chordal graph uses exactly the clique number of colors.",
         "clique number", ("chordal graph", "clique number"),
         ("Greedy coloring", "chordal graph", "clique number"),
         "A chordal graph with a triangle and no larger clique therefore has chromatic number 3.",
         "chromatic number 3", ("no larger clique", "chromatic number 3"),
         ("chordal graph", "a triangle", "chromatic number 3")),
    ]
    # The example compute statement accidentally includes a parenthetical check. Fix before adding.
    cleaned = []
    for row in formulas:
        if row[0] == "c5s3-example":
            row = (
                row[0], row[1], row[2], row[3], row[4], row[5], row[6],
                "Substituting k = 3 into that polynomial gives 0.",
                "gives 0", ("k = 3", "gives 0"),
                ("Substituting", "k = 3", "gives 0"),
            )
        cleaned.append(row)
    for row in cleaned:
        add_formula(bank, row[0], section, lecture, row[1], row[2], row[3], row[4], row[5], recall(row[6]), row[6], row[7], row[8], row[9], recall(row[10]), row[10])

    concepts = [
        ("c5s3-least", "Definition 22.1", "Least positive k",
         "The chromatic number is the least k for which chi(G; k) is positive.",
         "is positive", ("chromatic number", "is positive"),
         ("chromatic number", "least k", "is positive"), None),
        ("c5s3-rename", "Definition 22.1", "Renamed colorings",
         "Two proper colorings that use different names for the same partition are counted as distinct values of chi(G; k).",
         "different names", ("proper colorings", "different names"),
         ("proper colorings", "different names", "chi(G; k)"), None),
        ("c5s3-well-defined", "Proposition 22.4", "One polynomial",
         "A polynomial is determined by its values at infinitely many integers, so the chromatic polynomial is well defined.",
         "well defined", ("infinitely many integers", "well defined"),
         ("polynomial", "infinitely many integers", "well defined"), None),
        ("c5s3-split", "Theorem 22.6", "Equal colors on an edge",
         "The proper colorings of G - e split into those with different colors on the ends of e, which color G, and those with equal colors on the ends, which color the contraction.",
         "contraction", ("different colors", "contraction"),
         ("G - e", "different colors", "contraction"), None),
        ("c5s3-induct-edges", "Theorem 22.8", "Induction on edges",
         "Whitney's coefficient proof inducts on the number of edges, using deletion and contraction, both of which have fewer edges.",
         "fewer edges", ("number of edges", "fewer edges"),
         ("Whitney's coefficient proof", "number of edges", "fewer edges"), None),
        ("c5s3-simple-needed", "Pitfall 22.9", "Simplicity is required",
         "The second coefficient of the chromatic polynomial equals minus the number of edges only for simple graphs; a double edge gives k squared - k.",
         "double edge", ("simple graphs", "double edge"),
         ("second coefficient", "simple graphs", "double edge"), None),
        ("c5s3-backward", "Example 22.10", "Reading the recurrence backward",
         "The deletion-contraction recurrence rearranges to the count for G - e as the sum of the counts for G and for the contraction, and iteration ends at edgeless graphs.",
         "edgeless graphs", ("G - e", "edgeless graphs"),
         ("deletion-contraction", "G - e", "edgeless graphs"), None),
        ("c5s3-inclusion", "Remark 22.12", "Inclusion-exclusion",
         "The subset expansion is proved by inclusion-exclusion on the maps that give the two ends of an edge the same color, and this argument allows multiple edges.",
         "multiple edges", ("inclusion-exclusion", "multiple edges"),
         ("subset expansion", "inclusion-exclusion", "multiple edges"), None),
        ("c5s3-no-simplicial", "Definition 22.17", "Cycles are not simplicial",
         "A cycle of length at least 4 has no simplicial vertex, because every neighborhood on the cycle is a pair of nonadjacent vertices.",
         "no simplicial vertex", ("length at least 4", "no simplicial vertex"),
         ("cycle", "length at least 4", "no simplicial vertex"), None),
        ("c5s3-tree-order", "Example 22.16", "Leaves of a tree",
         "Deleting leaves one at a time is a simplicial elimination ordering of a tree.",
         "simplicial elimination ordering", ("leaves", "simplicial elimination ordering"),
         ("Deleting leaves", "one at a time", "simplicial elimination ordering"), None),
        ("c5s3-two-simplicial", "Lemma 22.18", "Two simplicial vertices",
         "A chordal graph is complete or has two nonadjacent simplicial vertices.",
         "two nonadjacent simplicial vertices", ("chordal graph", "two nonadjacent simplicial vertices"),
         ("chordal graph", "complete", "two nonadjacent simplicial vertices"), None),
        ("c5s3-far", "Pitfall 22.20", "A far simplicial vertex",
         "In a connected chordal graph, some vertex at maximum distance from a given vertex is simplicial, and West's induction can return a vertex of the separator instead.",
         "separator", ("maximum distance", "separator"),
         ("connected chordal graph", "maximum distance", "separator"), None),
        ("c5s3-characterize", "Theorem 22.21", "Elimination characterizes chordal graphs",
         "A simple graph has a simplicial elimination ordering exactly when it is chordal, and the recognition algorithm deletes any simplicial vertex at each step.",
         "chordal", ("simplicial elimination ordering", "chordal"),
         ("simple graph", "simplicial elimination ordering", "chordal"), None),
        ("c5s3-hereditary-test", "Remark 22.24", "Testing a hereditary family",
         "In a hereditary family it is enough to check that the chromatic number equals the clique number for every member, and every induced subgraph is then perfect as well.",
         "clique number", ("hereditary family", "clique number"),
         ("hereditary family", "chromatic number", "clique number"), None),
        ("c5s3-bipartite-perfect", "Example 22.25", "Bipartite graphs are perfect",
         "Bipartite graphs form a hereditary family in which the chromatic number equals the clique number, so every bipartite graph is perfect.",
         "perfect", ("hereditary family", "perfect"),
         ("Bipartite graphs", "chromatic number", "perfect"), None),
        ("c5s3-stars", "Example 22.25", "Cliques in a line graph",
         "Because a bipartite graph is triangle-free, every clique of its line graph is the set of edges at one vertex, so the clique number of the line graph is the maximum degree.",
         "maximum degree", ("triangle-free", "maximum degree"),
         ("bipartite graph", "line graph", "maximum degree"), None),
        ("c5s3-alpha-theta", "Example 22.25", "Matchings and covers in the line graph",
         "For a bipartite graph G, the Konig-Egervary theorem gives alpha of L(G) equal to theta of L(G).",
         "theta of L(G)", ("Konig-Egervary", "theta of L(G)"),
         ("bipartite graph", "Konig-Egervary", "theta of L(G)"),
         "Konig-Egervary, proved in Chapter 3, says that a bipartite graph has equal matching number and vertex-cover number."),
        ("c5s3-berge", "Theorem 22.26", "Chordal graphs are perfect",
         "Chordal graphs are perfect because greedy coloring in the reverse of a simplicial elimination ordering uses only the clique number of colors.",
         "perfect", ("Chordal graphs", "perfect"),
         ("Chordal graphs", "greedy coloring", "clique number"), None),
    ]
    for stem, source, term, statement, easy, medium, hard, cited in concepts:
        add_text(bank, "concept", stem, section, lecture, source, term, statement, easy, medium, recall(hard), hard, cited=cited)


# ---------------------------------------------------------------------------
# Identification
# ---------------------------------------------------------------------------

def four(bank, stem, section, lecture, source, term, target, graphs, easy_prompt, reason):
    texts = prompts(easy_prompt, term)
    quads = []
    for text, graph in zip(texts, graphs):
        verts, edges, marked, built, board = graph
        quads.append((text, verts, edges, reason, marked, built, board))
    add_ident(bank, stem, section, lecture, source, term, target, quads)


def pack(verts, edges, marked=None, built=None, board=None):
    return (verts, edges, marked, built, board)


def section_51_ident(bank):
    section, lecture = "5.1", 20
    four(
        bank, "c5s1-clique", section, lecture, "Definition 20.5", "Maximum clique", "vertex",
        [pack(*clique_plus_tail(4, tail)) for tail in (1, 3, 6, 9)],
        "Identify the vertices of the unique maximum clique.",
        "The unique maximum clique is the complete block. The tail vertices lie outside it.",
    )
    four(
        bank, "c5s1-indep", section, lecture, "Definition 20.1", "Maximum independent set", "vertex",
        [pack(*independent_host(size)) for size in (2, 4, 6, 10)],
        "Identify the vertices of the unique maximum independent set.",
        "The two vertices outside the clique are nonadjacent and are adjacent to every clique vertex, so they are the unique maximum independent set.",
    )
    four(
        bank, "c5s1-odd", section, lecture, "Example 20.3", "Induced odd cycle", "vertex",
        [pack(*cycle_plus_tail(3, tail)) for tail in (1, 3, 5, 8)],
        "Identify the vertices of the unique induced odd cycle.",
        "The triangle is the only induced odd cycle. The tail adds no other cycle, so the graph needs 3 colors.",
    )
    four(
        bank, "c5s1-critical", section, lecture, "Definition 20.2", "Critical subgraph", "vertex",
        [pack(*cycle_plus_tail(length, tail)) for length, tail in ((5, 1), (7, 4), (5, 4), (5, 7))],
        "Identify the vertices of the unique critical subgraph with the same chromatic number.",
        "The odd cycle is the unique 3-critical induced subgraph. The tail is not needed for the chromatic number.",
    )
    def greedy_path(length):
        names = [f"g{i}" for i in range(length)]
        return [V(name, index * 100, 0) for index, name in enumerate(names)], [edge(names[i], names[i + 1]) for i in range(length - 1)]

    def greedy_cycle(length):
        names = [f"g{i}" for i in range(length)]
        verts = [V(name, index * 100, 0) for index, name in enumerate(names)]
        edges = [edge(names[i], names[(i + 1) % length]) for i in range(length)]
        return verts, edges

    four(
        bank, "c5s1-greedy", section, lecture, "Algorithm 20.2", "Greedy vertex", "vertex",
        [
            pack(*greedy_path(4)),
            pack(*greedy_cycle(3)),
            pack(*greedy_cycle(5)),
            pack(*greedy_cycle(9)),
        ],
        "Identify the vertices that receive the largest color under greedy coloring from left to right.",
        "Vertices are colored in increasing x-order. The answer is every vertex that receives the largest color used.",
    )
    four(
        bank, "c5s1-path", section, lecture, "Theorem 20.19", "Directed path", "edge",
        [pack(*tournament(order), board=DIRECT) for order in (4, 5, 6, 7)],
        "Identify the edges of the unique longest directed path.",
        "The orientation is the transitive tournament. Its unique longest directed path follows the left-to-right order.",
    )


def section_52_ident(bank):
    section, lecture = "5.2", 21
    four(
        bank, "c5s2-part", section, lecture, "Example 21.6", "Partite set large", "vertex",
        [
            pack(*complete_multipartite(parts))
            for parts in ((2, 3), (3, 4), (3, 2, 2), (4, 3, 3, 3))
        ],
        "Identify the vertices of the unique largest part.",
        "The graph is complete multipartite, so the parts are the maximal independent sets. One part is strictly largest.",
    )
    four(
        bank, "c5s2-mycielski", section, lecture, "Definition 21.1", "Mycielski vertex", "vertex",
        [pack(*mycielski(order)) for order in (3, 4, 5, 6)],
        "Identify the vertices Mycielski's construction adds to the complete graph: the copies and the apex.",
        "The apex is the unique vertex whose neighborhood is an independent set of size (n - 1)/2. The answer is that neighborhood together with the apex.",
    )
    def lobe(big, small):
        verts = [V("s", 0, 0)]
        edges = []
        previous = "s"
        for index in range(big):
            name = f"b{index}"
            verts.append(V(name, 140 + index * 100, 0))
            edges.append(edge(previous, name))
            previous = name
        for index in range(small):
            name = f"z{index}"
            verts.append(V(name, 0, 140 + index * 90))
            edges.append(edge("s", name))
        return verts, edges

    four(
        bank, "c5s2-lobe", section, lecture, "Definition 21.13", "S-lobe", "vertex",
        [pack(*lobe(big, small), marked=["s"]) for big, small in ((2, 1), (2, 3), (2, 6), (3, 9))],
        "Identify the vertices of the largest S-lobe. The marked vertex is S.",
        "An S-lobe is S together with one component of G - S. The path component is strictly larger than each pendant component.",
    )
    four(
        bank, "c5s2-branch", section, lecture, "Definition 21.15", "Branch vertex", "vertex",
        [pack(*subdivide_k4(times)) for times in (1, 2, 3, 4)],
        "Identify the branch vertices of this K4-subdivision.",
        "Every original vertex of K4 keeps degree 3, and every subdivision vertex has degree 2.",
    )
    def pure_cycle(length):
        names = [f"c{i}" for i in range(length)]
        radius = max(130, int(52 / (2 * math.sin(math.pi / length)) + 2))
        return circle(names, radius), cycle_edges(names), names[0]

    four(
        bank, "c5s2-cut", section, lecture, "Theorem 21.12", "Incident cut", "edge",
        [pack(verts, edges, marked=[mark]) for length in (5, 7, 9, 15) for verts, edges, mark in [pure_cycle(length)]],
        "Identify the edges of the minimum edge cut that isolates the marked vertex.",
        "An odd cycle is 3-critical and 2-edge-connected. The two edges at the marked vertex form a minimum edge cut.",
    )
    four(
        bank, "c5s2-critical", section, lecture, "Proposition 21.4", "Critical subgraph", "vertex",
        [pack(*clique_plus_tail(4, tail)) for tail in (1, 3, 5, 8)],
        "Identify the vertices of the unique 4-critical subgraph.",
        "K4 is 4-critical. The tail does not raise the chromatic number, so the critical subgraph is the clique.",
    )


def section_53_ident(bank):
    section, lecture = "5.3", 22
    four(
        bank, "c5s3-simplicial", section, lecture, "Definition 22.14", "Simplicial vertex", "vertex",
        [pack(*path_graph(length)) for length in (4, 6, 8, 12)],
        "Identify every simplicial vertex.",
        "On a path the two ends are the simplicial vertices. Each has a neighborhood of one vertex.",
    )

    def cycle_with_chords(length, chords):
        names = [f"c{i}" for i in range(length)]
        radius = max(130, int(52 / (2 * math.sin(math.pi / length)) + 2))
        verts = circle(names, radius)
        cycle = cycle_edges(names)
        extra = []
        for index, (left, right) in enumerate(chords):
            extra.append(edge(names[left], names[right], f"chord{index}"))
        return verts, cycle + extra, [item["id"] for item in cycle]

    four(
        bank, "c5s3-chord", section, lecture, "Definition 22.17", "Chord", "edge",
        [
            pack(*cycle_with_chords(4, ((0, 2), (1, 3)))[:2], built=cycle_with_chords(4, ((0, 2), (1, 3)))[2]),
            pack(*cycle_with_chords(6, ((0, 2), (3, 5)))[:2], built=cycle_with_chords(6, ((0, 2), (3, 5)))[2]),
            pack(*cycle_with_chords(8, ((0, 3), (4, 7)))[:2], built=cycle_with_chords(8, ((0, 3), (4, 7)))[2]),
            pack(*cycle_with_chords(12, ((0, 4),))[:2], built=cycle_with_chords(12, ((0, 4),))[2]),
        ],
        "Identify the chords of the cycle drawn by the built edges.",
        "The built edges are the cycle. Every other edge joins two vertices of that cycle and is a chord.",
    )
    four(
        bank, "c5s3-clique", section, lecture, "Theorem 22.26", "Maximum clique", "vertex",
        [pack(*clique_plus_tail(3, tail)) for tail in (1, 4, 7, 10)],
        "Identify the vertices of the unique maximum clique in this chordal graph.",
        "The triangle is the unique maximum clique. A tree attached at one vertex does not create a larger clique.",
    )
    four(
        bank, "c5s3-chordless", section, lecture, "Definition 22.17", "Chordless cycle", "vertex",
        [pack(*cycle_plus_tail(length, tail)) for length, tail in ((4, 1), (5, 4), (6, 8), (7, 10))],
        "Identify the vertices of the unique chordless cycle of length at least 4.",
        "The attached path creates no second cycle, so the original cycle is the unique chordless cycle.",
    )
    def almost_done(length):
        verts, edges = path_graph(length)
        marked = [f"p{i}" for i in range(length - 1)]
        return verts, edges, marked

    four(
        bank, "c5s3-next", section, lecture, "Algorithm 22.2", "Next simplicial", "vertex",
        [pack(*almost_done(length)[:2], marked=almost_done(length)[2]) for length in (3, 5, 7, 10)],
        "Identify the next simplicial vertex. The marked vertices have already been deleted.",
        "One vertex remains. Its neighborhood in the remaining subgraph is empty, which is a clique, so it is simplicial.",
    )
    four(
        bank, "c5s3-far", section, lecture, "Lemma 22.19", "Far simplicial", "vertex",
        [pack(*far_tree(arm), marked=["x"]) for arm in (2, 4, 6, 9)],
        "Identify the simplicial vertex farthest from the marked vertex.",
        "The graph is a tree, hence chordal. The end of the long arm is the unique vertex at maximum distance, and it is a leaf.",
    )


def assert_counts():
    import networkx as nx

    def myc(graph, tag):
        result = nx.Graph()
        result.add_nodes_from(graph.nodes())
        result.add_edges_from(graph.edges())
        apex = ("w", tag)
        for vertex in list(graph.nodes()):
            copy = ("u", tag, vertex)
            for neighbor in graph.neighbors(vertex):
                result.add_edge(copy, neighbor)
            result.add_edge(copy, apex)
        return result

    base = nx.Graph()
    base.add_edge("a", "b")
    first = myc(base, 1)
    second = myc(first, 2)
    third = myc(second, 3)
    assert (first.order(), first.size()) == (5, 5)
    assert (second.order(), second.size()) == (11, 20)
    assert third.order() == 23
    assert nx.complete_graph(3).number_of_edges() == 3


def review(root):
    problems = []
    for path in sorted((root / "quiz_mode" / "chapter_5").rglob("*.json")):
        data = json.loads(path.read_text(encoding="utf-8"))
        blanks = data.get("blanks")
        if not blanks:
            continue
        folded = [blank.casefold() for blank in blanks]
        if len(folded) != len(set(folded)):
            problems.append(f"{data['id']} repeated blank {blanks}")
        if data.get("difficulty") != "extreme":
            prompt = data.get("prompt", "")
            for blank in blanks:
                if blank and blank in prompt:
                    problems.append(f"{data['id']} still shows {blank!r}")
    return problems


def main():
    assert_counts()
    bank = __import__("quiz_mode.tools.emit", fromlist=["Bank"]).Bank()
    section_51_text(bank)
    section_52_text(bank)
    section_53_text(bank)
    section_51_ident(bank)
    section_52_ident(bank)
    section_53_ident(bank)
    if bank.errors:
        print(f"{len(bank.errors)} build errors")
        for error in bank.errors:
            print("-", error)
        return 1
    target = ROOT / "quiz_mode" / "chapter_5"
    if target.exists():
        shutil.rmtree(target)
    count = bank.write()
    problems = review(ROOT)
    if problems:
        print(f"{len(problems)} blank problems")
        for problem in problems:
            print("-", problem)
        return 1
    print(f"wrote {count} question files")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
