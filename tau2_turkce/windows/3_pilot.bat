@echo off
cd /d "%~dp0.."
set PYTHONUTF8=1
echo Model indiriliyor (ilk seferde birkac dakika surer)...
ollama pull qwen3:4b-instruct
echo Pilot: 20 perakende gorevi x 3 kosul (en, tr, tr-x-zor), qwen3:4b-instruct yerel (dusunmeyen surum).
echo Uzun surer (saatler). Pencere kapanirsa tekrar calistirin: kaldigi yerden devam eder.
for %%L in (en tr tr-x-zor) do (
  echo.
  echo ===== Kosul: %%L =====
  python -m uv run tau2 run --domain retail --language %%L --task-ids 6 23 49 58 64 80 17 22 42 71 97 11 53 83 56 66 74 79 85 50 --agent-llm ollama_chat/qwen3:4b-instruct --user-llm ollama_chat/qwen3:4b-instruct --agent-llm-args "{\"temperature\": 0, \"num_ctx\": 16384}" --user-llm-args "{\"temperature\": 0, \"num_ctx\": 16384}" --communicate-scorer substring --max-concurrency 1 --max-steps 100 --auto-resume --save-to pilot_qwen3_4b_instruct_%%L
)
python -m uv run python turkce\tau2_analiz.py data\simulations\pilot_qwen3_4b_instruct_en data\simulations\pilot_qwen3_4b_instruct_tr data\simulations\pilot_qwen3_4b_instruct_tr-x-zor > turkce\pilot_analiz.txt
type turkce\pilot_analiz.txt
pause
