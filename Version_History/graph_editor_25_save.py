#!/usr/bin/env python3
"""
Local graph sketch editor.
Run:  python3 graph_editor.py
"""

from __future__ import annotations

import heapq
import json
import math
import os
import subprocess
import sys
import tempfile
import webbrowser
import tkinter as tk
import tkinter.font as tkfont

def flat_button(parent, text="", command=None, **kw):
    """Clickable label. macOS ignores colors on tk.Button."""
    kw.pop("activebackground", None)
    kw.pop("activeforeground", None)
    kw.pop("command", None)
    bg = kw.pop("bg", kw.pop("background", "white"))
    fg = kw.pop("fg", kw.pop("foreground", "black"))
    font = kw.pop("font", ("Helvetica", 11))
    padx = kw.pop("padx", 4)
    pady = kw.pop("pady", 2)
    wraplength = kw.pop("wraplength", 0)
    relief = kw.pop("relief", "raised")
    bd = kw.pop("bd", kw.pop("borderwidth", 2))
    width = kw.pop("width", None)
    anchor = kw.pop("anchor", "center")
    justify = kw.pop("justify", "center")
    opts = dict(text=text, bg=bg, fg=fg, font=font, padx=padx, pady=pady,
                wraplength=wraplength, relief=relief, bd=bd, cursor="hand2",
                anchor=anchor, justify=justify)
    if width is not None:
        opts["width"] = width
    w = tk.Label(parent, **opts)
    if command is not None:
        w.bind("<Button-1>", lambda _e, c=command: c())
    return w

from copy import deepcopy
from tkinter import filedialog, messagebox, simpledialog

SCALE = 40.0
VERTEX_R = 14
HANDLE_R = 7
HIT_EDGE = 8
GRID = 50.0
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
        night = getattr(self.widget.winfo_toplevel(), "night", False)
        bg, fg = ("#2c2823", "#f3e7d4") if night else ("#ffffe0", "black")
        tw.configure(bg=bg)
        tk.Label(
            tw, text=self.text, justify="left", background=bg, foreground=fg,
            fg=fg, relief="solid", borderwidth=1, font=("Helvetica", 11),
            wraplength=220, padx=6, pady=4,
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
            [("name", "Name"), ("variable", "Variable"),
             ("integer", "Integer"), ("noninteger", "Non-integer number")]
        ):
            tk.Radiobutton(box, text=lab, variable=self.kind, value=val).grid(row=i, column=0, sticky="w")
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


class GraphEditor(tk.Tk):
    TOOLS = [
        ("mouse", "Mouse", "Select, drag, pan. Shift-drag box-select. Shift-click multi-select."),
        ("vertex", "Add vertex", "Click the board to place a vertex."),
        ("edge", "Add edge", "Click two vertices. Same vertex twice = loop."),
        ("arrow", "Add arrow", "Directed edge. First click = tail."),
        ("weight", "Weight edge", "Click an edge and type a weight."),
        ("weight_all", "Weight all edges", "Set one weight on every edge in scope."),
        ("grid", "Cartesian plane", "Toggle grid, then return to Mouse."),
        ("label", "Label vertices", "Click a vertex to rename it. Repeats are allowed on screen."),
        ("import_common", "Import graphs", "K_n, C_k, trees, Petersen, graphic sequence…"),
        ("textbox", "Text box", "Click empty board to place a box and type. Click a box to edit it. Drag a selected box to move it. Right-click for font and size."),
        ("drawing", "Drawing", "Auto-highlight or free-draw."),
        ("display_data", "Display Data", "History of analysis results. No repeated categories."),
        ("arrange", "Arrange Graph Visually", "Lay out a highlighted graph. Tree layout is the first method."),
        ("physics", "Simulated physics", "Gravity and repulsion on the highlight. Red vertices are pinned."),
    ]

    def __init__(self):
        super().__init__()
        self.title("Graph Editor")
        self.geometry("1180x740")
        self.minsize(780, 480)
        self.vertices = []
        self.edges = []
        self.texts = []
        self.drawings = []
        self.next_vid = self.next_eid = self.next_tid = self.next_did = 1
        self.text_size = 12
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
        self.selected_t = set()
        self.selected_d = set()
        self.marquee = None
        self.yellow_v = set()
        self.paint_verts = []
        self.paint_edges = []
        self._euler_paths = []
        self._cycles_by_len = {}
        self.clipboard = None
        self.linegraph_armed = False
        self.metric_hud_text = ""
        self.ecc_on = False
        self.ecc_map = {}
        self.overlay_sel = set()
        self.physics_on = False
        self.physics_paused = False
        self.physics_g = 6.0
        self.physics_rep = 8.0
        self.physics_use_g = True
        self.physics_use_r = False
        self.physics_vel = {}
        self.physics_rest = []
        self.physics_scope = set()
        self.physics_pinned = set()
        self.physics_job = None
        self.analysis_log = []
        self.algo_hud_text = ""
        self.text_edit = None
        self._text_widget = None
        self._text_before = None
        self._text_fresh = False
        self._text_dirty = False
        self._text_ending = False
        self._text_layout_lock = False
        self._text_click_edit = False
        self._text_blur_job = None
        self._text_modified_lock = False
        self._font_cache = {}
        self.sticky_side = None
        self.stuck = {}
        self._placing_stuck = False
        self.night = False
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
        self.right = right = tk.Frame(self, width=220, bg="#ececec")
        right.pack(side="right", fill="y")
        right.pack_propagate(False)
        self.canvas = tk.Canvas(left, bg="white", highlightthickness=1, highlightbackground="#888")
        self.canvas.pack(fill="both", expand=True, padx=8, pady=8)
        for seq, fn in (
            ("<Button-1>", self.on_down), ("<B1-Motion>", self.on_drag),
            ("<ButtonRelease-1>", self.on_up), ("<MouseWheel>", self.on_wheel),
            ("<Button-4>", self.on_wheel), ("<Button-5>", self.on_wheel),
            ("<Configure>", self.on_configure), ("<Button-2>", self.on_pan_down),
            ("<B2-Motion>", self.on_pan_drag), ("<Button-3>", self.on_pan_down),
            ("<B3-Motion>", self.on_pan_drag), ("<Double-Button-1>", self.on_double),
        ):
            self.canvas.bind(seq, fn)
        self.bind("<Configure>", self._on_win_resize)
        self.edit_ov_btn = flat_button(left, text="Edit Overlays", fg="black", bg="white", command=self._edit_overlays)
        self.edit_ov_btn.place(relx=1.0, rely=0.0, x=-16, y=12, anchor="ne")
        self.night_btn = flat_button(left, text="Night Mode (Off)", fg="black", bg="white", command=self._toggle_night)
        self.night_btn.place(relx=1.0, rely=0.0, x=-16, y=44, anchor="ne")
        self.hud = tk.Label(left, text="", fg="black", bg="white", justify="left", anchor="ne", font=("Helvetica", 10), wraplength=280)
        self.hud.place(relx=1.0, rely=0.0, x=-16, y=78, anchor="ne")
        tk.Label(right, text="Tools", bg="#ececec", fg="black", font=("Helvetica", 11, "bold")).pack(pady=(6, 1))
        self.tool_btns = {}
        self._idle, self._active = "#ffffff", "#b5b5b5"
        grid = tk.Frame(right, bg="#ececec")
        grid.pack(fill="both", expand=True, padx=3, pady=1)
        grid.columnconfigure(0, weight=1)
        grid.columnconfigure(1, weight=1)
        for r in range(7):
            grid.rowconfigure(r, weight=1)
        # First 7 tools = left column; next 7 = right column.
        for i, (key, title, tip) in enumerate(self.TOOLS):
            b = flat_button(
                grid, text=title, relief="raised",
                bg=self._idle, fg="black", activebackground=self._active,
                activeforeground="black", wraplength=92, font=("Helvetica", 11),
                highlightthickness=0, padx=2, pady=1,
                command=lambda k=key: self.set_tool(k),
            )
            b.grid(row=i % 7, column=i // 7, padx=2, pady=1, sticky="nsew")
            Tooltip(b, tip)
            self.tool_btns[key] = b
        self._paint_tools()
        tk.Frame(right, height=1, bg="#bbb").pack(fill="x", padx=8, pady=4)
        files = tk.Frame(right, bg="#ececec")
        files.pack(fill="x", padx=4)
        files.columnconfigure(0, weight=1)
        files.columnconfigure(1, weight=1)
        for i, (lab, cmd) in enumerate((
            ("Undo  ⌘Z", self.undo), ("Redo  ⌘Y", self.redo),
            ("Save graph…", self.save_graph), ("Open graph…", self.open_graph),
        )):
            flat_button(files, text=lab, font=("Helvetica", 8), padx=2, pady=1, command=cmd).grid(
                row=i // 2, column=i % 2, padx=2, pady=1, sticky="ew"
            )
        acts = tk.Frame(right, bg="#ececec")
        acts.pack(fill="x", padx=4, pady=(4, 2))
        acts.columnconfigure(0, weight=1)
        acts.columnconfigure(1, weight=1)
        conv = flat_button(acts, text="Convert Graph", bg="#d9e8d9", font=("Helvetica", 8),
                         padx=2, pady=2, command=self.convert_graph_dialog)
        conv.configure(fg="black", activeforeground="black")
        conv.grid(row=0, column=0, padx=2, pady=1, sticky="ew")
        Tooltip(conv, "Adjacency matrix or Prüfer sequence.")
        an = flat_button(acts, text="Analyze", bg="#ffffff", fg="black", font=("Helvetica", 8),
                       padx=2, pady=2, command=self.analyze_dialog)
        an.grid(row=0, column=1, padx=2, pady=1, sticky="ew")
        vis = flat_button(right, text="Visualize matrix", bg="#ffffff", fg="black",
                        font=("Helvetica", 8), padx=2, pady=2, command=self.visualize_matrix_dialog)
        vis.pack(fill="x", padx=6, pady=(2, 2))
        Tooltip(vis, "Uses the current graph (or a pasted stacked matrix) and opens a rotatable 3D view.")
        self.status = tk.Label(right, text="Tool: Mouse", bg="#ececec", fg="black",
                               wraplength=200, justify="left", font=("Helvetica", 8))
        self.status.pack(side="bottom", fill="x", pady=4, padx=4)
        self.after(400, self._theme_watch)
        self.after_idle(self._on_win_resize)

    def _bind_keys(self):
        for seq in ("<Command-z>", "<Control-z>"):
            self.bind_all(seq, lambda e: self._undo_key())
        for seq in ("<Command-y>", "<Control-y>", "<Command-Shift-Z>", "<Control-Shift-Z>"):
            self.bind_all(seq, lambda e: self._redo_key())
        for seq in ("<Delete>", "<BackSpace>"):
            self.bind_all(seq, self._on_delete_key)
        for seq in ("<Command-c>", "<Control-c>"):
            self.bind_all(seq, self._copy_selection)
        for seq in ("<Command-v>", "<Control-v>"):
            self.bind_all(seq, self._paste_selection)
        self.bind_all("<Return>", self._on_return)
        self.bind_all("<KP_Enter>", self._on_return)
        self.bind_all("<space>", self._on_space)

    def _focus_is_entry(self):
        w = self.focus_get()
        return w is not None and w.winfo_class() in ("Entry", "Text", "TEntry")

    def _undo_key(self):
        if self._focus_is_entry():
            return
        self.undo()
        return "break"

    def _redo_key(self):
        if self._focus_is_entry():
            return
        self.redo()
        return "break"

    def _paint_tools(self):
        for k, b in self.tool_btns.items():
            on = k == self.tool or (k == "grid" and self.grid_on) or (k == "physics" and self.physics_on)
            pal = self._palette()
            b.configure(bg=self._active if on else self._idle, fg=pal["fg"],
                        relief="sunken" if on else "raised", bd=3 if on else 2)

    def set_tool(self, key):
        if key == "grid":
            self.grid_on = not self.grid_on
            if self.grid_on:
                self._enable_grid()
            self.tool = "mouse"
            self.pending = None
            self._paint_tools(); self._status(); self.redraw()
            return
        if key == "weight_all":
            self.tool = "weight_all"; self._paint_tools(); self._weight_all_popup(); self._status(); return
        if key == "import_common":
            self.tool = "import_common"; self._paint_tools(); self._import_common_dialog(); self._status(); return
        if key == "textbox":
            self.tool = "textbox"; self._paint_tools(); self._status(); return
        if key == "drawing":
            self.tool = "drawing"; self._paint_tools(); self._drawing_dialog(); self._status(); return
        if key == "display_data":
            self.tool = "display_data"; self._paint_tools(); self._display_data_dialog(); self._status(); return
        if key == "arrange":
            self.tool = "arrange"; self._paint_tools(); self._arrange_dialog(); self._status(); return
        if key == "physics":
            if self.physics_on and self.tool == "physics":
                self._stop_physics(); self.tool = "mouse"
            else:
                self.tool = "physics"; self._physics_dialog()
            self._paint_tools(); self._status(); return
        if key != "physics" and self.physics_on:
            self._stop_physics()
        if self.tool == key and key != "mouse":
            self.tool = "mouse"
        else:
            self.tool = key
        self.pending = None
        self._paint_tools(); self._status(); self.redraw()

    def _status(self):
        title = next(t for k, t, _ in self.TOOLS if k == self.tool)
        extra = "  |  plane ON" if self.grid_on else ""
        self.status.config(text=f"Tool: {title}{extra}")

    def on_configure(self, ev=None):
        if not self._view_ready:
            self.pan_x = (self.canvas.winfo_width() or 800) / 2
            self.pan_y = (self.canvas.winfo_height() or 600) / 2
            self._view_ready = True
        self.redraw()

    def _on_win_resize(self, ev=None):
        if ev is not None and ev.widget is not self:
            return
        w = max(int(self.winfo_width() or 1180), 780)
        h = max(int(self.winfo_height() or 740), 480)
        panel = max(196, min(250, int(w * 0.20)))
        self.right.configure(width=panel)
        wrap = max(72, panel // 2 - 14)
        font_size = 11 if h < 620 or panel < 210 else 13
        tool_font = ("Helvetica", font_size)
        for b in self.tool_btns.values():
            b.configure(wraplength=wrap, font=tool_font)
        self.status.configure(wraplength=max(120, panel - 16))
        self._place_stuck_all()

    def to_screen(self, wx, wy):
        return self.pan_x + wx * self.zoom, self.pan_y - wy * self.zoom

    def to_world(self, sx, sy):
        z = self.zoom or 1
        return (sx - self.pan_x) / z, (self.pan_y - sy) / z

    def snap_world(self, wx, wy):
        return round(wx / GRID) * GRID, round(wy / GRID) * GRID

    def on_wheel(self, ev):
        cx = (self.canvas.winfo_width() or 800) / 2
        cy = (self.canvas.winfo_height() or 600) / 2
        wx, wy = self.to_world(cx, cy)
        delta = ev.delta if hasattr(ev, "delta") and ev.delta else (120 if getattr(ev, "num", 0) == 4 else -120)
        self.zoom = max(0.25, min(4.0, self.zoom * (1.1 if delta > 0 else 1 / 1.1)))
        self.pan_x = cx - wx * self.zoom
        self.pan_y = cy + wy * self.zoom
        if self._text_widget is not None:
            self._relayout_editor()
        self.redraw()

    def v_by_id(self, vid):
        for v in self.vertices:
            if v["id"] == vid:
                return v
        return None

    def snapshot(self):
        self._flush_text_widget()
        return {
            "vertices": deepcopy(self.vertices), "edges": deepcopy(self.edges),
            "texts": deepcopy(self.texts), "drawings": deepcopy(self.drawings),
            "next_vid": self.next_vid, "next_eid": self.next_eid,
            "next_tid": self.next_tid, "next_did": self.next_did,
            "labels_wiped": self.labels_wiped, "grid_on": self.grid_on,
            "zoom": self.zoom, "pan_x": self.pan_x, "pan_y": self.pan_y,
            "version": 2,
        }

    def restore(self, snap):
        if not isinstance(snap, dict):
            raise ValueError("Not a graph file")
        self._end_text_edit(commit=False, redraw=False)
        self.vertices = deepcopy(snap.get("vertices") or [])
        self.edges = deepcopy(snap.get("edges") or [])
        self.texts = deepcopy(snap.get("texts") or [])
        self.drawings = deepcopy(snap.get("drawings") or [])
        for v in self.vertices:
            v.setdefault("x", 0.0); v.setdefault("y", 0.0)
            v.setdefault("label", None); v.setdefault("kind", None)
        for e in self.edges:
            e.setdefault("directed", False); e.setdefault("user_weight", None)
            u = self.v_by_id(e.get("u"))
            e.setdefault("loop_hx", (u["x"] if u else 0) + GRID)
            e.setdefault("loop_hy", (u["y"] if u else 0) + GRID)
        for t in self.texts:
            t.setdefault("text", ""); t.setdefault("size", 12)
            t.setdefault("font", "Helvetica"); t.setdefault("fill", "#000000")
            t.setdefault("w", 90); t.setdefault("h", 24)
        for d in self.drawings:
            d.setdefault("kind", "stroke"); d.setdefault("color", "#e6c200")
            d.setdefault("alpha", 0.3); d.setdefault("width", 3)
        ids_v = [v.get("id", 0) for v in self.vertices]
        ids_e = [e.get("id", 0) for e in self.edges]
        ids_t = [t.get("id", 0) for t in self.texts]
        ids_d = [d.get("id", 0) for d in self.drawings]
        self.next_vid = snap.get("next_vid") or ((max(ids_v) if ids_v else 0) + 1)
        self.next_eid = snap.get("next_eid") or ((max(ids_e) if ids_e else 0) + 1)
        self.next_tid = snap.get("next_tid") or ((max(ids_t) if ids_t else 0) + 1)
        self.next_did = snap.get("next_did") or ((max(ids_d) if ids_d else 0) + 1)
        self.labels_wiped = snap.get("labels_wiped", False)
        self.grid_on = snap.get("grid_on", False)
        self.zoom = snap.get("zoom", self.zoom)
        self.pan_x = snap.get("pan_x", self.pan_x)
        self.pan_y = snap.get("pan_y", self.pan_y)
        self.pending = None
        self.text_edit = None
        self._text_fresh = False
        self._text_dirty = False
        self._text_before = None
        self._ensure_sigs()
        self._paint_tools(); self.redraw()

    def _snapshot(self):
        self.undo_stack.append(self.snapshot())
        if len(self.undo_stack) > 80:
            self.undo_stack.pop(0)
        self.redo_stack.clear()

    def commit(self):
        self._snapshot()

    def undo(self, ev=None):
        if len(self.undo_stack) < 2:
            return
        self.redo_stack.append(self.undo_stack.pop())
        self.restore(self.undo_stack[-1])

    def redo(self, ev=None):
        if not self.redo_stack:
            return
        snap = self.redo_stack.pop()
        self.undo_stack.append(snap)
        self.restore(snap)

    def _wipe_labels(self):
        for v in self.vertices:
            v["label"] = None
        self.labels_wiped = True
        self.commit(); self.redraw()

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
            return 2.0 * dist((u["x"], u["y"]), (e["loop_hx"], e["loop_hy"])) * math.pi / 2.0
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
        self.commit()

    def _weight_all_popup(self):
        verts, edges = self._active_subgraph()
        if not edges:
            messagebox.showinfo("No edges", "No edges in the current scope.")
            return
        val = simpledialog.askstring("Weight all edges", self._scope_note() + "\nWeight:", parent=self)
        if not val:
            return
        for e in edges:
            e["user_weight"] = val.strip()
        self.commit(); self.redraw()

    def _import_common_dialog(self):
        win = tk.Toplevel(self); win.title("Import Common Graphs"); win.configure(bg="white")
        specs = [
            ("K_mn", "Complete bipartite K_m,n"), ("Petersen", "Petersen graph"),
            ("Q_k", "Hypercube Q_k"), ("C_k", "Cycle C_k"), ("K_n", "Complete graph K_n"),
            ("P_n", "Path P_n"), ("kreg", "k-regular graph"), ("tree", "Tree"),
            ("seq", "Graphic sequence"),
            ("utrees", "Import Unique Spanning Trees"),
        ]
        win.geometry("760x280")
        host = tk.Frame(win, bg="white")
        host.pack(fill="both", expand=True, padx=8, pady=8)
        widgets = []
        for key, lab in specs:
            widgets.append(flat_button(host, text=lab, fg="black", bg="white",
                                     command=lambda k=key, w=win: self._import_choice(k, w)))
        widgets.append(flat_button(host, text="Cancel", fg="black", bg="white", command=win.destroy))
        self._reflow_widgets(win, host, widgets, 240)

    def _import_choice(self, key, parent):
        parent.destroy()
        if key == "Petersen":
            self._insert_named_graph(*self._petersen()); return
        if key == "K_mn":
            vals = self._ask_ints([("m", 3), ("n", 3)], "K_m,n")
            if vals: self._insert_named_graph(*self._k_mn(vals["m"], vals["n"]))
            return
        if key == "Q_k":
            vals = self._ask_ints([("k", 3)], "Q_k")
            if vals:
                if not 1 <= vals["k"] <= 6:
                    messagebox.showerror("Q_k", "Use k from 1 to 6."); return
                self._insert_named_graph(*self._hypercube(vals["k"]))
            return
        if key == "C_k":
            vals = self._ask_ints([("k", 5)], "C_k")
            if vals:
                if vals["k"] < 3:
                    messagebox.showerror("C_k", "k must be at least 3."); return
                self._insert_named_graph(*self._cycle(vals["k"]))
            return
        if key == "K_n":
            vals = self._ask_ints([("n", 4)], "K_n")
            if vals and vals["n"] >= 1:
                self._insert_named_graph(*self._complete(vals["n"]))
            return
        if key == "P_n":
            vals = self._ask_ints([("n", 4)], "P_n")
            if vals and vals["n"] >= 1:
                self._insert_named_graph(*self._path(vals["n"]))
            return
        if key == "kreg":
            vals = self._ask_ints([("n", 6), ("k", 3)], "k-regular")
            if not vals: return
            built = self._k_regular(vals["n"], vals["k"])
            if built is None:
                messagebox.showerror("k-regular graph", "Need 0 ≤ k < n and n·k even."); return
            self._insert_named_graph(*built); return
        if key == "tree":
            self._import_tree_dialog(); return
        if key == "utrees":
            vals = self._ask_ints([("n", 6)], "Unique spanning trees")
            if vals:
                self._import_unique_trees(vals["n"])
            return
        if key == "seq":
            raw = simpledialog.askstring("Graphic sequence", "e.g. 3 3 2 2 2", parent=self)
            if raw is None: return
            try:
                seq = [int(x) for x in raw.replace(",", " ").split()]
            except ValueError:
                messagebox.showerror("Invalid Graphic Sequence", "Invalid Graphic Sequence"); return
            built = self._from_graphic_sequence(seq)
            if built is None:
                messagebox.showerror("Invalid Graphic Sequence", "Invalid Graphic Sequence"); return
            self._insert_named_graph(*built)

    def _ask_ints(self, fields, title):
        win = tk.Toplevel(self); win.title(title); win.configure(bg="white"); win.transient(self); win.grab_set()
        entries = {}
        for name, default in fields:
            row = tk.Frame(win, bg="white"); row.pack(padx=12, pady=6, anchor="w")
            tk.Label(row, text=f"{name} =", fg="black", bg="white").pack(side="left")
            e = tk.Entry(row, fg="black", bg="white", width=8); e.insert(0, str(default)); e.pack(side="left", padx=6)
            entries[name] = e
        out = {}
        def ok():
            try:
                for name, e in entries.items():
                    out[name] = int(e.get().strip())
            except ValueError:
                messagebox.showerror("Input", "Enter whole numbers.", parent=win); return
            win.destroy()
        def cancel():
            out.clear(); win.destroy()
        bar = tk.Frame(win, bg="white"); bar.pack(pady=8)
        flat_button(bar, text="OK", fg="black", bg="white", command=ok).pack(side="left", padx=6)
        flat_button(bar, text="Cancel", fg="black", bg="white", command=cancel).pack(side="left")
        win.wait_window()
        return out or None

    def _insert_named_graph(self, positions, edge_pairs):
        self._freeze_weights()
        base = max((v["x"] for v in self.vertices), default=0) + 3 * GRID if self.vertices else 0
        ids = []
        for x, y in positions:
            self.vertices.append({"id": self.next_vid, "x": base + x, "y": y,
                                  "label": self.default_label_for_new(),
                                  "kind": "integer" if not self.labels_wiped else None})
            self._assign_sig(self.vertices[-1], self.vertices[-1].get("label") or "")
            ids.append(self.next_vid); self.next_vid += 1
        for a, b in edge_pairs:
            self._add_edge(ids[a], ids[b], directed=False)
        self.commit(); self.redraw()

    def _cycle(self, k):
        r = max(2.0, k * 0.35) * GRID
        pos = [(r * math.cos(2 * math.pi * i / k + math.pi / 2),
                r * math.sin(2 * math.pi * i / k + math.pi / 2)) for i in range(k)]
        return pos, [(i, (i + 1) % k) for i in range(k)]

    def _path(self, n):
        return [((i - (n - 1) / 2) * GRID, 0.0) for i in range(n)], [(i, i + 1) for i in range(n - 1)]

    def _complete(self, n):
        if n == 1: pos = [(0, 0)]
        elif n == 2: pos = [(-GRID, 0), (GRID, 0)]
        else: pos, _ = self._cycle(n)
        return pos[:n], [(i, j) for i in range(n) for j in range(i + 1, n)]

    def _k_regular(self, n, k):
        if n < 1 or k < 0 or k >= n or (n * k) % 2 == 1:
            return None
        pos, _ = self._cycle(max(n, 3))
        if n == 1: pos = [(0.0, 0.0)]
        if n == 2: pos = [(-GRID, 0.0), (GRID, 0.0)]
        edges, seen = [], set()
        half = k // 2
        for i in range(n):
            for d in range(1, half + 1):
                j = (i + d) % n
                a, b = min(i, j), max(i, j)
                if (a, b) not in seen:
                    seen.add((a, b)); edges.append((a, b))
            if k % 2 == 1:
                j = (i + n // 2) % n
                a, b = min(i, j), max(i, j)
                if a != b and (a, b) not in seen:
                    seen.add((a, b)); edges.append((a, b))
        return pos[:n], edges

    def _k_mn(self, m, n):
        pos = [(-2 * GRID, (i - (m - 1) / 2) * GRID) for i in range(m)]
        pos += [(2 * GRID, (j - (n - 1) / 2) * GRID) for j in range(n)]
        return pos, [(i, m + j) for i in range(m) for j in range(n)]

    def _hypercube(self, k):
        n = 1 << k
        g = GRID * 1.35
        axes = [(g, 0.0), (0.0, g), (0.55 * g, 0.55 * g), (2.15 * g, 0.18 * g), (0.25 * g, 2.15 * g), (2.4 * g, 2.05 * g)]
        pos = []
        for i in range(n):
            x = y = 0.0
            for b in range(k):
                if (i >> b) & 1:
                    ax, ay = axes[b] if b < len(axes) else ((b + 1) * g, 0.35 * b * g)
                    x += ax; y += ay
            pos.append((x, y))
        edges = [(i, i ^ (1 << b)) for i in range(n) for b in range(k) if i < (i ^ (1 << b))]
        return pos, edges

    def _petersen(self):
        pos = []
        for r in (3.2 * GRID, 1.5 * GRID):
            for i in range(5):
                ang = 2 * math.pi * i / 5 + math.pi / 2
                pos.append((r * math.cos(ang), r * math.sin(ang)))
        edges = []
        for i in range(5):
            edges.append((i, (i + 1) % 5)); edges.append((i, i + 5)); edges.append((i + 5, ((i + 2) % 5) + 5))
        return pos, edges

    def _from_graphic_sequence(self, seq):
        n = len(seq)
        if any(d < 0 or d >= n for d in seq) or sum(seq) % 2 == 1:
            return None
        remaining = [(seq[i], i) for i in range(n)]
        adj = {i: set() for i in range(n)}
        edges = []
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
                adj[i].add(v); adj[v].add(i); edges.append((i, v))
                remaining[j] = (dj - 1, v)
            remaining[0] = (0, i)
        pos, _ = self._cycle(max(n, 3))
        if n == 1: pos = [(0, 0)]
        elif n == 2: pos = [(-GRID, 0), (GRID, 0)]
        return pos[:n], edges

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
        ax, ay = a; bx, by = b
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
        u, v = self.v_by_id(e["u"]), self.v_by_id(e["v"])
        dx, dy = v["x"] - u["x"], v["y"] - u["y"]
        L = math.hypot(dx, dy) or 1.0
        px, py = -dy / L, dx / L
        shift = (idx - (len(family) - 1) / 2.0) * (12.0 / max(self.zoom, 0.25))
        return (px * shift, py * shift)

    def _alt_pan(self, ev):
        return bool(ev.state & 0x0008) or bool(ev.state & 0x0010)

    def on_pan_down(self, ev):
        if getattr(ev, "num", 0) in (2, 3):
            tid = self.hit_text(ev.x, ev.y)
            if tid is not None:
                self.drag = None
                self._text_style_dialog(tid)
                return
        self.drag = ("pan", None, ev.x, ev.y, self.pan_x, self.pan_y)

    def on_double(self, ev):
        tid = self.hit_text(ev.x, ev.y)
        if tid is None:
            return
        self.drag = None
        self._text_click_edit = False
        if self.tool == "textbox":
            self.tool = "mouse"
            self.pending = None
            self._paint_tools()
            self._status()
        self._begin_text_edit(tid, at=(ev.x, ev.y))
        return "break"

    def on_pan_drag(self, ev):
        if self.drag and self.drag[0] == "pan":
            _, _, x0, y0, px, py = self.drag
            self.pan_x = px + (ev.x - x0)
            self.pan_y = py + (ev.y - y0)
            self.redraw()

    def _clear_selection(self):
        self.selected_v.clear(); self.selected_e.clear()
        self.selected_t.clear(); self.selected_d.clear()

    def _on_delete_key(self, ev=None):
        if self.text_edit is not None:
            return
        w = self.focus_get()
        if w is not None and w.winfo_class() in ("Entry", "Text"):
            return
        self.delete_selection()

    def delete_selection(self):
        if not (self.selected_v or self.selected_e or self.selected_t or self.selected_d):
            return
        drop_v = set(self.selected_v)
        self.edges = [e for e in self.edges if e["id"] not in self.selected_e and e["u"] not in drop_v and e["v"] not in drop_v]
        self.vertices = [v for v in self.vertices if v["id"] not in drop_v]
        self.texts = [t for t in self.texts if t["id"] not in self.selected_t]
        self.drawings = [d for d in self.drawings if d["id"] not in self.selected_d]
        self._clear_selection(); self.commit(); self.redraw()

    def _copy_selection(self, ev=None):
        w = self.focus_get()
        if w is not None and w.winfo_class() in ("Entry", "Text"):
            return
        if not (self.selected_v or self.selected_e or self.selected_t or self.selected_d):
            return
        verts, edges = self._active_subgraph() if (self.selected_v or self.selected_e) else ([], [])
        self.clipboard = {
            "vertices": deepcopy(verts), "edges": deepcopy(edges),
            "texts": [deepcopy(t) for t in self.texts if t["id"] in self.selected_t],
            "drawings": [deepcopy(d) for d in self.drawings if d["id"] in self.selected_d],
        }

    def _paste_selection(self, ev=None):
        w = self.focus_get()
        if w is not None and w.winfo_class() in ("Entry", "Text"):
            return
        if not self.clipboard:
            return
        shift = 1.5 * GRID
        idmap = {}
        new_v, new_e, new_t, new_d = set(), set(), set(), set()
        for v in deepcopy(self.clipboard["vertices"]):
            old = v["id"]; v["id"] = self.next_vid; self.next_vid += 1
            v["x"] += shift; v["y"] -= shift
            idmap[old] = v["id"]; self.vertices.append(v); new_v.add(v["id"])
        for e in deepcopy(self.clipboard["edges"]):
            e["id"] = self.next_eid; self.next_eid += 1
            e["u"] = idmap.get(e["u"], e["u"]); e["v"] = idmap.get(e["v"], e["v"])
            e["loop_hx"] += shift; e["loop_hy"] -= shift
            self.edges.append(e); new_e.add(e["id"])
        for t in deepcopy(self.clipboard.get("texts", [])):
            t["id"] = self.next_tid; self.next_tid += 1
            t["x"] += shift; t["y"] -= shift
            self.texts.append(t); new_t.add(t["id"])
        for d in deepcopy(self.clipboard.get("drawings", [])):
            d["id"] = self.next_did; self.next_did += 1
            if d.get("kind") == "stroke":
                d["points"] = [(x + shift, y - shift) for x, y in d.get("points", [])]
            self.drawings.append(d); new_d.add(d["id"])
        self.selected_v, self.selected_e, self.selected_t, self.selected_d = new_v, new_e, new_t, new_d
        self.commit(); self.redraw()

    def on_down(self, ev):
        sx, sy = ev.x, ev.y
        # A canvas click is outside the editor widget. Finish typing before the click does anything else.
        if self.text_edit is not None:
            self._end_text_edit()
        self.canvas.focus_set()
        if ev.state & 0x0004:
            tid = self.hit_text(sx, sy)
            if tid is not None:
                self._text_style_dialog(tid)
                return
        hid = self.hit_handle(sx, sy)
        vid = self.hit_vertex(sx, sy)
        eid = None if vid is not None else self.hit_edge(sx, sy)
        if self._alt_pan(ev):
            self.drag = ("pan", None, sx, sy, self.pan_x, self.pan_y); return
        if self.tool == "mouse":
            if hid is not None:
                e = next(e for e in self.edges if e["id"] == hid)
                self.selected_e = {e["id"]} if not (ev.state & 0x0001) else self.selected_e ^ {e["id"]}
                self.drag = ("h", hid, sx, sy, e["loop_hx"], e["loop_hy"]); self.redraw(); return
            if vid is not None:
                if ev.state & 0x0001:
                    self.selected_v ^= {vid}
                elif vid not in self.selected_v:
                    self.selected_v = {vid}; self.selected_e.clear()
                origins = {mid: (self.v_by_id(mid)["x"], self.v_by_id(mid)["y"]) for mid in self.selected_v if self.v_by_id(mid)}
                loops = {e["id"]: (e["loop_hx"], e["loop_hy"]) for e in self.edges if e["u"] == e["v"] and e["u"] in self.selected_v}
                self.drag = ("vg", sx, sy, origins, loops); self.redraw(); return
            if eid is not None:
                if ev.state & 0x0001:
                    self.selected_e ^= {eid}
                else:
                    self.selected_v.clear(); self.selected_e = {eid}
                self.redraw(); return
            hidt = self.hit_text_handle(sx, sy)
            if hidt:
                tid, corner = hidt
                self._clear_selection(); self.selected_t = {tid}
                self.drag = ("tbox", tid, corner); self.redraw(); return
            tid = self.hit_text(sx, sy)
            if tid is not None:
                already = self.selected_t == {tid} and not (ev.state & 0x0001)
                self._clear_selection(); self.selected_t = {tid}
                self._text_click_edit = already
                self.drag = ("text", tid, sx, sy, False); self.redraw(); return
            did = self.hit_drawing(sx, sy)
            if did is not None:
                self._clear_selection(); self.selected_d = {did}
                self.drag = ("drawmove", did, sx, sy); self.redraw(); return
            if ev.state & 0x0001:
                self.drag = ("marquee", sx, sy, sx, sy); self.marquee = (sx, sy, sx, sy)
            else:
                self._clear_selection()
                self.drag = ("pan", None, sx, sy, self.pan_x, self.pan_y)
            self.redraw(); return
        if self.tool == "textbox":
            tid = self.hit_text(sx, sy)
            if tid is not None:
                self._clear_selection(); self.selected_t = {tid}
                self._begin_text_edit(tid, at=(sx, sy)); return
            self._place_text(sx, sy); return
        if self.tool == "drawing":
            self._drawing_down(sx, sy, vid, eid); return
        if self.tool == "physics":
            self._physics_down(sx, sy, vid, ev); return
        if self.tool == "vertex":
            if vid is not None or self.hit_text(sx, sy) is not None:
                return
            wx, wy = self.to_world(sx, sy)
            if self.grid_on:
                wx, wy = self.snap_world(wx, wy)
            self.vertices.append({"id": self.next_vid, "x": wx, "y": wy,
                                  "label": self.default_label_for_new(),
                                  "kind": "integer" if not self.labels_wiped else None})
            self._assign_sig(self.vertices[-1], self.vertices[-1].get("label") or "")
            self.next_vid += 1; self.commit(); self.redraw(); return
        if self.tool in ("edge", "arrow"):
            if vid is None:
                self.pending = None; self.redraw(); return
            if self.pending is None:
                self.pending = vid; self.redraw(); return
            self._add_edge(self.pending, vid, directed=(self.tool == "arrow"))
            self.pending = None; self.commit(); self.redraw(); return
        if self.tool == "weight" and eid is not None:
            self._edit_weight(eid)
        if self.tool == "label" and vid is not None:
            self._edit_label(vid)

    def on_drag(self, ev):
        if not self.drag:
            return
        kind = self.drag[0]
        if kind == "pan":
            _, _, x0, y0, px, py = self.drag
            self.pan_x = px + (ev.x - x0); self.pan_y = py + (ev.y - y0)
        elif kind == "marquee":
            _, x0, y0, _, _ = self.drag
            self.drag = ("marquee", x0, y0, ev.x, ev.y); self.marquee = (x0, y0, ev.x, ev.y)
        elif kind == "vg":
            _, x0, y0, origins, loops = self.drag
            wx0, wy0 = self.to_world(x0, y0); wx1, wy1 = self.to_world(ev.x, ev.y)
            dx, dy = wx1 - wx0, wy1 - wy0
            for vid, (ox, oy) in origins.items():
                v = self.v_by_id(vid)
                if v: v["x"], v["y"] = ox + dx, oy + dy
            for eid, (hx, hy) in loops.items():
                e = next((e for e in self.edges if e["id"] == eid), None)
                if e: e["loop_hx"], e["loop_hy"] = hx + dx, hy + dy
        elif kind == "h":
            _, eid, x0, y0, ox, oy = self.drag
            wx0, wy0 = self.to_world(x0, y0); wx1, wy1 = self.to_world(ev.x, ev.y)
            e = next(e for e in self.edges if e["id"] == eid)
            e["loop_hx"], e["loop_hy"] = ox + (wx1 - wx0), oy + (wy1 - wy0)
        elif kind == "text":
            _, tid, x0, y0, moved = self.drag if len(self.drag) > 4 else (*self.drag, True)
            if not moved and dist((x0, y0), (ev.x, ev.y)) < PAN_SLOP:
                return
            t = self._text_by_id(tid)
            if t:
                wx0, wy0 = self.to_world(x0, y0); wx1, wy1 = self.to_world(ev.x, ev.y)
                t["x"] += wx1 - wx0; t["y"] += wy1 - wy0
            self.drag = ("text", tid, ev.x, ev.y, True)
            self._text_click_edit = False
        elif kind == "tbox":
            _, tid, corner = self.drag
            t = next((t for t in self.texts if t["id"] == tid), None)
            if t: self._resize_text_box(t, corner, ev.x, ev.y)
        elif kind == "stroke" and self._stroke is not None:
            self._stroke["points"].append(self.to_world(ev.x, ev.y))
        elif kind == "drawmove":
            _, did, x0, y0 = self.drag
            wx0, wy0 = self.to_world(x0, y0); wx1, wy1 = self.to_world(ev.x, ev.y)
            self._nudge_drawing(did, wx1 - wx0, wy1 - wy0)
            self.drag = ("drawmove", did, ev.x, ev.y)
        elif kind == "phys":
            _, x0, y0, origins = self.drag
            wx0, wy0 = self.to_world(x0, y0); wx1, wy1 = self.to_world(ev.x, ev.y)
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
            x0, y0, x1, y1 = self.marquee or (0, 0, 0, 0)
            self.marquee = None
            if dist((x0, y0), (x1, y1)) < 4:
                self._clear_selection()
            else:
                self._select_in_rect(x0, y0, x1, y1)
            self.drag = None; self.redraw(); return
        if kind == "text":
            _, tid, x0, y0, moved = self.drag if len(self.drag) > 4 else (*self.drag, True)
            edit = self._text_click_edit and not moved
            self._text_click_edit = False
            self.drag = None
            if edit:
                self._begin_text_edit(tid, at=(x0, y0))
                return
            if moved:
                self.commit()
            self.redraw()
            return
        self.drag = None
        if kind == "stroke":
            if self._stroke and len(self._stroke.get("points", [])) > 1:
                self.drawings.append(self._stroke); self.next_did += 1
            self._stroke = None; self.commit(); self.redraw(); return
        if kind == "vg" and self.grid_on:
            for vid in list(self.selected_v):
                v = self.v_by_id(vid)
                if v: v["x"], v["y"] = self.snap_world(v["x"], v["y"])
        if kind in ("vg", "h", "pan", "tbox", "drawmove", "phys"):
            self.commit()
        self.redraw()

    def _select_in_rect(self, x0, y0, x1, y1):
        xa, xb = min(x0, x1), max(x0, x1)
        ya, yb = min(y0, y1), max(y0, y1)
        self.selected_v = {v["id"] for v in self.vertices if xa <= self.to_screen(v["x"], v["y"])[0] <= xb and ya <= self.to_screen(v["x"], v["y"])[1] <= yb}
        self.selected_e = {e["id"] for e in self.edges if e["u"] in self.selected_v and e["v"] in self.selected_v}
        self.selected_t = {t["id"] for t in self.texts if self._text_rect_hits(t, xa, ya, xb, yb)}
        self.selected_d = {d["id"] for d in self.drawings if d.get("kind") == "stroke" and any(xa <= self.to_screen(x, y)[0] <= xb and ya <= self.to_screen(x, y)[1] <= yb for x, y in d.get("points", []))}

    def _add_edge(self, u, v, directed):
        ux, uy = self.v_by_id(u)["x"], self.v_by_id(u)["y"]
        hx, hy = ux, uy + GRID
        if u == v:
            loops = [e for e in self.edges if e["u"] == u and e["v"] == v]
            hx += GRID * 0.4 * len(loops); hy += GRID * 0.2 * len(loops)
        self.edges.append({"id": self.next_eid, "u": u, "v": v, "directed": directed,
                           "user_weight": None, "loop_hx": hx, "loop_hy": hy})
        self.next_eid += 1

    def _edit_weight(self, eid):
        e = next(e for e in self.edges if e["id"] == eid)
        val = simpledialog.askstring("Weight", "Edge weight:", initialvalue=self.edge_weight_display(e), parent=self)
        if val is None: return
        e["user_weight"] = val.strip() or None
        self.commit(); self.redraw()

    def _edit_label(self, vid):
        v = self.v_by_id(vid)
        dlg = LabelDialog(self, "Vertex label", v["label"] or "", v.get("kind") or "name")
        if dlg.result_value is None: return
        v["label"] = dlg.result_value; v["kind"] = dlg.result_kind
        self._assign_sig(v, dlg.result_value)
        self.commit(); self.redraw()

    def _text_by_id(self, tid):
        for t in self.texts:
            if t["id"] == tid:
                return t
        return None

    def _place_text(self, sx, sy):
        z = max(self.zoom, 0.05)
        px = max(8, int(self.text_size))
        font = self._font_for("Helvetica", px)
        screen_w = max(72, font.measure("Text") + 18)
        screen_h = font.metrics("linespace") + 14
        # Click is the top-left. Stored x/y stay the box center.
        cx, cy = self.to_world(sx + screen_w / 2, sy + screen_h / 2)
        self.texts.append({
            "id": self.next_tid, "x": cx, "y": cy, "text": "",
            "size": px / z, "font": "Helvetica", "fill": self._palette()["fg"],
            "w": screen_w / z, "h": screen_h / z, "lock_w": False,
        })
        tid = self.next_tid
        self.next_tid += 1
        self.selected_t = {tid}
        self._begin_text_edit(tid, fresh=True)

    def _text_defaults(self, t):
        t.setdefault("text", "")
        t.setdefault("size", 12)
        t.setdefault("font", "Helvetica")
        t.setdefault("fill", "#000000")
        t.setdefault("w", 4 * GRID)
        t.setdefault("h", 1.2 * GRID)

    def _text_screen_rect(self, t):
        self._text_defaults(t)
        x, y = self.to_screen(t["x"], t["y"])
        sw, sh = max(16, t["w"] * self.zoom), max(16, t["h"] * self.zoom)
        return x - sw / 2, y - sh / 2, x + sw / 2, y + sh / 2

    def _text_rect_hits(self, t, xa, ya, xb, yb):
        x0, y0, x1, y1 = self._text_screen_rect(t)
        return x1 >= xa and x0 <= xb and y1 >= ya and y0 <= yb

    def _text_corners(self, t):
        x0, y0, x1, y1 = self._text_screen_rect(t)
        return {"nw": (x0, y0), "ne": (x1, y0), "sw": (x0, y1), "se": (x1, y1)}

    def hit_text_handle(self, sx, sy):
        for t in reversed(self.texts):
            if t["id"] not in self.selected_t:
                continue
            for name, (hx, hy) in self._text_corners(t).items():
                if dist((sx, sy), (hx, hy)) <= HANDLE_R + 4:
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
        x0, y0, x1, y1 = self._text_screen_rect(t)
        anchors = {"nw": (x1, y1), "ne": (x0, y1), "sw": (x1, y0), "se": (x0, y0)}
        ax, ay = anchors.get(corner, (x0, y0))
        left, right = sorted((ax, sx))
        top, bot = sorted((ay, sy))
        if right - left < 36:
            right = left + 36
        if bot - top < 22:
            bot = top + 22
        z = max(self.zoom, 0.05)
        t["w"] = (right - left) / z
        t["h"] = (bot - top) / z
        t["x"], t["y"] = self.to_world((left + right) / 2, (top + bot) / 2)
        t["lock_w"] = True
        t["min_h"] = t["h"]

    def _draw_text(self, t):
        self._text_defaults(t)
        x0, y0, x1, y1 = self._text_screen_rect(t)
        editing = self.text_edit == t.get("id")
        selected = t["id"] in self.selected_t or editing
        pal = self._palette()
        self.canvas.create_rectangle(
            x0, y0, x1, y1,
            outline="#1f77b4" if editing else ("#22a35a" if selected else pal["textbox"]),
            fill=pal["paper"], width=2 if selected else 1,
        )
        if not editing:
            body = t.get("text") or ""
            font = self._text_font(t)
            pad = 6
            shown = body if body else "text"
            self.canvas.create_text(
                x0 + pad, y0 + 4, text=shown,
                fill=(t.get("fill") or pal["fg"]) if body else "#888888",
                font=font, anchor="nw", justify="left",
                width=max(20, (x1 - x0) - pad * 2),
            )
        if selected:
            r = HANDLE_R + 2
            for hx, hy in self._text_corners(t).values():
                self.canvas.create_rectangle(hx - r, hy - r, hx + r, hy + r, fill="#ffffff", outline="#222", width=2)

    def _font_for(self, family, size):
        key = (family or "Helvetica", int(size))
        hit = self._font_cache.get(key)
        if hit is not None:
            return hit
        try:
            font = tkfont.Font(family=key[0], size=key[1])
            font.measure(" ")
        except tk.TclError:
            font = tkfont.Font(family="Helvetica", size=key[1])
        self._font_cache[key] = font
        return font

    def _text_font(self, t):
        px = max(6, int(round(float(t.get("size") or 12) * max(self.zoom, 0.05))))
        return self._font_for(t.get("font") or "Helvetica", px)

    def _width_locked(self, t):
        if "lock_w" not in t:
            return True
        return bool(t["lock_w"])

    def _min_screen_h(self, t):
        z = max(self.zoom, 0.05)
        if t.get("min_h") is not None:
            return float(t["min_h"]) * z
        if t.get("lock_w") is False:
            return 0.0
        return float(t.get("h") or 0) * z

    def _text_record(self, t):
        min_h = t.get("min_h")
        return (
            t.get("text") or "",
            round(float(t.get("x", 0)), 3),
            round(float(t.get("y", 0)), 3),
            round(float(t.get("w", 0)), 3),
            round(float(t.get("h", 0)), 3),
            t.get("font") or "",
            round(float(t.get("size", 12)), 3),
            t.get("fill") or "",
            self._width_locked(t),
            None if min_h is None else round(float(min_h), 3),
        )

    def _wrap_lines(self, text, font, wrap):
        lines = []
        limit = max(8, int(wrap))
        for para in (text or "").split("\n"):
            if para == "":
                lines.append("")
                continue
            cur = ""
            for word in para.split(" "):
                piece = word
                while piece and font.measure(piece) > limit and len(piece) > 1:
                    cut = 1
                    while cut < len(piece) and font.measure(piece[:cut + 1]) <= limit:
                        cut += 1
                    if cur:
                        lines.append(cur)
                        cur = ""
                    lines.append(piece[:cut])
                    piece = piece[cut:]
                trial = piece if not cur else cur + " " + piece
                if font.measure(trial) <= limit or not cur:
                    cur = trial
                else:
                    lines.append(cur)
                    cur = piece
            lines.append(cur)
        return lines or [""]

    def _fit_text_box(self, t):
        """Resize around the current top-left. Locked width stays put and is a minimum height."""
        self._text_defaults(t)
        z = max(self.zoom, 0.05)
        font = self._text_font(t)
        pad_x, pad_y = 14, 12
        x0, y0, _, _ = self._text_screen_rect(t)
        parts = (t.get("text") or "").split("\n") or [""]
        longest = max((font.measure(part) for part in parts), default=0)
        words = [word for part in parts for word in part.split(" ") if word]
        longest_word = max((font.measure(word) for word in words), default=0)
        if self._width_locked(t):
            screen_w = max(48.0, float(t["w"]) * z)
        else:
            # Snug to the line until 360px, then wrap. A single long word may go wider.
            natural = longest + pad_x
            screen_w = float(min(max(natural, 72.0), 360.0))
            if longest_word + pad_x > screen_w:
                screen_w = float(min(longest_word + pad_x, 640.0))
        wrap = max(20, int(screen_w - pad_x))
        lines = self._wrap_lines(t.get("text") or "", font, wrap)
        line_h = font.metrics("linespace") or int(font.cget("size"))
        screen_h = float(max(line_h + pad_y, len(lines) * line_h + pad_y))
        screen_h = max(screen_h, self._min_screen_h(t))
        t["w"] = screen_w / z
        t["h"] = screen_h / z
        t["x"], t["y"] = self.to_world(x0 + screen_w / 2.0, y0 + screen_h / 2.0)

    def _cancel_text_blur(self):
        job = self._text_blur_job
        self._text_blur_job = None
        if job is not None:
            try:
                self.after_cancel(job)
            except tk.TclError:
                pass

    def _flush_text_widget(self):
        w = self._text_widget
        t = self._text_by_id(self.text_edit) if self.text_edit is not None else None
        if w is None or t is None or self._text_ending:
            return
        try:
            if not int(w.winfo_exists()):
                return
            t["text"] = w.get("1.0", "end-1c")
        except tk.TclError:
            return
        self._fit_text_box(t)

    def _editor_content_height(self, w):
        try:
            w.update_idletasks()
            got = w.count("1.0", "end-1c", "ypixels")
        except tk.TclError:
            return None
        if isinstance(got, tuple):
            return got[0] if got else 0
        return got

    def _sync_editor_style(self):
        w = self._text_widget
        t = self._text_by_id(self.text_edit) if self.text_edit is not None else None
        if w is None or t is None:
            return
        pal = self._palette()
        font = self._text_font(t)
        fill = t.get("fill") or pal["fg"]
        try:
            w.configure(
                font=(font.cget("family"), int(font.cget("size"))),
                fg=fill, insertbackground=fill, bg=pal["paper"],
                selectbackground="#8eb4e8", selectforeground=fill,
            )
        except tk.TclError:
            pass

    def _position_text_editor(self):
        w = self._text_widget
        t = self._text_by_id(self.text_edit) if self.text_edit is not None else None
        if w is None or t is None:
            return
        try:
            if not int(w.winfo_exists()):
                return
        except tk.TclError:
            return
        x0, y0, x1, y1 = self._text_screen_rect(t)
        inset = 3
        w.place(
            x=x0 + inset, y=y0 + inset,
            width=max(10, x1 - x0 - 2 * inset),
            height=max(10, y1 - y0 - 2 * inset),
        )
        self._sync_editor_style()
        w.lift()

    def _relayout_editor(self):
        if self._text_layout_lock or self._text_ending:
            return
        w = self._text_widget
        t = self._text_by_id(self.text_edit) if self.text_edit is not None else None
        if w is None or t is None:
            return
        self._text_layout_lock = True
        try:
            try:
                t["text"] = w.get("1.0", "end-1c")
            except tk.TclError:
                return
            self._fit_text_box(t)
            self._position_text_editor()
            measured = self._editor_content_height(w)
            if measured:
                z = max(self.zoom, 0.05)
                font = self._text_font(t)
                line_h = font.metrics("linespace") or int(font.cget("size"))
                x0, y0, _, _ = self._text_screen_rect(t)
                screen_h = max(float(measured) + 12, line_h + 12, self._min_screen_h(t))
                if abs(screen_h - float(t["h"]) * z) > 1:
                    t["h"] = screen_h / z
                    t["x"], t["y"] = self.to_world(x0 + float(t["w"]) * z / 2.0, y0 + screen_h / 2.0)
                    self._position_text_editor()
        finally:
            self._text_layout_lock = False

    def _on_text_modified(self, _ev=None):
        w = self._text_widget
        if w is None or self._text_ending or self._text_layout_lock or self._text_modified_lock:
            return
        try:
            if not w.edit_modified():
                return
        except tk.TclError:
            return
        self._cancel_text_blur()
        self._text_modified_lock = True
        try:
            try:
                w.edit_modified(False)
            except tk.TclError:
                return
            self._text_dirty = True
            self._relayout_editor()
            self.redraw()
        finally:
            self._text_modified_lock = False

    def _editor_wheel(self, ev):
        self.on_wheel(ev)
        return "break"

    def _editor_undo(self, w):
        try:
            w.edit_undo()
        except tk.TclError:
            pass
        return "break"

    def _editor_redo(self, w):
        try:
            w.edit_redo()
        except tk.TclError:
            pass
        return "break"

    def _bind_text_editor(self, w):
        def escape(_e=None):
            self._end_text_edit()
            return "break"

        def tab(_e=None):
            w.insert("insert", "    ")
            return "break"

        def select_all(_e=None):
            w.tag_remove("sel", "1.0", "end")
            w.tag_add("sel", "1.0", "end-1c")
            return "break"

        w.bind("<Escape>", escape)
        w.bind("<Tab>", tab)
        w.bind("<Command-z>", lambda _e, widget=w: self._editor_undo(widget))
        w.bind("<Control-z>", lambda _e, widget=w: self._editor_undo(widget))
        w.bind("<Command-y>", lambda _e, widget=w: self._editor_redo(widget))
        w.bind("<Control-y>", lambda _e, widget=w: self._editor_redo(widget))
        w.bind("<Command-Shift-Z>", lambda _e, widget=w: self._editor_redo(widget))
        w.bind("<Control-Shift-Z>", lambda _e, widget=w: self._editor_redo(widget))
        w.bind("<Command-a>", select_all)
        w.bind("<Control-a>", select_all)
        w.bind("<Button-3>", self._editor_menu)
        w.bind("<FocusOut>", self._editor_focus_out)
        w.bind("<MouseWheel>", self._editor_wheel)
        w.bind("<Button-4>", self._editor_wheel)
        w.bind("<Button-5>", self._editor_wheel)
        w.bind("<<Modified>>", self._on_text_modified)

    def _editor_menu(self, _ev=None):
        tid = self.text_edit
        self._flush_text_widget()
        if tid is not None:
            self._text_style_dialog(tid)
        return "break"

    def _editor_focus_out(self, _ev=None):
        # Relayout calls update_idletasks, which would run an idle close in the middle of a keystroke.
        if self._text_ending or self._text_layout_lock or self._text_modified_lock:
            return
        self._cancel_text_blur()
        self._text_blur_job = self.after_idle(self._end_editor_if_blurred)

    def _end_editor_if_blurred(self):
        self._text_blur_job = None
        if self._text_layout_lock or self._text_modified_lock:
            self._text_blur_job = self.after_idle(self._end_editor_if_blurred)
            return
        w = self._text_widget
        if w is None or self._text_ending:
            return
        try:
            if not int(w.winfo_exists()) or self.focus_get() is w:
                return
        except tk.TclError:
            return
        self._end_text_edit()

    def _place_editor_cursor(self, at):
        w = self._text_widget
        t = self._text_by_id(self.text_edit) if self.text_edit is not None else None
        if w is None or t is None:
            return
        if at is None:
            w.mark_set("insert", "end-1c")
        else:
            x0, y0, _, _ = self._text_screen_rect(t)
            w.mark_set("insert", "@%d,%d" % (max(0, int(at[0] - x0)), max(0, int(at[1] - y0))))
        w.see("insert")

    def _begin_text_edit(self, tid, at=None, fresh=False):
        if self.text_edit == tid and self._text_widget is not None:
            self._place_editor_cursor(at)
            self._text_widget.focus_set()
            return
        if self.text_edit is not None:
            self._end_text_edit()
        t = self._text_by_id(tid)
        if t is None:
            return
        self._cancel_text_blur()
        self._text_defaults(t)
        self.text_edit = tid
        self._text_fresh = fresh
        self._text_dirty = False
        self.selected_t = {tid}
        pal = self._palette()
        fill = t.get("fill") or pal["fg"]
        font = self._text_font(t)
        w = tk.Text(
            self.canvas, wrap="word", undo=True, maxundo=200, autoseparators=True,
            bd=0, highlightthickness=0, relief="flat", padx=4, pady=2,
            width=2, height=1, takefocus=1, insertwidth=2,
            bg=pal["paper"], fg=fill, insertbackground=fill,
            selectbackground="#8eb4e8", selectforeground=fill,
            font=(font.cget("family"), int(font.cget("size"))),
        )
        w._keep_colors = True
        w.insert("1.0", t.get("text") or "")
        try:
            w.edit_modified(False)
            w.edit_reset()
        except tk.TclError:
            pass
        self._text_widget = w
        self._text_before = self._text_record(t)
        self._bind_text_editor(w)
        if not fresh:
            self._relayout_editor()
            if self._text_record(t) != self._text_before:
                self._text_dirty = True
        self._position_text_editor()
        self._place_editor_cursor(None if fresh else at)
        w.focus_set()
        self.redraw()

    def _end_text_edit(self, commit=True, redraw=True):
        if self._text_ending:
            return
        self._text_ending = True
        self._cancel_text_blur()
        try:
            w = self._text_widget
            tid = self.text_edit
            text = None
            if w is not None:
                try:
                    text = w.get("1.0", "end-1c")
                except tk.TclError:
                    text = None
                self._text_widget = None
                try:
                    w.destroy()
                except tk.TclError:
                    pass
            t = self._text_by_id(tid) if tid is not None else None
            changed = False
            if t is not None and text is not None:
                t["text"] = text
                if self._text_dirty or self._text_fresh:
                    self._fit_text_box(t)
                changed = self._text_fresh or self._text_record(t) != self._text_before
            self.text_edit = None
            self._text_before = None
            fresh = self._text_fresh
            self._text_fresh = False
            self._text_dirty = False
            if commit and t is not None and (changed or fresh):
                self.commit()
            if redraw:
                self.redraw()
            try:
                focus = self.focus_get()
            except tk.TclError:
                focus = None
            if focus is None or focus is self.canvas:
                try:
                    self.canvas.focus_set()
                except tk.TclError:
                    pass
        finally:
            self._text_ending = False

    def _blend(self, hexcol, alpha):
        h = hexcol.lstrip("#")
        if len(h) == 3: h = "".join(c * 2 for c in h)
        try:
            r, g, b = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
        except ValueError:
            r, g, b = 230, 194, 0
        a = max(0.0, min(1.0, alpha))
        return f"#{int(r*a+255*(1-a)):02x}{int(g*a+255*(1-a)):02x}{int(b*a+255*(1-a)):02x}"

    def _drawing_dialog(self):
        win = tk.Toplevel(self); win.title("Drawing"); win.configure(bg="white")
        kind = tk.StringVar(value=self.draw_kind)
        col = tk.StringVar(value=self.draw_color)
        tk.Radiobutton(win, text="Automatic highlighting", variable=kind, value="auto", fg="black", bg="white", selectcolor="white").pack(anchor="w", padx=12)
        tk.Radiobutton(win, text="Free draw", variable=kind, value="free", fg="black", bg="white", selectcolor="white").pack(anchor="w", padx=12)
        for name, hx in (("yellow", "#e6c200"), ("red", "#d62728"), ("blue", "#1f77b4"), ("green", "#2ca02c"), ("black", "#000000")):
            tk.Radiobutton(win, text=name, variable=col, value=hx, fg="black", bg="white", selectcolor="white").pack(anchor="w", padx=12)
        tr = tk.Scale(win, from_=0, to=100, orient="horizontal", bg="white", fg="black"); tr.set(int(self.draw_alpha * 100)); tr.pack(fill="x", padx=12)
        th = tk.Scale(win, from_=1, to=20, orient="horizontal", bg="white", fg="black"); th.set(int(self.draw_width)); th.pack(fill="x", padx=12)
        def sync(_=None):
            self.draw_kind, self.draw_color = kind.get(), col.get()
            self.draw_alpha, self.draw_width = tr.get() / 100.0, float(th.get())
        kind.trace_add("write", lambda *_: sync())
        col.trace_add("write", lambda *_: sync())
        tr.configure(command=lambda _=None: sync())
        th.configure(command=lambda _=None: sync())
        tk.Label(win, text="Drawing is already on. Draw on the board.", fg="black", bg="white").pack(anchor="w", padx=12, pady=4)
        flat_button(win, text="Close", fg="black", bg="white", command=win.destroy).pack(pady=8)

    def _drawing_down(self, sx, sy, vid, eid):
        if self.draw_kind == "auto":
            if vid is not None:
                self.drawings.append({"id": self.next_did, "kind": "vhl", "vid": vid, "color": self.draw_color, "alpha": self.draw_alpha, "width": self.draw_width})
                self.next_did += 1; self.commit(); self.redraw()
            elif eid is not None:
                self.drawings.append({"id": self.next_did, "kind": "ehl", "eid": eid, "color": self.draw_color, "alpha": self.draw_alpha, "width": self.draw_width})
                self.next_did += 1; self.commit(); self.redraw()
            return
        self._stroke = {"id": self.next_did, "kind": "stroke", "points": [self.to_world(sx, sy)],
                        "color": self.draw_color, "alpha": self.draw_alpha, "width": self.draw_width / max(self.zoom, 0.05)}
        self.drag = ("stroke",)

    def _nudge_drawing(self, did, dx, dy):
        d = next((d for d in self.drawings if d["id"] == did), None)
        if d and d.get("kind") == "stroke":
            d["points"] = [(x + dx, y + dy) for x, y in d.get("points", [])]

    def hit_drawing(self, sx, sy):
        for d in reversed(self.drawings):
            if d.get("kind") != "stroke":
                continue
            pts = d.get("points") or []
            for i in range(len(pts) - 1):
                if self._seg_dist(self.to_screen(*pts[i]), self.to_screen(*pts[i + 1]), sx, sy) <= max(4, d.get("width", 2) * self.zoom):
                    return d["id"]
        return None

    def _draw_drawing(self, d):
        col = self._blend(d.get("color", "#e6c200"), d.get("alpha", 0.5))
        w = max(1, d.get("width", 2) * self.zoom)
        if d.get("kind") == "stroke":
            pts = d.get("points") or []
            if len(pts) < 2: return
            flat = []
            for x, y in pts:
                sx, sy = self.to_screen(x, y); flat.extend([sx, sy])
            self.canvas.create_line(*flat, fill=col, width=w, smooth=True, capstyle="round")
            if d["id"] in self.selected_d:
                self.canvas.create_line(*flat, fill="#22a35a", width=max(1, w * 0.35))
        elif d.get("kind") == "vhl":
            v = self.v_by_id(d.get("vid"))
            if not v: return
            x, y = self.to_screen(v["x"], v["y"]); pad = VERTEX_R + 4 + w
            self.canvas.create_oval(x - pad, y - pad, x + pad, y + pad, outline=col, width=max(2, w))
        elif d.get("kind") == "ehl":
            e = next((e for e in self.edges if e["id"] == d.get("eid")), None)
            if e: self._draw_edge_colored(e, col)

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
            if not p: continue
            x, y = self.to_screen(p["x"], p["y"])
            c.create_oval(x - VERTEX_R - 5, y - VERTEX_R - 5, x + VERTEX_R + 5, y + VERTEX_R + 5, outline="#e10600", width=3)
        self._draw_overlay_preview()
        for d in self.drawings:
            self._draw_drawing(d)
        if self._stroke and self._stroke.get("points"):
            self._draw_drawing(self._stroke)
        for t in self.texts:
            self._draw_text(t)
        for vid in self.selected_v:
            p = self.v_by_id(vid)
            if not p: continue
            x, y = self.to_screen(p["x"], p["y"])
            c.create_oval(x - VERTEX_R - 3, y - VERTEX_R - 3, x + VERTEX_R + 3, y + VERTEX_R + 3, outline="#22a35a", width=3)
        for eid in self.selected_e:
            e = next((e for e in self.edges if e["id"] == eid), None)
            if e: self._draw_edge_overlay(e)
        for vid in self.yellow_v:
            pnt = self.v_by_id(vid)
            if not pnt: continue
            x, y = self.to_screen(pnt["x"], pnt["y"])
            c.create_oval(x - VERTEX_R - 4, y - VERTEX_R - 4, x + VERTEX_R + 4, y + VERTEX_R + 4, outline="#e6c200", width=3)
        for vid, col in self.paint_verts:
            pnt = self.v_by_id(vid)
            if not pnt: continue
            x, y = self.to_screen(pnt["x"], pnt["y"])
            c.create_oval(x - VERTEX_R - 5, y - VERTEX_R - 5, x + VERTEX_R + 5, y + VERTEX_R + 5, outline=col, width=3)
        for eid, col in self.paint_edges:
            e = next((e for e in self.edges if e["id"] == eid), None)
            if e: self._draw_edge_colored(e, col)
        if self.marquee:
            x0, y0, x1, y1 = self.marquee
            c.create_rectangle(x0, y0, x1, y1, outline="#3a8fc4", fill="", width=1, dash=(4, 3))
        if self.pending is not None:
            p = self.v_by_id(self.pending)
            if p:
                x, y = self.to_screen(p["x"], p["y"])
                c.create_oval(x - VERTEX_R - 4, y - VERTEX_R - 4, x + VERTEX_R + 4, y + VERTEX_R + 4, outline="#c45c26", width=2)
        self._position_text_editor()

    def _draw_grid(self):
        c = self.canvas
        w = c.winfo_width() or 800; h = c.winfo_height() or 600
        x0, y0 = self.to_world(0, h); x1, y1 = self.to_world(w, 0)
        i0, i1 = int(math.floor(x0 / GRID)) - 1, int(math.ceil(x1 / GRID)) + 1
        j0, j1 = int(math.floor(y0 / GRID)) - 1, int(math.ceil(y1 / GRID)) + 1
        for i in range(i0, i1 + 1):
            sx0, _ = self.to_screen(i * GRID, y0)
            pal = self._palette()
            c.create_line(sx0, 0, sx0, h, fill=pal["axis"] if i == 0 else pal["grid"], width=2 if i == 0 else 1)
        for j in range(j0, j1 + 1):
            _, sy0 = self.to_screen(x0, j * GRID)
            pal = self._palette()
            c.create_line(0, sy0, w, sy0, fill=pal["axis"] if j == 0 else pal["grid"], width=2 if j == 0 else 1)

    def _draw_vertex(self, v):
        x, y = self.to_screen(v["x"], v["y"])
        pal = self._palette()
        self.canvas.create_oval(x - VERTEX_R, y - VERTEX_R, x + VERTEX_R, y + VERTEX_R,
                                fill=v.get("fill") or pal["vertex"], outline=pal["vline"], width=2)
        if v.get("label"):
            self.canvas.create_text(x, y, text=str(v["label"]), fill=pal["fg"], font=("Helvetica", 11, "bold"))
        if self.ecc_on and v["id"] in self.ecc_map:
            self.canvas.create_text(x + VERTEX_R + 16, y - VERTEX_R, text=f"ϵ={self.ecc_map[v['id']]}", fill=pal["fg"], font=("Helvetica", 9))

    def _draw_edge(self, e):
        u, v = self.v_by_id(e["u"]), self.v_by_id(e["v"])
        if not u or not v: return
        wtxt = self.edge_weight_display(e)
        if e["u"] == e["v"]:
            hx, hy = self.to_screen(e["loop_hx"], e["loop_hy"])
            ux, uy = self.to_screen(u["x"], u["y"])
            self.canvas.create_line(ux, uy, hx, hy, ux, uy, smooth=True, width=2, fill=self._palette()["edge"],
                                    arrow=tk.LAST if e["directed"] else tk.NONE)
            self.canvas.create_rectangle(hx - HANDLE_R, hy - HANDLE_R, hx + HANDLE_R, hy + HANDLE_R, fill="#f3d27a", outline="#7a5b12")
            self.canvas.create_text(hx + 12, hy - 12, text=wtxt, fill=self._palette()["fg"], font=("Helvetica", 9))
            return
        off = self._multi_offset(e)
        x1, y1 = self.to_screen(u["x"] + off[0], u["y"] + off[1])
        x2, y2 = self.to_screen(v["x"] + off[0], v["y"] + off[1])
        self.canvas.create_line(x1, y1, x2, y2, width=2, fill=self._palette()["edge"], arrow=tk.LAST if e["directed"] else tk.NONE)
        self.canvas.create_text((x1 + x2) / 2, (y1 + y2) / 2 - 10, text=wtxt, fill=self._palette()["fg"], font=("Helvetica", 9))

    def _draw_edge_overlay(self, e):
        self._draw_edge_colored(e, "#22a35a")

    def _draw_edge_colored(self, e, col):
        u, v = self.v_by_id(e["u"]), self.v_by_id(e["v"])
        if not u or not v: return
        if e["u"] == e["v"]:
            hx, hy = self.to_screen(e["loop_hx"], e["loop_hy"])
            ux, uy = self.to_screen(u["x"], u["y"])
            self.canvas.create_line(ux, uy, hx, hy, ux, uy, smooth=True, width=4, fill=col)
            return
        off = self._multi_offset(e)
        x1, y1 = self.to_screen(u["x"] + off[0], u["y"] + off[1])
        x2, y2 = self.to_screen(v["x"] + off[0], v["y"] + off[1])
        self.canvas.create_line(x1, y1, x2, y2, width=4, fill=col)

    def _vlabel(self, v):
        return v["label"] if v and v.get("label") else (f"id{v['id']}" if v else "?")

    def _assign_sig(self, v, display):
        base = (display or "").strip() or f"id{v['id']}"
        used = {o.get("sig") for o in self.vertices if o is not v and o.get("sig")}
        if base not in used:
            v["sig"] = base
            return
        n = 2
        while f"{base}{n}" in used:
            n += 1
        v["sig"] = f"{base}{n}"

    def _ensure_sigs(self):
        for v in self.vertices:
            if not v.get("sig"):
                self._assign_sig(v, v.get("label") or f"id{v['id']}")

    def _vsig(self, v):
        if not v:
            return "?"
        if not v.get("sig"):
            self._assign_sig(v, v.get("label") or f"id{v['id']}")
        return v["sig"]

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

    def _active_subgraph(self):
        if not self.selected_v and not self.selected_e:
            return list(self.vertices), list(self.edges)
        vids = set(self.selected_v)
        for e in self.edges:
            if e["id"] in self.selected_e:
                vids.add(e["u"]); vids.add(e["v"])
        verts = [v for v in self.vertices if v["id"] in vids]
        edges = [e for e in self.edges if e["id"] in self.selected_e or (e["u"] in self.selected_v and e["v"] in self.selected_v)]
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
            if e["u"] in nb: nb[e["u"]].add(e["v"])
            if e["v"] in nb: nb[e["v"]].add(e["u"])
        return nb

    def _degree_map(self):
        verts, edges = self._active_subgraph()
        deg = {v["id"]: 0 for v in verts}
        for e in edges:
            if e["u"] == e["v"]:
                if e["u"] in deg: deg[e["u"]] += 2
            else:
                if e["u"] in deg: deg[e["u"]] += 1
                if e["v"] in deg: deg[e["v"]] += 1
        return deg

    def _parse_color(self, text, default="#d62728"):
        t = (text or "").strip().lower()
        named = {"red": "#d62728", "blue": "#1f77b4", "green": "#2ca02c", "yellow": "#e6c200",
                 "orange": "#ff7f0e", "purple": "#9467bd", "black": "#000000", "cyan": "#17becf"}
        if t in named: return named[t]
        if t.startswith("#") and len(t) in (4, 7): return t
        return default

    def _result_window(self, title, body):
        self._record(title, body)
        win = tk.Toplevel(self); win.title(title); win.configure(bg="white")
        tk.Label(win, text=title, fg="black", bg="white", font=("Helvetica", 12, "bold")).pack(anchor="w", padx=12, pady=(10, 4))
        box = tk.Text(win, width=52, height=14, fg="black", bg="white", wrap="word")
        box.pack(fill="both", expand=True, padx=12, pady=6)
        box.insert("1.0", self._scope_note() + "\n\n" + body)
        box.configure(state="disabled")
        return win

    def analyze_dialog(self):
        win = tk.Toplevel(self); win.title("Analyze"); win.configure(bg="white")
        win.geometry("980x420")
        rows = [
            ("Total Vertex Amount", self._an_nverts), ("Degree Per Vertex", self._an_deg_each),
            ("Maximal Vertex", self._an_max_vertex), ("Total Edges", self._an_nedges),
            ("Total Cut-Vertices", self._an_cuts), ("Total Cut-Edges", self._an_bridges),
            ("Bipartite", self._an_bipartite), ("Complete Graph?", self._an_complete),
            ("k-regular graph?", self._an_regular), ("Cycle Present?", self._an_cycles),
            ("Eulerian Path", self._an_euler), ("Color Vertices", self._an_color_vertices),
            ("Tree or Forest?", self._an_tree_forest), ("Walk Analysis", lambda: WalkWizard(self)),
            ("Metrics", self._an_metrics), ("Form Subgraph", self._an_subgraph),
            ("Kruskal", self._an_kruskal), ("Dijkstra", self._an_dijkstra),
            ("Complete Analysis", self._an_complete),
        ]
        host = tk.Frame(win, bg="white")
        host.pack(fill="both", expand=True, padx=8, pady=8)
        widgets = []
        for name, fn in rows:
            row = tk.Frame(host, bg="white")
            tk.Label(row, text=name, fg="black", bg="white", anchor="w").pack(side="left", fill="x", expand=True)
            flat_button(row, text="View", fg="black", bg="white", command=fn).pack(side="right")
            widgets.append(row)
        self._reflow_widgets(win, host, widgets, 230)
        flat_button(win, text="Clear highlights", fg="black", bg="white", command=self._clear_paints).pack(pady=6)

    def _clear_paints(self):
        self.yellow_v.clear(); self.paint_verts.clear(); self.paint_edges.clear(); self.redraw()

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

    def _an_complete(self):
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
        win = tk.Toplevel(self); win.title("Bipartite"); win.configure(bg="white")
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
        for e in self.edges:
            if {e["u"], e["v"]} == {a, b}:
                return e["id"]
        return None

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

    def _on_return(self, ev=None):
        w = self.focus_get()
        if w is not None and w.winfo_class() in ("Entry", "Text"):
            return
        if self.tool == "linegraph" or self.linegraph_armed:
            self._build_line_graph()

    def _on_space(self, ev=None):
        w = self.focus_get()
        if w is not None and w.winfo_class() in ("Entry", "Text", "TEntry"):
            return
        if self.tool != "physics" and not self.physics_on:
            return
        if not self.physics_scope and not self.physics_on:
            return
        if not self.physics_on:
            self.physics_on = True
            self.physics_paused = False
            self._paint_tools()
            self._physics_tick()
            return
        self.physics_paused = not self.physics_paused
        if self.physics_paused:
            if self.physics_job is not None:
                try: self.after_cancel(self.physics_job)
                except Exception: pass
                self.physics_job = None
            self.status.config(text="Tool: Simulated physics  |  paused (space)")
            return
        self._status()
        self._physics_tick()

    def _linegraph_tool(self):
        if self.selected_v or self.selected_e:
            self._build_line_graph(); return
        self.linegraph_armed = True
        self.status.config(text="Line Graph: highlight a graph, then press Enter.")

    def _build_line_graph(self):
        self.linegraph_armed = False
        verts, edges = self._active_subgraph()
        if not self.selected_v and not self.selected_e:
            messagebox.showerror("Line Graph", "Highlight a graph first, then press Enter."); return
        if not edges:
            messagebox.showerror("Line Graph", "error"); return
        try:
            pos = []
            for e in edges:
                u, w = self.v_by_id(e["u"]), self.v_by_id(e["v"])
                pos.append(((u["x"] + w["x"]) / 2, (u["y"] + w["y"]) / 2))
            pairs = []
            for i, a in enumerate(edges):
                sa = {a["u"], a["v"]}
                for j in range(i + 1, len(edges)):
                    if sa & {edges[j]["u"], edges[j]["v"]}:
                        pairs.append((i, j))
            self._insert_named_graph(pos, pairs)
        except Exception:
            messagebox.showerror("Line Graph", "error")

    def _import_tree_dialog(self):
        win = tk.Toplevel(self); win.title("Import tree"); win.configure(bg="white")
        fields = {}
        for name in ("Vertices", "Leaves", "maximum degree"):
            row = tk.Frame(win, bg="white"); row.pack(anchor="w", padx=12, pady=4)
            tk.Label(row, text=name + "?", fg="black", bg="white").pack(side="left")
            e = tk.Entry(row, width=8, fg="black", bg="white"); e.pack(side="left", padx=6)
            fields[name] = e
        rooted = tk.StringVar(value="unrooted")
        tk.Radiobutton(win, text="Rooted", variable=rooted, value="rooted", fg="black", bg="white", selectcolor="white").pack(anchor="w", padx=12)
        tk.Radiobutton(win, text="Unrooted", variable=rooted, value="unrooted", fg="black", bg="white", selectcolor="white").pack(anchor="w", padx=12)
        def go():
            raw = {k: fields[k].get().strip() for k in fields}
            if any(not raw[k] for k in raw):
                messagebox.showerror("Import tree", "Invalid selection", parent=win); return
            try:
                n, L, D = int(raw["Vertices"]), int(raw["Leaves"]), int(raw["maximum degree"])
            except ValueError:
                messagebox.showerror("Import tree", "Invalid selection", parent=win); return
            built = self._make_tree(n, L, D, rooted.get() == "rooted")
            if built is None:
                messagebox.showerror("Import tree", "Invalid selection", parent=win); return
            pos, ed, root = built
            self._insert_named_graph(pos, ed)
            if root is not None:
                rv = self.vertices[-n + root]
                rv["label"] = ((rv.get("label") or "") + " R").strip()
                self._assign_sig(rv, rv["label"])
            win.destroy()
        flat_button(win, text="Import", fg="black", bg="white", command=go).pack(pady=8)

    def _make_tree(self, n, L, D, rooted):
        if n < 1 or L < 0 or D < 0: return None
        if n == 1:
            return ([(0.0, 0.0)], [], 0 if rooted else None) if L in (0, 1) else None
        if n == 2:
            return ([(-GRID, 0), (GRID, 0)], [(0, 1)], 0 if rooted else None) if L == 2 and D >= 1 else None
        if L < 2 or L > n - 1 or D < 2: return None
        internal = n - L; remain = 2 * (n - 1) - L
        if remain < 2 * internal or remain > D * internal: return None
        degs = [1] * L + [2] * internal
        extra = remain - 2 * internal; i = L
        while extra > 0 and i < n:
            take = min(D - degs[i], extra); degs[i] += take; extra -= take; i += 1
        if extra != 0: return None
        need = degs[:]; edges = []
        pending = [i for i in range(n) if need[i] == 1]
        internals = [i for i in range(n) if need[i] >= 2]
        while pending and internals:
            leaf = pending.pop(); internals.sort(key=lambda i: -need[i]); parent = internals[0]
            edges.append((leaf, parent)); need[leaf] -= 1; need[parent] -= 1
            if need[parent] == 1:
                internals.pop(0); pending.append(parent)
            elif need[parent] <= 0:
                internals.pop(0)
        left = [i for i in range(n) if need[i] > 0]
        for a, b in zip(left, left[1:]):
            edges.append((a, b)); need[a] -= 1; need[b] -= 1
        if len(edges) != n - 1: return None
        if rooted:
            root = max(range(n), key=lambda i: degs[i])
            adj = {i: [] for i in range(n)}
            for a, b in edges:
                adj[a].append(b); adj[b].append(a)
            layer = {root: 0}; q = [root]
            while q:
                u = q.pop(0)
                for v in adj[u]:
                    if v not in layer:
                        layer[v] = layer[u] + 1; q.append(v)
            buckets = {}
            for i, lev in layer.items():
                buckets.setdefault(lev, []).append(i)
            xy = {}
            for lev, ids in buckets.items():
                for j, i in enumerate(ids):
                    xy[i] = ((j - (len(ids) - 1) / 2) * 1.6 * GRID, -lev * 1.6 * GRID)
            return [xy[i] for i in range(n)], edges, root
        pos, _ = self._cycle(max(n, 3))
        return pos[:n], edges, None

    def _an_tree_forest(self):
        win = tk.Toplevel(self); win.title("Tree or Forest?"); win.configure(bg="white")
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
        win = tk.Toplevel(self); win.title("Metrics"); win.configure(bg="white")
        win.geometry("720x260")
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
        win = tk.Toplevel(self); win.title("Form Subgraph"); win.configure(bg="white")
        flat_button(win, text="Generate complement", fg="black", bg="white",
                  command=lambda: (self._make_complement(), win.destroy())).pack(padx=12, pady=6)
        flat_button(win, text="Generate spanning tree", fg="black", bg="white",
                  command=lambda: (self._make_spanning(), win.destroy())).pack(padx=12, pady=6)

    def _make_complement(self):
        verts, edges = self._active_subgraph(); ids = [v["id"] for v in verts]
        present = {tuple(sorted((e["u"], e["v"]))) for e in edges if e["u"] != e["v"]}
        pos = [(self.v_by_id(i)["x"], self.v_by_id(i)["y"]) for i in ids]
        pairs = [(a, b) for a in range(len(ids)) for b in range(a + 1, len(ids)) if tuple(sorted((ids[a], ids[b]))) not in present]
        self._insert_named_graph(pos, pairs)

    def _make_spanning(self):
        verts, _ = self._active_subgraph(); nb = self._undirected_neighbors(); ids = [v["id"] for v in verts]
        seen, pairs, idx = set(), [], {vid: i for i, vid in enumerate(ids)}
        for s in ids:
            if s in seen: continue
            seen.add(s); q = [s]
            while q:
                u = q.pop(0)
                for v in nb.get(u, []):
                    if v not in seen:
                        seen.add(v); pairs.append((idx[u], idx[v])); q.append(v)
        pos = [(self.v_by_id(i)["x"], self.v_by_id(i)["y"]) for i in ids]
        self._insert_named_graph(pos, pairs)

    def _overlay_items(self):
        items = []
        for t in self.texts:
            clip = t["text"][:24] + ("…" if len(t["text"]) > 24 else "")
            items.append(("text", t["id"], f"Text box: {clip}"))
        for d in self.drawings:
            name = {"stroke": "Freehand drawing", "vhl": "Vertex highlighting", "ehl": "Edge highlighting"}.get(d.get("kind"), "Drawing")
            items.append(("draw", d["id"], name))
        for eid, _c in self.paint_edges:
            e = next((e for e in self.edges if e["id"] == eid), None)
            lab = f"Path highlighting {self._vlabel(self.v_by_id(e['u']))}–{self._vlabel(self.v_by_id(e['v']))}" if e else "Path highlighting"
            items.append(("paint_e", eid, lab))
        for vid, _c in self.paint_verts:
            items.append(("paint_v", vid, f"Vertex highlight {self._vlabel(self.v_by_id(vid))}"))
        if self.ecc_on: items.append(("ecc", 0, "Eccentricity values"))
        if self.metric_hud_text: items.append(("hud", 0, "Metrics overlay"))
        for v in self.vertices:
            if v.get("fill"): items.append(("fill", v["id"], f"Vertex fill {self._vlabel(v)}"))
        return items

    def _edit_overlays(self):
        win = tk.Toplevel(self); win.title("Edit Overlays"); win.configure(bg="white")
        self._sticky_panel(win)
        items = self._overlay_items()
        tk.Label(win, text="Toggle overlays. Selected items glow red.", fg="black", bg="white").pack(anchor="w", padx=12, pady=8)
        if not items:
            tk.Label(win, text="No overlays.", fg="black", bg="white").pack(padx=12, pady=4)
        vars_ = []
        self.overlay_sel = set()
        def toggle(i):
            key = (items[i][0], items[i][1])
            if vars_[i].get(): self.overlay_sel.add(key)
            else: self.overlay_sel.discard(key)
            self.redraw()
        for i, (_k, _ident, lab) in enumerate(items):
            var = tk.IntVar(value=0); vars_.append(var)
            tk.Checkbutton(win, text=lab, variable=var, fg="black", bg="white", selectcolor="white",
                           command=lambda i=i: toggle(i)).pack(anchor="w", padx=12)
        def delete():
            kill = set(self.overlay_sel)
            self.texts = [t for t in self.texts if ("text", t["id"]) not in kill]
            self.drawings = [d for d in self.drawings if ("draw", d["id"]) not in kill]
            self.paint_edges = [p for p in self.paint_edges if ("paint_e", p[0]) not in kill]
            self.paint_verts = [p for p in self.paint_verts if ("paint_v", p[0]) not in kill]
            if ("ecc", 0) in kill: self.ecc_on = False; self.ecc_map = {}
            if ("hud", 0) in kill: self.metric_hud_text = ""; self.hud.config(text="")
            for v in self.vertices:
                if ("fill", v["id"]) in kill: v["fill"] = None
            self.overlay_sel.clear(); self.commit(); self.redraw(); win.destroy()
        def on_close():
            self.overlay_sel.clear(); self.redraw(); win.destroy()
        flat_button(win, text="Delete selected overlays", fg="black", bg="white", command=delete).pack(pady=8)
        win.protocol("WM_DELETE_WINDOW", on_close)

    def _draw_overlay_preview(self):
        if not self.overlay_sel: return
        red = "#e10600"
        for kind, ident in self.overlay_sel:
            if kind == "paint_e":
                e = next((e for e in self.edges if e["id"] == ident), None)
                if e: self._draw_edge_colored(e, red)
            elif kind in ("paint_v", "fill"):
                p = self.v_by_id(ident)
                if p:
                    x, y = self.to_screen(p["x"], p["y"])
                    self.canvas.create_oval(x-VERTEX_R-6, y-VERTEX_R-6, x+VERTEX_R+6, y+VERTEX_R+6, outline=red, width=3)
            elif kind == "draw":
                d = next((d for d in self.drawings if d["id"] == ident), None)
                if d and d.get("kind") == "stroke" and len(d.get("points") or []) >= 2:
                    flat = []
                    for x, y in d["points"]:
                        sx, sy = self.to_screen(x, y); flat.extend([sx, sy])
                    self.canvas.create_line(*flat, fill=red, width=4, smooth=True)
            elif kind == "text":
                t = next((t for t in self.texts if t["id"] == ident), None)
                if t:
                    x0, y0, x1, y1 = self._text_screen_rect(t)
                    self.canvas.create_rectangle(x0, y0, x1, y1, outline=red, width=3)

    def _arrange_dialog(self):
        win = tk.Toplevel(self); win.title("Arrange Graph Visually"); win.configure(bg="white")
        tk.Label(win, text="Arrange Graph Visually", fg="black", bg="white",
                 font=("Helvetica", 12, "bold")).pack(anchor="w", padx=12, pady=(10, 4))
        flat_button(win, text="Arrange Tree", fg="black", bg="white",
                  command=lambda: self._arrange_tree_dialog(win)).pack(fill="x", padx=12, pady=4)
        flat_button(win, text="Extremal representation", fg="black", bg="white",
                  command=lambda: self._arrange_extremal() and win.destroy()).pack(fill="x", padx=12, pady=4)
        flat_button(win, text="Close", fg="black", bg="white", command=win.destroy).pack(pady=8)

    def _arrange_tree_dialog(self, parent):
        win = tk.Toplevel(self); win.title("Arrange Tree"); win.configure(bg="white")
        deg = tk.StringVar(value="high"); rooted = tk.StringVar(value="rooted")
        box = tk.LabelFrame(win, text="Arrange Tree:", fg="black", bg="white"); box.pack(fill="x", padx=12, pady=6)
        tk.Radiobutton(box, text="Highest degree on top", variable=deg, value="high", fg="black", bg="white", selectcolor="white").pack(anchor="w")
        tk.Radiobutton(box, text="Lowest degree on top", variable=deg, value="low", fg="black", bg="white", selectcolor="white").pack(anchor="w")
        tk.Radiobutton(box, text="Rooted", variable=rooted, value="rooted", fg="black", bg="white", selectcolor="white").pack(anchor="w")
        tk.Radiobutton(box, text="Unrooted", variable=rooted, value="unrooted", fg="black", bg="white", selectcolor="white").pack(anchor="w")
        flat_button(win, text="Arrange", fg="black", bg="white",
                  command=lambda: self._arrange_tree(deg.get()=="high", rooted.get()=="rooted") and win.destroy()).pack(pady=8)

    def _arrange_tree(self, high_on_top, rooted):
        verts, edges = self._active_subgraph()
        if not verts:
            messagebox.showerror("Arrange", "Highlight a tree first."); return False
        nb = self._undirected_neighbors(); ids = [v["id"] for v in verts]
        seen, comps, cyclic = set(), 0, False
        def dfs(u, p):
            nonlocal cyclic
            seen.add(u)
            for w in nb.get(u, []):
                if w == p: continue
                if w in seen: cyclic = True
                else: dfs(w, u)
        for i in ids:
            if i not in seen:
                comps += 1; dfs(i, None)
        if cyclic or comps != 1:
            messagebox.showerror("Arrange", "The highlight must be a single tree."); return False
        deg = {i: len(nb.get(i, [])) for i in ids}
        root = (max if high_on_top else min)(ids, key=lambda i: (deg[i], i))
        layer = {root: 0}; q = [root]
        while q:
            u = q.pop(0)
            kids = [w for w in nb.get(u, []) if w not in layer]
            kids.sort(key=lambda w: (-deg[w], w) if high_on_top else (deg[w], w))
            for w in kids:
                layer[w] = layer[u] + 1; q.append(w)
        buckets = {}
        for i, lev in layer.items():
            buckets.setdefault(lev, []).append(i)
        cx = sum(self.v_by_id(i)["x"] for i in ids) / len(ids)
        cy = sum(self.v_by_id(i)["y"] for i in ids) / len(ids)
        maxlev = max(layer.values()) if layer else 0
        for lev, group in buckets.items():
            for j, i in enumerate(group):
                v = self.v_by_id(i)
                v["x"] = cx + (j - (len(group) - 1) / 2) * 1.7 * GRID
                v["y"] = cy + (maxlev / 2 - lev) * 1.7 * GRID
        if rooted:
            rv = self.v_by_id(root)
            lab = (rv.get("label") or "").replace(" R", "").strip()
            rv["label"] = (lab + " R").strip() if lab else "R"
            self._assign_sig(rv, rv["label"])
        self.tool = "mouse"; self._paint_tools(); self.commit(); self.redraw(); return True

    def _physics_dialog(self):
        verts, edges = self._active_subgraph()
        if not verts:
            messagebox.showinfo("Simulated physics", "Highlight a graph first."); self.tool = "mouse"; return
        self.physics_scope = {v["id"] for v in verts}
        self.physics_pinned = set()
        self.physics_paused = False
        self.physics_vel = {v["id"]: (0.0, 0.0) for v in verts}
        self.physics_rest = []
        for e in edges:
            u, w = self.v_by_id(e["u"]), self.v_by_id(e["v"])
            if u and w and e["u"] != e["v"]:
                self.physics_rest.append((e["u"], e["v"], math.hypot(w["x"]-u["x"], w["y"]-u["y"]) or GRID))
        win = tk.Toplevel(self); win.title("Simulated physics"); win.configure(bg="white")
        self.physics_win = win
        self.physics_use_g = True
        self.physics_use_r = False
        use_g = tk.BooleanVar(value=True)
        use_r = tk.BooleanVar(value=False)
        tk.Label(win, text="Forces — either, or both. Space pauses and resumes.",
                 fg="black", bg="white", wraplength=280, justify="left").pack(anchor="w", padx=12, pady=(8, 2))
        tk.Checkbutton(win, text="Gravity", variable=use_g, fg="black", bg="white", selectcolor="white",
                       command=lambda: setattr(self, "physics_use_g", bool(use_g.get()))).pack(anchor="w", padx=12)
        tk.Label(win, text="Gravity strength", fg="black", bg="white").pack(anchor="w", padx=12)
        sl = tk.Scale(win, from_=0, to=20, orient="horizontal", bg="white", fg="black")
        sl.set(int(self.physics_g)); sl.pack(fill="x", padx=12)
        sl.configure(command=lambda _=None: setattr(self, "physics_g", float(sl.get())))
        tk.Checkbutton(win, text="Repulsion", variable=use_r, fg="black", bg="white", selectcolor="white",
                       command=lambda: setattr(self, "physics_use_r", bool(use_r.get()))).pack(anchor="w", padx=12, pady=(6, 0))
        tk.Label(win, text="Repulsion strength", fg="black", bg="white").pack(anchor="w", padx=12)
        sr = tk.Scale(win, from_=0, to=20, orient="horizontal", bg="white", fg="black")
        sr.set(int(self.physics_rep)); sr.pack(fill="x", padx=12)
        sr.configure(command=lambda _=None: setattr(self, "physics_rep", float(sr.get())))
        tk.Label(win, text="Click a vertex to pin it red and start.\nShift-click pins a group.\nSpace pauses. Click empty canvas to stop.",
                 fg="black", bg="white", justify="left").pack(padx=12, pady=6)
        flat_button(win, text="Stop physics", fg="black", bg="white",
                  command=lambda: self._stop_physics(commit=True)).pack(pady=6)

    def _physics_down(self, sx, sy, vid, ev):
        if vid is None or vid not in self.physics_scope:
            if vid is None:
                self._stop_physics(commit=True)
                self.tool = "mouse"
                self._paint_tools(); self._status()
            return
        if ev.state & 0x0001:
            self.physics_pinned ^= {vid}
        else:
            self.physics_pinned.add(vid)
        if not self.physics_on:
            self.physics_on = True
            self.physics_paused = False
            self._physics_tick()
        origins = {pid: (self.v_by_id(pid)["x"], self.v_by_id(pid)["y"]) for pid in self.physics_pinned if self.v_by_id(pid)}
        self.drag = ("phys", sx, sy, origins); self.redraw()

    def _physics_tick(self):
        if not self.physics_on or self.physics_paused:
            self.physics_job = None
            return
        dt = 0.35
        g = self.physics_g if self.physics_use_g else 0.0
        rep = self.physics_rep if self.physics_use_r else 0.0
        if self.physics_use_g and self.physics_use_r and g < 19.5:
            g = g * (0.22 + 0.18 * (1.0 - rep / 20.0))
        g_scale = 1.35 if (self.physics_use_g and self.physics_g >= 19.5) else 0.35
        stiff = (rep / 20.0) ** 1.4
        ids = [vid for vid in self.physics_scope if self.v_by_id(vid)]
        for vid in ids:
            if vid in self.physics_pinned:
                continue
            v = self.v_by_id(vid)
            vx, vy = self.physics_vel.get(vid, (0.0, 0.0))
            vy -= g * g_scale
            vx *= 0.90
            vy *= 0.90
            self.physics_vel[vid] = (vx, vy)
        if stiff > 0 and len(ids) >= 2:
            target = GRID * (1.15 + 2.4 * stiff)
            for _pass in range(8 if stiff > 0.8 else 1):
                for i, a_id in enumerate(ids):
                    a = self.v_by_id(a_id)
                    for b_id in ids[i + 1:]:
                        b = self.v_by_id(b_id)
                        dx, dy = b["x"] - a["x"], b["y"] - a["y"]
                        distn = math.hypot(dx, dy) or 1e-6
                        ux, uy = dx / distn, dy / distn
                        push = stiff * 36.0 / max(distn / GRID, 0.28)
                        corr = 0.0
                        if distn < target:
                            corr = (target - distn) * (0.08 + 0.85 * stiff)
                        mag = push + corr
                        pa = a_id not in self.physics_pinned
                        pb = b_id not in self.physics_pinned
                        share = 0.5 if pa and pb else 1.0
                        if pa:
                            a["x"] -= ux * mag * share * 0.05
                            a["y"] -= uy * mag * share * 0.05
                            vx, vy = self.physics_vel.get(a_id, (0.0, 0.0))
                            self.physics_vel[a_id] = (vx - ux * mag * 0.02, vy - uy * mag * 0.02)
                        if pb:
                            b["x"] += ux * mag * share * 0.05
                            b["y"] += uy * mag * share * 0.05
                            vx, vy = self.physics_vel.get(b_id, (0.0, 0.0))
                            self.physics_vel[b_id] = (vx + ux * mag * 0.02, vy + uy * mag * 0.02)
        for vid in ids:
            if vid in self.physics_pinned:
                continue
            v = self.v_by_id(vid)
            vx, vy = self.physics_vel.get(vid, (0.0, 0.0))
            v["x"] += vx * dt
            v["y"] += vy * dt
        passes = 4 if stiff > 0.85 else 12
        spring = 0.35 if stiff > 0.85 else 0.5
        for _ in range(passes):
            for u, w, L in self.physics_rest:
                a, b = self.v_by_id(u), self.v_by_id(w)
                if not a or not b:
                    continue
                dx, dy = b["x"] - a["x"], b["y"] - a["y"]
                distn = math.hypot(dx, dy) or 1e-6
                diff = (distn - L) / distn
                pa, pb = u not in self.physics_pinned, w not in self.physics_pinned
                if not pa and not pb:
                    continue
                if pa and pb:
                    a["x"] += dx * diff * spring
                    a["y"] += dy * diff * spring
                    b["x"] -= dx * diff * spring
                    b["y"] -= dy * diff * spring
                elif pa:
                    a["x"] += dx * diff
                    a["y"] += dy * diff
                else:
                    b["x"] -= dx * diff
                    b["y"] -= dy * diff
        self._stick_physics_to_floor()
        self.redraw()
        self.physics_job = self.after(16, self._physics_tick)

    def _stop_physics(self, commit=False):
        was_on = self.physics_on
        self.physics_on = False
        self.physics_paused = False
        if self.physics_job is not None:
            try: self.after_cancel(self.physics_job)
            except Exception: pass
        self.physics_job = None
        self.physics_pinned.clear()
        win = getattr(self, "physics_win", None)
        self.physics_win = None
        if win is not None:
            try: win.destroy()
            except Exception: pass
        if commit or was_on:
            self.commit()
        self.redraw()

    def convert_graph_dialog(self):
        win = tk.Toplevel(self); win.title("Convert Graph"); win.configure(bg="white")
        tk.Label(win, text="Convert Graph", fg="black", bg="white", font=("Helvetica", 12, "bold")).pack(padx=12, pady=8)
        win.geometry("640x220")
        host = tk.Frame(win, bg="white")
        host.pack(fill="both", expand=True, padx=8, pady=8)
        widgets = [
            flat_button(host, text="Convert to line graph", fg="black", bg="white",
                      command=lambda: (win.destroy(), self._build_line_graph())),
            flat_button(host, text="Convert graph to matrix", fg="black", bg="white",
                      command=lambda: (win.destroy(), self.convert_matrix())),
            flat_button(host, text="Prüfer sequence", fg="black", bg="white",
                      command=lambda: (win.destroy(), self._prufer_dialog())),
        ]
        self._reflow_widgets(win, host, widgets, 200)

    def _prufer_dialog(self):
        win = tk.Toplevel(self); win.title("Prüfer sequence"); win.configure(bg="white")
        flat_button(win, text="Graph to sequence", fg="black", bg="white",
                  command=lambda: (win.destroy(), self._prufer_from_graph())).pack(fill="x", padx=12, pady=6)
        flat_button(win, text="Sequence to graph", fg="black", bg="white",
                  command=lambda: (win.destroy(), self._prufer_to_graph())).pack(fill="x", padx=12, pady=6)

    def _prufer_from_graph(self):
        verts, edges = self._active_subgraph()
        if not self.selected_v and not self.selected_e:
            messagebox.showerror("Prüfer sequence", "Highlight a tree first."); return
        ids = [v["id"] for v in verts]
        nb = {i: set() for i in ids}
        for e in edges:
            if e["u"] != e["v"] and e["u"] in nb and e["v"] in nb:
                nb[e["u"]].add(e["v"]); nb[e["v"]].add(e["u"])
        if len(ids) < 2 or sum(len(s) for s in nb.values()) // 2 != len(ids) - 1:
            messagebox.showerror("Prüfer sequence", "The highlight must be a tree."); return
        labels = {i: self._vsig(self.v_by_id(i)) for i in ids}
        def leaf_key(i):
            lab = labels[i]
            try: return (0, int(lab.split()[0]))
            except ValueError: return (1, lab)
        adj = {i: set(nb[i]) for i in ids}; remaining = set(ids); code = []
        while len(remaining) > 2:
            leaves = [i for i in remaining if len(adj[i]) == 1]
            if not leaves:
                messagebox.showerror("Prüfer sequence", "The highlight must be a tree."); return
            leaf = min(leaves, key=leaf_key); nbr = next(iter(adj[leaf]))
            code.append(labels[nbr]); adj[nbr].discard(leaf); remaining.remove(leaf)
        text = "P={" + ",".join(str(x) for x in code) + "}"
        xs = [self.v_by_id(i)["x"] for i in ids]
        ys = [self.v_by_id(i)["y"] for i in ids]
        z = max(self.zoom, 0.05)
        screen_w, screen_h = 80.0, 28.0
        left = max(xs) + GRID
        self.texts.append({
            "id": self.next_tid,
            "x": left + (screen_w / z) / 2.0,
            "y": sum(ys) / len(ys),
            "text": text, "size": 12 / z, "font": "Helvetica",
            "fill": self._palette()["fg"],
            "w": screen_w / z, "h": screen_h / z, "lock_w": False,
        })
        self._fit_text_box(self.texts[-1])
        self.next_tid += 1
        self.commit()
        self.redraw()

    def _prufer_to_graph(self):
        raw = simpledialog.askstring("Prüfer sequence", "Enter a sequence, e.g. 2,2,1", parent=self)
        if raw is None or not raw.strip(): return
        parts = [p.strip() for p in raw.replace("{", "").replace("}", "").replace("P=", "").replace(",", " ").split() if p.strip()]
        if not parts:
            messagebox.showerror("Prüfer sequence", "Invalid selection"); return
        n = len(parts) + 2
        labels = [str(i) for i in range(1, n + 1)]
        code = []
        for p in parts:
            try:
                if 1 <= int(p) <= n: code.append(str(int(p))); continue
            except ValueError:
                pass
            messagebox.showerror("Prüfer sequence", "Invalid selection"); return
        deg = {lab: 1 for lab in labels}
        for a in code: deg[a] += 1
        edges = []; live = set(labels)
        for a in code:
            leaf = min((x for x in live if deg[x] == 1), key=lambda x: int(x))
            edges.append((labels.index(leaf), labels.index(a)))
            deg[leaf] -= 1; deg[a] -= 1; live.discard(leaf)
        left = sorted(live, key=lambda x: int(x))
        if len(left) == 2:
            edges.append((labels.index(left[0]), labels.index(left[1])))
        pos, _ = self._cycle(max(n, 3))
        self._insert_named_graph(pos[:n], edges)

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

    def save_graph(self):
        path = filedialog.asksaveasfilename(title="Save graph", defaultextension=".json",
                                            filetypes=[("Graph JSON", "*.json")], initialfile="graph.json")
        if not path: return
        with open(path, "w", encoding="utf-8") as f:
            json.dump(self.snapshot(), f, indent=2)

    def open_graph(self):
        path = filedialog.askopenfilename(title="Open graph", filetypes=[("Graph JSON", "*.json"), ("All", "*.*")])
        if not path: return
        try:
            with open(path, encoding="utf-8") as f:
                data = json.load(f)
            self.restore(data)
        except Exception as exc:
            messagebox.showerror("Open graph", f"Could not open this graph.\n{exc}")
            return
        self.commit()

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
        win = tk.Toplevel(self)
        win.title("Visualize matrix")
        win.configure(bg="white")
        win.geometry("560x520")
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
            for x in row:
                parsed = parse_num(x)
                line.append(0.0 if parsed is None else parsed)
            nums.append(line)
        peak = max((abs(x) for row in nums for x in row), default=1.0) or 1.0
        win = tk.Toplevel(self)
        win.title(title)
        win.configure(bg="white")
        win.geometry("760x600")
        tk.Label(win, text=f"{title}  —  drag to orbit, scroll to zoom", fg="black", bg="white",
                 font=("Helvetica", 12, "bold")).pack(anchor="w", padx=10, pady=(8, 2))
        mode = tk.StringVar(value="graph")
        radios = tk.Frame(win, bg="white")
        radios.pack(anchor="w", padx=10)
        tk.Radiobutton(radios, text="Graph view", variable=mode, value="graph", fg="black", bg="white",
                       selectcolor="white", command=lambda: draw()).pack(side="left")
        tk.Radiobutton(radios, text="Bar view", variable=mode, value="bar", fg="black", bg="white",
                       selectcolor="white", command=lambda: draw()).pack(side="left", padx=8)
        cv = tk.Canvas(win, bg="white", highlightthickness=1, highlightbackground="#888")
        cv.pack(fill="both", expand=True, padx=8, pady=4)
        box = tk.Text(win, height=min(8, len(matrix) + 2), fg="black", bg="white", wrap="none", relief="solid", bd=1)
        box.pack(fill="x", padx=8, pady=(0, 8))
        box.insert("1.0", "\n".join("[ " + "  ".join(row) + " ]" for row in matrix))
        box.configure(state="disabled")
        state = {"yaw": 0.7, "pitch": 0.45, "roll": 0.0, "zoom": 1.0, "panx": 0.0, "pany": 0.0,
                 "drag": None, "lx": 0, "ly": 0}

        def project(p, w, h):
            x, y, z = p[0], p[1], p[2]
            c, s = math.cos(state["yaw"]), math.sin(state["yaw"])
            x, z = x * c - z * s, x * s + z * c
            c, s = math.cos(state["pitch"]), math.sin(state["pitch"])
            y, z = y * c - z * s, y * s + z * c
            c, s = math.cos(state["roll"]), math.sin(state["roll"])
            x, y = x * c - y * s, x * s + y * c
            sc = min(w, h) * 0.28 * state["zoom"]
            return w / 2 + state["panx"] + x * sc, h / 2 + state["pany"] - y * sc

        def draw(_ev=None):
            cv.delete("all")
            w = max(cv.winfo_width(), 40)
            h = max(cv.winfo_height(), 40)
            self._draw_matrix_axes(cv, project, w, h, mode.get(), n, peak)
            if mode.get() == "bar":
                span = max(n - 1, 1)
                for i in range(n):
                    for j in range(n):
                        val = nums[i][j]
                        x = (j - (n - 1) / 2) / span * 2.2
                        z = (i - (n - 1) / 2) / span * 2.2
                        height = val / peak * 1.6
                        base = project((x, 0, z), w, h)
                        top = project((x, height, z), w, h)
                        cv.create_line(base[0], base[1], top[0], top[1], fill="#1f3b57", width=3)
                        cv.create_oval(top[0] - 3, top[1] - 3, top[0] + 3, top[1] + 3, fill="#1f3b57", outline="#1f3b57")
                        if val != 0:
                            cv.create_text(top[0] + 8, top[1], text=matrix[i][j], fill="black", anchor="w", font=("Helvetica", 9))
                return
            for e in graph_edges:
                a = project(graph_nodes[e[0]], w, h)
                b = project(graph_nodes[e[1]], w, h)
                cv.create_line(a[0], a[1], b[0], b[1], fill="#222222", width=2)
                cv.create_text((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, text=e[2], fill="black", font=("Helvetica", 10))
            for pnt in graph_nodes:
                q = project(pnt, w, h)
                cv.create_oval(q[0] - 7, q[1] - 7, q[0] + 7, q[1] + 7, fill="#1f3b57", outline="#1f3b57")
                cv.create_text(q[0] + 10, q[1] - 8, text=pnt[3], fill="black", font=("Helvetica", 11), anchor="w")

        def down(ev):
            state["drag"] = "orbit"
            state["lx"], state["ly"] = ev.x, ev.y

        def pan_down(ev):
            state["drag"] = "pan"
            state["lx"], state["ly"] = ev.x, ev.y

        def up(_ev):
            state["drag"] = None

        def move(ev):
            if not state["drag"]:
                return
            if state["drag"] == "pan":
                state["panx"] += ev.x - state["lx"]
                state["pany"] += ev.y - state["ly"]
            else:
                state["yaw"] += (ev.x - state["lx"]) * 0.01
                state["pitch"] += (ev.y - state["ly"]) * 0.01
            state["lx"], state["ly"] = ev.x, ev.y
            draw()

        def wheel(ev):
            delta = ev.delta if hasattr(ev, "delta") and ev.delta else (120 if getattr(ev, "num", 0) == 4 else -120)
            state["zoom"] = max(0.25, min(6.0, state["zoom"] * (1.12 if delta > 0 else 1 / 1.12)))
            draw()

        cv.bind("<Button-1>", down)
        cv.bind("<B1-Motion>", move)
        cv.bind("<ButtonRelease-1>", up)
        cv.bind("<Button-3>", pan_down)
        cv.bind("<B3-Motion>", move)
        cv.bind("<ButtonRelease-3>", up)
        cv.bind("<MouseWheel>", wheel)
        cv.bind("<Button-4>", wheel)
        cv.bind("<Button-5>", wheel)
        cv.bind("<Configure>", draw)
        win.after(40, draw)

    def _write_matrix_view(self, matrix, title="Matrix"):
        nodes, edges = self._matrix_nodes_edges(matrix)
        printed = "\n".join("[ " + "  ".join(row) + " ]" for row in matrix)
        html = f"""<!DOCTYPE html>
<html><head><meta charset="utf-8"><title>{title}</title>
<style>
html,body{{margin:0;height:100%;background:#fff;color:#000;font-family:Helvetica,Arial,sans-serif}}
#c{{width:100%;height:72vh;display:block;cursor:grab;background:#fff}}
pre{{padding:12px;margin:0}} h1{{font-size:16px;margin:10px 12px 0}}
</style></head><body>
<h1>{title} — drag to rotate</h1>
<canvas id="c"></canvas>
<pre>{printed}</pre>
<script>
const nodes = {json.dumps(nodes)};
const edges = {json.dumps(edges)};
const canvas = document.getElementById('c');
const ctx = canvas.getContext('2d');
let yaw = 0.7, pitch = 0.45, drag = false, lx = 0, ly = 0;
function resize(){{ canvas.width = canvas.clientWidth; canvas.height = canvas.clientHeight; draw(); }}
function project(p){{
  let x=p[0], y=p[1], z=p[2];
  let c=Math.cos(yaw), s=Math.sin(yaw);
  let x1=x*c-z*s, z1=x*s+z*c;
  c=Math.cos(pitch); s=Math.sin(pitch);
  let y1=y*c-z1*s, z2=y*s+z1*c;
  const sc = Math.min(canvas.width, canvas.height)*0.32;
  return [canvas.width/2 + x1*sc, canvas.height/2 - y1*sc];
}}
function draw(){{
  ctx.clearRect(0,0,canvas.width,canvas.height);
  ctx.strokeStyle='#222'; ctx.lineWidth=2; ctx.fillStyle='#000'; ctx.font='12px Helvetica';
  for (const e of edges){{
    const a=project(nodes[e[0]]), b=project(nodes[e[1]]);
    ctx.beginPath(); ctx.moveTo(a[0],a[1]); ctx.lineTo(b[0],b[1]); ctx.stroke();
    ctx.fillText(e[2], (a[0]+b[0])/2, (a[1]+b[1])/2);
  }}
  for (const p of nodes){{
    const q=project(p);
    ctx.beginPath(); ctx.arc(q[0],q[1],7,0,6.3); ctx.fillStyle='#1f3b57'; ctx.fill();
    ctx.fillStyle='#000'; ctx.fillText(p[3], q[0]+9, q[1]-8);
  }}
}}
canvas.addEventListener('mousedown', e=>{{drag=true; lx=e.clientX; ly=e.clientY;}});
window.addEventListener('mouseup', ()=>{{drag=false;}});
window.addEventListener('mousemove', e=>{{
  if(!drag) return;
  yaw += (e.clientX-lx)*0.01; pitch = Math.max(-1.4, Math.min(1.4, pitch+(e.clientY-ly)*0.01));
  lx=e.clientX; ly=e.clientY; draw();
}});
window.addEventListener('resize', resize); resize();
</script></body></html>
"""
        path = os.path.join(tempfile.gettempdir(), "graph_editor_matrix_view.html")
        with open(path, "w", encoding="utf-8") as f:
            f.write(html)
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


    def _edge_weight_num(self, e):
        n = parse_num(e.get("user_weight"))
        if n is None:
            return self.edge_length(e) / SCALE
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
        win = tk.Toplevel(self)
        win.title(title)
        win.configure(bg="white")
        win.geometry("560x460")
        tk.Label(win, text=title, fg="black", bg="white", font=("Helvetica", 12, "bold")).pack(anchor="w", padx=12, pady=(10, 4))
        box = tk.Text(win, width=62, height=18, fg="black", bg="white", wrap="word")
        box.pack(fill="both", expand=True, padx=12, pady=6)
        box.insert("1.0", body)
        box.configure(state="disabled")
        flat_button(win, text="Export .txt", fg="black", bg="white",
                  command=lambda: self._export_text(title, body)).pack(pady=8)
        return win

    def _highlight_choice(self, title, runner):
        win = tk.Toplevel(self)
        win.title(title)
        win.configure(bg="white")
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

    def _an_complete(self):
        sections = self._complete_sections()
        if not sections:
            self._report_popup("Complete Analysis", "Nothing in scope to analyze.")
            return
        body = self._scope_note() + "\n\n" + "\n\n".join(f"{name}\n{text}" for name, text in sections)
        for name, text in sections:
            self._record(name, text)
        self._report_popup("Complete Analysis", body)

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
        _color, bip = self._bipartition()
        out.append(("Bipartite", "Yes" if bip else "No"))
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
        win = tk.Toplevel(self)
        win.title("Display Data")
        win.configure(bg="white")
        win.geometry("560x460")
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


    def _reflow_widgets(self, win, host, widgets, min_col):
        state = {"cols": None, "job": None}

        def layout():
            state["job"] = None
            width = max(win.winfo_width() - 28, min_col)
            cols = max(1, min(len(widgets), int(width // min_col)))
            if cols == state["cols"]:
                return
            state["cols"] = cols
            for c in range(max(len(widgets), 1)):
                host.columnconfigure(c, weight=1 if c < cols else 0)
            for i, widget in enumerate(widgets):
                widget.grid(row=i // cols, column=i % cols, sticky="ew", padx=4, pady=3)

        def schedule(ev=None):
            if ev is not None and ev.widget is not win:
                return
            if state["job"] is not None:
                win.after_cancel(state["job"])
            state["job"] = win.after(40, layout)

        win.bind("<Configure>", schedule, add="+")
        win.after(60, layout)

    def _stick_physics_to_floor(self):
        height = self.canvas.winfo_height() or 600
        floor = self.to_world(0, max(0, height - VERTEX_R - 6))[1]
        for vid in list(self.physics_scope):
            v = self.v_by_id(vid)
            if not v or v["y"] >= floor:
                continue
            v["y"] = floor
            vx, vy = self.physics_vel.get(vid, (0.0, 0.0))
            self.physics_vel[vid] = (0.0, 0.0)

    def _text_style_dialog(self, tid):
        t = next((item for item in self.texts if item["id"] == tid), None)
        if not t:
            return
        self._text_defaults(t)
        win = tk.Toplevel(self)
        win.title("Text box")
        win.configure(bg="white")
        tk.Label(win, text="Font", fg="black", bg="white").pack(anchor="w", padx=12, pady=(8, 2))
        fonts = [
            ("Arial", "Arial"),
            ("Helvetica", "Helvetica"),
            ("Times New Roman", "Times New Roman"),
            ("Comic Sans", "Comic Sans MS"),
            ("Computer Modern", "CMU Serif"),
        ]
        family = tk.StringVar(value=t.get("font") or "Helvetica")
        for lab, val in fonts:
            tk.Radiobutton(win, text=lab, variable=family, value=val, fg="black", bg="white",
                           selectcolor="white").pack(anchor="w", padx=16)
        tk.Label(win, text="Size", fg="black", bg="white").pack(anchor="w", padx=12)
        size = tk.Scale(win, from_=8, to=72, orient="horizontal", bg="white", fg="black")
        size.set(max(8, int(round(t.get("size", 12) * self.zoom))))
        size.pack(fill="x", padx=12)
        tk.Label(win, text="Color", fg="black", bg="white").pack(anchor="w", padx=12)
        color = tk.StringVar(value=t.get("fill") or "#000000")
        row = tk.Frame(win, bg="white")
        row.pack(anchor="w", padx=12)
        for lab, hx in (("black", "#000000"), ("blue", "#1f77b4"), ("red", "#d62728"), ("green", "#2ca02c")):
            tk.Radiobutton(row, text=lab, variable=color, value=hx, fg="black", bg="white",
                           selectcolor="white").pack(side="left")
        tk.Label(win, text="Box width", fg="black", bg="white").pack(anchor="w", padx=12)
        width = tk.Scale(win, from_=40, to=600, orient="horizontal", bg="white", fg="black")
        width.set(max(40, int(t["w"])))
        width.pack(fill="x", padx=12)
        tk.Label(win, text="Box height", fg="black", bg="white").pack(anchor="w", padx=12)
        height = tk.Scale(win, from_=24, to=400, orient="horizontal", bg="white", fg="black")
        height.set(max(24, int(t["h"])))
        height.pack(fill="x", padx=12)

        def apply():
            z = max(self.zoom, 0.05)
            t["font"] = family.get()
            t["fill"] = color.get()
            t["size"] = size.get() / z
            t["w"] = max(GRID * 0.6, float(width.get()))
            t["h"] = max(GRID * 0.4, float(height.get()))
            t["lock_w"] = True
            t["min_h"] = t["h"]
            self._fit_text_box(t)
            if self.text_edit == tid and self._text_widget is not None:
                self._sync_editor_style()
                self._text_before = self._text_record(t)
                self._text_dirty = False
            self.commit()
            self.redraw()
            win.destroy()

        flat_button(win, text="Apply", fg="black", bg="white", command=apply).pack(pady=8)

    def _draw_matrix_axes(self, cv, project, w, h, mode, n, peak):
        if mode == "bar":
            span = max(n - 1, 1)
            x0, x1, y0, y1, z0, z1 = -1.5, 1.5, -1.5, 1.8, -1.5, 1.5
            xticks = [((j - (n - 1) / 2) / span * 2.2, str(j + 1)) for j in range(n)]
            zticks = [((i - (n - 1) / 2) / span * 2.2, str(i + 1)) for i in range(n)]
            step = 1 if peak <= 8 else max(1, int(round(peak / 6)))
            yticks = []
            k = -int(math.ceil(peak))
            while k <= int(math.ceil(peak)):
                yticks.append((k / peak * 1.6, str(k)))
                k += step
            if not yticks:
                yticks = [(0, "0")]
        else:
            x0, x1, y0, y1, z0, z1 = -1.7, 1.7, -1.7, 1.7, -1.7, 1.7
            xticks = [(v, str(v)) for v in (-1, 0, 1)]
            yticks = list(xticks)
            zticks = list(xticks)
        specs = [
            ((x0, 0, 0), (x1, 0, 0), "#d62728", "x", xticks, 0),
            ((0, y0, 0), (0, y1, 0), "#2ca02c", "y", yticks, 1),
            ((0, 0, z0), (0, 0, z1), "#1f77b4", "z", zticks, 2),
        ]
        for start, end, col, name, ticks, axis in specs:
            pa, pb = project(start, w, h), project(end, w, h)
            cv.create_line(pa[0], pa[1], pb[0], pb[1], fill=col, width=2)
            cv.create_text(pb[0] + 14, pb[1], text=name, fill=col, font=("Helvetica", 14, "bold"), anchor="w")
            last = None
            for val, lab in ticks:
                pt = [0.0, 0.0, 0.0]
                pt[axis] = val
                q = project(tuple(pt), w, h)
                if last is not None and dist(last, q) < 22:
                    continue
                last = q
                cv.create_line(q[0] - 4, q[1], q[0] + 4, q[1], fill=col, width=2)
                cv.create_text(q[0] + 8, q[1] + 12, text=lab, fill="black", font=("Helvetica", 10), anchor="w")

    def _sticky_panel(self, win):
        box = tk.LabelFrame(win, text="Snap program windows", fg="black", bg="white")
        box.pack(fill="x", padx=12, pady=8)
        tk.Label(box, text="Pick a side, then attach one open window. One window per side. No chains.",
                 fg="black", bg="white", wraplength=360, justify="left").pack(anchor="w", padx=8, pady=4)
        row = tk.Frame(box, bg="white")
        row.pack(anchor="w", padx=8)
        for side in ("left", "right", "top", "bottom"):
            flat_button(row, text=side, fg="black", bg="white",
                      command=lambda s=side: self._set_sticky_side(s)).pack(side="left", padx=3)
        flat_button(row, text="Disable stickiness", fg="black", bg="white",
                  command=self._disable_stickiness).pack(side="left", padx=6)
        host = tk.Frame(box, bg="white")
        host.pack(fill="x", padx=8, pady=4)

        def refresh():
            for child in host.winfo_children():
                child.destroy()
            side = self.sticky_side or "none"
            tk.Label(host, text=f"Sticky side: {side}", fg="black", bg="white").pack(anchor="w")
            found = False
            for popup in self.winfo_children():
                if not isinstance(popup, tk.Toplevel) or popup is win:
                    continue
                try:
                    if not popup.winfo_exists():
                        continue
                    title = popup.title() or "Window"
                except Exception:
                    continue
                found = True
                line = tk.Frame(host, bg="white")
                line.pack(fill="x", pady=1)
                tk.Label(line, text=title, fg="black", bg="white", anchor="w").pack(side="left", fill="x", expand=True)
                flat_button(line, text="Attach", fg="black", bg="white",
                          command=lambda p=popup: self._attach_stuck(p)).pack(side="right")
            if not found:
                tk.Label(host, text="No other program windows are open.", fg="black", bg="white").pack(anchor="w")

        refresh()
        flat_button(box, text="Refresh window list", fg="black", bg="white", command=refresh).pack(anchor="w", padx=8, pady=4)

    def _detach_popup(self, popup):
        for side, attached in list(self.stuck.items()):
            if attached is popup:
                self.stuck.pop(side, None)
        try:
            popup.unbind("<Configure>")
        except Exception:
            pass

    def _set_sticky_side(self, side):
        for popup in list(self.stuck.values()):
            self._detach_popup(popup)
        self.stuck.clear()
        self.sticky_side = side
        self.status.config(text=f"Sticky side: {side}. Attach a window from Edit Overlays.")

    def _disable_stickiness(self):
        self.sticky_side = None
        for popup in list(self.stuck.values()):
            self._detach_popup(popup)
        self.stuck.clear()
        self.status.config(text="Stickiness off")

    def _attach_stuck(self, popup):
        side = self.sticky_side
        if side not in ("left", "right", "top", "bottom"):
            messagebox.showinfo("Snap", "Choose left, right, top, or bottom first.")
            return
        self._detach_popup(popup)
        previous = self.stuck.get(side)
        if previous is not None and previous is not popup:
            self._detach_popup(previous)
        self.stuck[side] = popup
        self._place_stuck(side)

    def _place_stuck(self, side):
        popup = self.stuck.get(side)
        if popup is None:
            return
        try:
            if not popup.winfo_exists():
                self.stuck.pop(side, None)
                return
        except Exception:
            self.stuck.pop(side, None)
            return
        if self._placing_stuck:
            return
        self._placing_stuck = True
        try:
            self.update_idletasks()
            popup.update_idletasks()
            x, y = self.winfo_rootx(), self.winfo_rooty()
            w, h = self.winfo_width(), self.winfo_height()
            ww, wh = max(popup.winfo_width(), 80), max(popup.winfo_height(), 40)
            if side == "left":
                popup.geometry(f"+{x - ww}+{y}")
            elif side == "right":
                popup.geometry(f"+{x + w}+{y}")
            elif side == "top":
                popup.geometry(f"+{x}+{y - wh}")
            else:
                popup.geometry(f"+{x}+{y + h}")
        finally:
            self._placing_stuck = False

    def _place_stuck_all(self):
        for side in list(self.stuck):
            self._place_stuck(side)

    def _import_unique_trees(self, n):
        if n < 1 or n > 10:
            messagebox.showerror("Unique spanning trees", "Use a positive integer from 1 to 10.")
            return
        expected = {1: 1, 2: 1, 3: 1, 4: 2, 5: 3, 6: 6, 7: 11, 8: 23, 9: 47, 10: 106}
        graphs, sigs = self._unique_free_trees(n)
        if len(graphs) != expected[n] or len(sigs) != len(graphs):
            messagebox.showerror("Unique spanning trees", "Uniqueness check failed. Nothing was imported.")
            return
        self._place_tree_gallery(graphs, n)
        messagebox.showinfo("Unique spanning trees", f"Imported {len(graphs)} unique trees on {n} vertices.")

    def _unique_free_trees(self, n):
        memo = {}

        def rooted(k):
            if k in memo:
                return memo[k]
            if k == 1:
                memo[k] = [()]
                return memo[k]
            out = []

            def compose(remain, max_key, acc):
                if remain == 0:
                    out.append(tuple(acc))
                    return
                for sz in range(1, remain + 1):
                    for child in rooted(sz):
                        key = (sz, child)
                        if key > max_key:
                            continue
                        compose(remain - sz, key, acc + [child])

            compose(k - 1, (k, ()), [])
            memo[k] = out
            return out

        def expand(tree):
            edges = []

            def walk(node, parent):
                me = walk.n
                walk.n += 1
                if parent is not None:
                    edges.append((parent, me))
                for child in node:
                    walk(child, me)

            walk.n = 0
            walk(tree, None)
            return edges

        def canonical(edges):
            adj = {i: [] for i in range(n)}
            for a, b in edges:
                adj[a].append(b)
                adj[b].append(a)
            if n == 1:
                return "()"
            deg = {i: len(adj[i]) for i in adj}
            leaves = [i for i in adj if deg[i] <= 1]
            remain = n
            while remain > 2:
                nxt = []
                for u in leaves:
                    remain -= 1
                    for v in adj[u]:
                        deg[v] -= 1
                        if deg[v] == 1:
                            nxt.append(v)
                leaves = nxt

            def name(root, blocked):
                def rec(u, p):
                    kids = [rec(v, u) for v in adj[u] if v != p and v != blocked]
                    kids.sort()
                    return "(" + "".join(kids) + ")"
                return rec(root, None)

            if len(leaves) == 1:
                return name(leaves[0], None)
            a, b = leaves[0], leaves[1]
            return "(" + "".join(sorted([name(a, b), name(b, a)])) + ")"

        seen = {}
        for tree in rooted(n):
            edges = expand(tree)
            seen.setdefault(canonical(edges), edges)
        return list(seen.values()), set(seen)

    def _place_tree_gallery(self, graphs, n):
        self._freeze_weights()
        cols = max(1, math.ceil(math.sqrt(len(graphs))))
        span = (n + 2.2) * GRID
        origin = max((v["x"] for v in self.vertices), default=-span) + span
        for index, edges in enumerate(graphs):
            positions = self._tree_positions(n, edges)
            ox = origin + (index % cols) * span
            oy = - (index // cols) * span
            ids = []
            for x, y in positions:
                self.vertices.append({"id": self.next_vid, "x": ox + x, "y": oy + y,
                                      "label": self.default_label_for_new(),
                                      "kind": "integer" if not self.labels_wiped else None})
                self._assign_sig(self.vertices[-1], self.vertices[-1].get("label") or "")
                ids.append(self.next_vid)
                self.next_vid += 1
            for a, b in edges:
                self._add_edge(ids[a], ids[b], directed=False)
        self.commit()
        self.redraw()

    def _tree_positions(self, n, edges):
        adj = {i: [] for i in range(n)}
        for a, b in edges:
            adj[a].append(b)
            adj[b].append(a)
        root = 0
        if n > 1:
            deg = {i: len(adj[i]) for i in adj}
            leaves = [i for i in adj if deg[i] <= 1]
            remain = n
            while remain > 2 and leaves:
                nxt = []
                for u in leaves:
                    remain -= 1
                    for v in adj[u]:
                        deg[v] -= 1
                        if deg[v] == 1:
                            nxt.append(v)
                leaves = nxt
            root = leaves[0] if leaves else 0
        layer = {root: 0}
        parent = {root: None}
        order = [root]
        for u in order:
            for v in adj[u]:
                if v not in layer:
                    layer[v] = layer[u] + 1
                    parent[v] = u
                    order.append(v)
        buckets = {}
        for i, lev in layer.items():
            buckets.setdefault(lev, []).append(i)
        pos = {}
        for lev, ids in buckets.items():
            for j, i in enumerate(ids):
                pos[i] = ((j - (len(ids) - 1) / 2) * 1.35 * GRID, -lev * 1.35 * GRID)
        return [pos[i] for i in range(n)]

    def _longest_path(self, nb, ids):
        if not ids:
            return []
        if len(ids) == 1:
            return [ids[0]]
        seen, cyclic = set(), False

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
                dfs(i, None)
        if not cyclic:
            def farthest(start):
                dist = {start: 0}
                parent = {start: None}
                q = [start]
                while q:
                    u = q.pop(0)
                    for v in nb.get(u, []):
                        if v not in dist and v in nb:
                            dist[v] = dist[u] + 1
                            parent[v] = u
                            q.append(v)
                end = max(dist, key=dist.get)
                return end, parent
            start = ids[0]
            a, _ = farthest(start)
            b, parent = farthest(a)
            path = []
            while b is not None:
                path.append(b)
                b = parent.get(b)
            return list(reversed(path))
        best = []
        steps = [0]

        def walk(u, path, used):
            if steps[0] > 40000:
                return
            steps[0] += 1
            if len(path) > len(best):
                best[:] = path
            for v in nb.get(u, []):
                if v in used:
                    continue
                used.add(v)
                path.append(v)
                walk(v, path, used)
                path.pop()
                used.remove(v)

        for s in ids:
            walk(s, [s], {s})
            if steps[0] > 40000:
                break
        return best or [ids[0]]

    def _arrange_extremal(self):
        verts, _edges = self._active_subgraph()
        if not verts:
            messagebox.showerror("Extremal representation", "Highlight a graph first.")
            return False
        nb = self._undirected_neighbors()
        ids = [v["id"] for v in verts]
        seen, comps = set(), []
        for start_id in ids:
            if start_id in seen:
                continue
            comp, q = [], [start_id]
            seen.add(start_id)
            while q:
                u = q.pop()
                comp.append(u)
                for v in nb.get(u, []):
                    if v not in seen:
                        seen.add(v)
                        q.append(v)
            comps.append(comp)
        boxes = []
        for comp in comps:
            self._layout_extremal_one(comp, nb)
            xs = [self.v_by_id(i)["x"] for i in comp]
            ys = [self.v_by_id(i)["y"] for i in comp]
            boxes.append([comp, min(xs), max(xs), min(ys), max(ys)])
        boxes.sort(key=lambda b: (b[1], b[3]))
        gap = 2.4 * GRID
        cursor = None
        for box in boxes:
            comp, x0, x1, y0, y1 = box
            if cursor is not None and x0 < cursor:
                shift = cursor - x0
                for vid in comp:
                    self.v_by_id(vid)["x"] += shift
                x0 += shift
                x1 += shift
            cursor = x1 + gap
        self.tool = "mouse"
        self._paint_tools()
        self.commit()
        self.redraw()
        return True

    def _layout_extremal_one(self, ids, nb):
        path = self._longest_path(nb, ids)
        if not path:
            return
        cx = sum(self.v_by_id(i)["x"] for i in ids) / len(ids)
        cy = sum(self.v_by_id(i)["y"] for i in ids) / len(ids)
        gap = 1.45 * GRID
        span = (len(path) - 1) * gap
        for i, vid in enumerate(path):
            node = self.v_by_id(vid)
            node["x"] = cx - span / 2 + i * gap
            node["y"] = cy
        on_path = set(path)
        used = set(on_path)
        side = 1
        for pid in path:
            anchor = self.v_by_id(pid)
            branch_i = 0
            for nbr in list(nb.get(pid, [])):
                if nbr not in ids or nbr in used:
                    continue
                comp = []
                q = [nbr]
                used.add(nbr)
                while q:
                    u = q.pop(0)
                    comp.append(u)
                    for w in nb.get(u, []):
                        if w in ids and w not in used and w not in on_path:
                            used.add(w)
                            q.append(w)
                layer = {nbr: 1}
                order = [nbr]
                for u in order:
                    kids = [w for w in comp if w in nb.get(u, []) and w not in layer]
                    for w in kids:
                        layer[w] = layer[u] + 1
                        order.append(w)
                buckets = {}
                for u, lev in layer.items():
                    buckets.setdefault(lev, []).append(u)
                for lev, group in buckets.items():
                    for j, u in enumerate(group):
                        node = self.v_by_id(u)
                        node["x"] = anchor["x"] + (j - (len(group) - 1) / 2) * gap + branch_i * 0.35 * GRID
                        node["y"] = cy + side * lev * gap
                side *= -1
                branch_i += 1


    def _palette(self):
        if self.night:
            return {
                "bg": "#1b1916", "panel": "#2a2622", "canvas": "#12110e", "fg": "#f3e7d4",
                "button": "#3d362e", "active": "#7a624c", "line": "#5c5348",
                "vertex": "#243040", "vline": "#e4d3b4", "edge": "#d9c7a6",
                "grid": "#3a342c", "axis": "#a89474", "paper": "#1e1c18", "textbox": "#b5a48c",
            }
        return {
            "bg": "white", "panel": "#ececec", "canvas": "white", "fg": "black",
            "button": "white", "active": "#b5b5b5", "line": "#888888",
            "vertex": "#dbe7f3", "vline": "#1f3b57", "edge": "#333333",
            "grid": "#d0d7de", "axis": "#222222", "paper": "#ffffff", "textbox": "#888888",
        }

    def _toggle_night(self):
        self.night = not self.night
        self._apply_night()

    def _apply_night(self):
        pal = self._palette()
        self._idle, self._active = pal["button"], pal["active"]
        self.configure(bg=pal["bg"])
        self.canvas.configure(bg=pal["canvas"], highlightbackground=pal["line"])
        self.night_btn.configure(text=f"Night Mode ({'On' if self.night else 'Off'})", bg=pal["button"], fg=pal["fg"])
        self.edit_ov_btn.configure(bg=pal["button"], fg=pal["fg"])
        self.hud.configure(bg=pal["canvas"], fg=pal["fg"])
        self._paint_theme(self)
        self._paint_tools()
        self.redraw()

    def _theme_watch(self):
        if self.night:
            for child in self.winfo_children():
                if isinstance(child, tk.Toplevel) and getattr(child, "_night_done", False) is not self.night:
                    self._paint_theme(child)
                    child._night_done = self.night
        self.after(500, self._theme_watch)

    def _paint_theme(self, widget):
        pal = self._palette()
        panel = widget is self.right or self._under(widget, self.right)
        try:
            kind = widget.winfo_class()
            if kind in ("Frame", "Labelframe", "Toplevel"):
                widget.configure(bg=pal["panel"] if panel else pal["bg"])
            elif kind in ("Label", "Button", "Checkbutton", "Radiobutton"):
                if widget not in (self.night_btn, self.edit_ov_btn, self.hud) and widget not in self.tool_btns.values():
                    face = pal["button"] if kind != "Label" or getattr(widget, "_cmd", None) is not None or widget.cget("relief") in ("raised", "sunken", "solid", "ridge", "groove") else (pal["panel"] if panel else pal["bg"])
                    if kind == "Label" and widget.cget("relief") == "flat":
                        face = pal["panel"] if panel else pal["bg"]
                    widget.configure(bg=face, fg=pal["fg"])
                if kind == "Radiobutton":
                    widget.configure(selectcolor=pal["button"])
                if kind == "Checkbutton":
                    widget.configure(selectcolor=pal["button"])
            elif kind in ("Entry", "Text"):
                if not getattr(widget, "_keep_colors", False):
                    widget.configure(bg=pal["paper"], fg=pal["fg"], insertbackground=pal["fg"])
            elif kind == "Scale":
                widget.configure(bg=pal["bg"], fg=pal["fg"])
            elif kind == "Canvas" and widget is not self.canvas:
                pass
        except Exception:
            pass
        for child in widget.winfo_children():
            self._paint_theme(child)

    def _under(self, widget, parent):
        while widget is not None:
            if widget is parent:
                return True
            widget = getattr(widget, "master", None)
        return False


if __name__ == "__main__":
    GraphEditor().mainloop()
