@echo off
chcp 65001 >nul
cd /d "%~dp0"
set PYTHONUTF8=1
set IE_PROFILE=BG2EE
set "IE_GAME=D:\Baldur's Gate II - Enhanced Edition"
set "IE_OUT=%~dp0..\..\_данные_игры_BG2EE"
set "IE_WORK=%TEMP%\ie_bg2_work"
set "PY=%LOCALAPPDATA%\Programs\Python\Python314\python.exe"
if not exist "%PY%" set PY=python
"%PY%" run_all.py > "%~dp0run_log.txt" 2>&1
echo exit %errorlevel% >> "%~dp0run_log.txt"
