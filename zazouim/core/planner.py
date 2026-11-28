from __future__ import annotations
from pathlib import Path
from .classifier import Classifier, normalize_filename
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
    for item in scan(root, recursive, exclude_spreadsheets):
        if item.skip_reason:
            plan.items.append(PlanItem(item.path, None, None, 0, "skipped", item.skip_reason)); continue
        category, confidence, reason = classifier.classify(item.path, method)
        folder = safe_folder_name(category or "")
        if not folder or confidence < threshold and method in {"smart", "similarity", "custom"}:
            plan.items.append(PlanItem(item.path, None, category, confidence, "skipped", reason)); continue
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
