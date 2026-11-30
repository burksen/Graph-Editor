"""Playback controls for a lesson.

Edit this file for: Rewind, Pause/Play, Fast-Forward, Exit, and Exit With Notes.

The playback bar sits at the bottom center. Rewind, play, and fast-forward
stay inside the open slide. Rewind returns to 1× and the first moment of
that slide. The arrows at the bottom right move between slides.
Exit restores the hidden drawing. Exit With Notes keeps the lesson beside it.
"""

from __future__ import annotations

import tkinter as tk

from ..widgets import Tooltip, flat_button
from .player import lesson_player


MAX_SPEED = 16.0
REWIND = "◀◀"
PLAY = "▶"
PAUSE = "■"
FORWARD = "▶▶"
BACK = "←"
NEXT = "→"


def lesson_transport(editor):
    """The one transport bar for this editor window."""
    transport = getattr(editor, "_lesson_transport", None)
    if transport is None:
        transport = LessonTransport(editor)
        editor._lesson_transport = transport
    return transport


class LessonTransport:
    """Bottom-center controls. Hidden until a lesson starts."""

    def __init__(self, editor):
        self.editor = editor
        self._shown = False
        self._exits_on = False
        self._back_on = True
        self._next_on = True
        self._build()
        player = lesson_player(editor)
        player.add_listener(self._on_player)
        previous = editor._paint_lesson

        def paint():
            if previous is not None:
                previous()
            self.paint()

        editor._paint_lesson = paint

    def _build(self):
        editor = self.editor
        frame = tk.Frame(editor.canvas, bd=1, relief="solid")
        self.frame = frame
        self.caption = tk.Label(frame, text="This part", font=("Helvetica", 9, "bold"))
        self.caption.pack(side="top", padx=8, pady=(4, 0))
        row = tk.Frame(frame)
        row.pack(side="top", padx=8, pady=(2, 2))
        self.row = row
        self.rewind = flat_button(row, text=REWIND, width=4, command=self._rewind)
        self.rewind.pack(side="left", padx=3)
        self.toggle = flat_button(row, text=PLAY, width=4, command=self._toggle)
        self.toggle.pack(side="left", padx=3)
        self.forward = flat_button(row, text=FORWARD, width=4, command=self._forward)
        self.forward.pack(side="left", padx=3)
        self.speed_readout = tk.Label(frame, text="1×", font=("Helvetica", 9))
        self.speed_readout.pack(side="top", pady=(0, 2))
        exit_row = tk.Frame(frame)
        self.exit_row = exit_row
        self.exit_btn = flat_button(exit_row, text="Exit", command=self._exit)
        self.exit_btn.pack(side="left", padx=3)
        self.notes_btn = flat_button(exit_row, text="Exit With Notes", command=self._exit_notes)
        self.notes_btn.pack(side="left", padx=3)
        Tooltip(self.rewind, "Rewind this part to its start, at 1×")
        Tooltip(self.toggle, "Play or pause this part")
        Tooltip(self.forward, "Play this part faster. The next part starts at 1×")
        slides = tk.Frame(editor.canvas, bd=1, relief="solid")
        self.slide_frame = slides
        self.slide_caption = tk.Label(slides, text="Parts", font=("Helvetica", 9, "bold"))
        self.slide_caption.pack(side="top", padx=8, pady=(4, 0))
        head = tk.Frame(slides)
        head.pack(side="top", padx=6, pady=(6, 0))
        self.slide_head = head
        self.back = flat_button(head, text=BACK, width=3, command=self._back)
        self.back.pack(side="left", padx=2)
        self.slide_count = tk.Label(head, text="", font=("Helvetica", 11, "bold"), width=7)
        self.slide_count.pack(side="left", padx=4)
        self.next = flat_button(head, text=NEXT, width=3, command=self._next)
        self.next.pack(side="left", padx=2)
        self.slide_title = tk.Label(
            slides, text="", font=("Helvetica", 9), wraplength=210, justify="center",
        )
        self.slide_title.pack(side="top", padx=8, pady=(2, 6))
        Tooltip(self.back, "Previous part")
        Tooltip(self.next, "Next part. The arrow into the proof pans down to it.")
        Tooltip(self.exit_btn, "Discard the lesson and restore your graph")
        Tooltip(self.notes_btn, "Keep the lesson beside your graph")
        editor.bind("<space>", self._on_space)
        editor.bind("<Left>", self._on_left)
        editor.bind("<Right>", self._on_right)
        self.paint()

    def _lesson_keys(self):
        """Arrow keys and space drive the lesson, unless a text box is being edited."""
        if not self._shown:
            return False
        widget = self.editor.focus_get()
        if widget is None:
            return True
        try:
            kind = widget.winfo_class()
            if kind == "Entry":
                return False
            # The lesson's own reading box is disabled. A box the user is typing in is not.
            if kind == "Text" and str(widget.cget("state")) != "disabled":
                return False
        except tk.TclError:
            return True
        return True

    def _on_space(self, _event=None):
        if not self._lesson_keys():
            return
        self._toggle()
        return "break"

    def _on_left(self, _event=None):
        if not self._lesson_keys():
            return
        self._back()
        return "break"

    def _on_right(self, _event=None):
        if not self._lesson_keys():
            return
        self._next()
        return "break"

    def paint(self):
        try:
            if not self.frame.winfo_exists():
                return
        except tk.TclError:
            return
        pal = self.editor._palette()
        self.frame.configure(bg=pal["panel"])
        self.caption.configure(bg=pal["panel"], fg=pal["fg"])
        self.row.configure(bg=pal["panel"])
        self.exit_row.configure(bg=pal["panel"])
        self.speed_readout.configure(bg=pal["panel"], fg=pal["fg"])
        for button in (self.rewind, self.toggle, self.forward, self.exit_btn, self.notes_btn):
            button.configure(bg=pal["button"], fg=pal["fg"])
        try:
            if not self.slide_frame.winfo_exists():
                return
        except tk.TclError:
            return
        self.slide_frame.configure(bg=pal["panel"])
        self.slide_caption.configure(bg=pal["panel"], fg=pal["fg"])
        self.slide_head.configure(bg=pal["panel"])
        self.slide_count.configure(bg=pal["panel"], fg=pal["fg"])
        self.slide_title.configure(bg=pal["panel"], fg=pal["fg"])
        self.back.configure(bg=pal["button"], fg=pal["fg"] if self._back_on else "#9a9186")
        self.next.configure(bg=pal["button"], fg=pal["fg"] if self._next_on else "#9a9186")

    def _on_player(self, player, event):
        if event == "exit":
            self._hide()
            return
        if event not in ("play", "pause", "rewind", "step", "complete", "stop", "slide"):
            return
        self._show()
        self._sync(player)

    def _show(self):
        if self._shown:
            return
        self.frame.place(relx=0.5, rely=1.0, y=-10, anchor="s")
        self.slide_frame.place(relx=1.0, rely=1.0, x=-14, y=-12, anchor="se")
        self._shown = True

    def _hide(self):
        self._set_exits(False)
        if not self._shown:
            return
        self.frame.place_forget()
        self.slide_frame.place_forget()
        self._shown = False

    def _sync(self, player):
        self.toggle.configure(text=PAUSE if player.state == "playing" else PLAY)
        self.speed_readout.configure(text=f"{player.speed:g}×")
        self._set_exits(player.state == "complete" or player._seen_end)
        count = player.slide_count()
        position = player.slide_position()
        if count and position >= 0:
            self.slide_count.configure(text=f"{position + 1} / {count}")
        else:
            self.slide_count.configure(text="")
        self.slide_title.configure(text=player.slide_title())
        self._back_on = position > 0 or player.phase == "panning"
        self._next_on = player.phase == "panning" or (count > 0 and position < count - 1)
        self.paint()

    def _set_exits(self, show):
        if show and not self._exits_on:
            self.exit_row.pack(side="top", pady=(2, 6))
            self._exits_on = True
        elif not show and self._exits_on:
            self.exit_row.pack_forget()
            self._exits_on = False

    def _rewind(self):
        """Return to 1×, then the first moment of this slide."""
        player = lesson_player(self.editor)
        if player.item is None:
            return
        player.rewind_to_start()

    def _toggle(self):
        player = lesson_player(self.editor)
        if player.state == "playing":
            player.pause()
        elif player.state == "paused":
            player.resume()
        elif player.state in ("settled", "complete"):
            player.replay_slide()

    def _back(self):
        lesson_player(self.editor).previous_slide()

    def _next(self):
        lesson_player(self.editor).next_slide()

    def _forward(self):
        player = lesson_player(self.editor)
        if player.item is None:
            return
        player.set_speed(min(MAX_SPEED, player.speed * 2.0))
        self._sync(player)

    def _exit(self):
        lesson_player(self.editor).exit_lesson()

    def _exit_notes(self):
        lesson_player(self.editor).exit_with_notes()
