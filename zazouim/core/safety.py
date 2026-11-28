from __future__ import annotations
import os, re, stat, zipfile
from pathlib import Path

INCOMPLETE_SUFFIXES = {".crdownload", ".part", ".tmp", ".download"}
APPLICATION_SUFFIXES = {".db", ".sqlite", ".sqlite3"}
WINDOWS_RESERVED = {"windows", "program files", "program files (x86)", "programdata", "appdata"}

def resolve_directory(value: str | Path) -> Path:
    text = str(value).strip().strip('"').strip("'")
    path = Path(text).expanduser().resolve(strict=True)
    if not path.is_dir(): raise ValueError("Path bukan direktori yang valid")
    if not os.access(path, os.R_OK | os.W_OK): raise PermissionError("Direktori tidak dapat dibaca/ditulis")
    return path

def is_protected_directory(path: Path) -> bool:
    p = path.resolve()
    if p.parent == p: return True
    lowered = {part.casefold() for part in p.parts}
    return bool(lowered & WINDOWS_RESERVED)

def validate_target(path: Path) -> None:
    if is_protected_directory(path): raise ValueError("Direktori sistem atau aplikasi dilindungi")

def is_reparse_or_link(path: Path) -> bool:
    try:
        return path.is_symlink() or bool(path.stat().st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT)
    except (OSError, AttributeError): return True

def safe_folder_name(name: str) -> str | None:
    cleaned = re.sub(r'[<>:"/\\|?*\x00-\x1f]', " ", name).strip().rstrip(". ")
    if not cleaned or cleaned in {".", ".."} or len(cleaned) > 120: return None
    return cleaned

def should_skip_file(path: Path, exclude_spreadsheets: bool = False) -> str | None:
    if path.suffix.casefold() in APPLICATION_SUFFIXES: return "database aplikasi"
    if path.name.startswith("~$"): return "file Office sementara"
    if path.suffix.casefold() in INCOMPLETE_SUFFIXES: return "unduhan belum selesai"
    if is_reparse_or_link(path): return "tautan/reparse point"
    if exclude_spreadsheets and path.suffix.casefold() in {".xls", ".xlsx", ".xlsm", ".xlsb"}: return "spreadsheet dikecualikan"
    if has_external_excel_links(path): return "spreadsheet memiliki external link terdeteksi"
    return None

def has_external_excel_links(path: Path) -> bool:
    if path.suffix.casefold() not in {".xlsx", ".xlsm"}: return False
    try:
        with zipfile.ZipFile(path) as book:
            names = book.namelist()
            if any(n.startswith("xl/externalLinks/") for n in names): return True
            for name in ("xl/workbook.xml", "xl/worksheets/sheet1.xml"):
                if name in names and b"[" in book.read(name): return True
    except (OSError, zipfile.BadZipFile):
        return True # unreadable OOXML is conservative
    return False
