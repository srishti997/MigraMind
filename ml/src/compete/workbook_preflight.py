"""Fictional workbook preflight. This does not sandbox an Excel parser."""
import io
import zipfile


def preflight_xlsx(source: bytes, *, max_input: int, max_members: int, max_expanded: int, max_member: int):
    if not isinstance(source, bytes) or not source or min(max_input, max_members, max_expanded, max_member) < 1 or len(source) > max_input:
        raise ValueError("invalid workbook input")
    actual_total = 0
    try:
        with zipfile.ZipFile(io.BytesIO(source)) as z:
            if len(z.infolist()) > max_members:
                raise ValueError("too many workbook members")
            for item in z.infolist():
                if item.flag_bits & 1 or item.file_size > max_member:
                    raise ValueError("unsupported workbook member")
                count = 0
                with z.open(item) as f:
                    while True:
                        chunk = f.read(min(65536, max_member - count + 1))
                        if not chunk:
                            break
                        count += len(chunk)
                        actual_total += len(chunk)
                        if count > max_member or actual_total > max_expanded:
                            raise ValueError("workbook expansion exceeds limit")
    except (zipfile.BadZipFile, RuntimeError, OSError, EOFError):
        raise ValueError("invalid workbook") from None
    return {"members": len(z.infolist()), "expanded_bytes": actual_total}