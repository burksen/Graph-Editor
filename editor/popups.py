"""One window per tool, placed beside the editor.

Edit this file for: bringing an existing tool window forward, and parking a
new one next to the main window instead of letting the desktop scatter them.
"""

from __future__ import annotations

import tkinter as tk


def _registry(master) -> dict:
    found = getattr(master, "_tool_windows", None)
    if found is None:
        found = {}
        master._tool_windows = found
    return found


def place_near(master, win, width: int, height: int) -> None:
    """Park `win` on the canvas side of the editor, on screen."""
    try:
        master.update_idletasks()
        screen_w = master.winfo_screenwidth()
        screen_h = master.winfo_screenheight()
        master_w = master.winfo_width() or 1180
        x = master.winfo_rootx() + max(16, master_w - int(width) - 248)
        y = master.winfo_rooty() + 56
    except tk.TclError:
        x, y, screen_w, screen_h = 40, 40, 1440, 900
    x = max(0, min(int(x), max(0, screen_w - int(width) - 8)))
    y = max(0, min(int(y), max(0, screen_h - int(height) - 48)))
    win.geometry(f"{int(width)}x{int(height)}+{x}+{y}")


def acquire(master, key: str, title: str, *, width: int | None = None, height: int | None = None, rebuild: bool = False):
    """Return ``(window, fill)``.

    ``fill`` is true when the caller should build the contents. An existing
    window is deiconified and raised. With ``rebuild`` false the caller
    leaves that window alone. With ``rebuild`` true its children are removed
    and ``fill`` is true again, so a result can be shown in the same window.
    """
    registry = _registry(master)
    existing = registry.get(key)
    if existing is not None:
        try:
            alive = existing.winfo_exists()
        except tk.TclError:
            alive = False
        if alive:
            if rebuild:
                for child in list(existing.winfo_children()):
                    child.destroy()
                existing._night_done = False
            existing.title(title)
            try:
                existing.deiconify()
                existing.lift()
                existing.focus_force()
            except tk.TclError:
                pass
            if rebuild and getattr(master, "night", False):
                master.after_idle(lambda win=existing: _repaint(master, win))
            return existing, rebuild
        registry.pop(key, None)
    win = tk.Toplevel(master)
    win.title(title)
    win.configure(bg="white")
    registry[key] = win

    def forget(event, win=win, key=key):
        # Destroy is also delivered for child widgets. Only the window itself
        # leaves the registry.
        if event.widget is not win:
            return
        if registry.get(key) is win:
            registry.pop(key, None)

    win.bind("<Destroy>", forget, add="+")
    if width and height:
        place_near(master, win, width, height)
    return win, True


def _repaint(master, win) -> None:
    try:
        if win.winfo_exists():
            master._paint_theme(win)
            win._night_done = True
    except tk.TclError:
        pass
