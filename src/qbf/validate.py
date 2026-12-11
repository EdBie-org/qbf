"""The rules of QBF 1.0 (spec sections 2-5) as one check.

`check(bank)` returns problems as (where, message) pairs: "manifest",
"questions", or "question 12" (1-based). An empty list means the bank is
valid. Unknown fields are problems in a file of a version this program
fully knows, and ignored in a later minor version (spec section 5);
fields starting with "x-" are always ignored.
"""

from __future__ import annotations

from .container import KNOWN_MINOR, Bank, parse_version

TYPES = ("mcq", "msq", "true_false", "numeric", "short_answer", "long_answer")
WRITTEN = ("short_answer", "long_answer")
CHOICE = ("mcq", "msq")
DIFFICULTIES = ("easy", "medium", "hard")
VARIABLE_KINDS = ("int", "decimal", "choice", "name", "formula")

MANIFEST_FIELDS = {
    "format", "version", "title", "description", "language", "exam", "licence",
    "source", "generator", "created", "question_count",
}
QUESTION_FIELDS = {
    "type", "stem", "marks", "difficulty", "options", "answer", "tolerance_percent", "images",
    "tags", "topics", "editorial", "word_limit", "model_answer", "marking_scheme", "rubric",
    "variables", "constraints", "answer_formula", "answer_places",
}
OPTION_FIELDS = {"body", "correct", "image", "images"}

MAX_WORD_LIMIT = 2000


def count_words(text: str) -> int:
    """Words as spec 3.5 counts them: non-space runs with a letter or digit."""
    return sum(1 for token in text.split() if any(ch.isalnum() for ch in token))


def check(bank: Bank) -> list[tuple[str, str]]:
    problems: list[tuple[str, str]] = []
    try:
        _, minor = parse_version(bank.manifest.get("version"))
    except Exception as err:  # read() already refuses these; be safe when called directly
        return [("manifest", str(err))]
    strict = minor <= KNOWN_MINOR

    def unknown(where: str, obj: dict, known: set[str]) -> None:
        if not strict:
            return
        for name in obj:
            if name not in known and not name.startswith("x-"):
                problems.append((where, f"unknown field {name!r}"))

    _check_manifest(bank, problems, unknown)
    questions = bank.questions
    if not isinstance(questions, dict) or not isinstance(questions.get("questions"), list):
        problems.append(("questions", "questions.json must be an object with a \"questions\" list"))
        return problems
    unknown("questions", questions, {"format", "questions"})
    if "format" in questions and questions["format"] != "edbie.questions/v1":
        problems.append(("questions", "\"format\", when present, must be \"edbie.questions/v1\""))
    items = questions["questions"]
    if not items:
        problems.append(("questions", "there must be at least one question"))
    count = bank.manifest.get("question_count")
    if isinstance(count, int) and count != len(items):
        problems.append(("manifest", f"question_count is {count} but there are {len(items)} questions"))
    for index, question in enumerate(items, start=1):
        where = f"question {index}"
        if not isinstance(question, dict):
            problems.append((where, "must be an object"))
            continue
        for message in _check_question(question, bank.files, unknown, where):
            problems.append((where, message))
    return problems


def _check_manifest(bank: Bank, problems, unknown) -> None:
    manifest = bank.manifest
    unknown("manifest", manifest, MANIFEST_FIELDS)
    title = manifest.get("title")
    if not isinstance(title, str) or not 1 <= len(title.strip()) <= 200:
        problems.append(("manifest", "title must be 1-200 characters"))
    for name in ("description", "language", "exam", "licence", "created"):
        if name in manifest and not isinstance(manifest[name], str):
            problems.append(("manifest", f"{name} must be a string"))
    for name in ("source", "generator"):
        if name in manifest and not isinstance(manifest[name], dict):
            problems.append(("manifest", f"{name} must be an object"))
    count = manifest.get("question_count")
    if count is not None and (not isinstance(count, int) or isinstance(count, bool) or count < 1):
        problems.append(("manifest", "question_count must be a whole number of at least 1"))


def _whole(value, low: int, high: int | None = None) -> bool:
    if not isinstance(value, int) or isinstance(value, bool):
        return False
    return value >= low and (high is None or value <= high)


def _figure(name, files: dict[str, bytes]) -> bool:
    return isinstance(name, str) and (name in files or f"images/{name}" in files)


def _check_question(q: dict, files, unknown, where) -> list[str]:
    out: list[str] = []
    unknown(where, q, QUESTION_FIELDS)
    kind = q.get("type")
    if kind not in TYPES:
        return [f"type must be one of {', '.join(TYPES)}"]
    if not isinstance(q.get("stem"), str) or not q["stem"].strip():
        out.append("stem must be non-empty text")
    marks = q.get("marks")
    if not _whole(marks, 1):
        out.append("marks must be a whole number of at least 1")
    if "difficulty" in q and q["difficulty"] not in DIFFICULTIES:
        out.append("difficulty must be easy, medium or hard")

    options = q.get("options")
    if kind in CHOICE:
        if not isinstance(options, list) or len(options) < 2:
            out.append(f"{kind} needs at least two options")
        else:
            if len(options) > 26:
                out.append("at most 26 options")
            correct = 0
            for number, option in enumerate(options, start=1):
                if not isinstance(option, dict):
                    out.append(f"option {number} must be an object")
                    continue
                unknown(f"{where} option {number}", option, OPTION_FIELDS)
                figures = ([option["image"]] if "image" in option else []) + list(option.get("images") or [])
                body = option.get("body", "")
                if not isinstance(body, str) or (not body.strip() and not figures):
                    out.append(f"option {number} needs text or a figure")
                for name in figures:
                    if not _figure(name, files):
                        out.append(f"option {number} names a figure that is not in the file: {name!r}")
                if option.get("correct") is True:
                    correct += 1
            if kind == "mcq" and correct != 1:
                out.append("an mcq marks exactly one option correct")
            if kind == "msq" and correct < 1:
                out.append("an msq marks at least one option correct")
    elif options:
        out.append(f"{kind} takes no options")

    templated = bool(q.get("variables"))
    if kind == "true_false" and "answer" in q and not isinstance(q["answer"], bool):
        out.append("a true_false answer is true or false")
    if kind == "numeric":
        if templated:
            if "answer" in q:
                out.append("a templated numeric gives answer_formula, not answer")
            if not isinstance(q.get("answer_formula"), str):
                out.append("a templated numeric needs answer_formula")
        elif not isinstance(q.get("answer"), (int, float)) or isinstance(q.get("answer"), bool):
            out.append("a numeric question needs a number as answer")
    if kind not in ("numeric", "true_false") and "answer" in q:
        out.append(f"{kind} takes no answer field")
    if "tolerance_percent" in q:
        tolerance = q["tolerance_percent"]
        if kind != "numeric":
            out.append("tolerance_percent is for numeric questions")
        elif not isinstance(tolerance, (int, float)) or isinstance(tolerance, bool) or not 0 <= tolerance <= 100:
            out.append("tolerance_percent must be 0-100")

    images = q.get("images", [])
    if not isinstance(images, list) or len(images) > 4:
        out.append("images is a list of at most four figures")
    else:
        for name in images:
            if not _figure(name, files):
                out.append(f"names a figure that is not in the file: {name!r}")

    tags = q.get("tags", [])
    if not isinstance(tags, list) or len(tags) > 24 or any(
        not isinstance(tag, str) or not tag.strip() or len(tag) > 48 for tag in tags
    ):
        out.append("tags is a list of at most 24 labels of 1-48 characters")
    topics = q.get("topics", [])
    if not isinstance(topics, list) or len(topics) > 8:
        out.append("topics is a list of at most eight paths")
    else:
        for path in topics:
            names = [name.strip() for name in path.split(">")] if isinstance(path, str) else []
            if not 1 <= len(names) <= 4 or any(not name or len(name) > 200 for name in names):
                out.append(f"topic {path!r} must be 1-4 names joined by '>'")

    if "editorial" in q and (not isinstance(q["editorial"], str) or len(q["editorial"]) > 20_000):
        out.append("editorial is text of at most 20,000 characters")

    for name in ("word_limit", "model_answer", "marking_scheme", "rubric"):
        if name in q and kind not in WRITTEN:
            out.append(f"{name} is for short_answer and long_answer only")
    if "word_limit" in q and kind in WRITTEN and not _whole(q["word_limit"], 1, MAX_WORD_LIMIT):
        out.append("word_limit must be a whole number from 1 to 2000")
    if "model_answer" in q and (not isinstance(q["model_answer"], str) or len(q["model_answer"]) > 8000):
        out.append("model_answer is text of at most 8,000 characters")
    if "rubric" in q and "marking_scheme" in q:
        out.append("give a rubric or a marking_scheme, not both")
    scheme = q.get("marking_scheme")
    if scheme is not None and kind in WRITTEN:
        if not isinstance(scheme, list) or not 1 <= len(scheme) <= 10:
            out.append("marking_scheme is a list of 1-10 points")
        else:
            points = [p for p in scheme if isinstance(p, dict) and _whole(p.get("marks"), 1)
                      and isinstance(p.get("text"), str) and p["text"].strip()]
            if len(points) != len(scheme):
                out.append("each marking_scheme point is { marks (whole, at least 1), text }")
            elif _whole(marks, 1) and sum(p["marks"] for p in points) != marks:
                out.append("marking_scheme points must add up to the question's marks")
    if "rubric" in q and kind in WRITTEN:
        out.extend(_check_rubric(q["rubric"]))

    if templated:
        variables = q["variables"]
        if not isinstance(variables, list) or len(variables) > 12 or any(
            not isinstance(v, dict) or not isinstance(v.get("name"), str) or v.get("kind") not in VARIABLE_KINDS
            for v in variables
        ):
            out.append("variables is a list of at most 12 { name, kind } definitions")
    if "answer_places" in q and not _whole(q["answer_places"], 0, 6):
        out.append("answer_places must be 0-6")
    return out


def _check_rubric(rubric) -> list[str]:
    if not isinstance(rubric, dict) or not isinstance(rubric.get("criteria"), list):
        return ["rubric must be { criteria, rules }"]
    out: list[str] = []
    criteria = rubric["criteria"]
    if not 1 <= len(criteria) <= 10:
        out.append("a rubric has 1-10 criteria")
    keys: dict[str, str] = {}
    for criterion in criteria:
        if not isinstance(criterion, dict):
            out.append("each criterion must be an object")
            continue
        key = criterion.get("key")
        if not isinstance(key, str) or not key.strip() or len(key) > 64:
            out.append("criterion keys are non-blank, at most 64 characters")
            continue
        if key in keys:
            out.append(f"criterion key {key!r} appears twice")
        if not isinstance(criterion.get("label"), str) or not criterion["label"].strip():
            out.append(f"criterion {key!r} needs a label")
        if not _whole(criterion.get("marks"), 0, 1000):
            out.append(f"criterion {key!r} marks must be 0-1000")
        config = criterion.get("config")
        kind = config.get("kind") if isinstance(config, dict) else None
        keys[key] = kind
        if kind == "noul":
            if not isinstance(config.get("statement"), str) or not config["statement"].strip():
                out.append(f"criterion {key!r} needs a statement")
        elif kind == "score":
            levels = config.get("levels")
            if not isinstance(levels, list) or not 2 <= len(levels) <= 10:
                out.append(f"criterion {key!r} needs 2-10 levels")
        elif kind == "choice":
            choices = config.get("options")
            if not isinstance(choices, list) or len(choices) < 2:
                out.append(f"criterion {key!r} needs at least two options")
        else:
            out.append(f"criterion {key!r} config kind must be noul, score or choice")
    rules = rubric.get("rules", [])
    if not isinstance(rules, list) or len(rules) > 8:
        return out + ["rules is a list of at most eight rules"]
    seen = {"sum": 0, "word_limit": 0}
    for rule in rules:
        name = rule.get("rule") if isinstance(rule, dict) else None
        if name == "sum":
            seen["sum"] += 1
            of = rule.get("of")
            if not isinstance(of, list) or not of or any(key not in keys for key in of) or len(set(of)) != len(of):
                out.append("a sum rule lists known criteria, each once")
        elif name == "cap":
            when = rule.get("when")
            if not isinstance(when, dict) or when.get("criterion") not in keys or "equals" not in when:
                out.append("a cap rule names a known criterion and a value")
            if not _whole(rule.get("max"), 0, 1000):
                out.append("a cap rule's max must be 0-1000")
        elif name == "route_review":
            threshold = rule.get("threshold")
            if not isinstance(threshold, (int, float)) or isinstance(threshold, bool) or not 0 <= threshold <= 1:
                out.append("a route_review threshold must be 0-1")
        elif name == "word_limit":
            seen["word_limit"] += 1
            every, deduct, most = rule.get("every"), rule.get("deduct"), rule.get("max")
            if not (_whole(every, 1, MAX_WORD_LIMIT) and _whole(deduct, 1, 1000) and _whole(most, 1, 1000)
                    and most >= deduct):
                out.append("a word_limit rule needs every 1-2000, deduct and max whole, max >= deduct")
        else:
            out.append(f"unknown rule {name!r}")
    if seen["sum"] > 1:
        out.append("at most one sum rule")
    if seen["word_limit"] > 1:
        out.append("at most one word_limit rule")
    return out
