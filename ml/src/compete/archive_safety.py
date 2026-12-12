"""Validate synthetic ZIP fixtures only; this module never extracts files.

A separate approved workflow must establish input identity and protected storage.
"""
from __future__ import annotations

import re
import stat
import zipfile
from pathlib import PurePosixPath


def validate_zip(archive: zipfile.ZipFile, *, max_files: int, max_bytes: int) -> list[str]:
    if max_files < 1 or max_bytes < 1:
        raise ValueError("invalid limits")
    entries = archive.infolist()
    if len(entries) > max_files:
        raise ValueError("entry count exceeds limit")
    total = 0
    names: set[str] = set()
    for item in entries:
        name = item.orig_filename
        path = PurePosixPath(name)
        parts = path.parts
        if (not name or "\\" in name or name.startswith("/") or
                re.match(r"^[A-Za-z]:", name) or
                any(part in {".", ".."} for part in name.split("/")) or
                any(":" in part or part.rstrip(" .") != part for part in parts)):
            raise ValueError("unsafe member path")
        for part in parts:
            base = part.split(".", 1)[0].upper()
            if base in {"CON", "PRN", "AUX", "NUL"} or re.fullmatch(r"(COM|LPT)[1-9]", base):
                raise ValueError("reserved Windows member name")
        normalized = "/".join(parts).casefold()
        if normalized in names:
            raise ValueError("duplicate member path")
        names.add(normalized)
        mode = item.external_attr >> 16
        if stat.S_ISLNK(mode) or (mode and stat.S_IFMT(mode) not in (0, stat.S_IFREG, stat.S_IFDIR)):
            raise ValueError("unsupported member type")
        if item.flag_bits & 1:
            raise ValueError("encrypted archive member")
        total += item.file_size
        if total > max_bytes:
            raise ValueError("uncompressed size exceeds limit")
    bad = archive.testzip()
    if bad is not None:
        raise ValueError("archive integrity check failed")
    return sorted(item.filename for item in entries)