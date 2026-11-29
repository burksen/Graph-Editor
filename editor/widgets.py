"""Buttons, small dialogs, and the board constants.

Import this from the other editor files. Feature code does not live here.
"""

from __future__ import annotations

import math
import tkinter as tk
from tkinter import simpledialog


# VERTEX_R, HANDLE_R, HIT_EDGE, and PAN_SLOP are screen pixels.
# GRID is one square of the cartesian plane, in world units.
# An edge weight of 1 is one of those squares long.
SCALE = 40.0
VERTEX_R = 14
HANDLE_R = 7
HIT_EDGE = 8
GRID = 50.0
PAN_SLOP = 4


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
    def __init__(self, widget, text, delay_ms=800):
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
        self.tip = tw = tk.Toplevel(self.widget)
        tw.wm_overrideredirect(True)
        night = getattr(self.widget.winfo_toplevel(), "night", False)
        bg, fg = ("#2c2823", "#f3e7d4") if night else ("#ffffe0", "black")
        tw.configure(bg=bg)
        tk.Label(
            tw, text=self.text, justify="left", background=bg, foreground=fg,
            fg=fg, relief="solid", borderwidth=1, font=("Helvetica", 11),
            wraplength=260, padx=6, pady=4,
        ).pack()
        tw.update_idletasks()
        width = tw.winfo_reqwidth()
        height = tw.winfo_reqheight()
        try:
            screen_w = self.widget.winfo_screenwidth()
            screen_h = self.widget.winfo_screenheight()
            x = self.widget.winfo_rootx() + 12
            y = self.widget.winfo_rooty() + self.widget.winfo_height() + 4
        except tk.TclError:
            x, y, screen_w, screen_h = 8, 8, 1200, 800
        if x + width > screen_w - 8:
            x = max(8, screen_w - width - 8)
        if y + height > screen_h - 8:
            y = self.widget.winfo_rooty() - height - 4
        if y < 8:
            y = 8
        tw.wm_geometry(f"+{int(x)}+{int(y)}")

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

