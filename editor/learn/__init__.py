"""Learn Mode data, plus the loader the chapter list uses.

The window itself lives in window.py. The + button opens expand.py.
The main editor opens Learn Mode from its Learn Mode button. Import the
data from here:

    from editor.learn import load_chapter, load_chapters_from_dir
"""

from .loader import (
    load_chapter,
    load_chapters_from_dir,
    load_sample_chapter,
    sample_chapter_path,
    save_chapter,
)
from .model import (
    CANVAS_OPS,
    COLOR_GROUPS,
    ITEM_TYPES,
    AnimationScript,
    AnimationStep,
    CanvasAction,
    Chapter,
    LearnDataError,
    LearnableItem,
    Span,
    chapter_from_dict,
    shade,
)

__all__ = [
    "CANVAS_OPS",
    "COLOR_GROUPS",
    "ITEM_TYPES",
    "AnimationScript",
    "AnimationStep",
    "CanvasAction",
    "Chapter",
    "LearnDataError",
    "LearnableItem",
    "Span",
    "chapter_from_dict",
    "shade",
    "load_chapter",
    "load_chapters_from_dir",
    "load_sample_chapter",
    "sample_chapter_path",
    "save_chapter",
]
