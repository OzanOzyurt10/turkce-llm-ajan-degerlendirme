@echo off
cd /d "%~dp0.."
set PYTHONUTF8=1
echo [1/3] uv kuruluyor...
python -m pip install --quiet --user uv
echo [2/3] tau2-bench ortami kuruluyor (Python 3.12 indirilir, birkac dakika surebilir)...
python -m uv sync --python 3.12
echo [3/3] Yuklu diller:
python -m uv run tau2 languages list
python -m uv run tau2 languages validate tr >nul 2>&1 && echo   tr paketi gecerli
python -m uv run tau2 languages validate tr-x-zor >nul 2>&1 && echo   tr-x-zor paketi gecerli
echo.
echo Kurulum bitti. Ollama'nin acik oldugundan emin olup 2_deneme_tek_gorev.bat ile devam edin.
pause
