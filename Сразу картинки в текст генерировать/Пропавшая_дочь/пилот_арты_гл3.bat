@echo off
chcp 65001 >nul
rem Пилот артов: «Пропавшая дочь», Глава 3 — 7 мест × 4 варианта через ComfyUI (Flux.1 dev).
set "A=D:\Claude\GamesToDnDScripts\bin\advkit.bat"
set "HERE=%~dp0"
powershell -NoProfile -Command "try{Invoke-WebRequest -UseBasicParsing http://127.0.0.1:8188/system_stats -TimeoutSec 3 | Out-Null; exit 0}catch{exit 1}"
if errorlevel 1 (
  echo Запускаю ComfyUI в отдельном окне...
  start "ComfyUI" /D "D:\Claude\AnalogWoods\ComfyUI" run_nvidia_gpu.bat
)
call "%A%" art-gen "%HERE%plan_гл3.json" --out "%HERE%варианты_гл3" --variants 4 --wait 240
echo.
echo Превью: %HERE%варианты_гл3\index.html
start "" "%HERE%варианты_гл3\index.html"
pause
