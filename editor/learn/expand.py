"""Chapter list and section popups.

Edit this file for: the window the List button opens, and the window a
section opens. Each lists its items, shows a proof on demand, and has a
Play button beside each name.

Play starts the lesson player. Playback buttons live on the Learn Mode
canvas. The Notes pane is the PDF viewer in pdfview.py. List shows every
item and every notes file of the chapter. A section shows that section's
items and that section's pages.
"""

from __future__ import annotations

import tkinter as tk

from ..widgets import Tooltip, flat_button
from .model import Chapter, LearnableItem
from .pdfview import PdfViewer, notes_for_chapter
from .player import lesson_player
from .sections import Section


def play_lesson(editor, item: LearnableItem):
    """Play this item on the Learn Mode board."""
    from .transport import lesson_transport
    lesson_transport(editor)
    lesson_player(editor).play(item)


def open_expand_chapter(editor, chapter: Chapter, section: Section | None = None):
    """Open this chapter or section popup, or bring the open one forward."""
    windows = getattr(editor, "_expand_windows", None)
    if windows is None:
        windows = {}
        editor._expand_windows = windows
    if getattr(editor, "_paint_expand_popups", None) is None:
        editor._paint_expand_popups = lambda editor=editor: paint_expand_popups(editor)
    key = _popup_key(chapter, section)
    existing = windows.get(key)
    if existing is not None:
        try:
            if existing.winfo_exists():
                existing.deiconify()
                existing.lift()
                existing.focus_force()
                return existing
        except tk.TclError:
            pass
    popup = ExpandChapter(editor, chapter, section)
    windows[key] = popup
    return popup


def _popup_key(chapter: Chapter, section: Section | None):
    if section is None:
        return ("chapter", chapter.number)
    return ("section", section.section_id)


def paint_expand_popups(editor):
    for popup in list(getattr(editor, "_expand_windows", {}).values()):
        try:
            if popup.winfo_exists():
                popup.apply_palette()
        except tk.TclError:
            pass


class ExpandChapter(tk.Toplevel):
    """Non-modal, resizable list of one chapter or one section. Remembers its size."""

    def __init__(self, editor, chapter: Chapter, section: Section | None = None):
        super().__init__(editor)
        self.editor = editor
        self.chapter = chapter
        self.section = section
        self.items = section.items if section is not None else chapter.items
        self._own_theme = True
        self._proof_open: dict[str, bool] = {}
        self._proof_buttons: dict[str, tk.Label] = {}
        self._proof_labels: dict[str, tk.Label] = {}
        self._item_blocks: dict[str, tk.Frame] = {}
        self._selected_id: str | None = None
        self._frames: list[tk.Widget] = []
        self._labels: list[tk.Label] = []
        self._buttons: list[tk.Label] = []
        self._wrapping: list[tk.Label] = []
        if section is None:
            self.title(f"Chapter {chapter.number} — {chapter.title}")
            self._heading = f"Chapter {chapter.number}"
            self._subtitle = chapter.title
        else:
            self.title(f"Section {section.section_id} — {section.title}")
            self._heading = f"Section {section.section_id}"
            self._subtitle = section.title
        self.minsize(900, 440)
        self.resizable(True, True)
        self.configure(bg="white")
        self._build()
        self.bind("<Configure>", self._remember_size)
        self.protocol("WM_DELETE_WINDOW", self.close)
        width, height = _saved_size(editor)
        x, y = _place_near(editor, width, height)
        self.geometry(f"{width}x{height}+{x}+{y}")
        self.apply_palette()
        self.lift()

    def close(self):
        windows = getattr(self.editor, "_expand_windows", None)
        if windows is not None:
            key = _popup_key(self.chapter, self.section)
            if windows.get(key) is self:
                windows.pop(key, None)
        self.destroy()

    def apply_palette(self):
        pal = self.editor._palette()
        bg, fg, face = pal["bg"], pal["fg"], pal["button"]
        self.configure(bg=bg)
        self._canvas.configure(bg=bg, highlightbackground=pal["line"])
        for frame in self._frames:
            frame.configure(bg=bg)
        for label in self._labels:
            label.configure(bg=bg, fg=fg)
        for button in self._buttons:
            button.configure(bg=face, fg=fg)
        for item_id, button in self._proof_buttons.items():
            button.configure(relief="sunken" if self._proof_open.get(item_id) else "raised")
        pdf = getattr(self, "_pdf", None)
        if pdf is not None:
            pdf.apply_palette(pal)
        self._paint_selection()

    def _build(self):
        header = tk.Label(
            self, text=self._heading, bg="white", fg="black",
            font=("Helvetica", 16, "bold"), anchor="w",
        )
        header.pack(fill="x", padx=16, pady=(14, 0))
        subtitle = tk.Label(
            self, text=self._subtitle, bg="white", fg="black",
            font=("Helvetica", 13), anchor="w",
        )
        subtitle.pack(fill="x", padx=16, pady=(0, 8))
        self._labels.extend((header, subtitle))

        body = tk.Frame(self, bg="white")
        body.pack(fill="both", expand=True, padx=12, pady=(0, 12))
        self._frames.append(body)
        self._pdf = PdfViewer(body, on_open=self.show_item)
        self._pdf.pack(side="right", fill="y", padx=(8, 0))
        if self.section is None:
            self._pdf.set_files(notes_for_chapter(self.chapter.number))
        else:
            self._pdf.set_slices(self.section.notes)
        wrap = tk.Frame(body, bg="white")
        wrap.pack(side="left", fill="both", expand=True)
        self._frames.append(wrap)
        scroll = tk.Scrollbar(wrap, orient="vertical")
        canvas = tk.Canvas(wrap, bg="white", highlightthickness=1, highlightbackground="#cccccc", yscrollcommand=scroll.set)
        scroll.config(command=canvas.yview)
        scroll.pack(side="right", fill="y")
        canvas.pack(side="left", fill="both", expand=True)
        self._canvas = canvas
        inner = tk.Frame(canvas, bg="white")
        self._inner = inner
        self._frames.append(inner)
        window_id = canvas.create_window((0, 0), window=inner, anchor="nw")

        def fit_inner(_event=None):
            box = canvas.bbox("all")
            if box is not None:
                canvas.configure(scrollregion=box)

        def fit_width(event):
            if event.widget is not canvas:
                return
            canvas.itemconfigure(window_id, width=event.width)
            self._reflow(event.width)

        inner.bind("<Configure>", fit_inner)
        canvas.bind("<Configure>", fit_width)

        if not self.items:
            empty = tk.Label(
                inner, text="This section has no items." if self.section is not None else "This chapter has no items.",
                bg="white", fg="black", anchor="w", justify="left",
            )
            empty.pack(anchor="w", padx=10, pady=10)
            self._labels.append(empty)
        for item in self.items:
            self._add_item(inner, item)
        _bind_wheel_tree(canvas, inner)

    def _add_item(self, parent, item: LearnableItem):
        block = tk.Frame(parent, bg="white")
        block.pack(fill="x", padx=8, pady=6)
        self._frames.append(block)
        self._item_blocks[item.id] = block
        head = tk.Frame(block, bg="white")
        head.pack(fill="x")
        self._frames.append(head)
        bullet = tk.Label(head, text="•", bg="white", fg="black", font=("Helvetica", 14))
        bullet.pack(side="left", anchor="n")
        name = tk.Label(
            head, text=item.name, bg="white", fg="black", anchor="w", justify="left",
            font=("Helvetica", 13, "bold"),
        )
        name.pack(side="left", fill="x", expand=True, anchor="n", padx=(4, 6))
        eye = flat_button(
            head, text="▶ Play", font=("Helvetica", 11, "bold"), padx=6, pady=1,
            command=lambda item=item: play_lesson(self.editor, item),
        )
        eye.pack(side="right", anchor="n")
        Tooltip(eye, "Play this lesson on the board")
        kind = tk.Label(
            block, text=item.type.capitalize(), bg="white", fg="black",
            anchor="w", font=("Helvetica", 10),
        )
        kind.pack(fill="x", padx=(18, 8))
        statement = tk.Label(
            block, text=item.statement_text, bg="white", fg="black",
            anchor="w", justify="left", font=("Helvetica", 12), wraplength=360,
        )
        statement.pack(fill="x", padx=(18, 8), pady=(2, 4))
        proof_button = flat_button(
            block, text="Show proof", font=("Helvetica", 11), padx=8, pady=2,
            command=lambda item=item: self._toggle_proof(item),
        )
        proof_button.pack(anchor="w", padx=(18, 8), pady=(0, 2))
        proof_text = item.proof_text or "No proof is stored for this item."
        proof = tk.Label(
            block, text=proof_text, bg="white", fg="black",
            anchor="w", justify="left", font=("Helvetica", 11), wraplength=360,
        )
        self._labels.extend((bullet, name, kind, statement, proof))
        self._wrapping.extend((name, statement, proof))
        self._buttons.extend((eye, proof_button))
        self._proof_open[item.id] = False
        self._proof_buttons[item.id] = proof_button
        self._proof_labels[item.id] = proof

    def show_item(self, item_id: str) -> bool:
        """Scroll to this bullet and open it. Returns whether the chapter has it."""
        block = self._item_blocks.get(item_id)
        if block is None:
            return False
        item = next(item for item in self.items if item.id == item_id)
        if not self._proof_open.get(item_id):
            self._toggle_proof(item)
        self._selected_id = item_id
        self._paint_selection()
        self._scroll_to(block)
        return True

    def _paint_selection(self):
        pal = self.editor._palette()
        for item_id, block in self._item_blocks.items():
            face = pal["active"] if item_id == self._selected_id else pal["bg"]
            _paint_block(block, self._buttons, face, pal["fg"])

    def _scroll_to(self, block):
        self._canvas.update_idletasks()
        self._inner.update_idletasks()
        box = self._canvas.bbox("all")
        if box is None:
            return
        total = max(1, box[3] - box[1])
        view = self._canvas.winfo_height() or 1
        if total <= view:
            self._canvas.yview_moveto(0)
            return
        fraction = max(0.0, min(1.0, (block.winfo_y() - 8) / total))
        self._canvas.yview_moveto(fraction)

    def _toggle_proof(self, item: LearnableItem):
        open_now = not self._proof_open.get(item.id, False)
        self._proof_open[item.id] = open_now
        label = self._proof_labels[item.id]
        button = self._proof_buttons[item.id]
        if open_now:
            label.pack(fill="x", padx=(18, 8), pady=(0, 4))
            button.configure(text="Hide proof", relief="sunken")
        else:
            label.pack_forget()
            button.configure(text="Show proof", relief="raised")

    def _reflow(self, canvas_width: int):
        wrap = max(160, canvas_width - 48)
        for label in self._wrapping:
            label.configure(wraplength=wrap)

    def _remember_size(self, event):
        if event.widget is not self:
            return
        if event.width < 900 or event.height < 440:
            return
        _session_root(self.editor)._expand_size = (event.width, event.height)


def _paint_block(block, buttons, face, fg):
    block.configure(bg=face)
    for widget in _descendants(block):
        kind = widget.winfo_class()
        if kind == "Frame":
            widget.configure(bg=face)
        elif kind == "Label" and widget not in buttons:
            widget.configure(bg=face, fg=fg)


def _descendants(widget):
    found = []
    for child in widget.winfo_children():
        found.append(child)
        found.extend(_descendants(child))
    return found


def _session_root(editor):
    root = editor
    while getattr(root, "_learn_mode", False):
        root = root.master
    return root


def _saved_size(editor) -> tuple[int, int]:
    saved = getattr(_session_root(editor), "_expand_size", None)
    if saved is None:
        return (1040, 680)
    width, height = saved
    return (max(900, int(width)), max(440, int(height)))


def _place_near(editor, width: int, height: int) -> tuple[int, int]:
    try:
        x = editor.winfo_rootx() + 220
        y = editor.winfo_rooty() + 36
        screen_w = editor.winfo_screenwidth()
        screen_h = editor.winfo_screenheight()
    except tk.TclError:
        return (80, 80)
    if x + width > screen_w:
        x = max(0, screen_w - width - 16)
    if y + height > screen_h:
        y = max(0, screen_h - height - 40)
    return (x, y)


def _bind_wheel_tree(canvas, widget):
    _bind_wheel(canvas, widget)
    for child in widget.winfo_children():
        _bind_wheel_tree(canvas, child)


def _bind_wheel(canvas, widget):
    def wheel(event):
        delta = getattr(event, "delta", 0) or 0
        if delta:
            steps = int(-delta / 120) or (-1 if delta > 0 else 1)
        elif getattr(event, "num", None) == 4:
            steps = -1
        elif getattr(event, "num", None) == 5:
            steps = 1
        else:
            return
        canvas.yview_scroll(steps, "units")
        return "break"

    widget.bind("<MouseWheel>", wheel)
    widget.bind("<Button-4>", wheel)
    widget.bind("<Button-5>", wheel)
