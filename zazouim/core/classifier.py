from __future__ import annotations
import re
from pathlib import Path
from rapidfuzz import fuzz

NOISE = re.compile(r"\(\d+\)|\b(?:copy|salinan|rev(?:ision)?|v)\s*\d+\b|\b(?:jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|jun(?:e)?|jul(?:y)?|aug(?:ust)?|sep(?:tember)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?|januari|februari|maret|april|mei|juni|juli|agustus|september|oktober|november|desember)\b|\b20\d{2}\b", re.I)
TOKEN = re.compile(r"[\W_]+", re.UNICODE)

def normalize_filename(value: str | Path) -> str:
    stem = Path(value).stem if isinstance(value, Path) else Path(value).stem
    stem = re.sub(r"[_-]+", " ", stem.casefold())
    stem = NOISE.sub(" ", stem)
    return " ".join(x for x in TOKEN.split(stem) if x and not x.isdigit())

class Classifier:
    def __init__(self, rules: dict): self.rules = rules
    def classify(self, path: Path, mode: str = "smart") -> tuple[str | None, int, str]:
        if mode == "extension":
            for category, exts in self.rules.get("extension_categories", {}).items():
                if path.suffix.casefold() in {x.casefold() for x in exts}: return category, 100, "kategori ekstensi"
            return "Others", 100, "ekstensi lain"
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
