"""Things on top of the graph: ink, physics, night mode, and snapped windows.

Edit this file for: the drawing tool, highlight strokes, simulated physics,
the night-mode colors on dialogs, and sticking popup windows to the main window.

Mixin: StageMixin
Drawings live in self.drawings. Physics state uses physics_on, physics_vel,
physics_scope, and physics_pinned. Colors for the board itself are _palette in app.py.
"""

from __future__ import annotations

import math
import tkinter as tk
from tkinter import messagebox

from .popups import acquire
from .widgets import GRID, flat_button


class StageMixin:
    def _blend(self, hexcol, alpha):
        h = hexcol.lstrip("#")
        if len(h) == 3: h = "".join(c * 2 for c in h)
        try:
            r, g, b = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
        except ValueError:
            r, g, b = 230, 194, 0
        a = max(0.0, min(1.0, alpha))
        return f"#{int(r*a+255*(1-a)):02x}{int(g*a+255*(1-a)):02x}{int(b*a+255*(1-a)):02x}"
    def _arm_pen(self):
        self.draw_kind = "free"
        self.draw_color = "#000000"
        self.draw_alpha = 1.0
        self.draw_width = 3.0
    def _close_draw_dialog(self):
        win = getattr(self, "_draw_win", None)
        self._draw_win = None
        if win is None:
            return
        try:
            win.destroy()
        except tk.TclError:
            pass
    def _drawing_dialog(self):
        existing = getattr(self, "_draw_win", None)
        if existing is not None:
            try:
                if existing.winfo_exists():
                    existing.deiconify()
                    existing.lift()
                    existing.focus_force()
                    return
            except tk.TclError:
                pass
        win, fill = acquire(self, "drawing", "Drawing", width=280, height=420)
        if not fill:
            self._draw_win = win
            return
        self._draw_win = win
        kind = tk.StringVar(value=self.draw_kind)
        col = tk.StringVar(value=self.draw_color)
        tk.Radiobutton(win, text="Automatic highlighting", variable=kind, value="auto", fg="black", bg="white", selectcolor="white").pack(anchor="w", padx=12)
        tk.Radiobutton(win, text="Free draw", variable=kind, value="free", fg="black", bg="white", selectcolor="white").pack(anchor="w", padx=12)
        for name, hx in (("black", "#000000"), ("yellow", "#e6c200"), ("red", "#d62728"), ("blue", "#1f77b4"), ("green", "#2ca02c")):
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
        tk.Label(win, text="The black pen is ready. Draw on the board.\nDouble-click empty board to return to Mouse.", fg="black", bg="white", justify="left").pack(anchor="w", padx=12, pady=4)
        def close():
            if self._draw_win is win:
                self._draw_win = None
            win.destroy()
        flat_button(win, text="Close", fg="black", bg="white", command=close).pack(pady=8)
        win.protocol("WM_DELETE_WINDOW", close)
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
            x, y = self.to_screen(v["x"], v["y"]); pad = self._ring_px(4) + w
            self.canvas.create_oval(x - pad, y - pad, x + pad, y + pad, outline=col, width=max(1, w))
        elif d.get("kind") == "ehl":
            e = next((e for e in self.edges if e["id"] == d.get("eid")), None)
            if e: self._draw_edge_colored(e, col)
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
        win, _fill = acquire(self, "edit-overlays", "Edit overlays", width=460, height=420, rebuild=True)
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
                    ring = self._ring_px(6)
                    self.canvas.create_oval(x - ring, y - ring, x + ring, y + ring, outline=red, width=self._stroke_px(3))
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
        existing = getattr(self, "physics_win", None)
        if existing is not None:
            try:
                if existing.winfo_exists():
                    existing.deiconify()
                    existing.lift()
                    existing.focus_force()
                    return
            except tk.TclError:
                pass
        win, _fill = acquire(self, "physics", "Physics", width=340, height=420)
        self.physics_win = win

        def close_physics():
            if getattr(self, "physics_win", None) is win:
                self._stop_physics(commit=self.physics_on)

        win.protocol("WM_DELETE_WINDOW", close_physics)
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
    def _stick_physics_to_floor(self):
        height = self.canvas.winfo_height() or 600
        floor = self.to_world(0, max(0, height - self._vertex_px() - 6))[1]
        for vid in list(self.physics_scope):
            v = self.v_by_id(vid)
            if not v or v["y"] >= floor:
                continue
            v["y"] = floor
            vx, vy = self.physics_vel.get(vid, (0.0, 0.0))
            self.physics_vel[vid] = (0.0, 0.0)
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
        paint_chapters = getattr(self, "_paint_chapters", None)
        if paint_chapters is not None:
            paint_chapters()
        paint_expand = getattr(self, "_paint_expand_popups", None)
        if paint_expand is not None:
            paint_expand()
        paint_lesson = getattr(self, "_paint_lesson", None)
        if paint_lesson is not None:
            paint_lesson()
        self.redraw()
    def _theme_watch(self):
        if self.night:
            for child in self.winfo_children():
                if not isinstance(child, tk.Toplevel) or getattr(child, "_own_theme", False):
                    continue
                if getattr(child, "_night_done", False) is not self.night:
                    self._paint_theme(child)
                    child._night_done = self.night
        self.after(500, self._theme_watch)
    def _paint_theme(self, widget):
        pal = self._palette()
        panel = widget is self.right or self._under(widget, self.right)
        bar = getattr(self, "chapter_bar", None)
        if bar is not None and (widget is bar or self._under(widget, bar)):
            panel = True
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
                if widget is getattr(self, "_chapter_canvas", None):
                    widget.configure(bg=pal["panel"], highlightthickness=0)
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
