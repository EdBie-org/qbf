"""Questions from the places banks live: .qbf files, questions.json
files, and folders holding either. Used by the tools in tools/."""

from __future__ import annotations

import json
from pathlib import Path

from .container import read


def load_questions(paths) -> list[dict]:
    """Every question in the given .qbf files, questions.json files and folders."""
    questions: list[dict] = []
    for raw in paths:
        path = Path(raw)
        if path.is_dir():
            found = sorted(path.rglob("*.qbf")) + sorted(path.rglob("questions.json"))
            questions.extend(load_questions(found))
        elif path.suffix == ".qbf":
            questions.extend(read(path).questions.get("questions", []))
        else:
            questions.extend(json.loads(path.read_text("utf-8")).get("questions", []))
    return questions
