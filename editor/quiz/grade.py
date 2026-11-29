"""Grade one answer. No widgets live here, so the check can call it directly."""

from __future__ import annotations

import json
import re
from pathlib import Path


_NUMBER = re.compile(r"^[+-]?(\d+(\.\d+)?|\.\d+)$")
_FRACTION = re.compile(r"^[+-]?\d+\s*/\s*[+-]?\d+$")
_SYMBOL = re.compile(r"\s*([+\-*/^=<>≤≥,()\[\]{}])\s*")
_WORD = re.compile(r"[A-Za-z]+")
_BRACE_SET = re.compile(r"\{([^{}]+)\}")
_PAIR = re.compile(r"([A-Za-z]+)\s*,\s*([A-Za-z]+)")
_STUB = re.compile(r"^(recall\s+)?(?:_+\s*)*\.?$", re.IGNORECASE)
_PATH = re.compile(r"^([a-z]+),([a-z]+)-(paths?)$")

# These pairs name the same word. delta and Delta do not: they are min and max degree.
_SPELLING = {
    "neighbour": "neighbor",
    "neighbours": "neighbors",
    "neighbourhood": "neighborhood",
    "neighbourhoods": "neighborhoods",
    "neighbouring": "neighboring",
    "colour": "color",
    "colours": "colors",
    "coloured": "colored",
    "colouring": "coloring",
    "colourings": "colorings",
    "colourable": "colorable",
    "uncoloured": "uncolored",
    "uncolouring": "uncoloring",
    "recoloured": "recolored",
    "centre": "center",
    "centres": "centers",
    "centred": "centered",
}

STYLE_LABELS = {
    "blank": "fill in the blank",
    "choice": "multiple choice",
    "response": "free response",
}


def is_numeric_token(text):
    """True when the whole string is a single number, such as '4' or '-1.5'."""
    token = str(text).strip()
    if not token or _NUMBER.fullmatch(token) is None:
        return False
    try:
        float(token)
    except ValueError:
        return False
    return True


def numeric_value(text):
    """A number, a trailing-dot form such as '4.', or a fraction such as '8/2'."""
    token = str(text).strip()
    if not token:
        return None
    if token.endswith(".") and is_numeric_token(token[:-1]):
        return float(token[:-1])
    if is_numeric_token(token):
        return float(token)
    matched = _FRACTION.fullmatch(token)
    if matched is None:
        return None
    numer, _, denom = token.partition("/")
    denominator = float(denom.strip())
    if denominator == 0:
        return None
    return float(numer.strip()) / denominator


def normalize_text(text):
    return " ".join(str(text).casefold().split())


def _spell(text):
    def replace(match):
        word = match.group(0)
        folded = _SPELLING.get(word.casefold())
        return folded if folded is not None else word

    return _WORD.sub(replace, str(text))


def _canon(text):
    """Ignore case, extra space, and space next to a math symbol."""
    cleaned = _spell(text)
    cleaned = cleaned.replace("−", "-").replace("–", "-").replace("—", "-")
    cleaned = cleaned.replace("≤", "<=").replace("≥", ">=")
    cleaned = cleaned.replace("×", "*").replace("·", "*")
    cleaned = _SYMBOL.sub(r"\1", cleaned)
    return " ".join(cleaned.casefold().split())


def _delta_conflict(expected, given):
    """delta and Delta are different. A full case swap of a word still matches."""
    exp = _WORD.findall(str(expected))
    got = _WORD.findall(str(given))
    if len(exp) != len(got):
        return False
    for left, right in zip(exp, got):
        if left.casefold() != "delta" or right.casefold() != "delta":
            continue
        if right != left and right != left.swapcase():
            return True
    return False


def _set_key(text):
    """A brace list such as {w, x, z}. max{k, 1} is a function, not a set."""
    if not str(text).startswith("{"):
        return None
    matched = _BRACE_SET.fullmatch(str(text).strip())
    if matched is None:
        return None
    parts = [part.strip() for part in matched.group(1).split(",")]
    if len(parts) < 2 or any(not part for part in parts):
        return None
    return tuple(sorted(part.casefold() for part in parts))


def _unordered_pair(question, expected, given):
    """The two names of a bipartition can be written either way around."""
    blob = f"{question.prompt} {question.statement}".casefold()
    if "bipartition" not in blob and "partite" not in blob:
        return False
    left = _PAIR.fullmatch(str(expected).strip())
    right = _PAIR.fullmatch(str(given).strip())
    if left is None or right is None:
        return False
    return {left.group(1).casefold(), left.group(2).casefold()} == {
        right.group(1).casefold(),
        right.group(2).casefold(),
    }


def _graph_directed(question):
    """True when the question's graph has a directed edge."""
    edges = getattr(question, "edges", None) or []
    for edge in edges:
        if isinstance(edge, dict) and edge.get("directed"):
            return True
    return False


def _path_either_way(question, expected, given):
    """An undirected u,v-path is the same path written v,u-path.

    A directed graph keeps the order, and so does a blank that already
    says the path is directed.
    """
    if question is None or _graph_directed(question):
        return False
    if re.search(r"\bdirected\b", str(expected), re.I):
        return False
    exp = _canon(expected).rstrip(".")
    got = _canon(given).rstrip(".")
    left = _PATH.fullmatch(exp)
    right = _PATH.fullmatch(got)
    if left is None or right is None or left.group(3) != right.group(3):
        return False
    return {left.group(1), left.group(2)} == {right.group(1), right.group(2)}


def blank_matches(expected, given, question=None):
    if is_numeric_token(expected):
        want = numeric_value(expected)
        got = numeric_value(given)
        if want is None or got is None:
            return False
        return abs(want - got) <= 1e-6
    if _delta_conflict(expected, given):
        return False
    exp = _canon(expected).rstrip(".")
    got = _canon(given).rstrip(".")
    if exp == got:
        return True
    if _set_key(exp) is not None and _set_key(exp) == _set_key(got):
        return True
    if question is not None and _unordered_pair(question, expected, given):
        return True
    if _path_either_way(question, expected, given):
        return True
    return False


def grade_blanks(question, answers):
    expected = question.blanks
    if len(list(answers)) != len(expected):
        return False
    return all(blank_matches(want, got, question) for want, got in zip(expected, answers))


def grade_choice(question, index):
    return index == question.choice_index


def grade_ident(question, object_id):
    return str(object_id) in set(question.correct)


def blanks_use_number_box(question):
    """A formula blank that is a pure number is typed in a number box."""
    return question.type == "formula" and bool(question.blanks) and all(
        is_numeric_token(blank) for blank in question.blanks
    )


def _ident_prompt(question):
    prompt = (question.prompt or "").strip()
    words = re.findall(r"[A-Za-z][A-Za-z'-]*", prompt)
    # "A trail." is a prompt. "xy,zw." and "Of a." are not.
    if len(words) >= 2 and any(len(word) >= 4 for word in words):
        return prompt
    term = (question.term or "").strip().rstrip(".")
    if not term:
        term = words[0] if words else "answer"
    return f"Identify: {term}."


def _is_stub(prompt):
    return _STUB.fullmatch(prompt or "") is not None


def _whole_statement(question):
    statement = (question.statement or "").strip()
    return len(question.blanks) == 1 and question.blanks[0].strip() == statement and bool(statement)


def _find_free(text, needle, occupied):
    if not needle:
        return None
    start = 0
    while True:
        at = text.find(needle, start)
        if at < 0:
            return None
        end = at + len(needle)
        if all(end <= left or at >= right for left, right in occupied):
            return at
        start = at + 1


def _cloze(question):
    """The statement with each blank replaced by a numbered gap."""
    text = question.statement or ""
    blanks = list(question.blanks)
    if not text or not blanks:
        return None
    occupied = []
    spans = []
    nested = []
    for index in sorted(range(len(blanks)), key=lambda i: len(blanks[i]), reverse=True):
        at = _find_free(text, blanks[index], occupied)
        if at is None:
            host = next(
                (other for other, _start, _end in ((i, s, e) for s, e, i in spans)
                 if blanks[index] and blanks[index] in blanks[other]),
                None,
            )
            if host is None:
                return None
            nested.append((index, host))
            continue
        end = at + len(blanks[index])
        occupied.append((at, end))
        spans.append((at, end, index))
    if not spans:
        return None
    spans.sort()
    parts = []
    cursor = 0
    for start, end, index in spans:
        parts.append(text[cursor:start])
        parts.append(f"____ ({index + 1})")
        cursor = end
    parts.append(text[cursor:])
    for index, host in nested:
        parts.append(f" Blank {index + 1} is a phrase inside blank {host + 1}.")
    return "".join(parts)


def _occurrences(text, needle):
    """Places where needle sits on its own, not inside a longer word or number."""
    if not needle:
        return []
    pattern = re.compile(r"(?<![A-Za-z0-9])" + re.escape(needle) + r"(?![A-Za-z0-9])")
    return [(match.start(), match.end()) for match in pattern.finditer(text)]


def _prompt_sides(prompt, blanks):
    """Words sitting against each ____ in the stored prompt, when it has real words."""
    parts = (prompt or "").split("____")
    if len(parts) != len(blanks) + 1:
        return [("", "")] * len(blanks)
    sides = []
    for index in range(len(blanks)):
        left = [word for word in re.findall(r"[A-Za-z0-9]+", parts[index]) if word.lower() != "recall"]
        right = [word for word in re.findall(r"[A-Za-z0-9]+", parts[index + 1]) if word.lower() != "recall"]
        sides.append((left[-1].lower() if left else "", right[0].lower() if right else ""))
    return sides


def _context_score(text, start, end, left_word, right_word):
    before = re.findall(r"[A-Za-z0-9]+", text[max(0, start - 48):start])
    after = re.findall(r"[A-Za-z0-9]+", text[end:end + 48])
    score = 0
    if left_word and before and before[-1].lower() == left_word:
        score += 3
    if right_word and after and after[0].lower() == right_word:
        score += 3
    return score


def _place_answers(statement, blanks, prompt):
    """Hide each answer in the statement. Longer answers are placed first.

    A shorter answer that lives only inside a longer one is nested: the
    sentence blanks the longer phrase, and the note names the inner one.
    Returns (sentence, left-to-right answers) or None when an answer cannot
    be found on its own.
    """
    if not statement or not blanks:
        return None
    sides = _prompt_sides(prompt, blanks)
    order = sorted(range(len(blanks)), key=lambda index: len(blanks[index]), reverse=True)
    taken = []
    placed = []
    nested = []
    for index in order:
        needle = blanks[index]
        spots = _occurrences(statement, needle)
        if not spots:
            return None
        left_word, right_word = sides[index]
        free = [spot for spot in spots if all(spot[1] <= left or spot[0] >= right for left, right in taken)]
        if not free:
            if any(start <= spot[0] and spot[1] <= end for spot in spots for start, end in taken):
                nested.append(needle)
                continue
            return None
        free.sort(
            key=lambda spot: (
                -_context_score(statement, spot[0], spot[1], left_word, right_word),
                spot[0],
            )
        )
        start, end = free[0]
        taken.append((start, end))
        placed.append((start, end, needle))
    if not placed:
        return None
    placed.sort()
    parts = []
    cursor = 0
    answers = []
    for start, end, needle in placed:
        chunk = statement[cursor:start]
        # Two answers that touch would draw as one long gap. A space keeps both visible.
        if not chunk and parts and parts[-1] == "____":
            parts.append(" ")
        parts.append(chunk)
        parts.append("____")
        answers.append(needle)
        cursor = end
    parts.append(statement[cursor:])
    sentence = "".join(parts)
    if nested:
        if len(nested) == 1:
            sentence = sentence.rstrip() + f" The longer blank includes {nested[0]}."
        else:
            listed = ", ".join(nested[:-1]) + " and " + nested[-1]
            sentence = sentence.rstrip() + f" The longer blanks include {listed}."
    return sentence, tuple(answers)


_HARD_CACHE = {}


def _hard_sibling(question):
    """The hard file of an extreme stub, used only to see which words are the answers."""
    path = getattr(question, "path", None)
    if path is None:
        return None
    path = Path(path)
    if path.parent.name != "extreme":
        return None
    key = str(path)
    if key in _HARD_CACHE:
        return _HARD_CACHE[key]
    hard_path = path.parent.parent / "hard" / path.name.replace("-extreme.json", "-hard.json")
    record = None
    if hard_path.is_file():
        try:
            record = json.loads(hard_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            record = None
    _HARD_CACHE[key] = record
    return record


def _extreme_sentence(question):
    """The full statement with the hard answers blanked, for a stored ____. prompt."""
    sibling = _hard_sibling(question)
    if not sibling:
        return None
    blanks = [str(item) for item in (sibling.get("blanks") or [])]
    return _place_answers(question.statement or "", blanks, sibling.get("prompt") or "")


def _recall_sentence(question):
    """The statement with this question's own answers blanked."""
    return _place_answers(question.statement or "", list(question.blanks), question.prompt or "")


def gap_answers(question, style):
    """The strings hidden by the gaps on this card, from left to right.

    None when this card does not rewrite the stored prompt.
    """
    if question.type == "identification":
        return None
    if style == "response":
        raw = (question.response_prompt or question.prompt or "").strip()
    else:
        raw = (question.prompt or "").strip()
    if not _is_stub(raw):
        return None
    if _whole_statement(question):
        placed = _extreme_sentence(question)
    elif style == "response":
        placed = _recall_sentence(question)
    else:
        return None
    if placed is None:
        return None
    return list(placed[1])


def card_blanks(question):
    """The answers the fill-in boxes expect, from left to right on the card.

    An extreme stub is still stored as the whole statement, so the validator
    can count hint words. The card blanks only the answers inside that sentence.
    """
    prompt = (question.prompt or "").strip()
    if question.type != "identification" and _is_stub(prompt) and _whole_statement(question):
        placed = _extreme_sentence(question)
        if placed is not None:
            return list(placed[1])
    return list(question.blanks)


def grade_card(question, answers):
    """Grade the blanks the card is showing."""
    expected = card_blanks(question)
    if len(list(answers)) != len(expected):
        return False
    return all(blank_matches(want, got, question) for want, got in zip(expected, answers))


def shown_prompt(question, style):
    """The sentence on the card. A stored stub is replaced with one a student can answer."""
    if question.type == "identification":
        return _ident_prompt(question)
    if style == "response":
        raw = (question.response_prompt or question.prompt or "").strip()
    else:
        raw = (question.prompt or "").strip()
    if not _is_stub(raw):
        return raw
    term = (question.term or "").strip() or "this term"
    if _whole_statement(question):
        placed = _extreme_sentence(question)
        if placed is not None:
            return placed[0]
        return f"Write the statement for {term}."
    if style == "response":
        placed = _recall_sentence(question)
        if placed is not None:
            return placed[0]
        cloze = _cloze(question)
        if cloze:
            return cloze
        return f"Write the statement for {term}."
    cloze = _cloze(question)
    if cloze:
        return cloze
    count = len(question.blanks)
    if count <= 1:
        return f"Fill in the blank for {term}."
    return f"Fill in the {count} blanks for {term}."


def correct_text(question, style):
    if question.type == "identification" or style is None:
        return ", ".join(question.correct)
    if style == "choice" and question.choices and isinstance(question.choice_index, int):
        if 0 <= question.choice_index < len(question.choices):
            return question.choices[question.choice_index]
    if style == "response":
        return question.response_answer
    if style == "blank":
        return " | ".join(card_blanks(question))
    return " | ".join(question.blanks)


def format_user_blanks(values):
    return " | ".join(str(value).strip() for value in values)
