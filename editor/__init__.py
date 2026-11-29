"""Graph editor, split by the kind of change you are making.

Run the program with:  python3 graph_editor_25.py

- app.py        window, tools, mouse, undo, vertices and edges
- textboxes.py  notes on the board
- library.py    import, generate, and lay out graphs
- analysis.py   measure a graph and keep the result history
- matrix.py     adjacency matrix and the 3D view
- stage.py      drawings, physics, night mode, snapped windows
- widgets.py    shared buttons, dialogs, and constants
- learn/        Learn Mode window and the chapter data it loads
- quiz/         Quiz Mode window and the question bank it plays
"""

from .app import GraphEditor

__all__ = ["GraphEditor"]
