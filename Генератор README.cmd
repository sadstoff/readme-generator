@echo off
chcp 65001 >nul
title README.md Generator v2.0
cd /d "%~dp0"
python "%~dp0readme_generator.py" %*
echo.
pause
