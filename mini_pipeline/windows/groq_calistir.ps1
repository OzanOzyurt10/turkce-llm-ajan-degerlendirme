# Mini pipeline'i Groq uzerindeki Qwen 3.8 27B ile calistirir (ucretsiz katman).
# Calistirma:  powershell -ExecutionPolicy Bypass -File groq_calistir.ps1
# Secenekler:  -Trials 3   -Model groq/qwen/qwen3.8-27b   -Devam (yalnizca eksik denemeleri yap)
param([int]$Trials = 1, [string]$Model = "groq/qwen/qwen3.8-27b", [switch]$Devam)
Set-Location $PSScriptRoot
$env:PYTHONUTF8 = "1"
$env:PYTHONUNBUFFERED = "1"

# 1) API anahtari: bir kez sorulur, Windows kullanici ortamina kaydedilir
if (-not $env:GROQ_API_KEY) {
    $env:GROQ_API_KEY = [Environment]::GetEnvironmentVariable("GROQ_API_KEY", "User")
}
if (-not $env:GROQ_API_KEY) {
    $sec = Read-Host "Groq API anahtarini yapistir (ekranda gorunmez)" -AsSecureString
    $key = [Runtime.InteropServices.Marshal]::PtrToStringAuto([Runtime.InteropServices.Marshal]::SecureStringToBSTR($sec))
    [Environment]::SetEnvironmentVariable("GROQ_API_KEY", $key, "User")
    $env:GROQ_API_KEY = $key
    Write-Host "Anahtar kaydedildi, bir dahakinde sorulmayacak." -ForegroundColor Green
}

python -m pip install --quiet --upgrade litellm tenacity
Write-Host "Kullanilan model: $Model" -ForegroundColor Cyan

# 2) Deneme. Ucretsiz katmanda dakikalik token siniri dar oldugu icin her istek oncesi 20 sn beklenir.
$tag = ($Model -replace "groq/", "") -replace "[-./]", "_"
$out = "sonuc_${tag}_x$Trials.jsonl"
$ozet = "ozet_${tag}_x$Trials.txt"
$extra = @()
if ($Devam) { $extra += "--devam" }
if (Test-Path $ozet) { Remove-Item $ozet }
python mini_pipeline.py --model $Model --trials $Trials --bekle 20 --out $out @extra 2>$null | ForEach-Object { $_; Add-Content -Path $ozet -Value $_ -Encoding UTF8 }
Write-Host "`nBitti. Ozet: $ozet" -ForegroundColor Green
Write-Host "Eksik kalan deneme varsa groq_devam.bat ile yalnizca onlar tekrar calistirilabilir." -ForegroundColor Green
