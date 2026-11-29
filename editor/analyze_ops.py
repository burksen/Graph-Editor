"""Pure checks for the Analyze window.

The window calls these. Nothing here opens a window or paints the board.
Exact searches stop at a fixed size so a large graph cannot hang the editor.
"""

from __future__ import annotations

from collections import deque


# Held-Karp is fine through 16 vertices and too heavy past that.
HAM_LIMIT = 16
# Subset checks: 2^18 is a short loop, 2^19 is not worth a click.
SUBSET_LIMIT = 18
# Edge-color search. Fifteen edges (Petersen) finishes; past this we stop.
EDGE_EXACT_EDGES = 18
EDGE_EXACT_NODES = 250_000


def simple_graph(ids, pairs):
    """Undirected simple graph. Loops and duplicate pairs are dropped."""
    adj = {vid: set() for vid in ids}
    for u, v in pairs:
        if u == v or u not in adj or v not in adj:
            continue
        adj[u].add(v)
        adj[v].add(u)
    return adj


def components(adj):
    seen = set()
    parts = []
    for start in adj:
        if start in seen:
            continue
        stack = [start]
        seen.add(start)
        part = []
        while stack:
            u = stack.pop()
            part.append(u)
            for v in adj[u]:
                if v not in seen:
                    seen.add(v)
                    stack.append(v)
        parts.append(part)
    return parts


def _edge_key(u, v):
    return frozenset((u, v))


def _biconnected_blocks(adj):
    """Each block is a list of undirected edges. Cut vertices sit in several blocks."""
    time = [0]
    disc = {}
    low = {}
    parent = {}
    stack = []
    blocks = []

    def absorb(stop):
        block = []
        while stack:
            edge = stack.pop()
            block.append(edge)
            if edge == stop:
                break
        blocks.append(block)

    def dfs(u):
        disc[u] = low[u] = time[0]
        time[0] += 1
        for v in adj[u]:
            if v not in disc:
                parent[v] = u
                stack.append(_edge_key(u, v))
                dfs(v)
                low[u] = min(low[u], low[v])
                if low[v] >= disc[u]:
                    absorb(_edge_key(u, v))
            elif v != parent.get(u) and disc[v] < disc[u]:
                stack.append(_edge_key(u, v))
                low[u] = min(low[u], disc[v])

    for start in adj:
        if start not in disc:
            parent[start] = None
            dfs(start)
    if stack:
        blocks.append(list(stack))
    return blocks


def _find_cycle(adj):
    state = {}
    parent = {}
    for start in adj:
        if start in state:
            continue
        parent[start] = None
        frame = [(start, iter(list(adj[start])))]
        state[start] = 1
        while frame:
            u, it = frame[-1]
            stepped = False
            for v in it:
                if v not in state:
                    parent[v] = u
                    state[v] = 1
                    frame.append((v, iter(list(adj[v]))))
                    stepped = True
                    break
                if state[v] == 1 and v != parent.get(u):
                    cycle = [u]
                    x = parent.get(u)
                    while x is not None and x != v:
                        cycle.append(x)
                        x = parent.get(x)
                    if x == v:
                        cycle.append(v)
                        return cycle
            if not stepped:
                state[u] = 2
                frame.pop()
    return None


def _block_is_planar(verts, edges):
    """Demoucron path addition on one block. The block is simple."""
    adj = {v: set() for v in verts}
    for edge in edges:
        u, v = tuple(edge)
        adj[u].add(v)
        adj[v].add(u)
    if len(verts) <= 2 or not edges:
        return True
    cycle = _find_cycle(adj)
    if not cycle:
        return True
    embedded = set()
    for a, b in zip(cycle, cycle[1:] + cycle[:1]):
        embedded.add(_edge_key(a, b))
    all_edges = set()
    for u in adj:
        for v in adj[u]:
            all_edges.add(_edge_key(u, v))
    faces = [list(cycle), list(reversed(cycle))]

    def unused_adj():
        out = {v: set() for v in adj}
        for a, b in all_edges - embedded:
            out[a].add(b)
            out[b].add(a)
        return out

    def segments():
        uadj = unused_adj()
        host = set()
        for a, b in embedded:
            host.add(a)
            host.add(b)
        segs = []
        seen = set()
        for start in adj:
            if start in host or start in seen:
                continue
            stack = [start]
            seen.add(start)
            comp = set()
            while stack:
                u = stack.pop()
                comp.add(u)
                for w in uadj[u]:
                    if w not in host and w not in seen:
                        seen.add(w)
                        stack.append(w)
            attach = set()
            for u in comp:
                attach.update(w for w in uadj[u] if w in host)
            segs.append((comp, attach, uadj))
        for a, b in all_edges - embedded:
            if a in host and b in host:
                segs.append((set(), {a, b}, uadj))
        return segs

    def path_for(comp, attach, uadj):
        atts = list(attach)
        if not comp:
            return [atts[0], atts[1]]
        start = atts[0]
        queue = deque()
        prev = {}
        for w in uadj[start]:
            if w in comp:
                prev[w] = start
                queue.append(w)
        while queue:
            u = queue.popleft()
            for w in uadj[u]:
                if w in attach and w != start:
                    path = [w, u]
                    while path[-1] != start:
                        path.append(prev[path[-1]])
                    path.reverse()
                    return path
                if w in comp and w not in prev:
                    prev[w] = u
                    queue.append(w)
        return None

    def split(face, path):
        a, b = path[0], path[-1]
        ia = face.index(a)
        ib = face.index(b)
        n = len(face)

        def arc(i, j):
            out = []
            k = i
            while True:
                out.append(face[k])
                if k == j:
                    break
                k = (k + 1) % n
                if len(out) > n + 1:
                    break
            return out

        along = arc(ib, ia)
        back = arc(ia, ib)
        return path + along[1:-1], list(reversed(path)) + back[1:-1]

    guard = 0
    limit = len(all_edges) + 2
    while len(embedded) < len(all_edges):
        guard += 1
        if guard > limit:
            return False
        segs = segments()
        if not segs:
            break
        ranked = []
        for comp, attach, uadj in segs:
            if len(attach) < 2:
                return False
            homes = [i for i, face in enumerate(faces) if attach <= set(face)]
            if not homes:
                return False
            ranked.append((len(homes), homes, comp, attach, uadj))
        ranked.sort(key=lambda item: item[0])
        _count, homes, comp, attach, uadj = ranked[0]
        path = path_for(comp, attach, uadj)
        if not path or len(path) < 2:
            return False
        face1, face2 = split(faces[homes[0]], path)
        if len(face1) < 2 or len(face2) < 2:
            return False
        for a, b in zip(path, path[1:]):
            embedded.add(_edge_key(a, b))
        faces[homes[0]] = face1
        faces.append(face2)
    return True


def is_planar(adj):
    """True when the simple undirected graph has a plane embedding."""
    cleaned = {v: set(adj[v]) - {v} for v in adj}
    for block in _biconnected_blocks(cleaned):
        if len(block) < 3:
            continue
        verts = list({u for edge in block for u in edge})
        if not _block_is_planar(verts, block):
            return False
    return True


def is_outerplanar(adj):
    """True when some plane embedding puts every vertex on the outer face."""
    if not adj:
        return True
    apex = ("__outer_apex__",)
    bigger = {v: set(adj[v]) for v in adj}
    bigger[apex] = set(adj)
    for v in adj:
        bigger[v].add(apex)
    return is_planar(bigger)


def planarity_text(adj):
    planar = is_planar(adj)
    outer = is_outerplanar(adj) if planar else False
    lines = ["Planar: Yes" if planar else "Planar: No"]
    if planar:
        lines.append("Outerplanar: Yes" if outer else "Outerplanar: No")
    else:
        lines.append("Outerplanar: No")
    lines.append("Loops and extra copies of an edge do not affect this.")
    return "\n".join(lines), planar, outer


def edge_bounds(adj):
    """Necessary size bounds for a simple planar graph. Not a planarity test."""
    n = len(adj)
    e = sum(len(adj[v]) for v in adj) // 2
    lines = [f"n = {n}", f"e = {e}"]
    if n < 3:
        lines.append("The bounds 3n − 6 and 2n − 4 start at 3 vertices.")
        return "\n".join(lines)
    cap = 3 * n - 6
    thin = 2 * n - 4
    lines.append(f"3n − 6 = {cap}. e ≤ 3n − 6: {'Yes' if e <= cap else 'No'}")
    lines.append(f"2n − 4 = {thin}. e ≤ 2n − 4: {'Yes' if e <= thin else 'No'}")
    if e > cap:
        lines.append("Too many edges for a simple planar graph.")
    elif e > thin:
        lines.append("Too many edges for a simple triangle-free planar graph.")
    else:
        lines.append("The bounds hold. They do not by themselves prove the graph is planar.")
    return "\n".join(lines)


def maximal_planar(adj):
    n = len(adj)
    e = sum(len(adj[v]) for v in adj) // 2
    if n < 3:
        return "A maximal planar graph has at least 3 vertices.\nMaximal planar: No"
    if any(len(adj[v]) != len(set(adj[v])) for v in adj):
        return "Maximal planar: No\nThe graph is not simple."
    planar = is_planar(adj)
    target = 3 * n - 6
    yes = planar and e == target
    lines = [
        f"n = {n}, e = {e}, 3n − 6 = {target}",
        "Planar: Yes" if planar else "Planar: No",
        "Maximal planar: Yes" if yes else "Maximal planar: No",
    ]
    if yes:
        lines.append("Every face of some embedding is a triangle, including the outer face.")
    return "\n".join(lines)


def _rotation(points, darts):
    """Outgoing darts at each vertex, sorted by the angle of the other end."""
    import math
    buckets = {u: [] for u, _v, _eid in darts}
    for u, v, eid in darts:
        x0, y0 = points[u]
        x1, y1 = points[v]
        buckets[u].append((math.atan2(y1 - y0, x1 - x0), eid, v))
    rotation = {}
    for u, items in buckets.items():
        items.sort()
        rotation[u] = [(v, eid) for _ang, eid, v in items]
    return rotation


def face_walks(points, edge_records):
    """Faces of the straight-line drawing.

    edge_records are (eid, u, v). Loops are omitted. Each ordinary edge is
    used twice, once on each side, so the lengths add to twice the number of
    those edges. Crossings are not vertices of this walk.
    """
    darts = []
    for eid, u, v in edge_records:
        if u == v or u not in points or v not in points:
            continue
        darts.append((u, v, eid))
        darts.append((v, u, eid))
    if not darts:
        return [{"vertices": [], "length": 0, "outer": True}], 0
    rotation = _rotation(points, darts)
    nxt = {}
    for u, order in rotation.items():
        deg = len(order)
        for i, (v, eid) in enumerate(order):
            # Entering u from v, leave along the next edge counterclockwise.
            w, fid = order[(i + 1) % deg]
            nxt[(v, u, eid)] = (u, w, fid)
    seen = set()
    faces = []
    for dart in list(nxt):
        if dart in seen:
            continue
        walk = []
        cur = dart
        guard = 0
        while cur not in seen and guard <= len(nxt) + 1:
            seen.add(cur)
            walk.append(cur)
            cur = nxt[cur]
            guard += 1
        if not walk:
            continue
        verts = [u for u, _v, _eid in walk]
        faces.append({"vertices": verts, "length": len(walk), "outer": False})
    used = len(darts) // 2

    def area(face):
        verts = face["vertices"]
        if len(verts) < 3:
            return 0.0
        acc = 0.0
        for i, u in enumerate(verts):
            v = verts[(i + 1) % len(verts)]
            x0, y0 = points[u]
            x1, y1 = points[v]
            acc += x0 * y1 - x1 * y0
        return acc / 2.0

    if faces:
        outer = max(range(len(faces)), key=lambda i: abs(area(faces[i])))
        faces[outer]["outer"] = True
    return faces, used


def segments_cross(points, edge_records):
    def orient(a, b, c):
        return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])

    def proper(p, q, r, s):
        o1, o2 = orient(p, q, r), orient(p, q, s)
        o3, o4 = orient(r, s, p), orient(r, s, q)
        return o1 * o2 < 0 and o3 * o4 < 0

    pairs = []
    for eid, u, v in edge_records:
        if u == v or u not in points or v not in points:
            continue
        pairs.append((eid, u, v))
    hits = []
    for i, (e1, a, b) in enumerate(pairs):
        for e2, c, d in pairs[i + 1:]:
            if len({a, b, c, d}) < 4:
                continue
            if proper(points[a], points[b], points[c], points[d]):
                hits.append((e1, e2))
    return hits


def faces_text(points, edge_records, n_vertices):
    faces, used = face_walks(points, edge_records)
    lengths = [face["length"] for face in faces]
    total = sum(lengths)
    lines = [f"Faces: {len(faces)}", f"Edges in the walk: {used}"]
    for i, face in enumerate(faces, start=1):
        mark = " outer" if face["outer"] else ""
        lines.append(f"Face {i}{mark}: length {face['length']}")
    lines.append(f"Sum of the lengths = {total}")
    lines.append(f"Twice the number of edges = {2 * used}")
    lines.append("The two sums agree." if total == 2 * used else "The two sums do not agree.")
    crosses = segments_cross(points, edge_records)
    if crosses:
        lines.append(f"The drawing has {len(crosses)} crossing pair{'s' if len(crosses) != 1 else ''}.")
        lines.append("A crossing is not a vertex of these walks.")
    else:
        lines.append("No edge crossings in this drawing.")
    if n_vertices and not edge_records:
        lines.append("With no edges there is one face, the whole plane.")
    return "\n".join(lines), faces, used


def euler_text(adj, points, edge_records):
    faces, used = face_walks(points, edge_records)
    # No edges: one face. face_walks already returns that.
    f = len(faces)
    n = len(adj)
    e = sum(len(adj[v]) for v in adj) // 2
    # The walk ignores loops, so compare against the edges it used when
    # the stored size counts only those edges. Report both.
    k = len(components(adj)) if adj else 0
    if n == 0:
        return "Nothing in scope."
    expected = k + 1
    value = n - e + f
    lines = [
        f"n = {n}",
        f"e = {e}",
        f"f = {f}",
        f"k = {k}",
        f"n − e + f = {value}",
        f"k + 1 = {expected}",
        "Euler's formula holds for this drawing." if value == expected else "Euler's formula does not hold for this drawing.",
    ]
    if e != used:
        lines.append(f"The face walk used {used} edges. Loops are left out of the walk.")
    crosses = segments_cross(points, edge_records)
    if crosses:
        lines.append("Crossings are not vertices, so a crossed drawing need not satisfy the plane formula.")
    return "\n".join(lines)


def dual_description(points, edge_records):
    """One dual vertex per face. An edge joins the faces on the two sides of a primal edge."""
    faces, used = face_walks(points, edge_records)
    if used == 0:
        return {"faces": faces, "dual_edges": [], "centroids": []}
    darts = []
    for eid, u, v in edge_records:
        if u == v or u not in points or v not in points:
            continue
        darts.append((u, v, eid))
        darts.append((v, u, eid))
    rotation = _rotation(points, darts)
    nxt = {}
    for u, order in rotation.items():
        deg = len(order)
        for i, (v, eid) in enumerate(order):
            w, fid = order[(i + 1) % deg]
            nxt[(v, u, eid)] = (u, w, fid)
    seen = set()
    face_of = {}
    face_index = 0
    centroids = []
    for dart in list(nxt):
        if dart in seen:
            continue
        walk = []
        cur = dart
        while cur not in seen:
            seen.add(cur)
            walk.append(cur)
            face_of[cur] = face_index
            cur = nxt[cur]
        sx = sy = 0.0
        for u, _v, _eid in walk:
            x, y = points[u]
            sx += x
            sy += y
        centroids.append((sx / len(walk), sy / len(walk)) if walk else (0.0, 0.0))
        face_index += 1
    dual_edges = []
    seen_e = set()
    for u, v, eid in darts:
        if eid in seen_e:
            continue
        seen_e.add(eid)
        left = face_of.get((u, v, eid))
        right = face_of.get((v, u, eid))
        if left is None or right is None:
            continue
        dual_edges.append((left, right, eid))
    return {"faces": face_index, "dual_edges": dual_edges, "centroids": centroids}


def dual_text(points, edge_records):
    built = dual_description(points, edge_records)
    loops = sum(1 for a, b, _eid in built["dual_edges"] if a == b)
    lines = [
        f"Dual vertices (one per face): {built['faces'] if isinstance(built['faces'], int) else len(built['faces'])}",
        f"Dual edges: {len(built['dual_edges'])}",
        f"Dual loops (from bridges): {loops}",
    ]
    if not built["dual_edges"] and (built["faces"] == 0 or built["faces"] == 1):
        lines.append("A drawing with no edges has a single dual vertex and no dual edges.")
    lines.append("A button on this result can place the dual to the right of the drawing.")
    return "\n".join(lines), built


def _degrees(adj):
    return {v: len(adj[v]) for v in adj}


def greedy_edge_color(edge_ids):
    """edge_ids are (eid, u, v). Least color missing at both ends."""
    used = {}
    coloring = {}
    for eid, u, v in edge_ids:
        if u == v:
            continue
        taken = used.get(u, set()) | used.get(v, set())
        color = 0
        while color in taken:
            color += 1
        coloring[eid] = color
        used.setdefault(u, set()).add(color)
        used.setdefault(v, set()).add(color)
    return coloring


def _proper_edge_coloring(edge_ids, coloring):
    at = {}
    for eid, u, v in edge_ids:
        if eid not in coloring or u == v:
            continue
        for vertex in (u, v):
            if coloring[eid] in at.get(vertex, set()):
                return False
            at.setdefault(vertex, set()).add(coloring[eid])
    return True


def misra_gries(adj):
    """Proper edge coloring of a simple graph with at most Δ + 1 colors.

    Returns a dict (u, v) with u < v to a color, or None when the graph is
    not simple. Each edge is colored by a maximal fan at one end, a swap of
    two colors on the path that starts at that end, and a rotation of the fan.
    That is the Misra–Gries procedure.
    """
    for v in adj:
        if v in adj[v]:
            return None
    delta = max((len(adj[v]) for v in adj), default=0)
    # None means uncolored. Colors are 0 .. delta.
    color = {}
    at = {v: {} for v in adj}

    def ek(a, b):
        return frozenset((a, b))

    def put(x, y, c):
        edge = ek(x, y)
        old = color.pop(edge, None)
        if old is not None:
            del at[x][old]
            del at[y][old]
        if c is not None:
            color[edge] = c
            at[x][c] = y
            at[y][c] = x

    def free(x):
        for c in range(delta + 1):
            if c not in at[x]:
                return c
        return None

    edges = []
    seen = set()
    for u in adj:
        for v in adj[u]:
            edge = ek(u, v)
            if edge not in seen:
                seen.add(edge)
                edges.append((u, v))
    for u, v in edges:
        fan = [v]
        in_fan = {v}
        growing = True
        while growing:
            growing = False
            for x in adj[u]:
                painted = color.get(ek(u, x))
                if x not in in_fan and painted is not None and painted not in at[fan[-1]]:
                    fan.append(x)
                    in_fan.add(x)
                    growing = True
                    break
        c = free(u)
        d = free(fan[-1])
        path = []
        x, want = u, d
        seen_path = set()
        while want in at[x] and x not in seen_path:
            seen_path.add(x)
            y = at[x][want]
            path.append((x, y))
            x, want = y, (c if want == d else d)
        previous = [color[ek(a, b)] for a, b in path]
        for a, b in path:
            put(a, b, None)
        for (a, b), old in zip(path, previous):
            put(a, b, c if old == d else d)
        j = 0
        while d in at[fan[j]]:
            j += 1
        for i in range(j):
            nxt = color.get(ek(u, fan[i + 1]))
            put(u, fan[i + 1], None)
            put(u, fan[i], nxt)
        put(u, fan[j], d)
    out = {}
    for edge, painted in color.items():
        a, b = tuple(edge)
        if not isinstance(a, int) or not isinstance(b, int):
            out[(a, b) if str(a) <= str(b) else (b, a)] = painted
        else:
            out[(a, b) if a < b else (b, a)] = painted
    return out


def misra_gries_on_edges(edge_ids, adj):
    """Color the simple graph. Map colors back onto the given edge ids.

    Parallel edges are not part of Misra–Gries. The caller handles those.
    """
    colored = misra_gries(adj)
    if colored is None:
        return None
    out = {}
    for eid, u, v in edge_ids:
        if u == v:
            continue
        key = (u, v) if u < v else (v, u)
        if key not in colored:
            return None
        out[eid] = colored[key]
    return out


def _edge_color_exact(edge_ids, palette):
    """Proper coloring with colors in palette, or False, or None if the guard trips."""
    edges = [(eid, u, v) for eid, u, v in edge_ids if u != v]
    if any(u == v for _eid, u, v in edge_ids):
        return False
    if len(edges) > EDGE_EXACT_EDGES:
        return None
    order = list(edges)
    nodes = [0]

    def search(index, at):
        nodes[0] += 1
        if nodes[0] > EDGE_EXACT_NODES:
            return None
        if index == len(order):
            return {}
        eid, u, v = order[index]
        blocked = at.get(u, set()) | at.get(v, set())
        for color in palette:
            if color in blocked:
                continue
            at.setdefault(u, set()).add(color)
            at.setdefault(v, set()).add(color)
            found = search(index + 1, at)
            if found is None and nodes[0] > EDGE_EXACT_NODES:
                return None
            if isinstance(found, dict):
                found[eid] = color
                return found
            at[u].remove(color)
            at[v].remove(color)
        return False

    found = search(0, {})
    if found is None and nodes[0] > EDGE_EXACT_NODES:
        return None
    return found


def edge_chromatic(adj, edge_ids):
    """χ′ when it can be decided. None means the exact search was not run."""
    edges = [(eid, u, v) for eid, u, v in edge_ids if u != v]
    if any(u == v for _eid, u, v in edge_ids):
        return {"chi": None, "delta": None, "reason": "A loop is adjacent to itself, so there is no proper edge coloring."}
    if not edges:
        return {"chi": 0, "delta": 0, "reason": "There are no edges.", "coloring": {}}
    delta = max((len(adj[v]) for v in adj), default=0)
    # Multiplicity: χ′ is at least the most edges on one pair, and at least Δ.
    pair_count = {}
    for _eid, u, v in edges:
        key = (u, v) if u < v else (v, u)
        pair_count[key] = pair_count.get(key, 0) + 1
    mu = max(pair_count.values())
    simple = mu == 1
    if _is_bipartite(adj) and simple:
        coloring = _edge_color_exact(edges, range(delta))
        if coloring is False:
            coloring = None
        return {
            "chi": delta,
            "delta": delta,
            "reason": "A bipartite graph with no loop has χ′ = Δ.",
            "coloring": coloring if isinstance(coloring, dict) else None,
        }
    attempt = _edge_color_exact(edges, range(delta))
    if isinstance(attempt, dict):
        return {"chi": delta, "delta": delta, "reason": "The edges were colored with Δ colors.", "coloring": attempt}
    if attempt is False and simple:
        vizing = misra_gries_on_edges(edges, adj)
        return {
            "chi": delta + 1,
            "delta": delta,
            "reason": "No coloring with Δ colors exists. For a simple graph, Vizing's theorem gives χ′ = Δ + 1.",
            "coloring": vizing,
        }
    if attempt is False and not simple:
        upper = delta + mu
        wider = _edge_color_exact(edges, range(upper))
        chi = upper if isinstance(wider, dict) else None
        return {
            "chi": chi,
            "delta": delta,
            "reason": f"The graph has parallel edges (μ = {mu}). Vizing's bound for that case is Δ + μ = {upper}.",
            "coloring": wider if isinstance(wider, dict) else greedy_edge_color(edges),
        }
    return {
        "chi": None,
        "delta": delta,
        "reason": f"Exact search stops after {EDGE_EXACT_EDGES} edges so the window cannot hang. Δ = {delta}. A simple graph then has χ′ equal to Δ or Δ + 1.",
        "coloring": greedy_edge_color(edges),
    }


def _is_bipartite(adj):
    color = {}
    for start in adj:
        if start in color:
            continue
        color[start] = 0
        queue = deque([start])
        while queue:
            u = queue.popleft()
            for v in adj[u]:
                if v not in color:
                    color[v] = 1 - color[u]
                    queue.append(v)
                elif color[v] == color[u]:
                    return False
    return True


def class_text(adj, edge_ids):
    report = edge_chromatic(adj, edge_ids)
    delta = report["delta"]
    chi = report["chi"]
    lines = [report["reason"]]
    if delta is not None:
        lines.insert(0, f"Δ = {delta}")
    if chi is None:
        lines.append("Class: not decided.")
    elif chi == delta:
        lines.append("χ′ = Δ")
        lines.append("Class 1.")
    elif delta is not None and chi == delta + 1:
        lines.append("χ′ = Δ + 1")
        lines.append("Class 2.")
    else:
        lines.append(f"χ′ = {chi}")
    return "\n".join(lines), report


def overfull(adj):
    n = len(adj)
    e = sum(len(adj[v]) for v in adj) // 2
    delta = max((len(adj[v]) for v in adj), default=0)
    if n == 0:
        return "Overfull: No\nThere are no vertices."
    if any(v in adj[v] for v in adj):
        return "Overfull is stated for simple graphs.\nThis graph has a loop."
    if n % 2 == 0:
        return f"Overfull: No\nn = {n} is even. An overfull graph has odd order.\nΔ = {delta}, e = {e}."
    cap = delta * (n - 1) / 2
    yes = e > cap
    lines = [
        f"n = {n}, e = {e}, Δ = {delta}",
        f"Δ(n − 1) / 2 = {cap:g}",
        "Overfull: Yes" if yes else "Overfull: No",
    ]
    if yes:
        lines.append("An overfull simple graph is Class 2.")
    return "\n".join(lines)


def one_factorization(adj, edge_ids):
    n = len(adj)
    if n == 0:
        return "1-factorization: Yes\nThere is nothing to factor."
    degrees = {v: len(adj[v]) for v in adj}
    delta = max(degrees.values()) if degrees else 0
    if any(v in adj[v] for v in adj):
        return "1-factorization: No\nA loop cannot sit in a matching."
    if any(d != delta for d in degrees.values()):
        return f"1-factorization: No\nThe graph is not regular. Degrees run from {min(degrees.values())} to {delta}."
    if delta == 0:
        return "1-factorization: Yes\nThere are no edges. The empty factorization is regular of degree 0."
    if n % 2 == 1:
        return "1-factorization: No\nA positive-degree regular graph of odd order has no 1-factor."
    report = edge_chromatic(adj, edge_ids)
    if report["chi"] is None:
        return "1-factorization: not decided\n" + report["reason"]
    if report["chi"] == delta:
        return f"1-factorization: Yes\nThe graph is {delta}-regular of even order and χ′ = Δ, so the color classes are 1-factors."
    return f"1-factorization: No\nχ′ = {report['chi']} and Δ = {delta}. A 1-factorization needs χ′ = Δ."


def _hamilton_dp(adj, cycle):
    verts = list(adj)
    n = len(verts)
    if n > HAM_LIMIT:
        return None
    if n == 0:
        return []
    if cycle and n < 3:
        return False
    index = {v: i for i, v in enumerate(verts)}
    masks = 1 << n
    prev = [[-2] * n for _ in range(masks)]
    start = 0
    prev[1 << start][start] = -1
    nbr = [0] * n
    for v, i in index.items():
        bits = 0
        for w in adj[v]:
            bits |= 1 << index[w]
        nbr[i] = bits
    for mask in range(masks):
        if (mask & 1) == 0:
            continue
        for v in range(n):
            if prev[mask][v] == -2:
                continue
            bits = nbr[v]
            while bits:
                bit = bits & -bits
                bits -= bit
                j = bit.bit_length() - 1
                if mask & bit:
                    continue
                nmask = mask | bit
                if prev[nmask][j] == -2:
                    prev[nmask][j] = v
    full = masks - 1
    ends = []
    for v in range(n):
        if prev[full][v] == -2:
            continue
        if cycle and v != start and (nbr[v] & 1) == 0:
            continue
        if cycle and v == start and n > 1:
            continue
        ends.append(v)
        if not cycle:
            break
    if not ends:
        return False
    end = ends[0]
    path = []
    mask = full
    v = end
    while v != -1:
        path.append(verts[v])
        p = prev[mask][v]
        mask ^= 1 << v
        v = p
    path.reverse()
    if cycle and n >= 3:
        path.append(path[0])
    return path


def hamilton_cycle(adj):
    return _hamilton_dp(adj, True)


def hamilton_path(adj):
    return _hamilton_dp(adj, False)


def hamilton_text(adj, cycle):
    n = len(adj)
    kind = "cycle" if cycle else "path"
    if n > HAM_LIMIT:
        return f"Hamilton {kind}: not searched\nExact search stops at {HAM_LIMIT} vertices. This graph has {n}."
    found = hamilton_cycle(adj) if cycle else hamilton_path(adj)
    if found is False:
        return f"Hamilton {kind}: No"
    if not found:
        return f"Hamilton {kind}: Yes\nThe empty graph has an empty {kind}."
    names = " – ".join(str(v) for v in found)
    return f"Hamilton {kind}: Yes\n{names}"


def dirac(adj):
    n = len(adj)
    if n < 3:
        return "Dirac's condition: No\nThe condition asks for at least 3 vertices."
    need = n / 2
    short = [v for v in adj if len(adj[v]) < need]
    if short:
        return f"Dirac's condition: No\nIt asks every degree to be at least n/2 = {need:g}. {len(short)} vertices are short of that.\nThe condition is sufficient, not necessary."
    return f"Dirac's condition: Yes\nEvery degree is at least n/2 = {need:g}, so the graph is Hamiltonian."


def ore(adj):
    n = len(adj)
    if n < 3:
        return "Ore's condition: No\nThe condition asks for at least 3 vertices."
    verts = list(adj)
    bad = 0
    for i, u in enumerate(verts):
        for v in verts[i + 1:]:
            if v in adj[u]:
                continue
            if len(adj[u]) + len(adj[v]) < n:
                bad += 1
    if bad:
        return f"Ore's condition: No\n{bad} nonadjacent pair{'s are' if bad != 1 else ' is'} below degree sum n = {n}.\nThe condition is sufficient, not necessary."
    return f"Ore's condition: Yes\nEvery nonadjacent pair has degree sum at least n = {n}, so the graph is Hamiltonian."


def bondy_chvatal(adj):
    n = len(adj)
    if n == 0:
        return "The closure is empty.", []
    closed = {v: set(adj[v]) for v in adj}
    degree = {v: len(closed[v]) for v in closed}
    added = []
    verts = list(closed)
    changed = True
    while changed:
        changed = False
        for i, u in enumerate(verts):
            for v in verts[i + 1:]:
                if v in closed[u]:
                    continue
                if degree[u] + degree[v] >= n:
                    closed[u].add(v)
                    closed[v].add(u)
                    degree[u] += 1
                    degree[v] += 1
                    added.append((u, v))
                    changed = True
    lines = [f"Added edges: {len(added)}"]
    if added:
        lines.extend(f"{a} – {b}" for a, b in added)
    else:
        lines.append("No edge was added. The graph is already closed.")
    if n <= HAM_LIMIT:
        cycle = hamilton_cycle(closed)
        if cycle:
            lines.append("The closure is Hamiltonian, so the original graph is Hamiltonian.")
        elif cycle is False:
            lines.append("The closure is not Hamiltonian, so the original graph is not Hamiltonian.")
    else:
        lines.append(f"The closure was not searched for a cycle. Exact search stops at {HAM_LIMIT} vertices.")
    return "\n".join(lines), added


def chvatal_sequence(adj):
    n = len(adj)
    if n < 3:
        return "Chvátal's condition: No\nThe condition asks for at least 3 vertices."
    degrees = sorted(len(adj[v]) for v in adj)
    holds = True
    for i in range(1, n // 2 + 1):
        if i >= n / 2:
            break
        # 1-based d_i is degrees[i - 1].
        if degrees[i - 1] <= i and degrees[n - i - 1] < n - i:
            holds = False
            break
    shown = ", ".join(str(d) for d in degrees)
    if holds:
        return f"Chvátal's condition: Yes\nDegree sequence (nondecreasing): {shown}\nThe condition is sufficient, so the graph is Hamiltonian."
    return f"Chvátal's condition: No\nDegree sequence (nondecreasing): {shown}\nThe condition is sufficient, not necessary."


def _independence_number(adj):
    verts = list(adj)
    n = len(verts)
    if n > SUBSET_LIMIT:
        return None
    index = {v: i for i, v in enumerate(verts)}
    best = 0
    # Standard subset DP over independent sets is 2^n. n <= 18.
    nbr = [0] * n
    for v, i in index.items():
        bits = 0
        for w in adj[v]:
            bits |= 1 << index[w]
        nbr[i] = bits
    total = 1 << n
    for mask in range(total):
        ok = True
        bits = mask
        while bits:
            bit = bits & -bits
            i = bit.bit_length() - 1
            if nbr[i] & mask:
                ok = False
                break
            bits -= bit
        if ok:
            best = max(best, mask.bit_count())
    return best


def _kappa(adj):
    """Vertex connectivity. A complete graph has κ = n − 1."""
    verts = list(adj)
    n = len(verts)
    if n == 0:
        return 0
    if any(len(adj[v]) < n - 1 for v in verts):
        # Not complete. Minimum over nonadjacent pairs of a local cut, and
        # also the minimum degree is an upper bound.
        from .analysis import vertex_connectivity
        kappa, _sep = vertex_connectivity(adj)
        return kappa
    return n - 1


def chvatal_erdos(adj):
    n = len(adj)
    if n == 0:
        return "Chvátal–Erdős: No\nThere are no vertices."
    alpha = _independence_number(adj)
    kappa = _kappa(adj)
    lines = [f"κ = {kappa}"]
    if alpha is None:
        lines.append(f"α was not computed. Exact search stops at {SUBSET_LIMIT} vertices.")
        lines.append("Chvátal–Erdős: not decided")
        return "\n".join(lines)
    lines.append(f"α = {alpha}")
    if kappa >= alpha:
        lines.append("κ ≥ α, so the graph is Hamiltonian.")
        lines.append("Chvátal–Erdős: Yes")
    else:
        lines.append("κ < α. The sufficient condition does not apply.")
        lines.append("Chvátal–Erdős: No")
    return "\n".join(lines)


def maximum_matching(adj):
    """A maximum set of vertex-disjoint edges, by Edmonds' blossom algorithm.

    Returns a list of pairs. The graph is simple and undirected.
    """
    verts = list(adj)
    n = len(verts)
    if n == 0:
        return []
    index = {v: i for i, v in enumerate(verts)}
    g = [[] for _ in range(n)]
    for u, nbrs in adj.items():
        ui = index[u]
        for v in nbrs:
            if u == v:
                continue
            vi = index[v]
            if ui < vi:
                g[ui].append(vi)
                g[vi].append(ui)
    match = [-1] * n

    def find_path(root):
        parent = [-1] * n
        base = list(range(n))
        used = [False] * n
        queue = deque([root])
        used[root] = True

        def find(v):
            while base[v] != v:
                base[v] = base[base[v]]
                v = base[v]
            return v

        def lca(a, b):
            seen = [False] * n
            while True:
                a = find(a)
                seen[a] = True
                if match[a] == -1:
                    break
                a = parent[match[a]]
            while True:
                b = find(b)
                if seen[b]:
                    return b
                b = parent[match[b]]

        def mark(v, b, child):
            while find(v) != b:
                blossom[find(v)] = True
                blossom[find(match[v])] = True
                parent[v] = child
                child = match[v]
                v = parent[match[v]]

        while queue:
            v = queue.popleft()
            for to in g[v]:
                if find(v) == find(to) or match[v] == to:
                    continue
                if to == root or (match[to] != -1 and parent[match[to]] != -1):
                    cur = lca(v, to)
                    blossom = [False] * n
                    mark(v, cur, to)
                    mark(to, cur, v)
                    for i in range(n):
                        if blossom[find(i)]:
                            base[find(i)] = cur
                            if not used[i]:
                                used[i] = True
                                queue.append(i)
                elif parent[to] == -1:
                    parent[to] = v
                    if match[to] == -1:
                        cur = to
                        while cur != -1:
                            prev = parent[cur]
                            nxt = match[prev]
                            match[cur] = prev
                            match[prev] = cur
                            cur = nxt
                        return True
                    used[match[to]] = True
                    queue.append(match[to])
        return False

    for start in range(n):
        if match[start] == -1:
            find_path(start)
    pairs = []
    seen = set()
    for i, j in enumerate(match):
        if j != -1 and i not in seen:
            seen.add(i)
            seen.add(j)
            pairs.append((verts[i], verts[j]))
    return pairs


def _bipartition_sets(adj):
    color = {}
    left, right = [], []
    for start in adj:
        if start in color:
            continue
        color[start] = 0
        queue = deque([start])
        while queue:
            u = queue.popleft()
            (left if color[u] == 0 else right).append(u)
            for v in adj[u]:
                if v not in color:
                    color[v] = 1 - color[u]
                    queue.append(v)
                elif color[v] == color[u]:
                    return None
    return left, right


def konig_cover(adj, matching):
    """Minimum vertex cover of a bipartite graph from a maximum matching.

    Returns None when the graph is not bipartite.
    """
    parts = _bipartition_sets(adj)
    if parts is None:
        return None
    left, right = parts
    mate = {}
    for a, b in matching:
        mate[a] = b
        mate[b] = a
    seen = set()
    queue = deque(v for v in left if v not in mate)
    seen.update(queue)
    while queue:
        u = queue.popleft()
        if u in set(left):
            for v in adj[u]:
                if v not in seen and mate.get(u) != v:
                    seen.add(v)
                    queue.append(v)
        else:
            partner = mate.get(u)
            if partner is not None and partner not in seen:
                seen.add(partner)
                queue.append(partner)
    left_set = set(left)
    return [v for v in left if v not in seen] + [v for v in right if v in seen]


def tutte_text(adj):
    """Tutte's condition for a perfect matching. Exact only up to SUBSET_LIMIT."""
    verts = list(adj)
    n = len(verts)
    if n == 0:
        return "Tutte's condition: Yes\nThe empty graph has a perfect matching of no edges."
    if n > SUBSET_LIMIT:
        return (
            f"Tutte's condition: not searched\n"
            f"Exact search stops at {SUBSET_LIMIT} vertices. This graph has {n}."
        )
    if n % 2 == 1:
        return "Tutte's condition: No\nThe order is odd, so some odd component is left when S is empty."
    index = {v: i for i, v in enumerate(verts)}
    nbr = [0] * n
    for v, i in index.items():
        bits = 0
        for w in adj[v]:
            bits |= 1 << index[w]
        nbr[i] = bits

    def odd_components(removed):
        alive = ((1 << n) - 1) ^ removed
        seen = 0
        odd = 0
        bits = alive
        while bits:
            bit = bits & -bits
            if seen & bit:
                bits -= bit
                continue
            size = 0
            stack = bit
            seen |= bit
            while stack:
                cur = stack & -stack
                stack -= cur
                size += 1
                i = cur.bit_length() - 1
                nxt = nbr[i] & alive & ~seen
                seen |= nxt
                stack |= nxt
            if size % 2 == 1:
                odd += 1
            bits = alive & ~seen
        return odd

    for mask in range(1 << n):
        size = mask.bit_count()
        odd = odd_components(mask)
        if odd > size:
            return (
                f"Tutte's condition: No\n"
                f"Some set of {size} vertices leaves {odd} odd components.\n"
                "The graph has no perfect matching."
            )
    return (
        "Tutte's condition: Yes\n"
        "Every vertex set S leaves at most |S| odd components, so a perfect matching exists."
    )


def hungarian(left, right, weight):
    """Maximum-weight assignment. weight(u, v) is None when the edge is absent.

    Returns (pairs, total) or None when a side is empty.
    """
    if not left or not right:
        return [], 0
    rows = list(left)
    cols = list(right)
    n = max(len(rows), len(cols))
    inf = 10 ** 12
    matrix = [[0] * (n + 1) for _ in range(n + 1)]
    for i, u in enumerate(rows, start=1):
        for j, v in enumerate(cols, start=1):
            w = weight(u, v)
            matrix[i][j] = inf if w is None else -w
    for i in range(len(rows) + 1, n + 1):
        for j in range(1, n + 1):
            matrix[i][j] = 0
    for j in range(len(cols) + 1, n + 1):
        for i in range(1, len(rows) + 1):
            matrix[i][j] = 0
    u = [0] * (n + 1)
    vpot = [0] * (n + 1)
    p = [0] * (n + 1)
    way = [0] * (n + 1)
    for i in range(1, n + 1):
        p[0] = i
        j0 = 0
        minv = [inf] * (n + 1)
        used = [False] * (n + 1)
        while True:
            used[j0] = True
            i0 = p[j0]
            delta = inf
            j1 = 0
            for j in range(1, n + 1):
                if used[j]:
                    continue
                cur = matrix[i0][j] - u[i0] - vpot[j]
                if cur < minv[j]:
                    minv[j] = cur
                    way[j] = j0
                if minv[j] < delta:
                    delta = minv[j]
                    j1 = j
            for j in range(n + 1):
                if used[j]:
                    u[p[j]] += delta
                    vpot[j] -= delta
                else:
                    minv[j] -= delta
            j0 = j1
            if p[j0] == 0:
                break
        while True:
            j1 = way[j0]
            p[j0] = p[j1]
            j0 = j1
            if j0 == 0:
                break
    pairs = []
    total = 0
    for j in range(1, len(cols) + 1):
        i = p[j]
        if i == 0 or i > len(rows):
            continue
        w = weight(rows[i - 1], cols[j - 1])
        if w is None:
            continue
        pairs.append((rows[i - 1], cols[j - 1]))
        total += w
    return pairs, total


def component_condition(adj):
    """Necessary condition: c(G − S) ≤ |S| for every nonempty S."""
    verts = list(adj)
    n = len(verts)
    if n > SUBSET_LIMIT:
        return f"c(G − S) ≤ |S|: not searched\nExact search stops at {SUBSET_LIMIT} vertices. This graph has {n}."
    if n == 0:
        return "c(G − S) ≤ |S|: Yes\nThere is no nonempty set S."
    index = {v: i for i, v in enumerate(verts)}
    nbr = [0] * n
    for v, i in index.items():
        bits = 0
        for w in adj[v]:
            bits |= 1 << index[w]
        nbr[i] = bits

    def component_count(removed):
        alive = ((1 << n) - 1) ^ removed
        seen = 0
        count = 0
        bits = alive
        while bits:
            bit = bits & -bits
            if seen & bit:
                bits -= bit
                continue
            count += 1
            stack = bit
            seen |= bit
            while stack:
                cur = stack & -stack
                stack -= cur
                i = cur.bit_length() - 1
                nxt = nbr[i] & alive & ~seen
                seen |= nxt
                stack |= nxt
            bits = alive & ~seen
        return count

    worst = None
    total = 1 << n
    for mask in range(1, total):
        size = mask.bit_count()
        count = component_count(mask)
        if count > size:
            worst = (size, count)
            break
    if worst is None:
        return "c(G − S) ≤ |S|: Yes\nEvery nonempty vertex set S leaves at most |S| components.\nThis is necessary for a Hamiltonian cycle, not sufficient."
    size, count = worst
    return f"c(G − S) ≤ |S|: No\nSome set of {size} vertices leaves {count} components.\nThe graph is not Hamiltonian."
