#!/usr/bin/env python3
"""Hold E and drag on the board to draw an edge.

Run with a display, for example:
    xvfb-run -a python3 tests/check_drag_edge.py

The checks drive the canvas with key and mouse events. A drag with E held
from one vertex to another adds one undirected edge with no weight. Releasing
within half a vertex diameter snaps to the nearest vertex. Releasing farther
away adds nothing. A drag without E still moves vertices. Undo removes the edge.
"""

from __future__ import annotations

import sys
import time
import traceback
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import tkinter as tk

from editor.app import GraphEditor
from editor.widgets import VERTEX_R


CALLBACK_ERRORS = []


def _hook(exc, val, tb):
    CALLBACK_ERRORS.append("".join(traceback.format_exception(exc, val, tb)))


def callbacks():
    if CALLBACK_ERRORS:
        raise AssertionError("Tk callback errors:\n" + "\n".join(CALLBACK_ERRORS[:3]))


def pixel(editor, vid):
    vertex = editor.v_by_id(vid)
    x, y = editor.to_screen(vertex["x"], vertex["y"])
    return int(round(x)), int(round(y))


def place(editor, sx, sy, label):
    wx, wy = editor.to_world(sx, sy)
    vid = editor.next_vid
    editor.vertices.append({
        "id": vid, "x": float(wx), "y": float(wy),
        "label": label, "kind": "integer",
    })
    editor.next_vid += 1
    got = pixel(editor, vid)
    if got != (sx, sy):
        raise AssertionError(f"{label} landed at {got}, wanted {(sx, sy)}")
    return vid


def point(editor, vid):
    vertex = editor.v_by_id(vid)
    return (vertex["x"], vertex["y"])


def blank(editor, zoom=1.0):
    editor.vertices = []
    editor.edges = []
    editor.next_vid = 1
    editor.next_eid = 1
    editor.zoom = zoom
    editor.drag = None
    editor.pending = None
    editor.tool = "mouse"
    editor._clear_selection()
    editor._vindex = None
    editor._eindex = None
    editor._lod = None
    editor._disarm_edge_key()
    editor.commit()
    editor.redraw()
    editor.update()
    callbacks()


def hold_e(editor, key="e"):
    editor.canvas.focus_set()
    editor.update()
    editor.event_generate(f"<KeyPress-{key}>", when="now")
    editor.update()
    if not editor._e_held:
        raise AssertionError(f"{key} did not arm the edge drag")
    callbacks()


def release_e(editor, key="e"):
    editor.event_generate(f"<KeyRelease-{key}>", when="now")
    editor.update()
    deadline = time.monotonic() + 0.4
    while time.monotonic() < deadline:
        editor.update()
        if not editor._e_held and editor._e_release_job is None:
            callbacks()
            return
        time.sleep(0.02)
    raise AssertionError("E stayed down after release")


def down(editor, x, y, state=0):
    editor.canvas.event_generate("<Button-1>", x=int(x), y=int(y), state=state, when="now")
    editor.update()
    callbacks()


def move(editor, x, y):
    editor.canvas.event_generate("<B1-Motion>", x=int(x), y=int(y), when="now")
    editor.update()
    callbacks()


def up(editor, x, y, state=0):
    editor.canvas.event_generate("<ButtonRelease-1>", x=int(x), y=int(y), state=state, when="now")
    editor.update()
    callbacks()


def drag(editor, x0, y0, x1, y1, state=0):
    down(editor, x0, y0, state)
    move(editor, (x0 + x1) // 2, (y0 + y1) // 2)
    move(editor, x1, y1)
    up(editor, x1, y1, state)


def preview(editor):
    items = editor.canvas.find_withtag("drag-edge")
    if len(items) != 1:
        raise AssertionError(f"expected one live edge, found {len(items)}")
    coords = editor.canvas.coords(items[0])
    if len(coords) != 4:
        raise AssertionError(f"live edge coords {coords}")
    return coords


def expect_limit(editor, zoom):
    scale = min(1.0, max(zoom, 0.05))
    limit = editor._edge_snap_limit()
    if abs(limit - VERTEX_R * scale) > 1e-6:
        raise AssertionError(f"snap limit {limit} at zoom {zoom}, wanted {VERTEX_R * scale}")
    return limit


def check_typing(editor):
    entry = tk.Entry(editor)
    entry.place(x=8, y=8, width=90)
    try:
        entry.focus_set()
        editor.update()
        entry.event_generate("<KeyPress-e>", when="now")
        editor.update()
        if entry.get() != "e":
            raise AssertionError(f"entry did not receive e, got {entry.get()!r}")
        if editor._e_held:
            raise AssertionError("typing e armed an edge drag")
        entry.event_generate("<KeyPress-E>", when="now")
        editor.update()
        if entry.get() != "eE":
            raise AssertionError(f"entry did not receive E, got {entry.get()!r}")
        if editor._e_held:
            raise AssertionError("typing E armed an edge drag")
    finally:
        entry.destroy()
        editor.update()

    text = tk.Text(editor, height=1, width=8)
    text.place(x=8, y=36)
    try:
        text.focus_set()
        editor.update()
        text.event_generate("<KeyPress-e>", when="now")
        editor.update()
        written = text.get("1.0", "end-1c")
        if written != "e":
            raise AssertionError(f"text box did not receive e, got {written!r}")
        if editor._e_held:
            raise AssertionError("typing in a text box armed an edge drag")
    finally:
        text.destroy()
        editor.update()
    callbacks()
    print("OK typing ignores E")


def check_repeat(editor):
    editor.canvas.focus_set()
    editor.update()
    editor._on_edge_key_press()
    editor._on_edge_key_release()
    editor._on_edge_key_press()
    if not editor._e_held or editor._e_release_job is not None:
        raise AssertionError("a key repeat cleared the hold")
    editor._on_edge_key_release()
    release_deadline = time.monotonic() + 0.4
    while time.monotonic() < release_deadline and editor._e_held:
        editor.update()
        time.sleep(0.02)
    if editor._e_held:
        raise AssertionError("releasing E did not clear the hold")
    callbacks()
    print("OK key repeat keeps the hold")


def check_create_and_undo(editor):
    blank(editor)
    source = place(editor, 180, 220, "A")
    target = place(editor, 420, 260, "B")
    editor.selected_v = {source}
    editor.commit()
    start = point(editor, source)
    end = point(editor, target)
    sx, sy = pixel(editor, source)
    tx, ty = pixel(editor, target)
    hold_e(editor)
    down(editor, sx, sy)
    if editor.status.cget("text") != "Drag to a vertex to add an edge":
        raise AssertionError(f"status during drag: {editor.status.cget('text')!r}")
    move(editor, tx - 40, ty)
    x1, y1, x2, y2 = preview(editor)
    if abs(x2 - (tx - 40)) > 2 or abs(y2 - ty) > 2:
        raise AssertionError(f"live edge did not follow the pointer: {(x2, y2)}")
    if abs(x1 - sx) > 2 or abs(y1 - sy) > 2:
        raise AssertionError(f"live edge left the source: {(x1, y1)}")
    move(editor, tx, ty + 36)
    _x1, _y1, x2, y2 = preview(editor)
    if abs(x2 - tx) > 2 or abs(y2 - (ty + 36)) > 2:
        raise AssertionError(f"live edge did not turn with the pointer: {(x2, y2)}")
    # Let go of E before the mouse. The edge still completes.
    release_e(editor)
    if editor._e_held:
        raise AssertionError("E was still down at mouse release")
    up(editor, tx, ty)
    if editor.canvas.find_withtag("drag-edge"):
        raise AssertionError("preview stayed after release")
    if len(editor.edges) != 1:
        raise AssertionError(f"expected one edge, found {len(editor.edges)}")
    edge = editor.edges[0]
    if edge["u"] != source or edge["v"] != target:
        raise AssertionError(f"edge joined {edge['u']} to {edge['v']}")
    if edge["directed"] or edge["user_weight"] is not None:
        raise AssertionError(f"edge was not a plain undirected edge: {edge}")
    if point(editor, source) != start or point(editor, target) != end:
        raise AssertionError("the drag moved a vertex")
    if editor.status.cget("text") != "Tool: Mouse":
        raise AssertionError(f"status after drag: {editor.status.cget('text')!r}")
    editor._clear_selection()
    degrees = editor._degree_map()
    if degrees[source] != 1 or degrees[target] != 1:
        raise AssertionError(f"degree map missed the edge: {degrees}")
    saved = editor.snapshot()
    if not any(item["u"] == source and item["v"] == target and item["user_weight"] is None for item in saved["edges"]):
        raise AssertionError("snapshot dropped the edge")
    editor.undo()
    editor.update()
    if editor.edges:
        raise AssertionError("undo left the edge")
    if point(editor, source) != start or point(editor, target) != end:
        raise AssertionError("undo moved a vertex")
    editor.redo()
    editor.update()
    if len(editor.edges) != 1 or editor.edges[0]["u"] != source or editor.edges[0]["v"] != target:
        raise AssertionError("redo did not restore the edge")
    if editor.edges[0]["user_weight"] is not None or editor.edges[0]["directed"]:
        raise AssertionError("redo changed the edge")
    callbacks()
    print("OK hold-E drag creates an edge, undo removes it, redo puts it back")


def check_snap_distance(editor, zoom, offset, should_snap):
    blank(editor, zoom)
    limit = expect_limit(editor, zoom)
    source = place(editor, 160, 200, "A")
    target = place(editor, 160 + 240, 200, "B")
    editor.commit()
    sx, sy = pixel(editor, source)
    tx, ty = pixel(editor, target)
    if abs(tx - sx) < limit * 3:
        raise AssertionError("vertices are too close for this snap check")
    hold_e(editor)
    drag(editor, sx, sy, tx + offset, ty)
    release_e(editor)
    if should_snap:
        if len(editor.edges) != 1 or editor.edges[0]["v"] != target or editor.edges[0]["u"] != source:
            raise AssertionError(f"zoom {zoom} offset {offset} did not snap: {editor.edges}")
    elif editor.edges:
        raise AssertionError(f"zoom {zoom} offset {offset} kept an edge: {editor.edges}")
    if editor.canvas.find_withtag("drag-edge"):
        raise AssertionError("preview was left on the board")
    callbacks()


def check_near_and_far(editor):
    limit = VERTEX_R
    check_snap_distance(editor, 1.0, int(limit * 0.5), True)
    check_snap_distance(editor, 1.0, int(limit) + 8, False)
    # Zooming in does not grow the vertex, so 10px is still inside the 14px radius.
    check_snap_distance(editor, 2.0, 10, True)
    check_snap_distance(editor, 2.0, 18, False)
    # Zooming out shrinks the vertex. 10px is outside the 7px radius.
    check_snap_distance(editor, 0.5, 4, True)
    check_snap_distance(editor, 0.5, 12, False)
    print("OK release inside the radius snaps, release outside cancels, at three zooms")


def check_nearest(editor):
    blank(editor)
    limit = expect_limit(editor, 1.0)
    gap = int(round(limit * 1.25))
    if not limit < gap < 2 * limit:
        raise AssertionError(f"gap {gap} does not overlap a radius of {limit}")
    left = place(editor, 200, 300, "A")
    right = place(editor, 200 + gap, 300, "B")
    editor.commit()
    ax, ay = pixel(editor, left)
    bx, by = pixel(editor, right)
    offset = max(3, int(limit * 0.3))
    rx, ry = bx - offset, by
    dist_left = abs(rx - ax)
    dist_right = abs(rx - bx)
    if not (dist_right < dist_left <= limit):
        raise AssertionError(f"release is not nearer the second vertex: {dist_left}, {dist_right}, limit {limit}")
    hold_e(editor)
    drag(editor, ax, ay, rx, ry)
    release_e(editor)
    if len(editor.edges) != 1:
        raise AssertionError(f"nearest snap made {len(editor.edges)} edges")
    edge = editor.edges[0]
    if edge["u"] != left or edge["v"] != right:
        raise AssertionError(f"snapped to {edge['u']} -> {edge['v']}, wanted {left} -> {right}")
    callbacks()
    print("OK two close vertices snap to the nearer one")


def check_move_without_e(editor):
    blank(editor)
    left = place(editor, 200, 240, "A")
    right = place(editor, 340, 240, "B")
    editor.commit()
    ax, ay = pixel(editor, left)
    bx, by = pixel(editor, right)
    down(editor, ax, ay)
    up(editor, ax, ay)
    down(editor, bx, by, state=1)
    up(editor, bx, by, state=1)
    if editor.selected_v != {left, right}:
        raise AssertionError(f"shift-click selection was {editor.selected_v}")
    start_left = point(editor, left)
    start_right = point(editor, right)
    drag(editor, ax, ay, ax + 48, ay + 16)
    if editor.edges:
        raise AssertionError("a drag without E added an edge")
    dx = 48 / editor.zoom
    dy = -16 / editor.zoom
    moved_left = point(editor, left)
    moved_right = point(editor, right)
    if abs(moved_left[0] - start_left[0] - dx) > 1e-6 or abs(moved_left[1] - start_left[1] - dy) > 1e-6:
        raise AssertionError(f"vertex did not follow the drag: {start_left} -> {moved_left}")
    if abs(moved_right[0] - start_right[0] - dx) > 1e-6 or abs(moved_right[1] - start_right[1] - dy) > 1e-6:
        raise AssertionError("the other selected vertex stayed put")
    # Typing E must not stick and turn the next drag into an edge.
    entry = tk.Entry(editor)
    entry.place(x=8, y=8, width=40)
    try:
        entry.focus_set()
        editor.update()
        entry.event_generate("<KeyPress-e>", when="now")
        editor.update()
    finally:
        entry.destroy()
        editor.update()
    before = point(editor, left)
    lx, ly = pixel(editor, left)
    drag(editor, lx, ly, lx + 20, ly)
    if editor.edges:
        raise AssertionError("typing e made the next drag draw an edge")
    if point(editor, left) == before:
        raise AssertionError("the vertex did not move after typing e")
    callbacks()
    print("OK a drag without E moves the selection")


def check_loop_and_parallel(editor):
    blank(editor)
    source = place(editor, 260, 280, "A")
    target = place(editor, 460, 280, "B")
    editor.commit()
    sx, sy = pixel(editor, source)
    tx, ty = pixel(editor, target)
    hold_e(editor)
    drag(editor, sx, sy, sx, sy)
    release_e(editor)
    if len(editor.edges) != 1 or editor.edges[0]["u"] != source or editor.edges[0]["v"] != source:
        raise AssertionError(f"release on the source did not make a loop: {editor.edges}")
    if editor.edges[0]["user_weight"] is not None or editor.edges[0]["directed"]:
        raise AssertionError("the loop was weighted or directed")
    if editor._degree_map()[source] != 2:
        raise AssertionError("a loop did not count as degree 2")
    hold_e(editor)
    drag(editor, sx, sy, tx, ty)
    release_e(editor)
    hold_e(editor)
    drag(editor, sx, sy, tx, ty)
    release_e(editor)
    joins = [(edge["u"], edge["v"]) for edge in editor.edges if edge["u"] != edge["v"]]
    if joins != [(source, target), (source, target)]:
        raise AssertionError(f"parallel edges were not both kept: {joins}")
    if any(edge["user_weight"] is not None or edge["directed"] for edge in editor.edges):
        raise AssertionError("a dragged edge picked up a weight or a direction")
    callbacks()
    print("OK a loop and a second edge follow the add-edge tool")


def check_cancel_has_no_undo(editor):
    blank(editor)
    source = place(editor, 220, 220, "A")
    editor.commit()
    depth = len(editor.undo_stack)
    sx, sy = pixel(editor, source)
    limit = editor._edge_snap_limit()
    hold_e(editor)
    down(editor, sx, sy)
    move(editor, sx + 30, sy)
    if not editor.canvas.find_withtag("drag-edge"):
        raise AssertionError("no preview while dragging")
    up(editor, sx + int(limit) + 20, sy)
    release_e(editor)
    if editor.edges:
        raise AssertionError("a far release created an edge")
    if editor.canvas.find_withtag("drag-edge"):
        raise AssertionError("the preview was not removed")
    if len(editor.undo_stack) != depth:
        raise AssertionError("canceling the preview recorded an undo step")
    callbacks()
    print("OK a far release removes the preview and skips undo")


def check_tooltip(editor):
    tip = next(text for key, _title, text in editor.TOOLS if key == "mouse")
    if "Hold E and drag from a vertex to draw an edge." not in tip:
        raise AssertionError("the mouse shortcut text does not mention E")
    print("OK shortcut is on the mouse tool tip")


def main():
    editor = GraphEditor()
    editor.report_callback_exception = _hook
    editor.geometry("1100x760")
    try:
        editor.update()
        width = editor.canvas.winfo_width()
        height = editor.canvas.winfo_height()
        if width < 500 or height < 400:
            raise AssertionError(f"canvas is {width}x{height}")
        check_tooltip(editor)
        check_typing(editor)
        check_repeat(editor)
        check_create_and_undo(editor)
        check_near_and_far(editor)
        check_nearest(editor)
        check_move_without_e(editor)
        check_loop_and_parallel(editor)
        check_cancel_has_no_undo(editor)
        callbacks()
    finally:
        try:
            editor.destroy()
        except Exception:
            pass
    print("OK drag edge")


if __name__ == "__main__":
    try:
        main()
    except Exception:
        traceback.print_exc()
        sys.exit(1)
