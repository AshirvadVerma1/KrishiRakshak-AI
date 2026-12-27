@echo off
title KrishiRakshak AI
cd /d "%~dp0"
if not exist "start.py" goto unzip
if not exist "backend\requirements.txt" goto unzip

rem Test that Python really runs: the Microsoft Store shortcut named python does not.
set "PYEXE="
py -3 -c "import sys; sys.exit(sys.version_info < (3,10))" >nul 2>nul && set "PYEXE=py -3"
if not defined PYEXE python -c "import sys; sys.exit(sys.version_info < (3,10))" >nul 2>nul && set "PYEXE=python"
if not defined PYEXE goto nopython

%PYEXE% start.py
echo.
pause
exit /b

:unzip
echo.
echo Files are missing. Right-click the zip, choose "Extract All",
echo then run start.bat from the extracted folder.
pause
exit /b 1

:nopython
echo.
echo Python 3.10 or newer was not found.
echo 1. The download page will open. Install Python.
echo 2. On the first install screen tick "Add python.exe to PATH".
echo 3. Run start.bat again.
start "" https://www.python.org/downloads/
pause
exit /b 1
