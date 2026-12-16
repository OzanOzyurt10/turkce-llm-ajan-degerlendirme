@echo off
cd /d "%~dp0.."
set PYTHONUTF8=1
echo Tek gorevlik deneme: perakende gorev 6, Turkce musteri, qwen3:4b (yerel). Birkac dakika surer.
python -m uv run tau2 run --domain retail --language tr --task-ids 6 --agent-llm ollama_chat/qwen3:4b --user-llm ollama_chat/qwen3:4b --agent-llm-args "{\"temperature\": 0, \"num_ctx\": 16384}" --user-llm-args "{\"temperature\": 0, \"num_ctx\": 16384}" --communicate-scorer substring --max-concurrency 1 --max-steps 100 --auto-resume --save-to deneme_qwen3_4b_tr
python -m uv run python turkce\tau2_analiz.py data\simulations\deneme_qwen3_4b_tr
pause
