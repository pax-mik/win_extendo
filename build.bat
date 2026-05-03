@echo off
cd /d "%~dp0"

echo [1/4] Installing build tools...
pip install pyinstaller --quiet
if errorlevel 1 ( echo ERROR: pip failed & pause & exit /b 1 )

echo [2/4] Generating icon...
python make_icon.py
if errorlevel 1 ( echo ERROR: icon generation failed & pause & exit /b 1 )

echo [3/4] Building exe...
pyinstaller --noconfirm --clean --noconsole --onefile ^
  --name WinTextExpander ^
  --icon app.ico ^
  --hidden-import pynput.keyboard._win32 ^
  --hidden-import pynput.mouse._win32 ^
  --hidden-import pystray._win32 ^
  --hidden-import PIL._tkinter_finder ^
  main.py

if errorlevel 1 ( echo ERROR: PyInstaller failed & pause & exit /b 1 )

echo [4/4] Done!
echo.
echo Executable: dist\WinTextExpander.exe
echo.
pause
