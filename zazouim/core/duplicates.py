from __future__ import annotations
from collections import defaultdict
from pathlib import Path
from .organizer import sha256

def find_duplicates(files: list[Path]) -> dict[str, list[Path]]:
    by_size: dict[int, list[Path]] = defaultdict(list)
    for file in files:
        try: by_size[file.stat().st_size].append(file)
        except OSError: pass
    result: dict[str, list[Path]] = {}
    for candidates in by_size.values():
        if len(candidates) > 1:
            by_hash: dict[str, list[Path]] = defaultdict(list)
            for file in candidates:
                try: by_hash[sha256(file)].append(file)
                except OSError: pass
            result.update({h: p for h,p in by_hash.items() if len(p)>1})
    return result
