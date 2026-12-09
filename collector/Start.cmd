@echo off
cd /d "%~dp0"
if not exist config.json copy config.example.json config.json >nul
py -3 collect.py config.json
pause
