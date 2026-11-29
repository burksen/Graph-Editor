#!/usr/bin/env python3
"""Text box resize follows zoom.

Run with a display, for example:
    xvfb-run -a python3 tests/check_text_box_zoom.py

The box width and height are world units. A drag of N screen pixels changes
that size by N / zoom, at the zoom in effect while dragging, including after
a pan. Handles stay a fixed screen size and sit on the world corners. The
minimum size is those same world units at every zoom. Undo, redo, and a
snapshot round-trip keep the resized box.
"""

from __future__ import annotations

import json
import sys
import traceback
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import tkinter as tk

from editor.app import GraphEditor
from editor.textboxes import TEXT_MIN_H, TEXT_MIN_W
from editor.widgets import HANDLE_R


CALLBACK_ERRORS = []


def _hook(exc, val, tb):
    CALLBACK_ERRORS.append("".join(traceback.format_exception(exc, val, tb)))


def callbacks():
    if CALLBACK_ERRORS:
        raise AssertionError("Tk callback errors:\n" + "\n".join(CALLBACK_ERRORS[:3]))


def near(got, want, tol, label):
    if abs(got - want) > tol:
        raise AssertionError(f"{label}: {got} != {want} (tol {tol})")


def norm_color(color):
    text = str(color).lower()
    if len(text) == 4 and text.startswith("#"):
        return "#" + "".join(ch * 2 for ch in text[1:])
    return text


OPPOSITE = {"nw": "se", "ne": "sw", "sw": "ne", "se": "nw"}


def world_corner(t, name):
    cx, cy = float(t["x"]), float(t["y"])
    hw, hh = float(t["w"]) / 2.0, float(t["h"]) / 2.0
    return {
        "nw": (cx - hw, cy + hh),
        "ne": (cx + hw, cy + hh),
        "sw": (cx - hw, cy - hh),
        "se": (cx + hw, cy - hh),
    }[name]


def fresh(editor):
    editor.texts = [{
        "id": 1,
        "x": 25.0,
        "y": -40.0,
        "text": "Zoom",
        "size": 12,
        "font": "Helvetica",
        "fill": "#000000",
        "w": 120.0,
        "h": 48.0,
        "lock_w": True,
        "min_h": 48.0,
    }]
    editor.next_tid = 2
    editor.vertices = []
    editor.edges = []
    editor.selected_v = set()
    editor.selected_e = set()
    editor.selected_d = set()
    editor.selected_t = {1}
    editor.drag = None
    editor.tool = "mouse"
    editor.text_edit = None
    editor._text_widget = None
    return editor.texts[0]


def park(editor, t, zoom, sx, sy):
    editor.zoom = zoom
    editor.pan_x = sx - float(t["x"]) * zoom
    editor.pan_y = sy + float(t["y"]) * zoom
    editor.selected_t = {t["id"]}
    editor.redraw()
    editor.update()
    callbacks()


def screen_corner(editor, t, name):
    return editor.to_screen(*world_corner(t, name))


def outside(corner):
    ox = 6 if corner[1] == "e" else -6
    oy = 6 if corner[0] == "s" else -6
    return ox, oy


def drag(editor, x0, y0, x1, y1):
    moving = 0x100
    editor.canvas.event_generate("<Button-1>", x=int(x0), y=int(y0), state=0, when="now")
    editor.update()
    editor.canvas.event_generate("<B1-Motion>", x=int(x1), y=int(y1), state=moving, when="now")
    editor.update()
    editor.canvas.event_generate("<ButtonRelease-1>", x=int(x1), y=int(y1), state=moving, when="now")
    editor.update()
    callbacks()


def handle_centers(editor):
    side = 2 * (HANDLE_R + 2)
    centers = []
    for item in editor.canvas.find_all():
        if editor.canvas.type(item) != "rectangle":
            continue
        if norm_color(editor.canvas.itemcget(item, "outline")) != "#222222":
            continue
        x0, y0, x1, y1 = (float(v) for v in editor.canvas.coords(item))
        near(x1 - x0, side, 0.6, f"handle width at zoom {editor.zoom}")
        near(y1 - y0, side, 0.6, f"handle height at zoom {editor.zoom}")
        centers.append(((x0 + x1) / 2.0, (y0 + y1) / 2.0))
    if len(centers) != 4:
        raise AssertionError(f"{len(centers)} handles at zoom {editor.zoom}, wanted 4")
    return centers


def assert_handles_on_corners(editor, t):
    centers = handle_centers(editor)
    for name, (hx, hy) in editor._text_corners(t).items():
        if not any(abs(cx - hx) <= 0.8 and abs(cy - hy) <= 0.8 for cx, cy in centers):
            raise AssertionError(f"no handle on {name} at zoom {editor.zoom}: {(hx, hy)} vs {centers}")


def assert_screen_rect(editor, t):
    x0, y0, x1, y1 = editor._text_screen_rect(t)
    sx, sy = editor.to_screen(t["x"], t["y"])
    z = editor.zoom
    near(x0, sx - t["w"] * z / 2.0, 0.05, "screen left")
    near(y0, sy - t["h"] * z / 2.0, 0.05, "screen top")
    near(x1, sx + t["w"] * z / 2.0, 0.05, "screen right")
    near(y1, sy + t["h"] * z / 2.0, 0.05, "screen bottom")


def assert_font_and_wrap(editor, t):
    px = int(editor._text_font(t).cget("size"))
    ideal = float(t["size"]) * editor.zoom
    expect = max(1, int(round(ideal)))
    if px != expect:
        raise AssertionError(f"font {px} at zoom {editor.zoom}, wanted {expect}")
    found = None
    for item in editor.canvas.find_all():
        if editor.canvas.type(item) == "text" and editor.canvas.itemcget(item, "text") == t["text"]:
            found = float(editor.canvas.itemcget(item, "width"))
            break
    if found is None:
        raise AssertionError("text was not drawn")
    screen_w = float(t["w"]) * editor.zoom
    wrap = max(1.0, screen_w - 12.0 * editor.zoom)
    near(found, wrap, 1.5, f"wrap width at zoom {editor.zoom}")


def geometry(t):
    return (float(t["x"]), float(t["y"]), float(t["w"]), float(t["h"]))


def resize(editor, t, corner, dx, dy):
    hx, hy = screen_corner(editor, t, corner)
    ox, oy = outside(corner)
    x0 = int(round(hx + ox))
    y0 = int(round(hy + oy))
    hit = editor.hit_text_handle(x0, y0)
    if hit != (t["id"], corner):
        raise AssertionError(f"zoom {editor.zoom} click {(x0, y0)} hit {hit}, wanted {(t['id'], corner)}")
    before = geometry(t)
    anchor = world_corner(t, OPPOSITE[corner])
    drag(editor, x0, y0, x0 + dx, y0 + dy)
    if editor.drag is not None:
        raise AssertionError("resize drag did not end")
    east = corner[1] == "e"
    south = corner[0] == "s"
    grow_w = (dx if east else -dx) / editor.zoom
    grow_h = (dy if south else -dy) / editor.zoom
    want_w = max(TEXT_MIN_W, before[2] + grow_w)
    want_h = max(TEXT_MIN_H, before[3] + grow_h)
    near(t["w"], want_w, 0.02, f"{corner} width at zoom {editor.zoom}")
    near(t["h"], want_h, 0.02, f"{corner} height at zoom {editor.zoom}")
    ax, ay = world_corner(t, OPPOSITE[corner])
    near(ax, anchor[0], 0.02, f"{corner} anchor x at zoom {editor.zoom}")
    near(ay, anchor[1], 0.02, f"{corner} anchor y at zoom {editor.zoom}")
    # The pointer starts off the corner. Baking that grab into the size is the
    # old jump: at a small zoom the handle's screen radius is a huge world distance.
    if abs(want_w - (before[2] + grow_w)) <= 0.02:
        baked = (ox if east else -ox) / editor.zoom
        if abs(baked) > 0.05 and abs(t["w"] - (want_w + baked)) <= 0.02:
            raise AssertionError(f"{corner} at zoom {editor.zoom} jumped to the pointer")
    assert_screen_rect(editor, t)
    return before


def check_zoom_is_paint_only(editor):
    t = fresh(editor)
    held = geometry(t)
    for zoom, pan_x, pan_y in (
        (1.0, 80.0, 90.0),
        (2.5, -40.0, 300.0),
        (0.25, 500.0, 40.0),
        (0.02, 12.0, 640.0),
        (0.001, 200.0, 200.0),
    ):
        editor.zoom = zoom
        editor.pan_x = pan_x
        editor.pan_y = pan_y
        editor.selected_t = {t["id"]}
        editor.redraw()
        editor.update()
        callbacks()
        if geometry(t) != held:
            raise AssertionError(f"zoom {zoom} changed the box from {held} to {geometry(t)}")
        assert_screen_rect(editor, t)
        assert_handles_on_corners(editor, t)
        assert_font_and_wrap(editor, t)
    # Handles move to the new corners and stay the same screen size.
    park(editor, t, 1.0, 240, 220)
    first = handle_centers(editor)
    park(editor, t, 0.2, 240, 220)
    second = handle_centers(editor)
    if first == second:
        raise AssertionError("handles did not move when the view zoomed")
    print("OK zoom and pan redraw the box without changing world size")


def check_resize(editor, zoom, sx, sy, corners):
    for corner, dx, dy in corners:
        t = fresh(editor)
        park(editor, t, zoom, sx, sy)
        editor.commit()
        before = resize(editor, t, corner, dx, dy)
        resized = geometry(t)
        record = editor._text_record(t)
        editor.undo()
        editor.update()
        callbacks()
        t = editor.texts[0]
        if geometry(t) != before:
            raise AssertionError(f"undo at zoom {zoom} {corner}: {geometry(t)} != {before}")
        editor.redo()
        editor.update()
        callbacks()
        t = editor.texts[0]
        got = geometry(t)
        for i, (a, b) in enumerate(zip(got, resized)):
            near(a, b, 0.02, f"redo {corner} zoom {zoom} field {i}")
        if editor._text_record(t) != record:
            raise AssertionError(f"redo record changed at zoom {zoom} {corner}")
    print(f"OK resize at zoom {zoom}")


def check_min_is_world(editor):
    # Three screen pixels at zoom 0.1 is 30 world units. The old clamp was
    # 36 screen pixels, which would have forced the box out to 360.
    t = fresh(editor)
    park(editor, t, 0.1, 220, 260)
    resize(editor, t, "se", -3, -2)
    near(t["w"], 90.0, 0.02, "modest shrink width")
    near(t["h"], 28.0, 0.02, "modest shrink height")

    t = fresh(editor)
    park(editor, t, 2.5, 200, 200)
    # 300 screen pixels is 120 world units, still above the old 36px clamp,
    # and below the world minimum of 36.
    resize(editor, t, "nw", 300, 200)
    near(t["w"], TEXT_MIN_W, 0.02, "zoomed-in min width")
    near(t["h"], TEXT_MIN_H, 0.02, "zoomed-in min height")
    print("OK minimum size is in world units")


def check_fit_stable(editor):
    t = fresh(editor)
    held = geometry(t)
    for zoom in (1.0, 2.0, 0.5, 0.1, 0.02, 0.001):
        editor.zoom = zoom
        editor._fit_text_box(t)
        got = geometry(t)
        for i, (a, b) in enumerate(zip(got, held)):
            near(a, b, 0.02, f"fit field {i} at zoom {zoom}")
    print("OK fit keeps a locked box at every zoom")


def check_save_load(editor):
    t = fresh(editor)
    park(editor, t, 0.02, 300, 280)
    editor.commit()
    resize(editor, t, "se", 24, 16)
    want = editor._text_record(t)
    snap = json.loads(json.dumps(editor.snapshot()))
    editor.texts[0]["w"] = 10
    editor.texts[0]["h"] = 10
    editor.texts[0]["x"] = 0
    editor.texts[0]["y"] = 0
    editor.restore(snap)
    editor.update()
    callbacks()
    if editor._text_record(editor.texts[0]) != want:
        raise AssertionError(f"load restored {editor._text_record(editor.texts[0])}, wanted {want}")
    print("OK save and load keeps a resized box")


def drawn_fill(editor, text):
    found = []
    for item in editor.canvas.find_all():
        if editor.canvas.type(item) != "text":
            continue
        if editor.canvas.itemcget(item, "text") == text:
            found.append(editor.canvas.itemcget(item, "fill"))
    if len(found) != 1:
        raise AssertionError(f"drawn {text!r} {len(found)} times: {found}")
    return found[0]


def check_theme_ink(editor):
    """Default, black, and white follow night mode. A chosen hue stays."""
    editor.night = False
    editor._apply_night()
    day = editor._palette()["fg"]
    editor.texts = [
        {
            "id": 1, "x": -80.0, "y": 40.0, "text": "Black ink",
            "size": 14, "font": "Helvetica", "fill": "#000000",
            "w": 140.0, "h": 36.0, "lock_w": True,
        },
        {
            "id": 2, "x": 80.0, "y": 40.0, "text": "Red ink",
            "size": 14, "font": "Helvetica", "fill": "#d62728",
            "w": 140.0, "h": 36.0, "lock_w": True,
        },
        {
            "id": 3, "x": -80.0, "y": -40.0, "text": "White ink",
            "size": 14, "font": "Helvetica", "fill": "#ffffff",
            "w": 140.0, "h": 36.0, "lock_w": True,
        },
        {
            "id": 4, "x": 80.0, "y": -40.0, "text": "",
            "size": 14, "font": "Helvetica", "fill": "#000000",
            "w": 140.0, "h": 36.0, "lock_w": True,
        },
    ]
    editor.next_tid = 5
    editor.selected_t = set()
    editor.text_edit = None
    editor.redraw()
    editor.update()
    callbacks()
    if drawn_fill(editor, "Black ink") != day:
        raise AssertionError(f"day black drew {drawn_fill(editor, 'Black ink')}, wanted {day}")
    if drawn_fill(editor, "Red ink") != "#d62728":
        raise AssertionError(f"day red drew {drawn_fill(editor, 'Red ink')}")
    if drawn_fill(editor, "White ink") != day:
        raise AssertionError("white ink stayed white on the day page")
    if drawn_fill(editor, "text") != editor._palette()["textbox"]:
        raise AssertionError(f"empty box placeholder drew {drawn_fill(editor, 'text')}")
    editor._toggle_night()
    editor.update()
    callbacks()
    night = editor._palette()["fg"]
    if night == day:
        raise AssertionError("night mode did not change the ink")
    if drawn_fill(editor, "Black ink") != night:
        raise AssertionError(f"night black drew {drawn_fill(editor, 'Black ink')}, wanted {night}")
    if drawn_fill(editor, "White ink") != night:
        raise AssertionError(f"night white drew {drawn_fill(editor, 'White ink')}")
    if drawn_fill(editor, "Red ink") != "#d62728":
        raise AssertionError("a chosen red changed in night mode")
    if drawn_fill(editor, "text") != editor._palette()["textbox"]:
        raise AssertionError("empty box placeholder did not follow night mode")
    stored = [box["fill"] for box in editor.texts]
    if stored != ["#000000", "#d62728", "#ffffff", "#000000"]:
        raise AssertionError(f"night mode rewrote stored colors {stored}")
    editor._begin_text_edit(1)
    editor.update()
    if editor._text_widget.cget("fg") != night:
        raise AssertionError("the open editor kept dark type in night mode")
    editor._toggle_night()
    editor.update()
    callbacks()
    if editor._text_widget.cget("fg") != editor._palette()["fg"]:
        raise AssertionError("the open editor did not return to day type")
    editor._end_text_edit(commit=False)
    editor._place_text(120, 120)
    fresh = editor.texts[-1]
    if fresh["fill"] != "#000000":
        raise AssertionError(f"a new box stored {fresh['fill']}, wanted the theme default")
    editor._end_text_edit(commit=False)
    editor.night = False
    editor._apply_night()
    editor.texts = []
    editor.redraw()
    print("OK text follows night mode")


def check_pan_then_resize(editor):
    t = fresh(editor)
    park(editor, t, 0.35, 140, 410)
    editor.pan_x += 70
    editor.pan_y -= 55
    editor.redraw()
    editor.update()
    callbacks()
    resize(editor, t, "ne", 28, -14)
    print("OK resize after pan")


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
        check_zoom_is_paint_only(editor)
        corners = {
            1.0: (("se", 40, 24), ("nw", -36, -18), ("ne", 30, -16), ("sw", -28, 20)),
            2.5: (("se", 50, 30), ("nw", -40, -20)),
            0.5: (("se", 32, 18), ("sw", -22, 14)),
            0.1: (("se", 20, 12), ("nw", -16, -10), ("ne", 18, -8), ("sw", -14, 9)),
            0.02: (("se", 24, 16), ("ne", 12, -10)),
            0.001: (("se", 30, 18), ("nw", -20, -12)),
        }
        for zoom, specs in corners.items():
            check_resize(editor, zoom, 260, 300, specs)
        check_min_is_world(editor)
        check_pan_then_resize(editor)
        check_fit_stable(editor)
        check_save_load(editor)
        check_theme_ink(editor)
        callbacks()
    finally:
        try:
            editor.destroy()
        except tk.TclError:
            pass
    print("OK text box zoom")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception:
        traceback.print_exc()
        sys.exit(1)
