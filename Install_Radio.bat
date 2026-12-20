@echo off
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
 echo Run Install.bat first.
 pause
 exit /b 1
)
echo HCN Radio needs the 64-bit VLC Media Player installed on this PC.
echo Download it from https://www.videolan.org/vlc/ if not already installed.
.venv\Scripts\python.exe -m pip install "python-vlc>=3.0.20123,<4"
if errorlevel 1 (
 echo Radio dependency installation failed.
 pause
 exit /b 1
)
echo Radio Python dependency ready. Install VLC if needed, then Launch.bat.
pause
