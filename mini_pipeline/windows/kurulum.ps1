# Bitirme - Adim 1: kurulum ve ilk deneme
# Calistirma:  powershell -ExecutionPolicy Bypass -File kurulum.ps1
$ErrorActionPreference = "Continue"
Set-Location $PSScriptRoot
$env:PYTHONUTF8 = "1"

Write-Host "`n[1/5] Python kontrol" -ForegroundColor Cyan
$py = $null
foreach ($c in @("python", "py")) { if (Get-Command $c -ErrorAction SilentlyContinue) { $py = $c; break } }
if (-not $py) { Write-Host "Python yok. https://www.python.org/downloads/ adresinden kur (Add to PATH isaretli)." -ForegroundColor Red; exit 1 }
& $py --version

Write-Host "`n[2/5] Ekran karti kontrol" -ForegroundColor Cyan
$vram = 0
if (Get-Command nvidia-smi -ErrorAction SilentlyContinue) {
    $gpu = (nvidia-smi --query-gpu=name,memory.total --format=csv,noheader,nounits | Select-Object -First 1)
    Write-Host "GPU: $gpu"
    $vram = [int](($gpu -split ",")[1].Trim())
} else { Write-Host "nvidia-smi bulunamadi, kucuk model secilecek." -ForegroundColor Yellow }
if ($vram -ge 11000) { $model = "qwen3:8b" } else { $model = "qwen3:4b" }
Write-Host "Secilen model: $model"

Write-Host "`n[3/5] Ollama kontrol" -ForegroundColor Cyan
if (-not (Get-Command ollama -ErrorAction SilentlyContinue)) {
    Write-Host "Ollama yok. https://ollama.com/download adresinden kur, sonra bu betigi tekrar calistir." -ForegroundColor Red; exit 1 }
ollama --version
ollama pull $model

Write-Host "`n[4/5] litellm kurulumu" -ForegroundColor Cyan
& $py -m pip install --quiet --upgrade litellm tenacity

Write-Host "`n[5/5] Deneme" -ForegroundColor Cyan
& $py mini_pipeline.py --oracle
$tag = $model -replace "[:.]", "_"
& $py mini_pipeline.py --model "ollama_chat/$model" --trials 1 --out "sonuc_$tag.jsonl" 2>&1 | Tee-Object -FilePath "ozet_$tag.txt"
Write-Host "`nBitti. Konusmalar: sonuc_$tag.jsonl   Ozet: ozet_$tag.txt" -ForegroundColor Green
