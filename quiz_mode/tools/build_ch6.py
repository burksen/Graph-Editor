"""Build the Chapter 6 quiz bank (section 6.1 only).

    python3 quiz_mode/tools/build_ch6.py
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
from quiz_mode.tools.planar import dual_graph  # noqa: E402


def recall(blanks):
    return "Recall " + " ".join("____" for _ in blanks) + "."


def circle(names, radius, cx=0, cy=0):
    verts = []
    count = len(names)
    for index, name in enumerate(names):
        angle = -math.pi / 2 + 2 * math.pi * index / count
        verts.append(V(name, round(cx + radius * math.cos(angle)), round(cy + radius * math.sin(angle))))
    return verts


def add_plane(bank, stem, section, lecture, source, term, target, easy_prompt, reason, drawings):
    texts = prompts(easy_prompt, term)
    levels = {}
    names = ("easy", "medium", "hard", "extreme")
    for name, text, drawing in zip(names, texts, drawings):
        vertices, edges = drawing["vertices"], drawing["edges"]
        spec = {
            "prompt": text,
            "vertices": vertices,
            "edges": edges,
            "reason": reason,
            "target": target,
        }
        question = {"graph": {"vertices": vertices, "edges": edges}}
        if drawing.get("points"):
            spec["points"] = drawing["points"]
            question["points"] = drawing["points"]
        if drawing.get("dual"):
            spec["dual"] = drawing["dual"]
            question["dual"] = drawing["dual"]
        if drawing.get("marked"):
            spec["marked"] = drawing["marked"]
            question["marked"] = drawing["marked"]
        spec["expect"] = CHECKERS[term](question)
        levels[name] = spec
    bank.add_ident(stem=stem, section=section, lecture=lecture, source=source, term=term, levels=levels)


def square_with_ears(ears):
    """A square and triangular ears outside distinct sides. The interior 4-face is unique."""
    verts = [V("a", 0, 0), V("b", 280, 0), V("c", 280, 280), V("d", 0, 280)]
    edges = cycle_edges(["a", "b", "c", "d"])
    tips = [("ab", "a", "b", 140, -200), ("bc", "b", "c", 480, 140), ("cd", "c", "d", 140, 480), ("da", "d", "a", -200, 140)]
    for index, (name, left, right, x, y) in enumerate(tips[:ears]):
        verts.append(V(name, x, y))
        edges.append(edge(left, name))
        edges.append(edge(name, right))
    return {"vertices": verts, "edges": edges}


def triangle():
    verts = [V("a", 0, 0), V("b", 360, 0), V("c", 180, 320)]
    return verts, cycle_edges(["a", "b", "c"])


def square_diagonal():
    verts = [V("a", 0, 0), V("b", 320, 0), V("c", 320, 320), V("d", 0, 320)]
    edges = cycle_edges(["a", "b", "c", "d"]) + [edge("a", "c")]
    return verts, edges


def k4():
    verts = [V("a", 0, 0), V("b", 360, 0), V("c", 180, 340), V("d", 180, 120)]
    names = ["a", "b", "c", "d"]
    edges = [edge(names[i], names[j]) for i in range(4) for j in range(i + 1, 4)]
    return verts, edges


def k4_refined():
    verts, edges = k4()
    verts.append(V("e", 180, 40))
    edges.extend([edge("e", "a"), edge("e", "b"), edge("e", "d")])
    return verts, edges


def point(name, x, y):
    return {"id": name, "x": x, "y": y}


def cycle_points(inside, outside):
    verts = [V("a", 0, 0), V("b", 420, 0), V("c", 420, 420), V("d", 0, 420)]
    edges = cycle_edges(["a", "b", "c", "d"])
    interior = [point("i0", 210, 210), point("i1", 210, 80), point("i2", 80, 210)]
    exterior = [
        point("o0", -100, 210),
        point("o1", 520, 210),
        point("o2", 210, -100),
        point("o3", 210, 520),
        point("o4", 520, 520),
    ]
    return {"vertices": verts, "edges": edges, "points": interior[:inside] + exterior[:outside]}


def quad_ears(count):
    """A triangle plus `count` exterior 4-faces. One bounded face has odd length."""
    verts = [V("a", 0, 0), V("b", 360, 0), V("c", 180, 340)]
    edges = cycle_edges(["a", "b", "c"])
    specs = [
        ("p0", "q0", "a", "b", (90, -220), (270, -220)),
        ("p1", "q1", "b", "c", (520, 40), (400, 360)),
        ("p2", "q2", "c", "a", (-40, 360), (-160, 40)),
        ("p3", "q3", "p0", "q0", (90, -420), (270, -420)),
    ]
    for name_l, name_r, left, right, (x1, y1), (x2, y2) in specs[:count]:
        verts.append(V(name_l, x1, y1))
        verts.append(V(name_r, x2, y2))
        edges.extend([edge(left, name_l), edge(name_l, name_r), edge(name_r, right)])
    return {"vertices": verts, "edges": edges}


def cycle_pendants(length, pendants):
    names = [f"c{i}" for i in range(length)]
    verts = circle(names, 200)
    edges = cycle_edges(names)
    for index in range(pendants):
        tip = f"t{index}"
        angle = -math.pi / 2 + 2 * math.pi * index / length
        verts.append(V(tip, round(340 * math.cos(angle)), round(340 * math.sin(angle))))
        edges.append(edge(names[index], tip))
    dual, _faces = dual_graph(verts, edges)
    return {"vertices": verts, "edges": edges, "dual": dual}


def pack(vertices, edges, **extra):
    drawing = {"vertices": vertices, "edges": edges}
    drawing.update(extra)
    return drawing


def section_text(bank):
    section, lecture = "6.1", 23
    definitions = [
        ("c6s1-curve", "Definition 23.1", "Polygonal curve",
         "A curve is the image of a continuous map from the unit interval into the plane. A polygonal curve is made of finitely many line segments.",
         "polygonal curve", ("polygonal curve", "line segments"),
         ("unit interval", "polygonal curve", "line segments")),
        ("c6s1-drawing", "Definition 23.1", "Drawing",
         "A drawing assigns distinct points to the vertices and a polygonal curve to each edge.",
         "distinct points", ("drawing", "distinct points"),
         ("drawing", "distinct points", "polygonal curve")),
        ("c6s1-crossing", "Definition 23.1", "Crossing",
         "A crossing is a point common to two edges that is not a common endpoint.",
         "common endpoint", ("crossing", "common endpoint"),
         ("crossing", "two edges", "common endpoint")),
        ("c6s1-planar", "Definition 23.1", "Planar graph",
         "A graph is planar when it has a drawing without crossings, and that drawing is a planar embedding.",
         "planar embedding", ("planar", "planar embedding"),
         ("planar", "without crossings", "planar embedding")),
        ("c6s1-plane", "Definition 23.1", "Plane graph",
         "A plane graph is one particular planar embedding.",
         "plane graph", ("plane graph", "planar embedding"),
         ("plane graph", "particular", "planar embedding")),
        ("c6s1-region", "Definition 23.1", "Region",
         "A region is an open set that contains a polygonal curve between any two of its points.",
         "open set", ("region", "open set"),
         ("region", "open set", "polygonal curve")),
        ("c6s1-face", "Definition 23.1", "Face",
         "The faces of a plane graph are the maximal regions containing no point of the drawing, and exactly one face is unbounded.",
         "unbounded", ("faces", "unbounded"),
         ("faces", "maximal regions", "unbounded")),
        ("c6s1-outer", "Definition 23.1", "Outer face",
         "The outer face is the unique unbounded face of a plane graph.",
         "outer face", ("outer face", "unbounded face"),
         ("outer face", "unique", "unbounded face")),
        ("c6s1-conflict", "Lemma 23.2", "Conflicting chords",
         "Two chords of a cycle conflict when their four endpoints are distinct and alternate around the cycle.",
         "alternate", ("conflict", "alternate"),
         ("chords", "four endpoints", "alternate")),
        ("c6s1-dual", "Definition 23.4", "Dual graph",
         "The dual has one vertex for each face and one edge for each edge of the plane graph, joining the faces on the two sides of that edge.",
         "one vertex for each face", ("dual", "one vertex for each face"),
         ("dual", "one vertex for each face", "two sides")),
        ("c6s1-length", "Definition 23.6", "Face length",
         "The length of a face is the total length of the closed walks bounding it, and a cut-edge on the boundary contributes 2.",
         "contributes 2", ("length of a face", "contributes 2"),
         ("length of a face", "closed walks", "contributes 2")),
        ("c6s1-outerplanar", "Definition 23.12", "Outerplanar graph",
         "A graph is outerplanar when it has an embedding in which every vertex lies on the outer face.",
         "outerplanar", ("outerplanar", "outer face"),
         ("outerplanar", "every vertex", "outer face")),
        ("c6s1-outerplane", "Definition 23.12", "Outerplane graph",
         "An outerplane graph is an outerplanar embedding, with every vertex already on the outer face.",
         "outerplane graph", ("outerplane graph", "outerplanar embedding"),
         ("outerplane graph", "outerplanar embedding", "outer face")),
        ("c6s1-maximal-planar", "Definition 23.19", "Maximal planar",
         "A maximal planar graph is a simple planar graph that is not a spanning subgraph of any other simple planar graph.",
         "maximal planar", ("maximal planar", "spanning subgraph"),
         ("maximal planar", "simple planar graph", "spanning subgraph")),
        ("c6s1-triangulation", "Definition 23.19", "Triangulation",
         "A triangulation is a simple plane graph in which every face boundary is a 3-cycle.",
         "3-cycle", ("triangulation", "3-cycle"),
         ("triangulation", "simple plane graph", "3-cycle")),
        ("c6s1-maximal-plane", "Definition 23.19", "Maximal plane graph",
         "A maximal plane graph is a simple plane graph to which no edge can be added in the drawing without a crossing or a multiple edge.",
         "multiple edge", ("maximal plane graph", "multiple edge"),
         ("maximal plane graph", "no edge can be added", "multiple edge")),
        ("c6s1-platonic", "Proposition 23.22", "Regular polyhedron",
         "A regular polyhedron in this section is a connected plane graph that is k-regular and has every face of length l, with k and l at least 3.",
         "k-regular", ("regular polyhedron", "k-regular"),
         ("regular polyhedron", "k-regular", "length l")),
    ]
    for row in definitions:
        add_text(bank, "definition", row[0], section, lecture, row[1], row[2], row[3], row[4], row[5], recall(row[6]), row[6])

    formulas = [
        ("c6s1-nonplanar", "Proposition 23.3", "K5 and K3,3",
         "K5 and K3,3 are not planar. On a 5-cycle the conflict graph of the five chords is a 5-cycle, and the three chords of K3,3 pairwise conflict.",
         "not planar", ("K5", "not planar"),
         ("K5", "K3,3", "not planar"),
         "At most two of the five chords of K5 can lie inside a spanning cycle, and at most two can lie outside.",
         "at most two", ("five chords", "at most two"),
         ("five chords", "inside", "at most two")),
        ("c6s1-dual-examples", "Example 23.5", "Duals of small graphs",
         "Every embedding of K4 has dual isomorphic to K4, the dual of the cube is K2,2,2, and the dual of the paw has 2 vertices and 4 edges.",
         "2 vertices and 4 edges", ("dual isomorphic to K4", "2 vertices and 4 edges"),
         ("dual isomorphic to K4", "K2,2,2", "2 vertices and 4 edges"),
         "The pendant edge of the paw is a cut-edge, so the corresponding dual edge is a loop.",
         "a loop", ("cut-edge", "a loop"),
         ("pendant edge", "cut-edge", "a loop")),
        ("c6s1-two-embeddings", "Example 23.7", "Nonisomorphic duals",
         "One graph has an embedding with face lengths 3, 6, 7 and another with face lengths 3, 4, 9, and both lists sum to 16.",
         "sum to 16", ("3, 6, 7", "sum to 16"),
         ("3, 6, 7", "3, 4, 9", "sum to 16"),
         "Those two embeddings have 8 edges, so twice the number of edges is 16.",
         "8 edges", ("8 edges", "twice the number of edges"),
         ("8 edges", "twice the number of edges", "16")),
        ("c6s1-sum", "Proposition 23.8", "Sum of face lengths",
         "In every plane graph the face lengths sum to twice the number of edges.",
         "twice the number of edges", ("face lengths", "twice the number of edges"),
         ("plane graph", "face lengths", "twice the number of edges"),
         "The paw has face lengths 3 and 5, and those lengths sum to 8.",
         "sum to 8", ("face lengths 3 and 5", "sum to 8"),
         ("paw", "face lengths 3 and 5", "sum to 8")),
        ("c6s1-bonds", "Theorem 23.9", "Cycles and bonds",
         "An edge set D of a plane graph is a cycle if and only if the corresponding dual edges form a bond of the dual. With H the spanning subgraph of those edges, the number of components of the dual minus those dual edges is 1 plus the size of D, minus n, plus the number of components of H.",
         "a bond of the dual", ("a cycle", "a bond of the dual"),
         ("a cycle", "a bond of the dual", "number of components of H"),
         "When D is every edge of a drawn 4-cycle, that count of dual components is 2.",
         "is 2", ("4-cycle", "is 2"),
         ("4-cycle", "every edge", "is 2")),
        ("c6s1-bipartite", "Theorem 23.11", "Even faces",
         "A plane graph is bipartite if and only if every face has even length, and if and only if its dual is Eulerian.",
         "even length", ("bipartite", "even length"),
         ("bipartite", "even length", "Eulerian"),
         "A drawn 4-cycle is bipartite and both of its faces have length 4.",
         "length 4", ("4-cycle", "length 4"),
         ("4-cycle", "bipartite", "length 4")),
        ("c6s1-not-outer", "Proposition 23.14", "Planar but not outerplanar",
         "K4 and K2,3 are planar, and neither is outerplanar.",
         "neither is outerplanar", ("K4", "neither is outerplanar"),
         ("K4", "K2,3", "neither is outerplanar"),
         "K2,3 has 5 vertices, so a spanning cycle would have odd length.",
         "odd length", ("5 vertices", "odd length"),
         ("K2,3", "5 vertices", "odd length")),
        ("c6s1-outer-degree", "Proposition 23.15", "Outerplanar degree",
         "Every simple outerplanar graph has a vertex of degree at most 2, and a connected one with at least 4 vertices has two nonadjacent vertices of that same degree.",
         "degree at most 2", ("simple outerplanar graph", "degree at most 2"),
         ("simple outerplanar graph", "at least 4 vertices", "degree at most 2"),
         "A cycle is outerplanar and its minimum degree is 2.",
         "minimum degree is 2", ("A cycle", "minimum degree is 2"),
         ("A cycle", "outerplanar", "minimum degree is 2")),
        ("c6s1-euler", "Theorem 23.16", "Euler's formula",
         "A connected plane graph satisfies n minus e plus f equals 2. A plane graph with k components satisfies n minus e plus f equals k plus 1.",
         "equals 2", ("connected plane graph", "equals 2"),
         ("connected plane graph", "equals 2", "k plus 1"),
         "A triangle has 3 vertices, 3 edges and 2 faces, and 3 minus 3 plus 2 equals 2.",
         "equals 2", ("2 faces", "equals 2"),
         ("3 vertices", "3 edges", "2 faces")),
        ("c6s1-edge-bound", "Theorem 23.17", "Planar edge bounds",
         "A simple planar graph with at least 3 vertices has at most 3n minus 6 edges. If it is also triangle-free, it has at most 2n minus 4 edges.",
         "3n minus 6", ("at least 3 vertices", "3n minus 6"),
         ("at least 3 vertices", "3n minus 6", "2n minus 4"),
         "K4 has 6 edges, equal to 3 times 4 minus 6. A 4-cycle has 4 edges, equal to 2 times 4 minus 4.",
         "equal to 2 times 4 minus 4", ("6 edges", "equal to 2 times 4 minus 4"),
         ("K4", "6 edges", "equal to 2 times 4 minus 4")),
        ("c6s1-euler-nonplanar", "Example 23.18", "Euler obstructs K5 and K3,3",
         "K5 has 10 edges, which is more than 9, and triangle-free K3,3 has 9 edges, which is more than 8.",
         "more than 9", ("10 edges", "more than 9"),
         ("10 edges", "more than 9", "more than 8"),
         "The bound 3 times 5 minus 6 is 9, and the bound 2 times 6 minus 4 is 8.",
         "is 8", ("is 9", "is 8"),
         ("3 times 5 minus 6", "is 9", "is 8")),
        ("c6s1-maximal", "Proposition 23.20", "Triangulations",
         "For a simple plane graph with at least 3 vertices, having 3n minus 6 edges, being a triangulation, and being a maximal plane graph are equivalent. Such a graph has 2n minus 4 faces.",
         "2n minus 4 faces", ("3n minus 6 edges", "2n minus 4 faces"),
         ("3n minus 6 edges", "triangulation", "2n minus 4 faces"),
         "K4 has 4 vertices, 6 edges and 4 faces, and 2 times 4 minus 4 is 4.",
         "is 4", ("4 faces", "is 4"),
         ("4 vertices", "6 edges", "4 faces")),
        ("c6s1-polyhedra", "Proposition 23.22", "Five regular polyhedra",
         "If k and l are at least 3, then (k minus 2) times (l minus 2) is less than 4, and the only solutions are (3, 3), (3, 4), (4, 3), (3, 5) and (5, 3).",
         "less than 4", ("(k minus 2) times (l minus 2)", "less than 4"),
         ("k and l are at least 3", "(k minus 2) times (l minus 2)", "less than 4"),
         "The tetrahedron has 4 vertices, 6 edges and 4 faces.",
         "4 faces", ("4 vertices", "4 faces"),
         ("tetrahedron", "6 edges", "4 faces")),
    ]
    for row in formulas:
        add_formula(
            bank, row[0], section, lecture, row[1], row[2], row[3], row[4], row[5], recall(row[6]), row[6],
            row[7], row[8], row[9], recall(row[10]), row[10],
        )

    concepts = [
        ("c6s1-lemma", "Lemma 23.2", "Chords on one side",
         "Conflicting chords of a cycle in a plane graph do not both lie in the interior, and they do not both lie in the exterior.",
         "the exterior", ("the interior", "the exterior"),
         ("Conflicting chords", "the interior", "the exterior"), None),
        ("c6s1-place", "Proposition 23.3", "Placing the chords",
         "The five chords of K5 have conflict graph a 5-cycle, so at most two go inside a spanning cycle and at most two go outside. The three chords of K3,3 pairwise conflict, so they cannot all be placed.",
         "cannot all be placed", ("conflict graph a 5-cycle", "cannot all be placed"),
         ("five chords", "conflict graph a 5-cycle", "cannot all be placed"), None),
        ("c6s1-second-proof", "Example 23.18", "A second nonplanarity proof",
         "Euler's formula gives a second proof that K5 and K3,3 are nonplanar: 10 exceeds 3 times 5 minus 6, and 9 exceeds 2 times 6 minus 4.",
         "second proof", ("Euler's formula", "second proof"),
         ("Euler's formula", "K5", "K3,3"), None),
        ("c6s1-loops", "Example 23.5", "Loops and multiple edges in the dual",
         "A cut-edge of a plane graph becomes a loop in the dual, and two faces that share several edges give multiple edges in the dual.",
         "a loop", ("cut-edge", "a loop"),
         ("cut-edge", "a loop", "multiple edges"), None),
        ("c6s1-same-graph", "Example 23.7", "Different duals",
         "One abstract graph can have two embeddings whose duals are not isomorphic, because the face-length lists 3, 6, 7 and 3, 4, 9 are different.",
         "not isomorphic", ("two embeddings", "not isomorphic"),
         ("two embeddings", "3, 6, 7", "3, 4, 9"), None),
        ("c6s1-face-color", "Definition 23.4", "Coloring faces",
         "A proper coloring of the dual is a coloring of the faces in which faces that share an edge receive different colors.",
         "different colors", ("proper coloring of the dual", "different colors"),
         ("proper coloring of the dual", "faces", "different colors"), None),
        ("c6s1-pitfall-bond", "Pitfall 23.10", "The acyclic case",
         "The cycle-bond proof counts faces of the spanning subgraph by Euler's formula. West left the acyclic case as an exercise; the notes replace that appeal by the same count.",
         "an exercise", ("Euler's formula", "an exercise"),
         ("spanning subgraph", "Euler's formula", "an exercise"), None),
        ("c6s1-sum-inside", "Theorem 23.11", "Lengths inside a cycle",
         "If every face has even length, a cycle is even: the sum of the lengths of the faces inside the cycle counts each cycle edge once and each interior edge twice.",
         "each cycle edge once", ("even length", "each cycle edge once"),
         ("even length", "each cycle edge once", "twice"), None),
        ("c6s1-dual-degrees", "Theorem 23.11", "Dual degrees",
         "The degree of a dual vertex is the length of the corresponding face, with a loop counted twice, so the dual is Eulerian exactly when every face length is even.",
         "every face length is even", ("length of the corresponding face", "every face length is even"),
         ("dual vertex", "a loop counted twice", "every face length is even"), None),
        ("c6s1-why-not-outer", "Proposition 23.14", "Why K4 and K2,3 fail",
         "K2,3 has no spanning cycle, because that cycle would have length 5. In K4 the two chords of a spanning 4-cycle would both have to lie inside it.",
         "length 5", ("no spanning cycle", "length 5"),
         ("K2,3", "length 5", "inside it"), None),
        ("c6s1-induction", "Proposition 23.15", "Outerplanar induction",
         "The outerplanar degree proof splits a cut-vertex into lobes, and in the 2-connected case a chord splits the outer cycle into two smaller outerplanar graphs.",
         "two smaller outerplanar graphs", ("lobes", "two smaller outerplanar graphs"),
         ("cut-vertex", "a chord", "two smaller outerplanar graphs"), None),
        ("c6s1-euler-induct", "Theorem 23.16", "Induction for Euler",
         "Euler's formula is proved by induction on e minus n plus 1. Deleting a cycle edge keeps the graph connected and drops the number of faces by 1. West's contraction proof also needs the fact that contraction does not change the number of faces.",
         "drops the number of faces by 1", ("e minus n plus 1", "drops the number of faces by 1"),
         ("e minus n plus 1", "cycle edge", "number of faces"), None),
        ("c6s1-same-faces", "Theorem 23.16", "The same number of faces",
         "Every embedding of a connected planar graph has the same number of faces, because n minus e plus f equals 2 fixes f.",
         "the same number of faces", ("connected planar graph", "the same number of faces"),
         ("connected planar graph", "n minus e plus f equals 2", "the same number of faces"), None),
        ("c6s1-triangle-free", "Theorem 23.17", "Faces of length at least 4",
         "A simple triangle-free plane graph has no face of length 3, so every face has length at least 4. The bound of 2n minus 4 needs at least 3 vertices, since K2 is a counterexample without that hypothesis.",
         "at least 4", ("length 3", "at least 4"),
         ("triangle-free", "length 3", "at least 4"), None),
        ("c6s1-join", "Theorem 23.17", "Joining components",
         "Edges added to join components of a plane graph can be chosen as cut-edges, so they create no triangle and the triangle-free bound still applies.",
         "no triangle", ("cut-edges", "no triangle"),
         ("join components", "cut-edges", "no triangle"), None),
        ("c6s1-k5-face", "Proposition 23.20", "A face with four vertices",
         "In a maximal plane graph the vertices on a face form a clique of size at most 3. Four vertices on one face would let a new interior vertex form a planar K5.",
         "a planar K5", ("clique of size at most 3", "a planar K5"),
         ("maximal plane graph", "clique of size at most 3", "a planar K5"), None),
        ("c6s1-n2", "Pitfall 23.21", "Two vertices",
         "The equivalence of 3n minus 6 edges with being a triangulation needs at least 3 vertices. On 2 vertices the empty graph has 3n minus 6 edges and is not a triangulation.",
         "not a triangulation", ("2 vertices", "not a triangulation"),
         ("3n minus 6 edges", "2 vertices", "not a triangulation"), None),
        ("c6s1-kn", "Proposition 23.22", "Handshakes for polyhedra",
         "For a k-regular plane graph with every face of length l, the degree sum and the face-length sum give k n equals 2e equals l f.",
         "l f", ("k n equals 2e", "l f"),
         ("k-regular", "k n equals 2e", "l f"), None),
        ("c6s1-where", "Definition 23.1", "Where a point lies",
         "A point that is not on the drawing lies in exactly one face. Exactly one face is unbounded, and that face is the outer face.",
         "exactly one face", ("not on the drawing", "exactly one face"),
         ("not on the drawing", "exactly one face", "outer face"), None),
    ]
    for row in concepts:
        add_text(bank, "concept", row[0], section, lecture, row[1], row[2], row[3], row[4], row[5], recall(row[6]), row[6], cited=row[7])


def section_ident(bank):
    section, lecture = "6.1", 23
    add_plane(
        bank, "c6s1-four", section, lecture, "Definition 23.6", "Length-4 face", "face",
        "Identify the unique face of length 4.",
        "One bounded face is a 4-cycle. Each ear is a triangle, and the outer walk is longer than 4.",
        [square_with_ears(ears) for ears in (1, 2, 3, 4)],
    )
    add_plane(
        bank, "c6s1-outer", section, lecture, "Definition 23.1", "Outer face", "face",
        "Identify the outer face.",
        "The outer face is the unique unbounded face. Its boundary walk is the clockwise one.",
        [pack(*triangle()), pack(*square_diagonal()), pack(*k4()), pack(*k4_refined())],
    )
    add_plane(
        bank, "c6s1-marked", section, lecture, "Definition 23.1", "Marked face", "face",
        "Identify the face that contains the marked point.",
        "The marked point lies off the drawing, so it belongs to exactly one face.",
        [
            pack(*triangle(), points=[point("p", 180, 80)]),
            pack(*square_diagonal(), points=[point("p", 80, 240)]),
            pack(*k4(), points=[point("p", 180, 40)]),
            pack(*k4_refined(), points=[point("p", 60, 200)]),
        ],
    )
    add_plane(
        bank, "c6s1-inside", section, lecture, "Definition 23.1", "Inside point", "point",
        "Identify the marked points that lie inside the cycle.",
        "The cycle is a closed polygonal curve. A marked point is inside when it lies in the unique bounded face.",
        [cycle_points(inside, outside) for inside, outside in ((3, 2), (2, 3), (2, 4), (1, 5))],
    )
    add_plane(
        bank, "c6s1-odd", section, lecture, "Theorem 23.11", "Odd face", "face",
        "Identify the unique bounded face of odd length.",
        "An odd bounded face shows that the plane graph is not bipartite. The other bounded faces in these drawings are even.",
        [pack(*triangle()), quad_ears(1), quad_ears(2), quad_ears(4)],
    )
    add_plane(
        bank, "c6s1-bridge", section, lecture, "Example 23.5", "Plane bridge", "edge",
        "Identify the cut-edges. Each is a loop in the dual drawn beside the graph.",
        "A pendant edge is a cut-edge, so both of its sides lie in the outer face and its dual edge is a loop. Cycle edges are not cut-edges.",
        [cycle_pendants(length, pendants) for length, pendants in ((3, 2), (4, 2), (5, 2), (8, 1))],
    )


def review():
    problems = []
    for path in sorted((ROOT / "quiz_mode" / "chapter_6").rglob("*.json")):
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
    section_text(bank)
    section_ident(bank)
    if bank.errors:
        print(f"{len(bank.errors)} build errors")
        for error in bank.errors:
            print("-", error)
        return 1
    target = ROOT / "quiz_mode" / "chapter_6"
    if target.exists():
        shutil.rmtree(target)
    count = bank.write()
    problems = review()
    if problems:
        print(f"{len(problems)} blank problems")
        for problem in problems:
            print("-", problem)
        return 1
    print(f"wrote {count} question files")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
