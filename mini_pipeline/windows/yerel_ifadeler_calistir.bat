@echo off
cd /d "%~dp0"
set PYTHONUTF8=1
set PYTHONUNBUFFERED=1
echo qwen3:4b ile 6 gorev x 3 bicim x 3 soyleyis = 54 deneme (yaklasik 45 dakika)
python mini_pipeline.py --model ollama_chat/qwen3:4b --out sonuc_qwen3_4b_ifadeler.jsonl --devam
python analiz.py sonuc_qwen3_4b_ifadeler.jsonl sonuc_qwen3_4b_x3.jsonl --kalanlar > analiz_ozet_qwen3_4b.txt
type analiz_ozet_qwen3_4b.txt
pause
