from __future__ import annotations
from pathlib import Path
from .models import ScanItem
from .safety import should_skip_file

def scan(directory: Path, recursive: bool = False, exclude_spreadsheets: bool = False) -> list[ScanItem]:
    iterator = directory.rglob("*") if recursive else directory.iterdir()
    out: list[ScanItem] = []
    for path in iterator:
        try:
            if not path.is_file(): continue
            st = path.stat()
            out.append(ScanItem(path, st.st_size, st.st_mtime, should_skip_file(path, exclude_spreadsheets)))
        except OSError as exc:
            out.append(ScanItem(path, 0, 0, f"tidak dapat diakses: {exc}"))
    return out
