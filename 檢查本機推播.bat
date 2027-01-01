@echo off
chcp 65001 >nul
cd /d "%~dp0"
python local_push.py --check
pause
