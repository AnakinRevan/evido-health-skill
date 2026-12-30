@echo off
rem Evido launcher for Windows: double-click to open your Evido web app with chat.
rem Keep the window open while you use Evido; closing it stops Evido.
cd /d "%~dp0"
set PIP_USER=0
if exist ".venv\Scripts\python.exe" (
  ".venv\Scripts\python.exe" -I -X utf8 .claude\skills\evido\tools\spustit.py %*
  goto :eof
)
where py >nul 2>nul
if %errorlevel%==0 (
  py -3 -I -X utf8 .claude\skills\evido\tools\spustit.py %*
  goto :eof
)
where python >nul 2>nul
if %errorlevel%==0 (
  python -I -X utf8 .claude\skills\evido\tools\spustit.py %*
  goto :eof
)
echo Python is not installed. Download it from https://www.python.org/downloads/ (tick "Add python.exe to PATH").
echo Python neni nainstalovany. Stahnete ho z https://www.python.org/downloads/ (zaskrtnete "Add python.exe to PATH").
pause
