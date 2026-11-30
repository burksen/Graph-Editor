"""Validate the quiz bank, including Chapter 1.

    python3 quiz_mode/tools/validate.py
"""

from __future__ import annotations

import json
import re
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

try:
    from quiz_mode.tools.invariants import CHECKERS  # noqa: E402
    from quiz_mode.tools.planar import (  # noqa: E402
        embedding_errors,
        face_containing,
        trace_faces,
    )
except ModuleNotFoundError as err:
    if getattr(err, "name", "") == "networkx":
        sys.exit(
            "Quiz validation needs NetworkX.\n"
            "Install it with: python3 -m pip install -r requirements.txt\n"
            "The graph editor itself runs without NetworkX."
        )
    raise

DIFFICULTIES = ("easy", "medium", "hard", "extreme")
TEXT_TYPES = {"definition", "formula", "concept"}
FOLDERS = {
    "definition": "definitions",
    "formula": "formulas",
    "concept": "concept",
    "identification": "identification",
}
TEXT_KEYS = [
    "id",
    "section",
    "lecture",
    "type",
    "difficulty",
    "source",
    "term",
    "styles",
    "prompt",
    "blanks",
    "statement",
    "choices",
    "choice_index",
    "response_prompt",
    "response_answer",
    "self_grade",
]
IDENT_KEYS = [
    "id",
    "section",
    "lecture",
    "type",
    "difficulty",
    "source",
    "term",
    "prompt",
    "target",
    "graph",
    "correct",
    "count",
    "found_limit",
    "reason",
]


def hint_words(prompt):
    return len(re.findall(r"[A-Za-z0-9]+", prompt.replace("____", " ")))


def load_bank():
    records = []
    root = ROOT / "quiz_mode"
    for path in sorted(root.rglob("*.json")):
        data = json.loads(path.read_text(encoding="utf-8"))
        records.append((path, data))
    return records


def main():
    errors = []
    records = load_bank()
    by_id = {}
    families = defaultdict(dict)
    for path, data in records:
        file_id = data.get("id")
        if file_id in by_id:
            errors.append(f"duplicate id {file_id}")
        by_id[file_id] = data
        if path.name != f"{file_id}.json":
            errors.append(f"{path} filename does not match id")
        section = data.get("section")
        difficulty = data.get("difficulty")
        qtype = data.get("type")
        if section not in {"1.1", "1.2", "2.1", "2.2", "2.3", "3.1", "3.2", "3.3", "4.1", "4.2", "4.3", "5.1", "5.2", "5.3", "6.1", "7.1", "7.2"}:
            errors.append(f"{file_id} has unexpected section {section}")
        if difficulty not in DIFFICULTIES:
            errors.append(f"{file_id} has unexpected difficulty")
        if qtype not in FOLDERS:
            errors.append(f"{file_id} has unexpected type {qtype}")
            continue
        expected = ROOT / "quiz_mode" / f"chapter_{section.split('.')[0]}" / section / FOLDERS[qtype] / difficulty
        if path.parent != expected:
            errors.append(f"{file_id} is in {path.parent}, expected {expected}")
        if not isinstance(data.get("lecture"), int):
            errors.append(f"{file_id} lecture is not an int")
        if qtype == "identification":
            errors.extend(check_ident(data))
        else:
            errors.extend(check_text(data))
            stem = re.sub(r"-(easy|medium|hard|extreme)$", "", file_id)
            families[stem][difficulty] = data

    for stem, levels in families.items():
        errors.extend(check_family(stem, levels))

    for data in by_id.values():
        if data.get("type") != "formula":
            continue
        definition = by_id.get(data.get("definition_id"))
        if definition is None:
            errors.append(f"{data['id']} missing definition {data.get('definition_id')}")
            continue
        if definition.get("type") != "definition":
            errors.append(f"{data['id']} definition_id is not a definition")
        if definition.get("difficulty") != data.get("difficulty") or definition.get("section") != data.get("section"):
            errors.append(f"{data['id']} definition is in a different section or difficulty")
        if not data.get("compute"):
            if definition.get("statement") != data.get("statement"):
                errors.append(f"{data['id']} symbolic statement does not match its definition")
            if definition.get("formula_id") != data["id"]:
                errors.append(f"{data['id']} definition does not point back")
        elif definition.get("formula_id") == data["id"]:
            errors.append(f"{data['id']} compute file is the definition's formula_id")

    if errors:
        print(f"{len(errors)} validation errors")
        for error in errors[:80]:
            print("-", error)
        if len(errors) > 80:
            print(f"... {len(errors) - 80} more")
        return 1
    print(f"validated {len(records)} files, {len(by_id)} ids")
    return 0


def check_text(data):
    errors = []
    file_id = data["id"]
    for key in TEXT_KEYS:
        if key not in data:
            errors.append(f"{file_id} missing {key}")
    if errors:
        return errors
    if data["styles"] != ["blank", "choice", "response"]:
        errors.append(f"{file_id} styles")
    if data["self_grade"] is not True:
        errors.append(f"{file_id} self_grade")
    if data["response_answer"] != data["statement"]:
        errors.append(f"{file_id} response_answer")
    blanks = data["blanks"]
    if not isinstance(blanks, list) or data["prompt"].count("____") != len(blanks):
        errors.append(f"{file_id} blank count")
    chapter = data["section"].split(".")[0]
    for blank in blanks:
        if blank.casefold() not in data["statement"].casefold():
            errors.append(f"{file_id} blank {blank!r} missing from statement")
        elif chapter in {"2", "3", "4", "5", "6", "7"} and blank not in data["statement"]:
            errors.append(f"{file_id} blank {blank!r} is not an exact substring")
    choices = data["choices"]
    index = data["choice_index"]
    if not isinstance(choices, list) or len(choices) != 4 or not isinstance(index, int) or not 0 <= index < 4:
        errors.append(f"{file_id} choices")
    else:
        parts = [part.strip() for part in choices[index].split("|")]
        if parts != blanks:
            errors.append(f"{file_id} choice does not match blanks")
    return errors


def check_family(stem, levels):
    errors = []
    if set(levels) != set(DIFFICULTIES):
        errors.append(f"{stem} difficulties {sorted(levels)}")
        return errors
    statement = levels["easy"]["statement"]
    for difficulty, data in levels.items():
        if data["statement"] != statement:
            errors.append(f"{stem} {difficulty} statement differs")
    easy, medium, hard, extreme = (levels[name] for name in DIFFICULTIES)
    if len(easy["blanks"]) != 1:
        errors.append(f"{stem} easy does not have one blank")
    if len(medium["blanks"]) <= len(easy["blanks"]):
        errors.append(f"{stem} medium does not add blanks")
    if len(hard["blanks"]) < len(medium["blanks"]):
        errors.append(f"{stem} hard has fewer blanks than medium")
    chapter = easy["section"].split(".")[0]
    if hint_words(extreme["prompt"]) >= hint_words(hard["prompt"]):
        errors.append(f"{stem} extreme hints do not fall")
    if chapter in {"2", "3", "4", "5", "6", "7"}:
        if hint_words(hard["prompt"]) >= hint_words(medium["prompt"]):
            errors.append(f"{stem} hard hints do not fall")
        if hint_words(easy["prompt"]) <= hint_words(medium["prompt"]):
            errors.append(f"{stem} easy hints do not exceed medium")
    elif hint_words(hard["prompt"]) > hint_words(medium["prompt"]) + 1:
        errors.append(f"{stem} hard hints jump")
    return errors


def check_edge_fields(file_id, edge):
    errors = []
    if "directed" in edge and not isinstance(edge["directed"], bool):
        errors.append(f"{file_id} edge {edge['id']} directed flag")
    if "label" in edge and not isinstance(edge["label"], str):
        errors.append(f"{file_id} edge {edge['id']} label")
    capacity = edge.get("capacity", None)
    flow = edge.get("flow", None)
    if "capacity" in edge and (isinstance(capacity, bool) or not isinstance(capacity, (int, float)) or capacity < 0):
        errors.append(f"{file_id} edge {edge['id']} capacity")
    if "flow" in edge and (isinstance(flow, bool) or not isinstance(flow, (int, float)) or flow < 0):
        errors.append(f"{file_id} edge {edge['id']} flow")
    if "color" in edge and not isinstance(edge["color"], str):
        errors.append(f"{file_id} edge {edge['id']} color")
    if "capacity" in edge and "flow" in edge and not errors and flow > capacity:
        errors.append(f"{file_id} edge {edge['id']} flow exceeds capacity")
    return errors


def check_board(data, edges):
    errors = []
    file_id = data["id"]
    wants_arrows = any(edge.get("directed") for edge in edges)
    wants_labels = any("label" in edge for edge in edges)
    board = data.get("board")
    if not wants_arrows and not wants_labels:
        if board is not None:
            errors.append(f"{file_id} board is set on an undirected unlabeled graph")
        return errors
    if not isinstance(board, dict):
        errors.append(f"{file_id} missing board tool flags")
        return errors
    if wants_arrows and board.get("arrows") is not True:
        errors.append(f"{file_id} board.arrows")
    if wants_labels and board.get("labels") is not True:
        errors.append(f"{file_id} board.labels")
    if not wants_arrows and board.get("arrows") is True:
        errors.append(f"{file_id} board.arrows without a directed edge")
    if not wants_labels and board.get("labels") is True:
        errors.append(f"{file_id} board.labels without a label")
    return errors


def _spacing(file_id, left, right, kind):
    dx = left["x"] - right["x"]
    dy = left["y"] - right["y"]
    if dx * dx + dy * dy < 40 * 40:
        return [f"{file_id} {kind} {left['id']} and {right['id']} are closer than 40"]
    return []


def check_plane(data, vertices, edges, faces):
    """Crossings, face ids, marked points, and a displayed dual."""
    errors = []
    file_id = data["id"]
    points = data.get("points")
    dual = data.get("dual")
    needs_plane = data.get("target") in {"face", "point"} or points is not None or dual is not None
    if not needs_plane:
        return errors
    if data.get("target") != "face":
        try:
            faces = trace_faces(vertices, edges)
        except ValueError as exc:
            errors.append(f"{file_id} faces: {exc}")
            return errors
    elif faces is None:
        return errors
    drawn = embedding_errors(vertices, edges)
    for problem in drawn:
        errors.append(f"{file_id} {problem}")
    if points is not None:
        if not isinstance(points, list) or not points:
            errors.append(f"{file_id} points")
        else:
            ids = [point.get("id") for point in points]
            if len(ids) != len(set(ids)):
                errors.append(f"{file_id} duplicate point ids")
            for point in points:
                if not isinstance(point, dict) or not {"id", "x", "y"} <= set(point):
                    errors.append(f"{file_id} point record")
                    continue
                for vertex in vertices:
                    errors.extend(_spacing(file_id, point, vertex, "point and vertex"))
            for index, left in enumerate(points):
                for right in points[index + 1 :]:
                    errors.extend(_spacing(file_id, left, right, "points"))
            if data.get("target") == "point":
                for point in points:
                    try:
                        face_containing(vertices, edges, (point["x"], point["y"]))
                    except ValueError as exc:
                        errors.append(f"{file_id} point {point.get('id')}: {exc}")
    if dual is not None:
        errors.extend(check_dual(file_id, vertices, edges, faces, dual))
    return errors


def check_dual(file_id, vertices, edges, faces, dual):
    errors = []
    if not isinstance(dual, dict):
        return [f"{file_id} dual"]
    dual_vertices = dual.get("vertices", [])
    dual_edges = dual.get("edges", [])
    face_ids = {face["id"] for face in faces}
    stored_ids = [vertex.get("id") for vertex in dual_vertices]
    if set(stored_ids) != face_ids or len(stored_ids) != len(face_ids):
        errors.append(f"{file_id} dual vertices are not the faces")
    by_id = {face["id"]: face for face in faces}
    for vertex in dual_vertices:
        face = by_id.get(vertex.get("id"))
        if face is None:
            continue
        try:
            where = face_containing(vertices, edges, (vertex["x"], vertex["y"]))
        except ValueError as exc:
            errors.append(f"{file_id} dual vertex {vertex.get('id')}: {exc}")
            continue
        if face["outer"]:
            if where["id"] != face["id"]:
                errors.append(f"{file_id} outer dual vertex is not in the outer face")
        elif where["id"] != face["id"]:
            errors.append(f"{file_id} dual vertex {face['id']} is outside its face")
    incident = {}
    for face in faces:
        for _, _, eid in face["walk"]:
            incident.setdefault(eid, []).append(face["id"])
    expected = {}
    for edge in edges:
        ends = incident.get(edge["id"], [])
        if len(ends) != 2:
            errors.append(f"{file_id} edge {edge['id']} does not bound two face sides")
            continue
        expected[edge["id"]] = tuple(sorted(ends))
    ids = [edge.get("id") for edge in dual_edges]
    if len(ids) != len(set(ids)):
        errors.append(f"{file_id} duplicate dual edge ids")
    seen = {}
    for edge in dual_edges:
        primal = edge.get("primal")
        if primal not in expected:
            errors.append(f"{file_id} dual edge {edge.get('id')} primal")
            continue
        ends = tuple(sorted((edge.get("u"), edge.get("v"))))
        if ends != expected[primal]:
            errors.append(f"{file_id} dual edge {edge.get('id')} joins the wrong faces")
        seen[primal] = ends
    if set(seen) != set(expected):
        errors.append(f"{file_id} dual edges do not match the primal edges")
    return errors


def check_ident(data):
    errors = []
    file_id = data["id"]
    for key in IDENT_KEYS:
        if key not in data:
            errors.append(f"{file_id} missing {key}")
    if errors:
        return errors
    if data["found_limit"] != 1:
        errors.append(f"{file_id} found_limit")
    graph = data["graph"]
    vertices = graph.get("vertices", [])
    edges = graph.get("edges", [])
    vertex_ids = [vertex["id"] for vertex in vertices]
    edge_ids = [edge["id"] for edge in edges]
    if len(vertex_ids) != len(set(vertex_ids)) or len(edge_ids) != len(set(edge_ids)):
        errors.append(f"{file_id} duplicate graph ids")
    known = set(vertex_ids)
    for edge in edges:
        if edge["u"] not in known or edge["v"] not in known:
            errors.append(f"{file_id} edge {edge['id']} leaves the vertex set")
        errors.extend(check_edge_fields(file_id, edge))
    errors.extend(check_board(data, edges))
    if "built" in data:
        built = data["built"]
        if not isinstance(built, list) or not built or not set(built) <= set(edge_ids):
            errors.append(f"{file_id} built edges")
    for index, left in enumerate(vertices):
        for right in vertices[index + 1 :]:
            dx = left["x"] - right["x"]
            dy = left["y"] - right["y"]
            if dx * dx + dy * dy < 40 * 40:
                errors.append(f"{file_id} vertices {left['id']} and {right['id']} are closer than 40")
    target = data["target"]
    faces = None
    if target == "vertex":
        universe = set(vertex_ids)
    elif target == "edge":
        universe = set(edge_ids)
    elif target == "route":
        universe = {route["id"] for route in graph.get("routes", [])}
    elif target == "point":
        universe = {point["id"] for point in data.get("points", [])}
    elif target == "face":
        try:
            faces = trace_faces(vertices, edges)
        except ValueError as exc:
            errors.append(f"{file_id} faces: {exc}")
            universe = set()
        else:
            universe = {face["id"] for face in faces}
    else:
        errors.append(f"{file_id} target {target}")
        universe = set()
    correct = data["correct"]
    if data["count"] != len(correct) or len(correct) != len(set(correct)):
        errors.append(f"{file_id} count")
    if not set(correct) or not set(correct) <= universe or set(correct) == universe:
        errors.append(f"{file_id} correct set is empty, unknown, or exhaustive")
    errors.extend(check_plane(data, vertices, edges, faces))
    if data["term"] in CHECKERS and target != "route":
        try:
            found = CHECKERS[data["term"]](data)
        except Exception as exc:  # noqa: BLE001 - report checker failures as validation errors
            errors.append(f"{file_id} checker failed: {exc}")
        else:
            if found != set(correct):
                errors.append(f"{file_id} checker {sorted(found)} != stored {sorted(correct)}")
    return errors


if __name__ == "__main__":
    raise SystemExit(main())
