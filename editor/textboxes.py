"""Notes drawn on the board.

Edit this file for: placing a text box, typing in it, wrapping, fonts, and resize.

Mixin: TextBoxMixin
Owns: texts, text_edit, the editor widget, and the font cache.
The mouse code in app.py calls hit_text, hit_text_handle, _place_text,
_begin_text_edit, _resize_text_box, _draw_text, and _end_text_edit.
Shared board methods live on GraphEditor in app.py.
"""

from __future__ import annotations

import tkinter as tk
import tkinter.font as tkfont

from .popups import acquire
from .widgets import GRID, HANDLE_R, dist, flat_button

# Width and height are world units. 36 by 22 is the old screen-pixel clamp
# at zoom 1, so a resize at that zoom is unchanged. The floor does not grow
# when the view zooms out, and it does not shrink when the view zooms in.
TEXT_MIN_W = 36.0
TEXT_MIN_H = 22.0

# These stored inks mean "use the theme", not a hue the user picked.
# Black and white both follow the theme, so a white chip does not
# disappear on the day page and a black chip does not disappear at night.
# The night-mode ink is included because a box created while night mode
# is on stores that color. Blue, red, green, and any other chosen hue stay.
_THEME_INKS = frozenset({
    "", "black", "#000", "#000000",
    "white", "#fff", "#ffffff",
    "#f3e7d4",
})


def theme_text_ink(palette_fg, stored):
    """Ink for a text box. Default, black, and white follow the theme."""
    fill = (stored or "").strip().lower()
    if fill in _THEME_INKS:
        return palette_fg
    return stored if stored else palette_fg


def _corner_signs(corner):
    """World-axis signs for a resize handle. East is +x. North is +y (up the screen)."""
    return {
        "nw": (-1.0, 1.0),
        "ne": (1.0, 1.0),
        "sw": (-1.0, -1.0),
        "se": (1.0, -1.0),
    }[corner]


class TextBoxMixin:
    def _text_by_id(self, tid):
        for t in self.texts:
            if t["id"] == tid:
                return t
        return None
    def _text_zoom(self):
        # Same scale to_screen and to_world use. A 0.05 floor disagreed with
        # the camera once the wheel went further out, and resize then stored
        # a different size than the one on screen.
        z = self.zoom
        if not z:
            return 1.0
        return float(z)
    def _place_text(self, sx, sy):
        z = self._text_zoom()
        px = max(8, int(self.text_size))
        font = self._font_for("Helvetica", px)
        screen_w = max(72, font.measure("Text") + 18)
        screen_h = font.metrics("linespace") + 14
        # Click is the top-left. Stored x/y stay the box center.
        cx, cy = self.to_world(sx + screen_w / 2, sy + screen_h / 2)
        self.texts.append({
            "id": self.next_tid, "x": cx, "y": cy, "text": "",
            "size": px / z, "font": "Helvetica", "fill": "#000000",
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
    def _text_ink(self, stored):
        return theme_text_ink(self._palette()["fg"], stored)
    def _text_screen_rect(self, t):
        # Geometry is the world box times zoom. No screen-pixel floor: that
        # floor drew a different box than the one resize wrote back.
        self._text_defaults(t)
        x, y = self.to_screen(t["x"], t["y"])
        z = self._text_zoom()
        sw, sh = float(t["w"]) * z, float(t["h"]) * z
        return x - sw / 2.0, y - sh / 2.0, x + sw / 2.0, y + sh / 2.0
    def _text_hit_rect(self, t):
        # The drawn box follows zoom. A click target does not shrink below
        # the handle, so a far-out box can still be selected.
        x0, y0, x1, y1 = self._text_screen_rect(t)
        span = float((HANDLE_R + 4) * 2)
        if x1 - x0 < span:
            mid = (x0 + x1) / 2.0
            x0, x1 = mid - span / 2.0, mid + span / 2.0
        if y1 - y0 < span:
            mid = (y0 + y1) / 2.0
            y0, y1 = mid - span / 2.0, mid + span / 2.0
        return x0, y0, x1, y1
    def _text_rect_hits(self, t, xa, ya, xb, yb):
        x0, y0, x1, y1 = self._text_screen_rect(t)
        return x1 >= xa and x0 <= xb and y1 >= ya and y0 <= yb
    def _text_corners(self, t):
        x0, y0, x1, y1 = self._text_screen_rect(t)
        return {"nw": (x0, y0), "ne": (x1, y0), "sw": (x0, y1), "se": (x1, y1)}
    def hit_text_handle(self, sx, sy):
        # Handles are a fixed screen radius around the world corners.
        # Zoomed out, the four corners sit on top of each other, so the
        # nearest corner wins instead of whichever was tested first.
        limit = float(HANDLE_R + 4)
        for t in reversed(self.texts):
            if t["id"] not in self.selected_t:
                continue
            best = None
            best_d = limit
            for name, (hx, hy) in self._text_corners(t).items():
                d = dist((sx, sy), (hx, hy))
                if d <= limit and (best is None or d < best_d):
                    best = (t["id"], name)
                    best_d = d
            if best is not None:
                return best
        return None
    def hit_text(self, sx, sy):
        for t in reversed(self.texts):
            x0, y0, x1, y1 = self._text_hit_rect(t)
            if x0 <= sx <= x1 and y0 <= sy <= y1:
                return t["id"]
        return None
    def _text_resize_origin(self, t, corner, sx, sy):
        """Fixed opposite corner, plus how far the pointer sits from the handle.

        The handle is a screen-sized target on a world corner. Grabbing its
        edge must not teleport that corner, which at a small zoom is a huge
        world jump.
        """
        self._text_defaults(t)
        xsign, ysign = _corner_signs(corner)
        cx, cy = float(t["x"]), float(t["y"])
        hw, hh = float(t["w"]) / 2.0, float(t["h"]) / 2.0
        ax = cx - xsign * hw
        ay = cy - ysign * hh
        mx, my = self.to_world(sx, sy)
        grab_dx = mx - (cx + xsign * hw)
        grab_dy = my - (cy + ysign * hh)
        return (ax, ay, xsign, ysign, grab_dx, grab_dy)
    def _resize_text_box(self, t, corner, sx, sy, origin=None):
        # Pointer motion is converted with to_world, so the same screen drag
        # is a larger world change when zoomed out and a smaller one when
        # zoomed in. The opposite corner stays put.
        self._text_defaults(t)
        if origin is None:
            ax, ay, xsign, ysign, _grab_dx, _grab_dy = self._text_resize_origin(t, corner, sx, sy)
            grab_dx = grab_dy = 0.0
        else:
            ax, ay, xsign, ysign, grab_dx, grab_dy = origin
        mx, my = self.to_world(sx, sy)
        dragged_x = mx - grab_dx
        dragged_y = my - grab_dy
        width = (dragged_x - ax) * xsign
        height = (dragged_y - ay) * ysign
        if width < TEXT_MIN_W:
            width = TEXT_MIN_W
            dragged_x = ax + xsign * TEXT_MIN_W
        if height < TEXT_MIN_H:
            height = TEXT_MIN_H
            dragged_y = ay + ysign * TEXT_MIN_H
        t["w"] = width
        t["h"] = height
        t["x"] = (ax + dragged_x) / 2.0
        t["y"] = (ay + dragged_y) / 2.0
        t["lock_w"] = True
        t["min_h"] = height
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
            z = self._text_zoom()
            pad = 6.0 * z
            shown = body if body else "text"
            ink = self._text_ink(t.get("fill")) if body else pal["textbox"]
            self.canvas.create_text(
                x0 + pad, y0 + 4.0 * z, text=shown,
                fill=ink,
                font=font, anchor="nw", justify="left",
                width=max(1.0, (x1 - x0) - pad * 2),
            )
        if selected:
            # HANDLE_R is screen pixels. The box shrinks with zoom; the handles do not.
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
    def _text_pixel_size(self, t):
        # Tk fonts are whole pixels. Past the point where the world size
        # would be a fraction of a pixel, measurements are scaled back so a
        # fit does not store that pixel as a huge world height.
        ideal = float(t.get("size") or 12) * self._text_zoom()
        if ideal <= 0:
            return 1, 1.0
        px = max(1, int(round(ideal)))
        return px, ideal / px
    def _text_font(self, t):
        px, _scale = self._text_pixel_size(t)
        return self._font_for(t.get("font") or "Helvetica", px)
    def _width_locked(self, t):
        if "lock_w" not in t:
            return True
        return bool(t["lock_w"])
    def _min_screen_h(self, t):
        z = self._text_zoom()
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
        limit = max(1, int(wrap))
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
    def _text_ref_font(self, t):
        # Stored size is the pixel size at zoom 1. Measuring with that font
        # keeps line breaks in world units, independent of the current zoom.
        px = max(1, int(round(float(t.get("size") or 12))))
        return self._font_for(t.get("font") or "Helvetica", px)
    def _fit_text_box(self, t):
        """Resize around the current top-left. Locked width stays put and is a minimum height."""
        self._text_defaults(t)
        z = self._text_zoom()
        font = self._text_ref_font(t)
        # Pads and caps are world units. At zoom 1 they are the old screen pixels.
        pad_x, pad_y = 14.0, 12.0
        x0, y0, _, _ = self._text_screen_rect(t)
        parts = (t.get("text") or "").split("\n") or [""]
        longest = max((font.measure(part) for part in parts), default=0)
        words = [word for part in parts for word in part.split(" ") if word]
        longest_word = max((font.measure(word) for word in words), default=0)
        if self._width_locked(t):
            world_w = max(48.0, float(t["w"]))
        else:
            # Snug to the line until 360 world units, then wrap. A single long word may go wider.
            natural = longest + pad_x
            world_w = float(min(max(natural, 72.0), 360.0))
            if longest_word + pad_x > world_w:
                world_w = float(min(longest_word + pad_x, 640.0))
        wrap = max(20.0, world_w - pad_x)
        lines = self._wrap_lines(t.get("text") or "", font, wrap)
        line_h = font.metrics("linespace") or int(font.cget("size"))
        world_h = float(max(line_h + pad_y, len(lines) * line_h + pad_y))
        world_h = max(world_h, self._min_screen_h(t) / z)
        screen_w = world_w * z
        screen_h = world_h * z
        t["w"] = world_w
        t["h"] = world_h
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
        fill = self._text_ink(t.get("fill"))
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
                z = self._text_zoom()
                font = self._text_font(t)
                _px, measure_scale = self._text_pixel_size(t)
                line_h = (font.metrics("linespace") or int(font.cget("size"))) * measure_scale
                x0, y0, _, _ = self._text_screen_rect(t)
                pad = 12.0 * z
                screen_h = max(float(measured) * measure_scale + pad, line_h + pad, self._min_screen_h(t))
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
        fill = self._text_ink(t.get("fill"))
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
    def _text_style_dialog(self, tid):
        t = next((item for item in self.texts if item["id"] == tid), None)
        if not t:
            return
        self._text_defaults(t)
        win, _fill = acquire(self, "text-style", "Text box", width=360, height=460, rebuild=True)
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
        size.set(max(8, int(round(t.get("size", 12) * self._text_zoom()))))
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
            z = self._text_zoom()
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
