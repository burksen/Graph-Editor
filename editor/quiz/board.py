"""Draw one identification question on a canvas.

Coordinates match the editor: world y grows upward, and an arrow runs from
the edge's u (tail) to v (head). Faces come from the same tracer the bank
validator uses, so a click can be checked against the stored face id.
"""

from __future__ import annotations

import math
from pathlib import Path

from ..widgets import VERTEX_R, dist

try:
    from quiz_mode.tools.planar import face_containing, trace_faces
except ModuleNotFoundError:  # running the editor from a directory that is not the project root
    import sys
    _ROOT = Path(__file__).resolve().parents[2]
    if str(_ROOT) not in sys.path:
        sys.path.insert(0, str(_ROOT))
    from quiz_mode.tools.planar import face_containing, trace_faces


EDGE_INK = "#333333"
VERTEX_FILL = "#dbe7f3"
VERTEX_LINE = "#1f3b57"
BUILT_HALO = "#9aa7b8"
MARK_GOLD = "#e6b800"
SELECT_INK = "#e07a1f"
CORRECT_INK = "#1f9d55"
WRONG_INK = "#d12b2b"
REVEAL_INK = "#c9a227"
POINT_FILL = "#f3d27a"
POINT_LINE = "#7a5b12"
DUAL_INK = "#7a5ea8"
FACE_FILLS = ("#d9ead3", "#d0e2f3", "#fff2cc", "#fce5cd", "#ead1dc", "#d9d2e9")


def _compact(value):
    if isinstance(value, bool):
        return str(value)
    if isinstance(value, float) and value.is_integer():
        return str(int(value))
    return str(value)


def edge_caption(edge):
    """Label text, or flow/capacity when the file stored the numbers without a label."""
    if edge.get("label"):
        return str(edge["label"])
    flow = edge.get("flow", None)
    capacity = edge.get("capacity", None)
    if flow is not None and capacity is not None:
        return f"{_compact(flow)}/{_compact(capacity)}"
    if capacity is not None:
        return _compact(capacity)
    if flow is not None:
        return _compact(flow)
    return None


class QuizBoard:
    def __init__(self, canvas):
        self.canvas = canvas
        self.question = None
        self.zoom = 1.0
        self.pan_x = 40.0
        self.pan_y = 40.0
        self.vertex_radius = float(VERTEX_R)
        self.faces = []
        self.face_error = ""
        self.warnings = []
        self.vertices = []
        self.edges = []
        self._vertex = {}
        self._edge = {}

    def clear(self):
        self.question = None
        self.faces = []
        self.face_error = ""
        self.warnings = []
        self.canvas.delete("all")

    def set_question(self, question):
        self.question = question
        self.warnings = []
        self.face_error = ""
        self.vertices = list(question.vertices)
        self._vertex = {vertex["id"]: vertex for vertex in self.vertices}
        self.edges = list(question.edges)
        self._edge = {edge["id"]: edge for edge in self.edges}
        self.faces = []
        if question.target == "face":
            try:
                self.faces = trace_faces(self.vertices, self.edges)
            except ValueError as exc:
                self.face_error = str(exc)
                self.warnings.append(f"{question.id}: {exc}")

    def to_screen(self, x, y):
        return self.pan_x + float(x) * self.zoom, self.pan_y - float(y) * self.zoom

    def to_world(self, sx, sy):
        zoom = self.zoom or 1.0
        return (sx - self.pan_x) / zoom, (self.pan_y - sy) / zoom

    def _world_points(self):
        points = [(float(vertex["x"]), float(vertex["y"])) for vertex in self.vertices]
        for point in (self.question.points if self.question else []):
            points.append((float(point["x"]), float(point["y"])))
        dual = self.question.dual if self.question else None
        if isinstance(dual, dict):
            for vertex in dual.get("vertices") or []:
                points.append((float(vertex["x"]), float(vertex["y"])))
        for edge in self.edges:
            if edge["u"] == edge["v"]:
                handle = self._loop_handle(edge)
                points.append(handle)
        return points

    def fit(self, width, height, top, bottom):
        points = self._world_points()
        width = max(int(width), 80)
        height = max(int(height), 80)
        if not points:
            self.zoom = 1.0
            self.pan_x = width / 2
            self.pan_y = height / 2
            self.vertex_radius = float(VERTEX_R)
            return
        xs = [point[0] for point in points]
        ys = [point[1] for point in points]
        min_x, max_x = min(xs), max(xs)
        min_y, max_y = min(ys), max(ys)
        span_x = max(max_x - min_x, 40.0)
        span_y = max(max_y - min_y, 40.0)
        pad = 28
        avail_w = max(80.0, width - 2 * pad)
        avail_h = max(80.0, height - top - bottom - pad)
        self.zoom = min(avail_w / span_x, avail_h / span_y, 2.2)
        center_x = (min_x + max_x) / 2.0
        center_y = (min_y + max_y) / 2.0
        view_x = width / 2.0
        view_y = top + (height - top - bottom) / 2.0
        self.pan_x = view_x - center_x * self.zoom
        self.pan_y = view_y + center_y * self.zoom
        spacing = span_x
        for left in self.vertices:
            for right in self.vertices:
                if left is right:
                    continue
                gap = math.hypot(float(left["x"]) - float(right["x"]), float(left["y"]) - float(right["y"]))
                if gap > 1:
                    spacing = min(spacing, gap)
        self.vertex_radius = min(float(VERTEX_R), max(7.0, spacing * self.zoom * 0.28))

    def _loop_handle(self, edge):
        vertex = self._vertex.get(edge["u"])
        if vertex is None:
            return 0.0, 0.0
        if "loop_hx" in edge and "loop_hy" in edge:
            return float(edge["loop_hx"]), float(edge["loop_hy"])
        return float(vertex["x"]), float(vertex["y"]) + 70.0

    def paint(self, *, tentative=None, found_ids=(), wrong_ids=(), revealed_ids=()):
        canvas = self.canvas
        canvas.delete("all")
        question = self.question
        if question is None:
            return
        found = {str(item) for item in found_ids}
        wrong = {str(item) for item in wrong_ids}
        revealed = {str(item) for item in revealed_ids}
        tentative_id = None if tentative is None else str(tentative)
        if question.target == "face":
            self._paint_faces(found, wrong, revealed, tentative_id)
        if question.dual:
            self._paint_dual()
        for edge in self.edges:
            self._paint_edge(edge, role=self._role(str(edge["id"]), found, wrong, revealed, tentative_id))
        if question.target == "route":
            self._paint_routes(found, wrong, revealed, tentative_id)
        for point in question.points:
            self._paint_point(point, role=self._role(str(point["id"]), found, wrong, revealed, tentative_id))
        marked = question.marked
        special = marked[0] if marked else None
        for vertex in self.vertices:
            vid = str(vertex["id"])
            self._paint_vertex(
                vertex,
                role=self._role(vid, found, wrong, revealed, tentative_id),
                marked=vid in set(marked),
                special=vid == special,
            )

    @staticmethod
    def _role(object_id, found, wrong, revealed, tentative):
        if object_id in found:
            return "correct"
        if object_id in wrong:
            return "wrong"
        if object_id in revealed:
            return "revealed"
        if object_id == tentative:
            return "tentative"
        return None

    def _paint_faces(self, found, wrong, revealed, tentative):
        bounded = [face for face in self.faces if not face.get("outer")]
        for index, face in enumerate(bounded):
            polygon = face.get("polygon") or []
            if len(polygon) < 3:
                continue
            flat = []
            for x, y in polygon:
                sx, sy = self.to_screen(x, y)
                flat.extend((sx, sy))
            role = self._role(face["id"], found, wrong, revealed, tentative)
            fill = FACE_FILLS[index % len(FACE_FILLS)]
            outline = "#9bb0a6"
            width = 1
            if role == "correct":
                outline, width = CORRECT_INK, 3
            elif role == "wrong":
                outline, width = WRONG_INK, 3
            elif role == "revealed":
                outline, width = REVEAL_INK, 3
            elif role == "tentative":
                outline, width = SELECT_INK, 3
            tags = ("face",) if role is None else ("face", "mark", role)
            self.canvas.create_polygon(*flat, fill=fill, outline=outline, width=width, tags=tags)
            cx = sum(point[0] for point in polygon) / len(polygon)
            cy = sum(point[1] for point in polygon) / len(polygon)
            sx, sy = self.to_screen(cx, cy)
            self.canvas.create_text(
                sx, sy, text=str(face.get("length", "")), fill="#5c6b62",
                font=("Helvetica", 9), tags=("face",),
            )
        # The outer face is the unshaded margin. A locked or tentative outer face
        # gets a corner mark so the choice is visible.
        outer = next((face for face in self.faces if face.get("outer")), None)
        if outer is None:
            return
        role = self._role(outer["id"], found, wrong, revealed, tentative)
        if role is None:
            return
        color = {"correct": CORRECT_INK, "wrong": WRONG_INK, "revealed": REVEAL_INK, "tentative": SELECT_INK}[role]
        self.canvas.create_text(
            16, self.canvas.winfo_height() - 70, anchor="sw", text="outer face",
            fill=color, font=("Helvetica", 10, "bold"), tags=("face", role),
        )

    def _paint_dual(self):
        dual = self.question.dual or {}
        vertices = {vertex["id"]: vertex for vertex in dual.get("vertices") or []}
        for edge in dual.get("edges") or []:
            u = vertices.get(edge.get("u"))
            v = vertices.get(edge.get("v"))
            if u is None or v is None:
                continue
            x1, y1 = self.to_screen(u["x"], u["y"])
            if edge.get("u") == edge.get("v"):
                self.canvas.create_oval(
                    x1 - 16, y1 - 22, x1 + 10, y1 - 4, outline=DUAL_INK, width=2, dash=(3, 2), tags=("dual",),
                )
                continue
            x2, y2 = self.to_screen(v["x"], v["y"])
            self.canvas.create_line(x1, y1, x2, y2, fill=DUAL_INK, width=2, dash=(4, 3), tags=("dual",))
        for vertex in vertices.values():
            sx, sy = self.to_screen(vertex["x"], vertex["y"])
            self.canvas.create_oval(sx - 5, sy - 5, sx + 5, sy + 5, fill="#efe6f7", outline=DUAL_INK, width=2, tags=("dual",))

    def _edge_color(self, edge):
        color = edge.get("color")
        if not color:
            return EDGE_INK
        return str(color)

    def _span_count(self, edge):
        """How many vertices sit strictly inside this segment. A chord over them is bowed out."""
        if edge["u"] == edge["v"]:
            return 0
        u = self._vertex.get(edge["u"])
        v = self._vertex.get(edge["v"])
        if u is None or v is None:
            return 0
        ax, ay = float(u["x"]), float(u["y"])
        bx, by = float(v["x"]), float(v["y"])
        dx, dy = bx - ax, by - ay
        length2 = dx * dx + dy * dy
        if length2 < 1e-6:
            return 0
        limit = math.sqrt(length2) * 1e-3
        count = 0
        for vertex in self.vertices:
            if vertex["id"] in (edge["u"], edge["v"]):
                continue
            px, py = float(vertex["x"]) - ax, float(vertex["y"]) - ay
            if abs(dx * py - dy * px) > limit:
                continue
            dot = dx * px + dy * py
            if 1e-3 < dot < length2 - 1e-3:
                count += 1
        return count

    def _screen_points(self, edge):
        """Screen polyline. A chord that covers other vertices bows off the line so it can be clicked."""
        u = self._vertex[edge["u"]]
        v = self._vertex[edge["v"]]
        ax, ay = float(u["x"]), float(u["y"])
        bx, by = float(v["x"]), float(v["y"])
        count = self._span_count(edge)
        if count <= 0:
            return [self.to_screen(ax, ay), self.to_screen(bx, by)]
        dx, dy = bx - ax, by - ay
        length = math.hypot(dx, dy) or 1.0
        lift = 28.0 * count
        mx = (ax + bx) / 2.0 - dy / length * lift
        my = (ay + by) / 2.0 + dx / length * lift
        return [self.to_screen(ax, ay), self.to_screen(mx, my), self.to_screen(bx, by)]

    def _draw_polyline(self, points, color, width, directed, tags):
        if len(points) < 2:
            return
        if not directed:
            flat = [coord for point in points for coord in point]
            self.canvas.create_line(
                *flat, width=width, fill=color, smooth=len(points) > 2,
                capstyle="round", tags=tags,
            )
            return
        if len(points) > 2:
            flat = [coord for point in points[:-1] for coord in point]
            self.canvas.create_line(*flat, width=width, fill=color, capstyle="round", tags=tags)
        x1, y1 = points[-2]
        x2, y2 = points[-1]
        pad_tail = 0 if len(points) > 2 else self.vertex_radius * 0.4
        ix1, iy1, ix2, iy2 = self._inset(x1, y1, x2, y2, pad_tail, self.vertex_radius + 2)
        self._arrow(ix1, iy1, ix2, iy2, color, width)

    def _paint_edge(self, edge, role):
        u = self._vertex.get(edge["u"])
        v = self._vertex.get(edge["v"])
        if u is None or v is None:
            return
        color = self._edge_color(edge)
        built = str(edge["id"]) in set(self.question.built)
        if edge["u"] == edge["v"]:
            vx, vy = self.to_screen(u["x"], u["y"])
            hx, hy = self.to_screen(*self._loop_handle(edge))
            if built:
                self.canvas.create_line(vx, vy, hx, hy, vx, vy, smooth=True, width=7, fill=BUILT_HALO, tags=("edge",))
            if edge.get("directed"):
                self._arrow_curve(vx, vy, hx, hy, color)
            else:
                self.canvas.create_line(vx, vy, hx, hy, vx, vy, smooth=True, width=2, fill=color, tags=("edge",))
            self._role_line(role, (vx, vy, hx, hy, vx, vy), loop=True)
            caption = edge_caption(edge)
            if caption:
                self.canvas.create_text(hx, hy - 12, text=caption, fill="#222", font=("Helvetica", 9), tags=("label",))
            return
        points = self._screen_points(edge)
        if built:
            flat = [coord for point in points for coord in point]
            self.canvas.create_line(
                *flat, width=7, fill=BUILT_HALO, smooth=len(points) > 2,
                capstyle="round", tags=("edge", "built"),
            )
        self._draw_polyline(points, color, 2, bool(edge.get("directed")), ("edge",))
        if role is not None:
            flat = [coord for point in points for coord in point]
            ink = {"correct": CORRECT_INK, "wrong": WRONG_INK, "revealed": REVEAL_INK, "tentative": SELECT_INK}[role]
            self.canvas.create_line(
                *flat, width=4, fill=ink, smooth=len(points) > 2,
                capstyle="round", tags=("mark", role),
            )
        caption = edge_caption(edge)
        if caption:
            anchor = points[len(points) // 2] if len(points) > 2 else (
                (points[0][0] + points[1][0]) / 2.0, (points[0][1] + points[1][1]) / 2.0,
            )
            self.canvas.create_text(
                anchor[0], anchor[1] - 12, text=caption, fill="#222",
                font=("Helvetica", 9), tags=("label",),
            )

    def _role_line(self, role, coords, loop):
        if role is None:
            return
        color = {"correct": CORRECT_INK, "wrong": WRONG_INK, "revealed": REVEAL_INK, "tentative": SELECT_INK}[role]
        tag = role
        if loop:
            self.canvas.create_line(*coords, smooth=True, width=4, fill=color, tags=("mark", tag))
            return
        x1, y1, x2, y2 = coords
        self.canvas.create_line(x1, y1, x2, y2, width=4, fill=color, capstyle="round", tags=("mark", tag))

    def _inset(self, x1, y1, x2, y2, pad1, pad2):
        dx, dy = x2 - x1, y2 - y1
        length = math.hypot(dx, dy) or 1.0
        if pad1 + pad2 + 6 >= length:
            return x1, y1, x2, y2
        ux, uy = dx / length, dy / length
        return x1 + ux * pad1, y1 + uy * pad1, x2 - ux * pad2, y2 - uy * pad2

    def _arrow(self, x1, y1, x2, y2, fill, width):
        dx, dy = x2 - x1, y2 - y1
        length = math.hypot(dx, dy)
        if length < 1:
            return
        ux, uy = dx / length, dy / length
        head, half = 13.0, 5.5
        bx, by = x2 - ux * head, y2 - uy * head
        self.canvas.create_line(x1, y1, bx, by, fill=fill, width=width, capstyle="round", tags=("edge",))
        px, py = -uy * half, ux * half
        self.canvas.create_polygon(x2, y2, bx + px, by + py, bx - px, by - py, fill=fill, outline=fill, tags=("edge",))

    def _arrow_curve(self, vx, vy, hx, hy, fill):
        """A directed loop returns to the vertex; the head sits just off the disk."""
        dx, dy = vx - hx, vy - hy
        length = math.hypot(dx, dy) or 1.0
        ux, uy = dx / length, dy / length
        tip_x = vx - ux * (self.vertex_radius + 1)
        tip_y = vy - uy * (self.vertex_radius + 1)
        self.canvas.create_line(vx, vy, hx, hy, tip_x, tip_y, smooth=True, fill=fill, width=2, tags=("edge",))
        head, half = 12.0, 5.0
        bx, by = tip_x - ux * head, tip_y - uy * head
        px, py = -uy * half, ux * half
        self.canvas.create_polygon(
            tip_x, tip_y, bx + px, by + py, bx - px, by - py, fill=fill, outline=fill, tags=("edge",),
        )

    def _paint_point(self, point, role):
        sx, sy = self.to_screen(point["x"], point["y"])
        size = 7
        self.canvas.create_polygon(
            sx, sy - size, sx + size, sy, sx, sy + size, sx - size, sy,
            fill=POINT_FILL, outline=POINT_LINE, width=2, tags=("point",),
        )
        self.canvas.create_text(sx + 12, sy - 10, text=str(point["id"]), anchor="w", fill="#5a4310", font=("Helvetica", 8), tags=("point",))
        self._ring(sx, sy, size + 3, role)

    def _paint_vertex(self, vertex, role, marked, special):
        sx, sy = self.to_screen(vertex["x"], vertex["y"])
        radius = self.vertex_radius
        self.canvas.create_oval(
            sx - radius, sy - radius, sx + radius, sy + radius,
            fill=VERTEX_FILL, outline=VERTEX_LINE, width=2, tags=("vertex",),
        )
        label = str(vertex["id"])
        font_size = 8 if len(label) > 2 else 10
        self.canvas.create_text(sx, sy, text=label, fill=VERTEX_LINE, font=("Helvetica", font_size, "bold"), tags=("vertex",))
        if marked:
            extra = 6 if special else 4
            self.canvas.create_oval(
                sx - radius - extra, sy - radius - extra, sx + radius + extra, sy + radius + extra,
                outline=MARK_GOLD, width=3 if special else 2, tags=("marked",),
            )
            if special:
                self.canvas.create_oval(
                    sx - radius - extra - 4, sy - radius - extra - 4,
                    sx + radius + extra + 4, sy + radius + extra + 4,
                    outline=MARK_GOLD, width=2, tags=("marked",),
                )
        self._ring(sx, sy, radius + 3, role)

    def _ring(self, sx, sy, radius, role):
        if role is None:
            return
        color = {"correct": CORRECT_INK, "wrong": WRONG_INK, "revealed": REVEAL_INK, "tentative": SELECT_INK}[role]
        self.canvas.create_oval(
            sx - radius, sy - radius, sx + radius, sy + radius,
            outline=color, width=3, tags=("mark", role),
        )

    def _paint_routes(self, found, wrong, revealed, tentative):
        palette = ("#c45c26", "#2f6fdb", "#2f9e44", "#a347b5", "#b8860b")
        for index, route in enumerate(self.question.routes):
            coords = []
            for vid in route.get("vertices") or []:
                vertex = self._vertex.get(vid)
                if vertex is None:
                    continue
                sx, sy = self.to_screen(vertex["x"], vertex["y"])
                coords.extend((sx, sy))
            if len(coords) < 4:
                continue
            role = self._role(str(route["id"]), found, wrong, revealed, tentative)
            color = palette[index % len(palette)]
            width = 2
            if role == "correct":
                color, width = CORRECT_INK, 4
            elif role == "wrong":
                color, width = WRONG_INK, 4
            elif role == "revealed":
                color, width = REVEAL_INK, 4
            elif role == "tentative":
                color, width = SELECT_INK, 4
            self.canvas.create_line(*coords, fill=color, width=width, capstyle="round", joinstyle="round", tags=("route", role or "route"))

    def hit(self, sx, sy):
        """Id of the question's target under the pointer, or None."""
        question = self.question
        if question is None or question.type != "identification":
            return None
        target = question.target
        if target == "vertex":
            return self._hit_vertex(sx, sy)
        if target == "edge":
            return self._hit_edge(sx, sy)
        if target == "point":
            return self._hit_point(sx, sy)
        if target == "face":
            return self._hit_face(sx, sy)
        if target == "route":
            return self._hit_route(sx, sy)
        return None

    def _hit_vertex(self, sx, sy):
        best, found = self.vertex_radius + 6, None
        for vertex in self.vertices:
            x, y = self.to_screen(vertex["x"], vertex["y"])
            gap = dist((sx, sy), (x, y))
            if gap <= best:
                best, found = gap, str(vertex["id"])
        return found

    def _hit_point(self, sx, sy):
        best, found = 14, None
        for point in self.question.points:
            x, y = self.to_screen(point["x"], point["y"])
            gap = dist((sx, sy), (x, y))
            if gap <= best:
                best, found = gap, str(point["id"])
        return found

    def _segment_distance(self, ax, ay, bx, by, sx, sy):
        abx, aby = bx - ax, by - ay
        length = abx * abx + aby * aby
        if length < 1e-9:
            return dist((ax, ay), (sx, sy))
        t = max(0.0, min(1.0, ((sx - ax) * abx + (sy - ay) * aby) / length))
        return dist((ax + t * abx, ay + t * aby), (sx, sy))

    def _hit_edge(self, sx, sy):
        best, found = 10, None
        for edge in self.edges:
            u = self._vertex.get(edge["u"])
            v = self._vertex.get(edge["v"])
            if u is None or v is None:
                continue
            if edge["u"] == edge["v"]:
                vx, vy = self.to_screen(u["x"], u["y"])
                hx, hy = self.to_screen(*self._loop_handle(edge))
                gap = min(
                    self._segment_distance(vx, vy, hx, hy, sx, sy),
                    self._segment_distance(hx, hy, vx, vy, sx, sy),
                    dist((sx, sy), (hx, hy)),
                )
            else:
                points = self._screen_points(edge)
                gap = min(
                    self._segment_distance(points[i][0], points[i][1], points[i + 1][0], points[i + 1][1], sx, sy)
                    for i in range(len(points) - 1)
                )
            if gap < best:
                best, found = gap, str(edge["id"])
        return found

    def _hit_face(self, sx, sy):
        if not self.vertices or not self.edges:
            return None
        try:
            face = face_containing(self.vertices, self.edges, self.to_world(sx, sy))
        except ValueError:
            return None
        return face["id"]

    def _hit_route(self, sx, sy):
        """The route under the pointer.

        Several routes often share an edge. A click on that edge used to
        land on whichever route was stored first, so a simple path drawn
        on top of a longer walk could not be selected. Among the routes
        that pass through the click, the simpler one wins: fewer repeated
        vertices, then the shorter walk.
        """
        ranked = []
        for route in self.question.routes:
            coords = []
            for vid in route.get("vertices") or []:
                vertex = self._vertex.get(vid)
                if vertex is not None:
                    coords.append(self.to_screen(vertex["x"], vertex["y"]))
            if len(coords) < 2:
                continue
            gap = min(
                self._segment_distance(start[0], start[1], end[0], end[1], sx, sy)
                for start, end in zip(coords, coords[1:])
            )
            if gap < 12:
                verts = [str(vid) for vid in (route.get("vertices") or [])]
                repeats = len(verts) - len(set(verts))
                ranked.append((gap, repeats, len(verts), str(route["id"])))
        if not ranked:
            return None
        best_gap = min(item[0] for item in ranked)
        tied = [item for item in ranked if item[0] <= best_gap + 0.75]
        tied.sort(key=lambda item: (item[1], item[2], item[3]))
        return tied[0][3]

    def locate(self, object_id, width, height):
        """A screen point that should hit object_id, or None when there is no such point."""
        question = self.question
        if question is None:
            return None
        object_id = str(object_id)
        target = question.target
        if target == "vertex":
            vertex = self._vertex.get(object_id)
            if vertex is None:
                return None
            return self.to_screen(vertex["x"], vertex["y"])
        if target == "point":
            for point in question.points:
                if str(point["id"]) == object_id:
                    return self.to_screen(point["x"], point["y"])
            return None
        if target == "edge":
            edge = self._edge.get(object_id)
            if edge is None:
                return None
            if edge["u"] == edge["v"]:
                return self.to_screen(*self._loop_handle(edge))
            points = self._screen_points(edge)
            if len(points) > 2:
                return points[len(points) // 2]
            return (points[0][0] + points[1][0]) / 2.0, (points[0][1] + points[1][1]) / 2.0
        if target == "face":
            return self._locate_face(object_id, width, height)
        if target == "route":
            for route in question.routes:
                if str(route["id"]) != object_id:
                    continue
                vertices = route.get("vertices") or []
                if len(vertices) < 2:
                    return None
                a = self._vertex.get(vertices[0])
                b = self._vertex.get(vertices[1])
                if a is None or b is None:
                    return None
                return self.to_screen((float(a["x"]) + float(b["x"])) / 2.0, (float(a["y"]) + float(b["y"])) / 2.0)
        return None

    def _locate_face(self, object_id, width, height):
        face = next((item for item in self.faces if item["id"] == object_id), None)
        if face is None:
            return None
        if not face.get("outer"):
            polygon = face.get("polygon") or []
            if not polygon:
                return None
            cx = sum(point[0] for point in polygon) / len(polygon)
            cy = sum(point[1] for point in polygon) / len(polygon)
            point = self.to_screen(cx, cy)
            if self.hit(*point) == object_id:
                return point
        width = max(int(width), 1)
        height = max(int(height), 1)
        for x in range(12, width, 24):
            for y in range(12, height, 24):
                if self.hit(x, y) == object_id:
                    return float(x), float(y)
        return None
