@echo off
cd /d "%~dp0"
powershell.exe -NoProfile -ExecutionPolicy Bypass -File scripts\Build-Exe.ps1
if errorlevel 1 pause
