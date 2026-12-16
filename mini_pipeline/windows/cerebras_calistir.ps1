# Mini pipeline'i Cerebras uzerindeki buyuk bir acik modelle calistirir (ucretsiz deneme katmani).
# Calistirma:  powershell -ExecutionPolicy Bypass -File cerebras_calistir.ps1
# Secenekler:  -Trials 3   -Model cerebras/qwen-3.8-27b   -Devam (yalnizca eksik denemeleri yap)
param([int]$Trials = 3, [string]$Model = "cerebras/qwen-3.8-27b", [switch]$Devam)
Set-Location $PSScriptRoot
$env:PYTHONUTF8 = "1"
$env:PYTHONUNBUFFERED = "1"

# 1) API anahtari: bir kez sorulur, Windows kullanici ortamina kaydedilir
if (-not $env:CEREBRAS_API_KEY) {
    $env:CEREBRAS_API_KEY = [Environment]::GetEnvironmentVariable("CEREBRAS_API_KEY", "User")
}
if (-not $env:CEREBRAS_API_KEY) {
    $sec = Read-Host "Cerebras API anahtarini yapistir (ekranda gorunmez)" -AsSecureString
    $key = [Runtime.InteropServices.Marshal]::PtrToStringAuto([Runtime.InteropServices.Marshal]::SecureStringToBSTR($sec))
    [Environment]::SetEnvironmentVariable("CEREBRAS_API_KEY", $key, "User")
    $env:CEREBRAS_API_KEY = $key
    Write-Host "Anahtar kaydedildi, bir dahakinde sorulmayacak." -ForegroundColor Green
}

python -m pip install --quiet --upgrade litellm tenacity
Write-Host "Kullanilan model: $Model" -ForegroundColor Cyan

# 2) Deneme (qwen-3.8-27b: dakikada 300 istek; gpt-oss-120b icin -Model ile birlikte bekleme 13 sn yapilir)
$bekle = 0.3
if ($Model -like "*gpt-oss*") { $bekle = 13 }
$tag = ($Model -replace "cerebras/", "") -replace "[-.]", "_"
$out = "sonuc_${tag}_x$Trials.jsonl"
$ozet = "ozet_${tag}_x$Trials.txt"
$extra = @()
if ($Devam) { $extra += "--devam" }
if (Test-Path $ozet) { Remove-Item $ozet }
python mini_pipeline.py --model $Model --trials $Trials --bekle $bekle --out $out @extra 2>$null | ForEach-Object { $_; Add-Content -Path $ozet -Value $_ -Encoding UTF8 }
Write-Host "`nBitti. Ozet: $ozet" -ForegroundColor Green
