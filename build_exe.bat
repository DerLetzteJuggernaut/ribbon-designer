@echo off
cd /d "%~dp0"
where python >nul 2>nul || (echo Python fehlt. Bitte von https://www.python.org/downloads/ installieren. & pause & exit /b 1)
python -m pip install --quiet --upgrade pillow sv-ttk pyinstaller
python -m PyInstaller --noconfirm --onefile --windowed --name RibbonDesigner --add-data "vorlagen;vorlagen" --add-data "schriften;schriften" --collect-data sv_ttk ribbon_designer.py
echo.
echo Fertig: dist\RibbonDesigner.exe
pause
