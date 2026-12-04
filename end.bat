@echo off
setlocal

taskkill /F /T /FI "WINDOWTITLE eq Java Practice Lab Backend*" >nul 2>nul
if errorlevel 1 (
    echo Backend server window was not found or could not be stopped.
) else (
    echo Stopped the Java Practice Lab backend.
)

taskkill /F /T /FI "WINDOWTITLE eq Java Practice Lab Frontend*" >nul 2>nul
if errorlevel 1 (
    echo Frontend server window was not found or could not be stopped.
) else (
    echo Stopped the Java Practice Lab frontend.
)

pause
