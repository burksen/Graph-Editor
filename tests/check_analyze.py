#!/usr/bin/env python3
"""Checks for the Analyze window.

    xvfb-run -a python3 tests/check_analyze.py

Every menu row must name a real method. Algorithms are listed twice and both
rows are the same method. The new Chapter 6 and Chapter 7 checks are run on
known graphs, and the exact searches refuse graphs past their size guard.
"""

from __future__ import annotations

import re
import sys
import traceback
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from editor.analyze_catalog import HEADINGS, SECTION_OF, menu_label, menu_sections, operations
from editor.analyze_ops import (
    HAM_LIMIT,
    bondy_chvatal,
    chvatal_erdos,
    chvatal_sequence,
    class_text,
    component_condition,
    dirac,
    edge_bounds,
    edge_chromatic,
    euler_text,
    faces_text,
    hamilton_cycle,
    hamilton_path,
    hamilton_text,
    hungarian,
    is_outerplanar,
    is_planar,
    konig_cover,
    maximal_planar,
    maximum_matching,
    misra_gries,
    one_factorization,
    ore,
    overfull,
    planarity_text,
    simple_graph,
    tutte_text,
)
from editor.app import GraphEditor


def graph(pairs):
    verts = sorted({v for edge in pairs for v in edge})
    return simple_graph(verts, pairs)


def complete(n):
    return graph([(i, j) for i in range(n) for j in range(i + 1, n)])


def cycle(n):
    return graph([(i, (i + 1) % n) for i in range(n)])


def biclique(a, b):
    return graph([(i, a + j) for i in range(a) for j in range(b)])


def petersen():
    edges = [(i, (i + 1) % 5) for i in range(5)]
    edges += [(i, i + 5) for i in range(5)]
    inner = [5, 7, 9, 6, 8]
    edges += [(inner[i], inner[(i + 1) % 5]) for i in range(5)]
    return graph(edges)


def cube():
    edges = []
    for i in range(8):
        for bit in range(3):
            j = i ^ (1 << bit)
            if i < j:
                edges.append((i, j))
    return graph(edges)


def wheel(n):
    edges = [(0, i) for i in range(1, n)]
    rim = list(range(1, n))
    edges += [(rim[i], rim[(i + 1) % len(rim)]) for i in range(len(rim))]
    return graph(edges)


def edge_ids(adj):
    rows = []
    number = 0
    for u in adj:
        for v in adj[u]:
            if u < v:
                rows.append((number, u, v))
                number += 1
    return rows


FAILURES = []


def check(name, cond):
    if cond:
        print("OK", name)
    else:
        FAILURES.append(name)
        print("FAIL", name)


def check_menu(editor):
    sections = menu_sections()
    titles = [title for title, _rows in sections]
    check("heading order", titles == list(HEADINGS))
    labels = {}
    for title, rows in sections:
        for op in rows:
            key, label, method, tip, concepts, algorithm, _new = op
            fn = getattr(editor, method, None)
            check(f"callable {title} / {label}", callable(fn))
            check(f"tooltip {label}", isinstance(tip, str) and len(tip.split()) >= 6)
            labels.setdefault(key, []).append((title, fn, algorithm, concepts))
    for key, places in labels.items():
        methods = {item[1] for item in places}
        check(f"one implementation {key}", len(methods) == 1)
        algorithm = places[0][2]
        headings = [item[0] for item in places]
        if algorithm:
            check(f"algorithm listed twice {key}", "Algorithms" in headings and len(headings) >= 2)
    old = {
        "Count Graphs", "Total Vertex Amount", "Degree Per Vertex", "Maximal Vertex",
        "Total Edges", "Total Cut-Vertices", "Total Cut-Edges", "Connectivity κ",
        "Edge-connectivity κ′", "Bonds", "Blocks", "Local connectivity", "Maximum flow",
        "Bipartite", "Complete Graph?", "k-regular graph?", "Cycle Present?",
        "Eulerian Path", "Color Vertices", "Proper coloring", "Chromatic number χ",
        "χ(G; k)", "Chordal", "Perfect", "Tree or Forest?", "Walk Analysis", "Metrics",
        "Form Subgraph", "Kruskal", "Dijkstra", "Complete Analysis",
    }
    shown = {op[1] for op in operations()}
    check("old operations kept", old <= shown)
    numbered = re.compile(r"^\d+\.\d+: .+")
    for op in operations():
        label = menu_label(op)
        section = SECTION_OF.get(op[0])
        if section is None:
            check(f"unnumbered {op[1]}", label == op[1])
        else:
            check(f"section label {op[1]}", label == f"{section}: {op[1]}" and numbered.match(label) is not None)
    check("vertex count is 1.2", menu_label(next(op for op in operations() if op[0] == "nverts")) == "1.2: Total Vertex Amount")
    check("complete graph is 1.2", menu_label(next(op for op in operations() if op[0] == "complete")) == "1.2: Complete Graph?")
    check("complete analysis stays plain", menu_label(next(op for op in operations() if op[0] == "complete_analysis")) == "Complete Analysis")
    check("form subgraph stays plain", menu_label(next(op for op in operations() if op[0] == "subgraph")) == "Form Subgraph")
    window = editor.analyze_dialog()
    editor.update()
    again = editor.analyze_dialog()
    check("one analyze window", window is again)
    check(
        "complete graph is not complete analysis",
        editor._an_is_complete is not editor._an_complete_analysis,
    )
    editor.vertices = [
        {"id": 0, "x": 0.0, "y": 1.0, "label": "0", "kind": "integer"},
        {"id": 1, "x": -1.0, "y": -1.0, "label": "1", "kind": "integer"},
        {"id": 2, "x": 1.0, "y": -1.0, "label": "2", "kind": "integer"},
        {"id": 3, "x": 0.0, "y": 0.0, "label": "3", "kind": "integer"},
    ]
    pairs = [(0, 1), (1, 2), (2, 0), (0, 3), (1, 3), (2, 3)]
    editor.edges = [
        {"id": i, "u": a, "v": b, "directed": False, "user_weight": None, "loop_hx": 0.0, "loop_hy": 1.0}
        for i, (a, b) in enumerate(pairs)
    ]
    editor.next_vid = 4
    editor.next_eid = len(pairs)
    editor._an_planarity()
    editor._an_faces()
    editor._an_misra_gries()
    editor.update()
    check("K4 drawing is planar", editor.analysis_log[-3][0] == "Planarity" and "Planar: Yes" in editor.analysis_log[-3][1])
    editor._an_complete_analysis()
    editor.update()
    report = editor._tool_windows["report:Complete Analysis"]
    body = ""
    for child in report.winfo_children():
        if child.winfo_class() == "Text":
            body = child.get("1.0", "end")
    check("complete analysis has matching", "Maximum matching" in body and "König's theorem" in body)
    check("complete analysis has planarity", "Planarity" in body and "Planar: Yes" in body)
    texts = []
    for child in window.winfo_children():
        texts.extend(_labels(child))
    for heading in HEADINGS:
        check(f"window shows {heading}", heading in texts)
    check("menu numbers cut vertices", "1.1: Total Cut-Vertices" in texts)
    check("menu numbers faces", "6.1: Faces and face lengths" in texts)


def _labels(widget):
    found = []
    if widget.winfo_class() == "Label":
        found.append(widget.cget("text"))
    for child in widget.winfo_children():
        found.extend(_labels(child))
    return found


def check_known():
    k4, k5 = complete(4), complete(5)
    c5, k33, pet, box, w6 = cycle(5), biclique(3, 3), petersen(), cube(), wheel(6)
    check("K4 planar", is_planar(k4))
    check("K5 nonplanar", not is_planar(k5))
    check("K3,3 nonplanar", not is_planar(k33))
    check("Petersen nonplanar", not is_planar(pet))
    check("cube planar", is_planar(box))
    check("C5 planar", is_planar(c5))
    check("wheel planar", is_planar(w6))
    check("C5 outerplanar", is_outerplanar(c5))
    check("K4 not outerplanar", not is_outerplanar(k4))
    check("K2,3 not outerplanar", not is_outerplanar(biclique(2, 3)))
    check("wheel not outerplanar", not is_outerplanar(w6))
    check("K4 maximal", "Maximal planar: Yes" in maximal_planar(k4))
    check("K5 not maximal", "Maximal planar: No" in maximal_planar(k5))
    check("K5 breaks 3n-6", "e ≤ 3n − 6: No" in edge_bounds(k5))
    check("K3,3 breaks 2n-4", "e ≤ 2n − 4: No" in edge_bounds(k33))
    points = {0: (0.0, 0.0), 1: (2.0, 0.0), 2: (2.0, 2.0), 3: (0.0, 2.0)}
    square = [(0, 0, 1), (1, 1, 2), (2, 2, 3), (3, 3, 0)]
    text, _faces, used = faces_text(points, square, 4)
    check("square faces", "Face 1" in text and "length 4" in text and used == 4 and "Sum of the lengths = 8" in text)
    square_adj = graph([(0, 1), (1, 2), (2, 3), (3, 0)])
    check("square euler", "Euler's formula holds" in euler_text(square_adj, points, square))
    for name, adj, chi in (
        ("K4", k4, 3), ("C5", c5, 3), ("K5", k5, 5), ("K3,3", k33, 3),
        ("Petersen", pet, 4), ("cube", box, 3),
    ):
        report = edge_chromatic(adj, edge_ids(adj))
        check(f"chi' {name}", report["chi"] == chi)
        colored = misra_gries(adj)
        delta = max(len(adj[v]) for v in adj)
        proper = True
        seen = {}
        for a, b in colored:
            color = colored[(a, b)]
            if color > delta or color in seen.get(a, ()) or color in seen.get(b, ()):
                proper = False
            seen.setdefault(a, set()).add(color)
            seen.setdefault(b, set()).add(color)
        missing = 0
        for u in adj:
            for v in adj[u]:
                key = (u, v) if u < v else (v, u)
                if key not in colored:
                    missing += 1
        check(f"Misra–Gries {name}", proper and missing == 0)
    check("K4 class 1", "Class 1." in class_text(k4, edge_ids(k4))[0])
    check("C5 class 2", "Class 2." in class_text(c5, edge_ids(c5))[0])
    check("Petersen class 2", "Class 2." in class_text(pet, edge_ids(pet))[0])
    check("K4 factors", one_factorization(k4, edge_ids(k4)).startswith("1-factorization: Yes"))
    check("Petersen no factor", one_factorization(pet, edge_ids(pet)).startswith("1-factorization: No"))
    check("C5 no factor", one_factorization(c5, edge_ids(c5)).startswith("1-factorization: No"))
    check("cube factors", one_factorization(box, edge_ids(box)).startswith("1-factorization: Yes"))
    check("K5 overfull", "Overfull: Yes" in overfull(k5))
    check("C5 overfull", "Overfull: Yes" in overfull(c5))
    check("K4 not overfull", "Overfull: No" in overfull(k4))
    check("C5 cycle", hamilton_cycle(c5) is not False and hamilton_cycle(c5) is not None)
    check("Petersen no cycle", hamilton_cycle(pet) is False)
    check("Petersen path", hamilton_path(pet) not in (False, None))
    check("cube cycle", hamilton_cycle(box) not in (False, None))
    check("K3,3 cycle", hamilton_cycle(k33) not in (False, None))
    big = cycle(HAM_LIMIT + 4)
    check("hamilton guard", hamilton_text(big, True).startswith("Hamilton cycle: not searched"))
    check("Dirac K5", dirac(k5).startswith("Dirac's condition: Yes"))
    check("Dirac C5", dirac(c5).startswith("Dirac's condition: No"))
    check("Ore K3,3", ore(k33).startswith("Ore's condition: Yes"))
    check("Ore C5", ore(c5).startswith("Ore's condition: No"))
    almost = complete(5)
    almost[0].remove(1)
    almost[1].remove(0)
    text, added = bondy_chvatal(almost)
    check("closure adds the missing K5 edge", (0, 1) in added or (1, 0) in added)
    check("closure of that graph is Hamiltonian", "so the original graph is Hamiltonian" in text)
    check("Chvátal C5", chvatal_sequence(c5).startswith("Chvátal's condition: No"))
    check("Chvátal K5", chvatal_sequence(k5).startswith("Chvátal's condition: Yes"))
    check("Chvátal–Erdős C5", "Chvátal–Erdős: Yes" in chvatal_erdos(c5))
    check("Chvátal–Erdős Petersen", "Chvátal–Erdős: No" in chvatal_erdos(pet))
    two = graph([(0, 1), (2, 3)])
    check("necessary condition", component_condition(two).startswith("c(G − S) ≤ |S|: No"))
    check("planarity text K5", "Planar: No" in planarity_text(k5)[0])
    check("matching triangle", len(maximum_matching(cycle(3))) == 1)
    check("matching K4", len(maximum_matching(k4)) == 2)
    check("matching Petersen", len(maximum_matching(pet)) == 5)
    check("matching K3,3", len(maximum_matching(k33)) == 3)
    cover = konig_cover(k33, maximum_matching(k33))
    check("König K3,3", cover is not None and len(cover) == 3)
    check("König rejects K3", konig_cover(cycle(3), maximum_matching(cycle(3))) is None)
    check("Tutte K4", tutte_text(k4).startswith("Tutte's condition: Yes"))
    check("Tutte path of 3", tutte_text(graph([(0, 1), (1, 2)])).startswith("Tutte's condition: No"))
    check("Tutte Petersen", tutte_text(pet).startswith("Tutte's condition: Yes"))
    big_tutte = cycle(22)
    check("Tutte guard", tutte_text(big_tutte).startswith("Tutte's condition: not searched"))
    left, right = [0, 1], [2, 3]
    weights = {(0, 2): 1, (0, 3): 4, (1, 2): 5, (1, 3): 1}

    def weight(u, v):
        return weights.get((u, v), weights.get((v, u)))

    pairs, total = hungarian(left, right, weight)
    check("Hungarian weight", total == 9 and {(min(a, b), max(a, b)) for a, b in pairs} == {(0, 3), (1, 2)})


def main():
    check_known()
    root = GraphEditor()
    root.withdraw()
    root.update()
    try:
        check_menu(root)
    finally:
        root.destroy()
    if FAILURES:
        print(f"{len(FAILURES)} failed")
        return 1
    print("OK analyze checks")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception:
        traceback.print_exc()
        sys.exit(1)
