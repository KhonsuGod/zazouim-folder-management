from __future__ import annotations
import hashlib, os, shutil
from dataclasses import dataclass
from pathlib import Path
from typing import Callable
from .models import Plan
from .operation_control import OperationControl, OperationCancelled
from .transactions import Journal

def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""): h.update(block)
    return h.hexdigest()

@dataclass
class Result: moved: int = 0; skipped: int = 0; failed: int = 0; cancelled: bool = False; batch_id: str | None = None

class Organizer:
    def __init__(self, journal: Journal): self.journal = journal
    def execute(self, plan: Plan, control: OperationControl | None = None, callback: Callable[[int, int, str], None] | None = None) -> Result:
        control, result = control or OperationControl(), Result(skipped=len(plan.skipped))
        batch = result.batch_id = self.journal.begin(plan.root, plan.method)
        for index, item in enumerate(plan.eligible, 1):
            try:
                control.checkpoint()
                assert item.destination
                if not item.source.exists() or item.destination.exists(): result.skipped += 1; continue
                created: list[Path] = []
                if not item.destination.parent.exists(): item.destination.parent.mkdir(parents=True); created.append(item.destination.parent)
                digest = sha256(item.source)
                move_id = self.journal.intent(batch, item.source, item.destination, item.source.stat().st_size, digest, created)
                try:
                    # shutil.move uses rename same-volume; copy+remove only occurs after successful copy cross-volume.
                    shutil.move(str(item.source), str(item.destination))
                    if sha256(item.destination) != digest: raise OSError("verifikasi SHA-256 gagal")
                    self.journal.finish_move(move_id, "completed"); result.moved += 1
                except Exception as exc:
                    self.journal.finish_move(move_id, "failed", str(exc)); result.failed += 1
                if callback: callback(index, len(plan.eligible), item.source.name)
            except OperationCancelled:
                result.cancelled = True; break
            except Exception:
                result.failed += 1
        self.journal.finish_batch(batch, "cancelled" if result.cancelled else "completed")
        return result
    def undo(self) -> Result:
        batch = self.journal.latest("completed")
        if not batch: return Result()
        result = Result(batch_id=batch["id"])
        for move in self.journal.moves(batch["id"]):
            src, dst = Path(move["source"]), Path(move["destination"])
            if not dst.exists() or src.exists(): result.skipped += 1; continue
            try: shutil.move(str(dst), str(src)); result.moved += 1
            except OSError: result.failed += 1
        self.journal.finish_batch(batch["id"], "undone" if not result.failed else "recovery-required")
        return result
    def redo(self) -> Result:
        batch = self.journal.latest("undone")
        if not batch: return Result()
        result = Result(batch_id=batch["id"])
        for move in reversed(self.journal.moves(batch["id"])):
            src, dst = Path(move["source"]), Path(move["destination"])
            if not src.exists() or dst.exists(): result.skipped += 1; continue
            try: dst.parent.mkdir(parents=True, exist_ok=True); shutil.move(str(src), str(dst)); result.moved += 1
            except OSError: result.failed += 1
        self.journal.finish_batch(batch["id"], "completed" if not result.failed else "recovery-required")
        return result
