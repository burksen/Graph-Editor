"""Quiz Mode player.

The window lives in window.py. The main editor opens it from the Quiz Mode
button, next to Learn Mode:

    from editor.quiz import open_quiz_window
"""

from .bank import load_bank
from .window import open_quiz_window

__all__ = ["load_bank", "open_quiz_window"]
