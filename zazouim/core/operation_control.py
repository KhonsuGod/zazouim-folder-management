from __future__ import annotations
from threading import Event

class OperationCancelled(Exception): pass

class OperationControl:
    def __init__(self) -> None:
        self._paused, self._cancelled = Event(), Event()
    def pause(self) -> None: self._paused.set()
    def resume(self) -> None: self._paused.clear()
    def cancel(self) -> None: self._cancelled.set(); self._paused.clear()
    @property
    def cancelled(self) -> bool: return self._cancelled.is_set()
    def checkpoint(self) -> None:
        while self._paused.wait(0.1):
            if self._cancelled.is_set(): raise OperationCancelled
        if self._cancelled.is_set(): raise OperationCancelled
