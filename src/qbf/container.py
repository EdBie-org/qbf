"""Reading and writing the QBF container (spec section 1).

Standard library only. Reading treats the file as untrusted: entry names
are checked, and sizes are bounded while reading, never trusting what
the archive declares (spec section 6).
"""

from __future__ import annotations

import io
import json
import zipfile
from dataclasses import dataclass, field
from pathlib import PurePosixPath

MEDIA_TYPE = "application/vnd.qbf+zip"
FORMAT = "qbf"
VERSION = "1.0"
KNOWN_MAJOR = 1
KNOWN_MINOR = 0

# Bounds for reading (spec section 6). Generous for real banks.
MAX_ENTRIES = 20_000
MAX_ENTRY_BYTES = 64 * 1024 * 1024
MAX_TOTAL_BYTES = 1024 * 1024 * 1024


class QbfError(Exception):
    """The file is not a QBF file this program can read."""


@dataclass
class Bank:
    """One bank: its manifest, its questions file, and its other entries."""

    manifest: dict
    questions: dict
    files: dict[str, bytes] = field(default_factory=dict)
    notes: list[str] = field(default_factory=list)


def safe_name(name: str) -> bool:
    """Whether an entry name follows spec section 1.3."""
    if not name or name.startswith("/") or "\\" in name or "\x00" in name:
        return False
    parts = PurePosixPath(name).parts
    return ".." not in parts and not name.endswith("/")


def parse_version(version: object) -> tuple[int, int]:
    if not isinstance(version, str):
        raise QbfError("manifest version must be a string like \"1.0\"")
    major, dot, minor = version.partition(".")
    if not dot or not major.isdigit() or not minor.isdigit():
        raise QbfError(f"manifest version {version!r} is not MAJOR.MINOR")
    return int(major), int(minor)


def write(path, manifest: dict, questions: dict, files: dict[str, bytes] | None = None) -> None:
    """Write a QBF file. `files` maps entry names (such as images/q1.png) to bytes."""
    files = files or {}
    for name in files:
        if not safe_name(name) or name in ("mimetype", "manifest.json", "questions.json"):
            raise QbfError(f"cannot store an entry named {name!r}")
    manifest = {"format": FORMAT, "version": VERSION, **manifest}
    with zipfile.ZipFile(path, "w") as archive:
        # Spec 1.1: first, stored, no extra field, no line break.
        info = zipfile.ZipInfo("mimetype", date_time=(1980, 1, 1, 0, 0, 0))
        info.compress_type = zipfile.ZIP_STORED
        info.extra = b""
        archive.writestr(info, MEDIA_TYPE.encode("ascii"))
        deflated = zipfile.ZIP_DEFLATED
        archive.writestr("manifest.json", _json(manifest), compress_type=deflated)
        archive.writestr("questions.json", _json(questions), compress_type=deflated)
        for name in sorted(files):
            archive.writestr(name, files[name], compress_type=deflated)


def read(source) -> Bank:
    """Read a QBF file from a path, bytes, or a binary file object."""
    if isinstance(source, (bytes, bytearray)):
        source = io.BytesIO(source)
    try:
        archive = zipfile.ZipFile(source)
    except zipfile.BadZipFile as err:
        raise QbfError("not a ZIP archive, so not a QBF file") from err
    with archive:
        entries = archive.infolist()
        if not entries:
            raise QbfError("the archive is empty")
        if len(entries) > MAX_ENTRIES:
            raise QbfError(f"more than {MAX_ENTRIES} entries")
        first = entries[0]
        if first.filename != "mimetype" or first.compress_type != zipfile.ZIP_STORED:
            raise QbfError("the first entry must be a stored 'mimetype' (spec 1.1)")
        names = set()
        total = 0
        data: dict[str, bytes] = {}
        for entry in entries:
            if entry.is_dir():
                continue
            if not safe_name(entry.filename):
                raise QbfError(f"unsafe entry name {entry.filename!r} (spec 1.3)")
            if entry.filename in names:
                raise QbfError(f"entry {entry.filename!r} appears twice")
            if entry.flag_bits & 0x1:
                raise QbfError("encrypted entries are not allowed")
            if entry.compress_type not in (zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED):
                raise QbfError(f"entry {entry.filename!r} uses an unsupported compression method")
            names.add(entry.filename)
            content = _read_bounded(archive, entry)
            total += len(content)
            if total > MAX_TOTAL_BYTES:
                raise QbfError("the archive unpacks to more than 1 GiB")
            data[entry.filename] = content
    if data.pop("mimetype") != MEDIA_TYPE.encode("ascii"):
        raise QbfError(f"'mimetype' must contain exactly {MEDIA_TYPE}")
    manifest = _load(data.pop("manifest.json", None), "manifest.json")
    questions = _load(data.pop("questions.json", None), "questions.json")
    if not isinstance(manifest, dict) or manifest.get("format") != FORMAT:
        raise QbfError("manifest.json must be an object with \"format\": \"qbf\"")
    major, minor = parse_version(manifest.get("version"))
    notes = []
    if major != KNOWN_MAJOR:
        raise QbfError(f"QBF {major}.x is not supported; this program reads {KNOWN_MAJOR}.x")
    if minor > KNOWN_MINOR:
        notes.append(
            f"written for QBF {major}.{minor}; this program knows {KNOWN_MAJOR}.{KNOWN_MINOR}, "
            "so fields added since are ignored"
        )
    return Bank(manifest=manifest, questions=questions, files=data, notes=notes)


def _read_bounded(archive: zipfile.ZipFile, entry: zipfile.ZipInfo) -> bytes:
    with archive.open(entry) as stream:
        content = stream.read(MAX_ENTRY_BYTES + 1)
    if len(content) > MAX_ENTRY_BYTES:
        raise QbfError(f"entry {entry.filename!r} is larger than {MAX_ENTRY_BYTES} bytes")
    return content


def _load(raw: bytes | None, name: str):
    if raw is None:
        raise QbfError(f"{name} is missing")
    if raw.startswith(b"\xef\xbb\xbf"):
        raise QbfError(f"{name} must not start with a byte order mark (spec 1.4)")
    try:
        return json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as err:
        raise QbfError(f"{name} is not UTF-8 JSON: {err}") from err


def _json(value) -> bytes:
    return (json.dumps(value, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
