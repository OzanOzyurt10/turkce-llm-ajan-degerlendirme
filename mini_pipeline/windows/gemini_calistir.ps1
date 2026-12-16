# Mini pipeline'i Gemini ile calistirir.
# Calistirma:  powershell -ExecutionPolicy Bypass -File gemini_calistir.ps1
# Secenekler:  -Trials 3   -Model gemini/gemini-3.6-flash   -Devam (yalnizca eksik denemeleri yap)
param([int]$Trials = 1, [string]$Model = "", [switch]$Devam)
Set-Location $PSScriptRoot
$env:PYTHONUTF8 = "1"
$env:PYTHONUNBUFFERED = "1"

# 1) API anahtari: bir kez sorulur, Windows kullanici ortamina kaydedilir
if (-not $env:GEMINI_API_KEY) {
    $env:GEMINI_API_KEY = [Environment]::GetEnvironmentVariable("GEMINI_API_KEY", "User")
}
if (-not $env:GEMINI_API_KEY) {
    $sec = Read-Host "Gemini API anahtarini yapistir (ekranda gorunmez)" -AsSecureString
    $key = [Runtime.InteropServices.Marshal]::PtrToStringAuto([Runtime.InteropServices.Marshal]::SecureStringToBSTR($sec))
    [Environment]::SetEnvironmentVariable("GEMINI_API_KEY", $key, "User")
    $env:GEMINI_API_KEY = $key
    Write-Host "Anahtar kaydedildi, bir dahakinde sorulmayacak." -ForegroundColor Green
}

python -m pip install --quiet litellm tenacity

# 2) Model: verilmediyse musait olani bul (yogunluk varsa bir alttakine gec)
if (-not $Model) {
    foreach ($m in @("gemini/gemini-3.8-flash", "gemini/gemini-3.6-flash", "gemini/gemini-3.5-flash-lite")) {
        Write-Host "Deneniyor: $m"
        python -c "import litellm; litellm.completion(model='$m', messages=[{'role':'user','content':'merhaba'}], max_tokens=20)" 2>$null | Out-Null
        if ($LASTEXITCODE -eq 0) { $Model = $m; break }
        Write-Host "  musait degil, sonrakine geciliyor" -ForegroundColor Yellow
    }
}
if (-not $Model) { Write-Host "Hicbir Gemini modeli su an musait degil, sonra tekrar dene." -ForegroundColor Red; exit 1 }
Write-Host "Kullanilan model: $Model" -ForegroundColor Cyan

# 3) Deneme (ucretsiz katman dakikada 5 istek: her istek oncesi 13 sn beklenir)
$tag = ($Model -replace "gemini/", "") -replace "[-.]", "_"
$out = "sonuc_${tag}_x$Trials.jsonl"
$ozet = "ozet_${tag}_x$Trials.txt"
$extra = @()
if ($Devam) { $extra += "--devam" }
if (Test-Path $ozet) { Remove-Item $ozet }
python mini_pipeline.py --model $Model --trials $Trials --bekle 13 --out $out @extra 2>$null | ForEach-Object { $_; Add-Content -Path $ozet -Value $_ -Encoding UTF8 }
Write-Host "`nBitti. Ozet: $ozet" -ForegroundColor Green
