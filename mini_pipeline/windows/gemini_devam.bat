@echo off
cd /d "%~dp0"
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0gemini_calistir.ps1" -Model gemini/gemini-3.6-flash -Trials 1 -Devam
pause
