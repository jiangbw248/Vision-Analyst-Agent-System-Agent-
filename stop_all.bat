@echo off
echo Stopping all Vision Agent services...
taskkill /f /im python.exe /fi "WINDOWTITLE eq *vision*" 2>nul
echo Done.
pause
