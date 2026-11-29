"""Learn Mode window and the chapter list.

Edit this file for: the second editor window and the Chapters toolbar.
The List button and the section popups live in expand.py. Playback
controls live in transport.py. The notes pane lives in pdfview.py.

The window is a full editor. The board and the Tools column are the same
ones the main window uses. Chapters is a narrow column on the left.
Clicking a chapter opens its sections underneath. Clicking a section
opens that section. List opens the whole chapter.
"""

from __future__ import annotations

import tkinter as tk

from ..widgets import Tooltip, flat_button
from .loader import load_chapters_from_dir
from .model import Chapter
from .sections import placement_for
from .transport import lesson_transport


_LEARN_EDITOR = None


def open_learn_window(master):
    """Open Learn Mode, or bring the existing one forward."""
    root = master
    while getattr(root, "_learn_mode", False):
        root = root.master
    existing = getattr(root, "_learn_window", None)
    if existing is not None:
        try:
            if existing.winfo_exists():
                existing.deiconify()
                existing.lift()
                existing.focus_force()
                return existing
        except tk.TclError:
            pass
    window = learn_editor_class()(root)
    root._learn_window = window
    return window


def learn_editor_class():
    """Editor class whose window is a Toplevel, built from GraphEditor's methods."""
    global _LEARN_EDITOR
    if _LEARN_EDITOR is None:
        _LEARN_EDITOR = _build_learn_editor_class()
    return _LEARN_EDITOR


def build_chapter_toolbar(editor):
    """Narrow scrolling chapter list. Packs itself on the left of `editor`."""
    bar = tk.Frame(editor, width=196, bg="#ececec")
    bar.pack(side="left", fill="y")
    bar.pack_propagate(False)
    editor.chapter_bar = bar
    tk.Label(
        bar, text="Chapters", bg="#ececec", fg="black",
        font=("Helvetica", 11, "bold"),
    ).pack(side="top", pady=(8, 4))
    editor.chapter_status = tk.Label(
        bar, text="", bg="#ececec", fg="black", justify="left", anchor="w",
        wraplength=176, font=("Helvetica", 8),
    )
    editor.chapter_status.pack(side="bottom", fill="x", padx=8, pady=(4, 8))
    wrap = tk.Frame(bar, bg="#ececec")
    wrap.pack(side="top", fill="both", expand=True)
    scroll = tk.Scrollbar(wrap, orient="vertical")
    canvas = tk.Canvas(
        wrap, bg="#ececec", highlightthickness=0, yscrollcommand=scroll.set, width=160,
    )
    scroll.config(command=canvas.yview)
    scroll.pack(side="right", fill="y")
    canvas.pack(side="left", fill="both", expand=True)
    inner = tk.Frame(canvas, bg="#ececec")
    window_id = canvas.create_window((0, 0), window=inner, anchor="nw")

    def _fit_inner(_event=None):
        box = canvas.bbox("all")
        if box is not None:
            canvas.configure(scrollregion=box)

    def _fit_width(event):
        canvas.itemconfigure(window_id, width=event.width)

    inner.bind("<Configure>", _fit_inner)
    canvas.bind("<Configure>", _fit_width)
    editor._chapter_canvas = canvas
    editor._chapter_list = inner
    editor._chapter_rows = []
    editor._chapter_selected = None
    editor._chapter_open = None
    editor.chapters = []
    editor._paint_chapters = lambda: paint_chapter_buttons(editor)
    _bind_chapter_wheel(canvas, canvas)
    _bind_chapter_wheel(canvas, inner)
    chapters, errors = load_chapters_from_dir()
    show_chapters(editor, chapters, errors)


def show_chapters(editor, chapters, errors=None):
    """Replace the buttons in the chapter list."""
    errors = list(errors or [])
    editor.chapters = list(chapters)
    editor._chapter_errors = list(errors)
    editor._chapter_open = None
    editor._chapter_selected = None
    _fill_chapter_rows(editor, errors)
    editor._chapter_canvas.yview_moveto(0)
    if errors and chapters:
        editor.chapter_status.config(
            text=f"{_count(len(chapters), 'chapter')}. {_count(len(errors), 'file')} skipped."
        )
    elif errors:
        editor.chapter_status.config(text="No chapters loaded.")
    elif chapters:
        editor.chapter_status.config(text=_count(len(chapters), "chapter"))
    else:
        editor.chapter_status.config(text="")


def _fill_chapter_rows(editor, errors=None):
    """Draw the chapter buttons and, under the open chapter, its sections."""
    errors = list(errors or [])
    inner = editor._chapter_list
    for child in inner.winfo_children():
        child.destroy()
    editor._chapter_rows = []
    chapters = list(getattr(editor, "chapters", ()))
    if not chapters and not errors:
        label = tk.Label(
            inner, text="No chapters found.", bg="#ececec", fg="black",
            wraplength=150, justify="left", anchor="w",
        )
        label.pack(anchor="w", padx=6, pady=6)
        _bind_chapter_wheel(editor._chapter_canvas, label)
    for message in errors:
        label = tk.Label(
            inner, text=message, bg="#ececec", fg="#7a1f1f",
            wraplength=150, justify="left", anchor="w", font=("Helvetica", 8),
        )
        label.pack(anchor="w", padx=6, pady=4)
        _bind_chapter_wheel(editor._chapter_canvas, label)
    for chapter in chapters:
        _add_chapter_row(editor, chapter)
    editor._chapter_list.update_idletasks()
    box = editor._chapter_canvas.bbox("all")
    if box is not None:
        editor._chapter_canvas.configure(scrollregion=box)
    if getattr(editor, "night", False):
        editor._paint_theme(editor.chapter_bar)
    paint_chapter_buttons(editor)


def paint_chapter_buttons(editor):
    """The open chapter stays sunken. Called again after Night Mode recolors."""
    if not getattr(editor, "_chapter_rows", None):
        return
    open_number = getattr(editor, "_chapter_open", None)
    idle = getattr(editor, "_idle", "#ffffff")
    active = getattr(editor, "_active", "#b5b5b5")
    fg = editor._palette()["fg"]
    for row in editor._chapter_rows:
        on = row["chapter"].number == open_number
        row["button"].configure(
            bg=active if on else idle, fg=fg,
            relief="sunken" if on else "raised", bd=3 if on else 2,
        )
        row["plus"].configure(bg=idle, fg=fg, relief="raised", bd=2)
        for button in row["sections"]:
            button.configure(bg=idle, fg=fg, relief="raised", bd=2)


def _add_chapter_row(editor, chapter: Chapter):
    inner = editor._chapter_list
    block = tk.Frame(inner, bg="#ececec")
    block.pack(fill="x", padx=4, pady=3)
    row = tk.Frame(block, bg="#ececec")
    row.pack(fill="x")
    button = flat_button(
        row, text=_chapter_label(chapter), anchor="w", justify="left",
        wraplength=124, font=("Helvetica", 10), padx=4, pady=4,
        command=lambda chapter=chapter: _toggle_chapter(editor, chapter),
    )
    button.pack(side="left", fill="x", expand=True, anchor="n")
    plus = flat_button(
        row, text="List", font=("Helvetica", 10, "bold"), padx=4, pady=2,
        command=lambda chapter=chapter: _expand_chapter(editor, chapter),
    )
    plus.pack(side="right", anchor="n", padx=(4, 0))
    Tooltip(plus, "Open the list, proofs, and notes")
    section_buttons = []
    placement = placement_for(chapter)
    if getattr(editor, "_chapter_open", None) == chapter.number:
        for section in placement.sections:
            section_button = flat_button(
                block,
                text=f"Section {section.section_id}\n{section.title}",
                anchor="w", justify="left", wraplength=148,
                font=("Helvetica", 10), padx=6, pady=3,
                command=lambda chapter=chapter, section=section: _open_section(editor, chapter, section),
            )
            section_button.pack(fill="x", padx=(14, 0), pady=1)
            Tooltip(section_button, f"Section {section.section_id}: {section.title}")
            section_buttons.append(section_button)
            _bind_chapter_wheel(editor._chapter_canvas, section_button)
        if placement.unplaced:
            names = ", ".join(item.name for item in placement.unplaced)
            note = tk.Label(
                block, text=f"Not in a section: {names}", bg="#ececec", fg="#7a1f1f",
                wraplength=150, justify="left", anchor="w", font=("Helvetica", 8),
            )
            note.pack(fill="x", padx=(14, 0), pady=(2, 2))
            _bind_chapter_wheel(editor._chapter_canvas, note)
    editor._chapter_rows.append({
        "chapter": chapter,
        "button": button,
        "plus": plus,
        "row": row,
        "block": block,
        "sections": section_buttons,
        "placement": placement,
    })
    _bind_chapter_wheel(editor._chapter_canvas, block)
    _bind_chapter_wheel(editor._chapter_canvas, row)
    for child in row.winfo_children():
        _bind_chapter_wheel(editor._chapter_canvas, child)


def _toggle_chapter(editor, chapter: Chapter):
    """Open this chapter's sections, or close them when they are already open."""
    if getattr(editor, "_chapter_open", None) == chapter.number:
        editor._chapter_open = None
        editor._chapter_selected = None
        editor.chapter_status.config(text=_count(len(editor.chapters), "chapter"))
    else:
        editor._chapter_open = chapter.number
        editor._chapter_selected = chapter
        editor.chapter_status.config(
            text=f"{_count(len(chapter.items), 'item')} · {chapter.title}"
        )
    canvas = editor._chapter_canvas
    try:
        saved = canvas.yview()[0]
    except tk.TclError:
        saved = 0.0

    def refill(editor=editor, saved=saved):
        _fill_chapter_rows(editor, getattr(editor, "_chapter_errors", None))
        try:
            editor._chapter_canvas.yview_moveto(saved)
        except tk.TclError:
            pass

    # The click handler is still on the button this rebuild destroys.
    editor.after_idle(refill)


def _expand_chapter(editor, chapter: Chapter):
    from .expand import open_expand_chapter
    return open_expand_chapter(editor, chapter)


def _open_section(editor, chapter: Chapter, section):
    from .expand import open_expand_chapter
    return open_expand_chapter(editor, chapter, section)


def _chapter_label(chapter: Chapter) -> str:
    return f"Chapter {chapter.number}\n{chapter.title}\n{_count(len(chapter.items), 'item')}"


def _count(amount: int, noun: str) -> str:
    return f"{amount} {noun}" if amount == 1 else f"{amount} {noun}s"


def _bind_chapter_wheel(canvas, widget):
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


def _close_learn_window(self):
    root = self.master
    while getattr(root, "_learn_mode", False):
        root = root.master
    if getattr(root, "_learn_window", None) is self:
        root._learn_window = None
    self.destroy()


def _learn_init(self, master):
    tk.Toplevel.__init__(self, master)
    self._is_root_editor = False
    self._learn_mode = True
    self._own_theme = True
    self._boot_editor("Learn Mode")
    self.minsize(1000, 480)
    try:
        x = master.winfo_rootx() + 48
        y = master.winfo_rooty() + 48
    except tk.TclError:
        x, y = 48, 48
    self.geometry(f"1280x760+{x}+{y}")
    self.protocol("WM_DELETE_WINDOW", self._close_learn_window)
    lesson_transport(self)
    self.lift()
    self.focus_force()


def _build_learn_editor_class():
    from ..app import GraphEditor

    namespace = {
        key: value
        for key, value in GraphEditor.__dict__.items()
        if not (key.startswith("__") and key.endswith("__"))
    }
    namespace["__init__"] = _learn_init
    namespace["_close_learn_window"] = _close_learn_window
    namespace["__module__"] = __name__
    bases = tuple(tk.Toplevel if base is tk.Tk else base for base in GraphEditor.__bases__)
    return type("LearnEditor", bases, namespace)
