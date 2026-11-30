"""Adjacency matrix export and the rotatable 3D view.

Edit this file for: saving a matrix, pasting a stacked matrix, or the
HTML viewer. The viewer markup is the long string in _write_matrix_view.
"""

from __future__ import annotations

import html
import json
import math
import os
import subprocess
import sys
import tempfile
import webbrowser
import tkinter as tk
from tkinter import filedialog, messagebox

from .popups import acquire
from .widgets import dist, flat_button, format_sum, parse_num


def _dot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def _cross(a, b):
    return (
        a[1] * b[2] - a[2] * b[1],
        a[2] * b[0] - a[0] * b[2],
        a[0] * b[1] - a[1] * b[0],
    )


def _norm(v):
    length = math.sqrt(_dot(v, v)) or 1.0
    return (v[0] / length, v[1] / length, v[2] / length)


class OrbitCamera:
    """Look-at camera. The world, including the axes, stays put.

    Dragging orbits around the target. The view direction is yaw around the
    vertical axis and pitch above the horizon, so the scene does not roll.
    """

    def __init__(self):
        self.yaw = 0.85
        self.pitch = 0.55
        self.distance = 5.5
        self.target = [0.0, 0.0, 0.0]
        self.fov = 0.72

    def reset(self):
        fresh = OrbitCamera()
        self.yaw = fresh.yaw
        self.pitch = fresh.pitch
        self.distance = fresh.distance
        self.target = list(fresh.target)

    def _clamp(self):
        self.pitch = max(-1.25, min(1.25, self.pitch))
        self.distance = max(1.15, min(48.0, self.distance))

    def basis(self):
        self._clamp()
        cp = math.cos(self.pitch)
        sp = math.sin(self.pitch)
        cy = math.cos(self.yaw)
        sy = math.sin(self.yaw)
        offset = (self.distance * cp * sy, self.distance * sp, self.distance * cp * cy)
        eye = (self.target[0] + offset[0], self.target[1] + offset[1], self.target[2] + offset[2])
        forward = _norm((-offset[0], -offset[1], -offset[2]))
        right = _norm(_cross(forward, (0.0, 1.0, 0.0)))
        up = _cross(right, forward)
        return eye, right, up, forward

    def project(self, point, width, height):
        eye, right, up, forward = self.basis()
        rel = (point[0] - eye[0], point[1] - eye[1], point[2] - eye[2])
        x = _dot(rel, right)
        y = _dot(rel, up)
        z = max(_dot(rel, forward), 0.05)
        focal = (height * 0.5) / math.tan(self.fov * 0.5)
        return (width * 0.5 + x / z * focal, height * 0.5 - y / z * focal, z)

    def orbit(self, dx, dy):
        self.yaw -= dx * 0.008
        self.pitch += dy * 0.008
        self._clamp()

    def pan(self, dx, dy, _width, height):
        _eye, right, up, _forward = self.basis()
        scale = self.distance / max(height, 1) * 1.15
        for index in range(3):
            self.target[index] += (-dx * right[index] + dy * up[index]) * scale

    def ray(self, sx, sy, width, height):
        eye, right, up, forward = self.basis()
        focal = (height * 0.5) / math.tan(self.fov * 0.5)
        x = (sx - width * 0.5) / max(focal, 1e-6)
        y = -(sy - height * 0.5) / max(focal, 1e-6)
        direction = _norm((
            forward[0] + right[0] * x + up[0] * y,
            forward[1] + right[1] * x + up[1] * y,
            forward[2] + right[2] * x + up[2] * y,
        ))
        return eye, direction

    def hit_plane(self, sx, sy, width, height):
        eye, direction = self.ray(sx, sy, width, height)
        _eye, _right, _up, forward = self.basis()
        denom = _dot(direction, forward)
        if abs(denom) < 1e-8:
            return None
        numer = _dot(
            (self.target[0] - eye[0], self.target[1] - eye[1], self.target[2] - eye[2]),
            forward,
        )
        t = numer / denom
        if t <= 0:
            return None
        return (
            eye[0] + direction[0] * t,
            eye[1] + direction[1] * t,
            eye[2] + direction[2] * t,
        )

    def zoom_toward(self, sx, sy, width, height, factor):
        before = self.hit_plane(sx, sy, width, height)
        self.distance *= factor
        self._clamp()
        if before is None:
            return
        after = self.hit_plane(sx, sy, width, height)
        if after is None:
            return
        for index in range(3):
            self.target[index] += before[index] - after[index]


class MatrixMixin:
    def convert_matrix(self):
        verts, edges = self._active_subgraph()
        if not verts:
            messagebox.showinfo("Empty", "Place at least one vertex."); return
        self._ensure_sigs()
        names = [self._vsig(v) for v in verts]
        order = list(verts); index = {v["id"]: i for i, v in enumerate(order)}; n = len(order)
        cells = [[[] for _ in range(n)] for _ in range(n)]
        for e in edges:
            w = self.edge_weight_display(e); i, j = index[e["u"]], index[e["v"]]
            cells[i][j].append(w)
            if not e["directed"] and i != j: cells[j][i].append(w)
        grid = [[format_sum(cells[i][j]) for j in range(n)] for i in range(n)]
        lines = ["# Adjacency matrix", "# " + self._scope_note(),
                 "# Order uses internal signatures (screen names may repeat).",
                 "# " + " ".join(names),
                 "# Cosmetics (text boxes, drawings) are ignored.", "", "Stacked form:"]
        for row in grid:
            lines.append("[ " + "  ".join(row) + " ]")
        path = filedialog.asksaveasfilename(title="Save adjacency matrix", defaultextension=".txt",
                                            filetypes=[("Text", "*.txt")], initialfile="adjacency_matrix.txt")
        if not path: return
        with open(path, "w", encoding="utf-8") as f:
            f.write("\n".join(lines) + "\n")
        self._open_file(path)
    def _stacked_from_graph(self):
        verts, edges = self._active_subgraph()
        if not verts:
            return ""
        order = list(verts)
        index = {v["id"]: i for i, v in enumerate(order)}
        n = len(order)
        cells = [[[] for _ in range(n)] for _ in range(n)]
        for e in edges:
            w = self.edge_weight_display(e)
            i, j = index[e["u"]], index[e["v"]]
            cells[i][j].append(w)
            if not e.get("directed") and i != j:
                cells[j][i].append(w)
        grid = [[format_sum(cells[i][j]) for j in range(n)] for i in range(n)]
        return "\n".join("[ " + "  ".join(row) + " ]" for row in grid)
    def visualize_matrix_dialog(self):
        win, fill = acquire(self, "visualize-matrix", "Visualize matrix", width=560, height=520)
        if not fill:
            return win
        tk.Label(win, text="Visualize matrix", fg="black", bg="white",
                 font=("Helvetica", 12, "bold")).pack(anchor="w", padx=12, pady=(12, 4))
        tk.Label(
            win,
            text="Uses the current graph if one is drawn. You can also paste stacked rows like [ 0  1  0 ].",
            fg="black", bg="white", wraplength=520, justify="left",
        ).pack(anchor="w", padx=12)
        kinds = tk.LabelFrame(win, text="Matrix type (choose one)", fg="black", bg="white")
        kinds.pack(fill="x", padx=12, pady=8)
        choice = tk.StringVar(value="A")
        for val, lab in (("A", "Adjacency (A)"), ("D", "Degree (D)"), ("L", "Laplacian (L)"),
                         ("Q", "Signless Laplacian (Q)"), ("NL", "Normalized Laplacian (NL)"),
                         ("P", "Random-walk (P)"), ("S", "Seidel (S)")):
            tk.Radiobutton(kinds, text=lab, variable=choice, value=val, fg="black", bg="white",
                           selectcolor="white", anchor="w").pack(fill="x", padx=8)
        text = tk.Text(win, width=56, height=12, fg="black", bg="white", insertbackground="black",
                       wrap="none", relief="solid", bd=2)
        text.pack(fill="both", expand=True, padx=12, pady=8)
        seed = self._stacked_from_graph()
        if seed:
            text.insert("1.0", seed)
        text.focus_set()
        bar = tk.Frame(win, bg="white")
        bar.pack(fill="x", padx=12, pady=(0, 12))

        def visualize():
            try:
                stacked = self._parse_stacked_matrix(text.get("1.0", "end"))
                derived, title = self._derive_matrix(stacked, choice.get())
            except Exception as exc:
                messagebox.showerror("Could not build matrix", str(exc), parent=win)
                return
            win.destroy()
            self._show_matrix_3d(derived, title)

        flat_button(bar, text="Cancel", fg="black", bg="white", command=win.destroy).pack(side="right", padx=4)
        flat_button(bar, text="Visualize", fg="black", bg="white", command=visualize).pack(side="right")
    @staticmethod
    def _parse_stacked_matrix(raw):
        rows = []
        for line in raw.splitlines():
            s = line.strip()
            if not s or s.startswith("#"):
                continue
            if s.lower().startswith("stacked"):
                continue
            if "[" in s:
                inner = s[s.find("[") + 1:]
                if "]" in inner:
                    inner = inner[: inner.rfind("]")]
                s = inner
            parts = s.replace(",", " ").split()
            if parts:
                rows.append(parts)
        if not rows:
            raise ValueError(
                "No matrix rows found. Draw a graph first, or paste stacked rows like:\n"
                "[ 0  1  0 ]\n[ 1  0  1 ]\n[ 0  1  0 ]"
            )
        n = len(rows[0])
        if any(len(r) != n for r in rows):
            raise ValueError("Every row must have the same number of entries.")
        if len(rows) != n:
            raise ValueError(f"The matrix must be square. Got {len(rows)} rows and {n} columns.")
        return rows
    @staticmethod
    def _fmt_entry(val):
        if isinstance(val, (int, float)):
            if abs(val - round(val)) < 1e-10: return str(int(round(val)))
            return f"{val:.4g}"
        return str(val)
    def _derive_matrix(self, stacked, kind):
        titles = {"A": "Adjacency matrix (A)", "D": "Degree matrix (D)", "L": "Laplacian (L)",
                  "Q": "Signless Laplacian (Q)", "NL": "Normalized Laplacian (NL)",
                  "P": "Random-walk matrix (P)", "S": "Seidel matrix (S)"}
        if kind == "A":
            return [[self._fmt_entry(x) for x in row] for row in stacked], titles[kind]
        A = []
        for row in stacked:
            line = []
            for x in row:
                n = parse_num(x)
                if n is None:
                    raise ValueError(f"Numeric matrix required; not a number: {x}")
                line.append(n)
            A.append(line)
        n = len(A); deg = [sum(A[i]) for i in range(n)]
        if kind == "D":
            M = [[deg[i] if i == j else 0.0 for j in range(n)] for i in range(n)]
        elif kind == "L":
            M = [[(deg[i] if i == j else 0.0) - A[i][j] for j in range(n)] for i in range(n)]
        elif kind == "Q":
            M = [[(deg[i] if i == j else 0.0) + A[i][j] for j in range(n)] for i in range(n)]
        elif kind == "NL":
            M = [[0.0]*n for _ in range(n)]
            for i in range(n):
                for j in range(n):
                    if deg[i] == 0 or deg[j] == 0:
                        M[i][j] = 1.0 if i == j else 0.0
                    else:
                        M[i][j] = (1.0 if i == j else 0.0) - A[i][j] / math.sqrt(deg[i]*deg[j])
        elif kind == "P":
            M = [[(1.0 if i==j else 0.0) if deg[i]==0 else A[i][j]/deg[i] for j in range(n)] for i in range(n)]
        elif kind == "S":
            M = [[0.0 if i==j else (-1.0 if A[i][j] != 0 else 1.0) for j in range(n)] for i in range(n)]
        else:
            raise ValueError("Unknown matrix type.")
        return [[self._fmt_entry(x) for x in row] for row in M], titles[kind]
    @staticmethod
    def _matrix_nodes_edges(matrix):
        n = len(matrix)
        nodes = []
        for i in range(n):
            ang = 2 * math.pi * i / max(n, 1)
            nodes.append([math.cos(ang), math.sin(ang), 0.22 * math.sin(2 * ang), str(i + 1)])
        edges = []
        for i in range(n):
            for j in range(n):
                val = matrix[i][j]
                if val in ("0", "0.0", "0.00"):
                    continue
                if i > j and matrix[j][i] == val:
                    continue
                edges.append([i, j, str(val)])
        return nodes, edges
    def _matrix_graph_layout(self, matrix):
        n = len(matrix)
        nodes = []
        for i in range(n):
            if n == 1:
                nodes.append([0.0, 0.0, 0.0, str(i + 1)])
                continue
            y = 1.0 - (i / (n - 1)) * 2.0
            radius = math.sqrt(max(0.0, 1.0 - y * y))
            theta = math.pi * (3.0 - math.sqrt(5.0)) * i
            nodes.append([radius * math.cos(theta), y * 0.85, radius * math.sin(theta), str(i + 1)])
        edges = []
        for i in range(n):
            for j in range(n):
                val = matrix[i][j]
                if val in ("0", "0.0", "0.00"):
                    continue
                if i > j and matrix[j][i] == val:
                    continue
                edges.append([i, j, str(val)])
        return nodes, edges
    def _show_matrix_3d(self, matrix, title="Matrix"):
        graph_nodes, graph_edges = self._matrix_graph_layout(matrix)
        n = len(matrix)
        nums = []
        for row in matrix:
            line = []
            for value in row:
                parsed = parse_num(value)
                line.append(0.0 if parsed is None else parsed)
            nums.append(line)
        peak = max((abs(value) for row in nums for value in row), default=1.0) or 1.0
        win, _fill = acquire(self, "matrix-3d", title, width=860, height=680, rebuild=True)
        tk.Label(
            win,
            text="Drag to orbit around the origin. Scroll zooms toward the pointer. Right-drag or Shift-drag pans.",
            fg="black", bg="white", font=("Helvetica", 11), wraplength=820, justify="left",
        ).pack(anchor="w", padx=10, pady=(8, 2))
        mode = tk.StringVar(value="graph")
        bar = tk.Frame(win, bg="white")
        bar.pack(fill="x", padx=10, pady=(0, 4))
        cam = OrbitCamera()
        cv = tk.Canvas(win, bg="white", highlightthickness=1, highlightbackground="#888")
        cv.pack(fill="both", expand=True, padx=8, pady=4)
        box = tk.Text(win, height=min(6, len(matrix) + 1), fg="black", bg="white", wrap="none", relief="solid", bd=1)
        box.pack(fill="x", padx=8, pady=(0, 8))
        box.insert("1.0", "\n".join("[ " + "  ".join(row) + " ]" for row in matrix))
        box.configure(state="disabled")
        state = {"drag": None, "lx": 0, "ly": 0, "vx": 0.0, "vy": 0.0, "job": None}

        def request():
            if state["job"] is None:
                state["job"] = win.after(16, frame)

        def draw():
            cv.delete("all")
            width = max(cv.winfo_width(), 40)
            height = max(cv.winfo_height(), 40)
            self._draw_orbit_scene(
                cv, cam, width, height, mode.get(), graph_nodes, graph_edges, nums, matrix, n, peak,
            )

        def frame():
            state["job"] = None
            if state["drag"] is None and (abs(state["vx"]) > 0.35 or abs(state["vy"]) > 0.35):
                cam.orbit(state["vx"], state["vy"])
                state["vx"] *= 0.84
                state["vy"] *= 0.84
                draw()
                state["job"] = win.after(16, frame)
                return
            draw()

        def pointer(ev, kind):
            state["drag"] = kind
            state["lx"], state["ly"] = ev.x, ev.y
            state["vx"] = state["vy"] = 0.0

        def down(ev):
            pointer(ev, "pan" if (ev.state & 0x0001) else "orbit")

        def pan_down(ev):
            pointer(ev, "pan")

        def move(ev):
            if not state["drag"]:
                return
            dx, dy = ev.x - state["lx"], ev.y - state["ly"]
            state["lx"], state["ly"] = ev.x, ev.y
            width = max(cv.winfo_width(), 40)
            height = max(cv.winfo_height(), 40)
            if state["drag"] == "pan":
                cam.pan(dx, dy, width, height)
            else:
                cam.orbit(dx, dy)
                state["vx"], state["vy"] = dx, dy
            request()

        def up(_ev):
            state["drag"] = None
            if abs(state["vx"]) > 0.35 or abs(state["vy"]) > 0.35:
                request()

        def wheel(ev):
            delta = ev.delta if getattr(ev, "delta", 0) else (120 if getattr(ev, "num", 0) == 4 else -120)
            factor = 0.9 if delta > 0 else 1 / 0.9
            width = max(cv.winfo_width(), 40)
            height = max(cv.winfo_height(), 40)
            cam.zoom_toward(ev.x, ev.y, width, height, factor)
            state["vx"] = state["vy"] = 0.0
            request()

        def reset():
            cam.reset()
            state["vx"] = state["vy"] = 0.0
            request()

        for label, value in (("Graph view", "graph"), ("Bar view", "bar")):
            tk.Radiobutton(
                bar, text=label, variable=mode, value=value, fg="black", bg="white",
                selectcolor="white", command=request,
            ).pack(side="left")
        flat_button(bar, text="Reset view", fg="black", bg="white", command=reset).pack(side="left", padx=12)
        cv.bind("<Button-1>", down)
        cv.bind("<B1-Motion>", move)
        cv.bind("<ButtonRelease-1>", up)
        cv.bind("<Button-3>", pan_down)
        cv.bind("<B3-Motion>", move)
        cv.bind("<ButtonRelease-3>", up)
        cv.bind("<Shift-Button-1>", pan_down)
        cv.bind("<Shift-B1-Motion>", move)
        cv.bind("<MouseWheel>", wheel)
        cv.bind("<Button-4>", wheel)
        cv.bind("<Button-5>", wheel)
        cv.bind("<Configure>", lambda _ev: request())
        win.after(40, request)
    def _draw_orbit_scene(self, cv, cam, width, height, mode, graph_nodes, graph_edges, nums, matrix, n, peak):
        """Axes through the world origin, then the matrix, far objects first."""
        length = 1.85
        origin = cam.project((0.0, 0.0, 0.0), width, height)
        axes = (
            ((length, 0.0, 0.0), (-length, 0.0, 0.0), "#d62728", "x"),
            ((0.0, length, 0.0), (0.0, -length, 0.0), "#2ca02c", "y"),
            ((0.0, 0.0, length), (0.0, 0.0, -length), "#1f77b4", "z"),
        )
        pending = [(origin[0], origin[1], "0", "#222222", False)]
        for positive, negative, color, name in axes:
            start = cam.project(negative, width, height)
            end = cam.project(positive, width, height)
            cv.create_line(start[0], start[1], end[0], end[1], fill=color, width=2)
            dx, dy = end[0] - origin[0], end[1] - origin[1]
            mag = math.hypot(dx, dy) or 1.0
            pending.append((end[0] + 14 * dx / mag, end[1] + 14 * dy / mag, name, color, True))
            for tick in (-1, 1):
                point = tuple(coord / length * tick for coord in positive)
                spot = cam.project(point, width, height)
                cv.create_line(spot[0] - 4, spot[1], spot[0] + 4, spot[1], fill=color, width=2)
                pending.append((spot[0] + 7, spot[1] + 11, str(tick), "#222222", False))
        kept = []
        for item in pending:
            if any(dist((item[0], item[1]), (other[0], other[1])) < 14 for other in kept):
                continue
            kept.append(item)
            font = ("Helvetica", 13, "bold") if item[4] else ("Helvetica", 10)
            cv.create_text(item[0], item[1], text=item[2], fill=item[3], font=font, anchor="w")
        cv.create_oval(origin[0] - 3, origin[1] - 3, origin[0] + 3, origin[1] + 3, fill="#222222", outline="#222222")
        if mode == "bar":
            span = max(n - 1, 1)
            marks = []
            for i in range(n):
                for j in range(n):
                    value = nums[i][j]
                    x = (j - (n - 1) / 2) / span * 2.2
                    z = (i - (n - 1) / 2) / span * 2.2
                    height_world = value / peak * 1.6
                    base = cam.project((x, 0.0, z), width, height)
                    top = cam.project((x, height_world, z), width, height)
                    marks.append((min(base[2], top[2]), base, top, value, matrix[i][j]))
            for _depth, base, top, value, label in sorted(marks, key=lambda item: -item[0]):
                cv.create_line(base[0], base[1], top[0], top[1], fill="#1f3b57", width=3)
                cv.create_oval(top[0] - 3, top[1] - 3, top[0] + 3, top[1] + 3, fill="#1f3b57", outline="#1f3b57")
                if value != 0:
                    cv.create_text(top[0] + 8, top[1], text=label, fill="black", anchor="w", font=("Helvetica", 9))
            return
        marks = []
        for edge in graph_edges:
            a = cam.project(graph_nodes[edge[0]], width, height)
            b = cam.project(graph_nodes[edge[1]], width, height)
            marks.append(((a[2] + b[2]) / 2, "edge", a, b, edge[2]))
        for point in graph_nodes:
            spot = cam.project(point, width, height)
            marks.append((spot[2], "node", spot, point[3]))
        for _depth, kind, *rest in sorted(marks, key=lambda item: -item[0]):
            if kind == "edge":
                a, b, label = rest
                cv.create_line(a[0], a[1], b[0], b[1], fill="#222222", width=2)
                cv.create_text((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, text=label, fill="black", font=("Helvetica", 10))
            else:
                spot, label = rest
                cv.create_oval(spot[0] - 7, spot[1] - 7, spot[0] + 7, spot[1] + 7, fill="#1f3b57", outline="#1f3b57")
                cv.create_text(spot[0] + 10, spot[1] - 8, text=label, fill="black", font=("Helvetica", 11), anchor="w")
    def _write_matrix_view(self, matrix, title="Matrix"):
        nodes, edges = self._matrix_graph_layout(matrix)
        nums = []
        for row in matrix:
            line = []
            for value in row:
                parsed = parse_num(value)
                line.append(0.0 if parsed is None else parsed)
            nums.append(line)
        peak = max((abs(value) for row in nums for value in row), default=1.0) or 1.0
        printed = html.escape("\n".join("[ " + "  ".join(row) + " ]" for row in matrix))
        safe_title = html.escape(title)
        page = _MATRIX_VIEW_HTML
        page = page.replace("__TITLE__", safe_title)
        page = page.replace("__PRINTED__", printed)
        page = page.replace("__NODES__", json.dumps(nodes))
        page = page.replace("__EDGES__", json.dumps(edges))
        page = page.replace("__NUMS__", json.dumps(nums))
        page = page.replace("__LABELS__", json.dumps(matrix))
        page = page.replace("__PEAK__", json.dumps(peak))
        path = os.path.join(tempfile.gettempdir(), "graph_editor_matrix_view.html")
        with open(path, "w", encoding="utf-8") as handle:
            handle.write(page)
        return path
    @staticmethod
    def _open_file(path):
        path = os.path.abspath(path)
        uri = "file://" + path
        try:
            webbrowser.open(uri)
            return
        except Exception:
            pass
        try:
            if sys.platform == "darwin":
                subprocess.Popen(["open", path])
            elif sys.platform.startswith("win"):
                os.startfile(path)
            else:
                subprocess.Popen(["xdg-open", path])
        except Exception as exc:
            messagebox.showinfo("Saved", f"Saved to:\n{path}\n\nCould not auto-open ({exc}).")


_MATRIX_VIEW_HTML = r"""<!DOCTYPE html>
<html><head><meta charset="utf-8"><title>__TITLE__</title>
<style>
html,body{margin:0;height:100%;background:#fff;color:#111;font-family:Helvetica,Arial,sans-serif}
header{display:flex;align-items:center;gap:12px;padding:8px 12px;flex-wrap:wrap}
h1{font-size:16px;margin:0;font-weight:600}
button,label{font:14px Helvetica,Arial,sans-serif}
#c{width:100%;height:72vh;display:block;background:#fff;touch-action:none}
pre{padding:12px;margin:0;overflow:auto}
.hint{color:#333;font-size:13px}
</style></head><body>
<header>
<h1>__TITLE__</h1>
<label><input type="radio" name="mode" value="graph" checked> Graph view</label>
<label><input type="radio" name="mode" value="bar"> Bar view</label>
<button id="reset" type="button">Reset view</button>
<span class="hint">Drag orbits the origin. Scroll zooms toward the pointer. Right-drag or Shift-drag pans.</span>
</header>
<canvas id="c"></canvas>
<pre>__PRINTED__</pre>
<script>
const nodes = __NODES__;
const edges = __EDGES__;
const nums = __NUMS__;
const labels = __LABELS__;
const peak = __PEAK__ || 1;
const canvas = document.getElementById('c');
const ctx = canvas.getContext('2d');
const cam = {yaw:0.85, pitch:0.55, distance:5.5, target:[0,0,0], fov:0.72};
let drag = null, lx = 0, ly = 0, vx = 0, vy = 0, mode = 'graph';
const clamp = () => { cam.pitch = Math.max(-1.25, Math.min(1.25, cam.pitch)); cam.distance = Math.max(1.15, Math.min(48, cam.distance)); };
const dot = (a,b) => a[0]*b[0]+a[1]*b[1]+a[2]*b[2];
const cross = (a,b) => [a[1]*b[2]-a[2]*b[1], a[2]*b[0]-a[0]*b[2], a[0]*b[1]-a[1]*b[0]];
const norm = (v) => { const L = Math.hypot(v[0],v[1],v[2]) || 1; return [v[0]/L, v[1]/L, v[2]/L]; };
function basis(){
  clamp();
  const cp = Math.cos(cam.pitch), sp = Math.sin(cam.pitch), cy = Math.cos(cam.yaw), sy = Math.sin(cam.yaw);
  const offset = [cam.distance*cp*sy, cam.distance*sp, cam.distance*cp*cy];
  const eye = [cam.target[0]+offset[0], cam.target[1]+offset[1], cam.target[2]+offset[2]];
  const forward = norm([-offset[0], -offset[1], -offset[2]]);
  const right = norm(cross(forward, [0,1,0]));
  const up = cross(right, forward);
  return {eye, right, up, forward};
}
function project(p){
  const b = basis();
  const rel = [p[0]-b.eye[0], p[1]-b.eye[1], p[2]-b.eye[2]];
  const x = dot(rel, b.right), y = dot(rel, b.up), z = Math.max(dot(rel, b.forward), 0.05);
  const focal = (canvas.height*0.5) / Math.tan(cam.fov*0.5);
  return [canvas.width*0.5 + x/z*focal, canvas.height*0.5 - y/z*focal, z];
}
function ray(sx, sy){
  const b = basis();
  const focal = (canvas.height*0.5) / Math.tan(cam.fov*0.5);
  const x = (sx - canvas.width*0.5) / focal;
  const y = -(sy - canvas.height*0.5) / focal;
  const direction = norm([
    b.forward[0] + b.right[0]*x + b.up[0]*y,
    b.forward[1] + b.right[1]*x + b.up[1]*y,
    b.forward[2] + b.right[2]*x + b.up[2]*y
  ]);
  return {eye:b.eye, direction, forward:b.forward};
}
function hitPlane(sx, sy){
  const r = ray(sx, sy);
  const denom = dot(r.direction, r.forward);
  if (Math.abs(denom) < 1e-8) return null;
  const numer = dot([cam.target[0]-r.eye[0], cam.target[1]-r.eye[1], cam.target[2]-r.eye[2]], r.forward);
  const t = numer / denom;
  if (t <= 0) return null;
  return [r.eye[0]+r.direction[0]*t, r.eye[1]+r.direction[1]*t, r.eye[2]+r.direction[2]*t];
}
function zoomToward(sx, sy, factor){
  const before = hitPlane(sx, sy);
  cam.distance *= factor;
  clamp();
  if (!before) return;
  const after = hitPlane(sx, sy);
  if (!after) return;
  cam.target = [cam.target[0]+before[0]-after[0], cam.target[1]+before[1]-after[1], cam.target[2]+before[2]-after[2]];
}
function orbit(dx, dy){ cam.yaw -= dx*0.008; cam.pitch += dy*0.008; clamp(); }
function pan(dx, dy){
  const b = basis();
  const scale = cam.distance / Math.max(canvas.height, 1) * 1.15;
  cam.target = [
    cam.target[0] + (-dx*b.right[0] + dy*b.up[0]) * scale,
    cam.target[1] + (-dx*b.right[1] + dy*b.up[1]) * scale,
    cam.target[2] + (-dx*b.right[2] + dy*b.up[2]) * scale
  ];
}
function drawAxes(){
  const length = 1.85;
  const origin = project([0,0,0]);
  const axes = [[[length,0,0],[-length,0,0],'#d62728','x'],[[0,length,0],[0,-length,0],'#2ca02c','y'],[[0,0,length],[0,0,-length],'#1f77b4','z']];
  const pending = [[origin[0], origin[1], '0', '#222', false]];
  for (const [positive, negative, color, name] of axes){
    const a = project(negative), b = project(positive);
    ctx.strokeStyle = color; ctx.lineWidth = 2;
    ctx.beginPath(); ctx.moveTo(a[0], a[1]); ctx.lineTo(b[0], b[1]); ctx.stroke();
    const dx = b[0]-origin[0], dy = b[1]-origin[1], mag = Math.hypot(dx, dy) || 1;
    pending.push([b[0]+14*dx/mag, b[1]+14*dy/mag, name, color, true]);
    for (const tick of [-1, 1]){
      const point = positive.map(coord => coord/length*tick);
      const spot = project(point);
      ctx.beginPath(); ctx.moveTo(spot[0]-4, spot[1]); ctx.lineTo(spot[0]+4, spot[1]); ctx.stroke();
      pending.push([spot[0]+7, spot[1]+11, String(tick), '#222', false]);
    }
  }
  const kept = [];
  ctx.textAlign = 'left'; ctx.textBaseline = 'middle';
  for (const item of pending){
    if (kept.some(other => Math.hypot(item[0]-other[0], item[1]-other[1]) < 14)) continue;
    kept.push(item);
    ctx.fillStyle = item[3];
    ctx.font = item[4] ? 'bold 13px Helvetica' : '10px Helvetica';
    ctx.fillText(item[2], item[0], item[1]);
  }
  ctx.fillStyle = '#222';
  ctx.beginPath(); ctx.arc(origin[0], origin[1], 3, 0, 6.3); ctx.fill();
}
function draw(){
  const w = canvas.clientWidth, h = canvas.clientHeight;
  if (canvas.width !== w || canvas.height !== h){ canvas.width = w; canvas.height = h; }
  ctx.clearRect(0, 0, w, h);
  drawAxes();
  const marks = [];
  if (mode === 'bar'){
    const n = nums.length, span = Math.max(n-1, 1);
    for (let i=0;i<n;i++) for (let j=0;j<n;j++){
      const value = nums[i][j];
      const x = (j-(n-1)/2)/span*2.2, z = (i-(n-1)/2)/span*2.2, hy = value/peak*1.6;
      const base = project([x,0,z]), top = project([x,hy,z]);
      marks.push([Math.min(base[2], top[2]), 'bar', base, top, value, labels[i][j]]);
    }
  } else {
    for (const e of edges){
      const a = project(nodes[e[0]]), b = project(nodes[e[1]]);
      marks.push([(a[2]+b[2])/2, 'edge', a, b, e[2]]);
    }
    for (const p of nodes){
      const spot = project(p);
      marks.push([spot[2], 'node', spot, p[3]]);
    }
  }
  marks.sort((a,b) => b[0]-a[0]);
  for (const mark of marks){
    if (mark[1] === 'edge'){
      ctx.strokeStyle = '#222'; ctx.lineWidth = 2; ctx.beginPath();
      ctx.moveTo(mark[2][0], mark[2][1]); ctx.lineTo(mark[3][0], mark[3][1]); ctx.stroke();
      ctx.fillStyle = '#000'; ctx.font = '12px Helvetica'; ctx.textAlign = 'center';
      ctx.fillText(mark[4], (mark[2][0]+mark[3][0])/2, (mark[2][1]+mark[3][1])/2);
    } else if (mark[1] === 'node'){
      ctx.fillStyle = '#1f3b57'; ctx.beginPath(); ctx.arc(mark[2][0], mark[2][1], 7, 0, 6.3); ctx.fill();
      ctx.fillStyle = '#000'; ctx.font = '13px Helvetica'; ctx.textAlign = 'left';
      ctx.fillText(mark[3], mark[2][0]+10, mark[2][1]-8);
    } else {
      ctx.strokeStyle = '#1f3b57'; ctx.lineWidth = 3;
      ctx.beginPath(); ctx.moveTo(mark[2][0], mark[2][1]); ctx.lineTo(mark[3][0], mark[3][1]); ctx.stroke();
      ctx.beginPath(); ctx.arc(mark[3][0], mark[3][1], 3, 0, 6.3); ctx.fillStyle = '#1f3b57'; ctx.fill();
      if (mark[4] !== 0){
        ctx.fillStyle = '#000'; ctx.font = '11px Helvetica'; ctx.textAlign = 'left';
        ctx.fillText(mark[5], mark[3][0]+8, mark[3][1]);
      }
    }
  }
}
function frame(){
  if (!drag && (Math.abs(vx) > 0.35 || Math.abs(vy) > 0.35)){
    orbit(vx, vy); vx *= 0.84; vy *= 0.84;
  }
  draw();
  requestAnimationFrame(frame);
}
canvas.addEventListener('pointerdown', (e) => {
  canvas.setPointerCapture(e.pointerId);
  drag = (e.button === 2 || e.shiftKey) ? 'pan' : 'orbit';
  lx = e.clientX; ly = e.clientY; vx = 0; vy = 0;
});
window.addEventListener('pointerup', () => { drag = null; });
window.addEventListener('pointermove', (e) => {
  if (!drag) return;
  const dx = e.clientX-lx, dy = e.clientY-ly;
  lx = e.clientX; ly = e.clientY;
  if (drag === 'pan') pan(dx, dy);
  else { orbit(dx, dy); vx = dx; vy = dy; }
});
canvas.addEventListener('wheel', (e) => {
  e.preventDefault();
  const rect = canvas.getBoundingClientRect();
  const factor = e.deltaY < 0 ? 0.9 : 1/0.9;
  zoomToward(e.clientX-rect.left, e.clientY-rect.top, factor);
  vx = 0; vy = 0;
}, {passive:false});
canvas.addEventListener('contextmenu', (e) => e.preventDefault());
document.getElementById('reset').addEventListener('click', () => {
  cam.yaw = 0.85; cam.pitch = 0.55; cam.distance = 5.5; cam.target = [0,0,0]; vx = 0; vy = 0;
});
for (const input of document.querySelectorAll('input[name=mode]')){
  input.addEventListener('change', () => { if (input.checked) mode = input.value; });
}
window.addEventListener('resize', draw);
requestAnimationFrame(frame);
</script></body></html>
"""
