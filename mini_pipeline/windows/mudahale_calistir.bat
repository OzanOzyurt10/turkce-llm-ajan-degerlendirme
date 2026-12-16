@echo off
cd /d "%~dp0"
set PYTHONUTF8=1
set PYTHONUNBUFFERED=1
echo AS3 mudahale deneyi: qwen3:4b-instruct, 6 gorev x 3 bicim x 3 soyleyis, 4 kosul.
ollama pull qwen3:4b-instruct
for %%M in (yok normallestirme istem ikisi) do (
  echo.
  echo ===== Mudahale: %%M =====
  python mini_pipeline.py --model ollama_chat/qwen3:4b-instruct --mudahale %%M --out sonuc_mudahale_%%M.jsonl --devam
)
python analiz.py sonuc_mudahale_yok.jsonl sonuc_mudahale_normallestirme.jsonl sonuc_mudahale_istem.jsonl sonuc_mudahale_ikisi.jsonl --kalanlar > analiz_mudahale.txt
type analiz_mudahale.txt
pause
