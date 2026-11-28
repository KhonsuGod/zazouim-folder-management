from __future__ import annotations
import json, sqlite3, uuid
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path

class Journal:
    def __init__(self, database: Path):
        database.parent.mkdir(parents=True, exist_ok=True)
        self.database = database; self._migrate()
    @contextmanager
    def connection(self):
        con = sqlite3.connect(self.database); con.row_factory = sqlite3.Row
        try: yield con; con.commit()
        finally: con.close()
    def _migrate(self) -> None:
        with self.connection() as con:
            con.executescript("""
            PRAGMA journal_mode=WAL; PRAGMA synchronous=FULL;
            CREATE TABLE IF NOT EXISTS batches(id TEXT PRIMARY KEY, created_at TEXT NOT NULL, state TEXT NOT NULL, root TEXT, method TEXT, note TEXT);
            CREATE TABLE IF NOT EXISTS moves(id INTEGER PRIMARY KEY, batch_id TEXT NOT NULL, source TEXT NOT NULL, destination TEXT NOT NULL, size INTEGER, sha256 TEXT, state TEXT NOT NULL, error TEXT, created_dirs TEXT, FOREIGN KEY(batch_id) REFERENCES batches(id));
            CREATE INDEX IF NOT EXISTS moves_batch ON moves(batch_id);
            """)
    def begin(self, root: Path, method: str) -> str:
        batch = str(uuid.uuid4())
        with self.connection() as con:
            con.execute("INSERT INTO batches VALUES(?,?,?,?,?,?)", (batch, datetime.now(timezone.utc).isoformat(), "pending", str(root), method, ""))
            con.execute("UPDATE batches SET state='obsolete' WHERE state='undone' AND id != ?", (batch,))
        return batch
    def intent(self, batch: str, source: Path, destination: Path, size: int, digest: str | None, dirs: list[Path]) -> int:
        with self.connection() as con:
            cur = con.execute("INSERT INTO moves(batch_id,source,destination,size,sha256,state,error,created_dirs) VALUES(?,?,?,?,?,'pending','',?)", (batch,str(source),str(destination),size,digest,json.dumps([str(x) for x in dirs])))
            return int(cur.lastrowid)
    def finish_move(self, move_id: int, state: str, error: str = "") -> None:
        with self.connection() as con: con.execute("UPDATE moves SET state=?,error=? WHERE id=?", (state,error,move_id))
    def finish_batch(self, batch: str, state: str) -> None:
        with self.connection() as con: con.execute("UPDATE batches SET state=? WHERE id=?", (state,batch))
    def latest(self, state: str) -> sqlite3.Row | None:
        with self.connection() as con: return con.execute("SELECT * FROM batches WHERE state=? ORDER BY created_at DESC LIMIT 1",(state,)).fetchone()
    def moves(self, batch: str, state: str = "completed") -> list[sqlite3.Row]:
        with self.connection() as con: return con.execute("SELECT * FROM moves WHERE batch_id=? AND state=? ORDER BY id DESC",(batch,state)).fetchall()
    def history(self, limit: int = 30) -> list[sqlite3.Row]:
        with self.connection() as con: return con.execute("SELECT * FROM batches ORDER BY created_at DESC LIMIT ?", (limit,)).fetchall()
    def recovery_required(self) -> list[sqlite3.Row]:
        with self.connection() as con: return con.execute("SELECT * FROM batches WHERE state='pending'").fetchall()
