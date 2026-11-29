"""Build the Chapter 2 and Chapter 3 quiz banks.

Run from the repository root:

    python3 quiz_mode/tools/build_ch23.py
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from quiz_mode.tools.emit import Bank, V, cycle_edges, edge, path_edges, path_vertices  # noqa: E402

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


def add_def(bank, stem, section, lecture, source, term, statement, easy, medium, hard_prompt, hard, cited=None):
    bank.add_text(
        stem=stem,
        section=section,
        lecture=lecture,
        qtype="definition",
        source=source,
        term=term,
        statement=statement,
        easy_blank=easy,
        medium_blanks=medium,
        hard_prompt=hard_prompt,
        hard_blanks=hard,
        pool=POOL,
        cited=cited,
    )


def add_concept(bank, stem, section, lecture, source, term, statement, easy, medium, hard_prompt, hard, cited=None):
    bank.add_text(
        stem=stem,
        section=section,
        lecture=lecture,
        qtype="concept",
        source=source,
        term=term,
        statement=statement,
        easy_blank=easy,
        medium_blanks=medium,
        hard_prompt=hard_prompt,
        hard_blanks=hard,
        pool=POOL,
        cited=cited,
    )


def add_formula(bank, **kwargs):
    kwargs["pool"] = POOL
    kwargs["compute_pool"] = POOL
    bank.add_formula(**kwargs)


def circle(names, cx, cy, radius):
    verts = []
    count = len(names)
    for index, name in enumerate(names):
        angle = -math.pi / 2 + 2 * math.pi * index / count
        verts.append(V(name, round(cx + radius * math.cos(angle)), round(cy + radius * math.sin(angle))))
    return verts


def clique_edges(names):
    found = []
    for index, left in enumerate(names):
        for right in names[index + 1 :]:
            found.append(edge(left, right))
    return found


def prompts(easy):
    return {"easy": easy, "medium": easy.replace("Identify ", "Find ").replace("Identify", "Find"), "hard": easy.split()[-1].rstrip(".") + ".", "extreme": "."}


def P(names, y=0, x0=0):
    return path_vertices(names, x0=x0, y=y)


def main():
    bank = Bank()
    section_21(bank)
    section_22(bank)
    section_23(bank)
    section_31(bank)
    section_32(bank)
    section_33(bank)
    if bank.errors:
        print(f"{len(bank.errors)} errors")
        for error in bank.errors:
            print("-", error)
        raise SystemExit(1)
    count = bank.write()
    print(f"wrote {count} question files")


def section_21(bank):
    section = "2.1"
    add_def(bank, "c2s1-acyclic", section, 9, "Definition 1.1", "Acyclic",
            "A graph with no cycle is acyclic.",
            "acyclic", ["cycle", "acyclic"],
            "No ____ means ____.", ["cycle", "acyclic"])
    add_def(bank, "c2s1-forest", section, 9, "Definition 1.1", "Forest",
            "A forest is an acyclic graph.",
            "acyclic", ["forest", "acyclic"],
            "____: an ____ graph.", ["forest", "acyclic"])
    add_def(bank, "c2s1-tree", section, 9, "Definition 1.1", "Tree",
            "A tree is a connected acyclic graph.",
            "connected", ["tree", "acyclic"],
            "____ means ____ and ____.", ["tree", "connected", "acyclic"])
    add_def(bank, "c2s1-leaf", section, 9, "Definition 1.1", "Leaf",
            "A leaf is a vertex of degree 1.",
            "degree", ["leaf", "degree"],
            "____: ____ equal to 1.", ["leaf", "degree"])
    add_def(bank, "c2s1-spanning", section, 9, "Definition 1.1", "Spanning subgraph",
            "A spanning subgraph of G is a subgraph with vertex set V(G).",
            "V(G)", ["spanning", "V(G)"],
            "____ subgraph: vertex set ____.", ["spanning", "V(G)"])
    add_def(bank, "c2s1-spantree", section, 9, "Definition 1.1", "Spanning tree",
            "A spanning tree is a spanning subgraph that is a tree.",
            "tree", ["spanning tree", "tree"],
            "____: a spanning subgraph that is a ____.", ["spanning tree", "tree"])
    add_def(bank, "c2s1-distance", section, 10, "Definition 7.1", "Distance",
            "If G has a u, v-path, the distance d(u, v) is the least length of such a path. If it has none, the distance is infinite.",
            "least", ["least", "infinite"],
            "Distance: the ____ length, else ____.", ["least", "infinite"])
    add_def(bank, "c2s1-eccentricity", section, 10, "Definition 7.1", "Eccentricity",
            "The eccentricity of a vertex is the greatest distance from that vertex to another vertex.",
            "greatest", ["eccentricity", "greatest"],
            "____: the ____ distance from a vertex.", ["eccentricity", "greatest"])
    add_def(bank, "c2s1-radius", section, 10, "Definition 7.1", "Radius",
            "The radius is the least eccentricity.",
            "least", ["radius", "least"],
            "____ equals the ____ eccentricity.", ["radius", "least"])
    add_def(bank, "c2s1-diameter", section, 10, "Definition 7.1", "Diameter",
            "The diameter is the greatest eccentricity.",
            "greatest", ["diameter", "greatest"],
            "____ equals the ____ eccentricity.", ["diameter", "greatest"])
    add_def(bank, "c2s1-centre", section, 10, "Definition 9.1", "Centre",
            "The centre of a graph is the subgraph induced by the vertices of minimum eccentricity. The centre is the whole graph exactly when the radius equals the diameter.",
            "minimum", ["centre", "minimum"],
            "____: vertices of ____ eccentricity.", ["centre", "minimum"])
    add_def(bank, "c2s1-wiener", section, 10, "Definition 10.1", "Wiener index",
            "The Wiener index D(G) is the sum of the distances d(u, v) over all unordered pairs of distinct vertices. Each pair is counted once.",
            "once", ["sum", "once"],
            "Wiener index: the ____ of the distances, each pair ____.", ["sum", "once"])

    add_formula(
        bank, stem="c2s1-size", section=section, lecture=9, source="Theorem 3.1", term="Tree size",
        statement="A tree on n vertices has n - 1 edges.",
        easy_blank="n - 1", medium_blanks=["tree", "n - 1"],
        hard_prompt="A ____ has ____ edges.", hard_blanks=["tree", "n - 1"],
        compute_statement="A tree on 6 vertices has 5 edges.",
        compute_easy="5", compute_medium=["6", "5"],
        compute_hard_prompt="____ vertices give ____ edges.", compute_hard_blanks=["6", "5"],
    )
    add_formula(
        bank, stem="c2s1-leaves", section=section, lecture=9, source="Lemma 2.1", term="Two leaves",
        statement="Every tree with at least two vertices has at least two leaves.",
        easy_blank="two", medium_blanks=["two", "leaves"],
        hard_prompt="At least ____ vertices: at least ____ ____.", hard_blanks=["two", "two", "leaves"],
        compute_statement="A tree on 7 vertices has at least 2 leaves.",
        compute_easy="2", compute_medium=["7", "2"],
        compute_hard_prompt="____ vertices: at least ____ leaves.", compute_hard_blanks=["7", "2"],
    )
    add_formula(
        bank, stem="c2s1-forest-size", section=section, lecture=9, source="Theorem 3.1", term="Forest size",
        statement="A forest on n vertices with k components has n - k edges.",
        easy_blank="n - k", medium_blanks=["forest", "n - k"],
        hard_prompt="A ____ has ____ edges.", hard_blanks=["forest", "n - k"],
        compute_statement="A forest on 8 vertices with 3 components has 5 edges.",
        compute_easy="5", compute_medium=["8", "3", "5"],
        compute_hard_prompt="____ vertices, ____ components: ____ edges.", compute_hard_blanks=["8", "3", "5"],
    )
    add_formula(
        bank, stem="c2s1-embed", section=section, lecture=9, source="Proposition 6.1", term="Tree embedding",
        statement="If T is a tree with k edges and G is a simple graph with minimum degree at least k, then T is a subgraph of G.",
        easy_blank="k", medium_blanks=["simple", "k"],
        hard_prompt="A ____ host of minimum degree at least ____ contains every such tree.", hard_blanks=["simple", "k"],
        compute_statement="A tree with 3 edges is a subgraph of every simple graph of minimum degree at least 3.",
        compute_easy="3", compute_medium=["3", "3"],
        compute_hard_prompt="____ edges embed at minimum degree ____.", compute_hard_blanks=["3", "3"],
        cited="Simplicity is required. The complete graph on k vertices shows that minimum degree k - 1 is not enough.",
    )
    add_formula(
        bank, stem="c2s1-star", section=section, lecture=10, source="Theorem 10.3", term="Star Wiener index",
        statement="Among trees on n vertices, the star alone minimizes the Wiener index, and that minimum is (n - 1)^2.",
        easy_blank="(n - 1)^2", medium_blanks=["star", "(n - 1)^2"],
        hard_prompt="The ____ alone minimizes it, at ____.", hard_blanks=["star", "(n - 1)^2"],
        compute_statement="The star on 5 vertices has Wiener index 16.",
        compute_easy="16", compute_medium=["5", "16"],
        compute_hard_prompt="Star on ____ vertices: Wiener index ____.", compute_hard_blanks=["5", "16"],
    )
    add_formula(
        bank, stem="c2s1-pathwiener", section=section, lecture=10, source="Theorem 10.3", term="Path Wiener index",
        statement="Among trees on n vertices, the path alone maximizes the Wiener index, and that maximum is (n + 1)n(n - 1)/6.",
        easy_blank="(n + 1)n(n - 1)/6", medium_blanks=["path", "(n + 1)n(n - 1)/6"],
        hard_prompt="The ____ alone maximizes it, at ____.", hard_blanks=["path", "(n + 1)n(n - 1)/6"],
        compute_statement="The path on 4 vertices has Wiener index 10.",
        compute_easy="10", compute_medium=["4", "10"],
        compute_hard_prompt="Path on ____ vertices: Wiener index ____.", compute_hard_blanks=["4", "10"],
    )
    add_formula(
        bank, stem="c2s1-complete", section=section, lecture=10, source="Corollary 10.6", term="Complete Wiener index",
        statement="A connected graph on n vertices has Wiener index at least n(n - 1)/2, the Wiener index of the complete graph, with equality exactly when the graph is complete.",
        easy_blank="n(n - 1)/2", medium_blanks=["n(n - 1)/2", "complete"],
        hard_prompt="At least ____, with equality exactly when the graph is ____.", hard_blanks=["n(n - 1)/2", "complete"],
        compute_statement="The complete graph on 5 vertices has Wiener index 10.",
        compute_easy="10", compute_medium=["5", "10"],
        compute_hard_prompt="Complete on ____ vertices: Wiener index ____.", compute_hard_blanks=["5", "10"],
    )
    add_formula(
        bank, stem="c2s1-complement", section=section, lecture=10, source="Theorem 8.1", term="Complement diameter",
        statement="If G is a simple graph and its diameter is at least 3, then the diameter of its complement is at most 3.",
        easy_blank="3", medium_blanks=["simple", "3"],
        hard_prompt="A ____ graph of diameter at least 3 has complement diameter at most ____.", hard_blanks=["simple", "3"],
        compute_statement="A simple graph of diameter at least 3 has complement diameter at most 3.",
        compute_easy="3", compute_medium=["3", "3"],
        compute_hard_prompt="Diameter at least ____ forces complement diameter at most ____.", compute_hard_blanks=["3", "3"],
    )
    add_formula(
        bank, stem="c2s1-radbound", section=section, lecture=10, source="Definition 7.1", term="Radius bound",
        statement="The radius is at most the diameter.",
        easy_blank="diameter", medium_blanks=["radius", "diameter"],
        hard_prompt="____ is at most the ____.", hard_blanks=["radius", "diameter"],
        compute_statement="The path on 6 vertices has radius 3 and diameter 5.",
        compute_easy="3", compute_medium=["3", "5"],
        compute_hard_prompt="Radius ____ and diameter ____.", compute_hard_blanks=["3", "5"],
    )

    concepts = [
        ("c2s1-endpoints", 9, "Lemma 2.1", "Path endpoints",
         "In an acyclic graph, the two endpoints of a maximal nontrivial path are leaves.",
         "leaves", ["acyclic", "leaves"], "Endpoints of a maximal path in an ____ graph are ____.", ["acyclic", "leaves"], None),
        ("c2s1-deleteleaf", 9, "Lemma 2.1", "Leaf deletion",
         "Deleting a leaf from an n-vertex tree produces a tree with n - 1 vertices.",
         "leaf", ["leaf", "n - 1"], "Delete a ____ and n - 1 vertices remain in a ____.", ["leaf", "tree"], None),
        ("c2s1-two-of-three", 9, "Theorem 3.1", "Two of three",
         "For an n-vertex graph, any two of the properties connected, acyclic, and n - 1 edges imply the third.",
         "third", ["connected", "third"], "Any two imply the ____ property, starting from ____.", ["third", "connected"], None),
        ("c2s1-loopless", 9, "Pitfall 3.2", "Loopless paths",
         "Unique paths between every pair characterize trees only among loopless graphs, because a loop is not a path.",
         "loopless", ["loopless", "loop"], "The unique-path characterization needs a ____ graph, since a ____ is not a path.", ["loopless", "loop"],
         "A tree with a loop added still joins distinct vertices by a unique path and is not a tree."),
        ("c2s1-cutedges", 9, "Corollary 4.1", "Tree edges",
         "Every edge of a tree is a cut-edge.",
         "cut-edge", ["edge", "cut-edge"], "A tree ____ is a ____.", ["edge", "cut-edge"],
         "This uses the section 1.1 fact that an edge is a cut-edge exactly when it lies on no cycle."),
        ("c2s1-onecycle", 9, "Corollary 4.1", "One new cycle",
         "Adding one edge to a tree creates exactly one cycle.",
         "one", ["edge", "one"], "One new ____ creates exactly ____ cycle.", ["edge", "one"], None),
        ("c2s1-exists", 9, "Corollary 4.1", "Existence",
         "Every connected graph has a spanning tree.",
         "spanning", ["connected", "spanning"], "A ____ ____ remains.", ["spanning", "tree"], None),
        ("c2s1-exchange", 9, "Proposition 5.5", "Spanning exchange",
         "If e lies in spanning tree T but not in spanning tree T', then some edge e' lies in T' but not in T, and both T - e + e' and T' + e - e' are spanning trees.",
         "spanning", ["T'", "spanning"], "Both exchanges of ____ are ____ trees.", ["T'", "spanning"], None),
        ("c2s1-current", 9, "Pitfall 3.4", "Current cycle",
         "An edge deleted while reducing a connected graph to a spanning tree must lie on a cycle of the current graph.",
         "current", ["spanning", "current"], "Delete a cycle edge of the ____ graph. The result stays a route to a ____ tree.", ["current", "spanning"],
         "Deleting an edge of a cycle of the original graph can disconnect the graph that remains."),
        ("c2s1-simple", 9, "Remark 6.2", "Embedding host",
         "Minimum degree k forces a copy of every tree with k edges only when the host is simple.",
         "simple", ["k", "simple"], "The host must be ____, and the degree bound is ____.", ["simple", "k"], None),
        ("c2s1-sharp", 9, "Remark 6.3", "Sharp degree",
         "The complete graph on k vertices has minimum degree k - 1 and contains no tree with k edges.",
         "k - 1", ["complete", "k - 1"], "____ on k vertices has minimum degree ____.", ["complete", "k - 1"], None),
        ("c2s1-hub", 10, "Theorem 8.1", "Complement hub",
         "If the diameter is at least 3, some nonadjacent pair has no common neighbor, and in the complement that pair keeps every distance at most 3.",
         "3", ["nonadjacent", "3"], "A ____ pair becomes a hub, and distances are at most ____.", ["nonadjacent", "3"], None),
        ("c2s1-attained", 10, "Remark 8.2", "Bound attained",
         "The complement-diameter bound of 3 is attained by the path on 4 vertices.",
         "4", ["3", "4"], "Bound ____ is attained by the path on ____ vertices.", ["3", "4"], None),
        ("c2s1-jordan", 10, "Theorem 9.2", "Jordan centre",
         "The centre of a tree is one vertex or one edge.",
         "edge", ["centre", "edge"], "A tree ____ is one vertex or one ____.", ["centre", "edge"], None),
        ("c2s1-drop", 10, "Theorem 9.2", "Eccentricity drop",
         "Deleting all leaves of a tree on at least three vertices drops the eccentricity of every remaining vertex by 1.",
         "1", ["leaves", "1"], "Delete the ____ and every remaining eccentricity falls by ____.", ["leaves", "1"], None),
        ("c2s1-leafecc", 10, "Theorem 9.2", "Leaf eccentricity",
         "In a tree with at least three vertices, a leaf has greater eccentricity than its neighbor.",
         "greater", ["leaf", "greater"], "A ____ has ____ eccentricity than its neighbor.", ["leaf", "greater"], None),
        ("c2s1-starunique", 10, "Theorem 10.3", "Unique star",
         "The star is the only tree on n vertices whose Wiener index equals (n - 1)^2.",
         "star", ["star", "(n - 1)^2"], "Only the ____ attains ____.", ["star", "(n - 1)^2"], None),
        ("c2s1-pathunique", 10, "Theorem 10.3", "Unique path",
         "The path is the only tree on n vertices that maximizes the Wiener index.",
         "path", ["path", "maximizes"], "Only the ____ ____ the Wiener index.", ["path", "maximizes"], None),
        ("c2s1-shorter", 10, "Lemma 10.5", "Distances under edges",
         "If H is a spanning subgraph of G, then every distance in G is at most the corresponding distance in H.",
         "H", ["spanning", "H"], "Distances in G are at most distances in a ____ subgraph ____.", ["spanning", "H"], None),
        ("c2s1-equality", 10, "Corollary 10.6", "Complete equality",
         "A connected graph has Wiener index n(n - 1)/2 exactly when it is complete.",
         "complete", ["n(n - 1)/2", "complete"], "Index ____ holds exactly for a ____ graph.", ["n(n - 1)/2", "complete"], None),
        ("c2s1-bipartite", 9, "Example 1.2", "Trees are bipartite",
         "Every tree is bipartite, because a tree has no odd cycle.",
         "bipartite", ["bipartite", "odd"], "A tree is ____ because it has no ____ cycle.", ["bipartite", "odd"],
         "Bipartite means no odd cycle, which is König's theorem from section 1.1."),
        ("c2s1-pathchar", 9, "Example 1.2", "Path trees",
         "A tree is a path if and only if its maximum degree is at most 2.",
         "2", ["path", "2"], "A tree is a ____ exactly when the maximum degree is at most ____.", ["path", "2"],
         "West's printed bound of maximum degree equal to 2 fails for the one-vertex and two-vertex paths."),
        ("c2s1-components", 9, "Example 1.2", "Forest components",
         "Every component of a forest is a tree.",
         "tree", ["component", "tree"], "Forest ____ means a ____.", ["component", "tree"], None),
        ("c2s1-erdos", 9, "Remark 6.4", "Erdos-Sos conjecture",
         "The Erdos-Sos conjecture asserts that more than n(k - 1)/2 edges force every tree with k edges, and these notes leave that conjecture open.",
         "conjecture", ["conjecture", "open"], "It is a ____, and these notes leave it ____.", ["conjecture", "open"],
         "Erdős–Sós conjecture. Open in these notes. The notes also flag an unchecked attribution involving Ajtai, Komlós, and Szemerédi."),
    ]
    for row in concepts:
        add_concept(bank, row[0], section, row[1], row[2], row[3], row[4], row[5], row[6], row[7], row[8], cited=row[9])

    # Identification
    def add_path_theme(stem, term, source, orders, correct_fn, reason, lecture=9, marked_fn=None):
        levels = {}
        labels = {
            "easy": f"Identify a {term.lower()}.",
            "medium": f"Find a {term.lower()}.",
            "hard": f"{term}.",
            "extreme": ".",
        }
        for difficulty, count in orders.items():
            names = [chr(ord("a") + i) for i in range(count)]
            spec = {
                "prompt": labels[difficulty],
                "target": "vertex",
                "vertices": P(names),
                "edges": path_edges(names),
                "expect": correct_fn(names),
                "reason": reason,
            }
            if marked_fn:
                spec["marked"] = marked_fn(names)
                spec["target"] = "vertex"
            levels[difficulty] = spec
        bank.add_ident(stem=stem, section=section, lecture=lecture, source=source, term=term, levels=levels)

    add_path_theme(
        "c2s1-leaf", "Leaf", "Definition 1.1",
        {"easy": 3, "medium": 5, "hard": 7, "extreme": 9},
        lambda names: {names[0], names[-1]},
        "The ends of a path are the only degree-1 vertices.",
    )
    add_path_theme(
        "c2s1-centre", "Centre", "Theorem 9.2",
        {"easy": 3, "medium": 5, "hard": 7, "extreme": 9},
        lambda names: {names[len(names) // 2]},
        "The centre of a path is its middle vertex.",
        lecture=10,
    )

    # peripheral on triangle plus a tail
    periph = {}
    periph_expect = {1: ["a", "b", "d"], 2: ["a", "b", "e"], 5: ["a", "b", "h"], 8: ["a", "b", "k"]}
    periph_prompt = {"easy": "Identify a peripheral vertex.", "medium": "Find a peripheral vertex.", "hard": "Peripheral vertex.", "extreme": "."}
    for difficulty, k in (("easy", 1), ("medium", 2), ("hard", 5), ("extreme", 8)):
        rest = [chr(ord("d") + i) for i in range(k)]
        names = ["a", "b", "c"] + rest
        periph[difficulty] = {
            "prompt": periph_prompt[difficulty],
            "target": "vertex",
            "vertices": P(names),
            "edges": cycle_edges(["a", "b", "c"]) + path_edges(["c"] + rest),
            "expect": periph_expect[k],
            "reason": "Peripheral vertices realize the diameter. On a triangle with a tail they are the two triangle vertices off the tail and the far end of the tail.",
        }
    bank.add_ident(stem="c2s1-periph", section=section, lecture=10, source="Definition 7.1", term="Peripheral vertex", levels=periph)

    # non-bridges: triangle plus a longer tail
    non = {}
    non_prompt = {"easy": "Identify an edge that lies on a cycle.", "medium": "Find a cycle edge.", "hard": "Non-bridge edge.", "extreme": "."}
    for difficulty, k in (("easy", 1), ("medium", 2), ("hard", 4), ("extreme", 7)):
        rest = [chr(ord("d") + i) for i in range(k)]
        names = ["a", "b", "c"] + rest
        non[difficulty] = {
            "prompt": non_prompt[difficulty],
            "target": "edge",
            "vertices": P(names),
            "edges": cycle_edges(["a", "b", "c"]) + path_edges(["c"] + rest),
            "expect": ["a-b", "a-c", "b-c"],
            "reason": "The three triangle edges lie on a cycle. Every edge of the tail is a bridge.",
        }
    bank.add_ident(stem="c2s1-cycleedge", section=section, lecture=9, source="Corollary 4.1", term="Non-bridge edge", levels=non)

    # cut-edges: pendant, then clique barbells
    cut_levels = {}
    cut_prompt = {"easy": "Identify a cut-edge.", "medium": "Find a cut-edge.", "hard": "Cut-edge.", "extreme": "."}
    # easy triangle + pendant
    cut_levels["easy"] = {
        "prompt": cut_prompt["easy"], "target": "edge",
        "vertices": P(["a", "b", "c", "d"]),
        "edges": cycle_edges(["a", "b", "c"]) + path_edges(["c", "d"]),
        "expect": ["c-d"],
        "reason": "The pendant edge is the only bridge.",
    }
    for difficulty, size, shift in (("medium", 3, 0), ("hard", 4, 0), ("extreme", 5, 0)):
        left = [f"L{i}" for i in range(size)]
        right = [f"R{i}" for i in range(size)]
        verts = circle(left, 0, 0, 110) + circle(right, 520, 0, 110)
        edges = clique_edges(left) + clique_edges(right) + [edge(left[0], right[0], eid="bridge")]
        cut_levels[difficulty] = {
            "prompt": cut_prompt[difficulty], "target": "edge",
            "vertices": verts, "edges": edges, "expect": ["bridge"],
            "reason": f"Two copies of K{size} are joined by one bridge. Every clique edge lies on a cycle.",
        }
    bank.add_ident(stem="c2s1-bridge", section=section, lecture=9, source="Corollary 4.1", term="Cut-edge", levels=cut_levels)

    # cut vertices: path, then welded cliques
    cv = {}
    cv["easy"] = {
        "prompt": "Identify a cut-vertex.", "target": "vertex",
        "vertices": P(["a", "b", "c", "d", "e"]),
        "edges": path_edges(["a", "b", "c", "d", "e"]),
        "expect": ["b", "c", "d"],
        "reason": "On the path of five vertices the three internal vertices are cut-vertices and the leaves are not.",
    }
    for difficulty, size in (("medium", 3), ("hard", 4), ("extreme", 5)):
        left = [chr(ord("a") + i) for i in range(size - 1)]
        right = [chr(ord("a") + size - 1 + i) for i in range(size - 1)]
        verts = [V("s", 0, 0)]
        verts += [V(name, -220, (i - (size // 2)) * 90) for i, name in enumerate(left)]
        verts += [V(name, 220, (i - (size // 2)) * 90) for i, name in enumerate(right)]
        edges = clique_edges(left + ["s"]) + clique_edges(right + ["s"])
        cv[difficulty] = {
            "prompt": "Cut-vertex." if difficulty == "hard" else ("Find a cut-vertex." if difficulty == "medium" else "."),
            "target": "vertex", "vertices": verts, "edges": edges, "expect": ["s"],
            "reason": "Two cliques share only s. Deleting s separates them, and deleting any other vertex does not.",
        }
    bank.add_ident(stem="c2s1-cutvertex", section=section, lecture=9, source="Theorem 3.1", term="Cut-vertex", levels=cv)

    # part containing the marked centre of a star
    part = {}
    part_prompt = {"easy": "Identify the part containing the marked vertex.", "medium": "Find that part.", "hard": "Partite set.", "extreme": "."}
    for difficulty, k in (("easy", 3), ("medium", 5), ("hard", 7), ("extreme", 9)):
        names = ["o"] + [chr(ord("a") + i) for i in range(k)]
        verts = [V("o", 0, 0)] + [V(names[i + 1], (i - k // 2) * 80, 140) for i in range(k)]
        edges = [edge("o", names[i + 1]) for i in range(k)]
        part[difficulty] = {
            "prompt": part_prompt[difficulty], "target": "vertex",
            "vertices": verts, "edges": edges, "marked": ["o"], "expect": ["o"],
            "reason": "A star is bipartite. The marked centre is a part by itself.",
        }
    bank.add_ident(stem="c2s1-part", section=section, lecture=9, source="Example 1.2", term="Partite set", levels=part)


def section_22(bank):
    section = "2.2"
    add_def(bank, "c2s2-prufer", section, 11, "Definition 1.1", "Prufer code",
            "The Prufer code of a tree on n at least 2 labeled vertices is the list of n - 2 neighbors recorded by repeatedly deleting the least remaining leaf.",
            "n - 2", ["Prufer", "n - 2"],
            "____ code: delete the least leaf and record ____ neighbors.", ["Prufer", "n - 2"])
    add_def(bank, "c2s2-record", section, 11, "Definition 1.1", "Recorded neighbor",
            "The code records the neighbor of the deleted leaf, not the leaf itself.",
            "neighbor", ["neighbor", "leaf"],
            "Record the ____, not the ____.", ["neighbor", "leaf"])
    add_def(bank, "c2s2-missing", section, 11, "Lemma 1.4", "Code leaves",
            "The leaves are exactly the vertices that do not appear in the Prufer code.",
            "leaves", ["leaves", "Prufer"],
            "____ do not appear in the ____ code.", ["leaves", "Prufer"])
    add_def(bank, "c2s2-contract", section, 11, "Definition 3.2", "Contraction",
            "Contracting an edge that joins two distinct vertices deletes that edge and replaces its ends by one new vertex. An edge parallel to the contracted edge becomes a loop.",
            "loop", ["distinct", "loop"],
            "Ends must be ____. A parallel edge becomes a ____.", ["distinct", "loop"])
    add_def(bank, "c2s2-laplacian", section, 11, "Definition 4.3", "Laplacian",
            "The Laplacian of a loopless graph has vertex degrees on the diagonal, and the off-diagonal entry of two vertices is minus the number of edges between them.",
            "degrees", ["loopless", "degrees"],
            "A ____ graph: diagonal ____, off-diagonal minus the edge count.", ["loopless", "degrees"])
    add_def(bank, "c2s2-graceful", section, 11, "Definition 5.4", "Graceful labeling",
            "A graceful labeling of a graph with m edges gives the vertices distinct integers from 0 through m so that the absolute edge differences are exactly the integers from 1 through m.",
            "m edges", ["m edges", "distinct"],
            "Labels are ____ integers, using each difference once up to the ____.", ["distinct", "m edges"])
    cited_mtt = "The Matrix Tree Theorem is proved in these notes. West lists the section as optional."
    add_def(bank, "c2s2-cofactor", section, 11, "Theorem 4.6", "Cofactor",
            "Every cofactor of the Laplacian of a loopless graph equals the number of spanning trees. A loop must be removed before the Laplacian is built.",
            "loopless", ["loopless", "loop"],
            "Drop each ____ before counting. The graph was ____.", ["loop", "loopless"],
            cited=cited_mtt)

    add_formula(
        bank, stem="c2s2-cayley", section=section, lecture=11, source="Theorem 2.1", term="Cayley count",
        statement="For n at least 2, a fixed set of n vertices is the vertex set of exactly n^(n - 2) trees.",
        easy_blank="n^(n - 2)", medium_blanks=["n", "n^(n - 2)"],
        hard_prompt="____ vertices label exactly ____ trees.", hard_blanks=["n", "n^(n - 2)"],
        compute_statement="There are exactly 16 trees on a fixed set of 4 vertices.",
        compute_easy="16", compute_medium=["16", "4"],
        compute_hard_prompt="____ vertices: ____ trees.", compute_hard_blanks=["4", "16"],
    )
    add_formula(
        bank, stem="c2s2-length", section=section, lecture=11, source="Definition 1.1", term="Code length",
        statement="The Prufer code of a tree on n at least 2 vertices has length n - 2.",
        easy_blank="n - 2", medium_blanks=["Prufer", "n - 2"],
        hard_prompt="A ____ code has length ____.", hard_blanks=["Prufer", "n - 2"],
        compute_statement="The Prufer code of a tree on 6 vertices has length 4.",
        compute_easy="4", compute_medium=["6", "4"],
        compute_hard_prompt="____ vertices: code length ____.", compute_hard_blanks=["6", "4"],
    )
    add_formula(
        bank, stem="c2s2-appear", section=section, lecture=11, source="Lemma 1.4", term="Code degree",
        statement="In the Prufer code, each vertex x appears exactly one time fewer than its degree.",
        easy_blank="degree", medium_blanks=["one", "degree"],
        hard_prompt="Appearances are ____ less than the ____.", hard_blanks=["one", "degree"],
        compute_statement="A vertex of degree 4 appears 3 times in the Prufer code.",
        compute_easy="3", compute_medium=["4", "3"],
        compute_hard_prompt="Degree ____ appears ____ times.", compute_hard_blanks=["4", "3"],
    )
    add_formula(
        bank, stem="c2s2-degrees", section=section, lecture=11, source="Corollary 2.4", term="Degree count",
        statement="If positive integers d1 through dn add to 2n - 2, the number of trees on vertices 1 through n with those degrees is (n - 2)! divided by the product of all (di - 1)!.",
        easy_blank="(n - 2)!", medium_blanks=["2n - 2", "(n - 2)!"],
        hard_prompt="Degrees add to ____, and the count uses ____.", hard_blanks=["2n - 2", "(n - 2)!"],
        compute_statement="The degrees 3, 1, 1, 1 are realized by exactly 1 tree on vertices 1 through 4.",
        compute_easy="1", compute_medium=["3, 1, 1, 1", "1"],
        compute_hard_prompt="Degrees ____: ____ tree.", compute_hard_blanks=["3, 1, 1, 1", "1"],
    )
    add_formula(
        bank, stem="c2s2-rosa", section=section, lecture=11, source="Theorem 5.7", term="Rosa count",
        statement="If a tree with m edges has a graceful labeling, then the complete graph on 2m + 1 vertices decomposes into 2m + 1 copies of that tree.",
        easy_blank="2m + 1", medium_blanks=["graceful", "2m + 1"],
        hard_prompt="A ____ tree yields ____ copies.", hard_blanks=["graceful", "2m + 1"],
        compute_statement="A graceful tree with 3 edges decomposes the complete graph on 7 vertices into 7 copies.",
        compute_easy="7", compute_medium=["3", "7"],
        compute_hard_prompt="____ edges: ____ copies.", compute_hard_blanks=["3", "7"],
    )
    add_formula(
        bank, stem="c2s2-loopcount", section=section, lecture=11, source="Proposition 3.4", term="Loop count",
        statement="A single vertex with one loop has one spanning tree. Deleting the loop and contracting the loop would each contribute that same vertex, so those two counts add to 2.",
        easy_blank="one", medium_blanks=["one", "2"],
        hard_prompt="The looped vertex has ____ spanning tree, while the two operations add to ____.", hard_blanks=["one", "2"],
        compute_statement="One vertex with one loop has 1 spanning tree, not 2.",
        compute_easy="1", compute_medium=["1", "2"],
        compute_hard_prompt="True count ____, and the failed sum is ____.", compute_hard_blanks=["1", "2"],
        cited="Deletion-contraction is stated for an edge that is not a loop.",
    )
    add_formula(
        bank, stem="c2s2-cofactor3", section=section, lecture=11, source="Theorem 4.6", term="Spoiled cofactor",
        statement="One edge with a loop at one end has one spanning tree, but if the loop is left in the degree then a cofactor becomes 3.",
        easy_blank="3", medium_blanks=["one", "3"],
        hard_prompt="There is ____ spanning tree, but the spoiled cofactor is ____.", hard_blanks=["one", "3"],
        compute_statement="With the loop left in the degree, the cofactor is 3 rather than 1.",
        compute_easy="3", compute_medium=["3", "1"],
        compute_hard_prompt="Spoiled cofactor ____, true count ____.", compute_hard_blanks=["3", "1"],
        cited=cited_mtt,
    )

    concepts = [
        ("c2s2-least", 11, "Theorem 2.1", "Least missing vertex",
         "In the inductive step for Cayley's formula, the least vertex missing from the code is a leaf, and it is joined to the first code entry.",
         "leaf", ["least", "leaf"], "The ____ missing vertex is a ____.", ["least", "leaf"], None),
        ("c2s2-empty", 11, "Theorem 2.1", "Empty code",
         "On two vertices the only tree is a single edge, and the only Prufer code is the empty list.",
         "empty", ["edge", "empty"], "Two vertices: one ____, and the code is ____.", ["edge", "empty"], None),
        ("c2s2-one", 11, "Theorem 2.1", "One vertex",
         "For one vertex there is one tree, and Cayley's count is taken to be 1.",
         "1", ["one", "1"], "____ vertex gives ____ tree.", ["one", "1"], None),
        ("c2s2-split", 11, "Proposition 3.4", "Deletion-contraction",
         "If e is an edge and not a loop, the number of spanning trees is the number after deleting e plus the number after contracting e.",
         "loop", ["deleting", "contracting"], "The recurrence adds the graph after ____ e to the graph after ____ e.", ["deleting", "contracting"], None),
        ("c2s2-rows", 11, "Lemma 4.4", "Row sums",
         "Every row of the Laplacian sums to 0, and a loop left in a degree spoils those row sums.",
         "0", ["0", "loop"], "Each row sums to ____ unless a ____ is counted in a degree.", ["0", "loop"], cited_mtt),
        ("c2s2-equal", 11, "Theorem 4.6", "Equal cofactors",
         "A matrix whose rows and columns all sum to 0 has equal cofactors, so every Laplacian cofactor equals the spanning-tree count.",
         "equal", ["0", "equal"], "Row and column sums ____ make the cofactors ____.", ["0", "equal"], cited_mtt),
        ("c2s2-rotate", 11, "Theorem 5.7", "Rosa rotation",
         "Rosa's proof places the complete graph on the cyclic group of order 2m + 1 and rotates the graceful tree through every group element.",
         "2m + 1", ["2m + 1", "graceful"], "Rotate a ____ tree through a group of order ____.", ["graceful", "2m + 1"], None),
        ("c2s2-oddorder", 11, "Theorem 5.7", "Odd order",
         "The rotates of one difference are pairwise distinct because 2m + 1 is odd.",
         "odd", ["distinct", "odd"], "The copies stay ____ because the group order is ____.", ["distinct", "odd"], None),
        ("c2s2-ringel", 11, "Conjecture 5.2", "Ringel conjecture",
         "Ringel's conjecture says that every tree with m edges decomposes the complete graph on 2m + 1 vertices. These notes state it as a conjecture. Rosa's theorem proves it when the tree is graceful.",
         "conjecture", ["conjecture", "graceful"], "Ringel is a ____. Rosa proves the graceful ____ case.", ["conjecture", "graceful"],
         "Ringel's conjecture, 1964. Not proved in these notes."),
        ("c2s2-gracecon", 11, "Conjecture 5.5", "Graceful Tree Conjecture",
         "The Graceful Tree Conjecture says that every tree has a graceful labeling. These notes state it as a conjecture.",
         "conjecture", ["every", "conjecture"], "It claims ____ tree is graceful, and it is a ____.", ["every", "conjecture"],
         "Graceful Tree Conjecture of Kotzig and Ringel. Not proved in these notes."),
        ("c2s2-treegrace", 11, "Definition 5.4", "Tree labels",
         "A tree has one more vertex than edges, so a graceful labeling of a tree uses each of 0 through m once.",
         "once", ["tree", "once"], "On a ____ the labels 0 through m are used ____.", ["tree", "once"], None),
        ("c2s2-restore", 11, "Proposition 3.4", "Restore the edge",
         "A spanning tree that contains e contracts to a spanning tree of the contracted graph, and every spanning tree there comes back by restoring e.",
         "restoring", ["contains", "restoring"], "Trees that ____ e return by ____ e.", ["contains", "restoring"], None),
    ]
    for row in concepts:
        cited = row[9] if len(row) > 9 else None
        add_concept(bank, row[0], section, row[1], row[2], row[3], row[4], row[5], row[6], row[7], row[8], cited=cited)

    # Prufer leaves: paths of even order not used as the leaf paths of 2.1, then spiders would overlap.
    # Use paths P4, P6, P8, P10. Section 2.1 used odd orders.
    levels = {}
    labels = {"easy": "Identify a vertex absent from the Prufer code.", "medium": "Find a code leaf.", "hard": "Prufer leaf.", "extreme": "."}
    for difficulty, count in (("easy", 4), ("medium", 6), ("hard", 8), ("extreme", 10)):
        names = [chr(ord("a") + i) for i in range(count)]
        levels[difficulty] = {
            "prompt": labels[difficulty], "target": "vertex",
            "vertices": P(names), "edges": path_edges(names),
            "expect": [names[0], names[-1]],
            "reason": "The leaves are the vertices that do not appear in the Prufer code. On a path they are the two ends.",
        }
    bank.add_ident(stem="c2s2-prufer", section=section, lecture=11, source="Lemma 1.4", term="Prufer leaf", levels=levels)

    # maximum degree: star, then a unique branch vertex among more vertices
    maxd = {}
    maxd["easy"] = _star_spec(3, "Identify a vertex of maximum degree.", ["o"])
    maxd["medium"] = {
        "prompt": "Find a maximum-degree vertex.", "target": "vertex",
        "vertices": P(["a", "b", "c", "d", "e"]) + [V("f", 80, -120)],
        "edges": path_edges(["a", "b", "c", "d", "e"]) + [edge("b", "f")],
        "expect": ["b"],
        "reason": "Vertex b has degree 3. Every other vertex has degree 1 or 2.",
    }
    maxd["hard"] = {
        "prompt": "Maximum degree.", "target": "vertex",
        "vertices": P(["a", "b", "c", "d", "e", "f"]) + [V("g", 80, -120), V("h", 160, -120)],
        "edges": path_edges(list("abcdef")) + [edge("b", "g"), edge("b", "h")],
        "expect": ["b"],
        "reason": "Vertex b has degree 4, and no other vertex does.",
    }
    maxd["extreme"] = {
        "prompt": ".", "target": "vertex",
        "vertices": P(["a", "b", "c", "d", "e", "f", "g"]) + [V("h", 80, -120), V("i", 160, -120), V("j", 240, -120)],
        "edges": path_edges(list("abcdefg")) + [edge("b", "h"), edge("b", "i"), edge("b", "j")],
        "expect": ["b"],
        "reason": "Vertex b has degree 5. The path vertices and the three extra leaves have smaller degree.",
    }
    bank.add_ident(stem="c2s2-maxdeg", section=section, lecture=11, source="Lemma 1.4", term="Maximum degree", levels=maxd)

    loops = {}
    loop_prompt = {"easy": "Identify a loop.", "medium": "Find the loop.", "hard": "Loop.", "extreme": "."}
    for difficulty, count in (("easy", 2), ("medium", 4), ("hard", 6), ("extreme", 8)):
        names = [chr(ord("a") + i) for i in range(count)]
        loops[difficulty] = {
            "prompt": loop_prompt[difficulty], "target": "edge",
            "vertices": P(names),
            "edges": path_edges(names) + [{"id": "loop-a", "u": "a", "v": "a"}],
            "expect": ["loop-a"],
            "reason": "A loop must be removed before the Laplacian is built. The path edges are ordinary.",
        }
    bank.add_ident(stem="c2s2-loop", section=section, lecture=11, source="Theorem 4.6", term="Loop", levels=loops)

    grace = {}
    grace_prompt = {"easy": "Identify the edge of largest label difference.", "medium": "Find the longest difference.", "hard": "Longest difference.", "extreme": "."}
    for difficulty, last in (("easy", 3), ("medium", 4), ("hard", 6), ("extreme", 8)):
        verts = [V("0", 0, 0)] + [V(str(i), i * 80, 180) for i in range(1, last + 1)]
        edges = [edge("0", str(i), eid=f"0-{i}") for i in range(1, last + 1)]
        grace[difficulty] = {
            "prompt": grace_prompt[difficulty], "target": "edge",
            "vertices": verts, "edges": edges, "expect": [f"0-{last}"],
            "reason": "The centre is labeled 0 and the leaves are labeled 1 through the last integer. The unique largest absolute difference is the edge to that last label.",
        }
    bank.add_ident(stem="c2s2-grace", section=section, lecture=11, source="Definition 5.4", term="Longest difference", levels=grace)

    bridges = {}
    bridge_prompt = {"easy": "Identify an edge in every spanning tree.", "medium": "Find an edge in every spanning tree.", "hard": "Bridge of a tree.", "extreme": "."}
    for difficulty, cycle_n in (("easy", 5), ("medium", 7), ("hard", 9)):
        names = [f"c{i}" for i in range(cycle_n)]
        verts = circle(names, 0, 0, 140) + [V("p", 360, 0)]
        edges = cycle_edges(names) + [edge(names[0], "p", eid="pendant")]
        bridges[difficulty] = {
            "prompt": bridge_prompt[difficulty], "target": "edge",
            "vertices": verts, "edges": edges, "expect": ["pendant"],
            "reason": "A pendant edge lies in every spanning tree. Every cycle edge is avoided by some spanning tree.",
        }
    left = [f"L{i}" for i in range(6)]
    right = [f"R{i}" for i in range(6)]
    bridges["extreme"] = {
        "prompt": ".", "target": "edge",
        "vertices": circle(left, 0, 0, 130) + circle(right, 560, 0, 130),
        "edges": clique_edges(left) + clique_edges(right) + [edge(left[0], right[0], eid="bridge")],
        "expect": ["bridge"],
        "reason": "The bridge is the only edge that lies in every spanning tree of the two cliques.",
    }
    bank.add_ident(stem="c2s2-span", section=section, lecture=11, source="Proposition 3.4", term="Bridge of a tree", levels=bridges)


def _star_spec(k, prompt, expect):
    names = ["o"] + [chr(ord("a") + i) for i in range(k)]
    return {
        "prompt": prompt, "target": "vertex",
        "vertices": [V("o", 0, 0)] + [V(names[i + 1], (i - k // 2) * 80, 150) for i in range(k)],
        "edges": [edge("o", names[i + 1]) for i in range(k)],
        "expect": expect,
        "reason": "The centre has degree greater than every leaf.",
    }


def section_23(bank):
    section = "2.3"
    add_def(bank, "c2s3-mst", section, 13, "Definition 1.1", "Minimum spanning tree",
            "A minimum spanning tree of a connected weighted graph is a spanning tree whose total weight is least.",
            "least", ["spanning", "least"],
            "A ____ tree of ____ total weight.", ["spanning", "least"])
    add_def(bank, "c2s3-kruskal", section, 13, "Definition 1.1", "Kruskal",
            "Kruskal's algorithm sorts edges into nondecreasing order of weight and accepts the next edge exactly when its endpoints lie in different components.",
            "different", ["nondecreasing", "different"],
            "Sort ____ by weight, and accept an edge of ____ components.", ["nondecreasing", "different"])
    add_def(bank, "c2s3-weight", section, 13, "Definition 2.1", "Weighted distance",
            "From the shortest-path section on, every weight is nonnegative. The distance is the least length of a path, or infinite if none exists, and the distance from a vertex to itself is 0.",
            "nonnegative", ["nonnegative", "0"],
            "Weights are ____, and d(u, u) = ____.", ["nonnegative", "0"])
    add_def(bank, "c2s3-dijkstra", section, 13, "Definition 2.1", "Dijkstra",
            "Dijkstra's algorithm, on a graph or digraph with nonnegative weights, grows a set S by repeatedly adding an outside vertex of smallest tentative distance.",
            "nonnegative", ["nonnegative", "smallest"],
            "Weights are ____. Add an outside vertex of ____ tentative distance.", ["nonnegative", "smallest"])
    add_def(bank, "c2s3-bfs", section, 13, "Definition 2.1", "Breadth-first search",
            "Breadth-first search on an unweighted graph starts with a queue holding only the source and records each newly seen neighbor at distance one more than the vertex being scanned.",
            "queue", ["queue", "one"],
            "A ____ gives the next vertex, and a new neighbor is ____ farther.", ["queue", "one"])
    add_def(bank, "c2s3-postman", section, 13, "Definition 3.1", "Postman tour",
            "A postman tour is a closed walk that traverses every edge at least once. The Chinese Postman Problem asks for a shortest postman tour.",
            "closed", ["closed", "once"],
            "A ____ walk through every edge at least ____.", ["closed", "once"])
    add_def(bank, "c2s3-direct", section, 13, "Definition 2.1", "S-direct path",
            "An S-direct path meets S in every vertex except its end.",
            "end", ["S", "end"],
            "An ____-direct path meets S except at its ____.", ["S", "end"])

    add_formula(
        bank, stem="c2s3-kruskal-size", section=section, lecture=13, source="Theorem 1.4", term="Kruskal size",
        statement="Kruskal's algorithm returns a spanning tree, so on n vertices the tree it returns has n - 1 edges.",
        easy_blank="n - 1", medium_blanks=["spanning", "n - 1"],
        hard_prompt="The output is a ____ tree with ____ edges.", hard_blanks=["spanning", "n - 1"],
        compute_statement="On 6 vertices, Kruskal's algorithm returns a tree with 5 edges.",
        compute_easy="5", compute_medium=["6", "5"],
        compute_hard_prompt="____ vertices: ____ edges.", compute_hard_blanks=["6", "5"],
    )
    add_formula(
        bank, stem="c2s3-negative", section=section, lecture=13, source="Pitfall 2.5", term="Negative weight",
        statement="On the triangle with weights w(ua) = 2, w(ub) = 3, and w(ab) = -2, Dijkstra's algorithm sets t(a) = 2, but the path u, b, a has length 1.",
        easy_blank="1", medium_blanks=["2", "1"],
        hard_prompt="The algorithm keeps ____, while the true distance is ____.", hard_blanks=["2", "1"],
        compute_statement="With those negative weights, the true distance from u to a is 1.",
        compute_easy="1", compute_medium=["distance", "1"],
        compute_hard_prompt="Distance from ____ to a equals ____.", compute_hard_blanks=["u", "1"],
        cited="Nonnegative weights are required. The equality t(z) = d(u, z) can fail when a weight is negative.",
    )
    add_formula(
        bank, stem="c2s3-twoodd", section=section, lecture=13, source="Theorem 3.4", term="Two odd vertices",
        statement="If a connected graph has exactly two odd vertices, a shortest postman tour has length w(G) plus the distance between those vertices.",
        easy_blank="distance", medium_blanks=["two", "distance"],
        hard_prompt="Exactly ____ odd vertices: add their ____.", hard_blanks=["two", "distance"],
        compute_statement="Total weight 10 and two odd vertices at distance 4 give a shortest postman tour of length 14.",
        compute_easy="14", compute_medium=["10", "4", "14"],
        compute_hard_prompt="Weight ____ plus distance ____ equals ____.", compute_hard_blanks=["10", "4", "14"],
    )
    add_formula(
        bank, stem="c2s3-euler", section=section, lecture=13, source="Theorem 3.4", term="Eulerian tour",
        statement="If there is no odd vertex, the graph is Eulerian and a shortest postman tour has length w(G).",
        easy_blank="w(G)", medium_blanks=["Eulerian", "w(G)"],
        hard_prompt="No odd vertex: the graph is ____ and the length is ____.", hard_blanks=["Eulerian", "w(G)"],
        compute_statement="An Eulerian connected graph of total weight 10 has shortest postman tour 10.",
        compute_easy="10", compute_medium=["10", "10"],
        compute_hard_prompt="Weight ____ gives tour length ____.", compute_hard_blanks=["10", "10"],
        cited="Even degrees yield an Eulerian circuit only when the graph is connected.",
    )
    add_formula(
        bank, stem="c2s3-ecc", section=section, lecture=13, source="Theorem 2.10", term="Search eccentricity",
        statement="In a connected graph, the largest finite breadth-first distance from u is the eccentricity of u.",
        easy_blank="eccentricity", medium_blanks=["finite", "eccentricity"],
        hard_prompt="The largest ____ breadth-first value is the ____ of u.", hard_blanks=["finite", "eccentricity"],
        compute_statement="On the path of 5 vertices, breadth-first search from an endpoint records eccentricity 4.",
        compute_easy="4", compute_medium=["5", "4"],
        compute_hard_prompt="Path on ____ vertices: endpoint eccentricity ____.", compute_hard_blanks=["5", "4"],
    )

    concepts = [
        ("c2s3-forest", 13, "Theorem 1.4", "Kruskal forest",
         "Each graph built by Kruskal's algorithm is a forest, because an accepted edge joins two different components and closes no cycle.",
         "forest", ["forest", "cycle"], "The partial graph is a ____ and the new edge closes no ____.", ["forest", "cycle"], None),
        ("c2s3-ties", 13, "Remark 1.6", "Tie breaking",
         "Breaking weight ties differently may return a different tree, and that tree is also a minimum spanning tree.",
         "minimum", ["differently", "minimum"], "Another tie order can return a ____ tree that is still ____.", ["different", "minimum"], None),
        ("c2s3-exchange", 13, "Theorem 1.4", "Kruskal exchange",
         "If the next accepted edge is missing from a minimum spanning tree, some other edge on the new cycle can replace it without raising the weight.",
         "cycle", ["minimum", "cycle"], "Start from a ____ spanning tree and trade along the new ____.", ["minimum", "cycle"], None),
        ("c2s3-subpath", 13, "Lemma 2.2", "Shortest subpath",
         "If P is a shortest u, z-path and v lies on P, then the u, v-portion of P is a shortest u, v-path.",
         "shortest", ["shortest", "v"], "A ____ u, z-path restricts to a shortest path as far as ____.", ["shortest", "v"], None),
        ("c2s3-nonneg", 13, "Lemma 2.2", "Nonnegative walk",
         "The subpath proof needs nonnegative weights, so a shorter walk contains a path no longer than that walk.",
         "nonnegative", ["nonnegative", "path"], "____ weights let a walk be replaced by a ____.", ["nonnegative", "path"], None),
        ("c2s3-select", 13, "Theorem 2.4", "Dijkstra selection",
         "When Dijkstra's algorithm adds v, the tentative value t(v) equals the distance d(u, v).",
         "d(u, v)", ["v", "d(u, v)"], "Adding ____ freezes the distance ____.", ["v", "d(u, v)"], None),
        ("c2s3-outside", 13, "Theorem 2.4", "Unreached vertices",
         "When Dijkstra's algorithm stops, the vertices left outside S are exactly those at infinite distance from u.",
         "infinite", ["outside", "infinite"], "Vertices ____ S are at ____ distance.", ["outside", "infinite"], None),
        ("c2s3-pred", 13, "Corollary 2.8", "Predecessor tree",
         "If every vertex is reachable from u, the predecessor edges form a spanning tree, and the tree path from u to z is a shortest u, z-path.",
         "shortest", ["predecessor", "shortest"], "The ____ edges form a tree of ____ paths.", ["predecessor", "shortest"], None),
        ("c2s3-induced", 13, "Theorem 2.10", "Induced search path",
         "In a simple graph the breadth-first tree path from the source to a vertex is an induced path.",
         "induced", ["simple", "induced"], "In a ____ graph the search path is ____.", ["simple", "induced"], None),
        ("c2s3-digraph", 13, "Theorem 2.10", "Extra arc",
         "A digraph can put an extra arc on the breadth-first tree path, and a repeated edge can do the same.",
         "digraph", ["digraph", "repeated"], "A ____, or a ____ edge, can add an edge on the search path.", ["digraph", "repeated"], None),
        ("c2s3-dup", 13, "Lemma 3.2", "Duplicate once",
         "Some shortest postman tour duplicates every edge at most once when the weights are nonnegative.",
         "once", ["once", "nonnegative"], "Duplicate an edge at most ____ when weights are ____.", ["once", "nonnegative"], None),
        ("c2s3-pair", 13, "Lemma 3.3", "Odd pairing",
         "A multigraph with 2k odd vertices contains k pairwise edge-disjoint paths that pair those vertices.",
         "k", ["2k", "k"], "____ odd vertices pair by ____ edge-disjoint paths.", ["2k", "k"], None),
        ("c2s3-unproved", 13, "Theorem 3.4", "Minimum pairing",
         "The shortest postman tour adds a minimum-distance pairing of the odd vertices. The minimum pairing itself is taken as a known step and is not proved in these notes.",
         "not proved", ["pairing", "not proved"], "The minimum ____ is ____ in these notes.", ["pairing", "not proved"],
         "The minimum-weight perfect matching on the odd vertices is used and not proved here."),
        ("c2s3-cycle", 13, "Theorem 3.4", "No duplicated cycle",
         "With positive weights an optimal duplication contains no cycle. With a zero weight it may contain a cycle.",
         "positive", ["positive", "zero"], "____ weights forbid a duplicated cycle. A ____ weight allows one.", ["positive", "zero"], None),
        ("c2s3-connected", 13, "Theorem 3.4", "Connected Eulerian",
         "Even degrees yield an Eulerian circuit only when the graph is connected.",
         "connected", ["Even", "connected"], "____ degrees give an Eulerian circuit only in a ____ graph.", ["Even", "connected"], None),
    ]
    for row in concepts:
        add_concept(bank, row[0], section, row[1], row[2], row[3], row[4], row[5], row[6], row[7], row[8], cited=row[9])

    # odd-degree paths of even order
    odds = {}
    odd_prompt = {"easy": "Identify an odd-degree vertex.", "medium": "Find an odd-degree vertex.", "hard": "Odd degree.", "extreme": "."}
    for difficulty, count in (("easy", 4), ("medium", 6), ("hard", 8), ("extreme", 10)):
        names = [chr(ord("a") + i) for i in range(count)]
        odds[difficulty] = {
            "prompt": odd_prompt[difficulty], "target": "vertex",
            "vertices": P(names), "edges": path_edges(names),
            "expect": [names[0], names[-1]],
            "reason": "A path has exactly two odd vertices, its endpoints. The postman pairing uses those vertices.",
        }
    bank.add_ident(stem="c2s3-odd", section=section, lecture=13, source="Theorem 3.4", term="Odd degree", levels=odds)

    far = {}
    far_prompt = {"easy": "Identify a vertex farthest from the marked vertex.", "medium": "Find a farthest vertex.", "hard": "Farthest vertex.", "extreme": "."}
    for difficulty, count in (("easy", 4), ("medium", 6), ("hard", 8), ("extreme", 10)):
        names = [chr(ord("a") + i) for i in range(count)]
        far[difficulty] = {
            "prompt": far_prompt[difficulty], "target": "vertex",
            "vertices": P(names), "edges": path_edges(names), "marked": [names[0]],
            "expect": [names[-1]],
            "reason": "Breadth-first distance from the marked endpoint is largest at the other end.",
        }
    bank.add_ident(stem="c2s3-far", section=section, lecture=13, source="Theorem 2.10", term="Farthest vertex", levels=far)

    # edges on every path between marked ends
    pair = {}
    pair["easy"] = {
        "prompt": "Identify an edge on every path between the marked vertices.",
        "target": "edge", "vertices": P(list("abcd")),
        "edges": path_edges(list("abcd")) + [edge("a", "c")],
        "marked": ["a", "d"], "expect": ["c-d"],
        "reason": "The chord a-c gives a second route as far as c. Only c-d lies on every a, d-path.",
    }
    pair["medium"] = {
        "prompt": "Find an edge on every marked path.",
        "target": "edge", "vertices": P(list("abcde")),
        "edges": path_edges(list("abcde")) + [edge("a", "c"), edge("a", "d")],
        "marked": ["a", "e"], "expect": ["d-e"],
        "reason": "Chords from a reach d, so only d-e is common to every a, e-path.",
    }
    pair["hard"] = {
        "prompt": "Path-cut edge.", "target": "edge",
        "vertices": circle(list("abc"), -200, 0, 90) + circle(list("def"), 240, 0, 90),
        "edges": clique_edges(list("abc")) + clique_edges(list("def")) + [edge("c", "d", eid="bridge")],
        "marked": ["a", "f"], "expect": ["bridge"],
        "reason": "Every a, f-path uses the single bridge between the two triangles.",
    }
    pair["extreme"] = {
        "prompt": ".", "target": "edge",
        "vertices": circle([f"L{i}" for i in range(4)], -220, 0, 110) + circle([f"R{i}" for i in range(4)], 280, 0, 110),
        "edges": clique_edges([f"L{i}" for i in range(4)]) + clique_edges([f"R{i}" for i in range(4)]) + [edge("L0", "R0", eid="bridge")],
        "marked": ["L1", "R1"], "expect": ["bridge"],
        "reason": "The bridge is the only edge that lies on every path between the marked vertices.",
    }
    bank.add_ident(stem="c2s3-pair", section=section, lecture=13, source="Lemma 2.2", term="Path-cut edge", levels=pair)

    centres = {}
    centre_prompt = {"easy": "Identify the centre.", "medium": "Find the centre.", "hard": "Centre.", "extreme": "."}
    for difficulty, k in (("easy", 3), ("medium", 5), ("hard", 7), ("extreme", 9)):
        spec = _star_spec(k, centre_prompt[difficulty], ["o"])
        spec["reason"] = "In a star the centre is the unique vertex of minimum eccentricity."
        centres[difficulty] = spec
    bank.add_ident(stem="c2s3-centre", section=section, lecture=13, source="Definition 7.1", term="Centre", levels=centres)

    # minimum degree: the leaf of a clique plus a pendant
    mind = {}
    mind_prompt = {"easy": "Identify a vertex of minimum degree.", "medium": "Find a minimum-degree vertex.", "hard": "Minimum degree.", "extreme": "."}
    for difficulty, size in (("easy", 3), ("medium", 4), ("hard", 5), ("extreme", 6)):
        names = [f"k{i}" for i in range(size)]
        verts = circle(names, 0, 0, 120) + [V("leaf", 320, 0)]
        edges = clique_edges(names) + [edge(names[0], "leaf", eid="pendant")]
        mind[difficulty] = {
            "prompt": mind_prompt[difficulty], "target": "vertex",
            "vertices": verts, "edges": edges, "expect": ["leaf"],
            "reason": "The pendant vertex has degree 1. Every clique vertex has degree at least the clique degree.",
        }
    bank.add_ident(stem="c2s3-min", section=section, lecture=13, source="Definition 2.1", term="Minimum degree", levels=mind)


def section_31(bank):
    section = "3.1"
    add_def(bank, "c3s1-matching", section, 13, "Definition 13.1", "Matching",
            "A matching is a set of non-loop edges, no two of which share an endpoint.",
            "endpoint", ["non-loop", "endpoint"],
            "____ edges with no shared ____.", ["non-loop", "endpoint"])
    add_def(bank, "c3s1-saturated", section, 13, "Definition 13.1", "Saturated",
            "The vertices on the edges of a matching are saturated, and the other vertices are unsaturated.",
            "unsaturated", ["saturated", "unsaturated"],
            "Covered vertices are ____. The others are ____.", ["saturated", "unsaturated"])
    add_def(bank, "c3s1-perfect", section, 13, "Definition 13.1", "Perfect",
            "A perfect matching saturates every vertex.",
            "every", ["perfect", "every"],
            "____ covers ____ vertex.", ["perfect", "every"])
    add_def(bank, "c3s1-maximal", section, 13, "Definition 13.5", "Maximal matching",
            "A matching is maximal when no matching properly contains it, and maximum when no matching is larger.",
            "maximum", ["maximal", "maximum"],
            "____ means not extendable. ____ means largest.", ["maximal", "maximum"])
    add_def(bank, "c3s1-augment", section, 13, "Definition 13.8", "Augmenting path",
            "An augmenting path is an alternating path of at least one edge whose two ends are both unsaturated.",
            "unsaturated", ["alternating", "unsaturated"],
            "An ____ path with ____ ends.", ["alternating", "unsaturated"])
    add_def(bank, "c3s1-symdiff", section, 13, "Definition 13.11", "Symmetric difference",
            "The symmetric difference of two graphs on the same vertices keeps every edge that lies in exactly one of them.",
            "one", ["exactly", "one"],
            "Keep an edge that lies in ____ ____ of the two graphs.", ["exactly", "one"])
    add_def(bank, "c3s1-cover", section, 13, "Definition 13.22", "Vertex cover",
            "A vertex cover is a set of vertices that contains at least one end of every edge.",
            "edge", ["vertices", "edge"],
            "A set of ____ meeting every ____.", ["vertices", "edge"])
    add_def(bank, "c3s1-indep", section, 13, "Definition 13.30", "Independent set",
            "A set of vertices is independent when no edge has all of its ends in the set. A loop forbids its vertex.",
            "loop", ["independent", "loop"],
            "An ____ set contains no edge, and a ____ forbids its vertex.", ["independent", "loop"])
    add_def(bank, "c3s1-edgecover", section, 13, "Definition 13.30", "Edge cover",
            "An edge cover is a set of edges that together meet every vertex. One exists exactly when the graph has no isolated vertex.",
            "isolated", ["edges", "isolated"],
            "A set of ____ meeting every vertex, which needs no ____ vertex.", ["edges", "isolated"])

    add_formula(
        bank, stem="c3s1-knn", section=section, lecture=13, source="Proposition 13.2", term="Bipartite matchings",
        statement="The complete bipartite graph with n vertices in each part has n! perfect matchings.",
        easy_blank="n!", medium_blanks=["n", "n!"],
        hard_prompt="____ vertices in each part give ____ perfect matchings.", hard_blanks=["n", "n!"],
        compute_statement="The complete bipartite graph with 4 vertices in each part has 24 perfect matchings.",
        compute_easy="24", compute_medium=["4", "24"],
        compute_hard_prompt="Part size ____ gives ____ perfect matchings.", compute_hard_blanks=["4", "24"],
    )
    add_formula(
        bank, stem="c3s1-k2n", section=section, lecture=13, source="Example 13.3", term="Complete matchings",
        statement="The complete graph on 2n vertices has (2n)! / (2^n n!) perfect matchings.",
        easy_blank="(2n)! / (2^n n!)", medium_blanks=["2n", "(2n)! / (2^n n!)"],
        hard_prompt="Order ____ has ____ perfect matchings.", hard_blanks=["2n", "(2n)! / (2^n n!)"],
        compute_statement="The complete graph on 4 vertices has 3 perfect matchings.",
        compute_easy="3", compute_medium=["4", "3"],
        compute_hard_prompt="K4 has ____ vertices and ____ perfect matchings.", compute_hard_blanks=["4", "3"],
    )
    add_formula(
        bank, stem="c3s1-oddorder", section=section, lecture=13, source="Example 13.3", term="Odd order",
        statement="A complete graph of odd order has no perfect matching, because a matching meets an even number of vertices.",
        easy_blank="no", medium_blanks=["odd", "no"],
        hard_prompt="____ order gives ____ perfect matching.", hard_blanks=["odd", "no"],
        compute_statement="The complete graph on 5 vertices has 0 perfect matchings.",
        compute_easy="0", compute_medium=["5", "0"],
        compute_hard_prompt="Order ____ gives ____ perfect matchings.", compute_hard_blanks=["5", "0"],
    )
    add_formula(
        bank, stem="c3s1-c5", section=section, lecture=13, source="Lemma 13.23", term="Cycle gap",
        statement="On the 5-cycle the maximum matching has 2 edges and a minimum vertex cover has 3 vertices.",
        easy_blank="3", medium_blanks=["2", "3"],
        hard_prompt="Matching size ____ and cover size ____.", hard_blanks=["2", "3"],
        compute_statement="On the 5-cycle the two optimal sizes are 2 and 3.",
        compute_easy="2", compute_medium=["2", "3"],
        compute_hard_prompt="Matching ____, cover ____.", compute_hard_blanks=["2", "3"],
    )
    add_formula(
        bank, stem="c3s1-alphabeta", section=section, lecture=13, source="Lemma 13.31", term="Cover complement",
        statement="The independence number and the vertex-cover number add to the number of vertices.",
        easy_blank="vertices", medium_blanks=["independence", "vertices"],
        hard_prompt="____ number plus the vertex-cover number equals the number of ____.", hard_blanks=["independence", "vertices"],
        compute_statement="If the independence number is 2 and the graph has 6 vertices, the vertex-cover number is 4.",
        compute_easy="4", compute_medium=["2", "6", "4"],
        compute_hard_prompt="Independence ____ and order ____ give cover ____.", compute_hard_blanks=["2", "6", "4"],
    )
    add_formula(
        bank, stem="c3s1-gallai", section=section, lecture=13, source="Theorem 13.34", term="Gallai sum",
        statement="If G has no isolated vertex, then the matching number and the edge-cover number add to the number of vertices.",
        easy_blank="vertices", medium_blanks=["isolated", "vertices"],
        hard_prompt="With no ____ vertex, the two numbers add to the number of ____.", hard_blanks=["isolated", "vertices"],
        compute_statement="A graph with 6 vertices, no isolated vertex, and matching number 2 has edge-cover number 4.",
        compute_easy="4", compute_medium=["6", "2", "4"],
        compute_hard_prompt="Order ____ and matching ____ give edge cover ____.", compute_hard_blanks=["6", "2", "4"],
    )
    add_formula(
        bank, stem="c3s1-regular", section=section, lecture=13, source="Corollary 13.21", term="Regular parts",
        statement="For every positive integer k, a k-regular bipartite graph has a perfect matching, so the two parts have the same size.",
        easy_blank="perfect", medium_blanks=["positive", "perfect"],
        hard_prompt="A ____ k and a ____ matching force equal parts.", hard_blanks=["positive", "perfect"],
        compute_statement="A 3-regular bipartite graph with 4 vertices in one part has 4 vertices in the other part.",
        compute_easy="4", compute_medium=["4", "4"],
        compute_hard_prompt="One part of size ____ forces the other part to have size ____.", compute_hard_blanks=["4", "4"],
    )

    concepts = [
        ("c3s1-p4", 13, "Example 13.6", "Maximal versus maximum",
         "The path on four vertices is the smallest graph with a maximal matching that is not maximum. Its middle edge is maximal of size 1, and the two end edges form a matching of size 2.",
         "1", ["middle", "1"], "The ____ edge is a maximal matching of size ____.", ["middle", "1"], None),
        ("c3s1-single", 13, "Remark 13.9", "Positive length",
         "A single unsaturated vertex is not an augmenting path. An augmenting path has at least one edge.",
         "edge", ["vertex", "edge"], "One unsaturated ____ is not enough. The path needs an ____.", ["vertex", "edge"], None),
        ("c3s1-swap", 13, "Lemma 13.10", "Augment by one",
         "Switching along an augmenting path deletes the matching edges on the path, adds the other edges, and raises the matching size by 1.",
         "1", ["augmenting", "1"], "An ____ path raises the size by ____.", ["augmenting", "1"], None),
        ("c3s1-delta", 13, "Lemma 13.13", "Symmetric components",
         "The symmetric difference of two matchings has components that are paths or cycles of even length, and the edges alternate between the two matchings.",
         "even", ["paths", "even"], "Components are ____ or ____ cycles.", ["paths", "even"], None),
        ("c3s1-berge", 13, "Theorem 13.14", "Berge",
         "A matching is maximum if and only if the graph has no augmenting path for it.",
         "augmenting", ["maximum", "augmenting"], "____ means there is no ____ path.", ["maximum", "augmenting"], None),
        ("c3s1-hall", 13, "Theorem 13.17", "Hall",
         "An X, Y-bigraph has a matching that saturates X if and only if every set of vertices in X has at least as many neighbors as it has vertices.",
         "neighbors", ["X", "neighbors"], "Saturating ____ needs at least as many ____ as vertices in every subset.", ["X", "neighbors"], None),
        ("c3s1-multi", 13, "Theorem 13.17", "Multiple edges",
         "Hall's argument allows multiple edges. The neighbor count still uses the vertices reached, not the number of parallel edges.",
         "multiple", ["multiple", "vertices"], "____ edges are allowed. Count ____, not parallel copies.", ["multiple", "vertices"], None),
        ("c3s1-weak", 13, "Lemma 13.23", "Weak duality",
         "If M is a matching and Q is a vertex cover, then the size of M is at most the size of Q. Equal sizes mean both are optimal.",
         "Q", ["matching", "Q"], "A ____ is no larger than a cover ____.", ["matching", "Q"], None),
        ("c3s1-konig", 13, "Theorem 13.25", "Konig-Egervary",
         "In a bipartite graph, the maximum number of edges in a matching equals the minimum number of vertices in a vertex cover.",
         "bipartite", ["bipartite", "equals"], "In a ____ graph the two optima are ____.", ["bipartite", "equals"], None),
        ("c3s1-c5gap", 13, "Theorem 13.25", "Nonbipartite gap",
         "On the 5-cycle the maximum matching and the minimum vertex cover differ. The equality needs a bipartite graph.",
         "differ", ["5-cycle", "differ"], "On the ____ the two numbers ____.", ["5-cycle", "differ"], None),
        ("c3s1-stars", 13, "Lemma 13.32", "Star components",
         "A loopless graph with no isolated vertex and with no edge joining two vertices of degree at least 2 has star components.",
         "star", ["loopless", "star"], "Under those degree rules the components are ____, and the graph is ____.", ["star", "loopless"], None),
        ("c3s1-loops", 13, "Pitfall 13.35", "Gallai and loops",
         "Gallai's identity still holds when loops are present, but the star decomposition used for the loopless case does not apply to a component that is a single loop.",
         "loop", ["loops", "loop"], "The identity survives ____. A one-vertex ____ is not a star.", ["loops", "loop"],
         "West's proof is stated for every graph without isolated vertices but fails when a loop is the only edge at a vertex. The notes supply a separate reduction."),
        ("c3s1-alpha", 13, "Corollary 13.37", "Bipartite alpha",
         "If G is bipartite and has no isolated vertex, then the independence number equals the edge-cover number.",
         "edge-cover", ["bipartite", "edge-cover"], "A ____ graph with no isolated vertex has independence equal to the ____ number.", ["bipartite", "edge-cover"], None),
        ("c3s1-even", 13, "Example 13.3", "Even saturation",
         "A matching meets an even number of vertices. Even order does not by itself give a perfect matching.",
         "even", ["even", "perfect"], "A matching meets an ____ number of vertices and need not be ____.", ["even", "perfect"], None),
    ]
    for row in concepts:
        add_concept(bank, row[0], section, row[1], row[2], row[3], row[4], row[5], row[6], row[7], row[8], cited=row[9])

    match = {}
    match_prompt = {"easy": "Identify an edge that lies in some maximum matching.", "medium": "Find such a matching edge.", "hard": "Matching edge.", "extreme": "."}
    expects = {4: ["a-b", "c-d"], 6: ["a-b", "c-d", "e-f"], 8: ["a-b", "c-d", "e-f", "g-h"], 10: ["a-b", "c-d", "e-f", "g-h", "i-j"]}
    for difficulty, count in (("easy", 4), ("medium", 6), ("hard", 8), ("extreme", 10)):
        names = [chr(ord("a") + i) for i in range(count)]
        match[difficulty] = {
            "prompt": match_prompt[difficulty], "target": "edge",
            "vertices": P(names), "edges": path_edges(names), "expect": expects[count],
            "reason": "A maximum matching of a path takes every other edge, starting at an end. An edge between two of those edges cannot be added to a maximum matching.",
        }
    bank.add_ident(stem="c3s1-match", section=section, lecture=13, source="Theorem 13.14", term="Matching edge", levels=match)

    covers = {}
    cover_prompt = {"easy": "Identify a vertex in every minimum vertex cover.", "medium": "Find a vertex in every minimum cover.", "hard": "Vertex cover.", "extreme": "."}
    for difficulty, k in (("easy", 3), ("medium", 5), ("hard", 7), ("extreme", 9)):
        spec = _star_spec(k, cover_prompt[difficulty], ["o"])
        spec["reason"] = "The centre is the unique minimum vertex cover of a star. No leaf belongs to every minimum cover."
        covers[difficulty] = spec
    bank.add_ident(stem="c3s1-cover", section=section, lecture=13, source="Theorem 13.25", term="Vertex cover", levels=covers)

    parts = {}
    part_prompt = {"easy": "Identify the part containing the marked vertex.", "medium": "Find that part.", "hard": "Partite set.", "extreme": "."}
    # easy: one edge, marked a, part {a}
    parts["easy"] = {
        "prompt": part_prompt["easy"], "target": "vertex",
        "vertices": P(["a", "b"]), "edges": path_edges(["a", "b"]), "marked": ["a"], "expect": ["a"],
        "reason": "The two vertices of an edge are the two parts. The marked vertex is its own part.",
    }
    for difficulty, right_n in (("medium", 4), ("hard", 6), ("extreme", 8)):
        left = ["a", "b"]
        right = [f"y{i}" for i in range(right_n)]
        verts = [V("a", 0, 0), V("b", 0, 100)] + [V(name, 180, (i - right_n / 2) * 70) for i, name in enumerate(right)]
        edges = [edge(u, v) for u in left for v in right]
        parts[difficulty] = {
            "prompt": part_prompt[difficulty], "target": "vertex",
            "vertices": verts, "edges": edges, "marked": ["a"], "expect": ["a", "b"],
            "reason": "The marked vertex lies in the part of size 2. Its mate in that part is the other vertex on the left.",
        }
    bank.add_ident(stem="c3s1-part", section=section, lecture=13, source="Theorem 13.17", term="Partite set", levels=parts)

    odds = {}
    odd_prompt = {"easy": "Identify an odd-degree vertex.", "medium": "Find an odd-degree vertex.", "hard": "Odd degree.", "extreme": "."}
    for difficulty, extra in (("easy", 1), ("medium", 3), ("hard", 5), ("extreme", 7)):
        rest = [chr(ord("d") + i) for i in range(extra)]
        names = ["a", "b", "c"] + rest
        odds[difficulty] = {
            "prompt": odd_prompt[difficulty], "target": "vertex",
            "vertices": P(names),
            "edges": cycle_edges(["a", "b", "c"]) + path_edges(["c"] + rest),
            "expect": ["c", rest[-1]],
            "reason": "The triangle vertices off the tail have degree 2. The attachment has odd degree, the internal tail vertices have degree 2, and the far end has degree 1.",
        }
    bank.add_ident(stem="c3s1-odd", section=section, lecture=13, source="Example 13.3", term="Odd degree", levels=odds)

    maxd = {}
    max_prompt = {"easy": "Identify a vertex of maximum degree.", "medium": "Find a maximum-degree vertex.", "hard": "Maximum degree.", "extreme": "."}
    for difficulty, size in (("easy", 3), ("medium", 4), ("hard", 5), ("extreme", 6)):
        names = [f"k{i}" for i in range(size)]
        maxd[difficulty] = {
            "prompt": max_prompt[difficulty], "target": "vertex",
            "vertices": circle(names, 0, 0, 130) + [V("leaf", 340, 0)],
            "edges": clique_edges(names) + [edge(names[0], "leaf", eid="pendant")],
            "expect": [names[0]],
            "reason": "The clique vertex that holds the pendant has degree one larger than the other clique vertices.",
        }
    bank.add_ident(stem="c3s1-max", section=section, lecture=13, source="Corollary 13.21", term="Maximum degree", levels=maxd)


def section_32(bank):
    section = "3.2"
    add_def(bank, "c3s2-search", section, 15, "Definition 15.1", "Augmenting search",
            "In an X, Y-bigraph the augmenting-path search starts from every unsaturated vertex of X at once and grows a set S in X and a set T in Y.",
            "unsaturated", ["X", "unsaturated"],
            "Start in ____ from every ____ vertex of X.", ["X", "unsaturated"])
    add_def(bank, "c3s2-time", section, 15, "Definition 15.4", "Running time",
            "The running time of an algorithm is the greatest number of steps it uses, as a function of the input size. A good algorithm has running time bounded by a polynomial.",
            "polynomial", ["greatest", "polynomial"],
            "Count the ____ number of steps. A good bound is a ____.", ["greatest", "polynomial"])
    add_def(bank, "c3s2-transversal", section, 15, "Definition 15.8", "Transversal",
            "A transversal of an n by n matrix is n positions with one in each row and each column.",
            "column", ["row", "column"],
            "One position in each ____ and each ____.", ["row", "column"])
    add_def(bank, "c3s2-assign", section, 15, "Definition 15.8", "Assignment",
            "The assignment problem asks for a transversal of maximum sum, which is a perfect matching of maximum weight in the complete bipartite graph.",
            "maximum", ["maximum", "perfect"],
            "A ____ sum is a ____ matching of maximum weight.", ["maximum", "perfect"])
    add_def(bank, "c3s2-excess", section, 15, "Definition 15.10", "Equality subgraph",
            "For a weighted cover the excess of a position is the label sum minus the weight, and the equality subgraph keeps the edges of excess 0.",
            "0", ["excess", "0"],
            "The equality subgraph keeps edges whose ____ is ____.", ["excess", "0"])
    add_def(bank, "c3s2-hungarian", section, 15, "Definition 15.10", "Hungarian",
            "On the complete bipartite graph with rational weights, the Hungarian algorithm starts from the row-maximum labels and adjusts the labels until the equality subgraph has a perfect matching.",
            "rational", ["rational", "perfect"],
            "____ weights, and stop at a ____ matching in the equality subgraph.", ["rational", "perfect"])
    add_def(bank, "c3s2-stable", section, 15, "Definition 15.16", "Stable matching",
            "An unmatched man and woman form an unstable pair when each prefers the other to his or her partner. A matching is stable when it has no unstable pair.",
            "unstable", ["prefers", "unstable"],
            "Each ____ the other to the current partner: the pair is ____.", ["prefers", "unstable"])
    add_def(bank, "c3s2-gale", section, 15, "Definition 15.16", "Gale-Shapley",
            "In the Gale-Shapley algorithm the men propose. A woman who has at least one proposal keeps the man she ranks highest among them and rejects the others.",
            "men", ["men", "highest"],
            "The ____ propose. Each woman keeps the ____ ranked proposal.", ["men", "highest"])

    add_formula(
        bank, stem="c3s2-rounds", section=section, lecture=15, source="Lemma 15.18", term="Proposal rounds",
        statement="The Gale-Shapley algorithm stops after at most n^2 - n + 1 rounds.",
        easy_blank="n^2 - n + 1", medium_blanks=["Gale-Shapley", "n^2 - n + 1"],
        hard_prompt="____ stops by round ____.", hard_blanks=["Gale-Shapley", "n^2 - n + 1"],
        compute_statement="With 3 men, the Gale-Shapley algorithm stops after at most 7 rounds.",
        compute_easy="7", compute_medium=["3", "7"],
        compute_hard_prompt="____ men: at most ____ rounds.", compute_hard_blanks=["3", "7"],
    )
    add_formula(
        bank, stem="c3s2-reject", section=section, lecture=15, source="Lemma 15.18", term="Rejections",
        statement="At most n(n - 1) rejections occur in the Gale-Shapley algorithm.",
        easy_blank="n(n - 1)", medium_blanks=["n(n - 1)", "rejections"],
        hard_prompt="At most ____ ____ occur.", hard_blanks=["n(n - 1)", "rejections"],
        compute_statement="With 3 men, at most 6 rejections occur.",
        compute_easy="6", compute_medium=["3", "6"],
        compute_hard_prompt="____ men: at most ____ rejections.", compute_hard_blanks=["3", "6"],
    )
    add_formula(
        bank, stem="c3s2-runtime", section=section, lecture=15, source="Proposition 15.5", term="Bipartite time",
        statement="For an X, Y-bigraph with at least one vertex and at least one edge, repeated augmenting-path search from the empty matching runs in time O(nm).",
        easy_blank="O(nm)", medium_blanks=["empty", "O(nm)"],
        hard_prompt="From the ____ matching, the time is ____.", hard_blanks=["empty", "O(nm)"],
        compute_statement="The bound O(nm) uses the vertex count and the edge count.",
        compute_easy="O(nm)", compute_medium=["O(nm)", "vertex count", "edge count"],
        compute_hard_prompt="____ from the ____ and the ____.", compute_hard_blanks=["O(nm)", "vertex count", "edge count"],
        cited="The count asks for at least one edge. A faster algorithm is left in an omitted section.",
    )
    add_formula(
        bank, stem="c3s2-dual", section=section, lecture=15, source="Lemma 15.9", term="Weighted duality",
        statement="For every perfect matching and every weighted cover, the cost of the cover is at least the weight of the matching.",
        easy_blank="cost", medium_blanks=["cost", "weight"],
        hard_prompt="Cover ____ is at least matching ____.", hard_blanks=["cost", "weight"],
        compute_statement="If a perfect matching has weight 9 and a cover has cost 9, both are optimal.",
        compute_easy="9", compute_medium=["9", "9"],
        compute_hard_prompt="Weight ____ and cost ____ certify optimality.", compute_hard_blanks=["9", "9"],
    )

    concepts = [
        ("c3s2-path", 15, "Lemma 15.1", "Returned path",
         "A path returned by the augmenting-path search is an augmenting path for the current matching.",
         "augmenting", ["path", "augmenting"], "A returned ____ is ____.", ["path", "augmenting"], None),
        ("c3s2-coverback", 15, "Lemma 15.1", "Returned cover",
         "If the search returns no path, the set it returns is a vertex cover of the same size as the current matching.",
         "cover", ["cover", "matching"], "The returned set is a ____ as large as the ____.", ["cover", "matching"], None),
        ("c3s2-repeat", 15, "Theorem 15.2", "Repeated search",
         "Start from any matching and repeat the search. At most one more search than the matching number is used, and the final matching is maximum.",
         "maximum", ["any", "maximum"], "Start from ____ matching. The final matching is ____.", ["any", "maximum"], None),
        ("c3s2-proves", 15, "Theorem 15.2", "Algorithm proves Konig",
         "The repeated search proves the Konig-Egervary theorem, because it stops with a matching and a cover of equal size.",
         "equal", ["matching", "equal"], "The final ____ and the cover have ____ size.", ["matching", "equal"], None),
        ("c3s2-parent", 15, "Pitfall 15.3", "Parent is fixed",
         "A neighbor is recorded once, along an edge that is not the matching edge, and that record is never replaced.",
         "never", ["once", "never"], "Record a neighbor ____, and ____ replace that record.", ["once", "never"], None),
        ("c3s2-excess0", 15, "Definition 15.10", "Zero excess",
         "A perfect matching in the equality subgraph is a maximum-weight matching, because every matched edge has excess 0 and the cover cost equals the weight.",
         "0", ["equality", "0"], "In the ____ subgraph every matched excess is ____.", ["equality", "0"], None),
        ("c3s2-rational", 15, "Theorem 15.12", "Rational weights",
         "If every weight is rational, the Hungarian algorithm stops and returns a maximum-weight perfect matching and a minimum-cost weighted cover.",
         "rational", ["rational", "stops"], "____ weights make the algorithm ____.", ["rational", "stops"],
         "Real weights, and any opening cover other than the row maxima, lie outside this argument."),
        ("c3s2-drop", 15, "Theorem 15.12", "Cost drop",
         "Each Hungarian update lowers the cover cost by a positive integer when the weights have been scaled to integers.",
         "positive", ["positive", "integer"], "The cost falls by a ____ ____.", ["positive", "integer"], None),
        ("c3s2-stable", 15, "Theorem 15.19", "Stable output",
         "The Gale-Shapley algorithm returns a stable matching. In particular, every list of strict preferences has a stable matching.",
         "stable", ["stable", "every"], "The output is ____, so ____ preference list has one.", ["stable", "every"], None),
        ("c3s2-rejector", 15, "Theorem 15.19", "Rejection blocks",
         "If a man prefers a woman to his final partner, she rejected him for someone she ranks higher, so the pair is not unstable.",
         "rejected", ["prefers", "rejected"], "If he ____ her, then she ____ him earlier.", ["prefers", "rejected"], None),
        ("c3s2-down", 15, "Lemma 15.18", "Lists move down",
         "The woman a man proposes to moves down his list or stays. A woman who receives a proposal receives one in every later round.",
         "down", ["down", "later"], "His proposal moves ____ the list. She is proposed to in every ____ round.", ["down", "later"], None),
        ("c3s2-defined", 15, "Lemma 15.18", "Proposal defined",
         "No man is rejected by every woman, so a proposal is always defined.",
         "defined", ["every", "defined"], "He is not rejected by ____ woman, so a proposal stays ____.", ["every", "defined"],
         "West's proof of termination does not show this. The notes supply the argument."),
        ("c3s2-zero", 15, "Definition 15.8", "Missing weight",
         "With nonnegative weights a missing edge may be given weight 0, and some maximum-weight matching is then perfect.",
         "0", ["0", "perfect"], "A missing edge of weight ____ leaves a maximum matching that can be chosen ____.", ["0", "perfect"], None),
    ]
    for row in concepts:
        add_concept(bank, row[0], section, row[1], row[2], row[3], row[4], row[5], row[6], row[7], row[8], cited=row[9])

    # vertex cover: triangle + pendant + isolates, intersection {c}
    covers = {}
    cover_prompt = {"easy": "Identify a vertex in every minimum vertex cover.", "medium": "Find a vertex in every minimum cover.", "hard": "Vertex cover.", "extreme": "."}
    for difficulty, n_iso in (("easy", 0), ("medium", 1), ("hard", 2), ("extreme", 4)):
        verts = [V("a", 0, 0), V("b", 90, 0), V("c", 45, 100), V("d", 45, 200)]
        edges = [edge("a", "b"), edge("b", "c"), edge("c", "a"), edge("c", "d")]
        for index in range(n_iso):
            verts.append(V(f"i{index}", 220 + index * 80, 0))
        covers[difficulty] = {
            "prompt": cover_prompt[difficulty], "target": "vertex",
            "vertices": verts, "edges": edges, "expect": ["c"],
            "reason": "The minimum vertex covers of the triangle with a pendant are {a, c} and {b, c}. Their intersection is c. Isolated vertices are not required.",
        }
    bank.add_ident(stem="c3s2-cover", section=section, lecture=15, source="Lemma 15.1", term="Vertex cover", levels=covers)

    parts = {}
    part_prompt = {"easy": "Identify the part containing the marked vertex.", "medium": "Find that part.", "hard": "Partite set.", "extreme": "."}
    for difficulty, count in (("easy", 3), ("medium", 5), ("hard", 7), ("extreme", 9)):
        names = [chr(ord("a") + i) for i in range(count)]
        parts[difficulty] = {
            "prompt": part_prompt[difficulty], "target": "vertex",
            "vertices": P(names), "edges": path_edges(names), "marked": ["a"],
            "expect": [names[i] for i in range(0, count, 2)],
            "reason": "A path is bipartite. The marked end and every second vertex after it form its part.",
        }
    bank.add_ident(stem="c3s2-part", section=section, lecture=15, source="Theorem 15.2", term="Partite set", levels=parts)

    isolates = {}
    iso_prompt = {"easy": "Identify a vertex missed by every maximum matching.", "medium": "Find a vertex missed by every maximum matching.", "hard": "Isolated vertex.", "extreme": "."}
    for difficulty, size in (("easy", 2), ("medium", 3), ("hard", 5), ("extreme", 8)):
        names = [f"k{i}" for i in range(size)]
        isolates[difficulty] = {
            "prompt": iso_prompt[difficulty], "target": "vertex",
            "vertices": circle(names, 0, 0, 130) + [V("z", 360, 0)],
            "edges": clique_edges(names), "expect": ["z"],
            "reason": "An isolated vertex lies on no edge, so every maximum matching misses it. Every vertex of a clique edge lies in some maximum matching.",
        }
    bank.add_ident(stem="c3s2-iso", section=section, lecture=15, source="Lemma 15.1", term="Isolated vertex", levels=isolates)

    bridges = {}
    bridge_prompt = {"easy": "Identify a cut-edge.", "medium": "Find a cut-edge.", "hard": "Cut-edge.", "extreme": "."}
    for difficulty, cycle_n in (("easy", 4), ("medium", 6), ("hard", 8)):
        names = [f"c{i}" for i in range(cycle_n)]
        bridges[difficulty] = {
            "prompt": bridge_prompt[difficulty], "target": "edge",
            "vertices": circle(names, 0, 0, 140) + [V("p", 380, 0)],
            "edges": cycle_edges(names) + [edge(names[0], "p", eid="pendant")],
            "expect": ["pendant"],
            "reason": "The pendant edge is the only bridge. The search for an augmenting path treats a bridge differently from a cycle edge only through the components it creates.",
        }
    left = [f"L{i}" for i in range(7)]
    right = [f"R{i}" for i in range(7)]
    bridges["extreme"] = {
        "prompt": ".", "target": "edge",
        "vertices": circle(left, 0, 0, 150) + circle(right, 620, 0, 150),
        "edges": clique_edges(left) + clique_edges(right) + [edge("L0", "R0", eid="bridge")],
        "expect": ["bridge"],
        "reason": "Two copies of K7 meet in one bridge.",
    }
    bank.add_ident(stem="c3s2-bridge", section=section, lecture=15, source="Lemma 15.1", term="Cut-edge", levels=bridges)


def section_33(bank):
    section = "3.3"
    add_def(bank, "c3s3-factor", section, 16, "Definition 16.1", "Factor",
            "A factor of a graph is a spanning subgraph. A k-factor is a spanning k-regular subgraph.",
            "spanning", ["factor", "spanning"],
            "A ____ is a ____ subgraph.", ["factor", "spanning"])
    add_def(bank, "c3s3-oddcomp", section, 16, "Definition 16.1", "Odd component",
            "An odd component is a component of odd order, and o(H) is the number of odd components of H.",
            "odd", ["odd", "o(H)"],
            "An ____ component has ____ order. The count is ____.", ["odd", "odd", "o(H)"])
    add_def(bank, "c3s3-onefactor", section, 16, "Remark 16.2", "One-factor",
            "A 1-factor is a spanning 1-regular subgraph, and a perfect matching is its set of edges. A loop contributes 2 to the degree, so a 1-factor contains no loop.",
            "loop", ["1-factor", "loop"],
            "A ____ contains no ____.", ["1-factor", "loop"])
    add_def(bank, "c3s3-join", section, 16, "Definition 16.8", "Join",
            "The join of two simple graphs is formed from their disjoint union by adding every edge with one end in each graph.",
            "join", ["join", "disjoint"],
            "The ____ starts from the ____ union and adds every cross edge.", ["join", "disjoint"])
    add_def(bank, "c3s3-barrier", section, 16, "Theorem 16.4", "Tutte condition",
            "A graph has a 1-factor if and only if o(G - S) is at most the size of S for every set S of vertices.",
            "S", ["1-factor", "S"],
            "A ____ exists exactly when o(G - S) is at most the size of ____.", ["1-factor", "S"])

    add_formula(
        bank, stem="c3s3-parity", section=section, lecture=16, source="Remark 16.7", term="Tutte parity",
        statement="For every set S of vertices, o(G - S) minus the size of S and n(G) have the same parity. If n(G) is even and G has no 1-factor, then for some S the difference is at least 2.",
        easy_blank="2", medium_blanks=["even", "2"],
        hard_prompt="Even order and no 1-factor: some difference is at least ____, and the order is ____.", hard_blanks=["2", "even"],
        compute_statement="If the order is even and there is no 1-factor, some value o(G - S) minus the size of S is at least 2.",
        compute_easy="2", compute_medium=["even", "2"],
        compute_hard_prompt="____ order forces a gap of at least ____.", compute_hard_blanks=["even", "2"],
    )
    add_formula(
        bank, stem="c3s3-berge", section=section, lecture=16, source="Corollary 16.9", term="Berge-Tutte",
        statement="Twice the matching number equals n(G) minus the maximum of o(G - S) minus the size of S.",
        easy_blank="maximum", medium_blanks=["Twice", "maximum"],
        hard_prompt="____ the matching number uses the ____ of that difference.", hard_blanks=["Twice", "maximum"],
        compute_statement="The path on 5 vertices has matching number 2.",
        compute_easy="2", compute_medium=["5", "2"],
        compute_hard_prompt="Path on ____ vertices: matching number ____.", compute_hard_blanks=["5", "2"],
    )
    add_formula(
        bank, stem="c3s3-sixteen", section=section, lecture=16, source="Remark 16.12", term="Sixteen vertices",
        statement="Joining a central vertex to three copies of K4 minus an edge, each copy through a new vertex adjacent to both ends of the missing edge, gives a 3-regular graph on 16 vertices with no 1-factor.",
        easy_blank="16", medium_blanks=["3-regular", "16"],
        hard_prompt="The ____ graph on ____ vertices has no 1-factor.", hard_blanks=["3-regular", "16"],
        compute_statement="Deleting the center leaves three components of order 5, so this 16-vertex graph has no 1-factor.",
        compute_easy="5", compute_medium=["three", "5"],
        compute_hard_prompt="____ components of order ____.", compute_hard_blanks=["three", "5"],
        cited="The notes give this 16-vertex graph to show that the no-cut-edge hypothesis cannot simply be dropped.",
    )
    add_formula(
        bank, stem="c3s3-twofactor", section=section, lecture=16, source="Theorem 16.13", term="Two-factor",
        statement="For every integer k at least 1, every 2k-regular graph has a 2-factor. A 0-regular graph with at least one vertex has no 2-factor.",
        easy_blank="2-factor", medium_blanks=["1", "2-factor"],
        hard_prompt="k at least ____ forces a ____.", hard_blanks=["1", "2-factor"],
        compute_statement="K5 is 4-regular, so it has a 2-factor.",
        compute_easy="2-factor", compute_medium=["4-regular", "2-factor"],
        compute_hard_prompt="K5 being ____ yields a ____.", compute_hard_blanks=["4-regular", "2-factor"],
        cited="Degree 0 is even, but the theorem requires a positive even degree. West's unrestricted statement is corrected in the notes.",
    )
    add_formula(
        bank, stem="c3s3-petersen", section=section, lecture=16, source="Corollary 16.11", term="Petersen count",
        statement="The Petersen graph is 3-regular and has no cut-edge. It has 6 perfect matchings, and any two of them share an edge.",
        easy_blank="6", medium_blanks=["6", "edge"],
        hard_prompt="There are ____ perfect matchings, and any two share an ____.", hard_blanks=["6", "edge"],
        compute_statement="The Petersen graph has 6 perfect matchings.",
        compute_easy="6", compute_medium=["Petersen", "6"],
        compute_hard_prompt="Count for ____ is ____.", compute_hard_blanks=["Petersen", "6"],
        cited="The count of 6 perfect matchings, and that any two share an edge, is verified by enumeration in the notes rather than by a written counting proof.",
    )

    concepts = [
        ("c3s3-certificate", 16, "Remark 16.6", "Tutte certificates",
         "A 1-factor certifies that one exists. A set S with more odd components in G - S than vertices certifies that none exists.",
         "certifies", ["1-factor", "certifies"], "A ____ ____ existence, and a bad set certifies the opposite.", ["1-factor", "certifies"], None),
        ("c3s3-simple", 16, "Theorem 16.4", "Reduce to simple",
         "Deleting loops, and all but one edge from each parallel class, changes neither the odd components of G - S nor the existence of a 1-factor.",
         "loops", ["loops", "1-factor"], "Delete ____ without changing the ____.", ["loops", "1-factor"], None),
        ("c3s3-addedge", 16, "Lemma 16.3", "Adding an edge",
         "Adding an edge does not increase o(G - S). The maximal simple graph with no 1-factor still satisfies Tutte's condition.",
         "increase", ["increase", "simple"], "A new edge does not ____ the odd-component count. The maximal counterexample is ____.", ["increase", "simple"], None),
        ("c3s3-universal", 16, "Theorem 16.4", "Universal vertices",
         "If every component of G minus the universal vertices is complete, the Tutte condition builds a 1-factor by pairing inside those components and matching the leftovers into the universal set.",
         "complete", ["complete", "1-factor"], "____ components let the leftovers form a ____.", ["complete", "1-factor"], None),
        ("c3s3-switch", 16, "Theorem 16.4", "Two factors",
         "If some component outside the universal set is not complete, the proof adds one missing edge to get a 1-factor and adds another missing edge to get a second 1-factor, then recombines their symmetric difference.",
         "symmetric", ["1-factor", "symmetric"], "Two ____ copies meet in a ____ difference.", ["1-factor", "symmetric"], None),
        ("c3s3-petersen", 16, "Corollary 16.11", "No cut-edge",
         "Every 3-regular graph with no cut-edge has a 1-factor. A loop cannot occur, because the other edge at its vertex would be a cut-edge.",
         "cut-edge", ["3-regular", "cut-edge"], "A ____ graph with no ____ has a 1-factor.", ["3-regular", "cut-edge"], None),
        ("c3s3-three", 16, "Corollary 16.11", "Three exits",
         "From an odd component of a 3-regular graph with no cut-edge, the number of edges leaving the component is odd and at least 3.",
         "3", ["odd", "3"], "The exit count is ____ and at least ____.", ["odd", "3"], None),
        ("c3s3-orient", 16, "Theorem 16.13", "Eulerian orientation",
         "A connected 2k-regular graph has an Eulerian circuit. Orienting the circuit makes every in-degree and every out-degree equal to k.",
         "Eulerian", ["Eulerian", "equal"], "An ____ circuit orients the graph so each in-degree is ____ to k.", ["Eulerian", "equal"],
         "The Eulerian circuit is cited from section 1.1."),
        ("c3s3-split", 16, "Theorem 16.13", "Split vertices",
         "Replacing each vertex by an in-copy and an out-copy turns the oriented graph into a k-regular bipartite graph, whose 1-factor returns a 2-factor of the original graph.",
         "bipartite", ["bipartite", "2-factor"], "The split graph is ____, and its 1-factor gives a ____.", ["bipartite", "2-factor"], None),
        ("c3s3-zero", 16, "Pitfall 16.14", "Degree zero",
         "A 0-regular graph with at least one vertex has no 2-factor. The hypothesis k at least 1 cannot be dropped.",
         "0-regular", ["0-regular", "1"], "A ____ graph is the case k = 0, and the theorem needs k at least ____.", ["0-regular", "1"],
         "West stated the theorem for every regular graph of even degree. The notes correct the degree-0 case."),
        ("c3s3-k5", 16, "Example 16.15", "K5 circuit",
         "In K5 the Eulerian circuit 1, 2, 3, 1, 4, 2, 5, 4, 3, 5, 1 produces a 2-factor.",
         "2-factor", ["K5", "2-factor"], "The circuit in ____ produces a ____.", ["K5", "2-factor"], None),
        ("c3s3-share", 16, "Corollary 16.11", "Shared edge",
         "Any two perfect matchings of the Petersen graph share an edge, so the graph has no two edge-disjoint 1-factors.",
         "edge", ["share", "edge"], "Any two perfect matchings ____ an ____.", ["share", "edge"],
         "Verified by enumeration in the notes."),
    ]
    for row in concepts:
        add_concept(bank, row[0], section, row[1], row[2], row[3], row[4], row[5], row[6], row[7], row[8], cited=row[9])

    tutte = {}
    tutte_prompt = {"easy": "Identify a Tutte vertex.", "medium": "Find a vertex v with o(G - v) greater than 1.", "hard": "Tutte vertex.", "extreme": "."}
    for difficulty, k in (("easy", 3), ("medium", 5), ("hard", 7), ("extreme", 9)):
        spec = _star_spec(k, tutte_prompt[difficulty], ["o"])
        spec["reason"] = "Deleting the centre leaves that many isolated vertices, so o(G - v) is greater than 1. Deleting a leaf leaves one odd component."
        tutte[difficulty] = spec
    bank.add_ident(stem="c3s3-tutte", section=section, lecture=16, source="Theorem 16.4", term="Tutte vertex", levels=tutte)

    odds = {}
    odd_prompt = {"easy": "Identify a vertex in an odd component of G minus the marked set.", "medium": "Find a vertex in an odd component.", "hard": "Odd component.", "extreme": "."}
    for difficulty, pairs in (("easy", []), ("medium", ["de"]), ("hard", ["de", "fg"]), ("extreme", ["de", "fg", "hi"])):
        verts = [V("s", 0, 0), V("a", -180, 90), V("b", -270, 180), V("c", -90, 180)]
        edges = [edge("s", "a"), edge("a", "b"), edge("b", "c"), edge("c", "a")]
        x = 180
        for pair in pairs:
            u, v = pair[0], pair[1]
            verts += [V(u, x, 80), V(v, x + 90, 80)]
            edges += [edge("s", u), edge(u, v)]
            x += 220
        odds[difficulty] = {
            "prompt": odd_prompt[difficulty], "target": "vertex",
            "vertices": verts, "edges": edges, "marked": ["s"], "expect": ["a", "b", "c"],
            "reason": "After deleting the marked vertex, the triangle is an odd component and each attached edge is an even component.",
        }
    bank.add_ident(stem="c3s3-oddcomp", section=section, lecture=16, source="Definition 16.1", term="Odd component", levels=odds)

    factors = {}
    factor_prompt = {"easy": "Identify an edge of a 2-factor.", "medium": "Find a 2-factor edge.", "hard": "Two-factor edge.", "extreme": "."}
    specs = [
        ("easy", list("abcde"), [("a", "c")], ["a-b", "b-c", "c-d", "d-e", "a-e"]),
        ("medium", list("abcd"), [("a", "c")], ["a-b", "b-c", "c-d", "a-d"]),
        ("hard", list("abcdefg"), [("a", "c"), ("a", "d"), ("a", "e")], ["a-b", "b-c", "c-d", "d-e", "e-f", "f-g", "a-g"]),
        ("extreme", list("abcdefgh"), [("a", "c"), ("a", "d"), ("a", "e"), ("a", "f")], ["a-b", "b-c", "c-d", "d-e", "e-f", "f-g", "g-h", "a-h"]),
    ]
    for difficulty, names, chords, expect in specs:
        verts = circle(names, 0, 0, 150)
        edges = cycle_edges(names) + [edge(a, b) for a, b in chords]
        factors[difficulty] = {
            "prompt": factor_prompt[difficulty], "target": "edge",
            "vertices": verts, "edges": edges, "expect": expect,
            "reason": "The outer cycle is a 2-factor. Each chord from the first vertex is not in any 2-factor.",
        }
    bank.add_ident(stem="c3s3-twofactor", section=section, lecture=16, source="Theorem 16.13", term="Two-factor edge", levels=factors)

    # 1-factor obstruction already covered by Tutte. Add bridges of a cubic-looking barbell of two triangles with doubled? 
    # A 3-regular graph with a cut-edge cannot have a 1-factor by the proof's m>=3 step, but the identification of the cut-edge is still the bridge.
    bridges = {}
    bridge_prompt = {"easy": "Identify a cut-edge.", "medium": "Find a cut-edge.", "hard": "Cut-edge.", "extreme": "."}
    for difficulty, size in (("easy", 4), ("medium", 5), ("hard", 6), ("extreme", 8)):
        left = [f"L{i}" for i in range(size)]
        right = [f"R{i}" for i in range(size)]
        gap = 180 + size * 40
        bridges[difficulty] = {
            "prompt": bridge_prompt[difficulty], "target": "edge",
            "vertices": circle(left, 0, 0, 120) + circle(right, gap, 0, 120),
            "edges": clique_edges(left) + clique_edges(right) + [edge("L0", "R0", eid="bridge")],
            "expect": ["bridge"],
            "reason": "Petersen's 1-factor theorem needs the absence of a cut-edge. This bridge is the unique cut-edge.",
        }
    bank.add_ident(stem="c3s3-bridge", section=section, lecture=16, source="Corollary 16.11", term="Cut-edge", levels=bridges)


if __name__ == "__main__":
    main()
