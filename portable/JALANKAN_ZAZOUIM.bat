@echo off
setlocal
cd /d "%~dp0"

if not exist "ZAZOUIM.exe" (
  echo.
  echo [ERROR] ZAZOUIM.exe tidak ditemukan.
  echo Ekstrak seluruh isi RAR ke satu folder, lalu jalankan file ini kembali.
  echo.
  pause
  exit /b 2
)

if not exist "_internal\" (
  echo.
  echo [ERROR] Folder _internal tidak ditemukan.
  echo ZAZOUIM portable harus dijalankan bersama seluruh folder _internal.
  echo Ekstrak seluruh isi RAR, jangan hanya file EXE-nya.
  echo.
  pause
  exit /b 3
)

"%~dp0ZAZOUIM.exe" %*
set "ZAZOUIM_EXIT_CODE=%ERRORLEVEL%"

if not "%ZAZOUIM_EXIT_CODE%"=="0" (
  echo.
  echo [ERROR] ZAZOUIM berhenti dengan kode %ZAZOUIM_EXIT_CODE%.
  echo Pesan di atas dapat dipakai untuk troubleshooting.
  echo.
  pause
)

exit /b %ZAZOUIM_EXIT_CODE%
