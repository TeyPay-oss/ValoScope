@echo off
setlocal
cd /d "%~dp0"
echo === ValoScope.exe bauen ===
echo.

if not exist "%~dp0assets\valoscope.ico" (
  echo [FEHLER] assets\valoscope.ico fehlt. Bitte den kompletten Ordner aus der ZIP entpacken.
  pause & exit /b 1
)

echo [1/4] PyInstaller installieren/aktualisieren ...
python -m pip install --upgrade --quiet pyinstaller || (echo [FEHLER] pip fehlgeschlagen & pause & exit /b 1)

echo [2/4] Alte Build-Reste entfernen ...
if exist build rmdir /s /q build
if exist dist rmdir /s /q dist
if exist ValoScope.spec del /q ValoScope.spec

echo [3/4] Baue dist\ValoScope.exe mit Logo ...
python "%~dp0tools\make_version_file.py" || (echo [FEHLER] Versionsangaben konnten nicht erzeugt werden & pause & exit /b 1)
python -m PyInstaller --noconfirm --clean --onefile --noconsole --name ValoScope ^
  --icon "%~dp0assets\valoscope.ico" --version-file "%~dp0build\version_info.txt" ^
  --add-data "%~dp0web;web" --add-data "%~dp0assets;assets" ^
  "%~dp0main.py"
if errorlevel 1 (echo [FEHLER] PyInstaller ist fehlgeschlagen, siehe Ausgabe oben. & pause & exit /b 1)

rem Pruefsumme wie im GitHub-Release (fuer eigene Builds / Tests des Updaters)
powershell -NoProfile -Command "$h=(Get-FileHash 'dist\ValoScope.exe' -Algorithm SHA256).Hash.ToLower(); \"$h  ValoScope.exe\" | Out-File -Encoding ascii -NoNewline 'dist\ValoScope.exe.sha256'"

echo [4/4] Pruefe das Icon in der .exe ...
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0tools\check_icon.ps1" -Exe "dist\ValoScope.exe"

rem Windows-Icon-Cache auffrischen, damit der Explorer das neue Logo zeigt
ie4uinit.exe -show >nul 2>&1

echo.
echo Fertig: %~dp0dist\ValoScope.exe
echo Zeigt der Explorer trotz [OK] noch das alte Icon, liegt es am Windows-Icon-Cache:
echo die .exe einmal umbenennen oder an einen anderen Ort kopieren.
pause
