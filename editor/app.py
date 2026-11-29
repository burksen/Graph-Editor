"""The board: window, tools, mouse, undo, vertices, and edges.

Edit this file for: the tool palette, selecting and dragging, drawing vertices
and edges, undo, and saving or opening a graph.

GraphEditor is built from the mixins in the sibling files. Those files call
these methods:

    to_screen, to_world, snap_world, redraw, commit, v_by_id,
    _active_subgraph, _scope_note, _undirected_neighbors, _degree_map,
    _palette, _reflow_widgets, _vlabel, _vsig, _assign_sig, _add_edge

Collections the other files share:

    vertices, edges, texts, drawings
    next_vid, next_eid, next_tid, next_did
    selected_v, selected_e, selected_t, selected_d
    tool, zoom, pan_x, pan_y, grid_on, night, analysis_log
"""

from __future__ import annotations

import json
import math
import time
import tkinter as tk
from copy import deepcopy
from tkinter import filedialog, messagebox, simpledialog

from .analysis import AnalysisMixin
from .library import LibraryMixin
from .matrix import MatrixMixin
from .stage import StageMixin
from .textboxes import TextBoxMixin
from .widgets import (
    GRID, HANDLE_R, HIT_EDGE, PAN_SLOP, VERTEX_R,
    LabelDialog, Tooltip, dist, flat_button, parse_num,
)

# A 20-vertex catalog is about a million world units across. The wheel has to
# reach past the old 0.05 floor before that catalog sits in one small blob.
MIN_ZOOM = 1e-5
MAX_ZOOM = 4.0
# Small boards still draw every vertex and edge. Past this, the far view is one
# picture and a closer view draws only what is inside the window.
LOD_ITEM_LIMIT = 3500
# Blobs when this many packed trees would fit in the window at the current zoom.
# A pan does not change the choice.
BLOB_TREE_LIMIT = 50
# Undo keeps a full copy of the board. A catalog past this size is not copied.
UNDO_VERTEX_LIMIT = 25000
BLOB_ATLAS = 512
BLOB_RASTER = 480


class GraphEditor(TextBoxMixin, LibraryMixin, AnalysisMixin, MatrixMixin, StageMixin, tk.Tk):
    # Left column draws on the board. Right column labels, imports, and lays out.
    # The grid fills down the left column, then down the right.
    TOOLS = [
        ("mouse", "Mouse", "Select, drag, pan. Shift-drag box-select. Shift-click multi-select. Hold R to rotate the highlight clockwise. Hold ⌘R to rotate the other way. Hold E and drag from a vertex to draw an edge. Double-click empty board to return here from any tool."),
        ("vertex", "Add vertex", "Click the board to place a vertex."),
        ("edge", "Add edge", "Click two vertices. Same vertex twice = loop."),
        ("arrow", "Add arrow", "Directed edge. First click = tail. The arrowhead sits on the target."),
        ("weight", "Weight edge", "Click an edge and type a weight. A number becomes the length on the plane: 3 is three grid squares."),
        ("weight_all", "Weight all", "Set one weight on every edge in scope."),
        ("grid", "Cartesian plane", "Toggle the plane, then return to Mouse."),
        ("label", "Label vertices", "Click a vertex to rename it. Repeats are allowed on screen."),
        ("textbox", "Text box", "Click empty board to place a box and type. Click a box to edit it. Drag a selected box to move it. Right-click for font and size."),
        ("drawing", "Drawing", "Black pen is ready as soon as you pick this. The pen window can change color or switch to highlighting. Double-click empty board to return to Mouse."),
        ("import_common", "Import graphs", "K_n, C_k, trees, Petersen, graphic sequence…"),
        ("arrange", "Arrange graph", "Lay out a highlighted graph. Tree layout is the first method."),
        ("physics", "Physics", "Gravity and repulsion on the highlight. Red vertices are pinned."),
        ("display_data", "Display Data", "History of analysis results. No repeated categories."),
    ]

    def __init__(self):
        super().__init__()
        self._is_root_editor = True
        self._learn_mode = False
        self._learn_window = None
        self._quiz_window = None
        self._boot_editor("Graph Editor")
    def open_learn_mode(self):
        from .learn.window import open_learn_window
        return open_learn_window(self)
    def open_quiz_mode(self):
        from .quiz.window import open_quiz_window
        return open_quiz_window(self)
    def _boot_editor(self, title):
        self._is_graph_editor = True
        self.title(title)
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
        self._e_held = False
        self._e_release_job = None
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
        self._marquee_toggle = None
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
        self.draw_kind = "free"
        self.draw_color = "#000000"
        self.draw_alpha = 1.0
        self.draw_width = 3.0
        self._stroke = None
        self._draw_win = None
        self._blank_click = None
        self._rot_job = None
        self._rot_release_job = None
        self._rot_dir = 0
        self._rot_angle = 0.0
        self._rot_base = None
        self._rot_center = None
        self._vindex = None
        self._eindex = None
        self._lod = None
        self._blob_photo = None
        self._redraw_job = None
        self._redraw_needed = False
        self._build()
        self.bind("<FocusOut>", self._stop_rotate_if_left)
        if getattr(self, "_is_root_editor", False):
            self._bind_keys()
        self._snapshot()
        self.redraw()
    def _build(self):
        if getattr(self, "_learn_mode", False):
            from .learn.window import build_chapter_toolbar
            build_chapter_toolbar(self)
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
            ("<B2-Motion>", self.on_pan_drag), ("<Double-Button-1>", self.on_double),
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
        heads = tk.Frame(right, bg="#ececec")
        heads.pack(fill="x", padx=6)
        tk.Label(heads, text="Draw", bg="#ececec", fg="black", font=("Helvetica", 9, "bold")).pack(side="left", expand=True)
        tk.Label(heads, text="Layout", bg="#ececec", fg="black", font=("Helvetica", 9, "bold")).pack(side="left", expand=True)
        self.tool_btns = {}
        self._idle, self._active = "#ffffff", "#b5b5b5"
        grid = tk.Frame(right, bg="#ececec")
        grid.pack(fill="both", expand=True, padx=3, pady=1)
        grid.columnconfigure(0, weight=1)
        grid.columnconfigure(1, weight=1)
        for r in range(7):
            grid.rowconfigure(r, weight=1)
        # First 7 tools = Draw column; next 7 = Layout column.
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
            flat_button(files, text=lab, font=("Helvetica", 10), padx=2, pady=2, command=cmd).grid(
                row=i // 2, column=i % 2, padx=2, pady=1, sticky="ew"
            )
        tk.Label(right, text="Graph", bg="#ececec", fg="black", font=("Helvetica", 9, "bold")).pack(anchor="w", padx=8, pady=(4, 0))
        acts = tk.Frame(right, bg="#ececec")
        acts.pack(fill="x", padx=4, pady=(2, 2))
        acts.columnconfigure(0, weight=1)
        acts.columnconfigure(1, weight=1)
        conv = flat_button(acts, text="Convert graph", bg="#d9e8d9", font=("Helvetica", 10),
                         padx=2, pady=2, command=self.convert_graph_dialog)
        conv.configure(fg="black", activeforeground="black")
        conv.grid(row=0, column=0, padx=2, pady=1, sticky="ew")
        Tooltip(conv, "Line graph, adjacency matrix, or Prüfer sequence.")
        an = flat_button(acts, text="Analyze", bg="#ffffff", fg="black", font=("Helvetica", 10),
                       padx=2, pady=2, command=self.analyze_dialog)
        an.grid(row=0, column=1, padx=2, pady=1, sticky="ew")
        Tooltip(an, "Checks on the highlighted graph. One window; run it again to bring it forward.")
        vis = flat_button(right, text="Visualize matrix", bg="#ffffff", fg="black",
                        font=("Helvetica", 10), padx=2, pady=2, command=self.visualize_matrix_dialog)
        vis.pack(fill="x", padx=6, pady=(2, 2))
        Tooltip(vis, "Uses the current graph, or a pasted stacked matrix, and opens one 3D view.")
        if getattr(self, "_is_root_editor", False):
            learn = flat_button(
                right, text="Learn Mode", bg="#ffffff", fg="black",
                font=("Helvetica", 10, "bold"), padx=2, pady=2, command=self.open_learn_mode,
            )
            learn.pack(fill="x", padx=6, pady=(2, 2))
            Tooltip(learn, "Open a second editor with the chapter list.")
            quiz = flat_button(
                right, text="Quiz Mode", bg="#ffffff", fg="black",
                font=("Helvetica", 10, "bold"), padx=2, pady=2, command=self.open_quiz_mode,
            )
            quiz.pack(fill="x", padx=6, pady=(2, 2))
            Tooltip(quiz, "Practice a section, a chapter test, or an exam.")
        self.status = tk.Label(right, text="Tool: Mouse", bg="#ececec", fg="black",
                               wraplength=200, justify="left", font=("Helvetica", 10))
        self.status.pack(side="bottom", fill="x", pady=4, padx=4)
        self.after(400, self._theme_watch)
        self.after_idle(self._on_win_resize)
    def _editor_for_event(self, ev):
        # Shortcuts are bound once, on the main window. Send each one to the
        # editor window that holds the widget. Dialogs are not editor windows.
        widget = getattr(ev, "widget", None)
        if widget is None:
            return None
        try:
            top = widget.winfo_toplevel()
        except tk.TclError:
            return None
        if getattr(top, "_is_graph_editor", False):
            return top
        return None
    def _bind_keys(self):
        def route(name, **extra):
            def handler(ev, _name=name, _extra=dict(extra)):
                target = self._editor_for_event(ev)
                if target is None:
                    return None
                if getattr(target, "_lesson_lock", False):
                    return "break"
                return getattr(target, _name)(ev, **_extra)
            return handler
        def route_edge_key(pressed):
            # A text field must receive the letter. Check that before the
            # lesson lock, which swallows board keys.
            def handler(ev, _pressed=pressed):
                target = self._editor_for_event(ev)
                if GraphEditor._event_is_typing(getattr(ev, "widget", None), target):
                    if target is not None:
                        target._disarm_edge_key()
                    return None
                if target is None:
                    return None
                if getattr(target, "_lesson_lock", False):
                    return "break"
                if _pressed:
                    return target._on_edge_key_press(ev)
                return target._on_edge_key_release(ev)
            return handler
        for seq in ("<Command-z>", "<Control-z>"):
            self.bind_all(seq, route("_undo_key"))
        for seq in ("<Command-y>", "<Control-y>", "<Command-Shift-Z>", "<Control-Shift-Z>"):
            self.bind_all(seq, route("_redo_key"))
        for seq in ("<Delete>", "<BackSpace>"):
            self.bind_all(seq, route("_on_delete_key"))
        for seq in ("<Command-c>", "<Control-c>"):
            self.bind_all(seq, route("_copy_selection"))
        for seq in ("<Command-v>", "<Control-v>"):
            self.bind_all(seq, route("_paste_selection"))
        self.bind_all("<Return>", route("_on_return"))
        self.bind_all("<KP_Enter>", route("_on_return"))
        self.bind_all("<space>", route("_on_space"))
        for seq in ("<KeyPress-r>", "<KeyPress-R>"):
            self.bind_all(seq, route("_on_rotate_press"))
        for seq in ("<KeyRelease-r>", "<KeyRelease-R>"):
            self.bind_all(seq, route("_on_rotate_release"))
        for seq in ("<Command-r>", "<Command-R>", "<Control-r>", "<Control-R>"):
            self.bind_all(seq, route("_on_rotate_press", direction=1))
        for seq in ("<KeyPress-e>", "<KeyPress-E>"):
            self.bind_all(seq, route_edge_key(True))
        for seq in ("<KeyRelease-e>", "<KeyRelease-E>"):
            self.bind_all(seq, route_edge_key(False))
        self.bind_all("<Button-3>", route("_popup_tool_menu"))
    def _focus_is_entry(self):
        w = self.focus_get()
        return w is not None and w.winfo_class() in ("Entry", "Text", "TEntry")
    @staticmethod
    def _event_is_typing(widget, target):
        if widget is not None:
            try:
                if widget.winfo_class() in ("Entry", "Text", "TEntry", "Spinbox"):
                    return True
            except tk.TclError:
                return False
        return target is not None and target._focus_is_entry()
    def _arm_edge_key(self):
        job = self._e_release_job
        self._e_release_job = None
        if job is not None:
            try:
                self.after_cancel(job)
            except tk.TclError:
                pass
        self._e_held = True
    def _disarm_edge_key(self):
        job = self._e_release_job
        self._e_release_job = None
        self._e_held = False
        if job is not None:
            try:
                self.after_cancel(job)
            except tk.TclError:
                pass
    def _disarm_edge_key_later(self):
        self._e_release_job = None
        self._e_held = False
    def _on_edge_key_press(self, ev=None):
        if self._event_is_typing(getattr(ev, "widget", None), self):
            self._disarm_edge_key()
            return None
        # A key repeat sends a release and then another press. Keep the hold.
        self._arm_edge_key()
        return "break"
    def _on_edge_key_release(self, ev=None):
        if self._event_is_typing(getattr(ev, "widget", None), self):
            self._disarm_edge_key()
            return None
        if not self._e_held or self._e_release_job is not None:
            return "break"
        # Wait out the repeat's release so a held key stays held. Letting go
        # for real drops the flag. A drag already in progress still finishes
        # on mouse release.
        self._e_release_job = self.after(50, self._disarm_edge_key_later)
        return "break"
    def _undo_key(self, ev=None):
        if self._focus_is_entry():
            return
        self.undo()
        return "break"
    def _redo_key(self, ev=None):
        if self._focus_is_entry():
            return
        self.redo()
        return "break"
    def _popup_tool_menu(self, ev):
        # Right-click in another window (the 3D view) keeps that window's binding.
        try:
            if ev.widget.winfo_toplevel() is not self:
                return
        except tk.TclError:
            return
        if ev.widget is self._text_widget or getattr(ev.widget, "_keep_colors", False):
            return
        if ev.widget is self.canvas:
            tid = self.hit_text(ev.x, ev.y)
            if tid is not None:
                self.drag = None
                self._text_style_dialog(tid)
                return "break"
        menu = tk.Menu(self, tearoff=0)
        for key, title, _tip in self.TOOLS:
            on = key == self.tool or (key == "grid" and self.grid_on) or (key == "physics" and self.physics_on)
            menu.add_command(label=("✓  " + title) if on else title, command=lambda k=key: self.set_tool(k))
        try:
            menu.tk_popup(ev.x_root, ev.y_root)
        finally:
            try:
                menu.grab_release()
            except tk.TclError:
                pass
        return "break"
    def _on_rotate_press(self, ev, direction=None):
        if self._focus_is_entry():
            return
        if self._rot_release_job is not None:
            try:
                self.after_cancel(self._rot_release_job)
            except tk.TclError:
                pass
            self._rot_release_job = None
        if direction is None:
            direction = 1 if (getattr(ev, "state", 0) & (0x0004 | 0x0008 | 0x0010)) else -1
        now = time.monotonic()
        burst = now - getattr(self, "_rot_press_at", 0.0) < 0.08
        if burst and getattr(self, "_rot_burst_ccw", False):
            direction = 1
        self._rot_burst_ccw = direction == 1 or (burst and getattr(self, "_rot_burst_ccw", False))
        self._rot_press_at = now
        if self._rot_job is not None and self._rot_dir == direction:
            return "break"
        self._finish_rotate(commit=True)
        if not self._begin_rotate(direction):
            return "break"
        self._rot_tick()
        return "break"
    def _stop_rotate_if_left(self, ev):
        if ev.widget is not self:
            return
        self._finish_rotate(commit=True)
    def _on_rotate_release(self, ev=None):
        if self._focus_is_entry():
            return
        # A key repeat can show up as a release followed immediately by another press.
        if self._rot_release_job is not None:
            return "break"
        self._rot_release_job = self.after(50, self._finish_rotate_released)
        return "break"
    def _finish_rotate_released(self):
        self._rot_release_job = None
        self._rot_burst_ccw = False
        self._rot_press_at = 0.0
        self._finish_rotate(commit=True)
    def _rotation_parts(self):
        ids = set(self.selected_v)
        for e in self.edges:
            if e["id"] in self.selected_e:
                ids.add(e["u"])
                ids.add(e["v"])
        verts = [v for v in self.vertices if v["id"] in ids]
        texts = [t for t in self.texts if t["id"] in self.selected_t]
        strokes = [d for d in self.drawings if d["id"] in self.selected_d and d.get("points")]
        loops = [e for e in self.edges if e["u"] == e["v"] and e["u"] in ids]
        return verts, texts, strokes, loops
    def _begin_rotate(self, direction):
        # direction -1 is clockwise on screen. +1 is counter-clockwise (⌘R / Ctrl-R).
        verts, texts, strokes, loops = self._rotation_parts()
        pts = [(v["x"], v["y"]) for v in verts]
        pts += [(t["x"], t["y"]) for t in texts]
        for d in strokes:
            pts += list(d.get("points") or [])
        if not pts:
            self.status.config(text="Highlight part of the graph, then hold R to rotate it")
            return False
        if self.text_edit is not None:
            self._end_text_edit()
            verts, texts, strokes, loops = self._rotation_parts()
            pts = [(v["x"], v["y"]) for v in verts]
            pts += [(t["x"], t["y"]) for t in texts]
            for d in strokes:
                pts += list(d.get("points") or [])
            if not pts:
                return False
        cx = sum(p[0] for p in pts) / len(pts)
        cy = sum(p[1] for p in pts) / len(pts)
        self._rot_dir = direction
        self._rot_angle = 0.0
        self._rot_center = (cx, cy)
        self._rot_base = {
            "v": {v["id"]: (v["x"], v["y"]) for v in verts},
            "t": {t["id"]: (t["x"], t["y"]) for t in texts},
            "d": {d["id"]: list(d.get("points") or []) for d in strokes},
            "h": {e["id"]: (e["loop_hx"], e["loop_hy"]) for e in loops},
        }
        way = "counter-clockwise" if direction > 0 else "clockwise"
        self.status.config(text=f"Rotating {way}  |  release R to stop")
        return True
    def _apply_rotation(self):
        base = self._rot_base
        center = self._rot_center
        if not base or not center:
            return
        cx, cy = center
        a = math.radians(self._rot_angle)
        co, sn = math.cos(a), math.sin(a)

        def spin(x, y):
            dx, dy = x - cx, y - cy
            return cx + dx * co - dy * sn, cy + dx * sn + dy * co

        for vid, (x, y) in base["v"].items():
            v = self.v_by_id(vid)
            if v:
                v["x"], v["y"] = spin(x, y)
                self.physics_vel[vid] = (0.0, 0.0)
        for tid, (x, y) in base["t"].items():
            t = self._text_by_id(tid)
            if t:
                t["x"], t["y"] = spin(x, y)
        by_id = {d["id"]: d for d in self.drawings}
        for did, points in base["d"].items():
            d = by_id.get(did)
            if d is not None:
                d["points"] = [spin(x, y) for x, y in points]
        for eid, (x, y) in base["h"].items():
            e = next((e for e in self.edges if e["id"] == eid), None)
            if e:
                e["loop_hx"], e["loop_hy"] = spin(x, y)
    def _rot_tick(self):
        self._rot_job = None
        if not self._rot_base:
            return
        # About 60 degrees a second. Clockwise is a negative angle in world space.
        self._rot_angle += self._rot_dir * 2.4
        self._apply_rotation()
        self.redraw()
        self._rot_job = self.after(40, self._rot_tick)
    def _finish_rotate(self, commit):
        if self._rot_release_job is not None:
            try:
                self.after_cancel(self._rot_release_job)
            except tk.TclError:
                pass
            self._rot_release_job = None
        if self._rot_job is None and self._rot_base is None:
            return
        job = self._rot_job
        self._rot_job = None
        if job is not None:
            try:
                self.after_cancel(job)
            except tk.TclError:
                pass
        moved = abs(self._rot_angle) > 1e-6
        self._rot_angle = 0.0
        self._rot_base = None
        showed = self._rot_center is not None
        self._rot_center = None
        if moved:
            self._drop_lod()
        if commit and moved:
            self.commit()
        if showed:
            self._status()
            self.redraw()
    def _paint_tools(self):
        for k, b in self.tool_btns.items():
            on = k == self.tool or (k == "grid" and self.grid_on) or (k == "physics" and self.physics_on)
            pal = self._palette()
            b.configure(bg=self._active if on else self._idle, fg=pal["fg"],
                        relief="sunken" if on else "raised", bd=3 if on else 2)
    def set_tool(self, key):
        if getattr(self, "_lesson_lock", False):
            return
        if key != "drawing" and self.tool == "drawing":
            self._close_draw_dialog()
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
            if self.tool != "drawing":
                self._arm_pen()
            self.tool = "drawing"
            self._paint_tools(); self._drawing_dialog(); self._status(); return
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
    def _picture_scale(self):
        """Zooming out shrinks the marks. Zooming in keeps the size they have at zoom 1."""
        return min(1.0, max(self.zoom or 1.0, 0.05))
    def _vertex_px(self):
        return max(1.0, VERTEX_R * self._picture_scale())
    def _stroke_px(self, base):
        return max(1.0, base * self._picture_scale())
    def _ring_px(self, extra):
        return self._vertex_px() + extra * self._picture_scale()
    def _marks_on(self):
        """Numbers and lengths stay off once a 7px glyph would cover the next vertex."""
        return 11 * self._picture_scale() >= 7
    def to_screen(self, wx, wy):
        return self.pan_x + wx * self.zoom, self.pan_y - wy * self.zoom
    def to_world(self, sx, sy):
        z = self.zoom or 1
        return (sx - self.pan_x) / z, (self.pan_y - sy) / z
    def snap_world(self, wx, wy):
        return round(wx / GRID) * GRID, round(wy / GRID) * GRID
    def on_wheel(self, ev):
        if getattr(self, "_lesson_lock", False):
            return
        cx = (self.canvas.winfo_width() or 800) / 2
        cy = (self.canvas.winfo_height() or 600) / 2
        wx, wy = self.to_world(cx, cy)
        delta = ev.delta if hasattr(ev, "delta") and ev.delta else (120 if getattr(ev, "num", 0) == 4 else -120)
        self.zoom = max(MIN_ZOOM, min(MAX_ZOOM, self.zoom * (1.1 if delta > 0 else 1 / 1.1)))
        self.pan_x = cx - wx * self.zoom
        self.pan_y = cy + wy * self.zoom
        if self._text_widget is not None:
            self._relayout_editor()
        self.redraw()
    def v_by_id(self, vid):
        verts = self.vertices
        cached = self._vindex
        if cached is None or cached[0] is not verts or cached[1] != len(verts):
            cached = (verts, len(verts), {v["id"]: v for v in verts})
            self._vindex = cached
        return cached[2].get(vid)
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
        self._lod = None
        self._paint_tools(); self.redraw()
    def _snapshot(self):
        self.undo_stack.append(self.snapshot())
        if len(self.undo_stack) > 80:
            self.undo_stack.pop(0)
        self.redo_stack.clear()
    def commit(self):
        # A full catalog does not fit on the undo stack. Each step would copy
        # every vertex, and a pan would do that copy again.
        if len(self.vertices) > UNDO_VERTEX_LIMIT:
            self.undo_stack.clear()
            self.redo_stack.clear()
            return
        self._snapshot()
    def undo(self, ev=None):
        self._finish_rotate(commit=True)
        if len(self.undo_stack) < 2:
            return
        self.redo_stack.append(self.undo_stack.pop())
        self.restore(self.undo_stack[-1])
    def redo(self, ev=None):
        self._finish_rotate(commit=True)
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
        return f"{self.edge_length(e) / GRID:.3g}"
    def _drawn_weight(self, e):
        """A typed weight is drawn. The measured length is not."""
        weight = e.get("user_weight")
        if weight in (None, ""):
            return None
        return str(weight)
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
    def hit_vertex(self, sx, sy):
        if len(self.vertices) + len(self.edges) > LOD_ITEM_LIMIT:
            return self._hit_vertex_indexed(sx, sy)
        radius = self._vertex_px()
        best, bid = radius + 1, None
        for v in self.vertices:
            x, y = self.to_screen(v["x"], v["y"])
            d = dist((sx, sy), (x, y))
            if d <= radius + 4 * self._picture_scale() and d < best:
                best, bid = d, v["id"]
        return bid
    def hit_handle(self, sx, sy):
        if len(self.edges) > LOD_ITEM_LIMIT and not self._ensure_lod()["has_loop"]:
            return None
        limit = (HANDLE_R + 3) * self._picture_scale()
        for e in self.edges:
            if e["u"] != e["v"]:
                continue
            x, y = self.to_screen(e["loop_hx"], e["loop_hy"])
            if dist((sx, sy), (x, y)) <= limit:
                return e["id"]
        return None
    def hit_edge(self, sx, sy):
        if len(self.edges) > LOD_ITEM_LIMIT:
            return self._hit_edge_indexed(sx, sy)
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
    def _edge_families(self):
        edges = self.edges
        cached = self._eindex
        if cached is None or cached[0] is not edges or cached[1] != len(edges):
            families = {}
            for edge in edges:
                a, b = edge["u"], edge["v"]
                key = (a, b) if a <= b else (b, a)
                families.setdefault(key, []).append(edge)
            cached = (edges, len(edges), families)
            self._eindex = cached
        return cached[2]
    def _pair_edges(self, u, v):
        key = (u, v) if u <= v else (v, u)
        return self._edge_families().get(key, ())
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
        if getattr(self, "_lesson_lock", False):
            return
        if getattr(ev, "num", 0) in (2, 3):
            tid = self.hit_text(ev.x, ev.y)
            if tid is not None:
                self.drag = None
                self._text_style_dialog(tid)
                return
        self.drag = ("pan", None, ev.x, ev.y, self.pan_x, self.pan_y)
    def on_double(self, ev):
        if getattr(self, "_lesson_lock", False):
            return
        # Button-1 already ran for this press. If that press left the tool, stay there.
        if self.tool == "mouse" and self._blank_click is None:
            tid = self.hit_text(ev.x, ev.y)
            if tid is None:
                return
        elif self._maybe_leave_tool(ev):
            return "break"
        tid = self.hit_text(ev.x, ev.y)
        if tid is None:
            if self.tool != "mouse" and self._pointer_blank(ev.x, ev.y):
                self._activate_mouse()
                return "break"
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
        if getattr(self, "_lesson_lock", False):
            return
        if self.drag and self.drag[0] == "pan":
            _, _, x0, y0, px, py = self.drag
            self._shift_view(px + (ev.x - x0), py + (ev.y - y0))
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
    def _pointer_blank(self, sx, sy):
        return (
            self.hit_vertex(sx, sy) is None
            and self.hit_handle(sx, sy) is None
            and self.hit_edge(sx, sy) is None
            and self.hit_text(sx, sy) is None
            and self.hit_drawing(sx, sy) is None
        )
    def _revert_to_stack(self, stack_len):
        if stack_len < 1 or stack_len > len(self.undo_stack):
            return
        self.restore(self.undo_stack[stack_len - 1])
        del self.undo_stack[stack_len:]
        self.redo_stack.clear()
    def _activate_mouse(self):
        self._close_draw_dialog()
        if self.physics_on:
            self._stop_physics()
        self.tool = "mouse"
        self.pending = None
        self.drag = None
        self._stroke = None
        self._paint_tools()
        self._status()
        self.redraw()
    def _maybe_leave_tool(self, ev):
        # A rapid second click on the same empty spot leaves the current tool.
        info = self._blank_click
        if not info or self.tool == "mouse":
            return False
        t, x, y, stack_len = info
        if time.monotonic() - t > 0.4 or dist((ev.x, ev.y), (x, y)) > 12:
            return False
        self._blank_click = None
        self._revert_to_stack(stack_len)
        self._stroke = None
        self.drag = None
        self.pending = None
        self._activate_mouse()
        return True
    def on_down(self, ev):
        if getattr(self, "_lesson_lock", False):
            return
        self._finish_rotate(commit=True)
        if self._maybe_leave_tool(ev):
            return
        sx, sy = ev.x, ev.y
        # A canvas click is outside the editor widget. Finish typing before the click does anything else.
        if self.text_edit is not None:
            self._end_text_edit()
        self.canvas.focus_set()
        if self.tool != "mouse" and self._pointer_blank(sx, sy):
            self._blank_click = (time.monotonic(), sx, sy, len(self.undo_stack))
        else:
            self._blank_click = None
        if ev.state & 0x0004:
            tid = self.hit_text(sx, sy)
            if tid is not None:
                self._text_style_dialog(tid)
                return
        self._marquee_toggle = None
        if self._alt_pan(ev):
            self.drag = ("pan", None, sx, sy, self.pan_x, self.pan_y); return
        if self.tool == "mouse" and self._draw_mode() == "blob":
            self._blob_mouse_down(sx, sy, bool(ev.state & 0x0001))
            return
        hid = self.hit_handle(sx, sy)
        vid = self.hit_vertex(sx, sy)
        eid = None if vid is not None else self.hit_edge(sx, sy)
        if self.tool == "mouse":
            if hid is not None:
                e = next(e for e in self.edges if e["id"] == hid)
                self.selected_e = {e["id"]} if not (ev.state & 0x0001) else self.selected_e ^ {e["id"]}
                self.drag = ("h", hid, sx, sy, e["loop_hx"], e["loop_hy"]); self.redraw(); return
            if vid is not None:
                if self._e_held:
                    self.drag = ("edge", vid, sx, sy)
                    self.status.config(text="Drag to a vertex to add an edge")
                    self.redraw()
                    return
                if ev.state & 0x0001:
                    self._arm_marquee(sx, sy, {vid})
                    return
                if vid not in self.selected_v:
                    self.selected_v = {vid}
                    self.selected_e.clear()
                self._begin_vertex_drag(sx, sy)
                self.redraw()
                return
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
                t = self._text_by_id(tid)
                origin = self._text_resize_origin(t, corner, sx, sy) if t is not None else None
                self.drag = ("tbox", tid, corner, origin); self.redraw(); return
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
                self._arm_marquee(sx, sy, None)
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
        if getattr(self, "_lesson_lock", False):
            return
        if not self.drag:
            return
        kind = self.drag[0]
        if kind == "pan":
            _, _, x0, y0, px, py = self.drag
            self._shift_view(px + (ev.x - x0), py + (ev.y - y0))
            return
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
            tid, corner = self.drag[1], self.drag[2]
            origin = self.drag[3] if len(self.drag) > 3 else None
            t = next((t for t in self.texts if t["id"] == tid), None)
            if t: self._resize_text_box(t, corner, ev.x, ev.y, origin)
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
        elif kind == "edge":
            self.drag = ("edge", self.drag[1], ev.x, ev.y)
        self.redraw()
    def on_up(self, ev):
        if getattr(self, "_lesson_lock", False):
            return
        if not self.drag:
            return
        drag = self.drag
        kind = drag[0]
        if kind == "edge":
            source = drag[1]
            x, y = ev.x, ev.y
            self.drag = None
            self._finish_drag_edge(source, x, y)
            self._status()
            self.redraw()
            return
        if kind == "marquee":
            x0, y0, x1, y1 = self.marquee or (0, 0, 0, 0)
            toggle = self._marquee_toggle
            self._marquee_toggle = None
            self.marquee = None
            if dist((x0, y0), (x1, y1)) < 4:
                if toggle:
                    self.selected_v.symmetric_difference_update(toggle)
                    self._match_selected_edges()
                else:
                    self._clear_selection()
            else:
                self._select_in_rect(x0, y0, x1, y1)
            self.drag = None; self.redraw(); return
        if kind == "text":
            _, tid, x0, y0, moved = drag if len(drag) > 4 else (*drag, True)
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
            added = self._stroke and len(self._stroke.get("points", [])) > 1
            if added:
                self.drawings.append(self._stroke)
                self.next_did += 1
            self._stroke = None
            if added:
                self.commit()
            self.redraw()
            return
        moved = True
        if kind == "pan":
            moved = self.pan_x != drag[4] or self.pan_y != drag[5]
        elif kind == "vg":
            origins = drag[3]
            if self.grid_on:
                for vid, (ox, oy) in origins.items():
                    v = self.v_by_id(vid)
                    if v and (v["x"] != ox or v["y"] != oy):
                        v["x"], v["y"] = self.snap_world(v["x"], v["y"])
            moved = False
            for vid, (ox, oy) in origins.items():
                v = self.v_by_id(vid)
                if v and (v["x"] != ox or v["y"] != oy):
                    moved = True
                    break
        elif kind == "h":
            e = next((e for e in self.edges if e["id"] == drag[1]), None)
            moved = bool(e) and (e["loop_hx"] != drag[4] or e["loop_hy"] != drag[5])
        if moved and kind in ("vg", "h", "pan", "tbox", "drawmove", "phys"):
            if kind in ("vg", "phys"):
                self._drop_lod()
            self.commit()
        self.redraw()
    def _select_in_rect(self, x0, y0, x1, y1):
        xa, xb = min(x0, x1), max(x0, x1)
        ya, yb = min(y0, y1), max(y0, y1)
        if len(self.vertices) + len(self.edges) > LOD_ITEM_LIMIT:
            self._select_vertices_indexed(xa, ya, xb, yb)
        else:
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
    def _edge_snap_limit(self):
        """Half the drawn vertex diameter, in screen pixels.

        That length is the current radius. Zooming out shrinks the mark, so
        the snap distance shrinks with it. Zooming in leaves the mark at the
        size it has at zoom 1.
        """
        return self._vertex_px()
    def _vertex_near_point(self, sx, sy):
        """Nearest vertex whose center lies within half a drawn diameter."""
        limit = self._edge_snap_limit()
        best = None
        found = None
        for vertex in self.vertices:
            x, y = self.to_screen(vertex["x"], vertex["y"])
            delta = dist((sx, sy), (x, y))
            if delta <= limit and (best is None or delta < best):
                best = delta
                found = vertex["id"]
        return found
    def _finish_drag_edge(self, source_id, sx, sy):
        if self.v_by_id(source_id) is None:
            return
        target = self._vertex_near_point(sx, sy)
        if target is None:
            return
        # Add edge draws an undirected edge and allows a loop and a second
        # edge on the same pair. There is no separate switch that refuses
        # either. The new edge has no weight. One commit, so undo drops it.
        self._add_edge(source_id, target, False)
        self.commit()
    def _paint_drag_edge(self):
        drag = self.drag
        if not drag or drag[0] != "edge":
            return
        source = self.v_by_id(drag[1])
        if source is None:
            return
        x1, y1 = self.to_screen(source["x"], source["y"])
        x2, y2 = drag[2], drag[3]
        self.canvas.create_line(
            x1, y1, x2, y2, width=self._stroke_px(2), fill=self._palette()["edge"],
            capstyle="round", tags=("drag-edge",),
        )
    def _edit_weight(self, eid):
        e = next(e for e in self.edges if e["id"] == eid)
        val = simpledialog.askstring(
            "Weight",
            "Edge weight:\nA number is the length on the plane. 3 means three grid squares.",
            initialvalue=self.edge_weight_display(e), parent=self,
        )
        if val is None: return
        e["user_weight"] = val.strip() or None
        self._fit_edge_to_weight(e)
        self.commit(); self.redraw()
    def _fit_edge_to_weight(self, e):
        """Make a numeric weight the center-to-center length, in grid squares."""
        weight = parse_num(e.get("user_weight"))
        if weight is None or weight <= 0:
            return
        u, v = self.v_by_id(e["u"]), self.v_by_id(e["v"])
        if not u or not v:
            return
        target = float(weight) * GRID
        if u is v:
            dx, dy = e["loop_hx"] - u["x"], e["loop_hy"] - u["y"]
            length = math.hypot(dx, dy)
            if length < 1e-9:
                dx, dy, length = 0.0, 1.0, 1.0
            e["loop_hx"] = u["x"] + dx / length * target
            e["loop_hy"] = u["y"] + dy / length * target
            return
        dx, dy = v["x"] - u["x"], v["y"] - u["y"]
        length = math.hypot(dx, dy)
        if abs(length - target) < 1e-6:
            return
        if length < 1e-9:
            dx, dy, length = 1.0, 0.0, 1.0
        nx = u["x"] + dx / length * target
        ny = u["y"] + dy / length * target
        mx, my = nx - v["x"], ny - v["y"]
        v["x"], v["y"] = nx, ny
        self._drop_lod()
        for loop in self.edges:
            if loop["u"] == loop["v"] == v["id"]:
                loop["loop_hx"] += mx
                loop["loop_hy"] += my
    def _edit_label(self, vid):
        v = self.v_by_id(vid)
        dlg = LabelDialog(self, "Vertex label", v["label"] or "", v.get("kind") or "name")
        if dlg.result_value is None: return
        v["label"] = dlg.result_value; v["kind"] = dlg.result_kind
        self._assign_sig(v, dlg.result_value)
        self.commit(); self.redraw()
    def _shift_view(self, nx, ny):
        """Slide the picture with the pointer. A pan does not rebuild each edge and vertex."""
        dx = nx - self.pan_x
        dy = ny - self.pan_y
        self.pan_x = nx
        self.pan_y = ny
        if not dx and not dy:
            return
        try:
            self.canvas.move("all", dx, dy)
        except tk.TclError:
            self.redraw()
            return
        if self.grid_on:
            self.canvas.delete("grid")
            self._draw_grid()
        if self._text_widget is not None:
            self._position_text_editor()
    def redraw(self):
        """Paint once when the event burst ends, not once per mouse movement."""
        self._redraw_needed = True
        if self._redraw_job is not None:
            return
        try:
            self._redraw_job = self.after_idle(self._redraw_flush)
        except tk.TclError:
            self._redraw_job = None
            self._redraw_needed = False
    def _redraw_flush(self):
        self._redraw_job = None
        if not self._redraw_needed:
            return
        self._redraw_needed = False
        try:
            if not self.winfo_exists():
                return
        except tk.TclError:
            return
        self._paint()
    def _paint(self):
        c = self.canvas
        c.delete("all")
        if self.grid_on:
            self._draw_grid()
        mode = self._draw_mode()
        shown_v = shown_e = None
        if mode == "blob":
            self._paint_blob()
        elif mode == "cull":
            shown_v, shown_e = self._visible_items()
            for e in shown_e:
                self._draw_edge(e)
            for v in shown_v:
                self._draw_vertex(v)
        else:
            for e in self.edges:
                self._draw_edge(e)
            for v in self.vertices:
                self._draw_vertex(v)
        if mode != "blob":
            self._paint_item_marks(shown_v, shown_e, "pins")
        self._draw_overlay_preview()
        for d in self.drawings:
            self._draw_drawing(d)
        if self._stroke and self._stroke.get("points"):
            self._draw_drawing(self._stroke)
        for t in self.texts:
            self._draw_text(t)
        if mode != "blob":
            self._paint_item_marks(shown_v, shown_e, "rings")
        if self.marquee:
            x0, y0, x1, y1 = self.marquee
            c.create_rectangle(x0, y0, x1, y1, outline="#3a8fc4", fill="", width=1, dash=(4, 3))
        if self.pending is not None:
            p = self.v_by_id(self.pending)
            if p:
                x, y = self.to_screen(p["x"], p["y"])
                ring = self._ring_px(4)
                c.create_oval(x - ring, y - ring, x + ring, y + ring, outline="#c45c26", width=self._stroke_px(2))
        self._paint_drag_edge()
        if self._rot_center is not None:
            cx, cy = self.to_screen(*self._rot_center)
            ink = self._palette()["fg"]
            c.create_line(cx - 9, cy, cx + 9, cy, fill=ink, width=1)
            c.create_line(cx, cy - 9, cx, cy + 9, fill=ink, width=1)
            c.create_oval(cx - 2, cy - 2, cx + 2, cy + 2, outline=ink)
        self._position_text_editor()
    def _paint_item_marks(self, shown_v, shown_e, phase):
        """Rings and painted edges. A culled view does not walk every selected id."""
        c = self.canvas
        mark_v = None if shown_v is None else {v["id"] for v in shown_v}

        def verts_for(ids):
            if mark_v is None or len(ids) <= len(mark_v):
                return ids
            return mark_v.intersection(ids)

        if phase == "pins":
            for vid in verts_for(self.physics_pinned):
                p = self.v_by_id(vid)
                if not p: continue
                x, y = self.to_screen(p["x"], p["y"])
                ring = self._ring_px(5)
                c.create_oval(x - ring, y - ring, x + ring, y + ring, outline="#e10600", width=self._stroke_px(3))
            return
        for vid in verts_for(self.selected_v):
            p = self.v_by_id(vid)
            if not p: continue
            x, y = self.to_screen(p["x"], p["y"])
            ring = self._ring_px(3)
            c.create_oval(x - ring, y - ring, x + ring, y + ring, outline="#22a35a", width=self._stroke_px(3))
        self._paint_marked_edges(shown_e, self.selected_e, None)
        for vid in verts_for(self.yellow_v):
            pnt = self.v_by_id(vid)
            if not pnt: continue
            x, y = self.to_screen(pnt["x"], pnt["y"])
            ring = self._ring_px(4)
            c.create_oval(x - ring, y - ring, x + ring, y + ring, outline="#e6c200", width=self._stroke_px(3))
        if mark_v is None or len(self.paint_verts) <= len(mark_v):
            paints = self.paint_verts
        else:
            paints = [(vid, col) for vid, col in self.paint_verts if vid in mark_v]
        for vid, col in paints:
            pnt = self.v_by_id(vid)
            if not pnt: continue
            x, y = self.to_screen(pnt["x"], pnt["y"])
            ring = self._ring_px(5)
            c.create_oval(x - ring, y - ring, x + ring, y + ring, outline=col, width=self._stroke_px(3))
        self._paint_marked_edges(shown_e, None, self.paint_edges)
    def _paint_marked_edges(self, shown_e, selected_ids, painted):
        if painted is not None:
            pairs = painted
            wanted = {eid for eid, _col in painted}
            color_of = dict(painted)
        else:
            pairs = None
            wanted = selected_ids
            color_of = None
        if not wanted:
            return
        if shown_e is None:
            if pairs is None:
                for eid in wanted:
                    e = next((e for e in self.edges if e["id"] == eid), None)
                    if e:
                        self._draw_edge_overlay(e)
            else:
                for eid, col in pairs:
                    e = next((e for e in self.edges if e["id"] == eid), None)
                    if e:
                        self._draw_edge_colored(e, col)
            return
        if len(wanted) > len(shown_e):
            for e in shown_e:
                if e["id"] not in wanted:
                    continue
                if color_of is None:
                    self._draw_edge_overlay(e)
                else:
                    self._draw_edge_colored(e, color_of.get(e["id"], "#22a35a"))
            return
        by_id = {e["id"]: e for e in shown_e}
        if pairs is None:
            for eid in wanted:
                e = by_id.get(eid)
                if e:
                    self._draw_edge_overlay(e)
        else:
            for eid, col in pairs:
                e = by_id.get(eid)
                if e:
                    self._draw_edge_colored(e, col)
    def _draw_grid(self):
        # A far zoom would walk a grid line for every square on a huge catalog.
        if self.zoom * GRID < 4:
            return
        c = self.canvas
        w = c.winfo_width() or 800; h = c.winfo_height() or 600
        x0, y0 = self.to_world(0, h); x1, y1 = self.to_world(w, 0)
        i0, i1 = int(math.floor(x0 / GRID)) - 1, int(math.ceil(x1 / GRID)) + 1
        j0, j1 = int(math.floor(y0 / GRID)) - 1, int(math.ceil(y1 / GRID)) + 1
        if i1 - i0 > 600 or j1 - j0 > 600:
            return
        for i in range(i0, i1 + 1):
            sx0, _ = self.to_screen(i * GRID, y0)
            pal = self._palette()
            c.create_line(sx0, 0, sx0, h, fill=pal["axis"] if i == 0 else pal["grid"], width=2 if i == 0 else 1, tags=("grid",))
        for j in range(j0, j1 + 1):
            _, sy0 = self.to_screen(x0, j * GRID)
            pal = self._palette()
            c.create_line(0, sy0, w, sy0, fill=pal["axis"] if j == 0 else pal["grid"], width=2 if j == 0 else 1, tags=("grid",))
    def _view_size(self):
        w = self.canvas.winfo_width() or 800
        h = self.canvas.winfo_height() or 600
        if w < 50:
            w = 800
        if h < 50:
            h = 600
        return w, h
    def _frame_box(self, xmin, ymin, xmax, ymax, target_px=72):
        """Put a world box at the center of the canvas, about target_px on its long side."""
        w, h = self._view_size()
        span = max(xmax - xmin, ymax - ymin, 1.0)
        self.zoom = max(MIN_ZOOM, min(1.0, target_px / span))
        cx = (xmin + xmax) / 2.0
        cy = (ymin + ymax) / 2.0
        self.pan_x = w / 2.0 - cx * self.zoom
        self.pan_y = h / 2.0 + cy * self.zoom
        self._view_ready = True
    def _frame_added(self, vertex_start, text_start):
        xs = [v["x"] for v in self.vertices[vertex_start:]]
        ys = [v["y"] for v in self.vertices[vertex_start:]]
        for t in self.texts[text_start:]:
            xs.append(t["x"])
            ys.append(t["y"])
        if not xs:
            return
        self._frame_box(min(xs), min(ys), max(xs), max(ys))
    def _world_window(self):
        w, h = self._view_size()
        x0, y_bottom = self.to_world(0, h)
        x1, y_top = self.to_world(w, 0)
        return min(x0, x1), min(y_bottom, y_top), max(x0, x1), max(y_bottom, y_top)
    def _drop_lod(self):
        """Positions changed. The next draw rebuilds the far-zoom index."""
        self._lod = None
    def _component_records(self, verts, edges, id_to_i):
        """One record per connected piece: vertex indexes, ids, and the world box."""
        n = len(verts)
        parent = list(range(n))

        def find(i):
            while parent[i] != i:
                parent[i] = parent[parent[i]]
                i = parent[i]
            return i

        for edge in edges:
            ui = id_to_i.get(edge.get("u"))
            vi = id_to_i.get(edge.get("v"))
            if ui is None or vi is None or ui == vi:
                continue
            ru, rv = find(ui), find(vi)
            if ru != rv:
                parent[rv] = ru
        groups = {}
        for i in range(n):
            groups.setdefault(find(i), []).append(i)
        comps = []
        for indices in groups.values():
            ids = []
            xs = []
            ys = []
            for i in indices:
                vertex = verts[i]
                ids.append(vertex["id"])
                xs.append(vertex["x"])
                ys.append(vertex["y"])
            comps.append({
                "idx": indices,
                "ids": ids,
                "box": (min(xs), min(ys), max(xs), max(ys)),
            })
        return comps

    def _tree_pitch(self, comps):
        """Usual distance from a tree to its nearest neighbor. The gaps between grids do not set it."""
        n = len(comps)
        if n < 2:
            return 0.0
        centers = []
        minx = miny = math.inf
        maxx = maxy = -math.inf
        for comp in comps:
            x0, y0, x1, y1 = comp["box"]
            cx = (x0 + x1) * 0.5
            cy = (y0 + y1) * 0.5
            centers.append((cx, cy))
            if cx < minx:
                minx = cx
            if cy < miny:
                miny = cy
            if cx > maxx:
                maxx = cx
            if cy > maxy:
                maxy = cy
        span = max(maxx - minx, maxy - miny, 1.0)
        cell = max(span / math.sqrt(n), 1.0)
        buckets = {}
        for i, (x, y) in enumerate(centers):
            key = (int(math.floor(x / cell)), int(math.floor(y / cell)))
            buckets.setdefault(key, []).append(i)
        dists = []
        for i, (x, y) in enumerate(centers):
            ix = int(math.floor(x / cell))
            iy = int(math.floor(y / cell))
            best = None
            for rad in range(0, 8):
                for cx in range(ix - rad, ix + rad + 1):
                    for cy in range(iy - rad, iy + rad + 1):
                        if rad and max(abs(cx - ix), abs(cy - iy)) != rad:
                            continue
                        for j in buckets.get((cx, cy), ()):
                            if j == i:
                                continue
                            dist_xy = math.hypot(centers[j][0] - x, centers[j][1] - y)
                            if dist_xy > 1e-9 and (best is None or dist_xy < best):
                                best = dist_xy
                if best is not None and best <= (rad + 1) * cell:
                    break
            if best is not None:
                dists.append(best)
        if not dists:
            return 0.0
        dists.sort()
        return dists[len(dists) // 2]

    def _trees_across_zoom(self, lod):
        """How many packed trees fit in the window at this zoom. Pan is not part of it."""
        pitch = float(lod.get("tree_pitch") or 0.0)
        comps = lod.get("comps") or ()
        if pitch <= 1e-9:
            return 1 if comps else 0
        w, h = self._view_size()
        z = max(self.zoom, MIN_ZOOM)
        return (w / z) / pitch * (h / z) / pitch

    def _draw_mode(self):
        if len(self.vertices) + len(self.edges) <= LOD_ITEM_LIMIT:
            return "full"
        lod = self._ensure_lod()
        if self._trees_across_zoom(lod) >= BLOB_TREE_LIMIT:
            return "blob"
        return "cull"

    def _arm_marquee(self, sx, sy, toggle_ids):
        """Shift-drag draws a box. A short shift-click toggles toggle_ids."""
        self._marquee_toggle = set(toggle_ids) if toggle_ids else None
        self.drag = ("marquee", sx, sy, sx, sy)
        self.marquee = (sx, sy, sx, sy)
        self.redraw()

    def _begin_vertex_drag(self, sx, sy):
        origins = {}
        for mid in self.selected_v:
            vertex = self.v_by_id(mid)
            if vertex:
                origins[mid] = (vertex["x"], vertex["y"])
        loops = {}
        lod = self._lod
        if lod is None or lod.get("has_loop"):
            chosen = self.selected_v
            loops = {
                edge["id"]: (edge["loop_hx"], edge["loop_hy"])
                for edge in self.edges
                if edge["u"] == edge["v"] and edge["u"] in chosen
            }
        self.drag = ("vg", sx, sy, origins, loops)

    def _match_selected_edges(self):
        chosen = self.selected_v
        self.selected_e = {
            edge["id"] for edge in self.edges
            if edge["u"] in chosen and edge["v"] in chosen
        }

    def _blob_mouse_down(self, sx, sy, shift):
        """Box-select with shift. A press on a blob moves the highlight."""
        ids = self._blob_ids_at(sx, sy)
        if shift:
            self._arm_marquee(sx, sy, ids)
            return
        if ids:
            chosen = set(ids)
            if not chosen <= self.selected_v:
                self.selected_v = chosen
                self._match_selected_edges()
            self._begin_vertex_drag(sx, sy)
            self.redraw()
            return
        self._clear_selection()
        self.drag = ("pan", None, sx, sy, self.pan_x, self.pan_y)
        self.redraw()

    def _blob_ids_at(self, sx, sy):
        """Vertex ids of the tree under the pointer, or None."""
        lod = self._ensure_lod()
        wx, wy = self.to_world(sx, sy)
        pad = 4.0 / max(self.zoom, MIN_ZOOM)
        best = None
        best_area = None
        for comp in lod.get("comps") or ():
            x0, y0, x1, y1 = comp["box"]
            if wx < x0 - pad or wx > x1 + pad or wy < y0 - pad or wy > y1 + pad:
                continue
            area = max(x1 - x0, pad) * max(y1 - y0, pad)
            if best_area is None or area < best_area:
                best = comp["ids"]
                best_area = area
        return best
    def _ensure_lod(self):
        """Index vertices once so a far zoom does not walk every tree on each redraw."""
        verts = self.vertices
        edges = self.edges
        sig = (id(verts), id(edges), len(verts), len(edges))
        cached = self._lod
        if cached is not None and cached.get("sig") == sig:
            return cached
        if not verts:
            lod = {
                "sig": sig, "xmin": 0.0, "ymin": 0.0, "xmax": 1.0, "ymax": 1.0,
                "origin": (0.0, 0.0), "cell": 1.0, "ix_max": 0, "iy_max": 0,
                "vcells": {}, "ecells": {}, "atlas": bytearray(BLOB_ATLAS * BLOB_ATLAS),
                "has_loop": False, "comps": [], "tree_pitch": 0.0,
            }
            self._lod = lod
            return lod
        xs = [v["x"] for v in verts]
        ys = [v["y"] for v in verts]
        xmin, xmax = min(xs), max(xs)
        ymin, ymax = min(ys), max(ys)
        span = max(xmax - xmin, ymax - ymin, 1.0)
        side = max(1, int(math.sqrt(len(verts) / 64.0)))
        cell = max(span / side, 1.0)
        spanx = xmax - xmin if xmax - xmin >= 1e-9 else 1.0
        spany = ymax - ymin if ymax - ymin >= 1e-9 else 1.0
        scale_x = (BLOB_ATLAS - 1) / spanx
        scale_y = (BLOB_ATLAS - 1) / spany
        vcells = {}
        atlas = bytearray(BLOB_ATLAS * BLOB_ATLAS)
        ix_max = 0
        iy_max = 0
        for i, v in enumerate(verts):
            ix = int((v["x"] - xmin) / cell)
            iy = int((v["y"] - ymin) / cell)
            if ix < 0:
                ix = 0
            if iy < 0:
                iy = 0
            if ix > ix_max:
                ix_max = ix
            if iy > iy_max:
                iy_max = iy
            vcells.setdefault((ix, iy), []).append(i)
            ax = int((v["x"] - xmin) * scale_x)
            ay = int((ymax - v["y"]) * scale_y)
            if ax < 0:
                ax = 0
            elif ax >= BLOB_ATLAS:
                ax = BLOB_ATLAS - 1
            if ay < 0:
                ay = 0
            elif ay >= BLOB_ATLAS:
                ay = BLOB_ATLAS - 1
            atlas[ay * BLOB_ATLAS + ax] = 1
        id_to_i = {v["id"]: i for i, v in enumerate(verts)}
        ecells = {}
        has_loop = False

        def walk(ix, iy, jx, jy):
            dx = abs(jx - ix)
            dy = abs(jy - iy)
            sx = 1 if ix < jx else -1
            sy = 1 if iy < jy else -1
            err = dx - dy
            x, y = ix, iy
            guard = dx + dy + 1
            while True:
                yield x, y
                if x == jx and y == jy:
                    return
                guard -= 1
                if guard < 0:
                    yield jx, jy
                    return
                e2 = 2 * err
                if e2 > -dy:
                    err -= dy
                    x += sx
                if e2 < dx:
                    err += dx
                    y += sy

        for ei, e in enumerate(edges):
            if e["u"] == e["v"]:
                has_loop = True
            ui = id_to_i.get(e.get("u"))
            vi = id_to_i.get(e.get("v"))
            if ui is None or vi is None:
                continue
            u, v = verts[ui], verts[vi]
            ix = int((u["x"] - xmin) / cell)
            iy = int((u["y"] - ymin) / cell)
            jx = int((v["x"] - xmin) / cell)
            jy = int((v["y"] - ymin) / cell)
            if ix < 0:
                ix = 0
            if iy < 0:
                iy = 0
            if jx < 0:
                jx = 0
            if jy < 0:
                jy = 0
            for cx, cy in walk(ix, iy, jx, jy):
                ecells.setdefault((cx, cy), []).append(ei)
        comps = self._component_records(verts, edges, id_to_i)
        lod = {
            "sig": sig, "xmin": xmin, "ymin": ymin, "xmax": xmax, "ymax": ymax,
            "origin": (xmin, ymin), "cell": cell, "ix_max": ix_max, "iy_max": iy_max,
            "vcells": vcells, "ecells": ecells, "atlas": atlas, "has_loop": has_loop,
            "comps": comps, "tree_pitch": self._tree_pitch(comps),
        }
        self._lod = lod
        return lod
    def _cell_span(self, lod, xmin, ymin, xmax, ymax):
        cell = lod["cell"]
        ox, oy = lod["origin"]
        ix0 = int(math.floor((xmin - ox) / cell)) - 1
        iy0 = int(math.floor((ymin - oy) / cell)) - 1
        ix1 = int(math.floor((xmax - ox) / cell)) + 1
        iy1 = int(math.floor((ymax - oy) / cell)) + 1
        ix0 = max(0, ix0)
        iy0 = max(0, iy0)
        ix1 = min(lod["ix_max"], ix1)
        iy1 = min(lod["iy_max"], iy1)
        return ix0, iy0, ix1, iy1
    def _visible_items(self):
        lod = self._ensure_lod()
        x0, y0, x1, y1 = self._world_window()
        margin = max(3 * GRID, (VERTEX_R + 8) / max(self.zoom, MIN_ZOOM))
        ix0, iy0, ix1, iy1 = self._cell_span(lod, x0 - margin, y0 - margin, x1 + margin, y1 + margin)
        verts = []
        edges = []
        if ix1 < ix0 or iy1 < iy0:
            return verts, edges
        vcells = lod["vcells"]
        ecells = lod["ecells"]
        seen = set()
        for ix in range(ix0, ix1 + 1):
            for iy in range(iy0, iy1 + 1):
                for i in vcells.get((ix, iy), ()):
                    verts.append(self.vertices[i])
                for i in ecells.get((ix, iy), ()):
                    if i in seen:
                        continue
                    seen.add(i)
                    edges.append(self.edges[i])
        return verts, edges
    def _blob_marks(self):
        """Screen oval for each tree in view. Selected trees are green."""
        lod = self._ensure_lod()
        comps = lod.get("comps") or ()
        if not comps:
            return []
        x0, y0, x1, y1 = self._world_window()
        verts = self.vertices
        selected = self.selected_v
        dragging = bool(self.drag) and self.drag[0] == "vg"
        all_selected = bool(verts) and len(selected) == len(verts)
        ink = self._rgb(self._palette()["vline"])
        full = (0x22, 0xA3, 0x5A)
        partial = (0x8F, 0xD0, 0xA8)
        marks = []
        for comp in comps:
            box = comp["box"]
            ids = comp["ids"]
            cached_miss = box[2] < x0 or box[0] > x1 or box[3] < y0 or box[1] > y1
            if cached_miss and not (dragging and any(vid in selected for vid in ids)):
                continue
            idx = comp["idx"]
            vertex = verts[idx[0]]
            xmin = xmax = vertex["x"]
            ymin = ymax = vertex["y"]
            for i in idx[1:]:
                vertex = verts[i]
                x, y = vertex["x"], vertex["y"]
                if x < xmin:
                    xmin = x
                elif x > xmax:
                    xmax = x
                if y < ymin:
                    ymin = y
                elif y > ymax:
                    ymax = y
            if xmax < x0 or xmin > x1 or ymax < y0 or ymin > y1:
                continue
            sx0, sy_top = self.to_screen(xmin, ymax)
            sx1, sy_bot = self.to_screen(xmax, ymin)
            if sx0 <= sx1:
                left, right = sx0, sx1
            else:
                left, right = sx1, sx0
            if sy_top <= sy_bot:
                top, bot = sy_top, sy_bot
            else:
                top, bot = sy_bot, sy_top
            if right - left < 3.0:
                mid = (left + right) * 0.5
                left, right = mid - 1.5, mid + 1.5
            if bot - top < 3.0:
                mid = (top + bot) * 0.5
                top, bot = mid - 1.5, mid + 1.5
            pad_x = max(1.0, (right - left) * 0.18)
            pad_y = max(1.0, (bot - top) * 0.18)
            if right - left > pad_x * 2.0 + 2.0:
                left += pad_x
                right -= pad_x
            if bot - top > pad_y * 2.0 + 2.0:
                top += pad_y
                bot -= pad_y
            if all_selected or (selected and all(vid in selected for vid in ids)):
                color = full
            elif selected and any(vid in selected for vid in ids):
                color = partial
            else:
                color = ink
            marks.append((left, top, right, bot, color))
        return marks

    def _paint_blob(self):
        """One oval per tree, with a gap so neighboring trees stay apart."""
        marks = self._blob_marks()
        if not marks:
            return
        w, h = self._view_size()
        stride = max(1, (max(w, h) + BLOB_RASTER - 1) // BLOB_RASTER)
        rw = max(1, (w + stride - 1) // stride)
        rh = max(1, (h + stride - 1) // stride)
        bg = self._rgb(self._palette()["canvas"])
        count = rw * rh
        if bg == (255, 255, 255):
            buf = bytearray([255]) * (count * 3)
        elif bg == (0, 0, 0):
            buf = bytearray(count * 3)
        else:
            pixel = bytes(bg)
            row = pixel * rw
            buf = bytearray(count * 3)
            step = rw * 3
            for y in range(rh):
                start = y * step
                buf[start:start + step] = row
        hit_any = False
        for left, top, right, bot, color in marks:
            rx0 = int(left // stride)
            ry0 = int(top // stride)
            rx1 = int(math.ceil(right / stride))
            ry1 = int(math.ceil(bot / stride))
            if rx0 < 0:
                rx0 = 0
            if ry0 < 0:
                ry0 = 0
            if rx1 > rw:
                rx1 = rw
            if ry1 > rh:
                ry1 = rh
            if rx1 <= rx0 or ry1 <= ry0:
                continue
            cx = (left + right) * 0.5 / stride
            cy = (top + bot) * 0.5 / stride
            rad_x = max((right - left) * 0.5 / stride, 0.5)
            rad_y = max((bot - top) * 0.5 / stride, 0.5)
            inv_x = 1.0 / (rad_x * rad_x)
            inv_y = 1.0 / (rad_y * rad_y)
            cr, cg, cb_ = color
            for iy in range(ry0, ry1):
                dy = (iy + 0.5) - cy
                yy = dy * dy * inv_y
                if yy > 1.0:
                    continue
                row_at = iy * rw * 3
                for ix in range(rx0, rx1):
                    dx = (ix + 0.5) - cx
                    if dx * dx * inv_x + yy > 1.0:
                        continue
                    at = row_at + ix * 3
                    buf[at] = cr
                    buf[at + 1] = cg
                    buf[at + 2] = cb_
                    hit_any = True
        if not hit_any:
            return
        ppm = b"P6\n%d %d\n255\n" % (rw, rh) + bytes(buf)
        photo = tk.PhotoImage(data=ppm)
        if stride > 1:
            photo = photo.zoom(stride, stride)
        self._blob_photo = photo
        self.canvas.create_image(0, 0, image=photo, anchor="nw", tags=("blob",))
    def _rgb(self, color):
        if not color or color == "white":
            return (255, 255, 255)
        if color == "black":
            return (0, 0, 0)
        text = str(color).lstrip("#")
        if len(text) == 6:
            try:
                return (int(text[0:2], 16), int(text[2:4], 16), int(text[4:6], 16))
            except ValueError:
                pass
        return (31, 59, 87)
    def _select_vertices_indexed(self, xa, ya, xb, yb):
        lod = self._ensure_lod()
        wx0, wy0 = self.to_world(xa, ya)
        wx1, wy1 = self.to_world(xb, yb)
        wxa, wxb = min(wx0, wx1), max(wx0, wx1)
        wya, wyb = min(wy0, wy1), max(wy0, wy1)
        eps = 0.51 / max(self.zoom, MIN_ZOOM)
        covers = (
            wxa <= lod["xmin"] + eps and wxb >= lod["xmax"] - eps
            and wya <= lod["ymin"] + eps and wyb >= lod["ymax"] - eps
        )
        if covers:
            self.selected_v = {v["id"] for v in self.vertices}
            chosen = self.selected_v
            self.selected_e = {e["id"] for e in self.edges if e["u"] in chosen and e["v"] in chosen}
            return
        ix0, iy0, ix1, iy1 = self._cell_span(lod, wxa, wya, wxb, wyb)
        chosen = set()
        if ix1 >= ix0 and iy1 >= iy0:
            vcells = lod["vcells"]
            for ix in range(ix0, ix1 + 1):
                for iy in range(iy0, iy1 + 1):
                    for i in vcells.get((ix, iy), ()):
                        v = self.vertices[i]
                        sx, sy = self.to_screen(v["x"], v["y"])
                        if xa <= sx <= xb and ya <= sy <= yb:
                            chosen.add(v["id"])
        self.selected_v = chosen
        selected_e = set()
        if chosen and ix1 >= ix0 and iy1 >= iy0:
            seen = set()
            ecells = lod["ecells"]
            for ix in range(ix0, ix1 + 1):
                for iy in range(iy0, iy1 + 1):
                    for i in ecells.get((ix, iy), ()):
                        if i in seen:
                            continue
                        seen.add(i)
                        e = self.edges[i]
                        if e["u"] in chosen and e["v"] in chosen:
                            selected_e.add(e["id"])
        self.selected_e = selected_e
    def _near_cells(self, sx, sy, reach_px):
        lod = self._ensure_lod()
        wx, wy = self.to_world(sx, sy)
        reach = reach_px / max(self.zoom, MIN_ZOOM)
        ix0, iy0, ix1, iy1 = self._cell_span(lod, wx - reach, wy - reach, wx + reach, wy + reach)
        if (ix1 - ix0 + 1) * (iy1 - iy0 + 1) > 64:
            cell = lod["cell"]
            ox, oy = lod["origin"]
            ix = int((wx - ox) / cell)
            iy = int((wy - oy) / cell)
            ix0, iy0, ix1, iy1 = self._cell_span(lod, ox + ix * cell, oy + iy * cell, ox + ix * cell, oy + iy * cell)
        return lod, ix0, iy0, ix1, iy1
    def _hit_vertex_indexed(self, sx, sy):
        radius = self._vertex_px()
        reach = radius + 4 * self._picture_scale()
        lod, ix0, iy0, ix1, iy1 = self._near_cells(sx, sy, reach)
        best, bid = radius + 1, None
        if ix1 < ix0 or iy1 < iy0:
            return None
        vcells = lod["vcells"]
        for ix in range(ix0, ix1 + 1):
            for iy in range(iy0, iy1 + 1):
                for i in vcells.get((ix, iy), ()):
                    v = self.vertices[i]
                    x, y = self.to_screen(v["x"], v["y"])
                    d = dist((sx, sy), (x, y))
                    if d <= reach and d < best:
                        best, bid = d, v["id"]
        return bid
    def _hit_edge_indexed(self, sx, sy):
        lod, ix0, iy0, ix1, iy1 = self._near_cells(sx, sy, HIT_EDGE + 1)
        best, bid = HIT_EDGE + 1, None
        if ix1 < ix0 or iy1 < iy0:
            return None
        seen = set()
        ecells = lod["ecells"]
        for ix in range(ix0, ix1 + 1):
            for iy in range(iy0, iy1 + 1):
                for i in ecells.get((ix, iy), ()):
                    if i in seen:
                        continue
                    seen.add(i)
                    e = self.edges[i]
                    d = self._edge_dist_screen(e, sx, sy)
                    if d < best:
                        best, bid = d, e["id"]
        return bid
    def _draw_vertex(self, v):
        x, y = self.to_screen(v["x"], v["y"])
        pal = self._palette()
        radius = self._vertex_px()
        scale = self._picture_scale()
        self.canvas.create_oval(x - radius, y - radius, x + radius, y + radius,
                                fill=v.get("fill") or pal["vertex"], outline=pal["vline"], width=self._stroke_px(2))
        if not self._marks_on():
            return
        if v.get("label"):
            self.canvas.create_text(x, y, text=str(v["label"]), fill=pal["fg"],
                                    font=("Helvetica", max(7, round(11 * scale)), "bold"))
        if self.ecc_on and v["id"] in self.ecc_map:
            self.canvas.create_text(x + radius + 16 * scale, y - radius, text=f"ϵ={self.ecc_map[v['id']]}",
                                    fill=pal["fg"], font=("Helvetica", max(7, round(9 * scale))))
    def _edge_screen_ends(self, e):
        """Screen endpoints. A directed edge stops at the rim so the head stays visible."""
        u, v = self.v_by_id(e["u"]), self.v_by_id(e["v"])
        if not u or not v:
            return None
        if e["u"] == e["v"]:
            hx, hy = self.to_screen(e["loop_hx"], e["loop_hy"])
            ux, uy = self.to_screen(u["x"], u["y"])
            dx, dy = ux - hx, uy - hy
            length = math.hypot(dx, dy) or 1.0
            if not e["directed"]:
                return ("loop", ux, uy, hx, hy, ux, uy)
            rim = self._vertex_px() + 2 * self._picture_scale()
            sx = ux + (hx - ux) / length * rim
            sy = uy + (hy - uy) / length * rim
            tip_x = ux - dx / length * rim
            tip_y = uy - dy / length * rim
            return ("loop", sx, sy, hx, hy, tip_x, tip_y)
        off = self._multi_offset(e)
        x1, y1 = self.to_screen(u["x"] + off[0], u["y"] + off[1])
        x2, y2 = self.to_screen(v["x"] + off[0], v["y"] + off[1])
        if not e["directed"]:
            return ("line", x1, y1, x2, y2)
        dx, dy = x2 - x1, y2 - y1
        length = math.hypot(dx, dy) or 1.0
        ux, uy = dx / length, dy / length
        scale = self._picture_scale()
        rim = self._vertex_px() + 2 * scale
        if 2 * rim + 8 * scale >= length:
            tip_x, tip_y = x2 - ux * rim, y2 - uy * rim
            tail_x, tail_y = tip_x - ux * 22 * scale, tip_y - uy * 22 * scale
            return ("line", tail_x, tail_y, tip_x, tip_y)
        return ("line", x1 + ux * (self._vertex_px() - 2 * scale), y1 + uy * (self._vertex_px() - 2 * scale), x2 - ux * rim, y2 - uy * rim)
    def _paint_arrowhead(self, x1, y1, x2, y2, fill):
        dx, dy = x2 - x1, y2 - y1
        length = math.hypot(dx, dy)
        if length < 1:
            return
        ux, uy = dx / length, dy / length
        scale = self._picture_scale()
        head, half = 15.0 * scale, 6.5 * scale
        bx, by = x2 - ux * head, y2 - uy * head
        self.canvas.create_line(x1, y1, bx, by, width=self._stroke_px(2), fill=fill, capstyle="round")
        px, py = -uy * half, ux * half
        self.canvas.create_polygon(x2, y2, bx + px, by + py, bx - px, by - py, fill=fill, outline=fill)
    def _draw_edge(self, e):
        u, v = self.v_by_id(e["u"]), self.v_by_id(e["v"])
        if not u or not v: return
        ends = self._edge_screen_ends(e)
        if ends is None: return
        wtxt = self._drawn_weight(e) if self._marks_on() else None
        ink = self._palette()["edge"]
        width = self._stroke_px(2)
        scale = self._picture_scale()
        if ends[0] == "loop":
            _, sx, sy, hx, hy, tx, ty = ends
            if e["directed"]:
                self._paint_arrowhead_curve(sx, sy, hx, hy, tx, ty, ink)
            else:
                self.canvas.create_line(sx, sy, hx, hy, tx, ty, smooth=True, width=width, fill=ink)
            handle = HANDLE_R * scale
            self.canvas.create_rectangle(hx - handle, hy - handle, hx + handle, hy + handle, fill="#f3d27a", outline="#7a5b12")
            if wtxt is not None:
                self.canvas.create_text(hx + 12 * scale, hy - 12 * scale, text=wtxt, fill=self._palette()["fg"],
                                        font=("Helvetica", max(7, round(9 * scale))))
            return
        _, x1, y1, x2, y2 = ends
        if e["directed"]:
            self._paint_arrowhead(x1, y1, x2, y2, ink)
        else:
            self.canvas.create_line(x1, y1, x2, y2, width=width, fill=ink)
        if wtxt is not None:
            self.canvas.create_text((x1 + x2) / 2, (y1 + y2) / 2 - 10 * scale, text=wtxt, fill=self._palette()["fg"],
                                    font=("Helvetica", max(7, round(9 * scale))))
    def _paint_arrowhead_curve(self, sx, sy, hx, hy, tx, ty, fill):
        dx, dy = tx - hx, ty - hy
        length = math.hypot(dx, dy) or 1.0
        ux, uy = dx / length, dy / length
        scale = self._picture_scale()
        head, half = 15.0 * scale, 6.5 * scale
        bx, by = tx - ux * head, ty - uy * head
        self.canvas.create_line(sx, sy, hx, hy, bx, by, smooth=True, width=self._stroke_px(2), fill=fill, capstyle="round")
        px, py = -uy * half, ux * half
        self.canvas.create_polygon(tx, ty, bx + px, by + py, bx - px, by - py, fill=fill, outline=fill)
    def _draw_edge_overlay(self, e):
        self._draw_edge_colored(e, "#22a35a")
    def _draw_edge_colored(self, e, col):
        ends = self._edge_screen_ends(e)
        if ends is None: return
        if ends[0] == "loop":
            _, sx, sy, hx, hy, tx, ty = ends
            if e["directed"]:
                dx, dy = tx - hx, ty - hy
                length = math.hypot(dx, dy) or 1.0
                tx, ty = tx - dx / length * 16, ty - dy / length * 16
            self.canvas.create_line(sx, sy, hx, hy, tx, ty, smooth=True, width=self._stroke_px(4), fill=col)
            return
        _, x1, y1, x2, y2 = ends
        if e["directed"]:
            dx, dy = x2 - x1, y2 - y1
            length = math.hypot(dx, dy) or 1.0
            shrink = 16 * self._picture_scale()
            x2, y2 = x2 - dx / length * shrink, y2 - dy / length * shrink
        self.canvas.create_line(x1, y1, x2, y2, width=self._stroke_px(4), fill=col)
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
