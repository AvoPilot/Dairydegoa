@echo off
cd /d "%~dp0"
title Dairy de Goa website
echo.
echo  Starting Dairy de Goa ...
echo.
set PY=
where py >nul 2>nul && set PY=py
if not defined PY where python >nul 2>nul && set PY=python
if not defined PY goto nopython
start "" cmd /c "timeout /t 2 >nul & start http://localhost:8085/"
echo  Website:  http://localhost:8085/
echo  Owner admin: http://localhost:8085/admin.html   (PIN is in the file .admin_pin)
echo  Keep this window open while viewing. Close it to stop.
echo.
%PY% server.py 8085
goto end
:nopython
echo  Python was not found, starting the simple viewer (no orders, no admin).
start "" cmd /c "timeout /t 2 >nul & start http://localhost:8085/"
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0viewer.ps1"
:end
pause
