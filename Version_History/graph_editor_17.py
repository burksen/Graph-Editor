#!/usr/bin/env python3
"""
Local graph sketch editor.
Run:  python3 graph_editor.py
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


SCALE = 40.0
VERTEX_R = 14
HANDLE_R = 7
HIT_EDGE = 8
GRID = 50.0  # world units between intersections; one cartesian unit
PAN_SLOP = 4


def dist(a, b):
    return math.hypot(a[0] - b[0], a[1] - b[1])


def parse_num(s):
    try:
        return float(s)
    except (TypeError, ValueError):
        return None


def format_sum(parts):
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
        tk.Button(bar, text="← Back", fg="black", bg="white", command=self.back).pack(side="left", padx=4, pady=4)
        tk.Button(bar, text="Forward →", fg="black", bg="white", command=self.forward).pack(side="left", padx=4)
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
                tk.Button(self.body, text=k, fg="black", bg="white",
                          command=lambda x=k: self.go(("kind", x))).pack(fill="x", pady=2)
            return
        if page[0] == "kind":
            self.kind = page[1]
            tk.Label(self.body, text=self.kind, fg="black", bg="white",
                     font=("Helvetica", 12, "bold")).pack(anchor="w")
            for lab, code in (("Longest", "long"), ("Shortest", "short"), ("How many?", "count")):
                tk.Button(self.body, text=f"{lab} {self.kind}", fg="black", bg="white",
                          command=lambda c=code: self.go(("act", self.kind, c))).pack(fill="x", pady=2)
            return
        if page[0] == "act":
            _, kind, code = page
            self.show_action(kind, code)

    def show_action(self, kind, code):
        app = self.app
        info, objs = app._walk_inventory(kind)
        tk.Label(self.body, text=info, fg="black", bg="white", justify="left", wraplength=360).pack(anchor="w")
        if code == "count":
            tk.Label(self.body, text=f"Listed so far: {min(self.shown, len(objs))} of this sample.",
                     fg="black", bg="white").pack(anchor="w")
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
                col = app._parse_color(cbox.get(), "#1f77b4")
                app._paint_vertex_seq(objs[i], col)

            tk.Button(self.body, text="Highlight this one", fg="black", bg="white", command=paint).pack(pady=4)

            def more():
                self.shown = min(len(objs), self.shown + 10 if self.shown else 10)
                self.render()

            tk.Button(self.body, text="List trails / show 10 more", fg="black", bg="white", command=more).pack()
            if self.shown:
                box = tk.Text(self.body, width=48, height=10, fg="black", bg="white")
                box.pack(pady=4)
                for i, seq in enumerate(objs[: self.shown], 1):
                    labs = "-".join(app._vlabel(app.v_by_id(v)) for v in seq)
                    box.insert("end", f"{i}. {labs}\n")
                box.configure(state="disabled")


class GraphEditor(tk.Tk):
    TOOLS = [
        (
            "mouse",
            "Mouse",
            "Click a vertex or edge to select it (green). Shift-drag empty space to highlight a group. Drag empty space to pan. Scroll zooms. Delete removes the selection.",
        ),
        (
            "vertex",
            "Add vertex",
            "Click the board to place a vertex. With the plane on, vertices snap to intersections.",
        ),
        (
            "edge",
            "Add edge",
            "Undirected edge. Click one vertex, then another. Same vertex twice = loop.",
        ),
        (
            "arrow",
            "Add arrow",
            "Directed edge. First click = tail, second = head. Same vertex twice = directed loop.",
        ),
        (
            "weight",
            "Weight edge",
            "Click one edge and type a weight. Replaces the length-based weight for that edge.",
        ),
        (
            "weight_all",
            "Weight all edges as…",
            "Opens a popup and applies that weight to every existing edge. Weights stay fixed after that.",
        ),
        (
            "grid",
            "Cartesian plane",
            "Toggle the coordinate grid on or off, then returns to the Mouse tool. Drag a vertex and it follows the cursor.",
        ),
        (
            "label",
            "Label vertices",
            "Clears automatic numbers. Click a vertex to assign a unique label.",
        ),
        (
            "import_common",
            "Import Common Graphs",
            "Insert a named graph: K_n, K_m,n, C_k, P_n, Q_k, Petersen, or a graphic sequence.",
        ),
        (
            "textbox",
            "Text box",
            "Choose a text size, then click the board and type the note. Black Helvetica, same family as the other labels.",
        ),
        (
            "drawing",
            "Drawing",
            "Auto-highlight vertices/edges or free-draw. Color, transparency, and thickness are set in the popup.",
        ),
        (
            "linegraph",
            "Line Graph",
            "Build L(G) from the highlighted graph (edges become vertices). If nothing is selected, highlight a graph and press Enter.",
        ),
        (
            "arrange",
            "Arrange",
            "Reposition a highlighted tree: highest or lowest degree on top, rooted or unrooted.",
        ),
        (
            "physics",
            "Simulated physics",
            "Gravity on the highlighted graph. Drag a red vertex; other vertices swing. Edge lengths stay fixed.",
        ),
    ]

    def __init__(self):
        super().__init__()
        self.title("Graph Editor")
        self.geometry("1140x740")
        self.minsize(820, 540)

        self.vertices = []
        self.edges = []
        self.next_vid = 1
        self.next_eid = 1
        self.next_tid = 1
        self.texts = []  # id, x, y, text, size
        self.text_size = 12
        self.selected_t = set()
        self.tool = "mouse"
        self.grid_on = False
        self.pending = None
        self.drag = None
        self.labels_wiped = False
        self.undo_stack = []
        self.redo_stack = []
        self.zoom = 1.0
        self.pan_x = 420.0
        self.pan_y = 330.0
        self._view_ready = False
        self.selected_v = set()
        self.selected_e = set()
        self.marquee = None
        self.yellow_v = set()
        self.paint_verts = []  # list of (vid, color)
        self.paint_edges = []  # list of (eid, color)
        self._euler_paths = []
        self._cycles_by_len = {}
        self.clipboard = None
        self.linegraph_armed = False
        self.metric_hud_text = ""
        self.ecc_on = False
        self.ecc_map = {}
        self.overlay_pick = False
        self.walk_lists = {}
        self.physics_on = False
        self.physics_g = 6.0
        self.physics_vel = {}
        self.physics_rest = []
        self.physics_scope = set()
        self.physics_pinned = set()
        self.physics_job = None
        self.overlay_sel = set()
        self.prufer_labels = []
        self.drawings = []
        self.next_did = 1
        self.selected_d = set()
        self.draw_kind = "auto"
        self.draw_color = "#e6c200"
        self.draw_alpha = 0.3
        self.draw_width = 3.0
        self._stroke = None

        self._build()
        self._bind_keys()
        self._snapshot()
        self.redraw()

    def _build(self):
        left = tk.Frame(self)
        left.pack(side="left", fill="both", expand=True)
        right = tk.Frame(self, width=210, bg="#ececec")
        right.pack(side="right", fill="y")
        right.pack_propagate(False)

        self.canvas = tk.Canvas(left, bg="white", highlightthickness=1, highlightbackground="#888")
        self.canvas.pack(fill="both", expand=True, padx=8, pady=8)
        self.canvas.bind("<Button-1>", self.on_down)
        self.canvas.bind("<B1-Motion>", self.on_drag)
        self.canvas.bind("<ButtonRelease-1>", self.on_up)
        self.canvas.bind("<MouseWheel>", self.on_wheel)
        self.canvas.bind("<Button-4>", self.on_wheel)
        self.canvas.bind("<Button-5>", self.on_wheel)
        self.canvas.bind("<Configure>", self.on_configure)
        self.edit_ov_btn = tk.Button(
            left, text="Edit Overlays", fg="black", bg="white", command=self._edit_overlays
        )
        self.edit_ov_btn.place(relx=1.0, rely=0.0, x=-16, y=12, anchor="ne")
        self.hud = tk.Label(
            left,
            text="",
            fg="black",
            bg="white",
            justify="left",
            anchor="ne",
            font=("Helvetica", 10),
        )
        self.hud.place(relx=1.0, rely=0.0, x=-16, y=42, anchor="ne")
        self.hud.bind("<Button-1>", lambda e: "break")
        self.canvas.bind("<Button-2>", self.on_pan_down)
        self.canvas.bind("<B2-Motion>", self.on_pan_drag)
        self.canvas.bind("<Button-3>", self.on_pan_down)
        self.canvas.bind("<B3-Motion>", self.on_pan_drag)

        tk.Label(
            right, text="Tools", bg="#ececec", fg="black", font=("Helvetica", 12, "bold")
        ).pack(pady=(10, 4))

        self.tool_btns = {}
        self._idle, self._active = "#ffffff", "#b5b5b5"
        for key, title, tip in self.TOOLS:
            b = tk.Button(
                right,
                text=title,
                width=18,
                height=2,
                relief="raised",
                bg=self._idle,
                fg="black",
                activebackground=self._active,
                activeforeground="black",
                wraplength=150,
                highlightthickness=0,
                command=lambda k=key: self.set_tool(k),
            )
            b.pack(padx=10, pady=3)
            Tooltip(b, tip)
            self.tool_btns[key] = b
        self._paint_tools()

        tk.Frame(right, height=2, bg="#bbb").pack(fill="x", padx=10, pady=8)
        tk.Button(right, text="Undo  ⌘Z", command=self.undo).pack(fill="x", padx=12, pady=2)
        tk.Button(right, text="Redo  ⌘Y", command=self.redo).pack(fill="x", padx=12, pady=2)
        tk.Button(right, text="Save graph…", command=self.save_graph).pack(fill="x", padx=12, pady=2)
        tk.Button(right, text="Open graph…", command=self.open_graph).pack(fill="x", padx=12, pady=2)

        conv = tk.Button(
            right,
            text="Convert Graph",
            bg="#d9e8d9",
            height=3,
            command=self.convert_graph_dialog,
        )
        conv.configure(fg="black", activeforeground="black")
        conv.pack(fill="x", padx=12, pady=(12, 6))
        Tooltip(conv, "Adjacency matrix or Prüfer sequence.")

        an = tk.Button(
            right,
            text="Analyze",
            bg="#ffffff",
            fg="black",
            activeforeground="black",
            height=2,
            command=self.analyze_dialog,
        )
        an.pack(fill="x", padx=12, pady=(0, 6))
        Tooltip(an, "Counts, cut-vertices, bipartite test, cycles, Eulerian paths.")

        vis = tk.Button(
            right,
            text="Visualize matrix",
            bg="#ffffff",
            fg="black",
            activeforeground="black",
            height=2,
            command=self.visualize_matrix_dialog,
        )
        vis.pack(fill="x", padx=12, pady=(0, 8))
        Tooltip(vis, "Paste a stacked matrix and open a rotatable 3D view.")

        self.status = tk.Label(
            right,
            text="Tool: Mouse",
            bg="#ececec",
            fg="black",
            wraplength=180,
            justify="left",
        )
        self.status.pack(side="bottom", pady=8)

    def _bind_keys(self):
        for seq in ("<Command-z>", "<Control-z>"):
            self.bind_all(seq, lambda e: self.undo())
        for seq in ("<Command-y>", "<Control-y>", "<Command-Shift-Z>", "<Control-Shift-Z>"):
            self.bind_all(seq, lambda e: self.redo())
        for seq in ("<Delete>", "<BackSpace>"):
            self.bind_all(seq, self._on_delete_key)
        for seq in ("<Command-c>", "<Control-c>"):
            self.bind_all(seq, self._copy_selection)
        for seq in ("<Command-v>", "<Control-v>"):
            self.bind_all(seq, self._paste_selection)
        self.bind_all("<Return>", self._on_return)
        self.bind_all("<KP_Enter>", self._on_return)

    def _paint_tools(self):
        for k, b in self.tool_btns.items():
            on = k == self.tool or (k == "grid" and self.grid_on) or (k == "physics" and self.physics_on)
            if on:
                b.configure(bg=self._active, fg="black", relief="sunken", bd=3)
            else:
                b.configure(bg=self._idle, fg="black", relief="raised", bd=2)

    def set_tool(self, key):
        if key == "grid":
            if self.grid_on:
                self.grid_on = False
            else:
                self._enable_grid()
            self.tool = "mouse"
            self.pending = None
            self._paint_tools()
            self._status()
            self.redraw()
            return

        if key == "weight_all":
            self.tool = "weight_all"
            self._paint_tools()
            self._weight_all_popup()
            self._status()
            return

        if key == "import_common":
            self.tool = "import_common"
            self._paint_tools()
            self._import_common_dialog()
            self._status()
            return

        if key == "textbox":
            self.tool = "textbox"
            self._paint_tools()
            self._ask_text_size()
            self._status()
            return

        if key == "drawing":
            self.tool = "drawing"
            self._paint_tools()
            self._drawing_dialog()
            self._status()
            return

        if key == "linegraph":
            self.tool = "linegraph"
            self._paint_tools()
            self._linegraph_tool()
            self._status()
            return

        if key == "arrange":
            self.tool = "arrange"
            self._paint_tools()
            self._arrange_dialog()
            self._status()
            return

        if key == "physics":
            if self.physics_on and self.tool == "physics":
                self._stop_physics()
                self.tool = "mouse"
            else:
                self.tool = "physics"
                self._physics_dialog()
            self._paint_tools()
            self._status()
            return

        if key != "physics" and self.physics_on:
            self._stop_physics()

        if self.tool == key and key != "mouse":
            self.tool = "mouse"
        else:
            self.tool = key
            if key == "label":
                self._wipe_labels()
        self.pending = None
        self._paint_tools()
        self._status()
        self.redraw()

    def _status(self):
        title = next(t for k, t, _ in self.TOOLS if k == self.tool)
        extra = "  |  plane ON" if self.grid_on else ""
        if self.tool in ("edge", "arrow"):
            extra += "  Click first vertex."
        self.status.config(text=f"Tool: {title}{extra}")

    # ----- view -----
    def on_configure(self, ev):
        if not self._view_ready and ev.width > 50:
            self.pan_x = ev.width / 2
            self.pan_y = ev.height / 2
            self._view_ready = True
            self.redraw()

    def to_screen(self, wx, wy):
        return self.pan_x + wx * self.zoom, self.pan_y - wy * self.zoom

    def to_world(self, sx, sy):
        return (sx - self.pan_x) / self.zoom, (self.pan_y - sy) / self.zoom

    def snap_world(self, wx, wy):
        return (round(wx / GRID) * GRID, round(wy / GRID) * GRID)

    def _guide_point(self, wx, wy):
        """Stick to a nearby grid line so the vertex can slide along an axis."""
        if not self.grid_on:
            return wx, wy
        thresh = GRID * 0.22
        gx = round(wx / GRID) * GRID
        gy = round(wy / GRID) * GRID
        if abs(wx - gx) <= thresh:
            wx = gx
        if abs(wy - gy) <= thresh:
            wy = gy
        return wx, wy

    def _snap_selected_vertices(self):
        if not self.grid_on:
            return
        movers = set(self.selected_v)
        for vid in movers:
            v = self.v_by_id(vid)
            if not v:
                continue
            nx, ny = self.snap_world(v["x"], v["y"])
            dx, dy = nx - v["x"], ny - v["y"]
            v["x"], v["y"] = nx, ny
            for e in self.edges:
                if e["u"] == vid and e["v"] == vid:
                    e["loop_hx"] += dx
                    e["loop_hy"] += dy
                    e["loop_hx"], e["loop_hy"] = self.snap_world(e["loop_hx"], e["loop_hy"])

    def on_wheel(self, ev):
        if getattr(ev, "num", None) == 5 or getattr(ev, "delta", 0) < 0:
            factor = 1 / 1.12
        else:
            factor = 1.12
        new_zoom = max(0.25, min(4.0, self.zoom * factor))
        wx, wy = self.to_world(ev.x, ev.y)
        self.zoom = new_zoom
        self.pan_x = ev.x - wx * self.zoom
        self.pan_y = ev.y + wy * self.zoom
        self.redraw()

    # ----- model -----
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
            "next_tid": self.next_tid,
            "texts": deepcopy(self.texts),
            "drawings": deepcopy(self.drawings),
            "next_did": self.next_did,
            "labels_wiped": self.labels_wiped,
            "grid_on": self.grid_on,
            "zoom": self.zoom,
            "pan_x": self.pan_x,
            "pan_y": self.pan_y,
        }

    def restore(self, snap):
        self.vertices = deepcopy(snap["vertices"])
        self.edges = deepcopy(snap["edges"])
        self.next_vid = snap["next_vid"]
        self.next_eid = snap["next_eid"]
        self.next_tid = snap.get("next_tid", 1)
        self.texts = deepcopy(snap.get("texts", []))
        self.drawings = deepcopy(snap.get("drawings", []))
        self.next_did = snap.get("next_did", 1)
        self.labels_wiped = snap["labels_wiped"]
        self.grid_on = snap.get("grid_on", False)
        self.zoom = snap.get("zoom", 1.0)
        self.pan_x = snap.get("pan_x", self.pan_x)
        self.pan_y = snap.get("pan_y", self.pan_y)
        self.pending = None
        self._paint_tools()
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
            p = (u["x"], u["y"])
            h = (e["loop_hx"], e["loop_hy"])
            return 2.0 * dist(p, h) * math.pi / 2.0
        return dist((u["x"], u["y"]), (v["x"], v["y"]))

    def _freeze_weights(self):
        for e in self.edges:
            if e.get("user_weight") in (None, ""):
                e["user_weight"] = self.edge_weight_display(e)

    def _enable_grid(self):
        self._freeze_weights()
        self.grid_on = True
        for v in self.vertices:
            v["x"], v["y"] = self.snap_world(v["x"], v["y"])
        for e in self.edges:
            if e["u"] == e["v"]:
                e["loop_hx"], e["loop_hy"] = self.snap_world(e["loop_hx"], e["loop_hy"])
        self.commit()

    def _weight_all_popup(self):
        verts, edges = self._active_subgraph()
        if not edges:
            messagebox.showinfo("No edges", "No edges in the current scope (highlight or whole graph).")
            return
        val = simpledialog.askstring(
            "Weight all edges",
            self._scope_note() + "\nSet every edge in this scope to this weight:",
            parent=self,
        )
        if val is None:
            return
        val = val.strip()
        if not val:
            return
        for e in edges:
            e["user_weight"] = val
        self.commit()
        self.redraw()

    def _import_common_dialog(self):
        win = tk.Toplevel(self)
        win.title("Import Common Graphs")
        win.configure(bg="white")
        win.transient(self)
        tk.Label(win, text="Import Common Graphs", fg="black", bg="white", font=("Helvetica", 12, "bold")).pack(
            padx=12, pady=(12, 6)
        )
        specs = [
            ("K_mn", "Complete bipartite K_m,n"),
            ("Petersen", "Petersen graph"),
            ("Q_k", "Hypercube Q_k"),
            ("C_k", "Cycle C_k"),
            ("K_n", "Complete graph K_n"),
            ("P_n", "Path P_n"),
            ("kreg", "k-regular graph"),
            ("tree", "Tree"),
            ("seq", "Graphic sequence"),
        ]
        for key, lab in specs:
            tk.Button(
                win,
                text=lab,
                fg="black",
                bg="white",
                width=28,
                command=lambda k=key, w=win: self._import_choice(k, w),
            ).pack(padx=12, pady=3)
        tk.Button(win, text="Cancel", fg="black", bg="white", command=win.destroy).pack(pady=10)

    def _import_choice(self, key, parent):
        parent.destroy()
        if key == "Petersen":
            self._insert_named_graph(*self._petersen())
            return
        if key == "K_mn":
            vals = self._ask_ints([("m", 3), ("n", 3)], "Complete bipartite K_m,n")
            if vals:
                self._insert_named_graph(*self._k_mn(vals["m"], vals["n"]))
            return
        if key == "Q_k":
            vals = self._ask_ints([("k", 3)], "Hypercube Q_k")
            if vals:
                k = vals["k"]
                if k < 1 or k > 6:
                    messagebox.showerror("Q_k", "Use k from 1 to 6.")
                    return
                self._insert_named_graph(*self._hypercube(k))
            return
        if key == "C_k":
            vals = self._ask_ints([("k", 5)], "Cycle C_k")
            if vals:
                if vals["k"] < 3:
                    messagebox.showerror("C_k", "k must be at least 3.")
                    return
                self._insert_named_graph(*self._cycle(vals["k"]))
            return
        if key == "K_n":
            vals = self._ask_ints([("n", 4)], "Complete graph K_n")
            if vals:
                if vals["n"] < 1:
                    return
                self._insert_named_graph(*self._complete(vals["n"]))
            return
        if key == "P_n":
            vals = self._ask_ints([("n", 4)], "Path P_n")
            if vals:
                if vals["n"] < 1:
                    return
                self._insert_named_graph(*self._path(vals["n"]))
            return
        if key == "kreg":
            vals = self._ask_ints([("n", 6), ("k", 3)], "k-regular graph")
            if not vals:
                return
            built = self._k_regular(vals["n"], vals["k"])
            if built is None:
                messagebox.showerror(
                    "k-regular graph",
                    "That k-regular graph is not possible.\n"
                    "Need 0 ≤ k < n and n·k even.",
                )
                return
            self._insert_named_graph(*built)
            return
        if key == "tree":
            self._import_tree_dialog()
            return
        if key == "seq":
            raw = simpledialog.askstring(
                "Graphic sequence",
                "Enter a degree sequence, e.g. 3 3 2 2 2",
                parent=self,
            )
            if raw is None:
                return
            try:
                seq = [int(x) for x in raw.replace(",", " ").split()]
            except ValueError:
                messagebox.showerror("Invalid Graphic Sequence", "Invalid Graphic Sequence")
                return
            built = self._from_graphic_sequence(seq)
            if built is None:
                messagebox.showerror("Invalid Graphic Sequence", "Invalid Graphic Sequence")
                return
            self._insert_named_graph(*built)

    def _ask_ints(self, fields, title):
        win = tk.Toplevel(self)
        win.title(title)
        win.configure(bg="white")
        win.transient(self)
        win.grab_set()
        entries = {}
        for name, default in fields:
            row = tk.Frame(win, bg="white")
            row.pack(padx=12, pady=6, anchor="w")
            tk.Label(row, text=f"{name} =", fg="black", bg="white").pack(side="left")
            e = tk.Entry(row, fg="black", bg="white", width=8)
            e.insert(0, str(default))
            e.pack(side="left", padx=6)
            entries[name] = e
        out = {}

        def ok():
            try:
                for name, e in entries.items():
                    out[name] = int(e.get().strip())
            except ValueError:
                messagebox.showerror("Input", "Enter whole numbers.", parent=win)
                return
            win.destroy()

        def cancel():
            out.clear()
            win.destroy()

        bar = tk.Frame(win, bg="white")
        bar.pack(pady=8)
        tk.Button(bar, text="OK", fg="black", bg="white", command=ok).pack(side="left", padx=6)
        tk.Button(bar, text="Cancel", fg="black", bg="white", command=cancel).pack(side="left")
        win.wait_window()
        return out or None

    def _insert_named_graph(self, positions, edge_pairs):
        self._freeze_weights()
        base = 0
        if self.vertices:
            base = max(v["x"] for v in self.vertices) + 3 * GRID
        ids = []
        for i, (x, y) in enumerate(positions):
            self.vertices.append(
                {
                    "id": self.next_vid,
                    "x": base + x,
                    "y": y,
                    "label": self.default_label_for_new(),
                    "kind": "integer" if not self.labels_wiped else None,
                }
            )
            ids.append(self.next_vid)
            self.next_vid += 1
        for a, b in edge_pairs:
            self._add_edge(ids[a], ids[b], directed=False)
        self.commit()
        self.redraw()

    def _cycle(self, k):
        pos = []
        r = max(2.0, k * 0.35) * GRID
        for i in range(k):
            ang = 2 * math.pi * i / k + math.pi / 2
            pos.append((r * math.cos(ang), r * math.sin(ang)))
        edges = [(i, (i + 1) % k) for i in range(k)]
        return pos, edges

    def _path(self, n):
        pos = [((i - (n - 1) / 2) * GRID, 0.0) for i in range(n)]
        edges = [(i, i + 1) for i in range(n - 1)]
        return pos, edges

    def _complete(self, n):
        pos, _ = self._cycle(max(n, 3)) if n >= 3 else ([(0, 0)] if n == 1 else [(-GRID, 0), (GRID, 0)])
        if n == 2:
            pos = [(-GRID, 0), (GRID, 0)]
        if n == 1:
            pos = [(0, 0)]
        edges = [(i, j) for i in range(n) for j in range(i + 1, n)]
        return pos[:n], edges

    def _k_regular(self, n, k):
        """Circulant k-regular graph on n vertices, or None if impossible."""
        if n < 1 or k < 0 or k >= n or (n * k) % 2 == 1:
            return None
        if n == 1:
            return ([(0.0, 0.0)], [])
        pos, _ = self._cycle(n) if n >= 3 else ([(-GRID, 0.0), (GRID, 0.0)], [])
        if n == 2:
            pos = [(-GRID, 0.0), (GRID, 0.0)]
        edges = []
        seen = set()
        half = k // 2
        for i in range(n):
            for d in range(1, half + 1):
                j = (i + d) % n
                a, b = min(i, j), max(i, j)
                if (a, b) not in seen:
                    seen.add((a, b))
                    edges.append((a, b))
            if k % 2 == 1:
                j = (i + n // 2) % n
                a, b = min(i, j), max(i, j)
                if a != b and (a, b) not in seen:
                    seen.add((a, b))
                    edges.append((a, b))
        return pos[:n], edges

    def _k_mn(self, m, n):
        pos = []
        for i in range(m):
            pos.append((-2 * GRID, (i - (m - 1) / 2) * GRID))
        for j in range(n):
            pos.append((2 * GRID, (j - (n - 1) / 2) * GRID))
        edges = [(i, m + j) for i in range(m) for j in range(n)]
        return pos, edges

    def _hypercube(self, k):
        """Q_k: two copies of Q_{k-1} with matching vertices joined.
        Drawing uses a standard isometric projection so Q_3 is a cube and
        Q_4 is a tesseract (two cubes with corresponding corners joined).
        """
        n = 1 << k
        g = GRID * 1.35
        # axis i of the cube in the plane
        axes = [
            (g, 0.0),
            (0.0, g),
            (0.55 * g, 0.55 * g),
            (2.15 * g, 0.18 * g),
            (0.25 * g, 2.15 * g),
            (2.4 * g, 2.05 * g),
        ]
        pos = []
        for i in range(n):
            x = y = 0.0
            for b in range(k):
                if (i >> b) & 1:
                    ax, ay = axes[b] if b < len(axes) else ((b + 1) * g, 0.35 * b * g)
                    x += ax
                    y += ay
            pos.append((x, y))
        edges = []
        for i in range(n):
            for b in range(k):
                j = i ^ (1 << b)
                if i < j:
                    edges.append((i, j))
        return pos, edges

    def _petersen(self):
        pos = []
        r1, r2 = 3.2 * GRID, 1.5 * GRID
        for i in range(5):
            ang = 2 * math.pi * i / 5 + math.pi / 2
            pos.append((r1 * math.cos(ang), r1 * math.sin(ang)))
        for i in range(5):
            ang = 2 * math.pi * i / 5 + math.pi / 2
            pos.append((r2 * math.cos(ang), r2 * math.sin(ang)))
        edges = []
        for i in range(5):
            edges.append((i, (i + 1) % 5))
            edges.append((i, i + 5))
            edges.append((i + 5, ((i + 2) % 5) + 5))
        return pos, edges

    def _from_graphic_sequence(self, seq):
        seq = list(seq)
        n = len(seq)
        if any(d < 0 or d >= n for d in seq):
            return None
        if sum(seq) % 2 == 1:
            return None
        work = sorted(((seq[i], i) for i in range(n)), reverse=True)
        edges = []
        deg = seq[:]
        # Havel–Hakimi check + construct
        stubs = [[i] * seq[i] for i in range(n)]
        # Use simple HH construction
        remaining = [(seq[i], i) for i in range(n)]
        adj = {i: set() for i in range(n)}
        while True:
            remaining = [(d, i) for d, i in remaining if d > 0]
            remaining.sort(reverse=True)
            if not remaining:
                break
            d, i = remaining[0]
            if d > len(remaining) - 1:
                return None
            for j in range(1, d + 1):
                dj, v = remaining[j]
                if dj <= 0:
                    return None
                if v in adj[i]:
                    return None
                adj[i].add(v)
                adj[v].add(i)
                edges.append((i, v))
                remaining[j] = (dj - 1, v)
            remaining[0] = (0, i)
        pos, _ = self._cycle(max(n, 3))
        if n == 1:
            pos = [(0, 0)]
        elif n == 2:
            pos = [(-GRID, 0), (GRID, 0)]
        else:
            pos = pos[:n]
        return pos, edges

    # ----- hit tests (screen space) -----
    def hit_vertex(self, sx, sy):
        best, bid = VERTEX_R + 1, None
        for v in self.vertices:
            x, y = self.to_screen(v["x"], v["y"])
            d = dist((sx, sy), (x, y))
            if d <= VERTEX_R + 4 and d < best:
                best, bid = d, v["id"]
        return bid

    def hit_handle(self, sx, sy):
        for e in self.edges:
            if e["u"] != e["v"]:
                continue
            x, y = self.to_screen(e["loop_hx"], e["loop_hy"])
            if dist((sx, sy), (x, y)) <= HANDLE_R + 3:
                return e["id"]
        return None

    def hit_edge(self, sx, sy):
        best, bid = HIT_EDGE + 1, None
        for e in self.edges:
            d = self._edge_dist_screen(e, sx, sy)
            if d < best:
                best, bid = d, e["id"]
        return bid

    def _edge_dist_screen(self, e, sx, sy):
        u, v = self.v_by_id(e["u"]), self.v_by_id(e["v"])
        if not u or not v:
            return 1e9
        if e["u"] == e["v"]:
            hx, hy = self.to_screen(e["loop_hx"], e["loop_hy"])
            px, py = self.to_screen(u["x"], u["y"])
            return min(self._seg_dist((px, py), (hx, hy), sx, sy), dist((sx, sy), (hx, hy)))
        off = self._multi_offset(e)
        a = self.to_screen(u["x"] + off[0], u["y"] + off[1])
        b = self.to_screen(v["x"] + off[0], v["y"] + off[1])
        return self._seg_dist(a, b, sx, sy)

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
        return [e for e in self.edges if {e["u"], e["v"]} == {u, v}]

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
        shift = (idx - (n - 1) / 2.0) * (12.0 / max(self.zoom, 0.25))
        return (px * shift, py * shift)

    def _alt_pan(self, ev):
        return bool(ev.state & 0x0008) or bool(ev.state & 0x0010)

    def on_pan_down(self, ev):
        self.drag = ("pan", None, ev.x, ev.y, self.pan_x, self.pan_y)

    def on_pan_drag(self, ev):
        if self.drag and self.drag[0] == "pan":
            _, _, x0, y0, px, py = self.drag
            self.pan_x = px + (ev.x - x0)
            self.pan_y = py + (ev.y - y0)
            self.redraw()

    def _clear_selection(self):
        self.selected_v.clear()
        self.selected_e.clear()
        self.selected_t.clear()
        self.selected_d.clear()

    def _on_delete_key(self, ev=None):
        w = self.focus_get()
        if w is not None and w.winfo_class() in ("Entry", "Text"):
            return
        self.delete_selection()

    def delete_selection(self):
        if not self.selected_v and not self.selected_e and not self.selected_t and not self.selected_d:
            return
        drop_v = set(self.selected_v)
        self.edges = [
            e
            for e in self.edges
            if e["id"] not in self.selected_e and e["u"] not in drop_v and e["v"] not in drop_v
        ]
        self.vertices = [v for v in self.vertices if v["id"] not in drop_v]
        self.texts = [t for t in self.texts if t["id"] not in self.selected_t]
        self.drawings = [d for d in self.drawings if d["id"] not in self.selected_d]
        self._clear_selection()
        self.commit()
        self.redraw()

    def _copy_selection(self, ev=None):
        w = self.focus_get()
        if w is not None and w.winfo_class() in ("Entry", "Text"):
            return
        if not self.selected_v and not self.selected_e and not self.selected_t and not self.selected_d:
            return
        if self.selected_v or self.selected_e:
            verts, edges = self._active_subgraph()
        else:
            verts, edges = [], []
        texts = [deepcopy(t) for t in self.texts if t["id"] in self.selected_t]
        draws = [deepcopy(d) for d in self.drawings if d["id"] in self.selected_d]
        if not verts and not texts and not draws:
            return
        self.clipboard = {
            "vertices": deepcopy(verts),
            "edges": deepcopy(edges),
            "texts": texts,
            "drawings": draws,
        }

    def _paste_selection(self, ev=None):
        w = self.focus_get()
        if w is not None and w.winfo_class() in ("Entry", "Text"):
            return
        if not self.clipboard:
            return
        verts = deepcopy(self.clipboard["vertices"])
        edges = deepcopy(self.clipboard["edges"])
        texts = deepcopy(self.clipboard.get("texts", []))
        shift = 1.5 * GRID
        idmap = {}
        new_v, new_e, new_t = set(), set(), set()
        for v in verts:
            old = v["id"]
            v["id"] = self.next_vid
            self.next_vid += 1
            v["x"] += shift
            v["y"] -= shift
            if v.get("label"):
                used = {x["label"] for x in self.vertices if x.get("label")}
                lab = str(v["label"])
                if lab in used:
                    n = 2
                    while f"{lab}_{n}" in used:
                        n += 1
                    v["label"] = f"{lab}_{n}"
            idmap[old] = v["id"]
            self.vertices.append(v)
            new_v.add(v["id"])
        for e in edges:
            e["id"] = self.next_eid
            self.next_eid += 1
            e["u"] = idmap.get(e["u"], e["u"])
            e["v"] = idmap.get(e["v"], e["v"])
            e["loop_hx"] += shift
            e["loop_hy"] -= shift
            self.edges.append(e)
            new_e.add(e["id"])
        for t in texts:
            t["id"] = self.next_tid
            self.next_tid += 1
            t["x"] += shift
            t["y"] -= shift
            self.texts.append(t)
            new_t.add(t["id"])
        new_d = set()
        for d in deepcopy(self.clipboard.get("drawings", [])):
            d["id"] = self.next_did
            self.next_did += 1
            if d.get("kind") == "stroke":
                d["points"] = [(x + shift, y - shift) for x, y in d.get("points", [])]
            self.drawings.append(d)
            new_d.add(d["id"])
        self.selected_v = new_v
        self.selected_e = new_e
        self.selected_t = new_t
        self.selected_d = new_d
        self.commit()
        self.redraw()

    # ----- events -----
    def on_down(self, ev):
        self.canvas.focus_set()
        sx, sy = ev.x, ev.y
        hid = self.hit_handle(sx, sy)
        vid = self.hit_vertex(sx, sy)
        eid = None if vid is not None else self.hit_edge(sx, sy)

        if self._alt_pan(ev):
            self.drag = ("pan", None, sx, sy, self.pan_x, self.pan_y)
            return

        if self.tool == "mouse":
            caps = bool(ev.state & 0x0002)
            if caps:
                hidt = self.hit_text_handle(sx, sy)
                if hidt is not None:
                    tid, corner = hidt
                    self._clear_selection()
                    self.selected_t = {tid}
                    self.drag = ("tbox", tid, corner)
                    self.redraw()
                    return
                tid = self.hit_text(sx, sy)
                if tid is not None:
                    self._clear_selection()
                    self.selected_t = {tid}
                    self.drag = ("text", tid, sx, sy)
                    self.redraw()
                    return
                did = self.hit_drawing(sx, sy)
                if did is not None:
                    self._clear_selection()
                    self.selected_d = {did}
                    self.drag = ("drawmove", did, sx, sy)
                    self.redraw()
                    return
                return
            if hid is not None:
                e = next(e for e in self.edges if e["id"] == hid)
                if ev.state & 0x0001:
                    self.selected_e ^= {e["id"]}
                else:
                    self.selected_v.clear()
                    self.selected_e = {e["id"]}
                self.drag = ("h", hid, sx, sy, e["loop_hx"], e["loop_hy"])
                self.redraw()
                return
            if vid is not None:
                if ev.state & 0x0001:
                    if vid in self.selected_v:
                        self.selected_v.discard(vid)
                    else:
                        self.selected_v.add(vid)
                elif vid not in self.selected_v:
                    self.selected_v = {vid}
                    self.selected_e.clear()
                origins = {}
                loops = {}
                for mid in self.selected_v:
                    mv = self.v_by_id(mid)
                    if mv:
                        origins[mid] = (mv["x"], mv["y"])
                for e in self.edges:
                    if e["u"] == e["v"] and e["u"] in self.selected_v:
                        loops[e["id"]] = (e["loop_hx"], e["loop_hy"])
                self.drag = ("vg", sx, sy, origins, loops)
                self.redraw()
                return
            if eid is not None:
                if ev.state & 0x0001:
                    self.selected_e ^= {eid}
                else:
                    self.selected_v.clear()
                    self.selected_e = {eid}
                self.redraw()
                return
            hidt = self.hit_text_handle(sx, sy)
            if hidt is not None:
                tid, corner = hidt
                self.selected_t = {tid}
                self.selected_v.clear()
                self.selected_e.clear()
                self.drag = ("tbox", tid, corner)
                self.redraw()
                return
            tid = self.hit_text(sx, sy)
            if tid is not None:
                self._clear_selection()
                self.selected_t = {tid}
                self.drag = ("text", tid, sx, sy)
                self.redraw()
                return
            did = self.hit_drawing(sx, sy)
            if did is not None:
                self._clear_selection()
                self.selected_d = {did}
                self.drag = ("drawmove", did, sx, sy)
                self.redraw()
                return
            if ev.state & 0x0001:  # Shift: marquee select
                self.drag = ("marquee", sx, sy, sx, sy)
                self.marquee = (sx, sy, sx, sy)
                self.redraw()
            else:
                self._clear_selection()
                self.drag = ("pan", None, sx, sy, self.pan_x, self.pan_y)
                self.redraw()
            return

        if self.tool == "textbox":
            self._place_text(sx, sy)
            return

        if self.tool == "drawing":
            self._drawing_down(sx, sy, vid, eid)
            return

        if self.tool == "physics":
            self._physics_down(sx, sy, vid, ev)
            return

        if self.tool == "vertex":
            if vid is not None:
                return
            wx, wy = self.to_world(sx, sy)
            if self.grid_on:
                wx, wy = self.snap_world(wx, wy)
            self.vertices.append(
                {
                    "id": self.next_vid,
                    "x": wx,
                    "y": wy,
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
            if eid is not None:
                _, edges = self._active_subgraph()
                if (self.selected_v or self.selected_e) and eid not in {e["id"] for e in edges}:
                    return
                self._edit_weight(eid)
            return

        if self.tool == "label":
            if vid is not None:
                self._edit_label(vid)
            return

    def on_drag(self, ev):
        if not self.drag:
            return
        kind = self.drag[0]
        if kind == "pan":
            _, _, x0, y0, px, py = self.drag
            self.pan_x = px + (ev.x - x0)
            self.pan_y = py + (ev.y - y0)
        elif kind == "marquee":
            _, x0, y0, _, _ = self.drag
            self.drag = ("marquee", x0, y0, ev.x, ev.y)
            self.marquee = (x0, y0, ev.x, ev.y)
        elif kind == "vg":
            _, x0, y0, origins, loops = self.drag
            wx0, wy0 = self.to_world(x0, y0)
            wx1, wy1 = self.to_world(ev.x, ev.y)
            dx, dy = wx1 - wx0, wy1 - wy0
            for vid, (ox, oy) in origins.items():
                v = self.v_by_id(vid)
                if v:
                    v["x"], v["y"] = ox + dx, oy + dy
            for eid, (hx, hy) in loops.items():
                e = next((e for e in self.edges if e["id"] == eid), None)
                if e:
                    e["loop_hx"], e["loop_hy"] = hx + dx, hy + dy
        elif kind == "h":
            _, eid, x0, y0, ox, oy = self.drag
            wx0, wy0 = self.to_world(x0, y0)
            wx1, wy1 = self.to_world(ev.x, ev.y)
            e = next(e for e in self.edges if e["id"] == eid)
            e["loop_hx"], e["loop_hy"] = ox + (wx1 - wx0), oy + (wy1 - wy0)
        elif kind == "text":
            _, tid, x0, y0 = self.drag
            t = next((t for t in self.texts if t["id"] == tid), None)
            if t:
                wx0, wy0 = self.to_world(x0, y0)
                wx1, wy1 = self.to_world(ev.x, ev.y)
                t["x"] += wx1 - wx0
                t["y"] += wy1 - wy0
                self.drag = ("text", tid, ev.x, ev.y)
        elif kind == "tbox":
            _, tid, corner = self.drag
            t = next((t for t in self.texts if t["id"] == tid), None)
            if t:
                self._resize_text_box(t, corner, ev.x, ev.y)
        elif kind == "stroke":
            if self._stroke is not None:
                self._stroke["points"].append(self.to_world(ev.x, ev.y))
        elif kind == "drawmove":
            _, did, x0, y0 = self.drag
            wx0, wy0 = self.to_world(x0, y0)
            wx1, wy1 = self.to_world(ev.x, ev.y)
            self._nudge_drawing(did, wx1 - wx0, wy1 - wy0)
            self.drag = ("drawmove", did, ev.x, ev.y)
        elif kind == "phys":
            _, x0, y0, origins = self.drag
            wx0, wy0 = self.to_world(x0, y0)
            wx1, wy1 = self.to_world(ev.x, ev.y)
            dx, dy = wx1 - wx0, wy1 - wy0
            for pid, (ox, oy) in origins.items():
                p = self.v_by_id(pid)
                if p:
                    p["x"], p["y"] = ox + dx, oy + dy
                    self.physics_vel[pid] = (0.0, 0.0)
        self.redraw()

    def on_up(self, ev):
        if not self.drag:
            return
        kind = self.drag[0]
        if kind == "marquee":
            x0, y0, x1, y1 = self.marquee if self.marquee else (0, 0, 0, 0)
            self.marquee = None
            if dist((x0, y0), (x1, y1)) < 4:
                self._clear_selection()
            else:
                self._select_in_rect(x0, y0, x1, y1)
            self.drag = None
            self.redraw()
            return
        self.drag = None
        if kind == "stroke":
            if self._stroke and len(self._stroke.get("points", [])) > 1:
                self.drawings.append(self._stroke)
                self.next_did += 1
            self._stroke = None
            self.drag = None
            self.commit()
            self.redraw()
            return
        if kind == "vg":
            self._snap_selected_vertices()
        if kind in ("vg", "h", "pan", "text", "tbox", "drawmove", "phys"):
            self.commit()
        self.redraw()

    def _select_in_rect(self, x0, y0, x1, y1):
        xa, xb = min(x0, x1), max(x0, x1)
        ya, yb = min(y0, y1), max(y0, y1)
        self.selected_v = set()
        self.selected_e = set()
        for v in self.vertices:
            sx, sy = self.to_screen(v["x"], v["y"])
            if xa <= sx <= xb and ya <= sy <= yb:
                self.selected_v.add(v["id"])
        for e in self.edges:
            u, w = self.v_by_id(e["u"]), self.v_by_id(e["v"])
            if not u or not w:
                continue
            if e["u"] in self.selected_v and e["v"] in self.selected_v:
                self.selected_e.add(e["id"])
                continue
            d = self._edge_dist_screen(e, (xa + xb) / 2, (ya + yb) / 2)
            # also count edge if any sample point sits in the box
            ux, uy = self.to_screen(u["x"], u["y"])
            vx, vy = self.to_screen(w["x"], w["y"])
            mx, my = (ux + vx) / 2, (uy + vy) / 2
            if xa <= mx <= xb and ya <= my <= yb:
                self.selected_e.add(e["id"])
        self.selected_t = set()
        for t in self.texts:
            sx, sy = self.to_screen(t["x"], t["y"])
            if xa <= sx <= xb and ya <= sy <= yb:
                self.selected_t.add(t["id"])
        self.selected_d = set()
        for d in self.drawings:
            if self._drawing_in_rect(d, xa, ya, xb, yb):
                self.selected_d.add(d["id"])

    def _add_edge(self, u, v, directed):
        ux, uy = self.v_by_id(u)["x"], self.v_by_id(u)["y"]
        hx, hy = ux, uy + GRID
        if u == v:
            loops = [e for e in self.edges if e["u"] == u and e["v"] == v]
            hx += GRID * 0.4 * len(loops)
            hy += GRID * 0.2 * len(loops)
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

    def _ask_text_size(self):
        val = simpledialog.askinteger(
            "Text size",
            "Text size (points):",
            initialvalue=self.text_size,
            minvalue=6,
            maxvalue=72,
            parent=self,
        )
        if val:
            self.text_size = val

    def _place_text(self, sx, sy):
        msg = simpledialog.askstring("Text box", "Text:", parent=self)
        if msg is None or not msg.strip():
            return
        wx, wy = self.to_world(sx, sy)
        z = max(self.zoom, 0.05)
        size_world = self.text_size / z
        # box starts a few words wide so the line can wrap
        box_w = max(4 * GRID, (0.55 * self.text_size * min(len(msg), 18)) / z)
        box_h = max(1.2 * GRID, (self.text_size * 2.2) / z)
        self.texts.append(
            {
                "id": self.next_tid,
                "x": wx,
                "y": wy,
                "text": msg,
                "size": size_world,
                "w": box_w,
                "h": box_h,
            }
        )
        self.next_tid += 1
        self.commit()
        self.redraw()

    def _text_defaults(self, t):
        if "w" not in t or "h" not in t:
            z = 1.0
            t["w"] = max(4 * GRID, 0.55 * t.get("size", 12) * min(len(t.get("text", "")), 18))
            t["h"] = max(1.2 * GRID, t.get("size", 12) * 2.2)

    def _text_screen_rect(self, t):
        self._text_defaults(t)
        x, y = self.to_screen(t["x"], t["y"])
        sw = max(16, t["w"] * self.zoom)
        sh = max(16, t["h"] * self.zoom)
        return x - sw / 2, y - sh / 2, x + sw / 2, y + sh / 2

    def _text_corners(self, t):
        x0, y0, x1, y1 = self._text_screen_rect(t)
        return {
            "nw": (x0, y0),
            "ne": (x1, y0),
            "sw": (x0, y1),
            "se": (x1, y1),
        }

    def hit_text_handle(self, sx, sy):
        for t in reversed(self.texts):
            if t["id"] not in self.selected_t:
                continue
            for name, (hx, hy) in self._text_corners(t).items():
                if dist((sx, sy), (hx, hy)) <= HANDLE_R + 3:
                    return t["id"], name
        return None

    def hit_text(self, sx, sy):
        for t in reversed(self.texts):
            x0, y0, x1, y1 = self._text_screen_rect(t)
            if x0 <= sx <= x1 and y0 <= sy <= y1:
                return t["id"]
        return None

    def _resize_text_box(self, t, corner, sx, sy):
        self._text_defaults(t)
        mx, my = self.to_world(sx, sy)
        hw, hh = t["w"] / 2, t["h"] / 2
        cx, cy = t["x"], t["y"]
        nw = (cx - hw, cy + hh)
        ne = (cx + hw, cy + hh)
        sw = (cx - hw, cy - hh)
        se = (cx + hw, cy - hh)
        if corner == "se":
            se = (mx, my)
            fixed = nw
        elif corner == "sw":
            sw = (mx, my)
            fixed = ne
        elif corner == "ne":
            ne = (mx, my)
            fixed = sw
        else:
            nw = (mx, my)
            fixed = se
        if corner == "se":
            x0, y1 = fixed
            x1, y0 = se
        elif corner == "sw":
            x1, y1 = fixed
            x0, y0 = sw
        elif corner == "ne":
            x0, y0 = fixed
            x1, y1 = ne
        else:
            x1, y0 = fixed
            x0, y1 = nw
        if x1 < x0:
            x0, x1 = x1, x0
        if y1 < y0:
            y0, y1 = y1, y0
        t["w"] = max(GRID * 0.6, x1 - x0)
        t["h"] = max(GRID * 0.4, y1 - y0)
        t["x"] = (x0 + x1) / 2
        t["y"] = (y0 + y1) / 2

    def _draw_text(self, t):
        self._text_defaults(t)
        x0, y0, x1, y1 = self._text_screen_rect(t)
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        wrap = max(20, x1 - x0 - 8)
        screen_size = max(6, int(round(t["size"] * self.zoom)))
        selected = t["id"] in self.selected_t
        self.canvas.create_rectangle(
            x0, y0, x1, y1,
            outline="#22a35a" if selected else "#888",
            fill="#ffffff",
            width=2 if selected else 1,
        )
        self.canvas.create_text(
            cx,
            cy,
            text=t["text"],
            fill="black",
            font=("Helvetica", screen_size),
            width=wrap,
            justify="left",
            anchor="center",
        )
        if selected:
            r = HANDLE_R
            for hx, hy in self._text_corners(t).values():
                self.canvas.create_rectangle(
                    hx - r, hy - r, hx + r, hy + r, fill="#ffffff", outline="#222"
                )

    def _blend(self, hexcol, alpha):
        h = hexcol.lstrip("#")
        if len(h) == 3:
            h = "".join(c * 2 for c in h)
        try:
            r, g, b = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
        except ValueError:
            r, g, b = 230, 194, 0
        a = max(0.0, min(1.0, alpha))
        r = int(r * a + 255 * (1 - a))
        g = int(g * a + 255 * (1 - a))
        b = int(b * a + 255 * (1 - a))
        return f"#{r:02x}{g:02x}{b:02x}"

    def _drawing_dialog(self):
        win = tk.Toplevel(self)
        win.title("Drawing")
        win.configure(bg="white")
        win.transient(self)
        kind = tk.StringVar(value=self.draw_kind)
        tk.Label(win, text="Drawing", fg="black", bg="white", font=("Helvetica", 12, "bold")).pack(
            padx=12, pady=(10, 4)
        )
        box = tk.LabelFrame(win, text="Mode", fg="black", bg="white")
        box.pack(fill="x", padx=12, pady=4)
        tk.Radiobutton(box, text="Automatic highlighting", variable=kind, value="auto",
                       fg="black", bg="white", selectcolor="white").pack(anchor="w")
        tk.Radiobutton(box, text="Free draw", variable=kind, value="free",
                       fg="black", bg="white", selectcolor="white").pack(anchor="w")
        tk.Label(win, text="Color", fg="black", bg="white").pack(anchor="w", padx=12)
        col = tk.StringVar(value=self.draw_color)
        colors = [
            ("yellow", "#e6c200"),
            ("red", "#d62728"),
            ("blue", "#1f77b4"),
            ("green", "#2ca02c"),
            ("orange", "#ff7f0e"),
            ("purple", "#9467bd"),
            ("black", "#000000"),
            ("cyan", "#17becf"),
        ]
        cf = tk.Frame(win, bg="white")
        cf.pack(anchor="w", padx=12)
        for name, hx in colors:
            tk.Radiobutton(cf, text=name, variable=col, value=hx, fg="black", bg="white",
                           selectcolor="white").pack(anchor="w")
        tk.Label(win, text="Transparency % (100 = solid)", fg="black", bg="white").pack(anchor="w", padx=12)
        tr = tk.Scale(win, from_=0, to=100, orient="horizontal", bg="white", fg="black")
        tr.set(int(self.draw_alpha * 100))
        tr.pack(fill="x", padx=12)
        tk.Label(win, text="Thickness (pt)", fg="black", bg="white").pack(anchor="w", padx=12)
        th = tk.Scale(win, from_=1, to=20, orient="horizontal", bg="white", fg="black")
        th.set(int(self.draw_width))
        th.pack(fill="x", padx=12)

        def apply():
            self.draw_kind = kind.get()
            self.draw_color = col.get()
            self.draw_alpha = tr.get() / 100.0
            self.draw_width = float(th.get())
            win.destroy()

        tk.Button(win, text="OK", fg="black", bg="white", command=apply).pack(pady=8)

    def _drawing_down(self, sx, sy, vid, eid):
        if self.draw_kind == "auto":
            if vid is not None:
                self.drawings.append(
                    {
                        "id": self.next_did,
                        "kind": "vhl",
                        "vid": vid,
                        "color": self.draw_color,
                        "alpha": self.draw_alpha,
                        "width": self.draw_width,
                    }
                )
                self.next_did += 1
                self.commit()
                self.redraw()
            elif eid is not None:
                self.drawings.append(
                    {
                        "id": self.next_did,
                        "kind": "ehl",
                        "eid": eid,
                        "color": self.draw_color,
                        "alpha": self.draw_alpha,
                        "width": self.draw_width,
                    }
                )
                self.next_did += 1
                self.commit()
                self.redraw()
            return
        wx, wy = self.to_world(sx, sy)
        self._stroke = {
            "id": self.next_did,
            "kind": "stroke",
            "points": [(wx, wy)],
            "color": self.draw_color,
            "alpha": self.draw_alpha,
            "width": self.draw_width / max(self.zoom, 0.05),
        }
        self.drag = ("stroke",)

    def _nudge_drawing(self, did, dx, dy):
        d = next((d for d in self.drawings if d["id"] == did), None)
        if not d:
            return
        if d.get("kind") == "stroke":
            d["points"] = [(x + dx, y + dy) for x, y in d.get("points", [])]

    def hit_drawing(self, sx, sy):
        for d in reversed(self.drawings):
            if d.get("kind") != "stroke":
                continue
            pts = d.get("points") or []
            for i in range(len(pts) - 1):
                a = self.to_screen(*pts[i])
                b = self.to_screen(*pts[i + 1])
                if self._seg_dist(a, b, sx, sy) <= max(4, d.get("width", 2) * self.zoom):
                    return d["id"]
        return None

    def _drawing_in_rect(self, d, xa, ya, xb, yb):
        if d.get("kind") != "stroke":
            return False
        for x, y in d.get("points") or []:
            sx, sy = self.to_screen(x, y)
            if xa <= sx <= xb and ya <= sy <= yb:
                return True
        return False

    def _draw_drawing(self, d):
        col = self._blend(d.get("color", "#e6c200"), d.get("alpha", 0.5))
        w = max(1, d.get("width", 2) * self.zoom)
        if d.get("kind") == "stroke":
            pts = d.get("points") or []
            if len(pts) < 2:
                return
            flat = []
            for x, y in pts:
                sx, sy = self.to_screen(x, y)
                flat.extend([sx, sy])
            outline = "#22a35a" if d["id"] in self.selected_d else col
            self.canvas.create_line(*flat, fill=col, width=w, smooth=True, capstyle="round", joinstyle="round")
            if d["id"] in self.selected_d:
                self.canvas.create_line(*flat, fill="#22a35a", width=max(1, w * 0.35))
        elif d.get("kind") == "vhl":
            v = self.v_by_id(d.get("vid"))
            if not v:
                return
            x, y = self.to_screen(v["x"], v["y"])
            pad = VERTEX_R + 4 + w
            self.canvas.create_oval(x - pad, y - pad, x + pad, y + pad, outline=col, width=max(2, w))
        elif d.get("kind") == "ehl":
            e = next((e for e in self.edges if e["id"] == d.get("eid")), None)
            if e:
                self._draw_edge_colored(e, col)

    # ----- draw -----
    def redraw(self):
        c = self.canvas
        c.delete("all")
        if self.grid_on:
            self._draw_grid()
        for e in self.edges:
            self._draw_edge(e)
        for v in self.vertices:
            self._draw_vertex(v)
        for vid in self.physics_pinned:
            p = self.v_by_id(vid)
            if not p:
                continue
            x, y = self.to_screen(p["x"], p["y"])
            c.create_oval(
                x - VERTEX_R - 5,
                y - VERTEX_R - 5,
                x + VERTEX_R + 5,
                y + VERTEX_R + 5,
                outline="#e10600",
                width=3,
            )
        self._draw_overlay_preview()
        for d in self.drawings:
            self._draw_drawing(d)
        if self._stroke and self._stroke.get("points"):
            self._draw_drawing(self._stroke)
        for t in self.texts:
            self._draw_text(t)
        if self.pending is not None:
            p = self.v_by_id(self.pending)
            if p:
                x, y = self.to_screen(p["x"], p["y"])
                c.create_oval(
                    x - VERTEX_R - 4,
                    y - VERTEX_R - 4,
                    x + VERTEX_R + 4,
                    y + VERTEX_R + 4,
                    outline="#c45c26",
                    width=2,
                )
        for vid in self.yellow_v:
            p = self.v_by_id(vid)
            if not p:
                continue
            x, y = self.to_screen(p["x"], p["y"])
            self.canvas.create_oval(
                x - VERTEX_R - 5,
                y - VERTEX_R - 5,
                x + VERTEX_R + 5,
                y + VERTEX_R + 5,
                outline="#e6c200",
                width=4,
            )
        for vid, col in self.paint_verts:
            p = self.v_by_id(vid)
            if not p:
                continue
            x, y = self.to_screen(p["x"], p["y"])
            self.canvas.create_oval(
                x - VERTEX_R - 5,
                y - VERTEX_R - 5,
                x + VERTEX_R + 5,
                y + VERTEX_R + 5,
                outline=col,
                width=4,
            )
        for eid, col in self.paint_edges:
            e = next((e for e in self.edges if e["id"] == eid), None)
            if e:
                self._draw_edge_colored(e, col)
        for vid in self.selected_v:
            p = self.v_by_id(vid)
            if not p:
                continue
            x, y = self.to_screen(p["x"], p["y"])
            c.create_oval(
                x - VERTEX_R - 3,
                y - VERTEX_R - 3,
                x + VERTEX_R + 3,
                y + VERTEX_R + 3,
                outline="#22a35a",
                width=3,
            )
        for eid in self.selected_e:
            e = next((e for e in self.edges if e["id"] == eid), None)
            if not e:
                continue
            self._draw_edge_overlay(e)
        if self.marquee:
            x0, y0, x1, y1 = self.marquee
            c.create_rectangle(
                x0, y0, x1, y1, outline="#3a8fc4", fill="", width=1, dash=(4, 3)
            )

    def _draw_grid(self):
        c = self.canvas
        w = c.winfo_width() or 800
        h = c.winfo_height() or 600
        x0, y0 = self.to_world(0, h)
        x1, y1 = self.to_world(w, 0)
        i0 = int(math.floor(x0 / GRID)) - 1
        i1 = int(math.ceil(x1 / GRID)) + 1
        j0 = int(math.floor(y0 / GRID)) - 1
        j1 = int(math.ceil(y1 / GRID)) + 1
        for i in range(i0, i1 + 1):
            sx0, sy0 = self.to_screen(i * GRID, y0)
            sx1, sy1 = self.to_screen(i * GRID, y1)
            col = "#222" if i == 0 else "#d0d7de"
            width = 2 if i == 0 else 1
            c.create_line(sx0, 0, sx1, h, fill=col, width=width)
            if i != 0:
                ax, ay = self.to_screen(i * GRID, 0)
                c.create_text(ax, ay + 12, text=str(i), fill="#666", font=("Helvetica", 8))
        for j in range(j0, j1 + 1):
            sx0, sy0 = self.to_screen(x0, j * GRID)
            sx1, sy1 = self.to_screen(x1, j * GRID)
            col = "#222" if j == 0 else "#d0d7de"
            width = 2 if j == 0 else 1
            c.create_line(0, sy0, w, sy1, fill=col, width=width)
            if j != 0:
                ax, ay = self.to_screen(0, j * GRID)
                c.create_text(ax - 12, ay, text=str(j), fill="#666", font=("Helvetica", 8))
        ox, oy = self.to_screen(0, 0)
        c.create_text(ox + 12, oy + 12, text="0", fill="#222", font=("Helvetica", 8, "bold"))

    def _draw_vertex(self, v):
        x, y = self.to_screen(v["x"], v["y"])
        self.canvas.create_oval(
            x - VERTEX_R,
            y - VERTEX_R,
            x + VERTEX_R,
            y + VERTEX_R,
            fill=v.get("fill") or "#dbe7f3",
            outline="#1f3b57",
            width=2,
        )
        if v["label"]:
            self.canvas.create_text(x, y, text=str(v["label"]), font=("Helvetica", 11, "bold"))
        else:
            self.canvas.create_text(
                x, y + VERTEX_R + 10, text="unlabeled", fill="#888", font=("Helvetica", 9)
            )
        if self.ecc_on and v["id"] in self.ecc_map:
            self.canvas.create_text(
                x + VERTEX_R + 16,
                y - VERTEX_R,
                text=f"ϵ={self.ecc_map[v['id']]}",
                fill="black",
                font=("Helvetica", 9),
            )

    def _draw_edge(self, e):
        u, v = self.v_by_id(e["u"]), self.v_by_id(e["v"])
        if not u or not v:
            return
        col = "#333"
        wtxt = self.edge_weight_display(e)
        if e["u"] == e["v"]:
            hx, hy = self.to_screen(e["loop_hx"], e["loop_hy"])
            ux, uy = self.to_screen(u["x"], u["y"])
            self.canvas.create_line(
                ux, uy, hx, hy, ux, uy,
                smooth=True, splinesteps=16, width=2, fill=col,
                arrow=tk.LAST if e["directed"] else tk.NONE,
            )
            self.canvas.create_rectangle(
                hx - HANDLE_R, hy - HANDLE_R, hx + HANDLE_R, hy + HANDLE_R,
                fill="#f3d27a", outline="#7a5b12",
            )
            self.canvas.create_text(hx + 12, hy - 12, text=wtxt, fill="#444", font=("Helvetica", 9))
            return
        off = self._multi_offset(e)
        x1, y1 = self.to_screen(u["x"] + off[0], u["y"] + off[1])
        x2, y2 = self.to_screen(v["x"] + off[0], v["y"] + off[1])
        self.canvas.create_line(
            x1, y1, x2, y2, width=2, fill=col,
            arrow=tk.LAST if e["directed"] else tk.NONE,
            arrowshape=(12, 15, 5),
        )
        self.canvas.create_text(
            (x1 + x2) / 2, (y1 + y2) / 2 - 10, text=wtxt, fill="#444", font=("Helvetica", 9)
        )

    def _draw_edge_overlay(self, e):
        u, v = self.v_by_id(e["u"]), self.v_by_id(e["v"])
        if not u or not v:
            return
        if e["u"] == e["v"]:
            hx, hy = self.to_screen(e["loop_hx"], e["loop_hy"])
            ux, uy = self.to_screen(u["x"], u["y"])
            self.canvas.create_line(ux, uy, hx, hy, ux, uy, smooth=True, width=4, fill="#22a35a")
            return
        off = self._multi_offset(e)
        x1, y1 = self.to_screen(u["x"] + off[0], u["y"] + off[1])
        x2, y2 = self.to_screen(v["x"] + off[0], v["y"] + off[1])
        self.canvas.create_line(x1, y1, x2, y2, width=4, fill="#22a35a")

    def _draw_edge_colored(self, e, col):
        u, v = self.v_by_id(e["u"]), self.v_by_id(e["v"])
        if not u or not v:
            return
        if e["u"] == e["v"]:
            hx, hy = self.to_screen(e["loop_hx"], e["loop_hy"])
            ux, uy = self.to_screen(u["x"], u["y"])
            self.canvas.create_line(ux, uy, hx, hy, ux, uy, smooth=True, width=5, fill=col)
            return
        off = self._multi_offset(e)
        x1, y1 = self.to_screen(u["x"] + off[0], u["y"] + off[1])
        x2, y2 = self.to_screen(v["x"] + off[0], v["y"] + off[1])
        self.canvas.create_line(x1, y1, x2, y2, width=5, fill=col)

    # ----- analyze -----
    def _vlabel(self, v):
        return v["label"] if v and v.get("label") else f"id{v['id']}"

    def _active_subgraph(self):
        """Whole graph, or the current highlight if anything is selected."""
        if not self.selected_v and not self.selected_e:
            return list(self.vertices), list(self.edges)
        vids = set(self.selected_v)
        for e in self.edges:
            if e["id"] in self.selected_e:
                vids.add(e["u"])
                vids.add(e["v"])
        verts = [v for v in self.vertices if v["id"] in vids]
        edges, seen = [], set()
        for e in self.edges:
            if e["id"] in seen:
                continue
            induced = e["u"] in self.selected_v and e["v"] in self.selected_v
            if e["id"] in self.selected_e or induced:
                edges.append(e)
                seen.add(e["id"])
        return verts, edges

    def _scope_note(self):
        verts, edges = self._active_subgraph()
        if not self.selected_v and not self.selected_e:
            return "Scope: entire graph"
        return f"Scope: highlighted subgraph ({len(verts)} vertices, {len(edges)} edges)"

    def _undirected_neighbors(self):
        verts, edges = self._active_subgraph()
        nb = {v["id"]: set() for v in verts}
        for e in edges:
            if e["u"] == e["v"]:
                continue
            if e["u"] in nb:
                nb[e["u"]].add(e["v"])
            if e["v"] in nb:
                nb[e["v"]].add(e["u"])
        return nb

    def _degree_map(self):
        verts, edges = self._active_subgraph()
        deg = {v["id"]: 0 for v in verts}
        for e in edges:
            if e["u"] == e["v"]:
                if e["u"] in deg:
                    deg[e["u"]] += 2
            else:
                if e["u"] in deg:
                    deg[e["u"]] += 1
                if e["v"] in deg:
                    deg[e["v"]] += 1
        return deg

    def _parse_color(self, text, default="#d62728"):
        t = (text or "").strip().lower()
        named = {
            "red": "#d62728",
            "blue": "#1f77b4",
            "green": "#2ca02c",
            "yellow": "#e6c200",
            "orange": "#ff7f0e",
            "purple": "#9467bd",
            "black": "#000000",
            "pink": "#e377c2",
            "brown": "#8c564b",
            "cyan": "#17becf",
        }
        if t in named:
            return named[t]
        if t.startswith("#") and len(t) in (4, 7):
            return t
        return default

    def _result_window(self, title, body):
        win = tk.Toplevel(self)
        win.title(title)
        win.configure(bg="white")
        tk.Label(win, text=title, fg="black", bg="white", font=("Helvetica", 12, "bold")).pack(
            anchor="w", padx=12, pady=(10, 4)
        )
        box = tk.Text(win, width=52, height=14, fg="black", bg="white", wrap="word")
        box.pack(fill="both", expand=True, padx=12, pady=6)
        box.insert("1.0", self._scope_note() + "\n\n" + body)
        box.configure(state="disabled")
        return win

    def analyze_dialog(self):
        win = tk.Toplevel(self)
        win.title("Analyze")
        win.configure(bg="white")
        tk.Label(win, text="Analyze", fg="black", bg="white", font=("Helvetica", 12, "bold")).pack(
            padx=12, pady=(10, 6)
        )
        rows = [
            ("Total Vertex Amount", self._an_nverts),
            ("Total Vertex Degrees", self._an_sumdeg),
            ("Degree Per Vertex", self._an_deg_each),
            ("Maximal Vertex", self._an_max_vertex),
            ("Total Edges", self._an_nedges),
            ("Total Multiedges", self._an_multi),
            ("Total Loops", self._an_loops),
            ("Total Cut-Vertices", self._an_cuts),
            ("Total Cut-Edges", self._an_bridges),
            ("Bipartite", self._an_bipartite),
            ("Complete Graph?", self._an_complete),
            ("k-regular graph?", self._an_regular),
            ("Cycle Present?", self._an_cycles),
            ("Eulerian Path", self._an_euler),
            ("Color Vertices", self._an_color_vertices),
            ("Tree or Forest?", self._an_tree_forest),
            ("Walk Analysis", self._an_walk),
            ("Metrics", self._an_metrics),
            ("Form Subgraph", self._an_subgraph),
        ]
        for name, fn in rows:
            row = tk.Frame(win, bg="white")
            row.pack(fill="x", padx=10, pady=2)
            tk.Label(row, text=name, fg="black", bg="white", anchor="w").pack(
                side="left", fill="x", expand=True
            )
            tk.Button(row, text="View", fg="black", bg="white", command=fn).pack(side="right")
        tk.Button(win, text="Clear highlights", fg="black", bg="white", command=self._clear_paints).pack(
            pady=8
        )

    def _clear_paints(self):
        self.yellow_v.clear()
        self.paint_verts.clear()
        self.paint_edges.clear()
        self.redraw()

    def _an_nverts(self):
        verts, _ = self._active_subgraph()
        self._result_window("Total Vertex Amount", str(len(verts)))

    def _an_sumdeg(self):
        deg = self._degree_map()
        lines = [f"Sum of degrees: {sum(deg.values())}"]
        verts, _ = self._active_subgraph()
        for v in verts:
            lines.append(f"{self._vlabel(v)}: {deg[v['id']]}")
        self._result_window("Total Vertex Degrees", "\n".join(lines))

    def _an_deg_each(self):
        deg = self._degree_map()
        verts, _ = self._active_subgraph()
        lines = [f"{self._vlabel(v)}: {deg[v['id']]}" for v in verts]
        self._result_window("Degree Per Vertex", "\n".join(lines) or "No vertices.")

    def _an_max_vertex(self):
        verts, _ = self._active_subgraph()
        if not verts:
            self._result_window("Maximal Vertex", "No vertices.")
            return
        deg = self._degree_map()
        m = max(deg.values())
        tops = [v for v in verts if deg[v["id"]] == m]
        self.yellow_v = {v["id"] for v in tops}
        self.redraw()
        lines = [f"Maximum degree: {m}"] + [self._vlabel(v) for v in tops]
        self._result_window("Maximal Vertex", "\n".join(lines) + "\n\nHighlighted yellow on the board.")

    def _an_nedges(self):
        _, edges = self._active_subgraph()
        self._result_window("Total Edges", str(len(edges)))

    def _an_multi(self):
        buckets = {}
        _, edges = self._active_subgraph()
        for e in edges:
            if e["u"] == e["v"]:
                continue
            key = tuple(sorted((e["u"], e["v"])))
            buckets.setdefault(key, []).append(e)
        multi = {k: v for k, v in buckets.items() if len(v) > 1}
        extra = sum(len(v) - 1 for v in multi.values())
        lines = [f"Parallel extra edges: {extra}", f"Bundles with multi-edges: {len(multi)}"]
        for (a, b), es in multi.items():
            la, lb = self._vlabel(self.v_by_id(a)), self._vlabel(self.v_by_id(b))
            lines.append(f"{la} — {lb}: {len(es)} edges")
        self._result_window("Total Multiedges", "\n".join(lines))

    def _an_loops(self):
        _, edges = self._active_subgraph()
        loops = [e for e in edges if e["u"] == e["v"]]
        lines = [f"Total loops: {len(loops)}"]
        for e in loops:
            lines.append(self._vlabel(self.v_by_id(e["u"])))
        self._result_window("Total Loops", "\n".join(lines))

    def _an_cuts(self):
        cuts = self._articulation_points()
        labels = [self._vlabel(self.v_by_id(i)) for i in cuts]
        body = f"Total cut-vertices: {len(cuts)}\n" + "\n".join(labels)
        win = self._result_window("Total Cut-Vertices", body)
        fr = tk.Frame(win, bg="white")
        fr.pack(padx=12, pady=6)
        tk.Label(fr, text="highlight color", fg="black", bg="white").pack(side="left")
        cbox = tk.Entry(fr, width=10, fg="black", bg="white")
        cbox.insert(0, "yellow")
        cbox.pack(side="left", padx=6)

        def apply():
            col = self._parse_color(cbox.get(), "#e6c200")
            for vid in cuts:
                self.paint_verts.append((vid, col))
            self.redraw()

        tk.Button(win, text="Highlight cut-vertices", fg="black", bg="white", command=apply).pack(
            pady=6
        )

    def _articulation_points(self):
        nb = self._undirected_neighbors()
        ids = list(nb)
        tin = {}
        low = {}
        parent = {}
        cuts = set()
        timer = [0]

        def dfs(u):
            tin[u] = low[u] = timer[0]
            timer[0] += 1
            children = 0
            for v in nb[u]:
                if v not in tin:
                    parent[v] = u
                    children += 1
                    dfs(v)
                    low[u] = min(low[u], low[v])
                    if parent.get(u) is not None and low[v] >= tin[u]:
                        cuts.add(u)
                elif v != parent.get(u):
                    low[u] = min(low[u], tin[v])
            if parent.get(u) is None and children > 1:
                cuts.add(u)

        for u in ids:
            if u not in tin:
                dfs(u)
        return sorted(cuts)

    def _bridges(self):
        """Simple undirected bridges as vertex-id pairs. Multi-edges are never bridges."""
        pair_count = {}
        _, edges = self._active_subgraph()
        for e in edges:
            if e["u"] == e["v"]:
                continue
            key = tuple(sorted((e["u"], e["v"])))
            pair_count[key] = pair_count.get(key, 0) + 1
        nb = self._undirected_neighbors()
        tin, low, parent = {}, {}, {}
        bridges = []
        timer = [0]

        def dfs(u):
            tin[u] = low[u] = timer[0]
            timer[0] += 1
            for v in nb[u]:
                if v not in tin:
                    parent[v] = u
                    dfs(v)
                    low[u] = min(low[u], low[v])
                    if low[v] > tin[u] and pair_count.get(tuple(sorted((u, v))), 0) == 1:
                        bridges.append((u, v))
                elif v != parent.get(u):
                    low[u] = min(low[u], tin[v])

        for u in nb:
            if u not in tin:
                dfs(u)
        return bridges

    def _an_bridges(self):
        br = self._bridges()
        lines = [f"Total cut-edges: {len(br)}"]
        for a, b in br:
            lines.append(f"{self._vlabel(self.v_by_id(a))} — {self._vlabel(self.v_by_id(b))}")
        win = self._result_window("Total Cut-Edges", "\n".join(lines))
        fr = tk.Frame(win, bg="white")
        fr.pack(padx=12, pady=6)
        tk.Label(fr, text="highlight color", fg="black", bg="white").pack(side="left")
        cbox = tk.Entry(fr, width=10, fg="black", bg="white")
        cbox.insert(0, "orange")
        cbox.pack(side="left", padx=6)

        def apply():
            col = self._parse_color(cbox.get(), "#ff7f0e")
            for a, b in br:
                eid = self._edge_between(a, b)
                if eid is not None:
                    self.paint_edges.append((eid, col))
            self.redraw()

        tk.Button(win, text="Highlight cut-edges", fg="black", bg="white", command=apply).pack(
            pady=6
        )

    def _an_complete(self):
        verts, _ = self._active_subgraph()
        n = len(verts)
        if n <= 1:
            self._result_window("Complete Graph?", "Yes" if n == 1 else "No vertices.")
            return
        nb = self._undirected_neighbors()
        ids = [v["id"] for v in verts]
        ok = all(j in nb[i] for a, i in enumerate(ids) for j in ids[a + 1 :])
        self._result_window("Complete Graph?", "Yes" if ok else "No")

    def _an_regular(self):
        verts, _ = self._active_subgraph()
        if not verts:
            self._result_window("k-regular graph?", "No vertices.")
            return
        deg = list(self._degree_map().values())
        ok = all(d == deg[0] for d in deg)
        if ok:
            self._result_window("k-regular graph?", f"Yes\nk = {deg[0]}")
        else:
            self._result_window("k-regular graph?", "No")

    def _an_bipartite(self):
        color, ok = self._bipartition()
        win = tk.Toplevel(self)
        win.title("Bipartite")
        win.configure(bg="white")
        tk.Label(
            win,
            text="Yes" if ok else "No",
            fg="black",
            bg="white",
            font=("Helvetica", 14, "bold"),
        ).pack(padx=12, pady=10)
        verts, _ = self._active_subgraph()
        if ok and verts:
            tk.Label(
                win,
                text="Rearrange vertices into the two stable sets?",
                fg="black",
                bg="white",
            ).pack(padx=12)
            bar = tk.Frame(win, bg="white")
            bar.pack(pady=8)

            def yes():
                self._layout_bipartite(color)
                win.destroy()

            tk.Button(bar, text="Yes", fg="black", bg="white", command=yes).pack(side="left", padx=6)
            tk.Button(bar, text="No", fg="black", bg="white", command=win.destroy).pack(side="left", padx=6)
        else:
            tk.Button(win, text="Close", fg="black", bg="white", command=win.destroy).pack(pady=8)

    def _bipartition(self):
        nb = self._undirected_neighbors()
        color = {}
        verts, _ = self._active_subgraph()
        for start in [v["id"] for v in verts]:
            if start in color:
                continue
            color[start] = 0
            q = [start]
            while q:
                u = q.pop(0)
                for v in nb[u]:
                    if v not in color:
                        color[v] = 1 - color[u]
                        q.append(v)
                    elif color[v] == color[u]:
                        return {}, False
        return color, True

    def _layout_bipartite(self, color):
        verts, edges = self._active_subgraph()
        if not verts:
            return
        cx = sum(v["x"] for v in verts) / len(verts)
        cy = sum(v["y"] for v in verts) / len(verts)
        left = [v for v in verts if color.get(v["id"]) == 0]
        right = [v for v in verts if color.get(v["id"]) == 1]
        # if coloring missed someone, put them on the left so nothing is dropped
        leftover = [v for v in verts if v not in left and v not in right]
        left.extend(leftover)
        old = {v["id"]: (v["x"], v["y"]) for v in verts}
        gap = 2 * GRID
        for i, v in enumerate(left):
            v["x"] = cx - gap
            v["y"] = cy + (i - (len(left) - 1) / 2) * GRID
        for i, v in enumerate(right):
            v["x"] = cx + gap
            v["y"] = cy + (i - (len(right) - 1) / 2) * GRID
        for e in edges:
            if e["u"] == e["v"] and e["u"] in old:
                ox, oy = old[e["u"]]
                nx, ny = self.v_by_id(e["u"])["x"], self.v_by_id(e["u"])["y"]
                e["loop_hx"] += nx - ox
                e["loop_hy"] += ny - oy
        self.pan_x = self.canvas.winfo_width() / 2 - cx * self.zoom
        self.pan_y = self.canvas.winfo_height() / 2 + cy * self.zoom
        self.commit()
        self.redraw()

    def _simple_cycles(self):
        nb = self._undirected_neighbors()
        verts, _ = self._active_subgraph()
        ids = [v["id"] for v in verts]
        found = set()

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
                    seen.add(v)
                    path.append(v)
                    dfs(start, v, path, seen)
                    path.pop()
                    seen.remove(v)

        for s in ids:
            dfs(s, s, [s], {s})
        by = {}
        for cyc in found:
            by.setdefault(len(cyc), []).append(cyc)
        return by

    def _an_cycles(self):
        by = self._simple_cycles()
        if by is None:
            self._result_window("Cycle Present?", "Graph is large; cycle listing is limited to 14 vertices.")
            return
        self._cycles_by_len = by
        if not by:
            self._result_window("Cycle Present?", "No")
            return
        lines = ["Yes", ""]
        for L in sorted(by):
            lines.append(f"{len(by[L])} distinct {L}-cycles")
        win = self._result_window("Cycle Present?", "\n".join(lines))
        tk.Label(
            win,
            text="Trace some cycles (count and a color name like red, blue, green):",
            fg="black",
            bg="white",
        ).pack(anchor="w", padx=12)
        rows = {}
        for L in sorted(by):
            fr = tk.Frame(win, bg="white")
            fr.pack(anchor="w", padx=12, pady=2)
            tk.Label(fr, text=f"trace", fg="black", bg="white").pack(side="left")
            nbox = tk.Entry(fr, width=4, fg="black", bg="white")
            nbox.insert(0, "0")
            nbox.pack(side="left", padx=4)
            tk.Label(fr, text=f"{L}-cycles   color", fg="black", bg="white").pack(side="left")
            cbox = tk.Entry(fr, width=10, fg="black", bg="white")
            cbox.insert(0, "red")
            cbox.pack(side="left", padx=4)
            rows[L] = (nbox, cbox)

        def apply():
            for L, (nbox, cbox) in rows.items():
                try:
                    k = int(nbox.get().strip() or "0")
                except ValueError:
                    k = 0
                col = self._parse_color(cbox.get())
                for cyc in by[L][: max(0, k)]:
                    self._paint_cycle(cyc, col)
            self.redraw()

        tk.Button(win, text="Trace", fg="black", bg="white", command=apply).pack(pady=8)

    def _paint_cycle(self, cyc, col):
        verts = list(cyc)
        for a, b in zip(verts, verts[1:] + verts[:1]):
            eid = self._edge_between(a, b)
            if eid is not None:
                self.paint_edges.append((eid, col))

    def _edge_between(self, a, b):
        for e in self.edges:
            if {e["u"], e["v"]} == {a, b}:
                return e["id"]
        return None

    def _an_euler(self):
        paths = self._eulerian_paths()
        self._euler_paths = paths
        odd = [vid for vid, d in self._degree_map().items() if d % 2 == 1]
        _, edges = self._active_subgraph()
        exists = len(odd) in (0, 2) and self._undirected_connected_ignoring_isolated() and bool(edges)
        lines = ["Yes" if exists else "No"]
        if exists:
            extra = "+" if len(paths) >= 80 else ""
            lines.append(f"Enumerated Eulerian paths: {len(paths)}{extra}")
            lines.append("Type a path number 1–n and a color to trace it.")
        win = self._result_window("Eulerian Path", "\n".join(lines))
        if not exists:
            return
        fr = tk.Frame(win, bg="white")
        fr.pack(padx=12, pady=6)
        tk.Label(fr, text="path #", fg="black", bg="white").pack(side="left")
        nbox = tk.Entry(fr, width=6, fg="black", bg="white")
        nbox.insert(0, "1")
        nbox.pack(side="left", padx=4)
        tk.Label(fr, text="color", fg="black", bg="white").pack(side="left")
        cbox = tk.Entry(fr, width=10, fg="black", bg="white")
        cbox.insert(0, "blue")
        cbox.pack(side="left", padx=4)

        def apply():
            try:
                idx = int(nbox.get().strip()) - 1
            except ValueError:
                return
            if not (0 <= idx < len(self._euler_paths)):
                messagebox.showerror("Eulerian Path", "That path number is not in the enumerated list.")
                return
            col = self._parse_color(cbox.get(), "#1f77b4")
            for eid in self._euler_paths[idx]:
                self.paint_edges.append((eid, col))
            self.redraw()

        tk.Button(win, text="Trace path", fg="black", bg="white", command=apply).pack(pady=6)

    def _undirected_connected_ignoring_isolated(self):
        used = set()
        _, edges = self._active_subgraph()
        for e in edges:
            used.add(e["u"])
            used.add(e["v"])
        if not used:
            return True
        nb = self._undirected_neighbors()
        start = next(iter(used))
        seen = {start}
        q = [start]
        while q:
            u = q.pop()
            for v in nb[u]:
                if v not in seen:
                    seen.add(v)
                    q.append(v)
        return used <= seen

    def _eulerian_paths(self):
        """Backtrack a limited list of undirected Eulerian trails (edge-id sequences)."""
        verts, edges = self._active_subgraph()
        if not edges or not self._undirected_connected_ignoring_isolated():
            return []
        deg = self._degree_map()
        odd = [i for i, d in deg.items() if d % 2 == 1]
        if len(odd) not in (0, 2):
            return []
        inc = {v["id"]: [] for v in verts}
        for e in edges:
            if e["u"] in inc:
                inc[e["u"]].append(e["id"])
            if e["u"] != e["v"] and e["v"] in inc:
                inc[e["v"]].append(e["id"])
        other = {}
        for e in edges:
            other[e["id"]] = (e["u"], e["v"])
        starts = odd if odd else list(inc)
        found = []

        def dfs(u, used, trail):
            if len(found) >= 80:
                return
            if len(trail) == len(edges):
                found.append(list(trail))
                return
            for eid in inc[u]:
                if eid in used:
                    continue
                a, b = other[eid]
                w = b if a == u else a
                used.add(eid)
                trail.append(eid)
                dfs(w, used, trail)
                trail.pop()
                used.remove(eid)

        for s in starts:
            dfs(s, set(), [])
            if len(found) >= 80:
                break
        return found

    def _an_color_vertices(self):
        verts, _ = self._active_subgraph()
        if not verts:
            messagebox.showinfo("Color Vertices", "No vertices in the current scope.")
            return
        win = tk.Toplevel(self)
        win.title("Color Vertices")
        win.configure(bg="white")
        tk.Label(
            win,
            text="Color Vertices",
            fg="black",
            bg="white",
            font=("Helvetica", 12, "bold"),
        ).pack(padx=12, pady=(10, 4))
        tk.Label(
            win,
            text="Minimum coloring uses as few colors as possible.\n"
            "Planar graphs need at most 4 colors (Four Color Theorem);\n"
            "this tool colors the graph you drew, planar or not.\n"
            "Fill is the vertex disk; the label stays visible.",
            fg="black",
            bg="white",
            justify="left",
        ).pack(padx=12, pady=4)
        mode = tk.StringVar(value="min")
        tk.Radiobutton(win, text="Minimum coloring", variable=mode, value="min",
                       fg="black", bg="white", selectcolor="white").pack(anchor="w", padx=12)
        tk.Radiobutton(win, text="Custom number of colors", variable=mode, value="custom",
                       fg="black", bg="white", selectcolor="white").pack(anchor="w", padx=12)
        row = tk.Frame(win, bg="white")
        row.pack(anchor="w", padx=12, pady=4)
        tk.Label(row, text="Custom k =", fg="black", bg="white").pack(side="left")
        kbox = tk.Entry(row, width=5, fg="black", bg="white")
        kbox.insert(0, "4")
        kbox.pack(side="left", padx=4)
        tk.Label(
            win,
            text="Colors in order (comma list). Extra names cycle if needed.",
            fg="black",
            bg="white",
        ).pack(anchor="w", padx=12)
        pbox = tk.Entry(win, width=40, fg="black", bg="white")
        pbox.insert(0, "red, blue, green, yellow, orange, purple")
        pbox.pack(padx=12, pady=4)

        def apply():
            names = [s.strip() for s in pbox.get().split(",") if s.strip()]
            palette = [self._parse_color(s, "#d62728") for s in names] or ["#d62728"]
            if mode.get() == "custom":
                try:
                    k = int(kbox.get().strip())
                except ValueError:
                    messagebox.showerror("Color Vertices", "k must be a whole number.", parent=win)
                    return
                coloring = self._color_graph(k)
                if coloring is None:
                    messagebox.showerror(
                        "Color Vertices",
                        f"This graph cannot be colored with {k} colors.",
                        parent=win,
                    )
                    return
            else:
                coloring = self._color_graph(None)
            if coloring is None:
                messagebox.showerror("Color Vertices", "Could not color this graph.", parent=win)
                return
            used = max(coloring.values()) + 1 if coloring else 0
            for v in verts:
                ci = coloring.get(v["id"], 0)
                v["fill"] = palette[ci % len(palette)]
            self.commit()
            self.redraw()
            messagebox.showinfo("Color Vertices", f"Used {used} colors.", parent=win)
            win.destroy()

        tk.Button(win, text="Apply coloring", fg="black", bg="white", command=apply).pack(pady=8)

    def _color_graph(self, kmax):
        """Proper vertex coloring of the active subgraph. kmax=None → fewest colors."""
        verts, edges = self._active_subgraph()
        ids = [v["id"] for v in verts]
        nb = {i: set() for i in ids}
        for e in edges:
            if e["u"] == e["v"]:
                continue
            if e["u"] in nb and e["v"] in nb:
                nb[e["u"]].add(e["v"])
                nb[e["v"]].add(e["u"])
        n = len(ids)
        if n == 0:
            return {}
        order = sorted(ids, key=lambda i: len(nb[i]), reverse=True)

        def greedy(kcap):
            col = {}
            for u in order:
                used = {col[v] for v in nb[u] if v in col}
                c = 0
                while c in used:
                    c += 1
                if kcap is not None and c >= kcap:
                    return None
                col[u] = c
            return col

        if kmax is not None:
            # backtrack if greedy fails and n is small
            g = greedy(kmax)
            if g is not None:
                return g
            if n > 14:
                return None
            col = {}

            def bt(i):
                if i == n:
                    return True
                u = order[i]
                used = {col[v] for v in nb[u] if v in col}
                for c in range(kmax):
                    if c in used:
                        continue
                    col[u] = c
                    if bt(i + 1):
                        return True
                    del col[u]
                return False

            return col if bt(0) else None

        g = greedy(None)
        chi_guess = max(g.values()) + 1 if g else 1
        if n > 14:
            return g
        for k in range(1, chi_guess + 1):
            got = self._color_graph(k)
            if got is not None:
                return got
        return g

    def _on_return(self, ev=None):
        w = self.focus_get()
        if w is not None and w.winfo_class() in ("Entry", "Text"):
            return
        if self.tool == "linegraph" or self.linegraph_armed:
            self._build_line_graph()

    def _linegraph_tool(self):
        verts, edges = self._active_subgraph()
        if self.selected_v or self.selected_e:
            self._build_line_graph()
            return
        self.linegraph_armed = True
        self.status.config(text="Line Graph: highlight a graph, then press Enter.")

    def _build_line_graph(self):
        self.linegraph_armed = False
        verts, edges = self._active_subgraph()
        if not self.selected_v and not self.selected_e:
            messagebox.showerror("Line Graph", "Highlight a graph first, then press Enter.")
            return
        if not edges:
            messagebox.showerror("Line Graph", "error")
            return
        try:
            pos = []
            for e in edges:
                u, w = self.v_by_id(e["u"]), self.v_by_id(e["v"])
                if not u or not w:
                    raise ValueError("error")
                pos.append(((u["x"] + w["x"]) / 2, (u["y"] + w["y"]) / 2))
            pairs = []
            for i, a in enumerate(edges):
                sa = {a["u"], a["v"]}
                for j in range(i + 1, len(edges)):
                    b = edges[j]
                    sb = {b["u"], b["v"]}
                    if sa & sb:
                        pairs.append((i, j))
            self._insert_named_graph(pos, pairs)
        except Exception:
            messagebox.showerror("Line Graph", "error")

    def _import_tree_dialog(self):
        win = tk.Toplevel(self)
        win.title("Import tree")
        win.configure(bg="white")
        fields = {}
        for name in ("Vertices", "Leaves", "maximum degree"):
            row = tk.Frame(win, bg="white")
            row.pack(anchor="w", padx=12, pady=4)
            tk.Label(row, text=name + "?", fg="black", bg="white").pack(side="left")
            e = tk.Entry(row, width=8, fg="black", bg="white")
            e.pack(side="left", padx=6)
            fields[name] = e
        rooted = tk.StringVar(value="unrooted")
        tk.Radiobutton(win, text="Rooted", variable=rooted, value="rooted",
                       fg="black", bg="white", selectcolor="white").pack(anchor="w", padx=12)
        tk.Radiobutton(win, text="Unrooted", variable=rooted, value="unrooted",
                       fg="black", bg="white", selectcolor="white").pack(anchor="w", padx=12)

        def go():
            raw = {k: fields[k].get().strip() for k in fields}
            if any(not raw[k] for k in raw):
                messagebox.showerror("Import tree", "Invalid selection", parent=win)
                return
            try:
                n, L, D = int(raw["Vertices"]), int(raw["Leaves"]), int(raw["maximum degree"])
            except ValueError:
                messagebox.showerror("Import tree", "Invalid selection", parent=win)
                return
            built = self._make_tree(n, L, D, rooted.get() == "rooted")
            if built is None:
                messagebox.showerror("Import tree", "Invalid selection", parent=win)
                return
            pos, ed, root = built
            self._insert_named_graph(pos, ed)
            if root is not None and self.vertices:
                rv = self.vertices[-n + root]
                extra = " R" if rv.get("label") else "R"
                rv["label"] = (rv.get("label") or "") + extra
            win.destroy()

        tk.Button(win, text="Import", fg="black", bg="white", command=go).pack(pady=8)

    def _make_tree(self, n, L, D, rooted):
        if n < 1 or L < 0 or D < 0:
            return None
        if n == 1:
            if L not in (0, 1):
                return None
            return ([(0.0, 0.0)], [], 0 if rooted else None)
        if n == 2:
            if L != 2 or D < 1:
                return None
            return ([(-GRID, 0), (GRID, 0)], [(0, 1)], 0 if rooted else None)
        if L < 2 or L > n - 1 or D < 2:
            return None
        internal = n - L
        remain = 2 * (n - 1) - L
        if remain < 2 * internal or remain > D * internal:
            return None
        degs = [1] * L + [2] * internal
        extra = remain - 2 * internal
        i = L
        while extra > 0 and i < n:
            room = D - degs[i]
            take = min(room, extra)
            degs[i] += take
            extra -= take
            i += 1
        if extra != 0:
            return None
        # connect as a tree with those degrees (greedy)
        nodes = list(range(n))
        leaves = [i for i in nodes if degs[i] == 1]
        active = [(degs[i], i) for i in nodes if degs[i] > 1]
        edges = []
        need = degs[:]
        # repeatedly attach a current leaf to a remaining internal
        pending = [i for i in nodes if need[i] == 1]
        internals = [i for i in nodes if need[i] >= 2]
        while pending and internals:
            leaf = pending.pop()
            internals.sort(key=lambda i: -need[i])
            parent = internals[0]
            edges.append((leaf, parent))
            need[leaf] -= 1
            need[parent] -= 1
            if need[parent] == 1:
                internals.pop(0)
                pending.append(parent)
            elif need[parent] <= 0:
                internals.pop(0)
        # leftover internals form a path
        left = [i for i in nodes if need[i] > 0]
        for a, b in zip(left, left[1:]):
            edges.append((a, b))
            need[a] -= 1
            need[b] -= 1
        if len(edges) != n - 1:
            return None
        if rooted:
            pos = []
            root = max(range(n), key=lambda i: degs[i])
            # layers by BFS from root
            adj = {i: [] for i in range(n)}
            for a, b in edges:
                adj[a].append(b)
                adj[b].append(a)
            layer = {root: 0}
            q = [root]
            while q:
                u = q.pop(0)
                for v in adj[u]:
                    if v not in layer:
                        layer[v] = layer[u] + 1
                        q.append(v)
            buckets = {}
            for i, lev in layer.items():
                buckets.setdefault(lev, []).append(i)
            xy = {}
            for lev, ids in buckets.items():
                for j, i in enumerate(ids):
                    xy[i] = ((j - (len(ids) - 1) / 2) * 1.6 * GRID, -lev * 1.6 * GRID)
            pos = [xy[i] for i in range(n)]
            return pos, edges, root
        pos, _ = self._cycle(max(n, 3))
        return pos[:n], edges, None

    def _an_tree_forest(self):
        win = tk.Toplevel(self)
        win.title("Tree or Forest?")
        win.configure(bg="white")
        tk.Button(win, text="Tree?", fg="black", bg="white",
                  command=lambda: self._report_tree(win, want_forest=False)).pack(padx=12, pady=6)
        tk.Button(win, text="Forest?", fg="black", bg="white",
                  command=lambda: self._report_tree(win, want_forest=True)).pack(padx=12, pady=6)

    def _report_tree(self, parent, want_forest):
        verts, edges = self._active_subgraph()
        n, m = len(verts), len(edges)
        nb = self._undirected_neighbors()
        ids = [v["id"] for v in verts]
        seen = set()
        comps = 0
        cyclic = False

        def dfs(u, p):
            nonlocal cyclic
            seen.add(u)
            for v in nb.get(u, []):
                if v == p:
                    continue
                if v in seen:
                    cyclic = True
                else:
                    dfs(v, u)

        for i in ids:
            if i not in seen:
                comps += 1
                dfs(i, None)
        is_forest = (not cyclic) and n >= 1
        is_tree = is_forest and comps == 1
        if want_forest:
            msg = "Yes" if is_forest else "No"
        else:
            msg = "Yes" if is_tree else "No"
        self._result_window("Tree or Forest?", msg)
        parent.destroy()

    def _an_walk(self):
        WalkWizard(self)

    def _paint_vertex_seq(self, seq, col):
        verts = list(seq)
        for a, b in zip(verts, verts[1:]):
            eid = self._edge_between(a, b)
            if eid is not None:
                self.paint_edges.append((eid, col))
        if len(verts) >= 3 and verts[0] == verts[-1]:
            eid = self._edge_between(verts[-2], verts[0])
            if eid is not None:
                self.paint_edges.append((eid, col))
        self.redraw()

    def _walk_inventory(self, kind):
        verts, edges = self._active_subgraph()
        nb = self._undirected_neighbors()
        ids = [v["id"] for v in verts]
        has_cycle = False
        if self._simple_cycles():
            has_cycle = bool(self._simple_cycles())
        if kind == "Walk":
            if has_cycle:
                return "There is no longest walk (a cycle can be repeated forever). How many walks is unbounded.", []
            # acyclic: walks = paths
            paths = self._all_simple_paths(nb, ids)
            paths = [p for p in paths if len(p) >= 2]
            return f"Graph is acyclic. Walks coincide with paths. Count in this listing: {len(paths)}.", self._diverse(paths)
        if kind == "Path":
            paths = [p for p in self._all_simple_paths(nb, ids) if len(p) >= 2]
            paths = self._unique_undirected(paths)
            if not paths:
                return "No paths of length ≥ 1.", []
            long = max(paths, key=len)
            short = min(paths, key=len)
            msg = (
                f"How many distinct simple paths: {len(paths)}.\n"
                f"Longest path length (edges): {len(long)-1}.\n"
                f"Shortest path length (edges): {len(short)-1}."
            )
            return msg, self._diverse(paths)
        if kind == "Trail":
            trails = self._all_trails(edges, ids)
            trails = [t for t in trails if len(t) >= 2]
            if not trails:
                return "No trails of length ≥ 1. On a large graph there can be very many trails.", []
            msg = (
                f"Sample of trails built from the highlight. Large graphs have many trails.\n"
                f"Listed {len(trails)} trails in this inventory."
            )
            return msg, self._diverse(trails)
        if kind in ("Cycle", "Circuit"):
            by = self._simple_cycles() or {}
            cycs = []
            for L, lst in by.items():
                for c in lst:
                    cycs.append(list(c) + [c[0]])
            if not cycs:
                return f"No {kind.lower()}s.", []
            long = max(cycs, key=len)
            short = min(cycs, key=len)
            msg = (
                f"How many distinct {kind.lower()}s: {len(cycs)}.\n"
                f"Longest uses {len(long)-1} edges.\n"
                f"Shortest uses {len(short)-1} edges."
            )
            return msg, cycs
        return "Unknown.", []

    def _unique_undirected(self, paths):
        seen, out = set(), []
        for p in paths:
            key = tuple(p) if p <= p[::-1] else tuple(p[::-1])
            if key not in seen:
                seen.add(key)
                out.append(list(p))
        return out

    def _diverse(self, seqs):
        if not seqs:
            return []
        seqs = sorted(seqs, key=lambda s: (-len(s), tuple(s)))
        # spread across the list so the first 10 are unlike each other
        if len(seqs) <= 10:
            return seqs
        out, used = [], set()
        step = max(1, len(seqs) // 10)
        i = 0
        while len(out) < len(seqs):
            if i not in used:
                out.append(seqs[i])
                used.add(i)
            i = (i + step) % len(seqs)
            if len(used) == len(seqs):
                break
        return out

    def _all_simple_paths(self, nb, ids):
        found = []

        def dfs(path, seen):
            found.append(tuple(path))
            for v in nb.get(path[-1], []):
                if v not in seen:
                    seen.add(v)
                    path.append(v)
                    dfs(path, seen)
                    path.pop()
                    seen.remove(v)

        for s in ids:
            dfs([s], {s})
        return [list(p) for p in found]

    def _all_trails(self, edges, ids):
        inc = {i: [] for i in ids}
        for e in edges:
            if e["u"] in inc:
                inc[e["u"]].append(e["id"])
            if e["v"] != e["u"] and e["v"] in inc:
                inc[e["v"]].append(e["id"])
        other = {e["id"]: (e["u"], e["v"]) for e in edges}
        found = []

        def dfs(u, used, verts):
            found.append(list(verts))
            for eid in inc.get(u, []):
                if eid in used:
                    continue
                a, b = other[eid]
                w = b if a == u else a
                used.add(eid)
                verts.append(w)
                dfs(w, used, verts)
                verts.pop()
                used.remove(eid)

        for s in ids:
            dfs(s, set(), [s])
        return found

    def _an_metrics(self):
        win = tk.Toplevel(self)
        win.title("Metrics")
        win.configure(bg="white")
        opts = [
            ("Eccentricity", "ecc"),
            ("Distance", "dist"),
            ("Diameter", "diam"),
            ("Radius", "rad"),
            ("Center", "ctr"),
            ("Wiener index", "wien"),
            ("Present All", "all"),
        ]
        for lab, key in opts:
            tk.Button(
                win, text=lab, fg="black", bg="white",
                command=lambda k=key, w=win: self._metrics_run(k, w),
            ).pack(fill="x", padx=12, pady=3)

    def _graph_distances(self):
        verts, _ = self._active_subgraph()
        nb = self._undirected_neighbors()
        ids = [v["id"] for v in verts]
        dist = {i: {j: None for j in ids} for i in ids}
        for s in ids:
            dist[s][s] = 0
            q = [s]
            while q:
                u = q.pop(0)
                for v in nb.get(u, []):
                    if dist[s][v] is None:
                        dist[s][v] = dist[s][u] + 1
                        q.append(v)
        return dist, ids

    def _metrics_run(self, key, parent=None):
        dist, ids = self._graph_distances()
        if not ids:
            messagebox.showinfo("Metrics", "No vertices in the current scope.")
            return
        finite = {i: [dist[i][j] for j in ids if dist[i][j] is not None] for i in ids}
        ecc = {i: (max(finite[i]) if finite[i] else 0) for i in ids}
        diam = max(ecc.values()) if ecc else 0
        rad = min(ecc.values()) if ecc else 0
        center = [i for i in ids if ecc[i] == rad]
        wien = 0
        for a, i in enumerate(ids):
            for j in ids[a + 1 :]:
                if dist[i][j] is not None:
                    wien += dist[i][j]
        lines = []
        if key in ("ecc", "all"):
            self.ecc_on = True
            self.ecc_map = {i: ecc[i] for i in ids}
            for i in ids:
                lines.append(f"ϵ({self._vlabel(self.v_by_id(i))}) = {ecc[i]}")
        if key == "dist":
            if len(self.selected_v) != 2:
                messagebox.showinfo(
                    "Distance",
                    "Shift-click exactly two vertices, then choose Distance again.",
                )
                return
            u, v = list(self.selected_v)
            d = dist.get(u, {}).get(v)
            lu, lv = self._vlabel(self.v_by_id(u)), self._vlabel(self.v_by_id(v))
            lines.append(f"d_G({lu}, {lv}) = {d if d is not None else '∞'}")
        if key in ("diam", "all"):
            lines.append(f"diam G = {diam}")
        if key in ("rad", "all"):
            lines.append(f"rad G = {rad}")
        if key in ("ctr", "all"):
            names = ", ".join(self._vlabel(self.v_by_id(i)) for i in center)
            lines.append(f"Center = {{{names}}}")
        if key in ("wien", "all"):
            lines.append(f"Wiener index W(G) = {wien}")
        text = "\n".join(lines)
        self.metric_hud_text = text
        if hasattr(self, "hud"):
            self.hud.config(text=text)
        self.redraw()
        self._result_window("Metrics", text)

    def _an_subgraph(self):
        win = tk.Toplevel(self)
        win.title("Form Subgraph")
        win.configure(bg="white")
        tk.Button(win, text="Generate complement", fg="black", bg="white",
                  command=lambda: (self._make_complement(), win.destroy())).pack(padx=12, pady=6)
        tk.Button(win, text="Generate spanning tree", fg="black", bg="white",
                  command=lambda: (self._make_spanning(), win.destroy())).pack(padx=12, pady=6)

    def _make_complement(self):
        verts, edges = self._active_subgraph()
        ids = [v["id"] for v in verts]
        present = set()
        for e in edges:
            if e["u"] != e["v"]:
                present.add(tuple(sorted((e["u"], e["v"]))))
        idx = {vid: i for i, vid in enumerate(ids)}
        pos = [(self.v_by_id(i)["x"], self.v_by_id(i)["y"]) for i in ids]
        pairs = []
        for a in range(len(ids)):
            for b in range(a + 1, len(ids)):
                if tuple(sorted((ids[a], ids[b]))) not in present:
                    pairs.append((a, b))
        self._insert_named_graph(pos, pairs)

    def _make_spanning(self):
        verts, _ = self._active_subgraph()
        nb = self._undirected_neighbors()
        ids = [v["id"] for v in verts]
        seen = set()
        pairs = []
        idx = {vid: i for i, vid in enumerate(ids)}
        for s in ids:
            if s in seen:
                continue
            seen.add(s)
            q = [s]
            while q:
                u = q.pop(0)
                for v in nb.get(u, []):
                    if v not in seen:
                        seen.add(v)
                        pairs.append((idx[u], idx[v]))
                        q.append(v)
        pos = [(self.v_by_id(i)["x"], self.v_by_id(i)["y"]) for i in ids]
        self._insert_named_graph(pos, pairs)

    def _overlay_items(self):
        items = []
        for t in self.texts:
            clip = t["text"][:24] + ("…" if len(t["text"]) > 24 else "")
            items.append(("text", t["id"], f"Text box: {clip}"))
        for d in self.drawings:
            kind = d.get("kind")
            name = {
                "stroke": "Freehand drawing",
                "vhl": "Vertex highlighting",
                "ehl": "Edge highlighting",
            }.get(kind, "Drawing")
            extra = ""
            if kind == "vhl":
                extra = " " + self._vlabel(self.v_by_id(d.get("vid")))
            if kind == "ehl":
                e = next((e for e in self.edges if e["id"] == d.get("eid")), None)
                if e:
                    extra = f" {self._vlabel(self.v_by_id(e['u']))}–{self._vlabel(self.v_by_id(e['v']))}"
            items.append(("draw", d["id"], name + extra))
        for eid, _col in self.paint_edges:
            e = next((e for e in self.edges if e["id"] == eid), None)
            if e:
                lab = f"Path highlighting {self._vlabel(self.v_by_id(e['u']))}–{self._vlabel(self.v_by_id(e['v']))}"
            else:
                lab = "Path highlighting"
            items.append(("paint_e", eid, lab))
        for vid, _col in self.paint_verts:
            items.append(("paint_v", vid, f"Vertex highlight {self._vlabel(self.v_by_id(vid))}"))
        for vid in self.yellow_v:
            items.append(("yellow", vid, f"Yellow trace {self._vlabel(self.v_by_id(vid))}"))
        if self.ecc_on:
            items.append(("ecc", 0, "Eccentricity values"))
        if self.metric_hud_text:
            items.append(("hud", 0, "Metrics overlay"))
        for v in self.vertices:
            if v.get("fill"):
                items.append(("fill", v["id"], f"Vertex fill {self._vlabel(v)}"))
        return items

    def _edit_overlays(self):
        win = tk.Toplevel(self)
        win.title("Edit Overlays")
        win.configure(bg="white")
        items = self._overlay_items()
        if not items:
            tk.Label(win, text="No overlays.", fg="black", bg="white").pack(padx=12, pady=12)
            return
        tk.Label(
            win,
            text="Toggle overlays. Selected items glow red on the board.",
            fg="black",
            bg="white",
        ).pack(anchor="w", padx=12, pady=(10, 4))
        vars_ = []
        self.overlay_sel = set()

        def toggle(i):
            key = (items[i][0], items[i][1])
            if vars_[i].get():
                self.overlay_sel.add(key)
            else:
                self.overlay_sel.discard(key)
            self.redraw()

        for i, (_k, _ident, lab) in enumerate(items):
            var = tk.IntVar(value=0)
            vars_.append(var)
            tk.Checkbutton(
                win,
                text=lab,
                variable=var,
                fg="black",
                bg="white",
                selectcolor="white",
                command=lambda i=i: toggle(i),
            ).pack(anchor="w", padx=12)

        def delete():
            kill = set(self.overlay_sel)
            self.texts = [t for t in self.texts if ("text", t["id"]) not in kill]
            self.drawings = [d for d in self.drawings if ("draw", d["id"]) not in kill]
            self.paint_edges = [p for p in self.paint_edges if ("paint_e", p[0]) not in kill]
            self.paint_verts = [p for p in self.paint_verts if ("paint_v", p[0]) not in kill]
            self.yellow_v = {v for v in self.yellow_v if ("yellow", v) not in kill}
            if ("ecc", 0) in kill:
                self.ecc_on = False
                self.ecc_map = {}
            if ("hud", 0) in kill:
                self.metric_hud_text = ""
                self.hud.config(text="")
            for v in self.vertices:
                if ("fill", v["id"]) in kill:
                    v["fill"] = None
            self.overlay_sel.clear()
            self.commit()
            self.redraw()
            win.destroy()

        def on_close():
            self.overlay_sel.clear()
            self.redraw()
            win.destroy()

        tk.Button(win, text="Delete selected overlays", fg="black", bg="white", command=delete).pack(pady=8)
        win.protocol("WM_DELETE_WINDOW", on_close)

    def _draw_overlay_preview(self):
        if not self.overlay_sel:
            return
        red = "#e10600"
        for kind, ident in self.overlay_sel:
            if kind == "paint_e":
                e = next((e for e in self.edges if e["id"] == ident), None)
                if e:
                    self._draw_edge_colored(e, red)
            elif kind in ("paint_v", "yellow", "fill"):
                p = self.v_by_id(ident)
                if p:
                    x, y = self.to_screen(p["x"], p["y"])
                    self.canvas.create_oval(
                        x - VERTEX_R - 6, y - VERTEX_R - 6,
                        x + VERTEX_R + 6, y + VERTEX_R + 6,
                        outline=red, width=3,
                    )
            elif kind == "draw":
                d = next((d for d in self.drawings if d["id"] == ident), None)
                if not d:
                    continue
                if d.get("kind") == "stroke":
                    pts = d.get("points") or []
                    if len(pts) >= 2:
                        flat = []
                        for x, y in pts:
                            sx, sy = self.to_screen(x, y)
                            flat.extend([sx, sy])
                        self.canvas.create_line(*flat, fill=red, width=4, smooth=True)
                elif d.get("kind") == "vhl":
                    p = self.v_by_id(d.get("vid"))
                    if p:
                        x, y = self.to_screen(p["x"], p["y"])
                        self.canvas.create_oval(
                            x - VERTEX_R - 7, y - VERTEX_R - 7,
                            x + VERTEX_R + 7, y + VERTEX_R + 7,
                            outline=red, width=3,
                        )
                elif d.get("kind") == "ehl":
                    e = next((e for e in self.edges if e["id"] == d.get("eid")), None)
                    if e:
                        self._draw_edge_colored(e, red)
            elif kind == "text":
                t = next((t for t in self.texts if t["id"] == ident), None)
                if t:
                    self._text_defaults(t)
                    x0, y0, x1, y1 = self._text_screen_rect(t)
                    self.canvas.create_rectangle(x0, y0, x1, y1, outline=red, width=3)
            elif kind == "ecc":
                for v in self.vertices:
                    if v["id"] in self.ecc_map:
                        x, y = self.to_screen(v["x"], v["y"])
                        self.canvas.create_text(
                            x + VERTEX_R + 16, y - VERTEX_R,
                            text=f"ϵ={self.ecc_map[v['id']]}",
                            fill=red, font=("Helvetica", 9, "bold"),
                        )

    def _arrange_dialog(self):
        win = tk.Toplevel(self)
        win.title("Arrange")
        win.configure(bg="white")
        tk.Label(win, text="Arrange", fg="black", bg="white", font=("Helvetica", 12, "bold")).pack(
            padx=12, pady=(10, 4)
        )
        box = tk.LabelFrame(win, text="Arrange tree by", fg="black", bg="white")
        box.pack(fill="x", padx=12, pady=6)
        deg = tk.StringVar(value="high")
        tk.Radiobutton(box, text="Highest degree on top", variable=deg, value="high",
                       fg="black", bg="white", selectcolor="white").pack(anchor="w")
        tk.Radiobutton(box, text="Lowest degree on top", variable=deg, value="low",
                       fg="black", bg="white", selectcolor="white").pack(anchor="w")
        rooted = tk.StringVar(value="rooted")
        tk.Radiobutton(box, text="Rooted", variable=rooted, value="rooted",
                       fg="black", bg="white", selectcolor="white").pack(anchor="w")
        tk.Radiobutton(box, text="Unrooted", variable=rooted, value="unrooted",
                       fg="black", bg="white", selectcolor="white").pack(anchor="w")

        def go():
            if self._arrange_tree(deg.get() == "high", rooted.get() == "rooted"):
                win.destroy()

        tk.Button(win, text="Arrange", fg="black", bg="white", command=go).pack(pady=8)

    def _arrange_tree(self, high_on_top, rooted):
        verts, edges = self._active_subgraph()
        if not verts:
            messagebox.showerror("Arrange", "Highlight a tree first.")
            return False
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
        if cyclic or comps != 1:
            messagebox.showerror("Arrange", "The highlight must be a single tree.")
            return False
        deg = {i: len(nb.get(i, [])) for i in ids}
        root = (max if high_on_top else min)(ids, key=lambda i: (deg[i], i))
        layer, parent = {root: 0}, {root: None}
        q = [root]
        while q:
            u = q.pop(0)
            kids = [w for w in nb.get(u, []) if w not in layer]
            kids.sort(key=lambda w: (-deg[w], w) if high_on_top else (deg[w], w))
            for w in kids:
                parent[w] = u
                layer[w] = layer[u] + 1
                q.append(w)
        buckets = {}
        for i, lev in layer.items():
            buckets.setdefault(lev, []).append(i)
        cx = sum(self.v_by_id(i)["x"] for i in ids) / len(ids)
        cy = sum(self.v_by_id(i)["y"] for i in ids) / len(ids)
        maxlev = max(layer.values()) if layer else 0
        newpos = {}
        for lev, group in buckets.items():
            for j, i in enumerate(group):
                newpos[i] = (
                    cx + (j - (len(group) - 1) / 2) * 1.7 * GRID,
                    cy + (maxlev / 2 - lev) * 1.7 * GRID,
                )
        for i, (x, y) in newpos.items():
            v = self.v_by_id(i)
            v["x"], v["y"] = x, y
        if rooted:
            rv = self.v_by_id(root)
            lab = (rv.get("label") or "").replace(" R", "").strip()
            rv["label"] = (lab + " R").strip() if lab else "R"
        self.commit()
        self.redraw()
        return True

    def _physics_dialog(self):
        verts, edges = self._active_subgraph()
        if not verts:
            messagebox.showinfo("Simulated physics", "Highlight a graph first.")
            self.tool = "mouse"
            return
        self.physics_scope = {v["id"] for v in verts}
        self.physics_pinned = set()
        self.physics_vel = {v["id"]: (0.0, 0.0) for v in verts}
        self.physics_rest = []
        for e in edges:
            u, w = self.v_by_id(e["u"]), self.v_by_id(e["v"])
            if not u or not w:
                continue
            L = math.hypot(w["x"] - u["x"], w["y"] - u["y"]) or GRID
            self.physics_rest.append((e["u"], e["v"], L))
        win = tk.Toplevel(self)
        win.title("Gravity")
        win.configure(bg="white")
        tk.Label(win, text="Gravity strength", fg="black", bg="white").pack(padx=12, pady=(8, 2))
        sl = tk.Scale(win, from_=0, to=20, orient="horizontal", bg="white", fg="black")
        sl.set(int(self.physics_g))
        sl.pack(fill="x", padx=12)

        def slide(_=None):
            self.physics_g = float(sl.get())

        sl.configure(command=slide)
        tk.Label(
            win,
            text="Click-drag a vertex to pin it (red).\nShift-click more vertices to pin a group.\nPinned vertices ignore gravity.",
            fg="black",
            bg="white",
            justify="left",
        ).pack(padx=12, pady=6)
        tk.Button(win, text="Stop physics", fg="black", bg="white",
                  command=lambda: (self._stop_physics(), win.destroy())).pack(pady=6)

    def _physics_down(self, sx, sy, vid, ev):
        if vid is None or vid not in self.physics_scope:
            return
        if ev.state & 0x0001:
            if vid in self.physics_pinned:
                self.physics_pinned.discard(vid)
            else:
                self.physics_pinned.add(vid)
        else:
            self.physics_pinned.add(vid)
        if not self.physics_on:
            self.physics_on = True
            self._physics_tick()
        origins = {}
        for pid in self.physics_pinned:
            p = self.v_by_id(pid)
            if p:
                origins[pid] = (p["x"], p["y"])
        self.drag = ("phys", sx, sy, origins)
        self.redraw()

    def _physics_tick(self):
        if not self.physics_on:
            self.physics_job = None
            return
        g = self.physics_g
        dt = 0.35
        for vid in list(self.physics_scope):
            if vid in self.physics_pinned:
                continue
            v = self.v_by_id(vid)
            if not v:
                continue
            vx, vy = self.physics_vel.get(vid, (0.0, 0.0))
            vy -= g * 0.35
            vx *= 0.92
            vy *= 0.92
            v["x"] += vx * dt
            v["y"] += vy * dt
            self.physics_vel[vid] = (vx, vy)
        for _ in range(12):
            for u, w, L in self.physics_rest:
                a, b = self.v_by_id(u), self.v_by_id(w)
                if not a or not b:
                    continue
                dx, dy = b["x"] - a["x"], b["y"] - a["y"]
                dist = math.hypot(dx, dy) or 1e-6
                diff = (dist - L) / dist
                pa = u not in self.physics_pinned
                pb = w not in self.physics_pinned
                if not pa and not pb:
                    continue
                if pa and pb:
                    a["x"] += dx * diff * 0.5
                    a["y"] += dy * diff * 0.5
                    b["x"] -= dx * diff * 0.5
                    b["y"] -= dy * diff * 0.5
                elif pa:
                    a["x"] += dx * diff
                    a["y"] += dy * diff
                else:
                    b["x"] -= dx * diff
                    b["y"] -= dy * diff
        self.redraw()
        self.physics_job = self.after(16, self._physics_tick)

    def _stop_physics(self):
        self.physics_on = False
        if self.physics_job is not None:
            try:
                self.after_cancel(self.physics_job)
            except Exception:
                pass
        self.physics_job = None
        self.physics_pinned.clear()
        self.redraw()

    def convert_graph_dialog(self):
        win = tk.Toplevel(self)
        win.title("Convert Graph")
        win.configure(bg="white")
        tk.Label(win, text="Convert Graph", fg="black", bg="white",
                 font=("Helvetica", 12, "bold")).pack(padx=12, pady=(10, 6))
        tk.Button(win, text="Convert graph to matrix", fg="black", bg="white",
                  command=lambda: (win.destroy(), self.convert_matrix())).pack(fill="x", padx=12, pady=3)
        tk.Button(win, text="Prüfer sequence", fg="black", bg="white",
                  command=lambda: (win.destroy(), self._prufer_dialog())).pack(fill="x", padx=12, pady=3)

    def _prufer_dialog(self):
        win = tk.Toplevel(self)
        win.title("Prüfer sequence")
        win.configure(bg="white")
        tk.Button(win, text="Graph to sequence", fg="black", bg="white",
                  command=lambda: (win.destroy(), self._prufer_from_graph())).pack(fill="x", padx=12, pady=6)
        tk.Button(win, text="Sequence to graph", fg="black", bg="white",
                  command=lambda: (win.destroy(), self._prufer_to_graph())).pack(fill="x", padx=12, pady=6)

    def _prufer_from_graph(self):
        verts, edges = self._active_subgraph()
        if not self.selected_v and not self.selected_e:
            messagebox.showerror("Prüfer sequence", "Highlight a tree first.")
            return
        ids = [v["id"] for v in verts]
        nb = {i: set() for i in ids}
        for e in edges:
            if e["u"] != e["v"] and e["u"] in nb and e["v"] in nb:
                nb[e["u"]].add(e["v"])
                nb[e["v"]].add(e["u"])
        if len(ids) < 2:
            messagebox.showerror("Prüfer sequence", "Need at least two vertices.")
            return
        if sum(len(s) for s in nb.values()) // 2 != len(ids) - 1:
            messagebox.showerror("Prüfer sequence", "The highlight must be a tree.")
            return
        labels = {i: self._vlabel(self.v_by_id(i)) for i in ids}

        def leaf_key(i):
            lab = labels[i]
            try:
                return (0, int(lab.split()[0]))
            except ValueError:
                return (1, lab)

        adj = {i: set(nb[i]) for i in ids}
        remaining = set(ids)
        code = []
        while len(remaining) > 2:
            leaves = [i for i in remaining if len(adj[i]) == 1]
            if not leaves:
                messagebox.showerror("Prüfer sequence", "The highlight must be a tree.")
                return
            leaf = min(leaves, key=leaf_key)
            nbr = next(iter(adj[leaf]))
            code.append(labels[nbr])
            adj[nbr].discard(leaf)
            adj[leaf].clear()
            remaining.remove(leaf)
        text = "P={" + ",".join(str(x) for x in code) + "}"
        xs = [self.v_by_id(i)["x"] for i in ids]
        ys = [self.v_by_id(i)["y"] for i in ids]
        wx, wy = max(xs) + 1.4 * GRID, sum(ys) / len(ys)
        self.texts.append(
            {
                "id": self.next_tid,
                "x": wx,
                "y": wy,
                "text": text,
                "size": 12 / max(self.zoom, 0.05),
                "w": 5 * GRID,
                "h": 1.2 * GRID,
            }
        )
        self.next_tid += 1
        self.commit()
        self.redraw()

    def _prufer_to_graph(self):
        raw = simpledialog.askstring(
            "Prüfer sequence",
            "Enter a sequence, e.g. 2,2,1 or 2 2 1",
            parent=self,
        )
        if raw is None or not raw.strip():
            return
        parts = [p.strip() for p in raw.replace("{", "").replace("}", "").replace("P=", "").replace(",", " ").split() if p.strip()]
        if not parts:
            messagebox.showerror("Prüfer sequence", "Invalid selection")
            return
        n = len(parts) + 2
        labels = [str(i) for i in range(1, n + 1)]
        code = []
        for p in parts:
            if p not in labels:
                try:
                    if 1 <= int(p) <= n:
                        code.append(str(int(p)))
                        continue
                except ValueError:
                    pass
                messagebox.showerror("Prüfer sequence", "Invalid selection")
                return
            code.append(p)
        deg = {lab: 1 for lab in labels}
        for a in code:
            deg[a] += 1
        edges = []
        live = set(labels)
        for a in code:
            leaf = min((x for x in live if deg[x] == 1), key=lambda x: int(x))
            edges.append((labels.index(leaf), labels.index(a)))
            deg[leaf] -= 1
            deg[a] -= 1
            live.discard(leaf)
        left = sorted(live, key=lambda x: int(x))
        if len(left) == 2:
            edges.append((labels.index(left[0]), labels.index(left[1])))
        pos, _ = self._cycle(max(n, 3))
        self._insert_named_graph(pos[:n], edges)

    # ----- matrix / files -----
    def convert_matrix(self):
        verts, edges = self._active_subgraph()
        if not verts:
            messagebox.showinfo("Empty", "Place at least one vertex.")
            return
        if any(not v["label"] for v in verts):
            messagebox.showerror(
                "Unlabeled vertices",
                "Every vertex in the current scope needs a unique label before converting.",
            )
            return
        names = [v["label"] for v in verts]
        if len(names) != len(set(names)):
            messagebox.showerror("Duplicate labels", "Vertex labels must be unique.")
            return
        order = list(verts)
        names = [v["label"] for v in order]
        index = {v["id"]: i for i, v in enumerate(order)}
        n = len(order)
        cells = [[[] for _ in range(n)] for _ in range(n)]
        for e in edges:
            w = self.edge_weight_display(e)
            i, j = index[e["u"]], index[e["v"]]
            cells[i][j].append(w)
            if not e["directed"] and i != j:
                cells[j][i].append(w)
        grid = [[format_sum(cells[i][j]) for j in range(n)] for i in range(n)]
        lines = [
            "# Adjacency matrix",
            "# Row/column order: " + ", ".join(names),
            "# Undirected edges appear in both A[i,j] and A[j,i].",
            "# Directed edges appear only from tail to head.",
            "# Multi-edges: weights in a cell are summed.",
            "# " + self._scope_note(),
            "# Cosmetics (text boxes, freehand, highlight strokes, vertex fill) are ignored.",
            "",
        ]
        width = max(6, max(len(x) for row in grid for x in row) + 1)
        pad = max(len(s) for s in names)
        lines.append(" " * (pad + 3) + " ".join(f"{s:>{width}}" for s in names))
        for name, row in zip(names, grid):
            body = " ".join(f"{x:>{width}}" for x in row)
            lines.append(f"{name:>{pad}}  [{body} ]")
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
        with open(path, "w", encoding="utf-8") as f:
            json.dump(self.snapshot(), f, indent=2)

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

    def visualize_matrix_dialog(self):
        win = tk.Toplevel(self)
        win.title("Input Stacked Matrix Form")
        win.configure(bg="white")
        try:
            win.tk_setPalette(background="white", foreground="black")
        except tk.TclError:
            pass
        win.transient(self)
        win.grab_set()

        tk.Label(
            win,
            text="Input Stacked Matrix Form",
            fg="black",
            bg="white",
            font=("Helvetica", 12, "bold"),
        ).pack(anchor="w", padx=12, pady=(12, 6))
        tk.Label(
            win,
            text="Paste the stacked adjacency matrix from Convert Graph to Matrix.\n"
            "Then pick exactly one matrix type to compute and visualize.",
            fg="black",
            bg="white",
            justify="left",
        ).pack(anchor="w", padx=12)

        kinds = tk.LabelFrame(
            win, text="Matrix type (choose one)", fg="black", bg="white", labelanchor="nw"
        )
        kinds.pack(fill="x", padx=12, pady=8)
        choice = tk.StringVar(value="A")
        options = [
            ("A", "Adjacency matrix (A)"),
            ("D", "Degree matrix (D)"),
            ("L", "Laplacian (L)"),
            ("Q", "Signless Laplacian (Q)"),
            ("NL", "Normalized Laplacian (NL)"),
            ("P", "Random-walk (P)"),
            ("S", "Seidel matrix (S)"),
        ]
        for val, lab in options:
            tk.Radiobutton(
                kinds,
                text=lab,
                variable=choice,
                value=val,
                fg="black",
                bg="white",
                activeforeground="black",
                activebackground="white",
                selectcolor="white",
                highlightthickness=0,
                anchor="w",
            ).pack(fill="x", padx=8, pady=1)

        text = tk.Text(
            win,
            width=56,
            height=12,
            fg="black",
            bg="white",
            insertbackground="black",
            wrap="none",
            relief="solid",
            bd=2,
            highlightthickness=2,
            highlightbackground="black",
            highlightcolor="black",
        )
        text.pack(fill="both", expand=True, padx=12, pady=8)
        text.focus_set()

        bar = tk.Frame(win, bg="white")
        bar.pack(fill="x", padx=12, pady=(0, 12))

        def cancel():
            win.destroy()

        def visualize():
            kind = choice.get()
            if kind not in {"A", "D", "L", "Q", "NL", "P", "S"}:
                messagebox.showerror("Select a type", "Pick exactly one matrix type.", parent=win)
                return
            raw = text.get("1.0", "end")
            try:
                stacked = self._parse_stacked_matrix(raw)
                derived, title = self._derive_matrix(stacked, kind)
            except ValueError as exc:
                messagebox.showerror("Could not build matrix", str(exc), parent=win)
                return
            path = self._write_matrix_view(derived, title)
            win.destroy()
            self._open_file(path)

        tk.Button(bar, text="Cancel", fg="black", bg="white", command=cancel).pack(
            side="right", padx=4
        )
        tk.Button(bar, text="Visualize", fg="black", bg="white", command=visualize).pack(
            side="right"
        )

    @staticmethod
    def _parse_stacked_matrix(raw):
        rows = []
        for line in raw.splitlines():
            s = line.strip()
            if "[" not in s:
                continue
            inner = s[s.find("[") + 1 :]
            if "]" in inner:
                inner = inner[: inner.rfind("]")]
            parts = inner.replace(",", " ").split()
            if parts:
                rows.append(parts)
        if not rows:
            raise ValueError("No stacked rows like [ 0  1  0 ] were found.")
        n = len(rows[0])
        if any(len(r) != n for r in rows):
            raise ValueError("Every row must have the same number of entries.")
        if len(rows) != n:
            raise ValueError("The matrix must be square (same number of rows and columns).")
        return rows

    @staticmethod
    def _fmt_entry(val):
        if isinstance(val, (int, float)):
            if abs(val - round(val)) < 1e-10:
                return str(int(round(val)))
            return f"{val:.4g}"
        return str(val)

    def _derive_matrix(self, stacked, kind):
        titles = {
            "A": "Adjacency matrix (A)",
            "D": "Degree matrix (D)",
            "L": "Laplacian (L = D − A)",
            "Q": "Signless Laplacian (Q = D + A)",
            "NL": "Normalized Laplacian (NL)",
            "P": "Random-walk matrix (P)",
            "S": "Seidel matrix (S)",
        }
        if kind == "A":
            return [[self._fmt_entry(x) for x in row] for row in stacked], titles[kind]

        A = []
        for row in stacked:
            line = []
            for x in row:
                n = parse_num(x)
                if n is None:
                    raise ValueError(
                        "D, L, Q, NL, P, and S need a numeric adjacency matrix.\n"
                        f"This entry is not a number: {x}"
                    )
                line.append(n)
            A.append(line)
        n = len(A)
        deg = [sum(A[i]) for i in range(n)]

        if kind == "D":
            M = [[deg[i] if i == j else 0.0 for j in range(n)] for i in range(n)]
        elif kind == "L":
            M = [[(deg[i] if i == j else 0.0) - A[i][j] for j in range(n)] for i in range(n)]
        elif kind == "Q":
            M = [[(deg[i] if i == j else 0.0) + A[i][j] for j in range(n)] for i in range(n)]
        elif kind == "NL":
            M = [[0.0] * n for _ in range(n)]
            for i in range(n):
                for j in range(n):
                    if deg[i] == 0 or deg[j] == 0:
                        M[i][j] = 1.0 if i == j else 0.0
                    else:
                        M[i][j] = (1.0 if i == j else 0.0) - A[i][j] / math.sqrt(deg[i] * deg[j])
        elif kind == "P":
            M = []
            for i in range(n):
                if deg[i] == 0:
                    M.append([1.0 if i == j else 0.0 for j in range(n)])
                else:
                    M.append([A[i][j] / deg[i] for j in range(n)])
        elif kind == "S":
            M = []
            for i in range(n):
                row = []
                for j in range(n):
                    if i == j:
                        row.append(0.0)
                    elif A[i][j] != 0:
                        row.append(-1.0)
                    else:
                        row.append(1.0)
                M.append(row)
        else:
            raise ValueError("Unknown matrix type.")
        return [[self._fmt_entry(x) for x in row] for row in M], titles[kind]

    def _write_matrix_view(self, matrix, title="Matrix"):
        n = len(matrix)
        names = [str(i + 1) for i in range(n)]
        # circle in xy, small z ripple so the figure is not flat
        xs, ys, zs = [], [], []
        for i in range(n):
            ang = 2 * math.pi * i / max(n, 1)
            xs.append(math.cos(ang))
            ys.append(math.sin(ang))
            zs.append(0.22 * math.sin(2 * ang))
        node_x = ",".join(f"{v:.5f}" for v in xs)
        node_y = ",".join(f"{v:.5f}" for v in ys)
        node_z = ",".join(f"{v:.5f}" for v in zs)
        labels = ",".join(repr(s) for s in names)

        edge_traces = []
        for i in range(n):
            for j in range(n):
                val = matrix[i][j]
                if val in ("0", "0.0", "0.00"):
                    continue
                if i > j and matrix[j][i] == val:
                    # draw undirected pair once
                    continue
                edge_traces.append(
                    {
                        "x": [xs[i], xs[j]],
                        "y": [ys[i], ys[j]],
                        "z": [zs[i], zs[j]],
                        "w": val,
                    }
                )

        traces_js = []
        traces_js.append(
            f"""{{
              type: 'scatter3d',
              mode: 'markers+text',
              x: [{node_x}],
              y: [{node_y}],
              z: [{node_z}],
              text: [{labels}],
              textposition: 'top center',
              marker: {{size: 8, color: '#1f3b57'}},
              textfont: {{color: '#000000'}},
              name: 'vertices'
            }}"""
        )
        for e in edge_traces:
            traces_js.append(
                f"""{{
              type: 'scatter3d',
              mode: 'lines+text',
              x: [{e['x'][0]:.5f}, {e['x'][1]:.5f}],
              y: [{e['y'][0]:.5f}, {e['y'][1]:.5f}],
              z: [{e['z'][0]:.5f}, {e['z'][1]:.5f}],
              text: ['', {repr(str(e['w']))}],
              textposition: 'middle center',
              line: {{width: 6, color: '#222222'}},
              textfont: {{color: '#000000', size: 11}},
              hoverinfo: 'text',
              showlegend: false
            }}"""
            )

        printed = "<br>".join(
            "[ " + "  ".join(row) + " ]" for row in matrix
        )
        html = f"""<!DOCTYPE html>
<html><head><meta charset="utf-8"><title>{title}</title>
<script src="https://cdn.plot.ly/plotly-2.35.2.min.js"></script>
<style>
html,body{{margin:0;height:100%;background:#fff;color:#000;font-family:sans-serif}}
#g{{height:75vh}}
pre{{padding:12px;color:#000}}
</style>
</head><body>
<div id="g"></div>
<pre>{title}\\n{printed}</pre>
<script>
const data = [{",".join(traces_js)}];
Plotly.newPlot('g', data, {{
  title: {{text: {repr(title + " — drag to rotate")}, font: {{color: '#000'}}}},
  paper_bgcolor: '#fff',
  font: {{color: '#000'}},
  scene: {{
    aspectmode: 'cube',
    xaxis: {{title: 'x', color: '#000'}},
    yaxis: {{title: 'y', color: '#000'}},
    zaxis: {{title: 'z', color: '#000'}}
  }},
  margin: {{l: 0, r: 0, t: 40, b: 0}}
}}, {{responsive: true}});
</script></body></html>
"""
        path = os.path.join(os.path.expanduser("~"), "matrix_view.html")
        try:
            path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "matrix_view.html")
        except Exception:
            pass
        with open(path, "w", encoding="utf-8") as f:
            f.write(html)
        return path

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
