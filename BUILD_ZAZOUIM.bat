@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  echo Virtual environment is missing. Create it first with START_ZAZOUIM.bat instructions.
  exit /b 1
)
.venv\Scripts\python.exe -m PyInstaller --noconfirm --clean --name ZAZOUIM --console --icon assets\icon.ico --add-data "config;config" --add-data "assets;assets" main.py
if errorlevel 1 (
  echo Build gagal. Tidak ada paket portable yang dibuat.
  pause
  exit /b 1
)
copy /y "portable\JALANKAN_ZAZOUIM.bat" "dist\ZAZOUIM\JALANKAN_ZAZOUIM.bat" >nul
copy /y "portable\README_PORTABLE.txt" "dist\ZAZOUIM\README_PORTABLE.txt" >nul
echo.
echo Paket portable siap di: %CD%\dist\ZAZOUIM
echo Arsipkan seluruh folder ZAZOUIM, termasuk folder _internal.
pause
