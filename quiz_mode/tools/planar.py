"""Straight-line plane embeddings: crossings, faces, and points.

Face ids are computed from the stored vertex coordinates. A face is the left-hand
walk of directed edges, rotated so its dart list is lexicographically smallest.
The outer face is the unique walk of negative signed area. Drawings with a
crossing, or with a vertex in the interior of an edge, are rejected.
"""

from __future__ import annotations

import math
from collections import defaultdict


def _pos(vertices):
    return {vertex["id"]: (float(vertex["x"]), float(vertex["y"])) for vertex in vertices}


def _orient(a, b, c):
    return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])


def _on_segment(a, b, c):
    """True when c lies on the closed segment ab. a, b, c are collinear."""
    return (
        min(a[0], b[0]) - 1e-9 <= c[0] <= max(a[0], b[0]) + 1e-9
        and min(a[1], b[1]) - 1e-9 <= c[1] <= max(a[1], b[1]) + 1e-9
    )


def segments_cross(a, b, c, d):
    """True when the open segments ab and cd properly cross or overlap."""
    o1 = _orient(a, b, c)
    o2 = _orient(a, b, d)
    o3 = _orient(c, d, a)
    o4 = _orient(c, d, b)
    if o1 * o2 < 0 and o3 * o4 < 0:
        return True
    if abs(o1) <= 1e-9 and _on_segment(a, b, c) and c not in (a, b):
        return True
    if abs(o2) <= 1e-9 and _on_segment(a, b, d) and d not in (a, b):
        return True
    if abs(o3) <= 1e-9 and _on_segment(c, d, a) and a not in (c, d):
        return True
    if abs(o4) <= 1e-9 and _on_segment(c, d, b) and b not in (c, d):
        return True
    return False


def embedding_errors(vertices, edges):
    """Crossings and vertices that sit in the interior of an edge."""
    pos = _pos(vertices)
    errors = []
    for index, left in enumerate(edges):
        a, b = pos[left["u"]], pos[left["v"]]
        if a == b:
            errors.append(f"edge {left['id']} has coincident ends")
            continue
        for right in edges[index + 1 :]:
            share = {left["u"], left["v"]} & {right["u"], right["v"]}
            if len(share) == 2:
                errors.append(f"edges {left['id']} and {right['id']} use the same two vertices")
                continue
            c, d = pos[right["u"]], pos[right["v"]]
            if segments_cross(a, b, c, d):
                errors.append(f"edges {left['id']} and {right['id']} cross")
        for vertex in vertices:
            if vertex["id"] in (left["u"], left["v"]):
                continue
            point = pos[vertex["id"]]
            if abs(_orient(a, b, point)) <= 1e-9 and _on_segment(a, b, point):
                errors.append(f"vertex {vertex['id']} lies on edge {left['id']}")
    return errors


def _walks(vertices, edges):
    pos = _pos(vertices)
    adj = defaultdict(list)
    for edge in edges:
        u, v, eid = edge["u"], edge["v"], edge["id"]
        adj[u].append((math.atan2(pos[v][1] - pos[u][1], pos[v][0] - pos[u][0]), v, eid))
        adj[v].append((math.atan2(pos[u][1] - pos[v][1], pos[u][0] - pos[v][0]), u, eid))
    for vertex in adj:
        adj[vertex].sort()
    locate = {}
    for vertex, spokes in adj.items():
        for index, (_, neighbor, eid) in enumerate(spokes):
            locate[(vertex, neighbor, eid)] = index

    def advance(u, v, eid):
        index = locate[(v, u, eid)]
        _, neighbor, next_id = adj[v][(index - 1) % len(adj[v])]
        return v, neighbor, next_id

    seen = set()
    walks = []
    for edge in edges:
        for u, v in ((edge["u"], edge["v"]), (edge["v"], edge["u"])):
            dart = (u, v, edge["id"])
            if dart in seen:
                continue
            walk = []
            cu, cv, ce = dart
            guard = 0
            while (cu, cv, ce) not in seen:
                seen.add((cu, cv, ce))
                walk.append((cu, cv, ce))
                cu, cv, ce = advance(cu, cv, ce)
                guard += 1
                if guard > 4 * len(edges) + 2:
                    raise ValueError("face walk did not close")
            walks.append(walk)
    if len(seen) != 2 * len(edges):
        raise ValueError("a directed edge was missed while tracing faces")
    return walks, pos


def _signed_area(walk, pos):
    total = 0.0
    points = [pos[head] for _, head, _ in walk]
    for index, point in enumerate(points):
        nxt = points[(index + 1) % len(points)]
        total += point[0] * nxt[1] - nxt[0] * point[1]
    return total / 2


def _face_id(walk):
    tokens = [f"{eid}:{tail}>{head}" for tail, head, eid in walk]
    count = len(tokens)
    rotations = [tuple(tokens[index:] + tokens[:index]) for index in range(count)]
    return "F:" + "|".join(min(rotations))


def trace_faces(vertices, edges):
    """Return face records: id, length, area, outer, walk, polygon."""
    problems = embedding_errors(vertices, edges)
    if problems:
        raise ValueError(problems[0])
    walks, pos = _walks(vertices, edges)
    faces = []
    for walk in walks:
        area = _signed_area(walk, pos)
        polygon = [pos[head] for _, head, _ in walk]
        faces.append(
            {
                "id": _face_id(walk),
                "length": len(walk),
                "area": area,
                "outer": False,
                "walk": walk,
                "polygon": polygon,
            }
        )
    if not faces:
        raise ValueError("the drawing has no face")
    outer = min(faces, key=lambda face: face["area"])
    if outer["area"] >= -1e-6:
        raise ValueError("no face has negative area, so the outer face is not determined")
    negatives = [face for face in faces if face["area"] < -1e-6]
    if len(negatives) != 1:
        raise ValueError("the drawing has more than one clockwise face")
    outer["outer"] = True
    return faces


def _point_in_polygon(point, polygon):
    """Strict interior test. Returns 'inside', 'outside', or 'boundary'."""
    x, y = point
    for index, start in enumerate(polygon):
        end = polygon[(index + 1) % len(polygon)]
        if abs(_orient(start, end, point)) <= 1e-7 and _on_segment(start, end, point):
            return "boundary"
    crossings = 0
    for index, start in enumerate(polygon):
        end = polygon[(index + 1) % len(polygon)]
        if (start[1] > y) == (end[1] > y):
            continue
        xhit = (end[0] - start[0]) * (y - start[1]) / (end[1] - start[1]) + start[0]
        if xhit > x + 1e-9:
            crossings += 1
    return "inside" if crossings % 2 else "outside"


def face_containing(vertices, edges, point):
    faces = trace_faces(vertices, edges)
    bounded = [face for face in faces if not face["outer"]]
    for face in bounded:
        where = _point_in_polygon(point, face["polygon"])
        if where == "boundary":
            raise ValueError("the point lies on the drawing")
        if where == "inside":
            return face
    outer = next(face for face in faces if face["outer"])
    return outer


def dual_graph(vertices, edges):
    """Combinatorial dual. Bounded dual vertices sit at a face centroid; the outer one sits outside."""
    faces = trace_faces(vertices, edges)
    pos = _pos(vertices)
    incident = defaultdict(list)
    for face in faces:
        for tail, head, eid in face["walk"]:
            incident[eid].append(face["id"])
    dual_vertices = []
    xs = [point[0] for point in pos.values()]
    ys = [point[1] for point in pos.values()]
    for face in faces:
        if face["outer"]:
            dual_vertices.append({"id": face["id"], "x": min(xs) - 220, "y": min(ys) - 220})
            continue
        polygon = face["polygon"]
        cx = sum(point[0] for point in polygon) / len(polygon)
        cy = sum(point[1] for point in polygon) / len(polygon)
        where = _point_in_polygon((cx, cy), polygon)
        if where != "inside":
            raise ValueError(f"centroid of {face['id']} is not inside the face")
        dual_vertices.append({"id": face["id"], "x": round(cx, 1), "y": round(cy, 1)})
    dual_edges = []
    for edge in edges:
        ends = incident[edge["id"]]
        if len(ends) != 2:
            raise ValueError(f"edge {edge['id']} meets {len(ends)} face sides")
        dual_edges.append({"id": f"d:{edge['id']}", "u": ends[0], "v": ends[1], "primal": edge["id"]})
    return {"vertices": dual_vertices, "edges": dual_edges}, faces
