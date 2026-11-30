"""Questions the program can answer about a graph.

Edit this file for: the Analyze menu, walks, metrics, greedy coloring,
proper coloring, chromatic number, the chromatic polynomial, chordal graphs,
perfect graphs, Kruskal, Dijkstra, vertex connectivity, edge-connectivity,
bonds, blocks, local connectivity, maximum flow, the Chapter 6 and Chapter 7
checks, and the Display Data history.

The menu is grouped by concept in editor/analyze_catalog.py. The calculations
for the newer checks live in editor/analyze_ops.py.

Mixin: AnalysisMixin
Reads the current selection through _active_subgraph, _degree_map, and
_undirected_neighbors in app.py. Results land in analysis_log via _record.
"""

from __future__ import annotations

import colorsys
import heapq
import math
import tkinter as tk
from collections import Counter, defaultdict, deque
from fractions import Fraction
from tkinter import filedialog, messagebox

from . import analyze_ops as aops
from .analyze_catalog import menu_label, menu_sections
from .popups import acquire, place_near
from .widgets import GRID, Tooltip, flat_button, parse_num


def vertex_connectivity(neighbors):
    """Return (κ(G), one minimum separating set).

    neighbors maps each vertex to the vertices joined to it. Loops and
    direction are ignored, and parallel edges count once.

    The set is None when G has no separating set. It is empty when κ(G) = 0
    because G is already disconnected. Definition 17.1: κ(G) is the size of
    a smallest vertex set whose deletion leaves a disconnected graph or a
    single vertex. A separating set is one whose deletion leaves more than
    one component.
    """
    ids = list(neighbors)
    n = len(ids)
    if n == 0:
        return None, None
    present = set(ids)
    adj = {u: set() for u in ids}
    for u in ids:
        for v in neighbors.get(u, ()):
            if v != u and v in present:
                adj[u].add(v)
                adj[v].add(u)

    def component_count(removed):
        seen = set(removed)
        count = 0
        for start in ids:
            if start in seen:
                continue
            count += 1
            stack = [start]
            seen.add(start)
            while stack:
                u = stack.pop()
                for v in adj[u]:
                    if v not in seen:
                        seen.add(v)
                        stack.append(v)
        return count

    # Underlying simple graph complete, including K1: no separating set.
    if all(len(adj[u]) == n - 1 for u in ids):
        return n - 1, None
    if component_count(()) > 1:
        return 0, []

    # Connected and not complete, so some neighborhood is a separating set
    # of size δ(G), and every smaller candidate has size at least 1.
    degree = {u: len(adj[u]) for u in ids}
    delta = min(degree.values())
    root = min(ids, key=lambda u: degree[u])
    best = list(adj[root])
    if delta <= 1:
        return delta, best

    index = {u: i for i, u in enumerate(ids)}
    adj_i = [set() for _ in range(n)]
    for u in ids:
        ui = index[u]
        for v in adj[u]:
            adj_i[ui].add(index[v])

    def local_cut(s, t):
        """One minimum s,t vertex cut, or None when it cannot beat best."""
        node_count = 2 * n
        inn = list(range(n))
        out = list(range(n, node_count))
        residual = [dict() for _ in range(node_count)]

        def add(a, b, cap):
            residual[a][b] = residual[a].get(b, 0) + cap
            residual[b].setdefault(a, 0)

        cap_inf = n
        for i in range(n):
            add(inn[i], out[i], cap_inf if i in (s, t) else 1)
        for u in range(n):
            for v in adj_i[u]:
                if u < v:
                    add(out[u], inn[v], cap_inf)
                    add(out[v], inn[u], cap_inf)
        source, sink = out[s], inn[t]

        def bfs():
            parent = [-1] * node_count
            parent[source] = source
            queue = deque([source])
            while queue:
                u = queue.popleft()
                for v, cap in residual[u].items():
                    if cap > 0 and parent[v] < 0:
                        parent[v] = u
                        if v == sink:
                            return parent
                        queue.append(v)
            return None

        flow = 0
        while flow < len(best):
            parent = bfs()
            if parent is None:
                break
            bottleneck = cap_inf
            v = sink
            while v != source:
                u = parent[v]
                bottleneck = min(bottleneck, residual[u][v])
                v = u
            if bottleneck <= 0:
                break
            v = sink
            while v != source:
                u = parent[v]
                residual[u][v] -= bottleneck
                residual[v][u] += bottleneck
                v = u
            flow += bottleneck
        if flow >= len(best):
            return None
        reach = set()
        queue = deque([source])
        reach.add(source)
        while queue:
            u = queue.popleft()
            for v, cap in residual[u].items():
                if cap > 0 and v not in reach:
                    reach.add(v)
                    queue.append(v)
        cut = [ids[i] for i in range(n) if i not in (s, t) and inn[i] in reach and out[i] not in reach]
        if len(cut) != flow or component_count(cut) <= 1:
            return None
        return cut

    for a in range(n):
        if len(best) <= 1:
            break
        for b in range(a + 1, n):
            if b in adj_i[a]:
                continue
            cut = local_cut(a, b)
            if cut is not None and len(cut) < len(best):
                best = cut
                if len(best) <= 1:
                    break
    return len(best), best


def format_kappa(kappa, separator, order, label_of, has_loop):
    """Sentences for the connectivity report. label_of maps an id to a name."""
    lines = [f"κ(G) = {kappa}"]
    if separator is None:
        lines.append("No separating set.")
        if order == 1:
            lines.append("The empty set leaves one vertex.")
        else:
            lines.append("Every two vertices are adjacent, so κ(G) = n(G) - 1.")
    elif len(separator) == 0:
        lines.append("A minimum separating set: ∅")
        lines.append("The graph is disconnected.")
    else:
        names = sorted(label_of(v) for v in separator)
        lines.append("A minimum separating set: " + ", ".join(names))
    if has_loop:
        lines.append("Loops are ignored.")
    return "\n".join(lines)


def edge_connectivity(ids, edges):
    """Return (κ′(G), one minimum edge cut).

    ids is the vertex list. edges is a list of (edge id, tail, head). Loops
    are ignored and a directed edge counts as undirected. Parallel edges each
    count.

    The cut is None when G has no edge cut (fewer than two vertices). It is
    a list of edge ids otherwise, empty when κ′(G) = 0. Definition 17.14 and
    Proposition 17.15: for n(G) ≥ 2, κ′ is the minimum number of edges in an
    edge cut [S, V(G)\\S].
    """
    ids = list(ids)
    n = len(ids)
    if n == 0:
        return None, None
    if n == 1:
        return 0, None
    index = {v: i for i, v in enumerate(ids)}
    usable = []
    for eid, u, v in edges:
        if u == v or u not in index or v not in index:
            continue
        usable.append((eid, index[u], index[v]))
    weight = [[0] * n for _ in range(n)]
    for _eid, i, j in usable:
        weight[i][j] += 1
        weight[j][i] += 1
    # Stoer–Wagner. Each phase cut is the edges leaving one contracted vertex,
    # and the lightest of those cuts is a minimum edge cut of the whole graph.
    members = [[i] for i in range(n)]
    alive = list(range(n))
    best_val = None
    best_side = None
    while len(alive) > 1:
        tight = {v: 0 for v in alive}
        in_a = set()
        order = []
        cut_here = 0
        for _step in range(len(alive)):
            chosen = None
            chosen_tight = -1
            for v in alive:
                if v not in in_a and tight[v] > chosen_tight:
                    chosen_tight = tight[v]
                    chosen = v
            order.append(chosen)
            in_a.add(chosen)
            cut_here = chosen_tight
            for v in alive:
                if v not in in_a:
                    tight[v] += weight[chosen][v]
        s, t = order[-2], order[-1]
        if best_val is None or cut_here < best_val:
            best_val = cut_here
            best_side = list(members[t])
        for v in alive:
            if v == s or v == t:
                continue
            weight[s][v] += weight[t][v]
            weight[v][s] = weight[s][v]
        weight[s][t] = 0
        weight[t][s] = 0
        members[s].extend(members[t])
        alive.remove(t)
    side = set(best_side)
    cut = [eid for eid, i, j in usable if (i in side) != (j in side)]
    return len(cut), cut


def format_edge_connectivity(kappa_prime, cut_labels, kappa, delta, has_loop):
    """Sentences for the edge-connectivity report.

    cut_labels is None when G has no edge cut. Otherwise it is one display
    name per edge in a minimum edge cut.
    """
    lines = [f"κ′(G) = {kappa_prime}"]
    if cut_labels is None:
        lines.append("No edge cut.")
    elif len(cut_labels) == 0:
        lines.append("A minimum edge cut: ∅")
        lines.append("The graph is disconnected.")
    else:
        counts = Counter(cut_labels)
        parts = []
        for name in sorted(counts):
            count = counts[name]
            parts.append(name if count == 1 else f"{name} × {count}")
        lines.append("A minimum edge cut: " + ", ".join(parts))
    lines.append(f"κ(G) = {kappa} ≤ κ′(G) = {kappa_prime} ≤ δ(G) = {delta}")
    if has_loop:
        lines.append("Loops are ignored.")
    return "\n".join(lines)


def find_bonds(ids, edges):
    """Return (bonds, disconnected).

    Each bond is the list of edge ids in one minimal nonempty edge cut
    (Definition 17.24). Loops are ignored and direction is ignored. Parallel
    edges each count.

    Every bond lies in one component. Inside a component, an edge cut is a
    bond exactly when both shores induce connected subgraphs, which is
    Proposition 17.25.
    """
    ids = list(ids)
    n = len(ids)
    if n == 0:
        return [], False
    index = {v: i for i, v in enumerate(ids)}
    usable = []
    for eid, u, v in edges:
        if u == v or u not in index or v not in index:
            continue
        usable.append((eid, index[u], index[v]))
    adj = [[] for _ in range(n)]
    for _eid, i, j in usable:
        adj[i].append(j)
        adj[j].append(i)
    seen = [False] * n
    comps = []
    for start in range(n):
        if seen[start]:
            continue
        stack = [start]
        seen[start] = True
        comp = []
        while stack:
            u = stack.pop()
            comp.append(u)
            for v in adj[u]:
                if not seen[v]:
                    seen[v] = True
                    stack.append(v)
        comps.append(comp)

    def shore_connected(shore):
        if len(shore) <= 1:
            return True
        allowed = set(shore)
        start = shore[0]
        reach = {start}
        stack = [start]
        while stack:
            u = stack.pop()
            for v in adj[u]:
                if v in allowed and v not in reach:
                    reach.add(v)
                    stack.append(v)
        return len(reach) == len(shore)

    found = []
    seen_cuts = set()
    for comp in comps:
        width = len(comp)
        if width < 2:
            continue
        for mask in range(1, 1 << (width - 1)):
            side = [comp[i + 1] for i in range(width - 1) if mask & (1 << i)]
            other = [comp[0]] + [comp[i + 1] for i in range(width - 1) if not mask & (1 << i)]
            if not shore_connected(side) or not shore_connected(other):
                continue
            side_set = set(side)
            cut = [eid for eid, i, j in usable if (i in side_set) != (j in side_set)]
            key = frozenset(cut)
            if not key or key in seen_cuts:
                continue
            seen_cuts.add(key)
            found.append(cut)
    return found, len(comps) > 1


def format_bonds(bond_labels, disconnected, has_loop):
    """bond_labels is a list of display-name lists, one list per bond."""
    lines = []
    if disconnected:
        lines.append("The graph is disconnected. Its bonds are the bonds of its components.")
    lines.append(f"Bonds: {len(bond_labels)}")
    if not bond_labels:
        lines.append("No bonds.")
    else:
        rendered = []
        for labels in bond_labels:
            counts = Counter(labels)
            parts = []
            for name in sorted(counts):
                count = counts[name]
                parts.append(name if count == 1 else f"{name} × {count}")
            rendered.append(", ".join(parts))
        for number, text in enumerate(sorted(rendered), 1):
            lines.append(f"{number}. {text}")
    if has_loop:
        lines.append("Loops are ignored.")
    return "\n".join(lines)


def find_blocks(ids, edges):
    """Return the blocks of the loopless graph.

    Each block is ``(vertex ids, edge ids)``. A block is a maximal connected
    subgraph with no cut-vertex of itself (Definition 17.27). Loops are
    ignored and direction is ignored. Parallel edges each count.

    Proposition 17.29: the blocks are the isolated vertices, the cut-edges,
    the bundles of at least two parallel edges on two vertices, and the
    maximal 2-connected subgraphs.
    """
    ids = list(ids)
    n = len(ids)
    if n == 0:
        return []
    index = {v: i for i, v in enumerate(ids)}
    adj = [[] for _ in range(n)]
    for eid, u, v in edges:
        if u == v or u not in index or v not in index:
            continue
        i, j = index[u], index[v]
        adj[i].append((j, eid))
        adj[j].append((i, eid))

    disc = [-1] * n
    low = [0] * n
    timer = 0
    used = set()
    stack = []
    found = []

    def pop_until(stop):
        verts = set()
        eids = []
        while stack:
            eid, a, b = stack.pop()
            eids.append(eid)
            verts.add(a)
            verts.add(b)
            if eid == stop:
                break
        found.append((verts, eids))

    def dfs(u):
        nonlocal timer
        disc[u] = low[u] = timer
        timer += 1
        for v, eid in adj[u]:
            if eid in used:
                continue
            used.add(eid)
            if disc[v] == -1:
                stack.append((eid, u, v))
                dfs(v)
                low[u] = min(low[u], low[v])
                if low[v] >= disc[u]:
                    pop_until(eid)
            else:
                low[u] = min(low[u], disc[v])
                stack.append((eid, u, v))

    for start in range(n):
        if disc[start] == -1:
            dfs(start)
    covered = set()
    blocks = []
    for verts, eids in found:
        covered.update(verts)
        blocks.append((
            tuple(sorted(ids[i] for i in verts)),
            tuple(eids),
        ))
    for i in range(n):
        if i not in covered:
            blocks.append(((ids[i],), ()))
    return blocks


def block_kind(vertex_count, edge_count):
    """Proposition 17.29(c): which kind of block this size is."""
    if edge_count == 0:
        return "isolated vertex"
    if vertex_count == 2 and edge_count == 1:
        return "cut-edge"
    if vertex_count == 2:
        return "parallel edges"
    return "2-connected"


def format_blocks(blocks, has_loop):
    """blocks is a list of (kind, vertex names, edge names)."""
    order = {"isolated vertex": 0, "cut-edge": 1, "parallel edges": 2, "2-connected": 3}
    lines = [f"Blocks: {len(blocks)}"]
    rendered = []
    for kind, vertices, edges in blocks:
        counts = Counter(edges)
        parts = []
        for name in sorted(counts):
            count = counts[name]
            parts.append(name if count == 1 else f"{name} × {count}")
        etext = ", ".join(parts)
        vtext = ", ".join(vertices)
        if kind == "isolated vertex":
            text = f"isolated vertex: {vtext}"
        elif kind == "cut-edge":
            text = f"cut-edge: {etext}"
        elif kind == "parallel edges":
            text = f"parallel edges: {etext}"
        else:
            text = f"2-connected: vertices {vtext}; edges {etext}"
        rendered.append((order[kind], text))
    if not blocks:
        lines.append("No blocks.")
    else:
        for number, (_kind, text) in enumerate(sorted(rendered), 1):
            lines.append(f"{number}. {text}")
    if has_loop:
        lines.append("Loops are ignored.")
    return "\n".join(lines)


class _FlowArc:
    __slots__ = ("to", "rev", "cap")

    def __init__(self, to, cap):
        self.to = to
        self.rev = None
        self.cap = cap


def _bind_arc(graph, u, v, cap_uv, cap_vu):
    """Add u→v and its reverse. The reverse may start with its own capacity."""
    fwd = _FlowArc(v, cap_uv)
    rev = _FlowArc(u, cap_vu)
    fwd.rev = rev
    rev.rev = fwd
    graph[u].append(fwd)
    graph[v].append(rev)
    return fwd, rev


def _augment(graph, source, sink):
    """Edmonds–Karp. Returns the total flow sent from source to sink."""
    total = 0
    n = len(graph)
    while True:
        parent = [None] * n
        origin = [-1] * n
        origin[source] = source
        queue = deque([source])
        while queue:
            u = queue.popleft()
            for arc in graph[u]:
                if arc.cap > 0 and origin[arc.to] < 0:
                    origin[arc.to] = u
                    parent[arc.to] = arc
                    if arc.to == sink:
                        queue.clear()
                        break
                    queue.append(arc.to)
            else:
                continue
            break
        if origin[sink] < 0:
            break
        bottleneck = parent[sink].cap
        v = sink
        while v != source:
            bottleneck = min(bottleneck, parent[v].cap)
            v = origin[v]
        if bottleneck <= 0:
            break
        v = sink
        while v != source:
            arc = parent[v]
            arc.cap -= bottleneck
            arc.rev.cap += bottleneck
            v = origin[v]
        total += bottleneck
    return total


def _reachable(graph, source):
    seen = {source}
    queue = deque([source])
    while queue:
        u = queue.popleft()
        for arc in graph[u]:
            if arc.cap > 0 and arc.to not in seen:
                seen.add(arc.to)
                queue.append(arc.to)
    return seen


def _flow_support(records, node_count):
    """Net flow as succ[u] = [v, payload, remaining]. Opposite use of one edge cancels."""
    bucket = defaultdict(int)
    for tail, head, payload, arc in records:
        sent = arc.rev.cap
        if sent:
            bucket[(tail, head, payload)] += sent
    succ = [[] for _ in range(node_count)]
    seen = set()
    for (tail, head, payload), sent in bucket.items():
        if (tail, head, payload) in seen:
            continue
        back = bucket.get((head, tail, payload), 0)
        seen.add((tail, head, payload))
        seen.add((head, tail, payload))
        if sent > back:
            succ[tail].append([head, payload, sent - back])
        elif back > sent:
            succ[head].append([tail, payload, back - sent])
    return succ


def _take_paths(succ, source, sink):
    """Decompose a unit flow into source,sink-paths. Each step is (next, payload)."""
    paths = []
    guard = sum(item[2] for row in succ for item in row) + 1
    while len(paths) < guard:
        parent = {source: None}
        queue = deque([source])
        while queue:
            u = queue.popleft()
            if u == sink:
                break
            for index, (v, payload, remaining) in enumerate(succ[u]):
                if remaining > 0 and v not in parent:
                    parent[v] = (u, index, payload)
                    queue.append(v)
        if sink not in parent:
            break
        nodes = []
        payloads = []
        v = sink
        while v != source:
            u, index, payload = parent[v]
            succ[u][index][2] -= 1
            nodes.append(v)
            payloads.append(payload)
            v = u
        nodes.append(source)
        nodes.reverse()
        payloads.reverse()
        paths.append((nodes, payloads))
    return paths


def local_connectivity(ids, edges, x, y):
    """Local connectivity of one pair. Definition 18.17 and Definition 18.21.

    ids is the vertex list. edges is a list of (edge id, tail, head, directed).
    An undirected edge may be traversed either way. A directed edge is one-way.
    Loops are ignored.

    κ(x, y) is defined only when xy is not an edge, and then it equals λ(x, y)
    (Theorem 18.19). λ(x, y) counts pairwise internally disjoint x,y-paths,
    including one path per edge xy. κ′(x, y) = λ′(x, y) for every distinct pair
    (Theorem 18.22), and an edge xy does not make that undefined.

    Pitfall 18.26: λ(x, y) is not κ(G). When xy is an edge, κ(x, y) is absent.
    Parallel edges that are not xy do not raise λ(x, y). They do raise λ′.

    Returns a dict. vertex_cut is None when κ(x, y) is undefined, and [] when
    the empty set is a minimum x,y-cut. vertex_paths and edge_paths are
    (vertex ids, edge ids).
    """
    ids = list(ids)
    index = {v: i for i, v in enumerate(ids)}
    if x not in index or y not in index or x == y:
        raise ValueError("local connectivity needs two distinct vertices")
    n = len(ids)
    xi, yi = index[x], index[y]
    has_loop = False
    has_directed = False
    direct_ids = []
    arcs = []
    for eid, u, v, directed in edges:
        if u not in index or v not in index:
            continue
        if u == v:
            has_loop = True
            continue
        directed = bool(directed)
        if directed:
            has_directed = True
            is_direct = u == x and v == y
        else:
            is_direct = {u, v} == {x, y}
        if is_direct:
            direct_ids.append(eid)
        arcs.append((eid, index[u], index[v], directed, is_direct))
    direct_ids.sort()
    adjacent = bool(direct_ids)

    def inn(i):
        return i

    def out(i):
        return n + i

    graph = [[] for _ in range(2 * n)]
    records = []
    for i in range(n):
        if i in (xi, yi):
            continue
        fwd, _rev = _bind_arc(graph, inn(i), out(i), 1, 0)
        records.append((inn(i), out(i), None, fwd))
    # Original edges carry more flow than any vertex cut, so a minimum cut of
    # this network falls on internal vertices.
    wide = n
    for eid, ui, vi, directed, is_direct in arcs:
        if is_direct:
            continue
        fwd, _rev = _bind_arc(graph, out(ui), inn(vi), wide, 0)
        records.append((out(ui), inn(vi), eid, fwd))
        if not directed:
            back, _rev = _bind_arc(graph, out(vi), inn(ui), wide, 0)
            records.append((out(vi), inn(ui), eid, back))
    internal = _augment(graph, out(xi), inn(yi))
    reach = _reachable(graph, out(xi))
    cut_ids = [
        ids[i] for i in range(n)
        if i not in (xi, yi) and inn(i) in reach and out(i) not in reach
    ]
    succ = _flow_support(records, 2 * n)
    internal_paths = []
    for nodes, payloads in _take_paths(succ, out(xi), inn(yi)):
        verts = []
        eids = []
        for node in nodes:
            vertex = ids[node if node < n else node - n]
            if not verts or verts[-1] != vertex:
                verts.append(vertex)
        for payload in payloads:
            if payload is not None:
                eids.append(payload)
        internal_paths.append((verts, eids))

    vertex_paths = [([x, y], [eid]) for eid in direct_ids]
    vertex_paths.extend(internal_paths)
    lam = len(direct_ids) + internal

    edge_graph = [[] for _ in range(n)]
    edge_records = []
    for eid, ui, vi, directed, _is_direct in arcs:
        if directed:
            fwd, _rev = _bind_arc(edge_graph, ui, vi, 1, 0)
            edge_records.append((ui, vi, eid, fwd))
        else:
            fwd, rev = _bind_arc(edge_graph, ui, vi, 1, 1)
            edge_records.append((ui, vi, eid, fwd, rev))
    edge_flow = _augment(edge_graph, xi, yi)
    edge_reach = _reachable(edge_graph, xi)
    edge_cut = []
    edge_succ = [[] for _ in range(n)]
    for record in edge_records:
        if len(record) == 4:
            ui, vi, eid, fwd = record
            if ui in edge_reach and vi not in edge_reach:
                edge_cut.append(eid)
            sent = fwd.rev.cap
            if sent:
                edge_succ[ui].append([vi, eid, sent])
        else:
            ui, vi, eid, fwd, rev = record
            if (ui in edge_reach) != (vi in edge_reach):
                edge_cut.append(eid)
            net = (rev.cap - fwd.cap) // 2
            if net > 0:
                edge_succ[ui].append([vi, eid, net])
            elif net < 0:
                edge_succ[vi].append([ui, eid, -net])
    edge_paths = []
    for nodes, payloads in _take_paths(edge_succ, xi, yi):
        edge_paths.append(([ids[i] for i in nodes], list(payloads)))

    return {
        "adjacent": adjacent,
        "kappa": None if adjacent else internal,
        "lam": lam,
        "vertex_cut": None if adjacent else cut_ids,
        "vertex_paths": vertex_paths,
        "kappa_e": edge_flow,
        "lam_e": edge_flow,
        "edge_cut": edge_cut,
        "edge_paths": edge_paths,
        "has_loop": has_loop,
        "has_directed": has_directed,
    }


def _grouped_edge_names(names):
    counts = Counter(names)
    parts = []
    for name in sorted(counts):
        count = counts[name]
        parts.append(name if count == 1 else f"{name} × {count}")
    return ", ".join(parts)


def format_local(x_name, y_name, report, cut_names, vertex_paths, edge_cut_names, edge_paths):
    """Sentences for one pair. cut_names is None when κ(x, y) is undefined."""
    lines = [f"Pair: {x_name}, {y_name}"]
    if report["adjacent"]:
        lines.append(f"{x_name} — {y_name} is an edge, so κ({x_name}, {y_name}) is not defined.")
    else:
        lines.append(f"κ({x_name}, {y_name}) = {report['kappa']}")
    lines.append(f"λ({x_name}, {y_name}) = {report['lam']}")
    if not report["adjacent"]:
        if cut_names:
            listed = ", ".join(sorted(cut_names))
            lines.append(f"A minimum {x_name},{y_name}-cut: {listed}")
        else:
            lines.append(f"A minimum {x_name},{y_name}-cut: ∅")
    lines.append(f"Internally disjoint {x_name},{y_name}-paths:")
    if vertex_paths:
        ordered = sorted(vertex_paths, key=lambda path: tuple(path))
        for number, path in enumerate(ordered, 1):
            lines.append(f"{number}. " + " — ".join(path))
    else:
        lines.append(f"No {x_name},{y_name}-path.")
    lines.append(f"κ′({x_name}, {y_name}) = {report['kappa_e']}")
    lines.append(f"λ′({x_name}, {y_name}) = {report['lam_e']}")
    if edge_cut_names:
        lines.append(
            f"A minimum set of edges leaving no {x_name},{y_name}-path: "
            + _grouped_edge_names(edge_cut_names)
        )
    else:
        lines.append(f"A minimum set of edges leaving no {x_name},{y_name}-path: ∅")
    lines.append(f"Edge-disjoint {x_name},{y_name}-paths:")
    if edge_paths:
        ordered = sorted(edge_paths, key=lambda path: tuple(path))
        for number, path in enumerate(ordered, 1):
            lines.append(f"{number}. " + " — ".join(path))
    else:
        lines.append(f"No {x_name},{y_name}-path.")
    if report["has_loop"]:
        lines.append("Loops are ignored.")
    if report["has_directed"]:
        lines.append("Directed edges are one-way.")
    return "\n".join(lines)


def _fmt_num(amount):
    """An integer with no denominator, and any other rational as p/q."""
    amount = Fraction(amount)
    if amount.denominator == 1:
        return str(amount.numerator)
    return f"{amount.numerator}/{amount.denominator}"


def flow_capacity(text):
    """One capacity. A blank weight means 1.

    Returns (amount, used_default, problem). problem is None, "negative", or "bad".
    A decimal or a fraction is kept exactly. Geometric length is not a capacity.
    """
    if text is None:
        return Fraction(1), True, None
    raw = str(text).strip()
    if raw == "":
        return Fraction(1), True, None
    try:
        cap = Fraction(raw)
    except (ValueError, ZeroDivisionError, OverflowError):
        num = parse_num(raw)
        if num is None or num != num or not math.isfinite(num):
            return None, False, "bad"
        try:
            cap = Fraction(num).limit_denominator(10**12)
        except (ValueError, OverflowError):
            return None, False, "bad"
    if not math.isfinite(cap):
        return None, False, "bad"
    if cap < 0:
        return None, False, "negative"
    return cap, False, None


def maximum_flow(ids, edges, source, sink):
    """Maximum flow and one minimum source/sink cut.

    Definition 19.1 and Definition 19.5. The value equals the capacity of the
    residual source side (Theorem 19.10, Lemma 19.8). Capacities are exact
    rationals, and each augmentation is a shortest path.

    ids is the vertex list. edges is a list of
    (edge id, tail, head, directed, capacity). A directed edge is one-way.
    An undirected edge of capacity c may be used in either direction, and the
    two directions share c, so a cut counts that edge once (Remark 19.17).
    Loops are ignored. capacity is a nonnegative rational.
    """
    ids = list(ids)
    index = {v: i for i, v in enumerate(ids)}
    if source not in index or sink not in index or source == sink:
        raise ValueError("maximum flow needs two distinct vertices")
    n = len(ids)
    si = index[source]
    has_loop = False
    has_directed = False
    has_undirected = False
    graph = [[] for _ in range(n)]
    records = []
    for eid, u, v, directed, cap in edges:
        if u not in index or v not in index:
            continue
        if u == v:
            has_loop = True
            continue
        cap = Fraction(cap)
        if cap < 0 or not math.isfinite(cap):
            raise ValueError("capacity must be nonnegative")
        ui, vi = index[u], index[v]
        if directed:
            has_directed = True
            fwd, _rev = _bind_arc(graph, ui, vi, cap, Fraction(0))
            records.append(("directed", eid, ui, vi, cap, fwd, None))
        else:
            has_undirected = True
            fwd, rev = _bind_arc(graph, ui, vi, cap, cap)
            records.append(("undirected", eid, ui, vi, cap, fwd, rev))
    value = Fraction(_augment(graph, si, index[sink]))
    reach = _reachable(graph, si)
    source_side = [ids[i] for i in range(n) if i in reach]
    cut = []
    flow = []
    for kind, eid, ui, vi, cap, fwd, rev in records:
        if kind == "directed":
            if ui in reach and vi not in reach:
                cut.append({
                    "id": eid, "capacity": cap, "kind": "directed",
                    "tail": ids[ui], "head": ids[vi],
                })
            amount = Fraction(fwd.rev.cap)
            if amount > 0:
                flow.append({
                    "id": eid, "capacity": cap, "kind": "directed",
                    "tail": ids[ui], "head": ids[vi], "amount": amount,
                })
        else:
            if (ui in reach) != (vi in reach):
                cut.append({
                    "id": eid, "capacity": cap, "kind": "undirected",
                    "tail": ids[ui], "head": ids[vi],
                })
            net = (Fraction(rev.cap) - Fraction(fwd.cap)) / 2
            if net > 0:
                flow.append({
                    "id": eid, "capacity": cap, "kind": "undirected",
                    "tail": ids[ui], "head": ids[vi], "amount": net,
                })
            elif net < 0:
                flow.append({
                    "id": eid, "capacity": cap, "kind": "undirected",
                    "tail": ids[vi], "head": ids[ui], "amount": -net,
                })
    return {
        "value": value,
        "source_side": source_side,
        "cut": cut,
        "flow": flow,
        "has_loop": has_loop,
        "has_directed": has_directed,
        "has_undirected": has_undirected,
    }


def _counted_lines(labels):
    counts = Counter(labels)
    lines = []
    for number, name in enumerate(sorted(counts), 1):
        count = counts[name]
        shown = name if count == 1 else f"{name} × {count}"
        lines.append(f"{number}. {shown}")
    return lines


def format_flow(source_name, sink_name, report, name_of, defaulted=False):
    """Sentences for one source and sink. name_of maps a vertex id to its name."""
    lines = [f"Source: {source_name}", f"Sink: {sink_name}"]
    lines.append(f"Maximum flow: {_fmt_num(report['value'])}")
    cut_cap = sum((item["capacity"] for item in report["cut"]), Fraction(0))
    lines.append(f"A minimum source/sink cut has capacity {_fmt_num(cut_cap)}.")
    side = sorted(name_of(i) for i in report["source_side"])
    lines.append("Source side: " + ", ".join(side))
    cut_labels = []
    for item in report["cut"]:
        cap = _fmt_num(item["capacity"])
        if item["kind"] == "directed":
            label = f"{name_of(item['tail'])} → {name_of(item['head'])}, capacity {cap}"
        else:
            ends = " — ".join(sorted((name_of(item["tail"]), name_of(item["head"]))))
            label = f"{ends}, capacity {cap}"
        cut_labels.append(label)
    lines.append("Edges leaving the source side:")
    if cut_labels:
        lines.extend(_counted_lines(cut_labels))
    else:
        lines.append("No edge leaves the source side.")
    flow_labels = []
    for item in report["flow"]:
        amount = _fmt_num(item["amount"])
        cap = _fmt_num(item["capacity"])
        if item["kind"] == "directed":
            label = f"{name_of(item['tail'])} → {name_of(item['head'])}: {amount} of {cap}"
        else:
            head = name_of(item["head"])
            ends = " — ".join(sorted((name_of(item["tail"]), head)))
            label = f"{ends} toward {head}: {amount} of {cap}"
        flow_labels.append(label)
    lines.append("Flow:")
    if flow_labels:
        lines.extend(_counted_lines(flow_labels))
    else:
        lines.append("No edge carries flow.")
    if defaulted:
        lines.append("An edge with no weight has capacity 1.")
    if report["has_loop"]:
        lines.append("Loops are ignored.")
    if report["has_directed"]:
        lines.append("Directed edges are one-way.")
    if report["has_undirected"]:
        lines.append("An undirected edge may be used in either direction.")
    return "\n".join(lines)


# Definition 20.1. Integers 1 through 8 are these colors, in this order.
# A larger positive integer is a further color. A graph with a loop has no
# proper coloring. Parallel edges and direction do not change adjacency.
_COLOR_PALETTE = (
    ("red", "#d62728"),
    ("blue", "#1f77b4"),
    ("green", "#2ca02c"),
    ("yellow", "#e6c200"),
    ("orange", "#ff7f0e"),
    ("purple", "#9467bd"),
    ("cyan", "#17becf"),
    ("black", "#000000"),
)
_COLOR_HEX = {name: hx for name, hx in _COLOR_PALETTE}
_COLOR_NAME = {hx: name for name, hx in _COLOR_PALETTE}
_EXTRA_FILLS = {}
_MAX_COLOR_INDEX = 10000


def _fill_for_index(k):
    """Canvas color for the positive integer k."""
    if 1 <= k <= len(_COLOR_PALETTE):
        return _COLOR_PALETTE[k - 1][1]
    cached = _EXTRA_FILLS.get(k)
    if cached:
        return cached
    used = set(_COLOR_NAME)
    used.update(_EXTRA_FILLS.values())
    step = k - len(_COLOR_PALETTE)
    for i in range(10000):
        hue = (step * 0.618033988749895 + i * 0.173) % 1.0
        red, green, blue = colorsys.hsv_to_rgb(hue, 0.62, 0.78)
        hx = "#{:02x}{:02x}{:02x}".format(
            max(0, min(255, int(round(red * 255)))),
            max(0, min(255, int(round(green * 255)))),
            max(0, min(255, int(round(blue * 255)))),
        )
        if hx not in used:
            _EXTRA_FILLS[k] = hx
            return hx
    return None


def _display_for(hx):
    name = _COLOR_NAME.get(hx)
    if name:
        return name
    for index, fill in _EXTRA_FILLS.items():
        if fill == hx:
            return str(index)
    return hx


def _color_rank(hx):
    for index, (_name, fill) in enumerate(_COLOR_PALETTE):
        if fill == hx:
            return (0, index, "")
    for index, fill in _EXTRA_FILLS.items():
        if fill == hx:
            return (1, index, "")
    return (2, 0, hx)


def parse_color_token(text):
    """Return the canonical color, or None when the text is not a color.

    A color is a positive integer, one of the eight color names, or a hex
    color #rgb or #rrggbb. Integers 1 through 8 are the eight names.
    """
    if text is None:
        return None
    raw = str(text).strip().lower()
    if not raw:
        return None
    if raw in _COLOR_HEX:
        return _COLOR_HEX[raw]
    if raw.startswith("#") and len(raw) in (4, 7):
        body = raw[1:]
        if any(ch not in "0123456789abcdef" for ch in body):
            return None
        if len(body) == 3:
            body = "".join(ch * 2 for ch in body)
        return "#" + body
    if raw.isdigit() and raw[0] != "0":
        index = int(raw)
        if index > _MAX_COLOR_INDEX:
            return None
        return _fill_for_index(index)
    return None


def proper_coloring(ids, edges, tokens):
    """Judge a color assignment. Definition 20.1.

    ids is the vertex set. edges is a sequence of (tail, head, directed).
    tokens maps each vertex id to the text the user typed. fills is nonempty
    only when the assignment is a proper coloring.
    """
    present = set(ids)
    has_loop = False
    has_directed = False
    pair_count = {}
    for tail, head, directed in edges:
        if tail not in present or head not in present:
            continue
        if tail == head:
            has_loop = True
            continue
        if directed:
            has_directed = True
        key = frozenset((tail, head))
        pair_count[key] = pair_count.get(key, 0) + 1
    invalid = False
    chosen = {}
    for vid in ids:
        color = parse_color_token(tokens.get(vid))
        if color is None:
            invalid = True
        else:
            chosen[vid] = color
    conflicts = []
    classes = []
    fills = {}
    if not invalid and not has_loop:
        for pair in pair_count:
            left, right = tuple(pair)
            if chosen[left] == chosen[right]:
                conflicts.append((left, right, _display_for(chosen[left])))
        if not conflicts:
            groups = {}
            for vid in ids:
                groups.setdefault(chosen[vid], []).append(vid)
            classes = [(_display_for(hx), members) for hx, members in groups.items()]
            classes.sort(key=lambda item: _color_rank(chosen[item[1][0]]))
            fills = dict(chosen)
    return {
        "invalid": invalid,
        "has_loop": has_loop,
        "has_directed": has_directed,
        "has_parallel": any(count > 1 for count in pair_count.values()),
        "conflicts": conflicts,
        "classes": classes,
        "colors_used": len(classes),
        "fills": fills,
    }


def format_proper_coloring(report, name_of):
    """Report text for a proper-coloring judgment."""
    lines = []
    if report["invalid"]:
        lines.append("A color must be a positive integer, a color name, or a hex color.")
    if report["has_loop"]:
        lines.append("A loop admits no proper coloring.")
    if not report["invalid"] and not report["has_loop"]:
        if report["conflicts"]:
            lines.append("The coloring is improper.")
            rows = []
            for left, right, display in report["conflicts"]:
                south, north = name_of(left), name_of(right)
                if north < south:
                    south, north = north, south
                rows.append((south, north, display))
            rows.sort()
            for index, (south, north, display) in enumerate(rows, 1):
                lines.append(f"{index}. {south} — {north}, {display}")
        else:
            lines.append("The coloring is proper.")
            lines.append(f"Colors used: {report['colors_used']}.")
            for index, (display, members) in enumerate(report["classes"], 1):
                names = ", ".join(sorted(name_of(vid) for vid in members))
                lines.append(f"{index}. {display}: {names}")
    if report["has_directed"]:
        lines.append("Direction is ignored.")
    if report["has_parallel"]:
        lines.append("Parallel edges do not change the coloring.")
    return "\n".join(lines)


# One component: ω and α are exact through 22 vertices. χ is exact through
# 16 vertices when the lower bound does not already match a proper coloring.
# An edgeless, complete, or bipartite component stays exact at any order.
# Anything still unknown is reported as not computed.
_SUBSET_LIMIT = 22
_CHI_LIMIT = 16


def _mask_ids(ids, mask):
    chosen = []
    bit = 1
    for vid in ids:
        if mask & bit:
            chosen.append(vid)
        bit <<= 1
    return chosen


def _max_independent_mask(nbr):
    """Lexicographically smallest maximum independent set, as (size, mask).

    Vertex 0 is the smallest name. On a tie the vertex is kept.
    """
    n = len(nbr)
    size = [0] * (1 << n)
    take = [0] * (1 << n)
    for mask in range(1, 1 << n):
        bit = mask & -mask
        i = bit.bit_length() - 1
        without = size[mask ^ bit]
        rest = mask ^ bit ^ (nbr[i] & mask)
        with_v = 1 + size[rest]
        if with_v >= without:
            size[mask] = with_v
            take[mask] = 1
        else:
            size[mask] = without
    mask = (1 << n) - 1
    chosen = 0
    while mask:
        bit = mask & -mask
        i = bit.bit_length() - 1
        if take[mask]:
            chosen |= bit
            mask = mask ^ bit ^ (nbr[i] & mask)
        else:
            mask ^= bit
    return size[(1 << n) - 1], chosen


def _two_color(nbr):
    """Return (bipartite, [side 0, side 1]) for a connected component."""
    n = len(nbr)
    color = [-1] * n
    parts = [[], []]
    for start in range(n):
        if color[start] >= 0:
            continue
        color[start] = 0
        parts[0].append(start)
        queue = deque([start])
        while queue:
            u = queue.popleft()
            mask = nbr[u]
            while mask:
                bit = mask & -mask
                v = bit.bit_length() - 1
                mask ^= bit
                if color[v] < 0:
                    color[v] = 1 - color[u]
                    parts[color[v]].append(v)
                    queue.append(v)
                elif color[v] == color[u]:
                    return False, None
    return True, parts


def _smallest_edge(ids, nbr):
    """Lexicographically smallest edge. The component has an edge."""
    mask = nbr[0]
    j = (mask & -mask).bit_length() - 1
    return [ids[0], ids[j]]


def _dsatur(nbr):
    """One proper coloring, as lists of vertex indices. Smallest colors."""
    n = len(nbr)
    colored = [-1] * n
    degree = [mask.bit_count() for mask in nbr]
    for _step in range(n):
        best_key = None
        best_i = 0
        best_sat = set()
        for i in range(n):
            if colored[i] >= 0:
                continue
            sat = set()
            mask = nbr[i]
            while mask:
                bit = mask & -mask
                j = bit.bit_length() - 1
                mask ^= bit
                if colored[j] >= 0:
                    sat.add(colored[j])
            key = (len(sat), degree[i], -i)
            if best_key is None or key > best_key:
                best_key = key
                best_i = i
                best_sat = sat
        color = 0
        while color in best_sat:
            color += 1
        colored[best_i] = color
    classes = [[] for _ in range(max(colored) + 1)]
    for i, color in enumerate(colored):
        classes[color].append(i)
    return classes


def _proper_classes(nbr, classes):
    n = len(nbr)
    seen = 0
    for block in classes:
        if not block:
            return False
        mask = 0
        for i in block:
            if nbr[i] & mask:
                return False
            mask |= 1 << i
            seen |= 1 << i
    return seen == (1 << n) - 1


def _chromatic_dp(nbr):
    """Exact chromatic number and one optimal coloring, as index lists."""
    n = len(nbr)
    total = 1 << n
    indep = bytearray(total)
    indep[0] = 1
    for mask in range(1, total):
        bit = mask & -mask
        i = bit.bit_length() - 1
        indep[mask] = indep[mask ^ bit] and (nbr[i] & (mask ^ bit)) == 0
    dp = [n + 1] * total
    choice = [0] * total
    dp[0] = 0
    for mask in range(1, total):
        bit = mask & -mask
        sub = mask
        best = n + 1
        best_sub = bit
        while sub:
            if (sub & bit) and indep[sub]:
                val = dp[mask ^ sub] + 1
                if val < best:
                    best = val
                    best_sub = sub
            sub = (sub - 1) & mask
        dp[mask] = best
        choice[mask] = best_sub
    mask = total - 1
    blocks = []
    for _step in range(n):
        if not mask:
            break
        sub = choice[mask]
        if not sub:
            break
        blocks.append([i for i in range(n) if sub & (1 << i)])
        mask ^= sub
    return dp[total - 1], blocks


def _konig_independent_mask(nbr):
    """One maximum independent set of a bipartite graph, as (size, mask).

    König's theorem: α(G) = n(G) − matching number.
    """
    bip, parts = _two_color(nbr)
    if not bip:
        return 0, 0
    left, right = parts
    adj = []
    for _i in range(len(nbr)):
        adj.append([])
    for u in left:
        mask = nbr[u]
        while mask:
            bit = mask & -mask
            adj[u].append(bit.bit_length() - 1)
            mask ^= bit
    match_of_right = {}

    def dfs(u, seen):
        for v in adj[u]:
            if v in seen:
                continue
            seen.add(v)
            if v not in match_of_right or dfs(match_of_right[v], seen):
                match_of_right[v] = u
                return True
        return False

    for u in left:
        dfs(u, set())
    match_of_left = {u: v for v, u in match_of_right.items()}
    reach_left = set()
    reach_right = set()
    queue = deque(u for u in left if u not in match_of_left)
    reach_left.update(queue)
    while queue:
        u = queue.popleft()
        for v in adj[u]:
            if v in reach_right or match_of_left.get(u) == v:
                continue
            reach_right.add(v)
            w = match_of_right.get(v)
            if w is not None and w not in reach_left:
                reach_left.add(w)
                queue.append(w)
    chosen = 0
    for u in left:
        if u in reach_left:
            chosen |= 1 << u
    for v in right:
        if v not in reach_right:
            chosen |= 1 << v
    return chosen.bit_count(), chosen


def _component_invariants(ids, adj):
    """χ, ω, α, one clique, one independent set, and one optimal coloring.

    ids are already in name order. A value is None when this component is
    too large for an exact answer.
    """
    n = len(ids)
    index = {vid: i for i, vid in enumerate(ids)}
    nbr = [0] * n
    for i, vid in enumerate(ids):
        bits = 0
        for other in adj[vid]:
            bits |= 1 << index[other]
        nbr[i] = bits
    if all(mask == 0 for mask in nbr):
        return {
            "chi": 1, "omega": 1, "alpha": n,
            "clique": [ids[0]], "independent": list(ids), "classes": [list(ids)],
        }
    if all(mask.bit_count() == n - 1 for mask in nbr):
        return {
            "chi": n, "omega": n, "alpha": 1,
            "clique": list(ids), "independent": [ids[0]],
            "classes": [[vid] for vid in ids],
        }
    alpha = omega = None
    indep = clique = None
    if n <= _SUBSET_LIMIT:
        alpha, indep_mask = _max_independent_mask(nbr)
        full = (1 << n) - 1
        complement = [full ^ (1 << i) ^ nbr[i] for i in range(n)]
        omega, clique_mask = _max_independent_mask(complement)
        indep = _mask_ids(ids, indep_mask)
        clique = _mask_ids(ids, clique_mask)
    bip, parts = _two_color(nbr)
    if bip:
        classes = [[ids[i] for i in part] for part in parts if part]
        if alpha is None:
            alpha, indep_mask = _konig_independent_mask(nbr)
            indep = _mask_ids(ids, indep_mask)
        if omega is None:
            omega = 2
            clique = _smallest_edge(ids, nbr)
        return {
            "chi": 2, "omega": omega, "alpha": alpha,
            "clique": clique, "independent": indep, "classes": classes,
        }
    lower = 3
    if omega is not None:
        lower = max(lower, omega)
    if alpha is not None:
        lower = max(lower, (n + alpha - 1) // alpha)
    rough = _dsatur(nbr)
    if len(rough) == lower and _proper_classes(nbr, rough):
        return {
            "chi": lower, "omega": omega, "alpha": alpha,
            "clique": clique or [], "independent": indep or [],
            "classes": [[ids[i] for i in block] for block in rough],
        }
    if n <= _CHI_LIMIT:
        chi, blocks = _chromatic_dp(nbr)
        return {
            "chi": chi, "omega": omega, "alpha": alpha,
            "clique": clique or [], "independent": indep or [],
            "classes": [[ids[i] for i in block] for block in blocks],
        }
    return {
        "chi": None, "omega": omega, "alpha": alpha,
        "clique": clique or [], "independent": indep or [], "classes": None,
    }


def chromatic_invariants(ids, edges, name_of):
    """Chromatic number, clique number, and n/α.

    Definition 20.1, Definition 20.5, and Proposition 20.6. ids is the
    vertex set. edges is a sequence of (tail, head, directed). name_of maps
    an id to its display name. A loop means χ(G) is not defined. Parallel
    edges and direction do not change the numbers.
    """
    blank = {
        "empty": False, "has_loop": False, "has_directed": False, "has_parallel": False,
        "chi": None, "omega": None, "alpha": None, "order": len(ids),
        "clique": [], "independent": [], "classes": [],
    }
    if not ids:
        blank["empty"] = True
        return blank
    present = set(ids)
    adj = {vid: set() for vid in ids}
    pair_count = {}
    for tail, head, directed in edges:
        if tail not in present or head not in present:
            continue
        if tail == head:
            blank["has_loop"] = True
            continue
        if directed:
            blank["has_directed"] = True
        key = frozenset((tail, head))
        pair_count[key] = pair_count.get(key, 0) + 1
        adj[tail].add(head)
        adj[head].add(tail)
    blank["has_parallel"] = any(count > 1 for count in pair_count.values())
    if blank["has_loop"]:
        return blank
    ordered = sorted(ids, key=name_of)
    seen = set()
    parts = []
    for vid in ordered:
        if vid in seen:
            continue
        stack = [vid]
        seen.add(vid)
        comp = []
        while stack:
            u = stack.pop()
            comp.append(u)
            for w in adj[u]:
                if w not in seen:
                    seen.add(w)
                    stack.append(w)
        comp.sort(key=name_of)
        parts.append(_component_invariants(comp, adj))
    chi_known = omega_known = alpha_known = True
    chis = []
    alpha_sum = 0
    omega_best = None
    clique = []
    clique_key = None
    indep = []
    collected = []
    for info in parts:
        if info["chi"] is None:
            chi_known = False
        else:
            chis.append(info["chi"])
            collected.append(info["classes"])
        if info["omega"] is None:
            omega_known = False
        else:
            key = tuple(sorted(name_of(vid) for vid in info["clique"]))
            if omega_best is None or info["omega"] > omega_best or (info["omega"] == omega_best and key < clique_key):
                omega_best = info["omega"]
                clique_key = key
                clique = list(info["clique"])
        if info["alpha"] is None:
            alpha_known = False
        else:
            alpha_sum += info["alpha"]
            indep.extend(info["independent"])
    if chi_known:
        blank["chi"] = max(chis)
        buckets = [[] for _ in range(blank["chi"])]
        for classes in collected:
            for index, block in enumerate(classes):
                buckets[index].extend(block)
        blank["classes"] = [block for block in buckets if block]
    if omega_known:
        blank["omega"] = omega_best
        blank["clique"] = clique
    if alpha_known:
        blank["alpha"] = alpha_sum
        blank["independent"] = indep
    return blank


def format_chromatic(report, name_of):
    """Report text for χ, ω, and n/α. No highlight."""
    if report["empty"]:
        return "No vertices."
    lines = []
    if report["has_loop"]:
        lines.append("A loop admits no proper coloring, so χ(G) is not defined.")
    else:
        if report["chi"] is None:
            lines.append("χ(G) was not computed.")
        else:
            lines.append(f"χ(G) = {report['chi']}")
        if report["omega"] is None:
            lines.append("ω(G) was not computed.")
        else:
            lines.append(f"ω(G) = {report['omega']}")
        if report["alpha"] is None:
            lines.append("α(G) was not computed.")
        else:
            lines.append(f"α(G) = {report['alpha']}")
            lines.append(f"n(G)/α(G) = {_fmt_num(Fraction(report['order'], report['alpha']))}")
        if report["chi"] is not None and report["omega"] is not None and report["alpha"] is not None:
            lines.append("χ(G) ≥ ω(G) and χ(G) ≥ n(G)/α(G).")
        if report["clique"]:
            names = ", ".join(sorted(name_of(vid) for vid in report["clique"]))
            lines.append(f"A maximum clique: {names}")
        if report["independent"]:
            names = ", ".join(sorted(name_of(vid) for vid in report["independent"]))
            lines.append(f"A maximum independent set: {names}")
        if report["classes"]:
            lines.append("An optimal coloring:")
            rows = [tuple(sorted(name_of(vid) for vid in block)) for block in report["classes"]]
            rows.sort()
            for index, names in enumerate(rows, 1):
                lines.append(f"{index}. {', '.join(names)}")
    if report["has_directed"]:
        lines.append("Direction is ignored.")
    if report["has_parallel"]:
        lines.append("Parallel edges do not change the coloring.")
    return "\n".join(lines)


# One component is counted by the partition recurrence through this order.
# Trees, complete graphs, cycles, and chordal graphs stay exact at any order.
_POLY_LIMIT = 14
_MAX_COLOR_COUNT = 10000


def parse_color_count(text):
    """A nonnegative integer k at most 10000, or None."""
    if text is None:
        return None
    raw = str(text).strip()
    if raw == "0":
        return 0
    if not raw.isdigit() or raw[0] == "0":
        return None
    if int(raw) > _MAX_COLOR_COUNT:
        return None
    return int(raw)


def _falling(k, n):
    """k(k − 1)⋯(k − n + 1)."""
    value = 1
    for i in range(n):
        value *= k - i
    return value


def _is_bipartite(ids, adj):
    """Every component is bipartite. Isolated vertices are allowed."""
    color = {}
    for start in ids:
        if start in color:
            continue
        color[start] = 0
        stack = [start]
        while stack:
            u = stack.pop()
            for v in adj[u]:
                if v not in color:
                    color[v] = 1 - color[u]
                    stack.append(v)
                elif color[v] == color[u]:
                    return False
    return True


def _component_bipartite(ids, adj):
    color = {ids[0]: 0}
    stack = [ids[0]]
    while stack:
        u = stack.pop()
        for v in adj[u]:
            if v not in color:
                color[v] = 1 - color[u]
                stack.append(v)
            elif color[v] == color[u]:
                return False
    return True


def _masks_of(ids, adj):
    index = {vid: i for i, vid in enumerate(ids)}
    nbr = [0] * len(ids)
    for i, vid in enumerate(ids):
        bits = 0
        for other in adj[vid]:
            bits |= 1 << index[other]
        nbr[i] = bits
    return nbr


def _elimination_factors(nbr):
    """Degrees at deletion in a simplicial elimination ordering.

    Proposition 22.15. None when the component is not chordal.
    """
    n = len(nbr)
    live = set(range(n))
    nbr = list(nbr)
    factors = []
    while live:
        chosen = None
        for v in live:
            mask = nbr[v]
            clique = True
            bits = mask
            while bits:
                bit = bits & -bits
                i = bit.bit_length() - 1
                rest = mask ^ bit
                if nbr[i] & rest != rest:
                    clique = False
                    break
                bits ^= bit
            if clique:
                chosen = v
                break
        if chosen is None:
            return None
        factors.append(nbr[chosen].bit_count())
        bit = 1 << chosen
        live.remove(chosen)
        for u in live:
            nbr[u] &= ~bit
    return factors


def _partition_counts(nbr):
    """p[r] for partitions into r nonempty independent sets. Proposition 22.4."""
    n = len(nbr)
    total = 1 << n
    indep = bytearray(total)
    indep[0] = 1
    for mask in range(1, total):
        bit = mask & -mask
        i = bit.bit_length() - 1
        indep[mask] = indep[mask ^ bit] and (nbr[i] & (mask ^ bit)) == 0
    counts = [[0] * (n + 1) for _ in range(total)]
    counts[0][0] = 1
    for mask in range(1, total):
        bit = mask & -mask
        sub = mask
        row = counts[mask]
        while sub:
            if (sub & bit) and indep[sub]:
                prev = counts[mask ^ sub]
                for r, val in enumerate(prev):
                    if val:
                        row[r + 1] += val
            sub = (sub - 1) & mask
    return counts[total - 1]


def _evaluate_partitions(parts, k):
    total = 0
    fall = 1
    for r in range(1, len(parts)):
        fall *= k - r + 1
        if not fall:
            break
        total += parts[r] * fall
    return total


def _count_component(ids, adj, k):
    """χ of one connected loopless component at this k, or None."""
    n = len(ids)
    if n == 1:
        return k
    nbr = _masks_of(ids, adj)
    edges = sum(mask.bit_count() for mask in nbr) // 2
    if edges == n - 1:
        return k * (k - 1) ** (n - 1)
    if all(mask.bit_count() == n - 1 for mask in nbr):
        return _falling(k, n)
    if edges == n and all(mask.bit_count() == 2 for mask in nbr):
        return (k - 1) ** n + ((-1) ** n) * (k - 1)
    factors = _elimination_factors(nbr)
    if factors is not None:
        value = 1
        for degree in factors:
            value *= k - degree
        return value
    if n <= _POLY_LIMIT:
        return _evaluate_partitions(_partition_counts(nbr), k)
    return None


def chromatic_count(ids, edges, k):
    """The number of proper k-colorings. Definition 22.1.

    ids is the vertex set. edges is a sequence of (tail, head, directed).
    k is a nonnegative integer, or None when the typed text is not one.
    A loop forces the count to be 0. Parallel edges and direction do not
    change the count. value stays None when it was not computed.
    """
    report = {
        "empty": False,
        "invalid": k is None,
        "has_loop": False,
        "has_directed": False,
        "has_parallel": False,
        "k": k,
        "value": None,
    }
    if not ids:
        report["empty"] = True
        return report
    present = set(ids)
    adj = {vid: set() for vid in ids}
    pair_count = {}
    for tail, head, directed in edges:
        if tail not in present or head not in present:
            continue
        if tail == head:
            report["has_loop"] = True
            continue
        if directed:
            report["has_directed"] = True
        key = frozenset((tail, head))
        pair_count[key] = pair_count.get(key, 0) + 1
        adj[tail].add(head)
        adj[head].add(tail)
    report["has_parallel"] = any(count > 1 for count in pair_count.values())
    if report["invalid"]:
        return report
    if report["has_loop"]:
        report["value"] = 0
        return report
    if k == 0:
        report["value"] = 0
        return report
    ordered = sorted(ids)
    seen = set()
    comps = []
    for vid in ordered:
        if vid in seen:
            continue
        stack = [vid]
        seen.add(vid)
        comp = []
        while stack:
            u = stack.pop()
            comp.append(u)
            for w in adj[u]:
                if w not in seen:
                    seen.add(w)
                    stack.append(w)
        comps.append(comp)
    if k == 1:
        report["value"] = 0 if pair_count else 1
        return report
    if k == 2:
        bip = all(_component_bipartite(comp, adj) for comp in comps)
        report["value"] = 2 ** len(comps) if bip else 0
        return report
    value = 1
    for comp in comps:
        part = _count_component(comp, adj, k)
        if part is None:
            return report
        value *= part
    report["value"] = value
    return report


def format_chromatic_count(report):
    """Report text for χ(G; k). No highlight."""
    if report["empty"]:
        return "No vertices."
    lines = []
    if report["invalid"]:
        lines.append("k must be a nonnegative integer at most 10000.")
    if report["has_loop"]:
        if report["invalid"]:
            lines.append("A loop admits no proper coloring.")
        else:
            lines.append(f"A loop admits no proper coloring, so χ(G; {report['k']}) = 0.")
    elif not report["invalid"]:
        lines.append(f"k = {report['k']}")
        if report["value"] is None:
            lines.append(f"χ(G; {report['k']}) was not computed.")
        else:
            lines.append(f"χ(G; {report['k']}) = {report['value']}")
    if report["has_directed"]:
        lines.append("Direction is ignored.")
    if report["has_parallel"]:
        lines.append("Parallel edges do not change the coloring.")
    return "\n".join(lines)


# A core larger than this is not scanned for every odd induced cycle.
_BERGE_LIMIT = 16
# Above that limit, combinations of these orders are scanned while they fit.
_HOLE_BUDGET = 1_000_000


def _coloring_structure(ids, edges):
    """Underlying simple graph, plus loop, direction, and parallel flags."""
    report = {
        "empty": not ids,
        "has_loop": False,
        "has_directed": False,
        "has_parallel": False,
        "adj": {vid: set() for vid in ids},
    }
    if not ids:
        return report
    present = set(ids)
    pair_count = {}
    for tail, head, directed in edges:
        if tail not in present or head not in present:
            continue
        if tail == head:
            report["has_loop"] = True
            continue
        if directed:
            report["has_directed"] = True
        key = frozenset((tail, head))
        pair_count[key] = pair_count.get(key, 0) + 1
        report["adj"][tail].add(head)
        report["adj"][head].add(tail)
    report["has_parallel"] = any(count > 1 for count in pair_count.values())
    return report


def _name_order(ids, name_of):
    return sorted(ids, key=lambda vid: (name_of(vid), str(vid)))


def _induced_adj(ids, adj):
    present = set(ids)
    return {vid: {u for u in adj[vid] if u in present} for vid in ids}


def _eliminate(ids, adj):
    """Simplicial deletion. Algorithm 22.2.

    ids are in name order. The smallest remaining simplicial vertex is
    deleted at each step. The second list is the induced subgraph that
    has no simplicial vertex.
    """
    n = len(ids)
    index = {vid: i for i, vid in enumerate(ids)}
    nbr = [0] * n
    for vid in ids:
        bits = 0
        for other in adj[vid]:
            if other in index:
                bits |= 1 << index[other]
        nbr[index[vid]] = bits
    alive = (1 << n) - 1
    order = []
    while alive:
        chosen = None
        mask = alive
        while mask:
            bit = mask & -mask
            i = bit.bit_length() - 1
            neigh = nbr[i] & alive
            clique = True
            bits = neigh
            while bits:
                piece = bits & -bits
                j = piece.bit_length() - 1
                rest = neigh ^ piece
                if nbr[j] & rest != rest:
                    clique = False
                    break
                bits ^= piece
            if clique:
                chosen = i
                break
            mask ^= bit
        if chosen is None:
            break
        order.append(ids[chosen])
        alive ^= 1 << chosen
    core = [ids[i] for i in range(n) if alive & (1 << i)]
    return order, core


def _two_neighbors(mask, nbr, i, anti):
    others = mask ^ (1 << i)
    if anti:
        return others & ~nbr[i]
    return others & nbr[i]


def _is_single_cycle(mask, nbr, anti):
    """True when the masked vertices induce a cycle, or its complement does."""
    length = mask.bit_count()
    if length < 3:
        return False
    start = (mask & -mask).bit_length() - 1
    prev = -1
    cur = start
    seen = 0
    for _step in range(length):
        nxts = _two_neighbors(mask, nbr, cur, anti)
        if nxts.bit_count() != 2:
            return False
        nxt = None
        bits = nxts
        while bits:
            piece = bits & -bits
            j = piece.bit_length() - 1
            bits ^= piece
            if j != prev and (nxt is None or prev < 0):
                nxt = j
        if nxt is None:
            return False
        seen |= 1 << cur
        prev, cur = cur, nxt
    return cur == start and seen == mask


def _mask_vertices(mask, ids):
    verts = []
    bits = mask
    while bits:
        piece = bits & -bits
        verts.append(ids[piece.bit_length() - 1])
        bits ^= piece
    return verts


def _scan_odd_obstructions(ids, adj, name_of, sizes):
    """Smallest odd hole or odd antihole whose order is in sizes.

    Vertices are indexed in name order. An odd hole is an induced cycle
    of odd length at least 5. An odd antihole is an induced complement of
    such a cycle. The Strong Perfect Graph Theorem says a graph is perfect
    exactly when it has neither.
    """
    n = len(ids)
    if n < 5 or not sizes:
        return None
    index = {vid: i for i, vid in enumerate(ids)}
    nbr = [0] * n
    for vid in ids:
        bits = 0
        for other in adj[vid]:
            bits |= 1 << index[other]
        nbr[index[vid]] = bits
    best = None
    limit = 1 << n
    for size in sizes:
        if size > n:
            break
        found = None
        mask = (1 << size) - 1
        while mask < limit:
            for anti, kind, rank in ((False, "hole", 0), (True, "antihole", 1)):
                if size < 5 or size % 2 == 0:
                    continue
                if not _is_single_cycle(mask, nbr, anti):
                    continue
                verts = _mask_vertices(mask, ids)
                key = tuple(sorted((name_of(vid), str(vid)) for vid in verts))
                item = (size, rank, key, verts, kind)
                if found is None or item < found:
                    found = item
            c = mask & -mask
            r = mask + c
            if r <= mask:
                break
            mask = (((r ^ mask) >> 2) // c) | r
        if found is not None:
            best = found
            break
    if best is None:
        return None
    _size, _rank, _key, verts, kind = best
    if kind == "hole":
        return verts, 3, 2
    length = len(verts)
    # Complement of C_{2k+1}: ω = k and χ = k + 1.
    return verts, (length + 1) // 2, length // 2


def _odd_cycle_component(ids, adj, name_of):
    """A component that is an odd cycle of length at least 5, if one exists."""
    if len(ids) < 5:
        return None
    present = set(ids)
    seen = set()
    best = None
    for seed in ids:
        if seed in seen:
            continue
        stack = [seed]
        seen.add(seed)
        comp = []
        while stack:
            u = stack.pop()
            comp.append(u)
            for w in adj[u]:
                if w in present and w not in seen:
                    seen.add(w)
                    stack.append(w)
        if len(comp) < 5 or len(comp) % 2 == 0:
            continue
        if any(len(adj[vid]) != 2 for vid in comp):
            continue
        key = tuple(sorted((name_of(vid), str(vid)) for vid in comp))
        if best is None or key < best[0]:
            best = (key, list(comp))
    if best is None:
        return None
    return best[1]


def _scan_sizes(n):
    """Odd orders to scan, and whether finishing them decides perfection."""
    if n <= _BERGE_LIMIT:
        return list(range(5, n + 1, 2)), True
    sizes = []
    for size in (5, 7, 9):
        if size <= n and math.comb(n, size) <= _HOLE_BUDGET:
            sizes.append(size)
    return sizes, False


def _shortest_path(start, goal, adj, banned, allowed, name_of):
    prev = {start: None}
    queue = deque([start])
    while queue:
        u = queue.popleft()
        nbrs = [v for v in adj[u] if v in allowed and v not in banned and v not in prev]
        nbrs.sort(key=lambda vid: (name_of(vid), str(vid)))
        for v in nbrs:
            prev[v] = u
            if v == goal:
                path = [v]
                while path[-1] != start:
                    path.append(prev[path[-1]])
                path.reverse()
                return path
            queue.append(v)
    return None


def _canon_cycle(cycle, name_of):
    length = len(cycle)
    best = None
    best_ids = None
    for start in range(length):
        for direction in (1, -1):
            seq = [cycle[(start + direction * step) % length] for step in range(length)]
            key = tuple((name_of(vid), str(vid)) for vid in seq)
            if best is None or key < best:
                best = key
                best_ids = seq
    return best_ids


def _chordless_cycle(ids, adj, name_of):
    """One chordless cycle of length at least 4 in this induced subgraph."""
    allowed = set(ids)
    ordered = _name_order(ids, name_of)
    for v in ordered:
        nbrs = [u for u in adj[v] if u in allowed]
        nbrs.sort(key=lambda vid: (name_of(vid), str(vid)))
        banned_base = set(nbrs)
        banned_base.add(v)
        for i, a in enumerate(nbrs):
            for b in nbrs[i + 1:]:
                if b in adj[a]:
                    continue
                banned = set(banned_base)
                banned.discard(a)
                banned.discard(b)
                path = _shortest_path(a, b, adj, banned, allowed, name_of)
                if path is None or len(path) < 3:
                    continue
                return _canon_cycle([v] + path, name_of)
    return None


def _tail_notes(report, parallel_line):
    lines = []
    if report["has_directed"]:
        lines.append("Direction is ignored.")
    if report["has_parallel"]:
        lines.append(parallel_line)
    return lines


def chordal_graph(ids, edges, name_of):
    """Whether G is chordal. Definition 22.17 and Algorithm 22.2.

    ids is the vertex set. edges is a sequence of (tail, head, directed).
    A loop means the graph is not simple. Parallel edges and direction do
    not change the chordless cycles. ordering is the deletion order when
    the graph is chordal. cycle is one chordless cycle otherwise.
    """
    prep = _coloring_structure(ids, edges)
    report = {
        "empty": prep["empty"],
        "has_loop": prep["has_loop"],
        "has_directed": prep["has_directed"],
        "has_parallel": prep["has_parallel"],
        "chordal": None,
        "ordering": [],
        "cycle": [],
    }
    if prep["empty"] or prep["has_loop"]:
        if prep["has_loop"]:
            report["chordal"] = False
        return report
    ordered = _name_order(ids, name_of)
    order, core = _eliminate(ordered, prep["adj"])
    if not core:
        report["chordal"] = True
        report["ordering"] = order
        return report
    report["chordal"] = False
    cycle = _chordless_cycle(core, _induced_adj(core, prep["adj"]), name_of)
    report["cycle"] = cycle or []
    return report


def format_chordal(report, name_of):
    """Report text for chordality. No highlight."""
    if report["empty"]:
        return "No vertices."
    lines = []
    if report["has_loop"]:
        lines.append("A loop is present, so the graph is not simple and not chordal.")
    elif report["chordal"]:
        lines.append("The graph is chordal.")
        names = ", ".join(name_of(vid) for vid in report["ordering"])
        lines.append(f"A simplicial elimination ordering: {names}.")
    else:
        lines.append("The graph is not chordal.")
        if report["cycle"]:
            names = [name_of(vid) for vid in report["cycle"]]
            lines.append("A chordless cycle: " + " — ".join(names + [names[0]]) + ".")
    lines.extend(_tail_notes(report, "Parallel edges do not change the chordless cycles."))
    return "\n".join(lines)


def _core_decision(core, adj, name_of):
    """Yes, no, or unknown for an induced subgraph that has no simplicial vertex.

    A simplicial vertex cannot lie on an odd hole or an odd antihole, and
    deleting one preserves perfection. Bipartite graphs and their complements
    are perfect (Example 22.25). Chordal graphs are perfect (Theorem 22.26),
    and so are their complements by the Perfect Graph Theorem quoted in
    Definition 22.22.
    """
    if not core:
        return True, [], None, None
    if _is_bipartite(core, adj):
        return True, [], None, None
    present = set(core)
    complement = {vid: present - adj[vid] - {vid} for vid in core}
    if _is_bipartite(core, complement):
        return True, [], None, None
    _order, comp_core = _eliminate(_name_order(core, name_of), complement)
    if not comp_core:
        return True, [], None, None
    sizes, complete = _scan_sizes(len(core))
    if not complete:
        cycle = _odd_cycle_component(core, adj, name_of)
        if cycle is not None:
            return False, cycle, 3, 2
        anti = _odd_cycle_component(core, complement, name_of)
        if anti is not None:
            length = len(anti)
            return False, anti, (length + 1) // 2, length // 2
    found = _scan_odd_obstructions(core, adj, name_of, sizes)
    if found is not None:
        verts, chi, omega = found
        return False, verts, chi, omega
    if complete:
        return True, [], None, None
    info = chromatic_invariants(core, _edge_triples(adj), name_of)
    if info["chi"] is not None and info["omega"] is not None and info["chi"] > info["omega"]:
        return False, list(core), info["chi"], info["omega"]
    return None, [], None, None


def _edge_triples(adj):
    seen = set()
    edges = []
    for tail, nbrs in adj.items():
        for head in nbrs:
            key = frozenset((tail, head))
            if key in seen:
                continue
            seen.add(key)
            edges.append((tail, head, False))
    return edges


def perfect_graph(ids, edges, name_of):
    """Whether G is perfect. Definition 22.22.

    ids is the vertex set. edges is a sequence of (tail, head, directed).
    A loop means χ is not defined, so the graph is not perfect. Parallel
    edges and direction do not change χ or ω. witness is an induced
    subgraph with χ(H) > ω(H) when one is named. perfect is None when the
    answer was not computed.
    """
    prep = _coloring_structure(ids, edges)
    report = {
        "empty": prep["empty"],
        "has_loop": prep["has_loop"],
        "has_directed": prep["has_directed"],
        "has_parallel": prep["has_parallel"],
        "perfect": None,
        "witness": [],
        "chi": None,
        "omega": None,
    }
    if prep["empty"] or prep["has_loop"]:
        if prep["has_loop"]:
            report["perfect"] = False
        return report
    ordered = _name_order(ids, name_of)
    _order, core = _eliminate(ordered, prep["adj"])
    perfect, witness, chi, omega = _core_decision(core, _induced_adj(core, prep["adj"]), name_of)
    report["perfect"] = perfect
    report["witness"] = witness
    report["chi"] = chi
    report["omega"] = omega
    return report


def format_perfect(report, name_of):
    """Report text for perfection. No highlight."""
    if report["empty"]:
        return "No vertices."
    lines = []
    if report["has_loop"]:
        lines.append("A loop admits no proper coloring, so the graph is not perfect.")
    elif report["perfect"] is True:
        lines.append("The graph is perfect.")
    elif report["perfect"] is False:
        lines.append("The graph is not perfect.")
        names = ", ".join(name_of(vid) for vid in _name_order(report["witness"], name_of))
        lines.append(f"An induced subgraph H: {names}.")
        lines.append(f"χ(H) = {report['chi']} and ω(H) = {report['omega']}.")
    else:
        lines.append("Whether this graph is perfect was not computed.")
    lines.extend(_tail_notes(report, "Parallel edges do not change the coloring."))
    return "\n".join(lines)


class WalkWizard(tk.Toplevel):
    KINDS = ("Walk", "Trail", "Path", "Circuit", "Cycle")

    def __init__(self, app):
        super().__init__(app)
        self.app = app
        self.title("Walk Analysis")
        self.configure(bg="white")
        self.history = ["home"]
        self.hindex = 0
        self.kind = None
        self.shown = 0
        bar = tk.Frame(self, bg="white")
        bar.pack(fill="x")
        flat_button(bar, text="← Back", fg="black", bg="white", command=self.back).pack(side="left", padx=4, pady=4)
        flat_button(bar, text="Forward →", fg="black", bg="white", command=self.forward).pack(side="left", padx=4)
        self.body = tk.Frame(self, bg="white")
        self.body.pack(fill="both", expand=True, padx=8, pady=8)
        self.render()

    def clear(self):
        for w in self.body.winfo_children():
            w.destroy()

    def go(self, page):
        self.history = self.history[: self.hindex + 1] + [page]
        self.hindex += 1
        self.render()

    def back(self):
        if self.hindex > 0:
            self.hindex -= 1
            self.render()

    def forward(self):
        if self.hindex + 1 < len(self.history):
            self.hindex += 1
            self.render()

    def render(self):
        self.clear()
        page = self.history[self.hindex]
        if page == "home":
            tk.Label(self.body, text="Choose an object", fg="black", bg="white").pack(anchor="w")
            for k in self.KINDS:
                flat_button(self.body, text=k, fg="black", bg="white",
                          command=lambda x=k: self.go(("kind", x))).pack(fill="x", pady=2)
            return
        if page[0] == "kind":
            self.kind = page[1]
            tk.Label(self.body, text=self.kind, fg="black", bg="white",
                     font=("Helvetica", 12, "bold")).pack(anchor="w")
            for lab, code in (("Longest", "long"), ("Shortest", "short"), ("How many?", "count")):
                flat_button(self.body, text=f"{lab} {self.kind}", fg="black", bg="white",
                          command=lambda c=code: self.go(("act", self.kind, c))).pack(fill="x", pady=2)
            return
        if page[0] == "act":
            self.show_action(page[1], page[2])

    def show_action(self, kind, code):
        app = self.app
        info, objs = app._walk_inventory(kind)
        tk.Label(self.body, text=info, fg="black", bg="white", justify="left", wraplength=360).pack(anchor="w")
        if objs:
            row = tk.Frame(self.body, bg="white")
            row.pack(anchor="w", pady=6)
            tk.Label(row, text="Highlight #", fg="black", bg="white").pack(side="left")
            nbox = tk.Entry(row, width=5, fg="black", bg="white")
            nbox.insert(0, "1")
            nbox.pack(side="left", padx=4)
            tk.Label(row, text="color", fg="black", bg="white").pack(side="left")
            cbox = tk.Entry(row, width=10, fg="black", bg="white")
            cbox.insert(0, "blue")
            cbox.pack(side="left", padx=4)

            def paint():
                try:
                    i = int(nbox.get()) - 1
                except ValueError:
                    return
                if not (0 <= i < len(objs)):
                    messagebox.showerror("Walk Analysis", "That index is not in the current list.")
                    return
                app._paint_vertex_seq(objs[i], app._parse_color(cbox.get(), "#1f77b4"))

            flat_button(self.body, text="Highlight this one", fg="black", bg="white", command=paint).pack(pady=4)

            def more():
                self.shown = min(len(objs), self.shown + 10 if self.shown else 10)
                self.render()

            flat_button(self.body, text="List / show 10 more", fg="black", bg="white", command=more).pack()
            if self.shown:
                box = tk.Text(self.body, width=48, height=10, fg="black", bg="white")
                box.pack(pady=4)
                for i, seq in enumerate(objs[: self.shown], 1):
                    labs = "-".join(app._vlabel(app.v_by_id(v)) for v in seq)
                    box.insert("end", f"{i}. {labs}\n")
                box.configure(state="disabled")


class AnalysisMixin:
    def _record(self, category, body):
        body = (body or "").strip()
        if not body:
            return
        self.analysis_log = [(c, t) for c, t in self.analysis_log if c != category]
        self.analysis_log.append((category, body))
    def _set_algo_hud(self, text):
        self.algo_hud_text = text
        self.metric_hud_text = text
        if hasattr(self, "hud"):
            self.hud.config(text=text)
    def _parse_color(self, text, default="#d62728"):
        t = (text or "").strip().lower()
        named = {"red": "#d62728", "blue": "#1f77b4", "green": "#2ca02c", "yellow": "#e6c200",
                 "orange": "#ff7f0e", "purple": "#9467bd", "black": "#000000", "cyan": "#17becf"}
        if t in named: return named[t]
        if t.startswith("#") and len(t) in (4, 7): return t
        return default
    def _result_window(self, title, body):
        self._record(title, body)
        win, _fill = acquire(self, f"result:{title}", title, width=560, height=400, rebuild=True)
        tk.Label(win, text=title, fg="black", bg="white", font=("Helvetica", 12, "bold")).pack(anchor="w", padx=12, pady=(10, 4))
        box = tk.Text(win, width=52, height=14, fg="black", bg="white", wrap="word")
        box.pack(fill="both", expand=True, padx=12, pady=6)
        box.insert("1.0", self._scope_note() + "\n\n" + body)
        box.configure(state="disabled")
        return win
    def analyze_dialog(self):
        existing = getattr(self, "_analyze_win", None)
        if existing is not None:
            try:
                if existing.winfo_exists():
                    existing.deiconify()
                    existing.lift()
                    existing.focus_force()
                    return existing
            except tk.TclError:
                pass
        win = tk.Toplevel(self)
        win.title("Analyze")
        win.configure(bg="white")
        win.geometry("980x640")
        win.minsize(640, 360)
        self._analyze_win = win

        def forget(event, win=win):
            if event.widget is not win:
                return
            if getattr(self, "_analyze_win", None) is win:
                self._analyze_win = None

        win.bind("<Destroy>", forget, add="+")
        tk.Label(win, text="Analyze", fg="black", bg="white",
                 font=("Helvetica", 12, "bold")).pack(anchor="w", padx=12, pady=(8, 2))
        outer = tk.Frame(win, bg="white")
        outer.pack(fill="both", expand=True, padx=8, pady=(0, 4))
        scroll = tk.Scrollbar(outer, orient="vertical")
        canvas = tk.Canvas(outer, bg="white", highlightthickness=0, yscrollcommand=scroll.set)
        scroll.config(command=canvas.yview)
        scroll.pack(side="right", fill="y")
        canvas.pack(side="left", fill="both", expand=True)
        host = tk.Frame(canvas, bg="white")
        window_id = canvas.create_window((0, 0), window=host, anchor="nw")

        def fit_inner(_event=None):
            box = canvas.bbox("all")
            if box is not None:
                canvas.configure(scrollregion=box)

        def fit_width(event):
            canvas.itemconfigure(window_id, width=event.width)

        host.bind("<Configure>", fit_inner)
        canvas.bind("<Configure>", fit_width)
        for heading, rows in menu_sections():
            tk.Label(
                host, text=heading, fg="black", bg="white", anchor="w",
                font=("Helvetica", 12, "bold"),
            ).pack(fill="x", padx=8, pady=(10, 2))
            grid = tk.Frame(host, bg="white")
            grid.pack(fill="x", padx=4)
            grid.columnconfigure(0, weight=1)
            grid.columnconfigure(1, weight=1)
            for index, op in enumerate(rows):
                _key, _label, method, tip, _concepts, _algo, _new = op
                label = menu_label(op)
                row = tk.Frame(grid, bg="white")
                row.grid(row=index // 2, column=index % 2, sticky="ew", padx=4, pady=2)
                name = tk.Label(row, text=label, fg="black", bg="white", anchor="w")
                name.pack(side="left", fill="x", expand=True)
                button = flat_button(row, text="View", fg="black", bg="white", command=getattr(self, method))
                button.pack(side="right")
                Tooltip(name, tip, delay_ms=450)
                Tooltip(button, tip, delay_ms=450)
        flat_button(win, text="Clear highlights", fg="black", bg="white", command=self._clear_paints).pack(pady=6)

        def wheel(event):
            delta = getattr(event, "delta", 0) or 0
            if delta:
                steps = int(-delta / 120) or (-1 if delta > 0 else 1)
            elif getattr(event, "num", None) == 4:
                steps = -1
            elif getattr(event, "num", None) == 5:
                steps = 1
            else:
                return
            canvas.yview_scroll(steps, "units")
            return "break"

        def bind_wheel(widget):
            widget.bind("<MouseWheel>", wheel)
            widget.bind("<Button-4>", wheel)
            widget.bind("<Button-5>", wheel)
            for child in widget.winfo_children():
                bind_wheel(child)

        bind_wheel(canvas)
        bind_wheel(host)
        return win
    def _an_walk(self):
        existing = getattr(self, "_walk_wizard", None)
        if existing is not None:
            try:
                if existing.winfo_exists():
                    existing.deiconify()
                    existing.lift()
                    existing.focus_force()
                    return existing
            except tk.TclError:
                pass
        win = WalkWizard(self)
        self._walk_wizard = win
        place_near(self, win, 640, 460)

        def forget(event, win=win):
            if event.widget is not win:
                return
            if getattr(self, "_walk_wizard", None) is win:
                self._walk_wizard = None

        win.bind("<Destroy>", forget, add="+")
        return win

    def _clear_paints(self):
        self.yellow_v.clear(); self.paint_verts.clear(); self.paint_edges.clear(); self.redraw()
    def _highlighted_graph_count(self):
        """Connected pieces in the highlight. Each piece is one graph."""
        verts, edges = self._active_subgraph()
        neighbors = {v["id"]: [] for v in verts}
        for edge in edges:
            a, b = edge["u"], edge["v"]
            if a == b or a not in neighbors or b not in neighbors:
                continue
            neighbors[a].append(b)
            neighbors[b].append(a)
        seen = set()
        count = 0
        for start in neighbors:
            if start in seen:
                continue
            count += 1
            stack = [start]
            seen.add(start)
            while stack:
                node = stack.pop()
                for nxt in neighbors[node]:
                    if nxt not in seen:
                        seen.add(nxt)
                        stack.append(nxt)
        return count

    def _an_count_graphs(self):
        if not self.selected_v and not self.selected_e:
            self._result_window("Count Graphs", "Highlight graphs first.")
            return
        count = self._highlighted_graph_count()
        noun = "graph" if count == 1 else "graphs"
        self._result_window("Count Graphs", f"{count} {noun}")

    def _an_nverts(self):
        verts, _ = self._active_subgraph()
        self._result_window("Total Vertex Amount", str(len(verts)))
    def _an_deg_each(self):
        deg = self._degree_map(); verts, _ = self._active_subgraph()
        self._result_window("Degree Per Vertex", "\n".join(f"{self._vlabel(v)}: {deg[v['id']]}" for v in verts) or "None")
    def _an_max_vertex(self):
        verts, _ = self._active_subgraph()
        if not verts:
            self._result_window("Maximal Vertex", "No vertices."); return
        deg = self._degree_map(); m = max(deg.values())
        tops = [v for v in verts if deg[v["id"]] == m]
        self.yellow_v = {v["id"] for v in tops}; self.redraw()
        self._result_window("Maximal Vertex", f"Maximum degree: {m}\n" + "\n".join(self._vlabel(v) for v in tops))
    def _an_nedges(self):
        _, edges = self._active_subgraph()
        self._result_window("Total Edges", str(len(edges)))
    def _articulation_points(self):
        nb = self._undirected_neighbors(); tin, low, parent, cuts, timer = {}, {}, {}, set(), [0]
        def dfs(u):
            tin[u] = low[u] = timer[0]; timer[0] += 1; children = 0
            for v in nb[u]:
                if v not in tin:
                    parent[v] = u; children += 1; dfs(v); low[u] = min(low[u], low[v])
                    if parent.get(u) is not None and low[v] >= tin[u]: cuts.add(u)
                elif v != parent.get(u):
                    low[u] = min(low[u], tin[v])
            if parent.get(u) is None and children > 1: cuts.add(u)
        for u in nb:
            if u not in tin: dfs(u)
        return sorted(cuts)
    def _an_cuts(self):
        cuts = self._articulation_points()
        win = self._result_window("Total Cut-Vertices", f"Total: {len(cuts)}\n" + "\n".join(self._vlabel(self.v_by_id(i)) for i in cuts))
        flat_button(win, text="Highlight", fg="black", bg="white",
                  command=lambda: (self.paint_verts.extend((i, "#e6c200") for i in cuts), self.redraw())).pack(pady=6)
    def _bridges(self):
        _, edges = self._active_subgraph()
        pair_count = {}
        for e in edges:
            if e["u"] == e["v"]: continue
            key = tuple(sorted((e["u"], e["v"]))); pair_count[key] = pair_count.get(key, 0) + 1
        nb = self._undirected_neighbors(); tin, low, parent, br, timer = {}, {}, {}, [], [0]
        def dfs(u):
            tin[u] = low[u] = timer[0]; timer[0] += 1
            for v in nb[u]:
                if v not in tin:
                    parent[v] = u; dfs(v); low[u] = min(low[u], low[v])
                    if low[v] > tin[u] and pair_count.get(tuple(sorted((u, v))), 0) == 1:
                        br.append((u, v))
                elif v != parent.get(u):
                    low[u] = min(low[u], tin[v])
        for u in nb:
            if u not in tin: dfs(u)
        return br
    def _an_bridges(self):
        br = self._bridges()
        win = self._result_window("Total Cut-Edges", f"Total: {len(br)}\n" + "\n".join(
            f"{self._vlabel(self.v_by_id(a))} — {self._vlabel(self.v_by_id(b))}" for a, b in br))
        def hl():
            for a, b in br:
                eid = self._edge_between(a, b)
                if eid: self.paint_edges.append((eid, "#ff7f0e"))
            self.redraw()
        flat_button(win, text="Highlight", fg="black", bg="white", command=hl).pack(pady=6)
    def _an_kappa(self):
        verts, edges = self._active_subgraph()
        if not verts:
            self._result_window("Connectivity κ", "No vertices.")
            return
        kappa, separator = vertex_connectivity(self._undirected_neighbors())
        has_loop = any(e["u"] == e["v"] for e in edges)
        body = format_kappa(kappa, separator, len(verts), lambda i: self._vsig(self.v_by_id(i)), has_loop)
        if separator:
            self.paint_verts.extend((i, "#e6c200") for i in separator)
            self.redraw()
        self._result_window("Connectivity κ", body)
    def _edge_bundle(self):
        """Loopless edges of the active subgraph, as (id, u, v), plus δ and κ."""
        verts, edges = self._active_subgraph()
        ids = [v["id"] for v in verts]
        bundle = [(e["id"], e["u"], e["v"]) for e in edges]
        has_loop = any(u == v for _eid, u, v in bundle)
        simple = {i: set() for i in ids}
        degree = {i: 0 for i in ids}
        for _eid, u, v in bundle:
            if u == v or u not in simple or v not in simple:
                continue
            simple[u].add(v)
            simple[v].add(u)
            degree[u] += 1
            degree[v] += 1
        kappa, _separator = vertex_connectivity(simple)
        delta = 0 if len(ids) <= 1 else min(degree.values())
        return ids, bundle, has_loop, kappa, delta
    def _an_edge_connectivity(self):
        verts, _edges = self._active_subgraph()
        if not verts:
            self._result_window("Edge-connectivity κ′", "No vertices.")
            return
        ids, bundle, has_loop, kappa, delta = self._edge_bundle()
        kappa_prime, cut = edge_connectivity(ids, bundle)
        ends = {e[0]: (e[1], e[2]) for e in bundle}

        def edge_name(eid):
            u, v = ends[eid]
            a = self._vsig(self.v_by_id(u))
            b = self._vsig(self.v_by_id(v))
            return " — ".join(sorted((a, b)))

        labels = None if cut is None else [edge_name(eid) for eid in cut]
        body = format_edge_connectivity(kappa_prime, labels, kappa, delta, has_loop)
        if cut:
            self.paint_edges.extend((eid, "#e6c200") for eid in cut)
            self.redraw()
        self._result_window("Edge-connectivity κ′", body)
    def _bond_body(self):
        ids, bundle, has_loop, _kappa, _delta = self._edge_bundle()
        found, disconnected = find_bonds(ids, bundle)
        ends = {e[0]: (e[1], e[2]) for e in bundle}

        def edge_name(eid):
            u, v = ends[eid]
            a = self._vsig(self.v_by_id(u))
            b = self._vsig(self.v_by_id(v))
            return " — ".join(sorted((a, b)))

        labels = [[edge_name(eid) for eid in cut] for cut in found]
        return format_bonds(labels, disconnected, has_loop)
    def _an_bonds(self):
        verts, _edges = self._active_subgraph()
        if not verts:
            self._result_window("Bonds", "No vertices.")
            return
        self._result_window("Bonds", self._bond_body())
    def _block_body(self):
        verts, edges = self._active_subgraph()
        ids = [v["id"] for v in verts]
        bundle = [(e["id"], e["u"], e["v"]) for e in edges]
        has_loop = any(u == v for _eid, u, v in bundle)
        found = find_blocks(ids, bundle)
        ends = {eid: (u, v) for eid, u, v in bundle if u != v}

        def edge_name(eid):
            u, v = ends[eid]
            a = self._vsig(self.v_by_id(u))
            b = self._vsig(self.v_by_id(v))
            return " — ".join(sorted((a, b)))

        rows = []
        for block_verts, block_edges in found:
            names = sorted(self._vsig(self.v_by_id(v)) for v in block_verts)
            labels = [edge_name(eid) for eid in block_edges]
            rows.append((block_kind(len(block_verts), len(block_edges)), names, labels))
        return format_blocks(rows, has_loop)
    def _an_blocks(self):
        verts, _edges = self._active_subgraph()
        if not verts:
            self._result_window("Blocks", "No vertices.")
            return
        self._result_window("Blocks", self._block_body())
    def _an_local(self):
        # The pair is the only input. Selecting those two vertices would shrink
        # the scope to the edges between them, so the pair is chosen here.
        verts, _edges = self._active_subgraph()
        if not verts:
            return self._result_window("Local connectivity", "No vertices.")
        if len(verts) < 2:
            return self._result_window("Local connectivity", "A pair needs two vertices.")
        win, fill = acquire(self, "local-connectivity", "Local connectivity", width=460, height=240, rebuild=True)
        if not fill:
            return win
        tk.Label(win, text="Choose the pair of vertices.", fg="black", bg="white").pack(anchor="w", padx=12, pady=(10, 4))
        tk.Label(win, text="The calculation uses the current scope.", fg="black", bg="white").pack(anchor="w", padx=12)
        names = [self._vsig(v) for v in verts]
        by_sig = {self._vsig(v): v["id"] for v in verts}
        x_var = tk.StringVar(value=names[0])
        y_var = tk.StringVar(value=names[1])
        win.x_var = x_var
        win.y_var = y_var
        row = tk.Frame(win, bg="white")
        row.pack(anchor="w", padx=12, pady=8)
        tk.Label(row, text="x", fg="black", bg="white").pack(side="left")
        tk.OptionMenu(row, x_var, *names).pack(side="left", padx=(4, 12))
        tk.Label(row, text="y", fg="black", bg="white").pack(side="left")
        tk.OptionMenu(row, y_var, *names).pack(side="left", padx=4)

        def go():
            xs, ys = x_var.get(), y_var.get()
            if xs == ys or xs not in by_sig or ys not in by_sig:
                win.destroy()
                self._result_window("Local connectivity", "Choose two distinct vertices.")
                return
            win.destroy()
            self._report_local(by_sig[xs], by_sig[ys])

        flat_button(win, text="Run", fg="black", bg="white", command=go).pack(pady=8)
        return win
    def _report_local(self, x, y):
        verts, edges = self._active_subgraph()
        ids = [v["id"] for v in verts]
        if x not in ids or y not in ids or x == y:
            return self._result_window("Local connectivity", "Choose two distinct vertices in the current scope.")
        bundle = [(e["id"], e["u"], e["v"], bool(e.get("directed"))) for e in edges]
        report = local_connectivity(ids, bundle, x, y)

        def lab(i):
            return self._vsig(self.v_by_id(i))

        ends = {e["id"]: (e["u"], e["v"]) for e in edges}

        def edge_name(eid):
            u, v = ends[eid]
            return " — ".join(sorted((lab(u), lab(v))))

        cut = report["vertex_cut"]
        cut_names = None if cut is None else [lab(i) for i in cut]
        vertex_paths = [[lab(i) for i in path] for path, _eids in report["vertex_paths"]]
        edge_paths = [[lab(i) for i in path] for path, _eids in report["edge_paths"]]
        edge_cut_names = [edge_name(eid) for eid in report["edge_cut"]]
        body = format_local(
            lab(x), lab(y), report, cut_names, vertex_paths, edge_cut_names, edge_paths,
        )
        if cut:
            self.paint_verts.extend((i, "#e6c200") for i in cut)
            self.redraw()
        return self._result_window("Local connectivity", body)
    def _an_flow(self):
        # Source and sink are the inputs. Selecting those two vertices would
        # shrink the scope to the edges between them, so they are chosen here.
        verts, _edges = self._active_subgraph()
        if not verts:
            return self._result_window("Maximum flow", "No vertices.")
        if len(verts) < 2:
            return self._result_window("Maximum flow", "A source and a sink need two vertices.")
        win, fill = acquire(self, "maximum-flow", "Maximum flow", width=460, height=320, rebuild=True)
        if not fill:
            return win
        tk.Label(win, text="Choose the source and the sink.", fg="black", bg="white").pack(anchor="w", padx=12, pady=(10, 4))
        tk.Label(win, text="The calculation uses the current scope.", fg="black", bg="white").pack(anchor="w", padx=12)
        names = [self._vsig(v) for v in verts]
        by_sig = {self._vsig(v): v["id"] for v in verts}
        source_var = tk.StringVar(value=names[0])
        sink_var = tk.StringVar(value=names[1])
        win.source_var = source_var
        win.sink_var = sink_var
        row = tk.Frame(win, bg="white")
        row.pack(anchor="w", padx=12, pady=8)
        tk.Label(row, text="Source", fg="black", bg="white").pack(side="left")
        tk.OptionMenu(row, source_var, *names).pack(side="left", padx=(4, 12))
        tk.Label(row, text="Sink", fg="black", bg="white").pack(side="left")
        tk.OptionMenu(row, sink_var, *names).pack(side="left", padx=4)
        do = tk.StringVar(value="yes")
        win.highlight_var = do
        tk.Label(win, text="Highlight results on the graph?", fg="black", bg="white").pack(anchor="w", padx=12, pady=(8, 4))
        tk.Radiobutton(win, text="Yes", variable=do, value="yes", fg="black", bg="white", selectcolor="white").pack(anchor="w", padx=12)
        tk.Radiobutton(win, text="No", variable=do, value="no", fg="black", bg="white", selectcolor="white").pack(anchor="w", padx=12)
        color_row = tk.Frame(win, bg="white")
        color_row.pack(anchor="w", padx=12, pady=4)
        tk.Label(color_row, text="Color", fg="black", bg="white").pack(side="left")
        color = tk.Entry(color_row, width=12, fg="black", bg="white")
        color.insert(0, "blue")
        color.pack(side="left", padx=4)
        win.color_entry = color
        tk.Label(win, text="Opacity", fg="black", bg="white").pack(anchor="w", padx=12)
        alpha = tk.Scale(win, from_=10, to=100, orient="horizontal", bg="white", fg="black")
        alpha.set(80)
        alpha.pack(fill="x", padx=12)
        win.opacity = alpha

        def go():
            ss, tt = source_var.get(), sink_var.get()
            if ss == tt or ss not in by_sig or tt not in by_sig:
                win.destroy()
                self._result_window("Maximum flow", "Choose two distinct vertices.")
                return
            do_hl = do.get() == "yes"
            chosen = self._parse_color(color.get(), "#1f77b4")
            opacity = alpha.get() / 100.0
            win.destroy()
            self._report_flow(by_sig[ss], by_sig[tt], do_hl, chosen, opacity)

        flat_button(win, text="Run", fg="black", bg="white", command=go).pack(pady=8)
        return win
    def _report_flow(self, source, sink, do_hl, color, alpha):
        verts, edges = self._active_subgraph()
        ids = [v["id"] for v in verts]
        if source not in ids or sink not in ids or source == sink:
            return self._result_window("Maximum flow", "Choose two distinct vertices.")
        bundle = []
        defaulted = False
        problems = []
        for e in edges:
            amount, used_default, problem = flow_capacity(e.get("user_weight"))
            if problem:
                problems.append(problem)
                continue
            if e["u"] != e["v"] and used_default:
                defaulted = True
            bundle.append((e["id"], e["u"], e["v"], bool(e.get("directed")), amount))
        if problems:
            lines = []
            if "negative" in problems:
                lines.append("Capacities must be nonnegative.")
            if "bad" in problems:
                lines.append("A capacity must be a nonnegative number.")
            return self._result_window("Maximum flow", "\n".join(lines))
        report = maximum_flow(ids, bundle, source, sink)

        def lab(i):
            return self._vsig(self.v_by_id(i))

        body = format_flow(lab(source), lab(sink), report, lab, defaulted)
        if do_hl:
            col = self._blend(color, alpha)
            painted = False
            for item in report["cut"]:
                if item["capacity"] > 0:
                    self.paint_edges.append((item["id"], col))
                    painted = True
            if painted:
                self.redraw()
        return self._result_window("Maximum flow", body)
    def _an_is_complete(self):
        verts, _ = self._active_subgraph(); n = len(verts)
        if n <= 1:
            self._result_window("Complete Graph?", "Yes" if n == 1 else "No vertices."); return
        nb = self._undirected_neighbors(); ids = [v["id"] for v in verts]
        ok = all(j in nb[i] for a, i in enumerate(ids) for j in ids[a + 1:])
        self._result_window("Complete Graph?", "Yes" if ok else "No")
    def _an_regular(self):
        verts, _ = self._active_subgraph()
        if not verts:
            self._result_window("k-regular graph?", "No vertices."); return
        deg = list(self._degree_map().values())
        self._result_window("k-regular graph?", f"Yes\nk = {deg[0]}" if all(d == deg[0] for d in deg) else "No")
    def _an_bipartite(self):
        color, ok = self._bipartition()
        win, _fill = acquire(self, "bipartite", "Bipartite", width=420, height=220, rebuild=True)
        tk.Label(win, text="Yes" if ok else "No", fg="black", bg="white", font=("Helvetica", 14, "bold")).pack(pady=10)
        if ok and self.vertices:
            def yes():
                verts, _ = self._active_subgraph()
                left = [v for v in verts if color.get(v["id"]) == 0]
                right = [v for v in verts if color.get(v["id"]) == 1]
                if verts:
                    cx = sum(v["x"] for v in verts) / len(verts); cy = sum(v["y"] for v in verts) / len(verts)
                else:
                    cx = cy = 0
                for i, v in enumerate(left):
                    v["x"], v["y"] = cx - 2 * GRID, cy + (i - (len(left) - 1) / 2) * GRID
                for i, v in enumerate(right):
                    v["x"], v["y"] = cx + 2 * GRID, cy + (i - (len(right) - 1) / 2) * GRID
                self._drop_lod()
                self.commit(); self.redraw(); win.destroy()
            flat_button(win, text="Rearrange into stable sets", fg="black", bg="white", command=yes).pack(pady=6)
        flat_button(win, text="Close", fg="black", bg="white", command=win.destroy).pack(pady=6)
    def _bipartition(self):
        nb = self._undirected_neighbors(); color = {}
        verts, _ = self._active_subgraph()
        for start in [v["id"] for v in verts]:
            if start in color: continue
            color[start] = 0; q = [start]
            while q:
                u = q.pop(0)
                for v in nb[u]:
                    if v not in color:
                        color[v] = 1 - color[u]; q.append(v)
                    elif color[v] == color[u]:
                        return {}, False
        return color, True
    def _simple_cycles(self):
        nb = self._undirected_neighbors(); verts, _ = self._active_subgraph()
        ids = [v["id"] for v in verts]; found = set()
        def canon(path):
            vs = path[:]
            rots = [tuple(vs[i:] + vs[:i]) for i in range(len(vs))]
            rev = list(reversed(vs))
            rots += [tuple(rev[i:] + rev[:i]) for i in range(len(vs))]
            return min(rots)
        def dfs(start, u, path, seen):
            for v in nb[u]:
                if v == start and len(path) >= 3:
                    found.add(canon(path))
                elif v not in seen and v >= start:
                    seen.add(v); path.append(v); dfs(start, v, path, seen); path.pop(); seen.remove(v)
        for s in ids:
            dfs(s, s, [s], {s})
        by = {}
        for cyc in found:
            by.setdefault(len(cyc), []).append(cyc)
        return by
    def _an_cycles(self):
        by = self._simple_cycles()
        if not by:
            self._result_window("Cycle Present?", "No"); return
        lines = ["Yes"] + [f"{len(by[L])} distinct {L}-cycles" for L in sorted(by)]
        win = self._result_window("Cycle Present?", "\n".join(lines))
        def trace():
            for L, lst in by.items():
                for cyc in lst[:2]:
                    self._paint_cycle(cyc, "#d62728")
            self.redraw()
        flat_button(win, text="Trace some cycles (red)", fg="black", bg="white", command=trace).pack(pady=6)
    def _paint_cycle(self, cyc, col):
        verts = list(cyc)
        for a, b in zip(verts, verts[1:] + verts[:1]):
            eid = self._edge_between(a, b)
            if eid: self.paint_edges.append((eid, col))
    def _edge_between(self, a, b):
        family = self._pair_edges(a, b)
        return family[0]["id"] if family else None
    def _undirected_connected_ignoring_isolated(self):
        _, edges = self._active_subgraph()
        used = set()
        for e in edges:
            used.add(e["u"]); used.add(e["v"])
        if not used: return True
        nb = self._undirected_neighbors(); start = next(iter(used)); seen = {start}; q = [start]
        while q:
            u = q.pop()
            for v in nb.get(u, []):
                if v not in seen:
                    seen.add(v); q.append(v)
        return used <= seen
    def _eulerian_paths(self):
        verts, edges = self._active_subgraph()
        if not edges or not self._undirected_connected_ignoring_isolated():
            return []
        deg = self._degree_map()
        odd = [i for i, d in deg.items() if d % 2 == 1]
        if len(odd) not in (0, 2):
            return []
        inc = {v["id"]: [] for v in verts}
        for e in edges:
            if e["u"] in inc: inc[e["u"]].append(e["id"])
            if e["u"] != e["v"] and e["v"] in inc: inc[e["v"]].append(e["id"])
        other = {e["id"]: (e["u"], e["v"]) for e in edges}
        found = []
        def dfs(u, used, trail):
            if len(found) >= 80: return
            if len(trail) == len(edges):
                found.append(list(trail)); return
            for eid in inc.get(u, []):
                if eid in used: continue
                a, b = other[eid]; w = b if a == u else a
                used.add(eid); trail.append(eid); dfs(w, used, trail); trail.pop(); used.remove(eid)
        for s in (odd or list(inc)):
            dfs(s, set(), [])
            if len(found) >= 80: break
        return found
    def _an_euler(self):
        paths = self._eulerian_paths(); self._euler_paths = paths
        odd = [vid for vid, d in self._degree_map().items() if d % 2 == 1]
        _, edges = self._active_subgraph()
        exists = len(odd) in (0, 2) and self._undirected_connected_ignoring_isolated() and bool(edges)
        lines = ["Yes" if exists else "No"]
        if exists:
            lines.append(f"Enumerated Eulerian paths: {len(paths)}" + ("+" if len(paths) >= 80 else ""))
        win = self._result_window("Eulerian Path", "\n".join(lines))
        if exists and paths:
            def paint():
                for eid in paths[0]:
                    self.paint_edges.append((eid, "#1f77b4"))
                self.redraw()
            flat_button(win, text="Trace path 1 (blue)", fg="black", bg="white", command=paint).pack(pady=6)
    def _an_color_vertices(self):
        verts, _ = self._active_subgraph()
        if not verts:
            messagebox.showinfo("Color Vertices", "No vertices."); return
        palette = ["#d62728", "#1f77b4", "#2ca02c", "#e6c200", "#ff7f0e", "#9467bd"]
        coloring = self._color_graph(None)
        if coloring is None:
            messagebox.showerror("Color Vertices", "Could not color."); return
        for v in verts:
            v["fill"] = palette[coloring.get(v["id"], 0) % len(palette)]
        self.commit(); self.redraw()
        messagebox.showinfo("Color Vertices", f"Used {max(coloring.values())+1 if coloring else 0} colors.")
    def _color_graph(self, kmax):
        verts, edges = self._active_subgraph()
        ids = [v["id"] for v in verts]
        nb = {i: set() for i in ids}
        for e in edges:
            if e["u"] != e["v"] and e["u"] in nb and e["v"] in nb:
                nb[e["u"]].add(e["v"]); nb[e["v"]].add(e["u"])
        order = sorted(ids, key=lambda i: len(nb[i]), reverse=True)
        col = {}
        for u in order:
            used = {col[v] for v in nb[u] if v in col}
            c = 0
            while c in used: c += 1
            if kmax is not None and c >= kmax: return None
            col[u] = c
        return col
    def _an_proper_coloring(self):
        # The colors are the input. The assignment is checked on the current
        # scope and is stored only when it is proper.
        verts, _edges = self._active_subgraph()
        if not verts:
            return self._result_window("Proper coloring", "No vertices.")
        win, fill = acquire(self, "proper-coloring", "Proper coloring", width=520, height=460, rebuild=True)
        if not fill:
            return win
        tk.Label(win, text="Give each vertex a color.", fg="black", bg="white").pack(anchor="w", padx=12, pady=(10, 2))
        tk.Label(win, text="Adjacent vertices need different colors.", fg="black", bg="white").pack(anchor="w", padx=12)
        tk.Label(
            win,
            text="A positive integer, a color name, or a hex color. Integers 1 through 8 are red, blue, green, yellow, orange, purple, cyan, and black.",
            fg="black", bg="white", wraplength=420, justify="left",
        ).pack(anchor="w", padx=12, pady=(2, 6))
        outer = tk.Frame(win, bg="white")
        outer.pack(fill="both", expand=True, padx=12, pady=4)
        canvas = tk.Canvas(outer, bg="white", highlightthickness=0, width=360, height=min(280, 28 * len(verts) + 8))
        scroll = tk.Scrollbar(outer, orient="vertical", command=canvas.yview)
        inner = tk.Frame(canvas, bg="white")
        inner.bind("<Configure>", lambda _e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.create_window((0, 0), window=inner, anchor="nw")
        canvas.configure(yscrollcommand=scroll.set)
        canvas.pack(side="left", fill="both", expand=True)
        scroll.pack(side="right", fill="y")
        entries = {}
        for vertex in sorted(verts, key=self._vsig):
            row = tk.Frame(inner, bg="white")
            row.pack(fill="x", pady=1)
            tk.Label(row, text=self._vsig(vertex), width=14, anchor="w", fg="black", bg="white").pack(side="left")
            var = tk.StringVar(value=self._color_prefill(vertex))
            tk.Entry(row, textvariable=var, width=16, fg="black", bg="white").pack(side="left")
            entries[vertex["id"]] = var
        win.color_vars = entries

        def go():
            chosen = {vid: var.get() for vid, var in entries.items()}
            win.destroy()
            self._report_proper_coloring(chosen)

        win.run_button = flat_button(win, text="Run", fg="black", bg="white", command=go)
        win.run_button.pack(pady=8)
        return win
    def _color_prefill(self, vertex):
        color = parse_color_token(vertex.get("fill"))
        if color is None:
            return "1"
        return _display_for(color)
    def _report_proper_coloring(self, chosen):
        verts, edges = self._active_subgraph()
        ids = [v["id"] for v in verts]
        if set(ids) != set(chosen):
            return self._result_window("Proper coloring", "The scope changed. Open Proper coloring again.")
        bundle = [(e["u"], e["v"], bool(e.get("directed"))) for e in edges]
        report = proper_coloring(ids, bundle, chosen)
        if report["fills"]:
            by_id = {v["id"]: v for v in verts}
            for vid, color in report["fills"].items():
                by_id[vid]["fill"] = color
            self.commit()
            self.redraw()
        body = format_proper_coloring(report, lambda vid: self._vsig(self.v_by_id(vid)))
        return self._result_window("Proper coloring", body)
    def _an_chromatic(self):
        # The graph determines χ, ω, and n/α. There is no control.
        verts, _edges = self._active_subgraph()
        if not verts:
            self._result_window("Chromatic number χ", "No vertices.")
            return
        body, clique = self._chromatic_report()
        if clique:
            self.paint_verts.extend((vid, "#e6c200") for vid in clique)
            self.redraw()
        self._result_window("Chromatic number χ", body)
    def _chromatic_body(self):
        body, _clique = self._chromatic_report()
        return body
    def _chromatic_report(self):
        verts, edges = self._active_subgraph()
        ids = [v["id"] for v in verts]
        bundle = [(e["u"], e["v"], bool(e.get("directed"))) for e in edges]
        names = {v["id"]: self._vsig(v) for v in verts}
        report = chromatic_invariants(ids, bundle, lambda vid: names[vid])
        return format_chromatic(report, lambda vid: names[vid]), report["clique"]
    def _an_chromatic_count(self):
        # k is the only input. The count is not painted.
        verts, _edges = self._active_subgraph()
        if not verts:
            self._result_window("χ(G; k)", "No vertices.")
            return
        win, fill = acquire(self, "chromatic-count", "χ(G; k)", width=460, height=220)
        if not fill:
            return win
        tk.Label(win, text="Count the proper colorings with k colors.", fg="black", bg="white").pack(anchor="w", padx=12, pady=(10, 2))
        tk.Label(win, text="Not every color needs to be used.", fg="black", bg="white").pack(anchor="w", padx=12)
        row = tk.Frame(win, bg="white")
        row.pack(anchor="w", padx=12, pady=8)
        tk.Label(row, text="k", fg="black", bg="white").pack(side="left")
        var = tk.StringVar(value="3")
        tk.Entry(row, textvariable=var, width=8, fg="black", bg="white").pack(side="left", padx=6)
        win.k_var = var

        def go():
            text = var.get()
            win.destroy()
            self._report_chromatic_count(text)

        win.run_button = flat_button(win, text="Run", fg="black", bg="white", command=go)
        win.run_button.pack(pady=8)
        return win
    def _report_chromatic_count(self, text):
        verts, edges = self._active_subgraph()
        if not verts:
            self._result_window("χ(G; k)", "No vertices.")
            return
        bundle = [(e["u"], e["v"], bool(e.get("directed"))) for e in edges]
        report = chromatic_count([v["id"] for v in verts], bundle, parse_color_count(text))
        self._result_window("χ(G; k)", format_chromatic_count(report))
    def _an_chordal(self):
        # The graph decides. Nothing is painted.
        self._result_window("Chordal", self._chordal_body())
    def _chordal_body(self):
        verts, edges = self._active_subgraph()
        ids = [v["id"] for v in verts]
        bundle = [(e["u"], e["v"], bool(e.get("directed"))) for e in edges]
        names = {v["id"]: self._vsig(v) for v in verts}
        report = chordal_graph(ids, bundle, lambda vid: names[vid])
        return format_chordal(report, lambda vid: names[vid])
    def _an_perfect(self):
        # The graph decides. Nothing is painted.
        self._result_window("Perfect", self._perfect_body())
    def _perfect_body(self):
        verts, edges = self._active_subgraph()
        ids = [v["id"] for v in verts]
        bundle = [(e["u"], e["v"], bool(e.get("directed"))) for e in edges]
        names = {v["id"]: self._vsig(v) for v in verts}
        report = perfect_graph(ids, bundle, lambda vid: names[vid])
        return format_perfect(report, lambda vid: names[vid])
    def _an_tree_forest(self):
        win, fill = acquire(self, "tree-or-forest", "Tree or Forest?", width=320, height=180)
        if not fill:
            return win
        flat_button(win, text="Tree?", fg="black", bg="white", command=lambda: self._report_tree(False)).pack(padx=12, pady=6)
        flat_button(win, text="Forest?", fg="black", bg="white", command=lambda: self._report_tree(True)).pack(padx=12, pady=6)
    def _report_tree(self, want_forest):
        verts, edges = self._active_subgraph()
        nb = self._undirected_neighbors(); ids = [v["id"] for v in verts]
        seen, comps, cyclic = set(), 0, False
        def dfs(u, p):
            nonlocal cyclic
            seen.add(u)
            for v in nb.get(u, []):
                if v == p: continue
                if v in seen: cyclic = True
                else: dfs(v, u)
        for i in ids:
            if i not in seen:
                comps += 1; dfs(i, None)
        is_forest = (not cyclic) and bool(verts)
        is_tree = is_forest and comps == 1
        self._result_window("Tree or Forest?", "Yes" if (is_forest if want_forest else is_tree) else "No")
    def _paint_vertex_seq(self, seq, col):
        verts = list(seq)
        for a, b in zip(verts, verts[1:]):
            eid = self._edge_between(a, b)
            if eid: self.paint_edges.append((eid, col))
        self.redraw()
    def _walk_inventory(self, kind):
        verts, edges = self._active_subgraph()
        nb = self._undirected_neighbors(); ids = [v["id"] for v in verts]
        has_cycle = bool(self._simple_cycles())
        if kind == "Walk":
            if has_cycle:
                return "There is no longest walk (a cycle can be repeated forever). How many walks is unbounded.", []
            paths = [p for p in self._all_simple_paths(nb, ids) if len(p) >= 2]
            return f"Acyclic. Walks coincide with paths. Count: {len(paths)}.", self._diverse(paths)
        if kind == "Path":
            paths = self._unique_undirected([p for p in self._all_simple_paths(nb, ids) if len(p) >= 2])
            if not paths: return "No paths of length ≥ 1.", []
            return (f"How many distinct simple paths: {len(paths)}.\n"
                    f"Longest edges: {len(max(paths, key=len))-1}. Shortest: {len(min(paths, key=len))-1}."), self._diverse(paths)
        if kind == "Trail":
            trails = [t for t in self._all_trails(edges, ids) if len(t) >= 2]
            return f"Listed {len(trails)} trails in this inventory.", self._diverse(trails)
        by = self._simple_cycles() or {}
        cycs = [list(c) + [c[0]] for L, lst in by.items() for c in lst]
        if not cycs: return f"No {kind.lower()}s.", []
        return f"How many distinct {kind.lower()}s: {len(cycs)}.", cycs
    def _unique_undirected(self, paths):
        seen, out = set(), []
        for p in paths:
            key = tuple(p) if p <= p[::-1] else tuple(p[::-1])
            if key not in seen:
                seen.add(key); out.append(list(p))
        return out
    def _diverse(self, seqs):
        if not seqs: return []
        seqs = sorted(seqs, key=lambda s: (-len(s), tuple(s)))
        if len(seqs) <= 10: return seqs
        out, used, step, i = [], set(), max(1, len(seqs) // 10), 0
        while len(used) < len(seqs):
            if i not in used:
                out.append(seqs[i]); used.add(i)
            i = (i + step) % len(seqs)
        return out
    def _all_simple_paths(self, nb, ids):
        found = []
        def dfs(path, seen):
            found.append(list(path))
            for v in nb.get(path[-1], []):
                if v not in seen:
                    seen.add(v); path.append(v); dfs(path, seen); path.pop(); seen.remove(v)
        for s in ids:
            dfs([s], {s})
        return found
    def _all_trails(self, edges, ids):
        inc = {i: [] for i in ids}
        for e in edges:
            if e["u"] in inc: inc[e["u"]].append(e["id"])
            if e["v"] != e["u"] and e["v"] in inc: inc[e["v"]].append(e["id"])
        other = {e["id"]: (e["u"], e["v"]) for e in edges}
        found = []
        def dfs(u, used, verts):
            found.append(list(verts))
            for eid in inc.get(u, []):
                if eid in used: continue
                a, b = other[eid]; w = b if a == u else a
                used.add(eid); verts.append(w); dfs(w, used, verts); verts.pop(); used.remove(eid)
        for s in ids:
            dfs(s, set(), [s])
        return found
    def _an_metrics(self):
        win, fill = acquire(self, "metrics", "Metrics", width=720, height=260)
        if not fill:
            return win
        host = tk.Frame(win, bg="white")
        host.pack(fill="both", expand=True, padx=8, pady=8)
        widgets = []
        for lab, key in (("Eccentricity", "ecc"), ("Distance", "dist"), ("Diameter", "diam"),
                         ("Radius", "rad"), ("Center", "ctr"), ("Wiener index", "wien"), ("Present All", "all")):
            widgets.append(flat_button(host, text=lab, fg="black", bg="white",
                                     command=lambda k=key: self._metrics_run(k)))
        self._reflow_widgets(win, host, widgets, 180)
    def _graph_distances(self):
        verts, _ = self._active_subgraph(); nb = self._undirected_neighbors(); ids = [v["id"] for v in verts]
        dist = {i: {j: None for j in ids} for i in ids}
        for s in ids:
            dist[s][s] = 0; q = [s]
            while q:
                u = q.pop(0)
                for v in nb.get(u, []):
                    if dist[s][v] is None:
                        dist[s][v] = dist[s][u] + 1; q.append(v)
        return dist, ids
    def _metrics_run(self, key):
        dist, ids = self._graph_distances()
        if not ids:
            messagebox.showinfo("Metrics", "No vertices."); return
        ecc = {i: max((dist[i][j] for j in ids if dist[i][j] is not None), default=0) for i in ids}
        diam = max(ecc.values()) if ecc else 0
        rad = min(ecc.values()) if ecc else 0
        center = [i for i in ids if ecc[i] == rad]
        wien = sum(dist[i][j] for a, i in enumerate(ids) for j in ids[a+1:] if dist[i][j] is not None)
        lines = []
        if key in ("ecc", "all"):
            self.ecc_on = True; self.ecc_map = dict(ecc)
            lines += [f"ϵ({self._vlabel(self.v_by_id(i))}) = {ecc[i]}" for i in ids]
        if key == "dist":
            if len(self.selected_v) != 2:
                messagebox.showinfo("Distance", "Shift-click exactly two vertices, then choose Distance again."); return
            u, v = list(self.selected_v)
            d = dist.get(u, {}).get(v)
            lines.append(f"d_G({self._vlabel(self.v_by_id(u))}, {self._vlabel(self.v_by_id(v))}) = {d if d is not None else '∞'}")
        if key in ("diam", "all"): lines.append(f"diam G = {diam}")
        if key in ("rad", "all"): lines.append(f"rad G = {rad}")
        if key in ("ctr", "all"):
            lines.append("Center = {" + ", ".join(self._vlabel(self.v_by_id(i)) for i in center) + "}")
        if key in ("wien", "all"): lines.append(f"Wiener index W(G) = {wien}")
        text = "\n".join(lines)
        self.metric_hud_text = text
        if hasattr(self, "hud"): self.hud.config(text=text)
        self.redraw(); self._result_window("Metrics", text)
    def _an_subgraph(self):
        win, fill = acquire(self, "form-subgraph", "Form Subgraph", width=360, height=180)
        if not fill:
            return win
        flat_button(win, text="Generate complement", fg="black", bg="white",
                  command=lambda: (self._make_complement(), win.destroy())).pack(padx=12, pady=6)
        flat_button(win, text="Generate spanning tree", fg="black", bg="white",
                  command=lambda: (self._make_spanning(), win.destroy())).pack(padx=12, pady=6)
    def _edge_weight_num(self, e):
        n = parse_num(e.get("user_weight"))
        if n is None:
            return self.edge_length(e) / GRID
        return n
    def _export_text(self, title, body):
        path = filedialog.asksaveasfilename(title=title, defaultextension=".txt",
                                            filetypes=[("Text", "*.txt")], initialfile="graph_analysis.txt")
        if not path:
            return
        with open(path, "w", encoding="utf-8") as f:
            f.write(body if body.endswith("\n") else body + "\n")
        self._open_file(path)
    def _report_popup(self, title, body):
        win, _fill = acquire(self, f"report:{title}", title, width=560, height=460, rebuild=True)
        tk.Label(win, text=title, fg="black", bg="white", font=("Helvetica", 12, "bold")).pack(anchor="w", padx=12, pady=(10, 4))
        box = tk.Text(win, width=62, height=18, fg="black", bg="white", wrap="word")
        box.pack(fill="both", expand=True, padx=12, pady=6)
        box.insert("1.0", body)
        box.configure(state="disabled")
        flat_button(win, text="Export .txt", fg="black", bg="white",
                  command=lambda: self._export_text(title, body)).pack(pady=8)
        return win
    def _highlight_choice(self, title, runner):
        win, fill = acquire(self, f"highlight:{title}", title, width=420, height=280)
        if not fill:
            return win
        do = tk.StringVar(value="yes")
        tk.Label(win, text="Highlight results on the graph?", fg="black", bg="white").pack(anchor="w", padx=12, pady=(8, 4))
        tk.Radiobutton(win, text="Yes", variable=do, value="yes", fg="black", bg="white", selectcolor="white").pack(anchor="w", padx=12)
        tk.Radiobutton(win, text="No", variable=do, value="no", fg="black", bg="white", selectcolor="white").pack(anchor="w", padx=12)
        row = tk.Frame(win, bg="white")
        row.pack(anchor="w", padx=12, pady=4)
        tk.Label(row, text="Color", fg="black", bg="white").pack(side="left")
        color = tk.Entry(row, width=12, fg="black", bg="white")
        color.insert(0, "blue")
        color.pack(side="left", padx=4)
        tk.Label(win, text="Opacity", fg="black", bg="white").pack(anchor="w", padx=12)
        alpha = tk.Scale(win, from_=10, to=100, orient="horizontal", bg="white", fg="black")
        alpha.set(80)
        alpha.pack(fill="x", padx=12)

        def go():
            runner(do.get() == "yes", self._parse_color(color.get(), "#1f77b4"), alpha.get() / 100.0)
            win.destroy()

        flat_button(win, text="Run", fg="black", bg="white", command=go).pack(pady=8)
    def _kruskal_result(self):
        verts, edges = self._active_subgraph()
        ids = [v["id"] for v in verts]
        parent = {i: i for i in ids}

        def find(x):
            while parent[x] != x:
                parent[x] = parent[parent[x]]
                x = parent[x]
            return x

        usable = [e for e in edges if e["u"] != e["v"] and e["u"] in parent and e["v"] in parent]
        usable.sort(key=lambda e: (self._edge_weight_num(e), e["id"]))
        chosen, total = [], 0.0
        for e in usable:
            ra, rb = find(e["u"]), find(e["v"])
            if ra == rb:
                continue
            parent[rb] = ra
            chosen.append(e)
            total += self._edge_weight_num(e)
        return chosen, total
    def _an_kruskal(self):
        self._highlight_choice("Kruskal", self._run_kruskal)
    def _run_kruskal(self, do_hl, color, alpha):
        chosen, total = self._kruskal_result()
        if not chosen:
            text = "No spanning edges in scope."
        else:
            lines = [f"Kruskal weight = {total:.4g}", "Edges:"]
            lines += [f"{self._vsig(self.v_by_id(e['u']))} — {self._vsig(self.v_by_id(e['v']))} ({self._edge_weight_num(e):.4g})" for e in chosen]
            text = "\n".join(lines)
        if do_hl:
            col = self._blend(color, alpha)
            for e in chosen:
                self.paint_edges.append((e["id"], col))
            self.redraw()
        self._set_algo_hud(text)
        self._record("Kruskal", text)
        self._result_window("Kruskal", text)
    def _dijkstra_result(self, source, target=None):
        verts, edges = self._active_subgraph()
        ids = [v["id"] for v in verts]
        adj = {i: [] for i in ids}
        for e in edges:
            if e["u"] not in adj or e["v"] not in adj:
                continue
            w = self._edge_weight_num(e)
            if w < 0:
                return None
            adj[e["u"]].append((e["v"], w, e["id"]))
            if not e.get("directed") and e["u"] != e["v"]:
                adj[e["v"]].append((e["u"], w, e["id"]))
        dist = {i: math.inf for i in ids}
        prev = {i: None for i in ids}
        dist[source] = 0.0
        pq = [(0.0, source)]
        while pq:
            d, u = heapq.heappop(pq)
            if d != dist[u]:
                continue
            if target is not None and u == target:
                break
            for v, w, eid in adj[u]:
                nd = d + w
                if nd < dist[v]:
                    dist[v] = nd
                    prev[v] = (u, eid)
                    heapq.heappush(pq, (nd, v))
        return dist, prev
    def _an_dijkstra(self):
        self._highlight_choice("Dijkstra", self._run_dijkstra)
    def _run_dijkstra(self, do_hl, color, alpha):
        verts, _ = self._active_subgraph()
        ids = [v["id"] for v in verts]
        if not ids:
            self._result_window("Dijkstra", "No vertices."); return
        picked = [i for i in self.selected_v if i in ids]
        source = picked[0] if picked else ids[0]
        target = picked[1] if len(picked) >= 2 else None
        found = self._dijkstra_result(source, target)
        if found is None:
            text = "Dijkstra needs nonnegative weights."
            self._record("Dijkstra", text)
            self._set_algo_hud(text)
            self._result_window("Dijkstra", text)
            return
        dist, prev = found
        lines = [f"Source {self._vsig(self.v_by_id(source))}"]
        highlight = []
        if target is not None:
            if dist[target] == math.inf:
                lines.append(f"No path to {self._vsig(self.v_by_id(target))}.")
            else:
                lines.append(f"d = {dist[target]:.4g} to {self._vsig(self.v_by_id(target))}")
                node = target
                while prev.get(node):
                    u, eid = prev[node]
                    highlight.append(eid)
                    node = u
        else:
            for i in ids:
                if i == source:
                    continue
                val = "∞" if dist[i] == math.inf else f"{dist[i]:.4g}"
                lines.append(f"{self._vsig(self.v_by_id(i))}: {val}")
                node = i
                while prev.get(node):
                    u, eid = prev[node]
                    highlight.append(eid)
                    node = u
        text = "\n".join(lines)
        if do_hl:
            col = self._blend(color, alpha)
            for eid in dict.fromkeys(highlight):
                self.paint_edges.append((eid, col))
            self.redraw()
        self._set_algo_hud(text)
        self._record("Dijkstra", text)
        self._result_window("Dijkstra", text)
    def _an_complete_analysis(self):
        sections = self._full_analysis_sections()
        if not sections:
            self._report_popup("Complete Analysis", "Nothing in scope to analyze.")
            return
        body = self._scope_note() + "\n\n" + "\n\n".join(f"{name}\n{text}" for name, text in sections)
        for name, text in sections:
            self._record(name, text)
        self._report_popup("Complete Analysis", body)
    def _full_analysis_sections(self):
        """Every stored Analyze report. Nothing here changes the board."""
        verts, edges = self._active_subgraph()
        if not verts:
            return []
        _verts, ids, adj, records, points = self._scope_graph()
        out = []

        def add(name, text):
            out.append((name, text))

        add("Total Vertex Amount", str(len(verts)))
        deg = self._degree_map()
        add("Degree Per Vertex", "\n".join(f"{self._vsig(v)}: {deg[v['id']]}" for v in verts))
        m = max(deg.values()) if deg else 0
        tops = [v for v in verts if deg[v["id"]] == m]
        add("Maximal Vertex", f"Maximum degree: {m}\n" + "\n".join(self._vsig(v) for v in tops))
        add("Total Edges", str(len(edges)))
        ids_set = [v["id"] for v in verts]
        nb = self._undirected_neighbors()
        if len(verts) <= 1:
            complete = "Yes" if len(verts) == 1 else "No vertices."
        else:
            complete = "Yes" if all(j in nb[i] for a, i in enumerate(ids_set) for j in ids_set[a + 1:]) else "No"
        add("Complete Graph?", complete)
        degrees = list(deg.values())
        add("k-regular graph?", f"Yes\nk = {degrees[0]}" if degrees and all(d == degrees[0] for d in degrees) else "No")
        _color, bip = self._bipartition()
        add("Bipartite", "Yes" if bip else "No")
        comps = aops.components(adj)
        add("Count Graphs", str(len(comps)))
        cycles = self._simple_cycles() if len(verts) <= 10 else {}
        if len(verts) > 10:
            add("Cycle Present?", "Not enumerated. Cycle listing stops at 10 vertices.")
        elif cycles:
            add("Cycle Present?", "Yes\n" + "\n".join(f"{len(cycles[L])} distinct {L}-cycles" for L in sorted(cycles)))
        else:
            add("Cycle Present?", "No")
        cuts = self._articulation_points()
        add("Total Cut-Vertices", f"Total: {len(cuts)}\n" + "\n".join(self._vsig(self.v_by_id(i)) for i in cuts))
        br = self._bridges()
        add("Total Cut-Edges", f"Total: {len(br)}\n" + "\n".join(
            f"{self._vsig(self.v_by_id(a))} — {self._vsig(self.v_by_id(b))}" for a, b in br))
        kappa, separator = vertex_connectivity(nb)
        has_loop = any(e["u"] == e["v"] for e in edges)
        add("Connectivity κ", format_kappa(
            kappa, separator, len(verts), lambda i: self._vsig(self.v_by_id(i)), has_loop))
        bundle_ids, bundle, has_loop, kappa, delta = self._edge_bundle()
        kappa_prime, cut = edge_connectivity(bundle_ids, bundle)
        ends = {e[0]: (e[1], e[2]) for e in bundle}

        def edge_name(eid):
            u, v = ends[eid]
            return " — ".join(sorted((self._vsig(self.v_by_id(u)), self._vsig(self.v_by_id(v)))))

        labels = None if cut is None else [edge_name(eid) for eid in cut]
        add("Edge-connectivity κ′", format_edge_connectivity(kappa_prime, labels, kappa, delta, has_loop))
        add("Bonds", self._bond_body())
        add("Blocks", self._block_body())
        if len(ids) >= 2:
            x, y = ids[0], ids[1]
            local_edges = [(e["id"], e["u"], e["v"], bool(e.get("directed"))) for e in edges]
            try:
                report = local_connectivity(ids, local_edges, x, y)
                xa = self._vsig(self.v_by_id(x))
                ya = self._vsig(self.v_by_id(y))
                kappa_bit = "undefined (the pair is an edge)" if report["adjacent"] else report["kappa"]
                add("Local connectivity", "\n".join([
                    f"Pair {xa} and {ya}, the first two vertices in scope.",
                    f"κ = {kappa_bit}",
                    f"λ = {report['lam']}",
                    f"κ′ = {report['kappa_e']}",
                    f"λ′ = {report['lam_e']}",
                ]))
            except Exception as exc:
                add("Local connectivity", f"Could not compute the first pair: {exc}")
        else:
            add("Local connectivity", "A pair needs two vertices.")
        add("Tree or Forest?", self._forest_sentence())
        dist, mids = self._graph_distances()
        if mids:
            ecc = {i: max((dist[i][j] for j in mids if dist[i][j] is not None), default=0) for i in mids}
            finite = [ecc[i] for i in mids]
            diam = max(finite) if finite else 0
            rad = min(finite) if finite else 0
            center = [i for i in mids if ecc[i] == rad]
            wien = sum(dist[i][j] for a, i in enumerate(mids) for j in mids[a + 1:] if dist[i][j] is not None)
            add("Metrics", "\n".join([
                *[f"ϵ({self._vsig(self.v_by_id(i))}) = {ecc[i]}" for i in mids],
                f"diam G = {diam}", f"rad G = {rad}",
                "Center = {" + ", ".join(self._vsig(self.v_by_id(i)) for i in center) + "}",
                f"Wiener index W(G) = {wien}",
            ]))
        else:
            add("Metrics", "No distances to report.")
        if edges:
            chosen, total = self._kruskal_result()
            lines = [f"Kruskal weight = {total:.4g}"]
            lines += [f"{self._vsig(self.v_by_id(e['u']))} — {self._vsig(self.v_by_id(e['v']))}" for e in chosen]
            add("Kruskal", "\n".join(lines))
            found = self._dijkstra_result(ids[0]) if ids else None
            if found is None:
                add("Dijkstra", "Dijkstra needs nonnegative weights.")
            else:
                dmap, _prev = found
                lines = [f"Source {self._vsig(self.v_by_id(ids[0]))}"]
                for i in ids:
                    if i == ids[0]:
                        continue
                    val = "∞" if dmap[i] == math.inf else f"{dmap[i]:.4g}"
                    lines.append(f"{self._vsig(self.v_by_id(i))}: {val}")
                add("Dijkstra", "\n".join(lines))
        else:
            add("Kruskal", "No edges.")
            add("Dijkstra", "No edges.")
        add("Walk Analysis", "Open Walk Analysis to choose a walk, trail, path, circuit, or cycle. It is not expanded here.")
        add("Chromatic number χ", self._chromatic_body())
        add("Chordal", self._chordal_body())
        add("Perfect", self._perfect_body())
        add("Proper coloring", "Type colors in Proper coloring. This report does not grade an assignment.")
        greedy = self._color_graph(None) or {}
        if greedy:
            add("Color Vertices", f"Greedy coloring uses {max(greedy.values()) + 1} colors. View paints them.")
        add("Planarity", aops.planarity_text(adj)[0])
        add("Outerplanarity", "Outerplanar: Yes" if aops.is_outerplanar(adj) else "Outerplanar: No")
        add("Planar edge bounds", aops.edge_bounds(adj))
        add("Maximal planar", aops.maximal_planar(adj))
        add("Faces and face lengths", aops.faces_text(points, records, len(ids))[0])
        add("Euler's formula", aops.euler_text(adj, points, records))
        add("Dual graph", aops.dual_text(points, records)[0])
        add("Line graph", "Line graph builds a new graph from Convert Graph. It is not built by this report.")
        greedy_e = aops.greedy_edge_color(records)
        if greedy_e:
            add("Greedy edge coloring", f"Colors used: {max(greedy_e.values()) + 1}. View paints them.")
        else:
            add("Greedy edge coloring", "No edges to color.")
        if any(u == v for _e, u, v in records) or len({frozenset((u, v)) for _e, u, v in records if u != v}) < sum(1 for _e, u, v in records if u != v):
            add("Misra–Gries edge coloring", "Misra–Gries applies to a simple graph. This scope has a loop or parallel edges.")
        else:
            colored = aops.misra_gries_on_edges(records, adj)
            if colored:
                add("Misra–Gries edge coloring", f"Colors used: {max(colored.values()) + 1}. View paints them.")
            else:
                add("Misra–Gries edge coloring", "No edges to color.")
        chi_report = aops.edge_chromatic(adj, records)
        chi_line = "χ′ was not computed." if chi_report["chi"] is None else f"χ′ = {chi_report['chi']}"
        add("Edge-chromatic number χ′", chi_line + "\n" + chi_report["reason"])
        add("Class 1 / Class 2", aops.class_text(adj, records)[0])
        add("1-factorization", aops.one_factorization(adj, records))
        add("Overfull", aops.overfull(adj))
        odd = [vid for vid, d in deg.items() if d % 2 == 1]
        exists = len(odd) in (0, 2) and self._undirected_connected_ignoring_isolated() and bool(edges)
        add("Eulerian Path", "Yes" if exists else "No")
        add("Hamiltonian cycle", aops.hamilton_text(adj, True))
        add("Hamiltonian path", aops.hamilton_text(adj, False))
        add("Dirac's condition", aops.dirac(adj))
        add("Ore's condition", aops.ore(adj))
        closure_text, _added = aops.bondy_chvatal(adj)
        add("Bondy–Chvátal closure", closure_text)
        add("Chvátal's degree condition", aops.chvatal_sequence(adj))
        add("Chvátal–Erdős", aops.chvatal_erdos(adj))
        add("Hamilton necessary condition", aops.component_condition(adj))
        match = aops.maximum_matching(adj)
        add("Maximum matching", f"Size: {len(match)}\n" + "\n".join(f"{a} – {b}" for a, b in match))
        add("König's theorem", self._konig_text(adj, match))
        add("Tutte's condition", aops.tutte_text(adj))
        add("Hungarian algorithm", self._hungarian_text(adj, edges))
        if len(ids) >= 2:
            add("Maximum flow", self._flow_summary(ids[0], ids[1], edges))
        else:
            add("Maximum flow", "A source and a sink need two vertices.")
        add("Form Subgraph", "Form Subgraph can build the complement or a spanning tree. This report leaves the board unchanged.")
        add("χ(G; k)", "Open χ(G; k) and type k. The count is not expanded here.")
        return out
    def _forest_sentence(self):
        verts, edges = self._active_subgraph()
        nb = self._undirected_neighbors()
        ids = [v["id"] for v in verts]
        seen, comps, cyclic = set(), 0, False

        def dfs(u, p):
            nonlocal cyclic
            seen.add(u)
            for w in nb.get(u, []):
                if w == p:
                    continue
                if w in seen:
                    cyclic = True
                else:
                    dfs(w, u)

        for i in ids:
            if i not in seen:
                comps += 1
                dfs(i, None)
        if not verts:
            return "No vertices."
        if cyclic:
            return "No"
        if comps == 1:
            return "Tree: Yes"
        return "Forest: Yes"
    def _konig_text(self, adj, matching):
        if aops._bipartition_sets(adj) is None:
            return "König's theorem is for bipartite graphs. This graph is not bipartite."
        cover = aops.konig_cover(adj, matching)
        lines = [f"Maximum matching size: {len(matching)}", f"Minimum vertex cover size: {len(cover)}"]
        lines.append("They are equal." if len(matching) == len(cover) else "They differ. The matching may not be maximum.")
        if cover:
            lines.append("Cover: " + ", ".join(str(v) for v in cover))
        return "\n".join(lines)
    def _hungarian_text(self, adj, edges):
        parts = aops._bipartition_sets(adj)
        if parts is None:
            return "Hungarian algorithm needs a bipartite graph. This graph is not bipartite."
        weighted = []
        missing = False
        for e in edges:
            if e["u"] == e["v"]:
                continue
            value = parse_num(e.get("user_weight"))
            if value is None:
                missing = True
            else:
                weighted.append((e["u"], e["v"], value))
        if not weighted or missing:
            return "Hungarian algorithm needs a numeric weight on every edge. This scope does not have them."
        left, right = parts
        table = {}
        for u, v, value in weighted:
            table[(u, v)] = value
            table[(v, u)] = value

        def weight(u, v):
            return table.get((u, v))

        pairs, total = aops.hungarian(left, right, weight)
        lines = [f"Maximum weight: {total:g}", f"Edges: {len(pairs)}"]
        lines.extend(f"{a} – {b}" for a, b in pairs)
        return "\n".join(lines)
    def _flow_summary(self, source, sink, edges):
        bundle = []
        for e in edges:
            amount, _used, problem = flow_capacity(e.get("user_weight"))
            if problem:
                return "A capacity must be a nonnegative number."
            bundle.append((e["id"], e["u"], e["v"], bool(e.get("directed")), amount))
        ids = list({source, sink} | {e["u"] for e in edges} | {e["v"] for e in edges})
        try:
            report = maximum_flow(ids, bundle, source, sink)
        except Exception as exc:
            return str(exc)
        return format_flow(
            self._vsig(self.v_by_id(source)), self._vsig(self.v_by_id(sink)),
            report, lambda i: self._vsig(self.v_by_id(i)), False,
        )
    def _complete_sections(self):
        verts, edges = self._active_subgraph()
        if not verts:
            return []
        out = []
        deg = self._degree_map()
        out.append(("Total Vertex Amount", str(len(verts))))
        out.append(("Degree Per Vertex", "\n".join(f"{self._vsig(v)}: {deg[v['id']]}" for v in verts)))
        m = max(deg.values()) if deg else 0
        tops = [v for v in verts if deg[v["id"]] == m]
        out.append(("Maximal Vertex", f"Maximum degree: {m}\n" + "\n".join(self._vsig(v) for v in tops)))
        out.append(("Total Edges", str(len(edges))))
        cuts = self._articulation_points()
        out.append(("Total Cut-Vertices", f"Total: {len(cuts)}\n" + "\n".join(self._vsig(self.v_by_id(i)) for i in cuts)))
        br = self._bridges()
        out.append(("Total Cut-Edges", f"Total: {len(br)}\n" + "\n".join(
            f"{self._vsig(self.v_by_id(a))} — {self._vsig(self.v_by_id(b))}" for a, b in br)))
        kappa, separator = vertex_connectivity(self._undirected_neighbors())
        has_loop = any(e["u"] == e["v"] for e in edges)
        out.append(("Connectivity κ", format_kappa(
            kappa, separator, len(verts), lambda i: self._vsig(self.v_by_id(i)), has_loop)))
        ids, bundle, has_loop, kappa, delta = self._edge_bundle()
        kappa_prime, cut = edge_connectivity(ids, bundle)
        ends = {e[0]: (e[1], e[2]) for e in bundle}

        def edge_name(eid):
            u, v = ends[eid]
            a = self._vsig(self.v_by_id(u))
            b = self._vsig(self.v_by_id(v))
            return " — ".join(sorted((a, b)))

        labels = None if cut is None else [edge_name(eid) for eid in cut]
        out.append(("Edge-connectivity κ′", format_edge_connectivity(
            kappa_prime, labels, kappa, delta, has_loop)))
        out.append(("Bonds", self._bond_body()))
        out.append(("Blocks", self._block_body()))
        _color, bip = self._bipartition()
        out.append(("Bipartite", "Yes" if bip else "No"))
        out.append(("Chromatic number χ", self._chromatic_body()))
        out.append(("Chordal", self._chordal_body()))
        out.append(("Perfect", self._perfect_body()))
        ids = [v["id"] for v in verts]
        nb = self._undirected_neighbors()
        if len(verts) > 1 and all(j in nb[i] for a, i in enumerate(ids) for j in ids[a + 1:]):
            out.append(("Complete Graph?", "Yes"))
        degrees = list(deg.values())
        if degrees and all(d == degrees[0] for d in degrees):
            out.append(("k-regular graph?", f"Yes\nk = {degrees[0]}"))
        cycles = self._simple_cycles() if len(verts) <= 10 else {}
        if cycles:
            out.append(("Cycle Present?", "Yes\n" + "\n".join(f"{len(cycles[L])} distinct {L}-cycles" for L in sorted(cycles))))
        odd = [vid for vid, d in deg.items() if d % 2 == 1]
        if edges and len(odd) in (0, 2) and self._undirected_connected_ignoring_isolated():
            out.append(("Eulerian Path", "Yes"))
        seen, comps, cyclic = set(), 0, False

        def dfs(u, p):
            nonlocal cyclic
            seen.add(u)
            for w in nb.get(u, []):
                if w == p:
                    continue
                if w in seen:
                    cyclic = True
                else:
                    dfs(w, u)

        for i in ids:
            if i not in seen:
                comps += 1
                dfs(i, None)
        is_forest = (not cyclic) and bool(verts)
        is_tree = is_forest and comps == 1
        if is_tree:
            out.append(("Tree or Forest?", "Tree: Yes"))
        elif is_forest:
            out.append(("Tree or Forest?", "Forest: Yes"))
        dist, mids = self._graph_distances()
        if mids:
            ecc = {i: max((dist[i][j] for j in mids if dist[i][j] is not None), default=0) for i in mids}
            finite = [ecc[i] for i in mids]
            diam = max(finite) if finite else 0
            rad = min(finite) if finite else 0
            center = [i for i in mids if ecc[i] == rad]
            wien = sum(dist[i][j] for a, i in enumerate(mids) for j in mids[a + 1:] if dist[i][j] is not None)
            out.append(("Metrics", "\n".join([
                *[f"ϵ({self._vsig(self.v_by_id(i))}) = {ecc[i]}" for i in mids],
                f"diam G = {diam}",
                f"rad G = {rad}",
                "Center = {" + ", ".join(self._vsig(self.v_by_id(i)) for i in center) + "}",
                f"Wiener index W(G) = {wien}",
            ])))
        if edges:
            chosen, total = self._kruskal_result()
            lines = [f"Kruskal weight = {total:.4g}"]
            lines += [f"{self._vsig(self.v_by_id(e['u']))} — {self._vsig(self.v_by_id(e['v']))}" for e in chosen]
            out.append(("Kruskal", "\n".join(lines)))
            found = self._dijkstra_result(ids[0])
            if found is not None:
                dmap, _prev = found
                lines = [f"Source {self._vsig(self.v_by_id(ids[0]))}"]
                for i in ids:
                    if i == ids[0]:
                        continue
                    val = "∞" if dmap[i] == math.inf else f"{dmap[i]:.4g}"
                    lines.append(f"{self._vsig(self.v_by_id(i))}: {val}")
                out.append(("Dijkstra", "\n".join(lines)))
        return out
    def _display_data_dialog(self):
        win, _fill = acquire(self, "display-data", "Display Data", width=560, height=460, rebuild=True)
        tk.Label(win, text="Display Data", fg="black", bg="white", font=("Helvetica", 12, "bold")).pack(anchor="w", padx=12, pady=(10, 4))
        tk.Label(win, text="One entry per analysis category. Repeats are not stored.",
                 fg="black", bg="white").pack(anchor="w", padx=12)
        if not self.analysis_log:
            body = "No analysis has been run yet."
        else:
            body = "\n\n".join(f"{name}\n{text}" for name, text in self.analysis_log)
        box = tk.Text(win, width=62, height=18, fg="black", bg="white", wrap="word")
        box.pack(fill="both", expand=True, padx=12, pady=6)
        box.insert("1.0", body)
        box.configure(state="disabled")
        flat_button(win, text="Export .txt", fg="black", bg="white",
                  command=lambda: self._export_text("Display Data", body)).pack(pady=8)
        def close():
            self.tool = "mouse"
            self._paint_tools()
            self._status()
            win.destroy()
        flat_button(win, text="Close", fg="black", bg="white", command=close).pack()
        win.protocol("WM_DELETE_WINDOW", close)
    def _scope_graph(self):
        verts, edges = self._active_subgraph()
        ids = [v["id"] for v in verts]
        pairs = [(e["u"], e["v"]) for e in edges]
        adj = aops.simple_graph(ids, pairs)
        records = [(e["id"], e["u"], e["v"]) for e in edges]
        points = {v["id"]: (float(v["x"]), float(v["y"])) for v in verts}
        return verts, ids, adj, records, points
    def _paint_edge_colors(self, coloring):
        palette = (
            "#d62728", "#1f77b4", "#2ca02c", "#e6c200", "#ff7f0e", "#9467bd",
            "#8c564b", "#e377c2", "#17becf", "#bcbd22", "#7f7f7f", "#393b79",
        )
        for eid, color in coloring.items():
            self.paint_edges.append((eid, palette[int(color) % len(palette)]))
        self.redraw()
    def _an_planarity(self):
        _verts, _ids, adj, _records, _points = self._scope_graph()
        if not adj:
            return self._result_window("Planarity", "No vertices.")
        text, _planar, _outer = aops.planarity_text(adj)
        self._result_window("Planarity", text)
    def _an_faces(self):
        _verts, ids, _adj, records, points = self._scope_graph()
        if not ids:
            return self._result_window("Faces and face lengths", "No vertices.")
        text, _faces, _used = aops.faces_text(points, records, len(ids))
        self._result_window("Faces and face lengths", text)
    def _an_euler_formula(self):
        _verts, ids, adj, records, points = self._scope_graph()
        if not ids:
            return self._result_window("Euler's formula", "No vertices.")
        self._result_window("Euler's formula", aops.euler_text(adj, points, records))
    def _an_dual(self):
        verts, ids, _adj, records, points = self._scope_graph()
        if not ids:
            return self._result_window("Dual graph", "No vertices.")
        text, built = aops.dual_text(points, records)
        win = self._result_window("Dual graph", text)
        def draw():
            if not built["centroids"]:
                return
            xs = [v["x"] for v in verts] or [0]
            shift = max(xs) + 3 * GRID
            made = []
            for index, (x, y) in enumerate(built["centroids"]):
                self.vertices.append({
                    "id": self.next_vid, "x": x + shift, "y": y,
                    "label": f"f{index + 1}", "kind": "name",
                })
                made.append(self.next_vid)
                self.next_vid += 1
            for a, b, _eid in built["dual_edges"]:
                self._add_edge(made[a], made[b], False)
            self.commit()
            self.redraw()
        flat_button(win, text="Draw the dual", fg="black", bg="white", command=draw).pack(pady=6)
    def _an_outerplanar(self):
        _verts, _ids, adj, _records, _points = self._scope_graph()
        if not adj:
            return self._result_window("Outerplanarity", "No vertices.")
        yes = aops.is_outerplanar(adj)
        self._result_window("Outerplanarity", "Outerplanar: Yes" if yes else "Outerplanar: No")
    def _an_edge_bounds(self):
        _verts, _ids, adj, _records, _points = self._scope_graph()
        if not adj:
            return self._result_window("Planar edge bounds", "No vertices.")
        self._result_window("Planar edge bounds", aops.edge_bounds(adj))
    def _an_maximal_planar(self):
        _verts, _ids, adj, _records, _points = self._scope_graph()
        if not adj:
            return self._result_window("Maximal planar", "No vertices.")
        self._result_window("Maximal planar", aops.maximal_planar(adj))
    def _an_greedy_edges(self):
        _verts, _ids, _adj, records, _points = self._scope_graph()
        coloring = aops.greedy_edge_color(records)
        if not coloring:
            return self._result_window("Greedy edge coloring", "No edges to color.")
        self._paint_edge_colors(coloring)
        used = max(coloring.values()) + 1
        self._result_window("Greedy edge coloring", f"Colors used: {used}\nThe colors are painted on the edges.")
    def _an_misra_gries(self):
        _verts, _ids, adj, records, _points = self._scope_graph()
        simple = all(u != v for _eid, u, v in records)
        pairs = {}
        for _eid, u, v in records:
            if u == v:
                continue
            key = frozenset((u, v))
            pairs[key] = pairs.get(key, 0) + 1
        if not simple or any(count > 1 for count in pairs.values()):
            return self._result_window(
                "Misra–Gries edge coloring",
                "Misra–Gries applies to a simple graph. This scope has a loop or parallel edges.",
            )
        colored = aops.misra_gries_on_edges(records, adj)
        if not colored:
            return self._result_window("Misra–Gries edge coloring", "No edges to color.")
        self._paint_edge_colors(colored)
        used = max(colored.values()) + 1
        delta = max((len(adj[v]) for v in adj), default=0)
        self._result_window(
            "Misra–Gries edge coloring",
            f"Colors used: {used}\nΔ + 1 = {delta + 1}\nThe colors are painted on the edges.",
        )
    def _an_edge_chi(self):
        _verts, _ids, adj, records, _points = self._scope_graph()
        report = aops.edge_chromatic(adj, records)
        lines = []
        if report["delta"] is not None:
            lines.append(f"Δ = {report['delta']}")
        if report["chi"] is None:
            lines.append("χ′ was not computed.")
        else:
            lines.append(f"χ′ = {report['chi']}")
        lines.append(report["reason"])
        coloring = report.get("coloring")
        if isinstance(coloring, dict) and coloring:
            self._paint_edge_colors(coloring)
            lines.append("A proper coloring is painted on the edges.")
        self._result_window("Edge-chromatic number χ′", "\n".join(lines))
    def _an_edge_class(self):
        _verts, _ids, adj, records, _points = self._scope_graph()
        text, _report = aops.class_text(adj, records)
        self._result_window("Class 1 / Class 2", text)
    def _an_one_factor(self):
        _verts, _ids, adj, records, _points = self._scope_graph()
        self._result_window("1-factorization", aops.one_factorization(adj, records))
    def _an_overfull(self):
        _verts, _ids, adj, _records, _points = self._scope_graph()
        if not adj:
            return self._result_window("Overfull", "No vertices.")
        self._result_window("Overfull", aops.overfull(adj))
    def _an_ham_cycle(self):
        self._hamilton_window(True)
    def _an_ham_path(self):
        self._hamilton_window(False)
    def _hamilton_window(self, cycle):
        _verts, _ids, adj, records, _points = self._scope_graph()
        title = "Hamiltonian cycle" if cycle else "Hamiltonian path"
        if not adj:
            return self._result_window(title, "No vertices.")
        text = aops.hamilton_text(adj, cycle)
        win = self._result_window(title, text)
        found = aops.hamilton_cycle(adj) if cycle else aops.hamilton_path(adj)
        if not found or found is False or found is None:
            return win
        by_pair = {}
        for eid, u, v in records:
            by_pair.setdefault(frozenset((u, v)), []).append(eid)
        def trace():
            for a, b in zip(found, found[1:]):
                choices = by_pair.get(frozenset((a, b)))
                if choices:
                    self.paint_edges.append((choices[0], "#d62728"))
            self.redraw()
        if any(frozenset((a, b)) in by_pair for a, b in zip(found, found[1:])):
            flat_button(win, text="Trace it (red)", fg="black", bg="white", command=trace).pack(pady=6)
        return win
    def _an_dirac(self):
        _verts, _ids, adj, _records, _points = self._scope_graph()
        if not adj:
            return self._result_window("Dirac's condition", "No vertices.")
        self._result_window("Dirac's condition", aops.dirac(adj))
    def _an_ore(self):
        _verts, _ids, adj, _records, _points = self._scope_graph()
        if not adj:
            return self._result_window("Ore's condition", "No vertices.")
        self._result_window("Ore's condition", aops.ore(adj))
    def _an_closure(self):
        verts, _ids, adj, _records, _points = self._scope_graph()
        if not adj:
            return self._result_window("Bondy–Chvátal closure", "No vertices.")
        text, added = aops.bondy_chvatal(adj)
        win = self._result_window("Bondy–Chvátal closure", text)
        by_id = {v["id"]: v for v in verts}
        def draw():
            for u, v in added:
                if u in by_id and v in by_id:
                    self._add_edge(u, v, False)
                    self.paint_edges.append((self.next_eid - 1, "#e6c200"))
            self.commit()
            self.redraw()
        if added:
            flat_button(win, text="Draw the added edges", fg="black", bg="white", command=draw).pack(pady=6)
    def _an_chvatal_seq(self):
        _verts, _ids, adj, _records, _points = self._scope_graph()
        if not adj:
            return self._result_window("Chvátal's degree condition", "No vertices.")
        self._result_window("Chvátal's degree condition", aops.chvatal_sequence(adj))
    def _an_chvatal_erdos(self):
        _verts, _ids, adj, _records, _points = self._scope_graph()
        if not adj:
            return self._result_window("Chvátal–Erdős", "No vertices.")
        self._result_window("Chvátal–Erdős", aops.chvatal_erdos(adj))
    def _an_ham_necessary(self):
        _verts, _ids, adj, _records, _points = self._scope_graph()
        if not adj:
            return self._result_window("Hamilton necessary condition", "No vertices.")
        self._result_window("Hamilton necessary condition", aops.component_condition(adj))
    def _matching_edges(self, pairs, records):
        by_pair = {}
        for eid, u, v in records:
            by_pair.setdefault(frozenset((u, v)), []).append(eid)
        chosen = []
        for a, b in pairs:
            found = by_pair.get(frozenset((a, b)))
            if found:
                chosen.append(found[0])
        return chosen
    def _paint_matching(self, pairs, records, color="#d62728"):
        for eid in self._matching_edges(pairs, records):
            self.paint_edges.append((eid, color))
        if pairs:
            self.redraw()
    def _an_max_matching(self):
        _verts, _ids, adj, records, _points = self._scope_graph()
        if not adj:
            return self._result_window("Maximum matching", "No vertices.")
        pairs = aops.maximum_matching(adj)
        self._paint_matching(pairs, records)
        lines = [f"Size: {len(pairs)}"]
        lines.extend(f"{self._vsig(self.v_by_id(a))} – {self._vsig(self.v_by_id(b))}" for a, b in pairs)
        lines.append("The matching is highlighted in red.")
        self._result_window("Maximum matching", "\n".join(lines))
    def _an_hungarian(self):
        _verts, _ids, adj, records, _points = self._scope_graph()
        if not adj:
            return self._result_window("Hungarian algorithm", "No vertices.")
        text = self._hungarian_text(adj, self._active_subgraph()[1])
        parts = aops._bipartition_sets(adj)
        if parts is None or text.startswith("Hungarian algorithm needs"):
            return self._result_window("Hungarian algorithm", text)
        left, right = parts
        table = {}
        edges = self._active_subgraph()[1]
        for e in edges:
            value = parse_num(e.get("user_weight"))
            if value is None or e["u"] == e["v"]:
                continue
            table[(e["u"], e["v"])] = value
            table[(e["v"], e["u"])] = value
        pairs, _total = aops.hungarian(left, right, lambda u, v: table.get((u, v)))
        self._paint_matching(pairs, records, "#1f77b4")
        self._result_window("Hungarian algorithm", text + "\nThe matching is highlighted in blue.")
    def _an_konig(self):
        _verts, _ids, adj, records, _points = self._scope_graph()
        if not adj:
            return self._result_window("König's theorem", "No vertices.")
        pairs = aops.maximum_matching(adj)
        text = self._konig_text(adj, pairs)
        if aops._bipartition_sets(adj) is not None:
            self._paint_matching(pairs, records)
            cover = aops.konig_cover(adj, pairs) or []
            for vid in cover:
                self.paint_verts.append((vid, "#e6c200"))
            self.redraw()
            text += "\nThe matching is red. The cover is gold."
        self._result_window("König's theorem", text)
    def _an_tutte(self):
        _verts, _ids, adj, _records, _points = self._scope_graph()
        if not adj:
            return self._result_window("Tutte's condition", "No vertices.")
        self._result_window("Tutte's condition", aops.tutte_text(adj))
