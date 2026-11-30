"""Which lesson items belong to which section, and which notes that section shows.

Edit this file for: the sections listed under a chapter in Learn Mode.

Lesson JSON has no section field, and the step text is left as it is. The
groups follow the section inventories under quiz_mode (those files are only
a source for the spans below; Learn Mode does not read or write them) and
the lecture PDFs in add_lesson/Chapters.

An item span is inclusive and uses chapter order. One inventory line names
the first and last stored id. Chapter 3's second PDF is Lectures 15 and 16
(West §3.2 and §3.3). Lecture 16 starts on page 9, so section 3.2 is pages
1–8 and section 3.3 is page 9 through the end. The chapter List view still
shows each file once, in section order.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from .model import Chapter, LearnableItem
from .pdfview import notes_for_chapter


@dataclass(frozen=True)
class Section:
    """One section of a chapter, with the items and note pages that belong to it."""

    section_id: str
    title: str
    items: tuple[LearnableItem, ...]
    notes: tuple[tuple[str, int, int | None], ...]

    @property
    def number(self) -> str:
        """The section's own number, as in the quiz list ('1' from '1.1')."""
        return self.section_id.partition(".")[2] or self.section_id


@dataclass(frozen=True)
class Placement:
    """How one chapter's items landed in its sections."""

    sections: tuple[Section, ...]
    unplaced: tuple[LearnableItem, ...]
    missing_ids: tuple[str, ...]


# section id, title, pdf file name, first page, last page (None = through the end),
# first item id, last item id. Pages are 1-based and inclusive.
_LAYOUT: dict[int, tuple[tuple[str, str, str, int, int | None, str, str], ...]] = {
    1: (
        ("1.1", "Paths, cycles, and trails", "1.1.pdf", 1, None, "def_2_1", "thm_8_5"),
        ("1.2", "Vertex degrees and counting", "1.2.pdf", 1, None, "prop_1_3_3", "def_1_3_7"),
    ),
    2: (
        ("2.1", "Trees and distance", "2-1-trees_and_distance.pdf", 1, None, "def_1_1", "cor_10_6"),
        ("2.2", "Spanning trees", "2-2-spanning_trees-2.pdf", 1, None, "def_2_2_1", "thm_2_2_rosa"),
        ("2.3", "Optimization and trees", "2-3-optimizations_on_trees.pdf", 1, None, "def_2_3_mst", "thm_2_3_postman"),
    ),
    3: (
        ("3.1", "Matchings and covers", "3-1-matchings-and-covers.pdf", 1, None, "def_3_1_match", "cor_3_1_alpha"),
        ("3.2", "Algorithms and applications", "3-23-algorithm-factor(1).pdf", 1, 8, "def_3_2_aug", "thm_3_2_gale"),
        ("3.3", "Matchings in general graphs", "3-23-algorithm-factor(1).pdf", 9, None, "def_3_3_factor", "thm_3_3_twofactor"),
    ),
    4: (
        ("4.1", "Cuts and connectivity", "4.1_cuts_and_connectivity.pdf", 1, None, "def_4_1_kappa", "lem_4_1_cut"),
        ("4.2", "k-connected graphs", "4.2_k-connected-graphs.pdf", 1, None, "thm_4_2_whitney", "thm_4_2_fan"),
        ("4.3", "Network flow", "4.3_network-flow.pdf", 1, None, "def_4_3_network", "thm_4_3_baseball"),
    ),
    5: (
        ("5.1", "Coloring and upper bounds", "5.1_coloring-and-upper-bound.pdf", 1, None, "def_5_1_coloring", "thm_5_1_brooks"),
        ("5.2", "Structure of k-chromatic graphs", "5.2_structure-k-chromatic-graphs.pdf", 1, None, "def_5_2_mycielski", "thm_5_2_k4"),
        ("5.3", "Enumerative coloring", "5.3_enumerative-coloring.pdf", 1, None, "def_5_3_count", "thm_5_3_chordal_perfect"),
    ),
    6: (
        ("6.1", "Planar graphs", "6.1-planar-graphs-1.pdf", 1, None, "def_6_1_drawing", "prop_6_1_polyhedra"),
    ),
    7: (
        ("7.1", "Edge coloring", "7.1-edge-coloring.pdf", 1, None, "def_7_1_line", "thm_7_1_shannon"),
        ("7.2", "Hamiltonian cycles", "7.2-hamiltonian-cycles.pdf", 1, None, "def_7_2_hamilton", "prop_7_2_extension"),
    ),
}


def placement_for(chapter: Chapter) -> Placement:
    """Group this chapter's items. Unplaced items are not given a section."""
    rows = _LAYOUT.get(chapter.number, ())
    by_id = {item.id: item for item in chapter.items}
    order = [item.id for item in chapter.items]
    taken: set[str] = set()
    missing: list[str] = []
    sections: list[Section] = []
    for section_id, title, filename, first, last, start_id, end_id in rows:
        ids = _span_ids(order, start_id, end_id, missing)
        items = []
        for item_id in ids:
            if item_id in taken:
                continue
            taken.add(item_id)
            items.append(by_id[item_id])
        sections.append(Section(
            section_id,
            title,
            tuple(items),
            ((_pdf_path(chapter.number, filename), first, last),),
        ))
    unplaced = tuple(item for item in chapter.items if item.id not in taken)
    return Placement(tuple(sections), unplaced, tuple(missing))


def sections_for(chapter: Chapter) -> tuple[Section, ...]:
    return placement_for(chapter).sections


def _span_ids(order: list[str], start_id: str, end_id: str, missing: list[str]) -> tuple[str, ...]:
    try:
        start = order.index(start_id)
    except ValueError:
        missing.append(start_id)
        return ()
    try:
        end = order.index(end_id)
    except ValueError:
        missing.append(end_id)
        return ()
    if end < start:
        missing.append(end_id)
        return ()
    return tuple(order[start:end + 1])


def _pdf_path(number: int, filename: str) -> str:
    """The notes file for this chapter, or a path under the chapter folder if it is absent."""
    want = filename.casefold()
    for path in notes_for_chapter(number):
        if Path(path).name.casefold() == want:
            return path
    root = Path(__file__).resolve().parents[2] / "add_lesson" / "Chapters"
    return str(root / f"chapter_{number}" / filename)
