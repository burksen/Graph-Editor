"""The Analyze window, grouped by concept.

An operation that runs a search, a coloring, a flow, or a construction is an
algorithm. It is listed under Algorithms and again under its subject. Both
rows call the same method.
"""

from __future__ import annotations

# (key, label, method, tooltip, concepts, algorithm, new)
# concepts do not include Algorithms.
_OPS = (
    ("count", "Count Graphs", "_an_count_graphs",
     "Counts the connected pieces in the current scope. Each piece is one graph.",
     ("Invariants",), False, False),
    ("nverts", "Total Vertex Amount", "_an_nverts",
     "Counts the vertices in the current scope.",
     ("Invariants",), False, False),
    ("degrees", "Degree Per Vertex", "_an_deg_each",
     "Lists the degree of each vertex. A loop contributes 2.",
     ("Invariants",), False, False),
    ("maxdeg", "Maximal Vertex", "_an_max_vertex",
     "Finds the largest degree and the vertices that have it.",
     ("Invariants",), False, False),
    ("nedges", "Total Edges", "_an_nedges",
     "Counts the edges in the current scope.",
     ("Invariants",), False, False),
    ("complete", "Complete Graph?", "_an_is_complete",
     "Answers whether every two vertices are joined by an edge.",
     ("Invariants",), False, False),
    ("regular", "k-regular graph?", "_an_regular",
     "Answers whether every vertex has the same degree, and reports that degree.",
     ("Invariants",), False, False),
    ("bipartite", "Bipartite", "_an_bipartite",
     "Answers whether the vertices split into two sets with every edge between them.",
     ("Invariants",), False, False),
    ("cycles", "Cycle Present?", "_an_cycles",
     "Reports whether the graph has a cycle, and how many simple cycles of each length.",
     ("Invariants",), False, False),
    ("complete_analysis", "Complete Analysis", "_an_complete_analysis",
     "Runs the stored summary: counts, connectivity, color, trees, and distances, in one report.",
     ("Invariants",), False, False),
    ("cuts", "Total Cut-Vertices", "_an_cuts",
     "Lists the vertices whose deletion increases the number of components.",
     ("Connectivity",), False, False),
    ("bridges", "Total Cut-Edges", "_an_bridges",
     "Lists the edges whose deletion increases the number of components.",
     ("Connectivity",), False, False),
    ("kappa", "Connectivity κ", "_an_kappa",
     "Computes κ, the fewest vertices whose deletion disconnects the graph or leaves one vertex.",
     ("Connectivity",), True, False),
    ("kappa_edge", "Edge-connectivity κ′", "_an_edge_connectivity",
     "Computes κ′, the fewest edges whose deletion disconnects the graph.",
     ("Connectivity",), True, False),
    ("bonds", "Bonds", "_an_bonds",
     "Lists the bonds: minimal sets of edges whose deletion disconnects the graph.",
     ("Connectivity",), False, False),
    ("blocks", "Blocks", "_an_blocks",
     "Lists the blocks, the maximal subgraphs that have no cut-vertex of their own.",
     ("Connectivity",), False, False),
    ("local", "Local connectivity", "_an_local",
     "For a chosen pair of vertices, computes the most vertex-disjoint paths between them.",
     ("Connectivity",), True, False),
    ("metrics", "Metrics", "_an_metrics",
     "Opens eccentricity, distance, diameter, radius, center, and the Wiener index.",
     ("Paths & Distance",), False, False),
    ("dijkstra", "Dijkstra", "_an_dijkstra",
     "Computes shortest-path distances from a chosen source. Weights must be nonnegative.",
     ("Paths & Distance",), True, False),
    ("walk", "Walk Analysis", "_an_walk",
     "Searches the scope for a walk, trail, path, circuit, or cycle of a chosen kind.",
     ("Paths & Distance",), True, False),
    ("tree", "Tree or Forest?", "_an_tree_forest",
     "Answers whether the scope is a tree or a forest: connected or not, and acyclic.",
     ("Trees",), False, False),
    ("max_match", "Maximum matching", "_an_max_matching",
     "Finds a largest set of edges that share no vertex, using augmenting paths and Edmonds' blossoms, and highlights them.",
     ("Matching",), True, True),
    ("hungarian", "Hungarian algorithm", "_an_hungarian",
     "Finds a maximum-weight matching in a weighted bipartite graph. It asks for numeric edge weights and a bipartition.",
     ("Matching",), True, True),
    ("konig", "König's theorem", "_an_konig",
     "In a bipartite graph, checks that the maximum matching and a minimum vertex cover have the same size, and shows both.",
     ("Matching",), False, True),
    ("tutte", "Tutte's condition", "_an_tutte",
     "Checks whether a perfect matching exists: every set S leaves at most |S| odd components. Exact search is size-limited.",
     ("Matching",), False, True),
    ("kruskal", "Kruskal", "_an_kruskal",
     "Builds a minimum spanning forest by adding cheapest edges that do not close a cycle.",
     ("Trees",), True, False),
    ("color_vertices", "Color Vertices", "_an_color_vertices",
     "Colors the vertices greedily so that adjacent vertices get different colors, and paints the board.",
     ("Coloring",), True, False),
    ("proper", "Proper coloring", "_an_proper_coloring",
     "Lets you assign a color to each vertex and checks that adjacent vertices differ.",
     ("Coloring",), False, False),
    ("chi", "Chromatic number χ", "_an_chromatic",
     "Computes the fewest colors in a proper vertex coloring, exactly when the graph is small enough.",
     ("Coloring",), True, False),
    ("chi_k", "χ(G; k)", "_an_chromatic_count",
     "Counts the proper vertex colorings that use at most k colors.",
     ("Coloring",), True, False),
    ("chordal", "Chordal", "_an_chordal",
     "Answers whether every cycle of length at least 4 has a chord.",
     ("Coloring",), False, False),
    ("perfect", "Perfect", "_an_perfect",
     "Answers whether every induced subgraph has chromatic number equal to its clique number.",
     ("Coloring",), False, False),
    ("planarity", "Planarity", "_an_planarity",
     "Answers whether the graph can be drawn in the plane with no edges crossing.",
     ("Graph Topology",), True, True),
    ("faces", "Faces and face lengths", "_an_faces",
     "Reads the faces of the current straight-line drawing. The lengths add to twice the number of edges.",
     ("Graph Topology",), False, True),
    ("euler", "Euler's formula", "_an_euler_formula",
     "Checks n − e + f = k + 1 for this drawing, which is 2 when the drawing is a connected plane graph.",
     ("Graph Topology",), False, True),
    ("dual", "Dual graph", "_an_dual",
     "Builds the dual of the current drawing: one vertex per face, and one edge per side of a primal edge.",
     ("Graph Topology",), True, True),
    ("outerplanar", "Outerplanarity", "_an_outerplanar",
     "Answers whether the graph has a plane drawing with every vertex on the outer face.",
     ("Graph Topology",), False, True),
    ("bounds", "Planar edge bounds", "_an_edge_bounds",
     "Checks the necessary bounds e ≤ 3n − 6 and, for a triangle-free graph, e ≤ 2n − 4.",
     ("Graph Topology",), False, True),
    ("maximal_planar", "Maximal planar", "_an_maximal_planar",
     "Answers whether the graph is simple, planar, and has 3n − 6 edges, so every face is a triangle.",
     ("Graph Topology",), False, True),
    ("line", "Line graph", "_build_line_graph",
     "Builds the line graph of the highlighted graph on the board. This is the existing Convert Graph command.",
     ("Edge Coloring",), False, False),
    ("greedy_edges", "Greedy edge coloring", "_an_greedy_edges",
     "Colors the edges greedily and paints each color on the board. Adjacent edges get different colors.",
     ("Edge Coloring",), True, True),
    ("misra", "Misra–Gries edge coloring", "_an_misra_gries",
     "Colors the edges of a simple graph with at most Δ + 1 colors and paints them on the board.",
     ("Edge Coloring",), True, True),
    ("edge_chi", "Edge-chromatic number χ′", "_an_edge_chi",
     "Computes the fewest colors in a proper edge coloring. The exact search stops at a fixed size.",
     ("Edge Coloring",), True, True),
    ("edge_class", "Class 1 / Class 2", "_an_edge_class",
     "Reports Class 1 when χ′ = Δ and Class 2 when a simple graph needs Δ + 1 colors.",
     ("Edge Coloring",), False, True),
    ("one_factor", "1-factorization", "_an_one_factor",
     "Answers whether a regular graph of even order decomposes into perfect matchings.",
     ("Edge Coloring",), False, True),
    ("overfull", "Overfull", "_an_overfull",
     "Checks whether a simple graph of odd order has more edges than Δ(n − 1) / 2. That forces Class 2.",
     ("Edge Coloring",), False, True),
    ("euler_path", "Eulerian Path", "_an_euler",
     "Answers whether the edges can be traced in one trail, and can paint one such trail.",
     ("Hamiltonian & Eulerian",), True, False),
    ("ham_cycle", "Hamiltonian cycle", "_an_ham_cycle",
     "Searches for a cycle through every vertex. Exact search stops at 16 vertices.",
     ("Hamiltonian & Eulerian",), True, True),
    ("ham_path", "Hamiltonian path", "_an_ham_path",
     "Searches for a path through every vertex. Exact search stops at 16 vertices.",
     ("Hamiltonian & Eulerian",), True, True),
    ("dirac", "Dirac's condition", "_an_dirac",
     "Checks whether every degree is at least n/2. That is enough to guarantee a Hamiltonian cycle.",
     ("Hamiltonian & Eulerian",), False, True),
    ("ore", "Ore's condition", "_an_ore",
     "Checks whether every nonadjacent pair has degree sum at least n. That guarantees a Hamiltonian cycle.",
     ("Hamiltonian & Eulerian",), False, True),
    ("closure", "Bondy–Chvátal closure", "_an_closure",
     "Adds edges between nonadjacent vertices whose degrees sum to at least n, and can draw those edges.",
     ("Hamiltonian & Eulerian",), True, True),
    ("chvatal_seq", "Chvátal's degree condition", "_an_chvatal_seq",
     "Checks Chvátal's condition on the sorted degrees. It is sufficient for a Hamiltonian cycle.",
     ("Hamiltonian & Eulerian",), False, True),
    ("chvatal_erdos", "Chvátal–Erdős", "_an_chvatal_erdos",
     "Checks whether κ ≥ α. A graph that meets this is Hamiltonian.",
     ("Hamiltonian & Eulerian",), False, True),
    ("ham_nec", "Hamilton necessary condition", "_an_ham_necessary",
     "Checks c(G − S) ≤ |S| for every nonempty vertex set S. A Hamiltonian graph must pass.",
     ("Hamiltonian & Eulerian",), False, True),
    ("flow", "Maximum flow", "_an_flow",
     "Computes a maximum flow from a chosen source to a chosen sink. Capacities are the edge weights.",
     ("Flows",), True, False),
    ("subgraph", "Form Subgraph", "_an_subgraph",
     "Builds the complement of the scope, or a spanning tree of it, as a new drawing.",
     ("Subgraphs",), False, False),
)

# Textbook section for each technique, taken from the Learn Mode section that
# teaches it (editor/learn/sections.py). None means the technique is not one
# section's result, so the menu leaves the name unnumbered.
SECTION_OF = {
    "count": "1.1",          # components, def_4_1
    "nverts": "1.2",         # vertex count, with the degree sums of section 1.2
    "degrees": "1.2",        # degree of each vertex
    "maxdeg": "1.2",         # maximum degree
    "nedges": "1.2",         # edge count, with the degree-sum formula
    "complete": "1.2",       # every pair joined, beside the other 1.2 counts
    "regular": "1.2",        # equal degrees
    "bipartite": "1.1",      # thm_6_4
    "cycles": "1.1",         # cycles, walks, and paths
    "complete_analysis": None,  # one report across many sections
    "cuts": "1.1",           # cut-vertices, with thm_5_3
    "bridges": "1.1",        # cut-edges, thm_5_3
    "kappa": "4.1",          # def_4_1_kappa
    "kappa_edge": "4.1",     # def_4_1_edge
    "bonds": "4.1",          # def_4_1_bond
    "blocks": "4.1",         # def_4_1_block
    "local": "4.2",          # def_4_2_local
    "metrics": "2.1",        # distance, centre, Wiener index
    "dijkstra": "2.3",       # thm_2_3_dijkstra
    "walk": "1.1",           # def_2_1
    "tree": "2.1",           # def_1_1
    "max_match": "3.1",      # maximum matching
    "hungarian": "3.2",      # def_3_2_hungarian
    "konig": "3.1",          # thm_3_1_konig
    "tutte": "3.3",          # thm_3_3_tutte
    "kruskal": "2.3",        # def_2_3_kruskal
    "color_vertices": "5.1",  # greedy coloring
    "proper": "5.1",         # def_5_1_coloring
    "chi": "5.1",            # chromatic number
    "chi_k": "5.3",          # counting colorings
    "chordal": "5.3",        # def_5_3_chordal
    "perfect": "5.3",        # def_5_3_perfect
    "planarity": "6.1",
    "faces": "6.1",          # def_6_1_drawing, face lengths
    "euler": "6.1",          # thm_6_1_euler
    "dual": "6.1",           # def_6_1_dual
    "outerplanar": "6.1",    # def_6_1_outerplanar
    "bounds": "6.1",         # thm_6_1_edge_bound
    "maximal_planar": "6.1",  # def_6_1_maximal
    "line": "7.1",           # def_7_1_line
    "greedy_edges": "7.1",   # prop_7_1_greedy
    "misra": "7.1",          # Vizing's Δ + 1 bound, thm_7_1_vizing
    "edge_chi": "7.1",       # def_7_1_edge_color
    "edge_class": "7.1",     # def_7_1_class
    "one_factor": "7.1",     # def_7_1_factorization
    "overfull": "7.1",       # def_7_1_overfull
    "euler_path": "1.1",     # thm_8_5
    "ham_cycle": "7.2",      # def_7_2_hamilton
    "ham_path": "7.2",
    "dirac": "7.2",          # thm_7_2_dirac
    "ore": "7.2",            # lemma_7_2_ore
    "closure": "7.2",        # def_7_2_closure
    "chvatal_seq": "7.2",    # thm_7_2_chvatal
    "chvatal_erdos": "7.2",  # thm_7_2_chvatal_erdos
    "ham_nec": "7.2",        # prop_7_2_segments
    "flow": "4.3",           # thm_4_3_mfmc
    "subgraph": None,        # complement or a spanning tree, not one section
}


def menu_label(op):
    """The name shown in the Analyze menu.

    A numbered technique is 'section: name'. A technique with no single
    section keeps the plain name.
    """
    key, label = op[0], op[1]
    section = SECTION_OF.get(key)
    if not section:
        return label
    return f"{section}: {label}"


HEADINGS = (
    "Algorithms",
    "Invariants",
    "Connectivity",
    "Paths & Distance",
    "Trees",
    "Matching",
    "Coloring",
    "Graph Topology",
    "Edge Coloring",
    "Hamiltonian & Eulerian",
    "Flows",
    "Subgraphs",
)


def operations():
    """Every operation once, in catalog order."""
    return _OPS


def menu_sections():
    """(heading, operations) in display order. Algorithms are repeated on purpose."""
    sections = []
    algo = [op for op in _OPS if op[5]]
    sections.append(("Algorithms", algo))
    for heading in HEADINGS:
        if heading == "Algorithms":
            continue
        rows = [op for op in _OPS if heading in op[4]]
        if rows:
            sections.append((heading, rows))
    # Every operation is in some section.
    seen = {op[0] for _title, rows in sections for op in rows}
    missing = [op[1] for op in _OPS if op[0] not in seen]
    if missing:
        raise RuntimeError("Analyze catalog dropped: " + ", ".join(missing))
    return sections


def section_map():
    """Heading to the labels shown there, for the review notes and the tests."""
    return [(title, [menu_label(op) for op in rows]) for title, rows in menu_sections()]
