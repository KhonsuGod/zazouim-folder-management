# ZAZOUIM v1.0.0

Offline-first Windows file organizer with an Indonesian CLI and PySide6 GUI. It plans changes first, never overwrites or deletes, journals each move in SQLite, and supports persistent undo/redo.

## Install and run

```powershell
cd C:\Projects\ZAZOUIM
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python main.py
```

Use `START_ZAZOUIM.bat` after creating `.venv`. GUI: `python main.py --gui`. Preview: `python main.py --preview "D:\Documents"`; organize only after explicit acknowledgement: `python main.py --organize "D:\Documents" --mode smart --yes`.

## Safety model

Only loose files are scanned by default. Existing folders are retained. Temporary Office files, incomplete downloads, reparse points, protected locations, unreadable files, and detectable external-link Excel workbooks are skipped. Duplicates are reported by SHA-256 and never removed. Excel external-reference detection is intentionally conservative and cannot cover legacy formats or every formula pattern.

## Build

`BUILD_ZAZOUIM.bat` runs PyInstaller as a console application. It requires Windows, Python, and the project virtual environment; output is `dist\ZAZOUIM\ZAZOUIM.exe`.

## Data location

Configuration, structured local state, and the SQLite journal are kept in `%LOCALAPPDATA%\ZAZOUIM`. No telemetry or cloud service is used.
