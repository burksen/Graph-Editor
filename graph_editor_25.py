#!/usr/bin/env python3
"""Graph sketch editor.

Run:  python3 graph_editor_25.py

The program is split by feature so a change usually stays in one file.
See editor/__init__.py for which file owns which part.
"""

import sys


def main():
    try:
        from editor.app import GraphEditor
    except ModuleNotFoundError as err:
        missing = getattr(err, "name", "") or ""
        if missing == "tkinter" or missing.startswith("_tkinter"):
            sys.exit(
                "The graph editor needs Tk.\n"
                "The Python installer from python.org includes it on macOS.\n"
                "Homebrew Python needs: brew install python-tk\n"
                "Then, from this folder: python3 graph_editor_25.py"
            )
        raise
    GraphEditor().mainloop()


if __name__ == "__main__":
    main()
