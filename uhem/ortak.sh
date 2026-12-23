# shellcheck shell=bash
# tau2_vllm.sbatch ve sinama betiklerinin ortak islevleri
SUNUCU_PIDLERI=()
temizle() { for P in "${SUNUCU_PIDLERI[@]:-}"; do [ -n "$P" ] && kill "$P" 2>/dev/null || true; done; }
trap temizle EXIT

# modeller.tsv satirini okur: HF_MODEL GPU TP PARSER RPARSER MAXLEN
model_satiri() {
  local SATIR
  SATIR="$(awk -F'\t' -v e="$1" '$1==e' "$DEPO/uhem/modeller.tsv")"
  [ -n "$SATIR" ] || { echo "modeller.tsv icinde yok: $1" >&2; return 1; }
  IFS=$'\t' read -r _ HF_MODEL _ TP PARSER RPARSER MAXLEN _ <<<"$SATIR"
}

# sunucu_baslat <etiket> <port> <gpu listesi>
sunucu_baslat() {
  local ETIKET="$1" PORT="$2" GPULAR="$3" GUNLUK
  model_satiri "$ETIKET"
  GUNLUK="$GUNLUK_DIZINI/vllm_${ETIKET}_${SLURM_JOB_ID:-yerel}.log"
  local EK=()
  [ "$RPARSER" != "-" ] && EK+=(--reasoning-parser "$RPARSER")
  echo "vLLM: $ETIKET ($HF_MODEL) port $PORT GPU $GPULAR, gunluk $GUNLUK"
  CUDA_VISIBLE_DEVICES="$GPULAR" "$VLLM_ENV/bin/vllm" serve "$MODEL_DIZINI/$ETIKET" \
    --served-model-name "$ETIKET" --host 127.0.0.1 --port "$PORT" \
    --tensor-parallel-size "$TP" --max-model-len "$MAXLEN" --gpu-memory-utilization 0.90 \
    --enable-auto-tool-choice --tool-call-parser "$PARSER" "${EK[@]}" \
    --enable-prefix-caching --seed 0 --trust-remote-code >"$GUNLUK" 2>&1 &
  SUNUCU_PIDLERI+=($!)
  local PID=$! T=0
  until curl -sf "http://127.0.0.1:$PORT/health" >/dev/null; do
    kill -0 "$PID" 2>/dev/null || { echo "vLLM durdu, son satirlar:"; tail -n 30 "$GUNLUK"; return 1; }
    sleep 10; T=$((T + 10))
    [ $T -lt 2400 ] || { echo "vLLM 40 dakikada acilmadi"; tail -n 30 "$GUNLUK"; return 1; }
  done
  echo "vLLM hazir ($ETIKET, ${T} sn)"
}

# OpenAI anahtarini depoya yazmadan okur: ~/.config/turkce-ajan/openai_key (chmod 600)
api_anahtari_yukle() {
  [ -n "${OPENAI_API_KEY:-}" ] && return 0
  local F="$HOME/.config/turkce-ajan/openai_key"
  [ -r "$F" ] || { echo "OpenAI anahtari yok: $F (musteri api: ya da KAPSAM=tam icin gerekli)"; return 1; }
  OPENAI_API_KEY="$(tr -d '[:space:]' <"$F")"; export OPENAI_API_KEY
}
