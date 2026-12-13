@echo off
cd /d "%~dp0"
title Dairy de Goa website
set PY=
py -c "import sys" >nul 2>nul && set PY=py
if not defined PY python -c "import sys" >nul 2>nul && set PY=python
if not defined PY goto nopython
echo.
echo  Dairy de Goa is starting. The website will open in your browser.
echo.
echo  Website:      http://localhost:8085/
echo  Owner admin:  http://localhost:8085/admin.html  (PIN is in the file .admin_pin)
echo.
echo  KEEP THIS WINDOW OPEN while you use the site. Close it to stop.
echo.
start "" cmd /c "timeout /t 3 >nul & start http://localhost:8085/"
%PY% server.py 8085
echo.
echo  The server stopped. If you saw an error above, close other copies of this program and try again.
pause
goto end
:nopython
echo.
echo  Python is not installed on this computer, so opening the simple version of the site.
echo  (Everything is visible. Placing orders and the owner admin need Python from python.org.)
echo.
start "" "%~dp0OPEN THIS - Dairy de Goa.html"
timeout /t 5 >nul
:end
