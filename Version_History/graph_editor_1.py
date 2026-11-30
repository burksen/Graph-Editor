#!/usr/bin/env python3
"""
Local graph sketch editor.
Run:  python graph_editor.py
"""

from __future__ import annotations

import json
import math
import os
import subprocess
import sys
import tkinter as tk
from copy import deepcopy
from tkinter import filedialog, messagebox, simpledialog


SCALE = 40.0  # pixels per weight unit (longer gap → larger weight)
VERTEX_R = 14
HANDLE_R = 7
HIT_EDGE = 8


def dist(a, b):
    return math.hypot(a[0] - b[0], a[1] - b[1])


def parse_num(s):
    try:
        return float(s)
    except (TypeError, ValueError):
        return None


def format_sum(parts):
    """Sum numeric weights; if any symbol is present, write a + expression."""
    if not parts:
        return "0"
    nums, syms = [], []
    for p in parts:
        n = parse_num(p)
        if n is None:
            syms.append(str(p))
        else:
            nums.append(n)
    total = sum(nums)
    bits = []
    if nums:
        bits.append(f"{total:.4g}")
    bits.extend(syms)
    return "+".join(bits) if bits else "0"


class Tooltip:
    def __init__(self, widget, text, delay_ms=3000):
        self.widget = widget
        self.text = text
        self.delay_ms = delay_ms
        self.tip = None
        self._job = None
        widget.bind("<Enter>", self.schedule)
        widget.bind("<Leave>", self.hide)

    def schedule(self, _=None):
        self.hide()
        if not self.text:
            return
        self._job = self.widget.after(self.delay_ms, self.show)

    def show(self):
        self._job = None
        if self.tip or not self.text:
            return
        x = self.widget.winfo_rootx() + 20
        y = self.widget.winfo_rooty() + self.widget.winfo_height() + 4
        self.tip = tw = tk.Toplevel(self.widget)
        tw.wm_overrideredirect(True)
        tw.wm_geometry(f"+{x}+{y}")
        tk.Label(
            tw,
            text=self.text,
            justify="left",
            background="#ffffe0",
            relief="solid",
            borderwidth=1,
            font=("Helvetica", 11),
            wraplength=220,
            padx=6,
            pady=4,
        ).pack()

    def hide(self, _=None):
        if self._job is not None:
            self.widget.after_cancel(self._job)
            self._job = None
        if self.tip:
            self.tip.destroy()
            self.tip = None


class LabelDialog(simpledialog.Dialog):
    def __init__(self, parent, title, initial="", initial_kind="name"):
        self.initial = initial
        self.initial_kind = initial_kind
        self.result_value = None
        self.result_kind = None
        super().__init__(parent, title)

    def body(self, master):
        tk.Label(master, text="Label:").grid(row=0, column=0, sticky="w")
        self.entry = tk.Entry(master, width=24)
        self.entry.grid(row=0, column=1, padx=6, pady=4)
        self.entry.insert(0, self.initial)
        self.kind = tk.StringVar(value=self.initial_kind)
        box = tk.LabelFrame(master, text="Type")
        box.grid(row=1, column=0, columnspan=2, sticky="ew", pady=6)
        for i, (val, lab) in enumerate(
            [
                ("name", "Name"),
                ("variable", "Variable"),
                ("integer", "Integer"),
                ("noninteger", "Non-integer number"),
            ]
        ):
            tk.Radiobutton(box, text=lab, variable=self.kind, value=val).grid(
                row=i, column=0, sticky="w"
            )
        return self.entry

    def apply(self):
        self.result_value = self.entry.get().strip()
        self.result_kind = self.kind.get()


class GraphEditor(tk.Tk):
    TOOLS = [
        (
            "mouse",
            "Mouse",
            "Drag vertices. Edges stretch with them. Length-weights update unless you set a custom weight.",
        ),
        (
            "vertex",
            "Add vertex",
            "Click the canvas to place a vertex. New vertices start unlabeled after labels are wiped.",
        ),
        (
            "edge",
            "Add edge",
            "Undirected edge. Click one vertex, then another. Click the same vertex twice for a loop.",
        ),
        (
            "arrow",
            "Add arrow",
            "Directed edge. First click is the tail, second click is the head. Same vertex twice = directed loop.",
        ),
        (
            "weight",
            "Weight edge",
            "Click an edge. Type a name, variable, or number. That replaces the length-based weight.",
        ),
        (
            "label",
            "Label vertices",
            "Turns off automatic numbers and clears labels. Then click a vertex to name it.",
        ),
    ]

    def __init__(self):
        super().__init__()
        self.title("Graph Editor")
        self.geometry("1100x720")
        self.minsize(800, 520)

        self.vertices = []  # dict: id,x,y,label,kind
        self.edges = []  # dict: id,u,v,directed,user_weight,loop_hx,loop_hy
        self.next_vid = 1
        self.next_eid = 1
        self.tool = "mouse"
        self.pending = None  # vertex id waiting for second click
        self.drag = None  # ("v", id, dx, dy) or ("h", eid, dx, dy)
        self.labels_wiped = False
        self.undo_stack = []
        self.redo_stack = []
        self._push_undo = True

        self._build()
        self._snapshot()
        self.redraw()

    # ----- UI -----
    def _build(self):
        left = tk.Frame(self)
        left.pack(side="left", fill="both", expand=True)
        right = tk.Frame(self, width=200, bg="#ececec")
        right.pack(side="right", fill="y")
        right.pack_propagate(False)

        self.canvas = tk.Canvas(left, bg="white", highlightthickness=1, highlightbackground="#888")
        self.canvas.pack(fill="both", expand=True, padx=8, pady=8)
        self.canvas.bind("<Button-1>", self.on_down)
        self.canvas.bind("<B1-Motion>", self.on_drag)
        self.canvas.bind("<ButtonRelease-1>", self.on_up)

        tk.Label(right, text="Tools", bg="#ececec", font=("Helvetica", 12, "bold")).pack(
            pady=(12, 6)
        )

        self.tool_btns = {}
        idle, active = "#f4f4f4", "#9aa3ad"
        self._idle, self._active = idle, active
        for key, title, tip in self.TOOLS:
            b = tk.Button(
                right,
                text=title,
                width=16,
                height=2,
                relief="raised",
                bg=idle,
                wraplength=140,
                command=lambda k=key: self.set_tool(k),
            )
            b.pack(padx=12, pady=4)
            Tooltip(b, tip)
            self.tool_btns[key] = b
        self._paint_tools()

        tk.Frame(right, height=2, bg="#bbb").pack(fill="x", padx=10, pady=10)

        tk.Button(right, text="Undo", command=self.undo).pack(fill="x", padx=12, pady=2)
        tk.Button(right, text="Redo", command=self.redo).pack(fill="x", padx=12, pady=2)
        tk.Button(right, text="Save graph…", command=self.save_graph).pack(
            fill="x", padx=12, pady=2
        )
        tk.Button(right, text="Open graph…", command=self.open_graph).pack(
            fill="x", padx=12, pady=2
        )

        conv = tk.Button(
            right,
            text="Convert Graph\nto Matrix",
            bg="#d9e8d9",
            height=3,
            command=self.convert_matrix,
        )
        conv.pack(fill="x", padx=12, pady=(16, 8))
        Tooltip(
            conv,
            "Writes a .txt adjacency matrix and opens it. Every vertex must have a unique label.",
        )

        self.status = tk.Label(right, text="Tool: Mouse", bg="#ececec", wraplength=170, justify="left")
        self.status.pack(side="bottom", pady=10)

    def _paint_tools(self):
        for k, b in self.tool_btns.items():
            if k == self.tool:
                b.configure(bg=self._active, relief="sunken")
            else:
                b.configure(bg=self._idle, relief="raised")

    def set_tool(self, key):
        if self.tool == key:
            self.tool = "mouse"
        else:
            self.tool = key
            if key == "label":
                self._wipe_labels()
        self.pending = None
        self._paint_tools()
        title = next(t for k, t, _ in self.TOOLS if k == self.tool)
        extra = ""
        if self.tool == "edge" or self.tool == "arrow":
            extra = "  Click first vertex."
        self.status.config(text=f"Tool: {title}{extra}")
        self.redraw()

    # ----- model helpers -----
    def v_by_id(self, vid):
        for v in self.vertices:
            if v["id"] == vid:
                return v
        return None

    def snapshot(self):
        return {
            "vertices": deepcopy(self.vertices),
            "edges": deepcopy(self.edges),
            "next_vid": self.next_vid,
            "next_eid": self.next_eid,
            "labels_wiped": self.labels_wiped,
        }

    def restore(self, snap):
        self.vertices = deepcopy(snap["vertices"])
        self.edges = deepcopy(snap["edges"])
        self.next_vid = snap["next_vid"]
        self.next_eid = snap["next_eid"]
        self.labels_wiped = snap["labels_wiped"]
        self.pending = None
        self.redraw()

    def _snapshot(self):
        self.undo_stack.append(self.snapshot())
        if len(self.undo_stack) > 80:
            self.undo_stack.pop(0)
        self.redo_stack.clear()

    def commit(self):
        self._snapshot()

    def undo(self):
        if len(self.undo_stack) < 2:
            return
        self.redo_stack.append(self.undo_stack.pop())
        self.restore(self.undo_stack[-1])

    def redo(self):
        if not self.redo_stack:
            return
        snap = self.redo_stack.pop()
        self.undo_stack.append(snap)
        self.restore(snap)

    def _wipe_labels(self):
        changed = any(v["label"] is not None for v in self.vertices)
        for v in self.vertices:
            v["label"] = None
            v["kind"] = None
        self.labels_wiped = True
        if changed:
            self.commit()

    def default_label_for_new(self):
        if self.labels_wiped:
            return None
        used = {v["label"] for v in self.vertices if v["label"] is not None}
        n = 1
        while str(n) in used:
            n += 1
        return str(n)

    def edge_weight_display(self, e):
        if e.get("user_weight") not in (None, ""):
            return str(e["user_weight"])
        return f"{self.edge_length(e) / SCALE:.3g}"

    def edge_length(self, e):
        u, v = self.v_by_id(e["u"]), self.v_by_id(e["v"])
        if not u or not v:
            return 0.0
        if e["u"] == e["v"]:
            hx, hy = e["loop_hx"], e["loop_hy"]
            # two-leg path vertex → handle → vertex, as a simple loop length
            p = (u["x"], u["y"])
            h = (hx, hy)
            return 2.0 * dist(p, h) * math.pi / 2.0
        return dist((u["x"], u["y"]), (v["x"], v["y"]))

    # ----- hit tests -----
    def hit_vertex(self, x, y):
        best, bid = VERTEX_R + 1, None
        for v in self.vertices:
            d = dist((x, y), (v["x"], v["y"]))
            if d <= VERTEX_R + 4 and d < best:
                best, bid = d, v["id"]
        return bid

    def hit_handle(self, x, y):
        for e in self.edges:
            if e["u"] != e["v"]:
                continue
            if dist((x, y), (e["loop_hx"], e["loop_hy"])) <= HANDLE_R + 3:
                return e["id"]
        return None

    def hit_edge(self, x, y):
        best, bid = HIT_EDGE + 1, None
        for e in self.edges:
            d = self._edge_dist(e, x, y)
            if d < best:
                best, bid = d, e["id"]
        return bid

    def _edge_dist(self, e, x, y):
        u, v = self.v_by_id(e["u"]), self.v_by_id(e["v"])
        if not u or not v:
            return 1e9
        if e["u"] == e["v"]:
            # distance to polyline u-handle-u treated as two segments + near handle
            h = (e["loop_hx"], e["loop_hy"])
            p = (u["x"], u["y"])
            return min(self._seg_dist(p, h, x, y), dist((x, y), h))
        off = self._multi_offset(e)
        a = (u["x"] + off[0], u["y"] + off[1])
        b = (v["x"] + off[0], v["y"] + off[1])
        return self._seg_dist(a, b, x, y)

    @staticmethod
    def _seg_dist(a, b, x, y):
        ax, ay = a
        bx, by = b
        abx, aby = bx - ax, by - ay
        L2 = abx * abx + aby * aby
        if L2 < 1e-9:
            return dist(a, (x, y))
        t = max(0.0, min(1.0, ((x - ax) * abx + (y - ay) * aby) / L2))
        return dist((ax + t * abx, ay + t * aby), (x, y))

    def _pair_edges(self, u, v):
        """Edges whose endpoints are {u,v}, including direction variants, not loops unless u==v."""
        out = []
        for e in self.edges:
            if {e["u"], e["v"]} == {u, v}:
                out.append(e)
        return out

    def _multi_offset(self, e):
        if e["u"] == e["v"]:
            return (0, 0)
        family = self._pair_edges(e["u"], e["v"])
        if len(family) <= 1:
            return (0, 0)
        idx = family.index(e)
        n = len(family)
        u, v = self.v_by_id(e["u"]), self.v_by_id(e["v"])
        dx, dy = v["x"] - u["x"], v["y"] - u["y"]
        L = math.hypot(dx, dy) or 1.0
        px, py = -dy / L, dx / L
        # spread around the center line
        shift = (idx - (n - 1) / 2.0) * 12.0
        return (px * shift, py * shift)

    # ----- events -----
    def on_down(self, ev):
        x, y = ev.x, ev.y
        hid = self.hit_handle(x, y)
        vid = self.hit_vertex(x, y)
        eid = self.hit_edge(x, y)

        if self.tool == "mouse":
            if hid is not None:
                e = next(e for e in self.edges if e["id"] == hid)
                self.drag = ("h", hid, x - e["loop_hx"], y - e["loop_hy"])
                return
            if vid is not None:
                v = self.v_by_id(vid)
                self.drag = ("v", vid, x - v["x"], y - v["y"], v["x"], v["y"])
                return
            return

        if self.tool == "vertex":
            if vid is not None:
                return
            self.vertices.append(
                {
                    "id": self.next_vid,
                    "x": x,
                    "y": y,
                    "label": self.default_label_for_new(),
                    "kind": "integer" if not self.labels_wiped else None,
                }
            )
            self.next_vid += 1
            self.commit()
            self.redraw()
            return

        if self.tool in ("edge", "arrow"):
            if vid is None:
                self.pending = None
                self.status.config(text="Click a vertex.")
                self.redraw()
                return
            if self.pending is None:
                self.pending = vid
                self.status.config(text="Click the second vertex (same vertex = loop).")
                self.redraw()
                return
            self._add_edge(self.pending, vid, directed=(self.tool == "arrow"))
            self.pending = None
            self.commit()
            self.redraw()
            return

        if self.tool == "weight":
            if eid is None:
                self.status.config(text="Click an edge to set its weight.")
                return
            self._edit_weight(eid)
            return

        if self.tool == "label":
            if vid is None:
                return
            self._edit_label(vid)

    def on_drag(self, ev):
        if not self.drag:
            return
        kind = self.drag[0]
        ident = self.drag[1]
        if kind == "v":
            _, _, dx, dy, ox, oy = self.drag
            v = self.v_by_id(ident)
            nx, ny = ev.x - dx, ev.y - dy
            sx, sy = nx - v["x"], ny - v["y"]
            v["x"], v["y"] = nx, ny
            for e in self.edges:
                if e["u"] == ident and e["v"] == ident:
                    e["loop_hx"] += sx
                    e["loop_hy"] += sy
        elif kind == "h":
            _, _, dx, dy = self.drag
            e = next(e for e in self.edges if e["id"] == ident)
            e["loop_hx"], e["loop_hy"] = ev.x - dx, ev.y - dy
        self.redraw()

    def on_up(self, _):
        if self.drag:
            self.drag = None
            self.commit()

    def _add_edge(self, u, v, directed):
        ux, uy = self.v_by_id(u)["x"], self.v_by_id(u)["y"]
        hx, hy = ux, uy - 48
        if u == v:
            # stagger extra loops
            loops = [e for e in self.edges if e["u"] == u and e["v"] == v]
            hx += 18 * len(loops)
            hy -= 10 * len(loops)
        self.edges.append(
            {
                "id": self.next_eid,
                "u": u,
                "v": v,
                "directed": directed,
                "user_weight": None,
                "loop_hx": hx,
                "loop_hy": hy,
            }
        )
        self.next_eid += 1

    def _edit_weight(self, eid):
        e = next(e for e in self.edges if e["id"] == eid)
        current = e["user_weight"] if e["user_weight"] is not None else self.edge_weight_display(e)
        val = simpledialog.askstring(
            "Edge weight",
            "Name, variable, integer, or non-integer number:",
            initialvalue=str(current),
            parent=self,
        )
        if val is None:
            return
        val = val.strip()
        e["user_weight"] = val if val else None
        self.commit()
        self.redraw()

    def _edit_label(self, vid):
        v = self.v_by_id(vid)
        dlg = LabelDialog(self, "Vertex label", v["label"] or "", v["kind"] or "name")
        if dlg.result_value is None:
            return
        if dlg.result_value == "":
            messagebox.showinfo("Label required", "Each vertex needs a label before you convert.")
            return
        for other in self.vertices:
            if other["id"] != vid and other["label"] == dlg.result_value:
                messagebox.showerror("Duplicate label", f'"{dlg.result_value}" is already used.')
                return
        v["label"] = dlg.result_value
        v["kind"] = dlg.result_kind
        self.commit()
        self.redraw()

    # ----- draw -----
    def redraw(self):
        c = self.canvas
        c.delete("all")
        for e in self.edges:
            self._draw_edge(e)
        for v in self.vertices:
            self._draw_vertex(v)
        if self.pending is not None:
            p = self.v_by_id(self.pending)
            if p:
                c.create_oval(
                    p["x"] - VERTEX_R - 4,
                    p["y"] - VERTEX_R - 4,
                    p["x"] + VERTEX_R + 4,
                    p["y"] + VERTEX_R + 4,
                    outline="#c45c26",
                    width=2,
                )

    def _draw_vertex(self, v):
        x, y = v["x"], v["y"]
        self.canvas.create_oval(
            x - VERTEX_R,
            y - VERTEX_R,
            x + VERTEX_R,
            y + VERTEX_R,
            fill="#dbe7f3",
            outline="#1f3b57",
            width=2,
        )
        if v["label"]:
            self.canvas.create_text(x, y, text=str(v["label"]), font=("Helvetica", 11, "bold"))
        else:
            self.canvas.create_text(x, y + VERTEX_R + 10, text="unlabeled", fill="#888", font=("Helvetica", 9))

    def _draw_edge(self, e):
        u, v = self.v_by_id(e["u"]), self.v_by_id(e["v"])
        if not u or not v:
            return
        col = "#333"
        wtxt = self.edge_weight_display(e)
        if e["u"] == e["v"]:
            hx, hy = e["loop_hx"], e["loop_hy"]
            self.canvas.create_line(
                u["x"],
                u["y"],
                hx,
                hy,
                u["x"],
                u["y"],
                smooth=True,
                splinesteps=16,
                width=2,
                fill=col,
                arrow=tk.LAST if e["directed"] else tk.NONE,
            )
            self.canvas.create_rectangle(
                hx - HANDLE_R,
                hy - HANDLE_R,
                hx + HANDLE_R,
                hy + HANDLE_R,
                fill="#f3d27a",
                outline="#7a5b12",
            )
            self.canvas.create_text(hx + 12, hy - 12, text=wtxt, fill="#444", font=("Helvetica", 9))
            return
        off = self._multi_offset(e)
        x1, y1 = u["x"] + off[0], u["y"] + off[1]
        x2, y2 = v["x"] + off[0], v["y"] + off[1]
        self.canvas.create_line(
            x1,
            y1,
            x2,
            y2,
            width=2,
            fill=col,
            arrow=tk.LAST if e["directed"] else tk.NONE,
            arrowshape=(12, 15, 5),
        )
        mx, my = (x1 + x2) / 2, (y1 + y2) / 2
        self.canvas.create_text(mx, my - 10, text=wtxt, fill="#444", font=("Helvetica", 9))

    # ----- matrix / files -----
    def convert_matrix(self):
        if not self.vertices:
            messagebox.showinfo("Empty", "Place at least one vertex.")
            return
        missing = [v for v in self.vertices if not v["label"]]
        if missing:
            messagebox.showerror(
                "Unlabeled vertices",
                "Every vertex needs a unique label before converting.\n"
                "Use the Label vertices tool.",
            )
            return
        labels = [v["label"] for v in self.vertices]
        if len(labels) != len(set(labels)):
            messagebox.showerror("Duplicate labels", "Vertex labels must be unique.")
            return

        order = list(self.vertices)  # creation order; headers are current labels
        names = [v["label"] for v in order]
        index = {v["id"]: i for i, v in enumerate(order)}
        n = len(order)
        cells = [[[] for _ in range(n)] for _ in range(n)]

        for e in self.edges:
            w = self.edge_weight_display(e)
            i, j = index[e["u"]], index[e["v"]]
            cells[i][j].append(w)
            if not e["directed"] and i != j:
                cells[j][i].append(w)

        grid = [[format_sum(cells[i][j]) for j in range(n)] for i in range(n)]

        lines = []
        lines.append("# Adjacency matrix")
        lines.append("# Row/column order: " + ", ".join(names))
        lines.append("# Undirected edges appear in both A[i,j] and A[j,i].")
        lines.append("# Directed edges appear only from tail to head.")
        lines.append("# Multi-edges: weights in a cell are summed.")
        lines.append("# Unweighted edges use canvas length / 40.")
        lines.append("")
        width = max(6, max(len(x) for row in grid for x in row) + 1)
        header = " " * (max(len(s) for s in names) + 3) + " ".join(f"{s:>{width}}" for s in names)
        lines.append(header)
        for name, row in zip(names, grid):
            body = " ".join(f"{x:>{width}}" for x in row)
            lines.append(f"{name:>{max(len(s) for s in names)}}  [{body} ]")
        lines.append("")
        lines.append("Stacked form:")
        for row in grid:
            lines.append("[ " + "  ".join(row) + " ]")

        text = "\n".join(lines) + "\n"
        path = filedialog.asksaveasfilename(
            title="Save adjacency matrix",
            defaultextension=".txt",
            filetypes=[("Text", "*.txt"), ("All files", "*.*")],
            initialfile="adjacency_matrix.txt",
        )
        if not path:
            return
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)
        self._open_file(path)

    def save_graph(self):
        path = filedialog.asksaveasfilename(
            title="Save graph",
            defaultextension=".json",
            filetypes=[("Graph JSON", "*.json"), ("All files", "*.*")],
            initialfile="graph.json",
        )
        if not path:
            return
        data = self.snapshot()
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)

    def open_graph(self):
        path = filedialog.askopenfilename(
            title="Open graph",
            filetypes=[("Graph JSON", "*.json"), ("All files", "*.*")],
        )
        if not path:
            return
        with open(path, encoding="utf-8") as f:
            snap = json.load(f)
        self.restore(snap)
        self.commit()

    @staticmethod
    def _open_file(path):
        path = os.path.abspath(path)
        try:
            if sys.platform == "darwin":
                subprocess.Popen(["open", path])
            elif sys.platform.startswith("win"):
                os.startfile(path)  # type: ignore[attr-defined]
            else:
                subprocess.Popen(["xdg-open", path])
        except Exception as exc:
            messagebox.showinfo("Saved", f"Saved to:\n{path}\n\nCould not auto-open ({exc}).")


if __name__ == "__main__":
    GraphEditor().mainloop()
