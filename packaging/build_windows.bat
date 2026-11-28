@echo off
rem Builds PashtoType for Windows: tests, content check, executable, portable zip (and the installer if Inno Setup is installed).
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
powershell -NoProfile -Command "Compress-Archive -Path 'dist\PashtoType\*' -DestinationPath 'dist\PashtoType-portable-%VERSION%.zip' -Force" || goto :fail
where ISCC >nul 2>nul && (ISCC packaging\installer.iss || goto :fail) || echo Inno Setup (ISCC) not found: installer skipped, portable zip is ready.
echo.
echo Done: dist\PashtoType\PashtoType.exe and dist\PashtoType-portable-%VERSION%.zip
exit /b 0
:fail
echo BUILD FAILED
exit /b 1
