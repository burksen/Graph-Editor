"""Graph invariants for identification answer keys.

Checkers take the question dict and return the set of correct click ids.
NetworkX is used for connectivity, distance, matchings, and bridges.
"""

from __future__ import annotations

import networkx as nx


def graph_of(question):
    graph = question["graph"]
    G = nx.Graph()
    for vertex in graph["vertices"]:
        G.add_node(vertex["id"])
    for edge in graph["edges"]:
        if edge["u"] == edge["v"]:
            G.add_edge(edge["u"], edge["v"], eid=edge["id"])
        else:
            G.add_edge(edge["u"], edge["v"], eid=edge["id"])
    return G


def _edge_ids_for_pairs(question, pairs):
    found = set()
    wanted = {tuple(sorted(pair)) for pair in pairs}
    for edge in question["graph"]["edges"]:
        if edge["u"] == edge["v"]:
            continue
        if tuple(sorted((edge["u"], edge["v"]))) in wanted:
            found.add(edge["id"])
    return found


def matching_number(G):
    matching = nx.max_weight_matching(G, maxcardinality=True)
    if isinstance(matching, dict):
        return len(matching) // 2
    return len(matching)


def bridges(question):
    G = graph_of(question)
    return _edge_ids_for_pairs(question, nx.bridges(G))


def nonbridges(question):
    G = graph_of(question)
    bridged = _edge_ids_for_pairs(question, nx.bridges(G))
    return {edge["id"] for edge in question["graph"]["edges"] if edge["id"] not in bridged and edge["u"] != edge["v"]}


def articulation_points(question):
    return set(nx.articulation_points(graph_of(question)))


def degree_equals(question, value):
    G = graph_of(question)
    return {node for node, degree in G.degree() if degree == value}


def leaves(question):
    return degree_equals(question, 1)


def isolated(question):
    return degree_equals(question, 0)


def odd_degree(question):
    G = graph_of(question)
    return {node for node, degree in G.degree() if degree % 2 == 1}


def max_degree_vertices(question):
    G = graph_of(question)
    degrees = dict(G.degree())
    top = max(degrees.values())
    return {node for node, degree in degrees.items() if degree == top}


def min_degree_vertices(question):
    G = graph_of(question)
    degrees = dict(G.degree())
    bottom = min(degrees.values())
    return {node for node, degree in degrees.items() if degree == bottom}


def loops(question):
    return {edge["id"] for edge in question["graph"]["edges"] if edge["u"] == edge["v"]}


def centre(question):
    """Vertices of minimum eccentricity. Disconnected graphs use finite distances only."""
    G = graph_of(question)
    best = None
    chosen = set()
    for source in G.nodes():
        distances = nx.single_source_shortest_path_length(G, source)
        if len(distances) != G.number_of_nodes():
            ecc = None
        else:
            ecc = max(distances.values()) if distances else 0
        if ecc is None:
            continue
        if best is None or ecc < best:
            best = ecc
            chosen = {source}
        elif ecc == best:
            chosen.add(source)
    return chosen


def peripheral(question):
    """Vertices whose eccentricity equals the diameter."""
    G = graph_of(question)
    ecc = {}
    for source in G.nodes():
        distances = nx.single_source_shortest_path_length(G, source)
        if len(distances) != G.number_of_nodes():
            continue
        ecc[source] = max(distances.values()) if distances else 0
    if not ecc:
        return set()
    diameter = max(ecc.values())
    return {node for node, value in ecc.items() if value == diameter}


def marked_part(question):
    G = graph_of(question)
    source = question["marked"][0] if question.get("marked") else "a"
    color = nx.bipartite.color(G)
    side = color[source]
    return {node for node, value in color.items() if value == side}


def farthest(question):
    G = graph_of(question)
    source = question["marked"][0]
    distances = nx.single_source_shortest_path_length(G, source)
    top = max(distances.values())
    return {node for node, distance in distances.items() if distance == top}


def cut_pair_edges(question):
    """Edges that lie on every path between the two marked vertices."""
    G = graph_of(question)
    left, right = question["marked"]
    good = set()
    for edge in question["graph"]["edges"]:
        if edge["u"] == edge["v"]:
            continue
        H = G.copy()
        if H.has_edge(edge["u"], edge["v"]):
            H.remove_edge(edge["u"], edge["v"])
        if not nx.has_path(H, left, right):
            good.add(edge["id"])
    return good


def graceful_longest(question):
    scored = []
    for edge in question["graph"]["edges"]:
        gap = abs(int(edge["u"]) - int(edge["v"]))
        scored.append((gap, edge["id"]))
    longest = max(gap for gap, _ in scored)
    return {eid for gap, eid in scored if gap == longest}


def tutte_violators(question):
    """Vertices v with o(G - v) > 1."""
    G = graph_of(question)
    bad = set()
    for vertex in list(G.nodes()):
        H = G.copy()
        H.remove_node(vertex)
        odd = 0
        for component in nx.connected_components(H):
            if len(component) % 2 == 1:
                odd += 1
        if odd > 1:
            bad.add(vertex)
    return bad


def odd_component_vertices(question):
    """Vertices that lie in an odd component of G - S, where S is marked."""
    G = graph_of(question)
    forbidden = set(question["marked"])
    H = G.copy()
    H.remove_nodes_from(forbidden)
    chosen = set()
    for component in nx.connected_components(H):
        if len(component) % 2 == 1:
            chosen.update(component)
    return chosen


def _covers(G):
    nodes = list(G.nodes())
    edges = list(G.edges())
    best = len(nodes)
    covers = []
    loops = {u for u, v in edges if u == v}
    ordinary = [(u, v) for u, v in edges if u != v]
    for mask in range(1 << len(nodes)):
        chosen = {nodes[i] for i in range(len(nodes)) if mask >> i & 1}
        if not loops <= chosen:
            continue
        if any(u not in chosen and v not in chosen for u, v in ordinary):
            continue
        size = len(chosen)
        if size < best:
            best = size
            covers = [chosen]
        elif size == best:
            covers.append(chosen)
    return covers


def cover_intersection(question):
    covers = _covers(graph_of(question))
    if not covers:
        return set()
    common = set.intersection(*covers)
    return common


def matching_edges(question):
    G = graph_of(question)
    alpha = matching_number(G)
    good = set()
    for edge in question["graph"]["edges"]:
        if edge["u"] == edge["v"]:
            continue
        H = G.copy()
        H.remove_nodes_from([edge["u"], edge["v"]])
        if matching_number(H) + 1 == alpha:
            good.add(edge["id"])
    return good


def two_factor_edges(question):
    G = graph_of(question)
    edges = [edge for edge in question["graph"]["edges"] if edge["u"] != edge["v"]]
    good = set()
    count = len(edges)
    if count > 16:
        raise ValueError("two-factor enumeration is limited to 16 edges")
    nodes = list(G.nodes())
    for mask in range(1 << count):
        chosen = [edges[i] for i in range(count) if mask >> i & 1]
        if len(chosen) != len(nodes):
            continue
        H = nx.Graph()
        H.add_nodes_from(nodes)
        for edge in chosen:
            H.add_edge(edge["u"], edge["v"])
        if any(degree != 2 for _, degree in H.degree()):
            continue
        if all(
            len(component) >= 3
            for component in nx.connected_components(H)
        ):
            for edge in chosen:
                good.add(edge["id"])
    return good


def _nodes(question):
    return [vertex["id"] for vertex in question["graph"]["vertices"]]


def _edges(question):
    return question["graph"]["edges"]


def _undirected(question):
    G = nx.Graph()
    G.add_nodes_from(_nodes(question))
    for edge in _edges(question):
        G.add_edge(edge["u"], edge["v"], eid=edge["id"])
    return G


def _directed(question):
    G = nx.DiGraph()
    G.add_nodes_from(_nodes(question))
    for edge in _edges(question):
        G.add_edge(edge["u"], edge["v"], eid=edge["id"])
    return G


def _unique(found, what):
    unique = set(found)
    if len(unique) != 1:
        raise ValueError(f"{what} is not unique ({len(unique)})")
    return set(next(iter(unique)))


def minimum_edge_cut(question):
    """Edges of the unique minimum edge cut."""
    G = _undirected(question)
    nodes = list(G.nodes())
    winners = []
    best = None
    for mask in range(1, (1 << len(nodes)) - 1):
        side = {nodes[i] for i in range(len(nodes)) if mask >> i & 1}
        chosen = frozenset(
            edge["id"]
            for edge in _edges(question)
            if (edge["u"] in side) != (edge["v"] in side)
        )
        size = len(chosen)
        if best is None or size < best:
            best = size
            winners = [chosen]
        elif size == best:
            winners.append(chosen)
    if best == 0:
        raise ValueError("minimum edge cut is empty")
    return _unique(winners, "minimum edge cut")


def large_block_vertices(question):
    """Vertices that lie in a block on at least three vertices."""
    chosen = set()
    for component in nx.biconnected_components(_undirected(question)):
        if len(component) >= 3:
            chosen.update(component)
    return chosen


def neighbor_separator(question):
    """Neighbors of the marked vertex, checked to be a minimum separating set."""
    G = _undirected(question)
    vertex = question["marked"][0]
    neighbors = set(G.neighbors(vertex))
    if not neighbors:
        raise ValueError("marked vertex is isolated")
    remain = G.copy()
    remain.remove_nodes_from(neighbors)
    if remain.number_of_nodes() < 2 or nx.is_connected(remain):
        raise ValueError("neighborhood does not separate")
    if len(neighbors) != nx.node_connectivity(G):
        raise ValueError("neighborhood is not a minimum separating set")
    return neighbors


def _simple_paths(G, source, target):
    paths = []

    def walk(node, seen, trail):
        if node == target:
            paths.append(list(trail))
            return
        for nbr in G.neighbors(node):
            if nbr in seen:
                continue
            seen.add(nbr)
            trail.append(nbr)
            walk(nbr, seen, trail)
            trail.pop()
            seen.remove(nbr)

    walk(source, {source}, [source])
    return paths


def disjoint_path_edges(question):
    """Edges used by the unique maximum set of internally disjoint x,y-paths."""
    G = _undirected(question)
    source, target = question["marked"]
    paths = _simple_paths(G, source, target)
    indexed = []
    for path in paths:
        internals = set(path[1:-1])
        eids = []
        for left, right in zip(path, path[1:]):
            eids.append(G.edges[left, right]["eid"])
        indexed.append((internals, frozenset(eids)))
    best = []

    def pack(start, used, chosen):
        if start == len(indexed):
            best.append(frozenset(chosen))
            return
        pack(start + 1, used, chosen)
        internals, eids = indexed[start]
        if internals.isdisjoint(used):
            chosen.append(eids)
            pack(start + 1, used | internals, chosen)
            chosen.pop()

    if len(indexed) > 16:
        raise ValueError("too many paths to pack")
    pack(0, set(), [])
    if not best:
        raise ValueError("no path")
    width = max(len(packing) for packing in best)
    winners = [packing for packing in best if len(packing) == width]
    unique = _unique(winners, "maximum internally disjoint packing")
    return set().union(*unique)


def local_vertex_cut(question):
    """The unique minimum x,y-cut. The marked vertices are nonadjacent."""
    G = _undirected(question)
    source, target = question["marked"]
    if G.has_edge(source, target):
        raise ValueError("local connectivity is undefined on an edge")
    others = [node for node in G.nodes() if node not in (source, target)]
    winners = []
    best = None
    for mask in range(1 << len(others)):
        side = {others[i] for i in range(len(others)) if mask >> i & 1}
        remain = G.copy()
        remain.remove_nodes_from(side)
        if not nx.has_path(remain, source, target):
            if best is None or len(side) < best:
                best = len(side)
                winners = [frozenset(side)]
            elif len(side) == best:
                winners.append(frozenset(side))
    return _unique(winners, "x,y-cut")


def local_edge_cut(question):
    """Edges of the unique minimum x,y-edge-cut."""
    G = _undirected(question)
    source, target = question["marked"]
    edges = [edge for edge in _edges(question) if edge["u"] != edge["v"]]
    if len(edges) > 16:
        raise ValueError("local edge cut is limited to 16 edges")
    winners = []
    best = None
    for mask in range(1 << len(edges)):
        killed = {edges[i]["id"] for i in range(len(edges)) if mask >> i & 1}
        remain = G.copy()
        for edge in edges:
            if edge["id"] in killed and remain.has_edge(edge["u"], edge["v"]):
                remain.remove_edge(edge["u"], edge["v"])
        if not nx.has_path(remain, source, target):
            if best is None or len(killed) < best:
                best = len(killed)
                winners = [frozenset(killed)]
            elif len(killed) == best:
                winners.append(frozenset(killed))
    return _unique(winners, "x,y-edge-cut")


def ear_edges(question):
    """Edges of the unique shortest ear outside the built subgraph."""
    built = set(question.get("built") or [])
    edges = _edges(question)
    directed = any(edge.get("directed") for edge in edges)
    present = {edge["id"] for edge in edges}
    if not built or not built <= present:
        raise ValueError("built edges are missing")
    host = set()
    for edge in edges:
        if edge["id"] in built:
            host.add(edge["u"])
            host.add(edge["v"])
    by_tail = {}
    for edge in edges:
        if edge["id"] in built:
            continue
        by_tail.setdefault(edge["u"], []).append(edge)
        if not directed:
            by_tail.setdefault(edge["v"], []).append(edge)
    found = []

    def walk_from(node, trail, seen, origin):
        for edge in by_tail.get(node, []):
            if any(edge["id"] == step for step, _end in trail):
                continue
            if directed and edge["u"] != node:
                continue
            nxt = edge["v"] if edge["u"] == node else edge["u"]
            steps = trail + [(edge["id"], nxt)]
            if nxt in host:
                if nxt == origin:
                    if len(steps) >= 2:
                        found.append(frozenset(step for step, _end in steps))
                    continue
                if nxt not in seen:
                    found.append(frozenset(step for step, _end in steps))
                continue
            if nxt in seen:
                continue
            walk_from(nxt, steps, seen | {nxt}, origin)

    for start in sorted(host):
        walk_from(start, [], {start}, start)
    if not found:
        raise ValueError("no ear")
    shortest = min(len(ear) for ear in found)
    return _unique([ear for ear in found if len(ear) == shortest], "shortest ear")


def fan_edges(question):
    """Edges of the x,U-fan formed by the direct edges from x into U."""
    source = question["marked"][0]
    targets = set(question["marked"][1:])
    chosen = set()
    seen = set()
    for edge in _edges(question):
        ends = {edge["u"], edge["v"]}
        if source in ends and len(ends & targets) == 1:
            other = next(iter(ends - {source}))
            if other in seen:
                raise ValueError("fan reuses a vertex of U")
            seen.add(other)
            chosen.add(edge["id"])
    if seen != targets:
        raise ValueError("fan does not meet every marked vertex of U")
    return chosen


def _flow_ok(question):
    source, sink = question["marked"]
    edges = _edges(question)
    incoming = {node: 0 for node in _nodes(question)}
    outgoing = {node: 0 for node in _nodes(question)}
    for edge in edges:
        if not edge.get("directed"):
            raise ValueError("flow edge is undirected")
        flow = edge["flow"]
        capacity = edge["capacity"]
        if flow < 0 or capacity < 0 or flow > capacity:
            raise ValueError("flow violates capacity")
        outgoing[edge["u"]] += flow
        incoming[edge["v"]] += flow
    for node in incoming:
        if node in (source, sink):
            continue
        if abs(incoming[node] - outgoing[node]) > 1e-9:
            raise ValueError(f"conservation fails at {node}")
    return source, sink


def saturated_edges(question):
    _flow_ok(question)
    return {
        edge["id"]
        for edge in _edges(question)
        if edge["capacity"] > 0 and edge["flow"] == edge["capacity"]
    }


def _augmenting_paths(question):
    source, sink = _flow_ok(question)
    adj = {node: [] for node in _nodes(question)}
    for edge in _edges(question):
        if edge["flow"] < edge["capacity"]:
            adj[edge["u"]].append((edge["v"], edge["id"], False))
        if edge["flow"] > 0:
            adj[edge["v"]].append((edge["u"], edge["id"], True))
    paths = []

    def walk(node, seen, trail):
        if node == sink:
            paths.append(list(trail))
            return
        for nxt, eid, backward in adj[node]:
            if nxt in seen:
                continue
            seen.add(nxt)
            trail.append((eid, backward))
            walk(nxt, seen, trail)
            trail.pop()
            seen.remove(nxt)

    walk(source, {source}, [])
    return paths


def augmenting_edges(question):
    paths = _augmenting_paths(question)
    if len(paths) != 1:
        raise ValueError(f"{len(paths)} augmenting paths")
    return {eid for eid, _backward in paths[0]}


def backward_edges(question):
    paths = _augmenting_paths(question)
    if len(paths) != 1:
        raise ValueError(f"{len(paths)} augmenting paths")
    chosen = {eid for eid, backward in paths[0] if backward}
    if not chosen:
        raise ValueError("augmenting path has no backward edge")
    return chosen


def min_st_cut_edges(question):
    """Edges leaving the source side of the unique minimum source/sink cut."""
    source, sink = question["marked"]
    _flow_ok(question)
    others = [node for node in _nodes(question) if node not in (source, sink)]
    winners = []
    best = None
    for mask in range(1 << len(others)):
        side = {source}
        for index, node in enumerate(others):
            if mask >> index & 1:
                side.add(node)
        leaving = []
        capacity = 0
        for edge in _edges(question):
            if edge["u"] in side and edge["v"] not in side:
                leaving.append(edge["id"])
                capacity += edge["capacity"]
        key = frozenset(leaving)
        if best is None or capacity < best:
            best = capacity
            winners = [key]
        elif capacity == best:
            winners.append(key)
    return _unique(winners, "minimum source/sink cut")


def source_shore(question):
    """Vertices on the source side of the unique minimum source/sink cut."""
    source, sink = question["marked"]
    _flow_ok(question)
    others = [node for node in _nodes(question) if node not in (source, sink)]
    winners = []
    best = None
    for mask in range(1 << len(others)):
        side = {source}
        for index, node in enumerate(others):
            if mask >> index & 1:
                side.add(node)
        capacity = 0
        for edge in _edges(question):
            if edge["u"] in side and edge["v"] not in side:
                capacity += edge["capacity"]
        if best is None or capacity < best:
            best = capacity
            winners = [frozenset(side)]
        elif capacity == best:
            winners.append(frozenset(side))
    return _unique(winners, "source shore")


def eliminating_teams(question):
    """Team vertices of the unique set Z that violates the baseball inequality."""
    source, sink = question["marked"]
    edges = _edges(question)
    slack = {}
    for edge in edges:
        if edge["u"] == source:
            slack[edge["v"]] = edge["capacity"]
    pairs = {}
    for edge in edges:
        if edge["v"] == sink:
            pairs[edge["u"]] = {"games": edge["capacity"], "teams": set()}
    for edge in edges:
        if edge["v"] in pairs and edge["u"] in slack:
            pairs[edge["v"]]["teams"].add(edge["u"])
    teams = list(slack)
    violators = []
    count = len(teams)
    for mask in range(1, 1 << count):
        group = {teams[i] for i in range(count) if mask >> i & 1}
        games = 0
        for pair in pairs.values():
            if pair["teams"] and pair["teams"] <= group:
                games += pair["games"]
        if sum(slack[team] for team in group) < games:
            violators.append(frozenset(group))
    return _unique(violators, "eliminating set")


def digraph_separating_set(question):
    """The unique minimum vertex set whose deletion destroys strong connectivity."""
    graph = _directed(question)
    nodes = list(graph.nodes())
    winners = []
    best = None
    for mask in range(1 << len(nodes)):
        side = {nodes[i] for i in range(len(nodes)) if mask >> i & 1}
        remain = graph.copy()
        remain.remove_nodes_from(side)
        broken = remain.number_of_nodes() <= 1 or not nx.is_strongly_connected(remain)
        if not broken:
            continue
        if best is None or len(side) < best:
            best = len(side)
            winners = [frozenset(side)]
        elif len(side) == best:
            winners.append(frozenset(side))
    if best == 0:
        raise ValueError("digraph is already not strong")
    return _unique(winners, "digraph separating set")


def chromatic_number(graph):
    """Exact chromatic number for graphs on at most 12 vertices."""
    nodes = list(graph.nodes())
    count = len(nodes)
    if count > 12:
        raise ValueError("chromatic number is limited to 12 vertices")
    if count == 0:
        return 0
    adjacency = {node: set(graph.neighbors(node)) for node in nodes}
    order = sorted(nodes, key=lambda node: len(adjacency[node]), reverse=True)

    def colorable(colors):
        assignment = {}

        def paint(index):
            if index == count:
                return True
            vertex = order[index]
            used = {assignment[other] for other in adjacency[vertex] if other in assignment}
            for color in range(colors):
                if color not in used:
                    assignment[vertex] = color
                    if paint(index + 1):
                        return True
                    del assignment[vertex]
            return False

        return paint(0)

    low, high = 1, count
    while low < high:
        mid = (low + high) // 2
        if colorable(mid):
            high = mid
        else:
            low = mid + 1
    return low


def _maximal_cliques(graph):
    nodes = list(graph.nodes())
    found = []

    def search(candidates, chosen):
        if not candidates:
            found.append(set(chosen))
            return
        pivot = candidates[0]
        neighbors = set(graph.neighbors(pivot))
        search([node for node in candidates if node != pivot and node in neighbors], chosen + [pivot])
        search([node for node in candidates if node != pivot], chosen)

    search(nodes, [])
    if not found:
        return []
    width = max(len(clique) for clique in found)
    return [clique for clique in found if len(clique) == width]


def maximum_clique(question):
    """Vertices of the unique maximum clique."""
    winners = _maximal_cliques(_undirected(question))
    return _unique([frozenset(clique) for clique in winners], "maximum clique")


def maximum_independent(question):
    """Vertices of the unique maximum independent set."""
    graph = _undirected(question)
    complement = nx.complement(graph)
    winners = _maximal_cliques(complement)
    return _unique([frozenset(clique) for clique in winners], "maximum independent set")


def _induced_cycles(graph, minimum):
    import itertools

    nodes = list(graph.nodes())
    found = []
    for size in range(minimum, len(nodes) + 1):
        for group in itertools.combinations(nodes, size):
            piece = graph.subgraph(group)
            if piece.number_of_edges() != size:
                continue
            if any(degree != 2 for _, degree in piece.degree()):
                continue
            if nx.is_connected(piece):
                found.append(frozenset(group))
    return found


def odd_cycle_vertices(question):
    """Vertices of the unique induced odd cycle."""
    cycles = [cycle for cycle in _induced_cycles(_undirected(question), 3) if len(cycle) % 2 == 1]
    return _unique(cycles, "induced odd cycle")


def chordless_cycle_vertices(question):
    """Vertices of the unique induced cycle of length at least 4."""
    cycles = _induced_cycles(_undirected(question), 4)
    return _unique(cycles, "chordless cycle")


def critical_vertices(question):
    """Vertices of the unique chi-critical induced subgraph."""
    import itertools

    graph = _undirected(question)
    target = chromatic_number(graph)
    nodes = list(graph.nodes())
    winners = []
    for size in range(target, len(nodes) + 1):
        for group in itertools.combinations(nodes, size):
            chosen = set(group)
            if any(earlier < chosen for earlier in winners):
                continue
            piece = graph.subgraph(group)
            if chromatic_number(piece) != target:
                continue
            winners.append(chosen)
        if winners:
            break
    return _unique([frozenset(group) for group in winners], "critical subgraph")


def greedy_highest(question):
    """Vertices that receive the largest color when greedy coloring reads vertices by increasing x, then y."""
    graph = _undirected(question)
    ordered = sorted(question["graph"]["vertices"], key=lambda vertex: (vertex["x"], vertex["y"], vertex["id"]))
    color = {}
    for vertex in ordered:
        used = {color[other] for other in graph.neighbors(vertex["id"]) if other in color}
        shade = 1
        while shade in used:
            shade += 1
        color[vertex["id"]] = shade
    top = max(color.values())
    return {vertex for vertex, shade in color.items() if shade == top}


def longest_dipath_edges(question):
    """Edges of the unique longest directed path."""
    outgoing = {}
    incoming_count = {node: 0 for node in _nodes(question)}
    for edge in _edges(question):
        if not edge.get("directed"):
            raise ValueError("longest path needs a directed edge")
        outgoing.setdefault(edge["u"], []).append(edge)
        incoming_count[edge["v"]] = incoming_count.get(edge["v"], 0) + 1
    found = []

    def walk(node, seen_vertices, trail):
        grew = False
        for edge in outgoing.get(node, []):
            if edge["v"] in seen_vertices:
                continue
            grew = True
            walk(edge["v"], seen_vertices | {edge["v"]}, trail + [edge["id"]])
        if not grew and trail:
            found.append(frozenset(trail))

    for start in _nodes(question):
        walk(start, {start}, [])
    if not found:
        raise ValueError("no directed path")
    longest = max(len(path) for path in found)
    return _unique([path for path in found if len(path) == longest], "longest directed path")


def simplicial_vertices(question):
    """Vertices whose neighborhoods are cliques."""
    graph = _undirected(question)
    chosen = set()
    for vertex in graph.nodes():
        neighbors = list(graph.neighbors(vertex))
        if all(graph.has_edge(neighbors[i], neighbors[j]) for i in range(len(neighbors)) for j in range(i + 1, len(neighbors))):
            chosen.add(vertex)
    return chosen


def chord_edges(question):
    """Edges outside the built cycle. They are the chords."""
    built = set(question.get("built") or [])
    edges = _edges(question)
    present = {edge["id"] for edge in edges}
    if not built or not built <= present:
        raise ValueError("built cycle is missing")
    return {edge["id"] for edge in edges if edge["id"] not in built}


def next_simplicial(question):
    """The unique simplicial vertex that remains after the marked vertices are deleted."""
    graph = _undirected(question)
    graph.remove_nodes_from(question.get("marked") or [])
    probe = {
        "graph": {
            "vertices": [{"id": node, "x": index * 80, "y": 0} for index, node in enumerate(graph.nodes())],
            "edges": [{"id": f"{u}-{v}", "u": u, "v": v} for u, v in graph.edges()],
        }
    }
    chosen = simplicial_vertices(probe)
    if len(chosen) != 1:
        raise ValueError(f"remaining simplicial vertices are not unique: {sorted(chosen)}")
    return chosen


def far_simplicial(question):
    """The unique simplicial vertex at maximum distance from the marked vertex."""
    graph = _undirected(question)
    source = question["marked"][0]
    distances = nx.single_source_shortest_path_length(graph, source)
    if len(distances) != graph.number_of_nodes():
        raise ValueError("the marked vertex does not reach every vertex")
    farthest = max(distances.values())
    pool = {node for node, distance in distances.items() if distance == farthest}
    probe = {
        "graph": {
            "vertices": [{"id": node, "x": index * 80, "y": 0} for index, node in enumerate(graph.nodes())],
            "edges": [{"id": f"{left}-{right}", "u": left, "v": right} for left, right in graph.edges()],
        }
    }
    simplicial = simplicial_vertices(probe)
    chosen = pool & simplicial
    if len(chosen) != 1:
        raise ValueError(f"far simplicial vertices are not unique: {sorted(chosen)}")
    return chosen


def mycielski_added(question):
    """Copy vertices and the apex, when exactly one vertex has an independent neighborhood of size (n-1)/2."""
    import itertools

    graph = _undirected(question)
    count = graph.number_of_nodes()
    if count % 2 != 1 or count < 5:
        raise ValueError("Mycielski graphs have odd order at least 5")
    half = (count - 1) // 2
    found = []
    for apex in graph.nodes():
        copies = set(graph.neighbors(apex))
        if len(copies) != half:
            continue
        if any(graph.has_edge(left, right) for left, right in itertools.combinations(copies, 2)):
            continue
        original = set(graph.nodes()) - copies - {apex}
        if any(not set(graph.neighbors(copy)) - {apex} <= original for copy in copies):
            continue
        found.append(frozenset(copies | {apex}))
    return _unique(found, "Mycielski vertices")


def largest_partite_set(question):
    """The unique largest part of a complete multipartite graph."""
    graph = _undirected(question)
    complement = nx.complement(graph)
    parts = []
    for component in nx.connected_components(complement):
        block = complement.subgraph(component)
        size = len(component)
        if block.number_of_edges() != size * (size - 1) // 2:
            raise ValueError("not complete multipartite")
        parts.append(frozenset(component))
    if not parts:
        raise ValueError("no parts")
    width = max(len(part) for part in parts)
    return _unique([part for part in parts if len(part) == width], "largest part")


def lobe_vertices(question):
    """Vertices of the unique largest S-lobe. The marked vertices are S."""
    graph = _undirected(question)
    shore = set(question["marked"])
    remain = graph.copy()
    remain.remove_nodes_from(shore)
    components = list(nx.connected_components(remain))
    if not components:
        raise ValueError("S leaves no component")
    width = max(len(component) for component in components)
    return _unique([frozenset(component | shore) for component in components if len(component) == width], "S-lobe")


def branch_vertices(question):
    """Vertices of degree at least 3. In a pure K4-subdivision these are the branch vertices."""
    graph = _undirected(question)
    return {vertex for vertex, degree in graph.degree() if degree >= 3}


def incident_min_cut(question):
    """Edges at the marked vertex, checked to be a minimum edge cut."""
    vertex = question["marked"][0]
    graph = _undirected(question)
    star = {edge["id"] for edge in _edges(question) if vertex in (edge["u"], edge["v"])}
    if not star:
        raise ValueError("marked vertex is isolated")
    if len(star) != nx.edge_connectivity(graph):
        raise ValueError("the star is not a minimum edge cut")
    remain = graph.copy()
    for edge in _edges(question):
        if edge["id"] in star and remain.has_edge(edge["u"], edge["v"]):
            remain.remove_edge(edge["u"], edge["v"])
    if nx.is_connected(remain):
        raise ValueError("the star does not disconnect the graph")
    return star


def _plane_graph(question):
    return question["graph"]["vertices"], question["graph"]["edges"]


def length_four_face(question):
    """The unique face whose boundary walk has length 4."""
    from quiz_mode.tools.planar import trace_faces

    faces = [face for face in trace_faces(*_plane_graph(question)) if face["length"] == 4]
    return _unique([frozenset([face["id"]]) for face in faces], "length-4 face")


def outer_face_id(question):
    """The unique unbounded face."""
    from quiz_mode.tools.planar import trace_faces

    faces = [face for face in trace_faces(*_plane_graph(question)) if face["outer"]]
    return _unique([frozenset([face["id"]]) for face in faces], "outer face")


def marked_point_face(question):
    """The face that contains the first marked point."""
    from quiz_mode.tools.planar import face_containing

    point = question["points"][0]
    face = face_containing(*_plane_graph(question), (point["x"], point["y"]))
    return {face["id"]}


def interior_points(question):
    """Marked points that lie in the unique bounded face of a cycle."""
    from quiz_mode.tools.planar import face_containing, trace_faces

    vertices, edges = _plane_graph(question)
    bounded = [face for face in trace_faces(vertices, edges) if not face["outer"]]
    if len(bounded) != 1:
        raise ValueError("inside/outside questions use a single cycle")
    chosen = set()
    for point in question["points"]:
        face = face_containing(vertices, edges, (point["x"], point["y"]))
        if face["id"] == bounded[0]["id"]:
            chosen.add(point["id"])
    if not chosen or len(chosen) == len(question["points"]):
        raise ValueError("interior points must be a proper subset")
    return chosen


def odd_bounded_face(question):
    """The unique bounded face of odd length."""
    from quiz_mode.tools.planar import trace_faces

    faces = [
        face
        for face in trace_faces(*_plane_graph(question))
        if not face["outer"] and face["length"] % 2 == 1
    ]
    return _unique([frozenset([face["id"]]) for face in faces], "odd bounded face")


def plane_bridges(question):
    """Cut-edges of a plane graph. Each becomes a loop in the dual."""
    return bridges(question)


def _label_edges(question):
    edges = _edges(question)
    if any("label" not in edge for edge in edges):
        raise ValueError("edge coloring questions need a label on every edge")
    return edges


def singleton_color(question):
    """Edges of the unique color that is used once."""
    from collections import Counter

    edges = _label_edges(question)
    counts = Counter(edge["label"] for edge in edges)
    singles = [label for label, count in counts.items() if count == 1]
    if len(singles) != 1:
        raise ValueError("the single-use color is not unique")
    return {edge["id"] for edge in edges if edge["label"] == singles[0]}


def conflicting_colors(question):
    """Edges that share a vertex with another edge of the same color."""
    edges = _label_edges(question)
    by_vertex = {}
    for edge in edges:
        by_vertex.setdefault(edge["u"], []).append(edge)
        by_vertex.setdefault(edge["v"], []).append(edge)
    chosen = set()
    for group in by_vertex.values():
        by_label = {}
        for edge in group:
            by_label.setdefault(edge["label"], []).append(edge)
        for group_edges in by_label.values():
            if len(group_edges) >= 2:
                chosen.update(edge["id"] for edge in group_edges)
    if not chosen:
        raise ValueError("the coloring is proper")
    return chosen


def marked_color_class(question):
    """Every edge of the color on the edge joining the two marked vertices."""
    left, right = question["marked"]
    edges = _label_edges(question)
    bridge = [edge for edge in edges if {edge["u"], edge["v"]} == {left, right}]
    if len(bridge) != 1:
        raise ValueError("the marked vertices do not determine one edge")
    label = bridge[0]["label"]
    return {edge["id"] for edge in edges if edge["label"] == label}


def missing_color_vertex(question):
    """The unique vertex that misses the most colors."""
    edges = _label_edges(question)
    palette = {edge["label"] for edge in edges}
    seen = {vertex: set() for vertex in _nodes(question)}
    for edge in edges:
        seen[edge["u"]].add(edge["label"])
        seen[edge["v"]].add(edge["label"])
    deficit = {vertex: len(palette - colors) for vertex, colors in seen.items()}
    worst = max(deficit.values())
    chosen = {vertex for vertex, count in deficit.items() if count == worst}
    if len(chosen) != 1:
        raise ValueError(f"vertices missing the most colors: {sorted(chosen)}")
    return chosen


def split_matching(question):
    """The unique perfect matching whose deletion leaves two equal components."""
    graph = _undirected(question)
    nodes = list(graph.nodes())
    if len(nodes) > 12 or len(nodes) % 2:
        raise ValueError("split matching needs an even order of at most 12")
    found = []

    def search(remain, chosen):
        if not remain:
            reduced = graph.copy()
            reduced.remove_edges_from(chosen)
            parts = list(nx.connected_components(reduced))
            if len(parts) == 2 and len(parts[0]) == len(parts[1]):
                side = parts[0]
                if all((left in side) != (right in side) for left, right in chosen):
                    found.append(frozenset(tuple(sorted(pair)) for pair in chosen))
            return
        vertex = min(remain)
        for other in sorted(node for node in graph.neighbors(vertex) if node in remain):
            search(remain - {vertex, other}, chosen + [(vertex, other)])

    search(set(nodes), [])
    winners = _unique(found, "splitting matching")
    ids = set()
    for edge in _edges(question):
        pair = tuple(sorted((edge["u"], edge["v"])))
        if pair in winners:
            ids.add(edge["id"])
    if len(ids) != len(winners):
        raise ValueError("a matching edge is missing from the drawing")
    return ids


def alternating_edges(question):
    """Edges of the two colors on the marked vertex, in its component of those colors."""
    edges = _label_edges(question)
    vertex = question["marked"][0]
    incident = [edge for edge in edges if vertex in (edge["u"], edge["v"])]
    labels = {edge["label"] for edge in incident}
    if len(labels) != 2:
        raise ValueError("the marked vertex must see exactly two colors")
    chosen = {edge["id"] for edge in edges if edge["label"] in labels}
    graph = _undirected(question)
    keep = [edge for edge in edges if edge["id"] in chosen]
    reduced = nx.Graph()
    reduced.add_nodes_from(graph.nodes())
    reduced.add_edges_from((edge["u"], edge["v"]) for edge in keep)
    component = nx.node_connected_component(reduced, vertex)
    return {edge["id"] for edge in keep if edge["u"] in component and edge["v"] in component}


def violating_separator(question):
    """The unique inclusion-minimal vertex set S with c(G-S) > |S|."""
    import itertools

    graph = _undirected(question)
    nodes = list(graph.nodes())
    if len(nodes) > 12:
        raise ValueError("separator search is limited to 12 vertices")
    winners = []
    for size in range(1, len(nodes)):
        for group in itertools.combinations(nodes, size):
            chosen = set(group)
            if any(earlier < chosen for earlier in winners):
                continue
            remain = graph.copy()
            remain.remove_nodes_from(chosen)
            if remain.number_of_nodes() == 0:
                continue
            if nx.number_connected_components(remain) > size:
                winners.append(chosen)
        if winners:
            break
    return _unique([frozenset(group) for group in winners], "violating set")


def degree_two_edges(question):
    """Edges incident to a degree-2 vertex."""
    graph = _undirected(question)
    low = {vertex for vertex, degree in graph.degree() if degree == 2}
    if not low:
        raise ValueError("no degree-2 vertex")
    return {edge["id"] for edge in _edges(question) if edge["u"] in low or edge["v"] in low}


def ore_pair(question):
    """The unique nonadjacent pair whose degrees sum to at least n."""
    import itertools

    graph = _undirected(question)
    order = graph.order()
    winners = []
    for left, right in itertools.combinations(graph.nodes(), 2):
        if graph.has_edge(left, right):
            continue
        if graph.degree(left) + graph.degree(right) >= order:
            winners.append(frozenset((left, right)))
    return _unique(winners, "Ore pair")


def off_cycle_edges(question):
    """Edges that lie on no Hamiltonian cycle."""
    import itertools

    graph = _undirected(question)
    nodes = list(graph.nodes())
    if len(nodes) > 10:
        raise ValueError("Hamilton search is limited to 10 vertices")
    start = nodes[0]
    cycles = []

    def walk(path, used):
        if len(path) == len(nodes):
            if graph.has_edge(path[-1], path[0]):
                cycles.append(path[:])
            return
        for nxt in graph.neighbors(path[-1]):
            if nxt not in used:
                path.append(nxt)
                used.add(nxt)
                walk(path, used)
                used.remove(nxt)
                path.pop()

    walk([start], {start})
    if not cycles:
        raise ValueError("the graph is not Hamiltonian")
    used_edges = set()
    for path in cycles:
        for index, vertex in enumerate(path):
            used_edges.add(tuple(sorted((vertex, path[(index + 1) % len(path)]))))
    return {
        edge["id"]
        for edge in _edges(question)
        if tuple(sorted((edge["u"], edge["v"]))) not in used_edges
    }


def closure_edges(question):
    """Edges the Hamiltonian closure adds to the built subgraph."""
    import itertools

    built = set(question["built"])
    edges = _edges(question)
    base = nx.Graph()
    base.add_nodes_from(_nodes(question))
    for edge in edges:
        if edge["id"] in built:
            base.add_edge(edge["u"], edge["v"])
    order = base.order()
    changed = True
    while changed:
        changed = False
        for left, right in itertools.combinations(list(base.nodes()), 2):
            if base.has_edge(left, right):
                continue
            if base.degree(left) + base.degree(right) >= order:
                base.add_edge(left, right)
                changed = True
    added = set()
    for edge in edges:
        pair = (edge["u"], edge["v"])
        if edge["id"] in built:
            continue
        if not base.has_edge(*pair):
            raise ValueError(f"edge {edge['id']} is outside the closure")
        added.add(edge["id"])
    if not added:
        raise ValueError("the closure adds no edge")
    return added


def low_degree_vertex(question):
    """The unique vertex of minimum degree."""
    graph = _undirected(question)
    smallest = min(degree for _, degree in graph.degree())
    chosen = {vertex for vertex, degree in graph.degree() if degree == smallest}
    if len(chosen) != 1:
        raise ValueError(f"minimum degree is not unique: {sorted(chosen)}")
    return chosen


CHECKERS = {
    "Cut-edge": bridges,
    "Leaf": leaves,
    "Non-bridge edge": nonbridges,
    "Centre": centre,
    "Peripheral vertex": peripheral,
    "Partite set": marked_part,
    "Cut-vertex": articulation_points,
    "Maximum degree": max_degree_vertices,
    "Minimum degree": min_degree_vertices,
    "Isolated vertex": isolated,
    "Odd degree": odd_degree,
    "Odd vertex": odd_degree,
    "Loop": loops,
    "Longest difference": graceful_longest,
    "Farthest vertex": farthest,
    "Path-cut edge": cut_pair_edges,
    "Tutte vertex": tutte_violators,
    "Odd component": odd_component_vertices,
    "Vertex cover": cover_intersection,
    "Matching edge": matching_edges,
    "Two-factor edge": two_factor_edges,
    "Bridge of a tree": bridges,
    "Prufer leaf": leaves,
    "Minimum edge cut": minimum_edge_cut,
    "Block vertex": large_block_vertices,
    "Neighbor cut": neighbor_separator,
    "Disjoint path": disjoint_path_edges,
    "Local cut": local_vertex_cut,
    "Local edge cut": local_edge_cut,
    "Ear edge": ear_edges,
    "Fan edge": fan_edges,
    "Saturated edge": saturated_edges,
    "Augmenting edge": augmenting_edges,
    "Backward edge": backward_edges,
    "Min cut edge": min_st_cut_edges,
    "Source shore": source_shore,
    "Eliminating set": eliminating_teams,
    "Digraph cut": digraph_separating_set,
    "Bond edge": minimum_edge_cut,
    "Maximum clique": maximum_clique,
    "Maximum independent set": maximum_independent,
    "Induced odd cycle": odd_cycle_vertices,
    "Critical subgraph": critical_vertices,
    "Greedy vertex": greedy_highest,
    "Directed path": longest_dipath_edges,
    "Simplicial vertex": simplicial_vertices,
    "Chord": chord_edges,
    "Next simplicial": next_simplicial,
    "Far simplicial": far_simplicial,
    "Mycielski vertex": mycielski_added,
    "Partite set large": largest_partite_set,
    "S-lobe": lobe_vertices,
    "Branch vertex": branch_vertices,
    "Chordless cycle": chordless_cycle_vertices,
    "Incident cut": incident_min_cut,
    "Length-4 face": length_four_face,
    "Outer face": outer_face_id,
    "Marked face": marked_point_face,
    "Inside point": interior_points,
    "Odd face": odd_bounded_face,
    "Plane bridge": plane_bridges,
    "Singleton color": singleton_color,
    "Conflicting color": conflicting_colors,
    "Color class": marked_color_class,
    "Missing color": missing_color_vertex,
    "Split matching": split_matching,
    "Alternating edges": alternating_edges,
    "Violating set": violating_separator,
    "Degree-2 edge": degree_two_edges,
    "Ore pair": ore_pair,
    "Off-cycle edge": off_cycle_edges,
    "Closure edge": closure_edges,
    "Low degree": low_degree_vertex,
}
