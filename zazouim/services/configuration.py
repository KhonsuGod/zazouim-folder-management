from __future__ import annotations
import json, os, sys
from pathlib import Path

def app_directory() -> Path:
    root = Path(os.getenv("LOCALAPPDATA", Path.home() / ".local")) / "ZAZOUIM"
    root.mkdir(parents=True, exist_ok=True); return root

class Configuration:
    def __init__(self, app_dir: Path | None = None):
        self.app_dir = app_dir or app_directory(); self.path = self.app_dir / "config.json"
        bundle_root = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parents[2]))
        self.default_path = bundle_root / "config" / "default_rules.json"
    def load(self) -> dict:
        base = json.loads(self.default_path.read_text(encoding="utf-8"))
        if self.path.exists(): base.update(json.loads(self.path.read_text(encoding="utf-8")))
        return base
    def save(self, value: dict) -> None: self.path.write_text(json.dumps(value,indent=2,ensure_ascii=False),encoding="utf-8")
