@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  echo [DEVELOPER LAUNCHER] Virtual environment is missing.
  echo Ini adalah launcher source code, bukan paket untuk PC pengguna.
  echo Untuk distribusi gunakan dist\ZAZOUIM\JALANKAN_ZAZOUIM.bat.
  echo Untuk setup developer: py -3 -m venv .venv ^&^& .venv\Scripts\pip install -r requirements.txt
  pause
  exit /b 1
)
.venv\Scripts\python.exe main.py %*
