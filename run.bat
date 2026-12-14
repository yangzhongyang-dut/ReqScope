@echo off
cd /d "%~dp0"
python main.py --open
if errorlevel 1 pause
