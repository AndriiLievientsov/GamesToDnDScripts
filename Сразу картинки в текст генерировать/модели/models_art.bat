@echo off
chcp 65001 >nul
echo Качаю модели для артов (~17,3 ГБ) в D:\Claude\AI_models\comfy. Обрыв не страшен: запустите ещё раз — продолжит.
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0models_art.ps1"
echo.
echo Окно можно закрыть и написать Claude.
pause
