from __future__ import annotations
import re
from pathlib import Path
from rapidfuzz import fuzz

NOISE = re.compile(r"\(\d+\)|\b(?:copy|salinan|rev(?:ision)?|revision|versi|v)\s*\d+\b|\b(?:machine|mesin|line|unit|mc|m)\s*[-_ ]?\d+[a-z]?\b|\b(?:jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|jun(?:e)?|jul(?:y)?|aug(?:ust)?|sep(?:tember)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?|januari|februari|maret|april|mei|juni|juli|agustus|september|oktober|november|desember)\b|\b20\d{2}\b", re.I)
TOKEN = re.compile(r"[\W_]+", re.UNICODE)

def normalize_filename(value: str | Path) -> str:
    stem = Path(value).stem if isinstance(value, Path) else Path(value).stem
    stem = re.sub(r"[_-]+", " ", stem.casefold())
    stem = NOISE.sub(" ", stem)
    return " ".join(x for x in TOKEN.split(stem) if x and not x.isdigit())

def family_key(value: str | Path) -> str:
    """Stable grouping key, independent of extension and volatile suffixes."""
    return normalize_filename(value)

def family_label(value: str | Path) -> str | None:
    key = family_key(value)
    if not key: return None
    return " ".join(part.capitalize() for part in key.split())

def has_grouping_marker(value: str | Path) -> bool:
    """Whether normalization removed a volatile identifier from this name."""
    stem = Path(value).stem if isinstance(value, Path) else Path(value).stem
    # Digits are sufficient evidence of a revision/date/machine/download
    # variant; separators are intentionally ignored so random.pdf/random.xlsx
    # still use extension fallback rather than a filename folder.
    return bool(re.search(r"\d", stem) or NOISE.search(stem))

class Classifier:
    def __init__(self, rules: dict): self.rules = rules
    def classify(self, path: Path, mode: str = "smart") -> tuple[str | None, int, str]:
        if mode == "extension":
            for category, exts in self.rules.get("extension_categories", {}).items():
                if path.suffix.casefold() in {x.casefold() for x in exts}: return category, 100, "kategori ekstensi"
            return self.extension_category(path), 100, "ekstensi lain"
        if mode == "date":
            from datetime import datetime
            return datetime.fromtimestamp(path.stat().st_mtime).strftime("%Y/%m"), 100, "tanggal modifikasi"
        name = normalize_filename(path)
        ranked: list[tuple[int, int, str]] = []
        for r in self.rules.get("categories", []):
            for kw in r.get("keywords", []):
                key = normalize_filename(kw)
                if key and key in name: ranked.append((100, int(r.get("priority", 0)), r["name"]))
                elif mode in {"smart", "similarity"} and key:
                    score = int(fuzz.token_set_ratio(name, key))
                    if score >= 82: ranked.append((score, int(r.get("priority", 0)), r["name"]))
        if not ranked: return None, 0, "tidak cukup yakin"
        score, _, category = max(ranked)
        return category, score, "aturan kata kunci" if score == 100 else "kemiripan nama"

    def extension_category(self, path: Path) -> str:
        suffix = path.suffix.casefold()
        for category, extensions in self.rules.get("extension_categories", {}).items():
            if suffix in {str(ext).casefold() for ext in extensions}:
                return str(category)
        return "Lainnya"
