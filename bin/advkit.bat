@echo off
rem Запуск advkit на Windows из любой папки: advkit.bat <команда> [аргументы]
rem Пример: advkit.bat llm-digest "...\_данные_игры_NWN1" --out "...\_рабочее\выжимки\ollama" --only 00_Пролог
chcp 65001 >nul
set PYTHONIOENCODING=utf-8
set PYTHONUTF8=1
set "PYTHONPATH=%~dp0..;%PYTHONPATH%"
py -3 -m advkit %*
