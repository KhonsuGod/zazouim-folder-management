from __future__ import annotations
from dataclasses import dataclass, field
from pathlib import Path
from typing import Literal

Mode = Literal["smart", "similarity", "extension", "date", "custom"]

@dataclass(frozen=True)
class ScanItem:
    path: Path
    size: int
    mtime: float
    skip_reason: str | None = None

@dataclass
class PlanItem:
    source: Path
    destination: Path | None
    classification: str | None
    confidence: int
    status: Literal["planned", "skipped", "conflict"]
    reason: str

@dataclass
class Plan:
    root: Path
    method: Mode
    items: list[PlanItem] = field(default_factory=list)
    @property
    def eligible(self) -> list[PlanItem]: return [x for x in self.items if x.status == "planned"]
    @property
    def skipped(self) -> list[PlanItem]: return [x for x in self.items if x.status != "planned"]
