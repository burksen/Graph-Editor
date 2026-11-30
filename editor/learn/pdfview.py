"""Notes pane for a chapter list or a section popup.

Edit this file for: the embedded PDF viewer and the click-to-jump API.

Pages are drawn with PyMuPDF. One page is on screen at a time. Back and
Next change the page, the label between them is the page number, and the
zoom buttons scale that page. The page scrolls when it is larger than the
pane. A chapter list passes every notes file; their pages are one sequence,
in the order given. A section passes the pages that belong to that section.

If PyMuPDF is not installed the pane says how to install it and does not
raise. A missing file is reported the same way.

Clicking a spot in the PDF does not open a bullet yet. The region methods
below stay so a later chapter can register places. A click opens an item
only when code calls on_open(item_id). The popup scrolls to that bullet.

Coordinates are PDF points. The origin is the bottom-left of the page.
One point is 1/72 inch. Page numbers start at 1.

Register a clickable place with add_region or set_regions:

    PdfRegion(
        item_id="def_2_1",
        bookmark="Walk, Trail, and Path",
        page=1,
        box=(72, 680, 540, 720),
    )

box is (x0, y0, x1, y1). A region needs a box, a bookmark, or both.
When boxes overlap, the region registered later wins.
When bookmark names repeat, the first one wins.

Methods a future renderer must keep:
- load(path) remembers one PDF. None clears it. A missing file is reported
  and does not raise.
- set_files(paths) shows those files as one page sequence, each file whole.
- set_slices(slices) shows (path, first_page, last_page) ranges. last_page
  None runs through the end of that file. Pages are 1-based and inclusive.
- clear() forgets the files and the regions.
- add_region(region) / set_regions(regions) / clear_regions() / regions()
- hit_test(page, x, y) returns the item id under that point, or None.
  It does not open the item.
- activate_point(page, x, y) hit-tests and opens the item.
- activate_bookmark(name) opens the item registered under that name.
- open_item(item_id) calls on_open. on_open returns True when the list
  has that item.

notes_for_chapter(number) is the PDF files for that chapter, in name
order. The folder is add_lesson/Chapters/Chapter_<number> or
add_lesson/Chapters/chapter_<number>. The lookup ignores case, so a
case-sensitive disk still finds the notes.
"""

from __future__ import annotations

import base64
import tkinter as tk
from dataclasses import dataclass
from pathlib import Path

from ..widgets import Tooltip, flat_button
from .model import Chapter


PAGE_PX = 390
INSTALL_MESSAGE = (
    "PyMuPDF is not installed, so these notes cannot be drawn. "
    "Install it with: python3 -m pip install PyMuPDF"
)
_ZOOMS = (0.75, 1.0, 1.25, 1.5, 2.0, 2.5)


def _pymupdf():
    """The PyMuPDF module, or None when it is not installed."""
    try:
        import pymupdf as fitz
    except ImportError:
        try:
            import fitz
        except ImportError:
            return None
    return fitz


@dataclass(frozen=True)
class PdfRegion:
    """One clickable place in a chapter PDF."""

    item_id: str
    page: int | None = None
    box: tuple[float, float, float, float] | None = None
    bookmark: str | None = None

    def __post_init__(self):
        if not isinstance(self.item_id, str) or not self.item_id:
            raise ValueError("item_id is required")
        if self.bookmark is not None and (not isinstance(self.bookmark, str) or not self.bookmark):
            raise ValueError("bookmark name is empty")
        if self.box is None and not self.bookmark:
            raise ValueError("a region needs a box or a bookmark")
        if self.box is not None:
            if not isinstance(self.page, int) or isinstance(self.page, bool) or self.page < 1:
                raise ValueError("a box needs a page number starting at 1")
            if len(self.box) != 4:
                raise ValueError("box is (x0, y0, x1, y1)")
            x0, y0, x1, y1 = (float(value) for value in self.box)
            object.__setattr__(self, "box", (min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1)))


def stub_regions(chapter: Chapter) -> tuple[PdfRegion, ...]:
    """One bookmark and one page box per item, until a chapter file supplies real regions."""
    regions = []
    for index, item in enumerate(chapter.items):
        top = 720 - index * 72
        regions.append(PdfRegion(
            item_id=item.id,
            bookmark=item.name,
            page=1,
            box=(72, top - 48, 540, top),
        ))
    return tuple(regions)


def _child_dir(parent: Path, name: str) -> Path | None:
    """A directory under parent whose name matches, ignoring case."""
    if not parent.is_dir():
        return None
    want = name.casefold()
    matches = [child for child in parent.iterdir() if child.is_dir() and child.name.casefold() == want]
    if not matches:
        return None
    matches.sort(key=lambda child: (child.name != name, child.name.casefold()))
    return matches[0]


def notes_for_chapter(number: int) -> tuple[str, ...]:
    """PDF files for this chapter, in name order.

    The notes live under add_lesson, in a Chapters folder. Chapter 1 is
    Chapter_1 and the later chapters are chapter_2 and so on. Matching
    ignores case.
    """
    root = Path(__file__).resolve().parents[2] / "add_lesson"
    chapters = _child_dir(root, "chapters")
    if chapters is None:
        return ()
    folder = _child_dir(chapters, f"chapter_{number}")
    if folder is None:
        return ()
    files = [path for path in folder.iterdir() if path.is_file() and path.suffix.casefold() == ".pdf"]
    files.sort(key=lambda path: path.name.casefold())
    return tuple(str(path) for path in files)


def render_pdf_page(path: str, page: int = 1, width: int = PAGE_PX) -> bytes | None:
    """Draw one 1-based page to PNG bytes. None when that page cannot be drawn."""
    pages = _render_range(path, page, page, width)
    if not pages:
        return None
    return pages[0]


def render_pdf_pages(path: str, width: int = PAGE_PX) -> list[bytes] | None:
    """Draw every page to PNG bytes. None means the file could not be drawn."""
    return _render_range(path, 1, None, width)


def _render_range(path: str, first: int, last: int | None, width: int) -> list[bytes] | None:
    fitz = _pymupdf()
    if fitz is None or not Path(path).is_file():
        return None
    try:
        doc = fitz.open(path)
    except Exception:
        return None
    try:
        count = int(doc.page_count)
        if count < 1:
            return None
        start = max(1, int(first))
        end = count if last is None else min(count, int(last))
        if start > end:
            return None
        pages = []
        for number in range(start, end + 1):
            png = _pixmap_png(doc[number - 1], width)
            if not png:
                return None
            pages.append(png)
        return pages
    except Exception:
        return None
    finally:
        doc.close()


def _pixmap_png(page, width: int) -> bytes | None:
    fitz = _pymupdf()
    if fitz is None:
        return None
    try:
        box_w = float(page.rect.width) or 1.0
        scale = max(1, int(width)) / box_w
        pix = page.get_pixmap(matrix=fitz.Matrix(scale, scale), alpha=False)
        data = pix.tobytes("png")
    except Exception:
        return None
    if not data.startswith(b"\x89PNG"):
        return None
    return data


class PdfViewer(tk.Frame):
    """One page of the notes, with page controls, zoom, and scrollbars."""

    def __init__(self, parent, on_open=None):
        super().__init__(parent, width=440, height=400, bd=0)
        self.pack_propagate(False)
        self.on_open = on_open
        self.path: str | None = None
        self._file_status = "No notes PDF is attached yet."
        self._open_error: str | None = None
        self._regions: list[PdfRegion] = []
        self._bookmarks: dict[str, str] = {}
        self._files: list[str] = []
        self._slices: list[tuple[str, int, int | None]] = []
        self._sequence: list[tuple[str, int]] = []
        self._index = 0
        self._zoom_i = 1
        self._view_width = 0
        self._cache: dict[tuple[str, int, int], bytes] = {}
        self._docs: dict[str, object] = {}
        self._photo: tk.PhotoImage | None = None
        self._pal = {
            "panel": "#ececec", "fg": "black", "button": "white",
            "line": "#cccccc", "paper": "white", "bg": "white",
        }
        self._build()

    def load(self, path: str | None):
        """Show one PDF. None clears the pane. A missing file is reported."""
        if path is None:
            self.path = None
            self._file_status = "No notes PDF is attached yet."
            self.set_files(())
            return
        self.path = str(path)
        file_path = Path(self.path)
        if file_path.is_file():
            self._file_status = file_path.name
            self.set_files((self.path,))
            return
        self._file_status = "The notes PDF was not found."
        self._close_docs()
        self._files = []
        self._slices = []
        self._sequence = []
        self._index = 0
        self._open_error = "The notes PDF was not found."
        self._show_page()

    def set_files(self, paths):
        """Show these PDFs as one page sequence, each file from start to end."""
        self.set_slices((str(path), 1, None) for path in paths)

    def set_slices(self, slices):
        """Show these page ranges as one sequence.

        Each entry is (path, first_page, last_page). Pages are 1-based and
        inclusive. last_page None runs through the end of that file.
        """
        self._close_docs()
        self._cache = {}
        self._slices = [(str(path), int(first), None if last is None else int(last)) for path, first, last in slices]
        seen: list[str] = []
        for path, _first, _last in self._slices:
            if path not in seen:
                seen.append(path)
        self._files = seen
        self._index = 0
        self._zoom_i = 1
        self._open_error = None
        if self._files:
            self.path = self._files[0]
            self._file_status = Path(self.path).name
        else:
            self.path = None
            self._file_status = "No notes PDF is attached yet."
        self._rebuild_sequence()
        self._show_page()

    def clear(self):
        """Forget the files and every registered place."""
        self.clear_regions()
        self.load(None)

    def add_region(self, region: PdfRegion):
        self._regions.append(region)
        if region.bookmark and region.bookmark not in self._bookmarks:
            self._bookmarks[region.bookmark] = region.item_id

    def set_regions(self, regions):
        self.clear_regions()
        for region in regions:
            self.add_region(region)

    def clear_regions(self):
        self._regions = []
        self._bookmarks = {}

    def regions(self) -> tuple[PdfRegion, ...]:
        return tuple(self._regions)

    def hit_test(self, page: int, x: float, y: float) -> str | None:
        """Item id under this PDF point, or None. Does not open the item."""
        found = None
        for region in self._regions:
            if region.page != page or region.box is None:
                continue
            x0, y0, x1, y1 = region.box
            if x0 <= x <= x1 and y0 <= y <= y1:
                found = region.item_id
        return found

    def activate_point(self, page: int, x: float, y: float) -> str | None:
        """Open the item under this PDF point."""
        item_id = self.hit_test(page, x, y)
        if item_id is None:
            return None
        self.open_item(item_id)
        return item_id

    def activate_bookmark(self, name: str) -> str | None:
        """Open the item registered under this bookmark name."""
        item_id = self._bookmarks.get(name)
        if item_id is None:
            return None
        self.open_item(item_id)
        return item_id

    def open_item(self, item_id: str) -> bool:
        """Ask the popup to show this item. Returns whether the list has it."""
        opened = bool(self.on_open(item_id)) if self.on_open is not None else False
        if opened:
            self._set_status("")
        else:
            self._set_status("That place is not in this chapter's list.")
        return opened

    def apply_palette(self, pal):
        self._pal = pal
        self.configure(bg=pal["panel"])
        self.title.configure(bg=pal["panel"], fg=pal["fg"])
        self.nav.configure(bg=pal["panel"])
        self.status.configure(bg=pal["panel"], fg=pal["fg"])
        self.paper.configure(bg=pal["panel"])
        self.view.configure(bg=pal["paper"], highlightbackground=pal["line"])
        self._paint_nav()

    def destroy(self):
        self._close_docs()
        super().destroy()

    def _build(self):
        self.title = tk.Label(self, text="Notes", anchor="w", font=("Helvetica", 13, "bold"))
        self.title.pack(fill="x", padx=10, pady=(10, 2))
        self.nav = tk.Frame(self, bd=0)
        self.nav.pack(fill="x", padx=8, pady=(0, 4))
        self.back = flat_button(
            self.nav, text="Back", font=("Helvetica", 11), padx=8, pady=2,
            command=self._back,
        )
        self.back.pack(side="left")
        Tooltip(self.back, "Previous page")
        self.next_btn = flat_button(
            self.nav, text="Next", font=("Helvetica", 11), padx=8, pady=2,
            command=self._forward,
        )
        self.next_btn.pack(side="left", padx=(4, 0))
        Tooltip(self.next_btn, "Next page")
        self.page_label = tk.Label(self.nav, text="0 / 0", anchor="w", font=("Helvetica", 11))
        self.page_label.pack(side="left", padx=8)
        self.zoom_in = flat_button(
            self.nav, text="+", font=("Helvetica", 11, "bold"), padx=8, pady=2,
            command=lambda: self._zoom_by(1),
        )
        self.zoom_in.pack(side="right")
        Tooltip(self.zoom_in, "Zoom in")
        self.zoom_label = tk.Label(self.nav, text="100%", anchor="center", font=("Helvetica", 11))
        self.zoom_label.pack(side="right", padx=4)
        self.zoom_out = flat_button(
            self.nav, text="\u2212", font=("Helvetica", 11, "bold"), padx=8, pady=2,
            command=lambda: self._zoom_by(-1),
        )
        self.zoom_out.pack(side="right")
        Tooltip(self.zoom_out, "Zoom out")
        self.status = tk.Label(self, text="", anchor="w", justify="left", wraplength=400)
        self.status.pack(fill="x", padx=10, pady=(0, 2))
        self.paper = tk.Frame(self, bd=0)
        self.paper.pack(fill="both", expand=True, padx=10, pady=(0, 10))
        self.view = tk.Canvas(
            self.paper, bd=0, highlightthickness=1,
            yscrollincrement=24, xscrollincrement=24,
        )
        self.vsb = tk.Scrollbar(self.paper, orient="vertical", command=self.view.yview)
        self.hsb = tk.Scrollbar(self.paper, orient="horizontal", command=self.view.xview)
        self.view.configure(yscrollcommand=self.vsb.set, xscrollcommand=self.hsb.set)
        self.view.grid(row=0, column=0, sticky="nsew")
        self.vsb.grid(row=0, column=1, sticky="ns")
        self.hsb.grid(row=1, column=0, sticky="ew")
        self.paper.grid_rowconfigure(0, weight=1)
        self.paper.grid_columnconfigure(0, weight=1)
        self.view.bind("<Configure>", self._on_configure)
        self._bind_wheel(self.view)
        self._show_page()

    def _back(self):
        if self._index <= 0:
            return
        self._index -= 1
        self._show_page()

    def _forward(self):
        if self._index >= len(self._sequence) - 1:
            return
        self._index += 1
        self._show_page()

    def _zoom_by(self, step: int):
        nxt = self._zoom_i + step
        if nxt < 0 or nxt >= len(_ZOOMS):
            return
        self._zoom_i = nxt
        self._show_page()

    def _pixel_width(self) -> int:
        view_w = self.view.winfo_width()
        if view_w < 40:
            view_w = PAGE_PX
        return max(1, int((view_w - 4) * _ZOOMS[self._zoom_i]))

    def _on_configure(self, event):
        if event.widget is not self.view or event.width < 40:
            return
        if event.width == self._view_width and self._photo is not None:
            return
        self._view_width = event.width
        self._show_page(keep_scroll=True)

    def _set_status(self, text: str):
        self.status.configure(text=text)

    def _paint_nav(self):
        pal = self._pal
        dim = pal["line"]
        self.page_label.configure(bg=pal["panel"], fg=pal["fg"])
        self.zoom_label.configure(bg=pal["panel"], fg=pal["fg"])
        self.back.configure(bg=pal["button"], fg=dim if self._index <= 0 else pal["fg"])
        at_end = not self._sequence or self._index >= len(self._sequence) - 1
        self.next_btn.configure(bg=pal["button"], fg=dim if at_end else pal["fg"])
        self.zoom_out.configure(bg=pal["button"], fg=dim if self._zoom_i <= 0 else pal["fg"])
        self.zoom_in.configure(bg=pal["button"], fg=dim if self._zoom_i >= len(_ZOOMS) - 1 else pal["fg"])

    def _page_label(self) -> str:
        if not self._sequence:
            return "0 / 0"
        return f"{self._index + 1} / {len(self._sequence)}"

    def _rebuild_sequence(self):
        self._sequence = []
        self._open_error = None
        if not self._slices:
            return
        if any(not Path(path).is_file() for path, _first, _last in self._slices):
            self._open_error = "The notes PDF was not found."
            return
        if _pymupdf() is None:
            self._open_error = INSTALL_MESSAGE
            return
        try:
            for path, first, last in self._slices:
                doc = self._document(path)
                count = int(doc.page_count)
                start = max(1, first)
                end = count if last is None else min(count, last)
                for number in range(start, end + 1):
                    self._sequence.append((path, number - 1))
        except Exception:
            self._sequence = []
            self._open_error = "The notes PDF could not be drawn."
            return
        if not self._sequence:
            self._open_error = "The notes PDF could not be drawn."

    def _document(self, path: str):
        doc = self._docs.get(path)
        if doc is not None:
            return doc
        fitz = _pymupdf()
        if fitz is None:
            raise RuntimeError(INSTALL_MESSAGE)
        doc = fitz.open(path)
        self._docs[path] = doc
        return doc

    def _close_docs(self):
        for doc in self._docs.values():
            try:
                doc.close()
            except Exception:
                pass
        self._docs = {}
        self._cache = {}

    def _render(self, path: str, page_index: int, width: int) -> bytes | None:
        key = (path, page_index, width)
        cached = self._cache.get(key)
        if cached is not None:
            return cached
        doc = self._document(path)
        if page_index < 0 or page_index >= int(doc.page_count):
            return None
        png = _pixmap_png(doc[page_index], width)
        if png is None:
            return None
        self._cache[key] = png
        if len(self._cache) > 12:
            self._cache.pop(next(iter(self._cache)))
        return png

    def _show_page(self, keep_scroll: bool = False):
        try:
            self._draw_page(keep_scroll)
        except Exception:
            self.view.delete("all")
            self._photo = None
            self.page_label.configure(text=self._page_label())
            self._set_status("The notes PDF could not be drawn.")
            self._paint_nav()

    def _draw_page(self, keep_scroll: bool):
        y0, x0 = (0.0, 0.0)
        if keep_scroll:
            y0 = self.view.yview()[0]
            x0 = self.view.xview()[0]
        self.view.delete("all")
        self._photo = None
        self.zoom_label.configure(text=f"{int(_ZOOMS[self._zoom_i] * 100)}%")
        self.page_label.configure(text=self._page_label())
        if not self._sequence:
            self.path = None
            self.view.configure(scrollregion=(0, 0, 0, 0))
            self._set_status(self._open_error or self._file_status)
            self._paint_nav()
            return
        path, page_index = self._sequence[self._index]
        self.path = path
        png = self._render(path, page_index, self._pixel_width())
        if not png:
            self._set_status(self._open_error or "The notes PDF could not be drawn.")
            self._paint_nav()
            return
        photo = tk.PhotoImage(data=base64.b64encode(png))
        self._photo = photo
        self.view.create_image(0, 0, image=photo, anchor="nw")
        self.view.configure(scrollregion=(0, 0, photo.width(), photo.height()))
        if keep_scroll:
            self.view.yview_moveto(y0)
            self.view.xview_moveto(x0)
        else:
            self.view.yview_moveto(0)
            self.view.xview_moveto(0)
        self._set_status(Path(path).name)
        self._paint_nav()

    def _bind_wheel(self, widget):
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
            shift = bool(getattr(event, "state", 0) & 0x0001)
            if shift:
                widget.xview_scroll(steps, "units")
            else:
                widget.yview_scroll(steps, "units")
            return "break"

        widget.bind("<MouseWheel>", wheel)
        widget.bind("<Button-4>", wheel)
        widget.bind("<Button-5>", wheel)
