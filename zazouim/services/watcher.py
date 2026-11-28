from __future__ import annotations
from pathlib import Path
from threading import Lock, Timer
from watchdog.events import FileSystemEventHandler
from watchdog.observers import Observer

class SafeWatch(FileSystemEventHandler):
    def __init__(self, target: Path, callback, debounce: float = 5.0): self.target,self.callback,self.debounce,self.timer,self.lock=target,callback,debounce,None,Lock()
    def on_created(self, event):
        if not event.is_directory: self._queue(Path(event.src_path))
    def on_moved(self, event):
        if not event.is_directory: self._queue(Path(event.dest_path))
    def _queue(self, path: Path):
        if path.parent != self.target or path.name.startswith("~$"): return
        with self.lock:
            if self.timer: self.timer.cancel()
            self.timer = Timer(self.debounce, lambda: self.callback(path) if path.exists() else None); self.timer.start()

def start_watch(target: Path, callback, debounce: float = 5.0) -> Observer:
    observer=Observer(); observer.schedule(SafeWatch(target,callback,debounce),str(target),recursive=False); observer.start(); return observer
