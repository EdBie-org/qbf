"""The `qbf` command: validate, inspect, pack, unpack and convert banks."""

from __future__ import annotations

import argparse
import collections
import datetime
import io
import json
import sys
import zipfile
from pathlib import Path

from . import __version__
from .container import QbfError, read, safe_name, write
from .validate import check

GENERATOR = {"name": "qbf", "version": __version__}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="qbf", description="Question Bank Format tools.")
    parser.add_argument("--version", action="version", version=f"qbf {__version__}")
    commands = parser.add_subparsers(dest="command", required=True)

    p = commands.add_parser("validate", help="check .qbf files against the spec")
    p.add_argument("files", nargs="+", type=Path)

    p = commands.add_parser("info", help="summarise a .qbf file")
    p.add_argument("file", type=Path)

    p = commands.add_parser("unpack", help="extract a .qbf file into a folder")
    p.add_argument("file", type=Path)
    p.add_argument("-d", "--dir", type=Path, required=True)

    p = commands.add_parser("pack", help="build a .qbf file from a folder")
    p.add_argument("dir", type=Path, help="holds questions.json, images/, and manifest.json or --title")
    p.add_argument("-o", "--output", type=Path, required=True)
    _manifest_options(p)

    p = commands.add_parser(
        "convert", help="turn a questions.json zip or folder (edbie.questions/v1) into a .qbf file"
    )
    p.add_argument("source", type=Path)
    p.add_argument("-o", "--output", type=Path, required=True)
    _manifest_options(p)

    args = parser.parse_args(argv)
    try:
        return COMMANDS[args.command](args)
    except QbfError as err:
        print(f"qbf: {err}", file=sys.stderr)
        return 2


def _manifest_options(p: argparse.ArgumentParser) -> None:
    p.add_argument("--title", help="bank title (required without manifest.json)")
    p.add_argument("--description")
    p.add_argument("--language")
    p.add_argument("--exam")
    p.add_argument("--licence")
    p.add_argument("--force", action="store_true", help="write even if the bank has problems")


def cmd_validate(args) -> int:
    failed = False
    for path in args.files:
        try:
            bank = read(path)
        except QbfError as err:
            print(f"{path}: {err}")
            failed = True
            continue
        for note in bank.notes:
            print(f"{path}: note: {note}")
        problems = check(bank)
        if problems:
            failed = True
            for where, message in problems:
                print(f"{path}: {where}: {message}")
        else:
            count = len(bank.questions.get("questions", []))
            print(f"{path}: valid QBF {bank.manifest['version']}, {count} questions")
    return 1 if failed else 0


def cmd_info(args) -> int:
    bank = read(args.file)
    manifest, questions = bank.manifest, bank.questions.get("questions", [])
    print(f"{manifest.get('title')}  (QBF {manifest.get('version')})")
    for name in ("exam", "language", "licence", "created"):
        if manifest.get(name):
            print(f"  {name}: {manifest[name]}")
    kinds = collections.Counter(q.get("type") for q in questions if isinstance(q, dict))
    marks = sum(q.get("marks", 0) for q in questions if isinstance(q, dict) and isinstance(q.get("marks"), int))
    print(f"  {len(questions)} questions, {marks} marks: " + ", ".join(f"{k} {v}" for k, v in sorted(kinds.items())))
    print(f"  {len(bank.files)} other entries")
    return 0


def cmd_unpack(args) -> int:
    bank = read(args.file)
    root = args.dir
    root.mkdir(parents=True, exist_ok=True)
    (root / "manifest.json").write_text(json.dumps(bank.manifest, ensure_ascii=False, indent=2) + "\n", "utf-8")
    (root / "questions.json").write_text(json.dumps(bank.questions, ensure_ascii=False, indent=2) + "\n", "utf-8")
    for name, content in bank.files.items():
        target = root / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(content)
    print(f"unpacked {len(bank.files) + 2} entries into {root}")
    return 0


def cmd_pack(args) -> int:
    root = args.dir
    questions = json.loads((root / "questions.json").read_text("utf-8"))
    manifest_path = root / "manifest.json"
    base = json.loads(manifest_path.read_text("utf-8")) if manifest_path.exists() else {}
    files = {}
    for path in sorted(root.rglob("*")):
        name = path.relative_to(root).as_posix()
        if path.is_file() and name not in ("questions.json", "manifest.json", "mimetype"):
            files[name] = path.read_bytes()
    return _write(args, base, questions, files)


def cmd_convert(args) -> int:
    source = args.source
    files: dict[str, bytes] = {}
    if source.is_dir():
        for path in sorted(source.rglob("*")):
            if path.is_file():
                files[path.relative_to(source).as_posix()] = path.read_bytes()
    else:
        with zipfile.ZipFile(source) as archive:
            for entry in archive.infolist():
                if not entry.is_dir():
                    if not safe_name(entry.filename):
                        raise QbfError(f"unsafe entry name {entry.filename!r}")
                    files[entry.filename] = archive.read(entry)
    raw = files.pop("questions.json", None)
    if raw is None:
        raise QbfError("no questions.json at the top of the source")
    questions = json.loads(raw.decode("utf-8"))
    files.pop("manifest.json", None)
    files.pop("mimetype", None)
    return _write(args, {}, questions, files)


def _write(args, base: dict, questions: dict, files: dict[str, bytes]) -> int:
    manifest = {k: v for k, v in base.items() if k not in ("format", "version")}
    for name in ("title", "description", "language", "exam", "licence"):
        value = getattr(args, name)
        if value:
            manifest[name] = value
    if not manifest.get("title"):
        raise QbfError("a title is needed: pass --title or add manifest.json")
    manifest.setdefault("generator", GENERATOR)
    manifest["created"] = datetime.datetime.now(datetime.timezone.utc).replace(microsecond=0).isoformat()
    manifest["question_count"] = len(questions.get("questions", [])) if isinstance(questions, dict) else 0
    buffer = io.BytesIO()
    write(buffer, manifest, questions, files)
    problems = check(read(buffer.getvalue()))
    for where, message in problems:
        print(f"{where}: {message}", file=sys.stderr)
    if problems and not args.force:
        print(f"qbf: not written: {len(problems)} problems (use --force to write anyway)", file=sys.stderr)
        return 1
    args.output.write_bytes(buffer.getvalue())
    print(f"wrote {args.output} ({manifest['question_count']} questions)")
    return 0


COMMANDS = {
    "validate": cmd_validate,
    "info": cmd_info,
    "unpack": cmd_unpack,
    "pack": cmd_pack,
    "convert": cmd_convert,
}

if __name__ == "__main__":
    sys.exit(main())
