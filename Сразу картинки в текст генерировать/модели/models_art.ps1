param([string]$Set = "all")
$ErrorActionPreference = 'Stop'
$root = "D:\Claude\AI_models"
Start-Transcript -Path "$PSScriptRoot\models_art_log.txt" -Force | Out-Null
# Модели для артов книг (advkit/art). Лежат отдельно от проектов: D:\Claude\AI_models\comfy
$list = @(
  @("https://huggingface.co/Comfy-Org/flux1-dev/resolve/main/flux1-dev-fp8.safetensors", "checkpoints",    17246524772),
  @("https://huggingface.co/Kim2091/UltraSharp/resolve/main/4x-UltraSharp.safetensors",  "upscale_models", 66864028)
)
try {
  $i = 0
  foreach ($m in $list) {
    $i++
    $url = $m[0]; $dir = "D:\Claude\AI_models\comfy\$($m[1])"; $size = [int64]$m[2]
    $name = Split-Path $url -Leaf
    $out = "$dir\$name"; $part = "$out.part"
    New-Item -ItemType Directory -Force -Path $dir | Out-Null
    Write-Host "`n=== [$i/$($list.Count)] $name ($([math]::Round($size/1GB,1)) GB) ===" -ForegroundColor Cyan
    if ((Test-Path $out) -and ((Get-Item $out).Length -eq $size)) { Write-Host "Уже есть, пропускаю"; continue }
    & curl.exe -L --retry 5 --retry-delay 5 -C - -o $part $url
    if (!(Test-Path $part) -or (Get-Item $part).Length -ne $size) { throw "Файл $name скачан не полностью — запусти скрипт ещё раз, он продолжит" }
    Move-Item $part $out -Force
    Write-Host "OK" -ForegroundColor Green
  }
  Write-Host "`n=== ГОТОВО: модели для артов на месте ===" -ForegroundColor Green
}
catch { Write-Host "`n!!! ОШИБКА: $($_.Exception.Message)" -ForegroundColor Red }
finally { Stop-Transcript | Out-Null }
