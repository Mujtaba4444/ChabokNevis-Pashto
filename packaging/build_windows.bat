@echo off
rem Build ChabokNevis Pashto for Windows.
rem Runs tests, validates content, builds the executable, portable ZIP, and installer.

setlocal
cd /d "%~dp0\.."

python -m venv .venv-build || goto :fail
call .venv-build\Scripts\activate || goto :fail

python -m pip install --upgrade pip || goto :fail
pip install -r requirements.txt -r requirements-dev.txt || goto :fail

python -m pytest -q || goto :fail
python tools\lint_content.py || goto :fail

for /f %%v in ('python -c "from app.core.constants import APP_VERSION; print(APP_VERSION)"') do set VERSION=%%v

pyinstaller --noconfirm --clean packaging\pashtotype.spec || goto :fail

powershell -NoProfile -Command "Compress-Archive -Path 'dist\ChabokNevis Pashto\*' -DestinationPath 'dist\ChabokNevis-Pashto-portable-%VERSION%.zip' -Force" || goto :fail

where.exe ISCC >nul 2>nul
if errorlevel 1 goto :skip_installer

ISCC packaging\installer.iss || goto :fail
goto :installer_done

:skip_installer
echo Inno Setup (ISCC) not found: installer skipped.

:installer_done

echo.
echo Build completed successfully.
echo Executable: dist\ChabokNevis Pashto\ChabokNevis Pashto.exe
echo Portable ZIP: dist\ChabokNevis-Pashto-portable-%VERSION%.zip
echo Installer: dist\installer\ChabokNevis-Pashto-Setup-%VERSION%.exe

exit /b 0

:fail
echo.
echo BUILD FAILED
exit /b 1