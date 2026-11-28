from __future__ import annotations
from pathlib import Path
from .classifier import Classifier, family_key, family_label, has_grouping_marker, normalize_filename
from .models import Plan, PlanItem
from .scanner import scan
from .safety import safe_folder_name

def collision_safe(destination: Path, claimed: set[Path]) -> Path:
    candidate, index = destination, 2
    while candidate.exists() or candidate in claimed:
        candidate = destination.with_name(f"{destination.stem} ({index}){destination.suffix}")
        index += 1
    claimed.add(candidate); return candidate

def build_plan(root: Path, classifier: Classifier, method: str = "smart", recursive: bool = False,
               threshold: int | None = None, exclude_spreadsheets: bool = False) -> Plan:
    plan, claimed = Plan(root, method), set()
    threshold = threshold if threshold is not None else int(classifier.rules.get("confidence_threshold", 70))
    scanned = scan(root, recursive, exclude_spreadsheets)
    eligible = [item for item in scanned if not item.skip_reason]
    family_counts: dict[str, int] = {}
    for item in eligible:
        key = family_key(item.path)
        if key: family_counts[key] = family_counts.get(key, 0) + 1
    for item in scanned:
        if item.skip_reason:
            plan.items.append(PlanItem(item.path, None, None, 0, "skipped", item.skip_reason)); continue
        category, confidence, reason = classifier.classify(item.path, method)
        key = family_key(item.path)
        # Explicit rules win. Otherwise a repeated normalized family wins over
        # extension fallback, allowing related files with different extensions
        # to share one destination folder.
        if method in {"smart", "similarity", "custom"} and (not category or confidence < threshold):
            if family_counts.get(key, 0) >= 2 and has_grouping_marker(item.path):
                category, confidence, reason = family_label(item.path), 100, "kelompok nama terkait"
            else:
                category, confidence, reason = classifier.extension_category(item.path), 100, "fallback ekstensi"
        folder = safe_folder_name(category or "Lainnya") or "Lainnya"
        dest = collision_safe(root / folder / item.path.name, claimed)
        plan.items.append(PlanItem(item.path, dest, category, confidence, "planned", reason))
    return plan

def similarity_groups(paths: list[Path], minimum: int = 85) -> list[list[Path]]:
    from rapidfuzz import fuzz
    groups: list[list[Path]] = []
    for path in paths:
        name = normalize_filename(path)
        for group in groups:
            if fuzz.token_set_ratio(name, normalize_filename(group[0])) >= minimum:
                group.append(path); break
        else: groups.append([path])
    return [g for g in groups if len(g) > 1]
