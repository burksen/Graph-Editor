"""Write quiz JSON in the Chapter 1 shape."""

from __future__ import annotations

import json
import random
import re
from pathlib import Path

from quiz_mode.tools.invariants import CHECKERS

ROOT = Path(__file__).resolve().parents[2]
STYLES = ["blank", "choice", "response"]
DIFFICULTIES = ("easy", "medium", "hard", "extreme")


def hint_words(prompt):
    return len(re.findall(r"[A-Za-z0-9]+", prompt.replace("____", " ")))


def blank_out(statement, blanks):
    position = 0
    pieces = []
    for blank in blanks:
        found = statement.find(blank, position)
        if found < 0:
            raise ValueError(f"blank {blank!r} is not in the statement after position {position}: {statement}")
        pieces.append(statement[position:found])
        pieces.append("____")
        position = found + len(blank)
    pieces.append(statement[position:])
    return "".join(pieces)


def _choice_string(parts):
    if len(parts) == 1:
        return parts[0]
    return " | ".join(parts)


def _distractors(correct, pool):
    pool = [item for item in pool if item not in correct]
    if len(pool) < 2:
        raise ValueError(f"need distractor words for {correct}")
    options = []
    first = list(correct)
    first[0] = pool[0]
    options.append(first)
    last = list(correct)
    last[-1] = pool[1 % len(pool)]
    options.append(last)
    all_wrong = []
    for index, _part in enumerate(correct):
        all_wrong.append(pool[(index + 2) % len(pool)])
    options.append(all_wrong)
    unique = []
    seen = {_choice_string(correct)}
    for option in options:
        text = _choice_string(option)
        if text not in seen:
            seen.add(text)
            unique.append(option)
    while len(unique) < 3:
        extra = list(correct)
        extra[0] = pool[len(unique) % len(pool)]
        text = _choice_string(extra)
        if text not in seen:
            seen.add(text)
            unique.append(extra)
        else:
            extra[-1] = pool[(len(unique) + 1) % len(pool)]
            text = _choice_string(extra)
            if text not in seen:
                seen.add(text)
                unique.append(extra)
            else:
                raise ValueError(f"could not build distractors for {correct}")
    cleaned = []
    for option in unique:
        if len(option) != len(correct):
            raise ValueError("distractor width")
        cleaned.append(option)
    return cleaned[:3]


def _shuffle(file_id, correct, distractors):
    options = [_choice_string(correct)]
    for distractor in distractors:
        text = _choice_string(distractor)
        if text == options[0] or text in options:
            raise ValueError(f"{file_id} has a repeated choice {text!r}")
        options.append(text)
    if len(options) != 4:
        raise ValueError(f"{file_id} needs 4 choices, got {options}")
    rng = random.Random(file_id)
    rng.shuffle(options)
    return options, options.index(_choice_string(correct))


class Bank:
    def __init__(self):
        self.files = []
        self._families = []
        self.errors = []

    def add_text(self, **kwargs):
        try:
            self._add_text(**kwargs)
        except ValueError as exc:
            self.errors.append(str(exc))

    def _add_text(
        self,
        *,
        stem,
        section,
        lecture,
        qtype,
        source,
        term,
        statement,
        easy_blank,
        medium_blanks,
        hard_prompt,
        hard_blanks,
        pool,
        cited=None,
        formula_link=None,
        compute=False,
        definition_stem=None,
    ):
        if qtype not in {"definition", "formula", "concept"}:
            raise ValueError(qtype)
        if not isinstance(easy_blank, str):
            raise ValueError(stem)
        if easy_blank not in statement:
            raise ValueError(f"{stem} easy blank missing from statement")
        if len(medium_blanks) < 2:
            raise ValueError(f"{stem} medium needs at least two blanks")
        blank_out(statement, medium_blanks)
        if hard_prompt.count("____") != len(hard_blanks):
            raise ValueError(f"{stem} hard blank count")
        if len(hard_blanks) < len(medium_blanks):
            raise ValueError(f"{stem} hard has fewer blanks than medium")
        for blank in hard_blanks:
            if blank not in statement:
                raise ValueError(f"{stem} hard blank {blank!r} missing from statement")
        easy_prompt = blank_out(statement, [easy_blank])
        medium_prompt = blank_out(statement, medium_blanks)
        if hint_words(hard_prompt) >= hint_words(medium_prompt):
            raise ValueError(
                f"{stem} hard hints {hint_words(hard_prompt)} are not below medium {hint_words(medium_prompt)}: {hard_prompt}"
            )
        extreme_prompt = f"{term}: ____."
        if hint_words(extreme_prompt) >= hint_words(hard_prompt):
            extreme_prompt = "____."
            if hint_words(extreme_prompt) >= hint_words(hard_prompt):
                raise ValueError(f"{stem} extreme hints do not fall")
        if hint_words(easy_prompt) <= hint_words(medium_prompt):
            raise ValueError(
                f"{stem} easy hints {hint_words(easy_prompt)} are not above medium {hint_words(medium_prompt)}"
            )
        levels = {
            "easy": (easy_prompt, [easy_blank]),
            "medium": (medium_prompt, list(medium_blanks)),
            "hard": (hard_prompt, list(hard_blanks)),
            "extreme": (extreme_prompt, [statement]),
        }
        self._families.append(
            {
                "stem": stem,
                "section": section,
                "lecture": lecture,
                "qtype": qtype,
                "source": source,
                "term": term,
                "statement": statement,
                "levels": levels,
                "pool": list(pool),
                "cited": cited,
                "formula_link": formula_link,
                "compute": compute,
                "definition_stem": definition_stem,
            }
        )

    def add_formula(
        self,
        *,
        stem,
        section,
        lecture,
        source,
        term,
        statement,
        easy_blank,
        medium_blanks,
        hard_prompt,
        hard_blanks,
        pool,
        compute_statement,
        compute_easy,
        compute_medium,
        compute_hard_prompt,
        compute_hard_blanks,
        compute_pool,
        cited=None,
    ):
        self.add_text(
            stem=stem,
            section=section,
            lecture=lecture,
            qtype="definition",
            source=source,
            term=term,
            statement=statement,
            easy_blank=easy_blank,
            medium_blanks=medium_blanks,
            hard_prompt=hard_prompt,
            hard_blanks=hard_blanks,
            pool=pool,
            cited=cited,
            formula_link=stem,
        )
        self.add_text(
            stem=stem,
            section=section,
            lecture=lecture,
            qtype="formula",
            source=source,
            term=term,
            statement=statement,
            easy_blank=easy_blank,
            medium_blanks=medium_blanks,
            hard_prompt=hard_prompt,
            hard_blanks=hard_blanks,
            pool=pool,
            cited=cited,
            definition_stem=stem,
        )
        self.add_text(
            stem=f"{stem}-compute",
            section=section,
            lecture=lecture,
            qtype="formula",
            source=source,
            term=term,
            statement=compute_statement,
            easy_blank=compute_easy,
            medium_blanks=compute_medium,
            hard_prompt=compute_hard_prompt,
            hard_blanks=compute_hard_blanks,
            pool=compute_pool,
            cited=cited,
            compute=True,
            definition_stem=stem,
        )

    def add_ident(self, **kwargs):
        try:
            self._add_ident(**kwargs)
        except ValueError as exc:
            self.errors.append(str(exc))

    def _add_ident(self, *, stem, section, lecture, source, term, levels):
        if term not in CHECKERS:
            raise ValueError(f"no checker for {term}")
        ratios = []
        for difficulty, spec in levels.items():
            question = {"graph": {"vertices": spec["vertices"], "edges": spec["edges"]}}
            if spec.get("marked") is not None:
                question["marked"] = spec["marked"]
            if spec.get("built") is not None:
                question["built"] = spec["built"]
            if spec.get("points") is not None:
                question["points"] = spec["points"]
            if spec.get("dual") is not None:
                question["dual"] = spec["dual"]
            found = CHECKERS[term](question)
            expect = set(spec["expect"])
            if found != expect:
                raise ValueError(f"{stem} {difficulty}: checker {sorted(found)} != expect {sorted(expect)}")
            target = spec["target"]
            if target == "vertex":
                universe = [vertex["id"] for vertex in spec["vertices"]]
            elif target == "edge":
                universe = [edge["id"] for edge in spec["edges"]]
            elif target == "point":
                universe = [point["id"] for point in spec["points"]]
            elif target == "face":
                from quiz_mode.tools.planar import trace_faces

                universe = [face["id"] for face in trace_faces(spec["vertices"], spec["edges"])]
            else:
                raise ValueError(f"{stem} target {target}")
            if len(set(universe)) != len(universe):
                raise ValueError(f"{stem} duplicate ids")
            if not expect or not expect <= set(universe) or expect == set(universe):
                raise ValueError(f"{stem} {difficulty} correct set is empty or exhaustive")
            self._check_spacing(spec["vertices"], stem)
            if spec.get("points"):
                self._check_spacing(spec["vertices"] + spec["points"], stem)
            ratios.append(len(expect) / len(universe))
            file_id = f"ident-{stem}-{difficulty}"
            payload = {
                "id": file_id,
                "section": section,
                "lecture": lecture,
                "type": "identification",
                "difficulty": difficulty,
                "source": source,
                "term": term,
                "prompt": spec["prompt"],
                "target": target,
                "graph": {"vertices": spec["vertices"], "edges": spec["edges"]},
                "correct": sorted(expect),
                "count": len(expect),
                "found_limit": 1,
                "reason": spec["reason"],
            }
            if spec.get("marked"):
                payload["marked"] = list(spec["marked"])
            if spec.get("built"):
                payload["built"] = list(spec["built"])
            if spec.get("board"):
                payload["board"] = dict(spec["board"])
            if spec.get("points"):
                payload["points"] = list(spec["points"])
            if spec.get("dual"):
                payload["dual"] = spec["dual"]
            self.files.append((section, "identification", difficulty, payload))
        if not (ratios[0] >= ratios[1] >= ratios[2] >= ratios[3]) or not (ratios[0] > ratios[3]):
            raise ValueError(f"{stem} correct-click share does not fall: {ratios}")

    def _check_spacing(self, vertices, stem):
        for i, left in enumerate(vertices):
            for right in vertices[i + 1 :]:
                dx = left["x"] - right["x"]
                dy = left["y"] - right["y"]
                if dx * dx + dy * dy < 40 * 40:
                    raise ValueError(f"{stem} vertices {left['id']} and {right['id']} are closer than 40")

    def finish(self):
        by_pool = {}
        for family in self._families:
            kind = family["qtype"]
            if family["compute"]:
                kind = "compute"
            by_pool.setdefault((family["section"], kind), []).append(family["statement"])
        for family in self._families:
            kind = family["qtype"] if not family["compute"] else "compute"
            siblings = [text for text in by_pool[(family["section"], kind)] if text != family["statement"]]
            if len(siblings) < 3:
                raise ValueError(f"{family['stem']} needs 3 extreme distractors, has {len(siblings)}")
            for difficulty in DIFFICULTIES:
                prompt, blanks = family["levels"][difficulty]
                if difficulty == "extreme":
                    distractors = [[text] for text in siblings[:3]]
                else:
                    distractors = _distractors(blanks, family["pool"])
                prefix = {"definition": "def", "formula": "formula", "concept": "concept"}[family["qtype"]]
                file_id = f"{prefix}-{family['stem']}-{difficulty}"
                choices, index = _shuffle(file_id, blanks, distractors)
                if difficulty == "extreme":
                    if family["qtype"] == "concept":
                        response = f"Explain: {family['term']}."
                    elif family["qtype"] == "formula":
                        response = f"State the result: {family['term']}."
                    else:
                        response = f"State the definition of: {family['term']}."
                else:
                    response = prompt
                payload = {
                    "id": file_id,
                    "section": family["section"],
                    "lecture": family["lecture"],
                    "type": family["qtype"],
                    "difficulty": difficulty,
                    "source": family["source"],
                    "term": family["term"],
                    "styles": list(STYLES),
                    "prompt": prompt,
                    "blanks": blanks,
                    "statement": family["statement"],
                    "choices": choices,
                    "choice_index": index,
                    "response_prompt": response,
                    "response_answer": family["statement"],
                    "self_grade": True,
                }
                if family["qtype"] == "definition" and family["formula_link"]:
                    payload["formula_id"] = f"formula-{family['formula_link']}-{difficulty}"
                if family["qtype"] == "formula":
                    payload["definition_id"] = f"def-{family['definition_stem']}-{difficulty}"
                if family["cited"]:
                    payload["cited"] = family["cited"]
                if family["compute"]:
                    payload["compute"] = True
                folder = {"definition": "definitions", "formula": "formulas", "concept": "concept"}[family["qtype"]]
                self.files.append((family["section"], folder, difficulty, payload))

    def write(self):
        self.finish()
        ids = []
        for section, folder, difficulty, payload in self.files:
            ids.append(payload["id"])
            chapter = section.split(".")[0]
            path = ROOT / "quiz_mode" / f"chapter_{chapter}" / section / folder / difficulty / f"{payload['id']}.json"
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        if len(ids) != len(set(ids)):
            raise ValueError("duplicate ids inside the new bank")
        return len(ids)


def V(vid, x, y):
    return {"id": vid, "x": x, "y": y}


def path_vertices(names, x0=0, y=0, gap=80):
    return [V(name, x0 + index * gap, y) for index, name in enumerate(names)]


def edge(u, v, eid=None):
    if eid is None:
        left, right = sorted((u, v))
        eid = f"{left}-{right}"
    return {"id": eid, "u": u, "v": v}


def path_edges(names):
    return [edge(names[i], names[i + 1]) for i in range(len(names) - 1)]


def cycle_edges(names):
    return path_edges(names) + [edge(names[-1], names[0])]
