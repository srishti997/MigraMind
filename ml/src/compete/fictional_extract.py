"""In-memory fictional archive extraction; never writes to the filesystem."""
from __future__ import annotations
import io
import re
import stat
import zipfile

def extract_fictional(source: bytes, *, max_files: int, max_member_bytes: int, max_total_bytes: int) -> dict[str, bytes]:
    if not isinstance(source, bytes) or not source or min(max_files, max_member_bytes, max_total_bytes) < 1:
        raise ValueError("invalid archive or limits")
    result = {}
    names = set()
    total = 0
    try:
        with zipfile.ZipFile(io.BytesIO(source)) as z:
            entries = z.infolist()
            if len(entries) > max_files:
                raise ValueError("too many members")
            for item in entries:
                name = item.orig_filename
                parts = name.split("/")
                if (not name or name.startswith("/") or chr(92) in name or
                    any(not p or p in (".", "..") or ":" in p or p.rstrip(" .") != p for p in parts)):
                    raise ValueError("unsafe member path")
                for part in parts:
                    base = part.split(".", 1)[0].upper()
                    if base in {"CON", "PRN", "AUX", "NUL"} or re.fullmatch(r"(COM|LPT)[1-9]", base):
                        raise ValueError("reserved name")
                key = name.casefold()
                if key in names:
                    raise ValueError("duplicate member")
                names.add(key)
                mode = item.external_attr >> 16
                if item.is_dir() or stat.S_ISLNK(mode) or (mode and stat.S_IFMT(mode) not in (0, stat.S_IFREG)):
                    raise ValueError("unsupported member")
                if item.flag_bits & 1 or item.file_size > max_member_bytes:
                    raise ValueError("encrypted or oversized member")
                chunks = []
                count = 0
                with z.open(item) as entry:
                    while True:
                        chunk = entry.read(min(65536, max_member_bytes - count + 1))
                        if not chunk:
                            break
                        count += len(chunk)
                        total += len(chunk)
                        if count > max_member_bytes or total > max_total_bytes:
                            raise ValueError("extraction exceeds limits")
                        chunks.append(chunk)
                result[name] = b"".join(chunks)
    except (zipfile.BadZipFile, RuntimeError, OSError, EOFError):
        raise ValueError("invalid archive") from None
    return result