#!/bin/bash
# Bir ajan modelini vLLM ile sunar ve tau2-bench Turkce kosularini calistirir.
# Dogrudan degil, uhem/gonder.sh ile gonderin; o, -A/-p/--gres ve asagidaki degiskenleri ayarlar.
#
# Girdi degiskenleri (gonder.sh verir):
#   AJAN           modeller.tsv etiketi (ajan)
#   KULLANICI      api:<litellm modeli>  |  vllm:<modeller.tsv etiketi>  |  ayni
#   KADEMELER      ornek: "K1 K2 K3 K4 K5 K6 K7" (tanimlar: turkce_ajan/kademeler.yaml;
#                  K6/K7 yalniz retail ve airline'da tanimli, telekomda atlanir)
#   ALANLAR        ornek: "retail airline telecom"
#   YARGIC         dogal dil iddialarini puanlayan model: kullanici (musteri simulatoruyle ayni) |
#                  api:<litellm modeli> | vllm (ajan sunucusu; onerilmez)
#   TEKRAR         gorev basina deneme sayisi (pass^k icin >= 3)
#   ESZAMANLI      ayni anda yurutulen konusma sayisi
#   DENEY          sonuc klasoru adi
#   TAU2_EK        tau2 run'a eklenecek bayraklar (istege bagli, ornegin "--num-tasks 5")
#SBATCH -J tau2-tr
#SBATCH -N 1
#SBATCH -t 2-00:00:00
#SBATCH -o %x-%j.out
set -euo pipefail
DEPO="${DEPO:?gonder.sh DEPO degiskenini vermeli}"
source "$DEPO/uhem/ayarlar.sh"
source "$DEPO/uhem/ortak.sh"

module purge >/dev/null 2>&1 || true
for M in $UHEM_MODULLER; do module load "$M" 2>/dev/null || echo "uyari: modul yuklenemedi: $M"; done
export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 VLLM_NO_USAGE_STATS=1 DO_NOT_TRACK=1
export PYTHONUTF8=1 PYTHONUNBUFFERED=1

IS_DIZINI="$SONUC_DIZINI/$DENEY"
mkdir -p "$IS_DIZINI" "$GUNLUK_DIZINI"
IFS=, read -r -a GPU_LISTESI <<<"${CUDA_VISIBLE_DEVICES:-0}"
echo "is $SLURM_JOB_ID, dugum $(hostname), GPU: ${CUDA_VISIBLE_DEVICES:-yok}"
nvidia-smi --query-gpu=name,memory.total --format=csv || true

# --- ajan sunucusu --------------------------------------------------------------
model_satiri "$AJAN"
AJAN_TP="$TP"
AJAN_GPULAR="$(IFS=,; echo "${GPU_LISTESI[*]:0:$AJAN_TP}")"
sunucu_baslat "$AJAN" 8000 "$AJAN_GPULAR"
AJAN_LLM="hosted_vllm/$AJAN"
AJAN_ARGS="{\"api_base\": \"http://127.0.0.1:8000/v1\", \"temperature\": 0.0}"

# --- musteri simulatoru --------------------------------------------------------
case "$KULLANICI" in
  ayni)
    KULLANICI_LLM="$AJAN_LLM"; KULLANICI_ARGS="$AJAN_ARGS" ;;
  vllm:*)
    K_ETIKET="${KULLANICI#vllm:}"
    model_satiri "$K_ETIKET"
    K_GPULAR="$(IFS=,; echo "${GPU_LISTESI[*]:$AJAN_TP:$TP}")"
    [ -n "$K_GPULAR" ] || { echo "musteri modeli icin GPU kalmadi"; exit 1; }
    sunucu_baslat "$K_ETIKET" 8001 "$K_GPULAR"
    KULLANICI_LLM="hosted_vllm/$K_ETIKET"
    KULLANICI_ARGS="{\"api_base\": \"http://127.0.0.1:8001/v1\", \"temperature\": 0.0}" ;;
  api:*)
    KULLANICI_LLM="${KULLANICI#api:}"; KULLANICI_ARGS='{"temperature": 0.0}'
    api_anahtari_yukle ;;
  *) echo "KULLANICI anlasilmadi: $KULLANICI"; exit 1 ;;
esac

# --- arac cagrisi on sinamasi (saatler harcanmadan once) -----------------------------
"$TAU2_DIZINI/.venv/bin/python" "$DEPO/uhem/arac_sinamasi.py" \
  --api-base http://127.0.0.1:8000/v1 --model "$AJAN" | tee "$IS_DIZINI/arac_sinamasi_${AJAN}.txt"

# --- yargic (57 gorevin 19'u dogal dil iddiasi tasir) ---------------------------------
case "$YARGIC" in
  kullanici) YARGIC_LLM="$KULLANICI_LLM"; YARGIC_ARGS="$KULLANICI_ARGS" ;;
  vllm)      YARGIC_LLM="$AJAN_LLM"; YARGIC_ARGS="$AJAN_ARGS" ;;
  api:*)     YARGIC_LLM="${YARGIC#api:}"; YARGIC_ARGS='{"temperature": 0.0}'; api_anahtari_yukle ;;
  *) echo "YARGIC anlasilmadi: $YARGIC"; exit 1 ;;
esac

# --- kosular (ana duzenek: turkce_ajan) --------------------------------------------------
cd "$DEPO"
# shellcheck disable=SC2086
"$TAU2_DIZINI/.venv/bin/python" -m turkce_ajan kos --alan ${ALANLAR:-retail airline telecom} \
  --kademe $KADEMELER --on-ek "${DENEY}__${AJAN}" \
  --yargic-llm "$YARGIC_LLM" --yargic-llm-args "$YARGIC_ARGS" -- \
  --agent-llm "$AJAN_LLM" --agent-llm-args "$AJAN_ARGS" \
  --user-llm "$KULLANICI_LLM" --user-llm-args "$KULLANICI_ARGS" \
  --communicate-scorer substring --num-trials "$TEKRAR" --max-steps 100 \
  --max-concurrency "$ESZAMANLI" --auto-resume ${TAU2_EK:-} 2>&1 | tail -n 200
# Kayit adi: <deney>__<ajan>__<alan>__<kademe>
for KLASOR in "$TAU2_DIZINI"/data/simulations/"${DENEY}__${AJAN}"__*__*; do
  [ -d "$KLASOR" ] && cp -R "$KLASOR" "$IS_DIZINI/"
done

# --- ozet ve analiz -------------------------------------------------------------------
"$TAU2_DIZINI/.venv/bin/python" -m turkce_ajan ozet "$IS_DIZINI"/${DENEY}__${AJAN}__*__* \
  --cikti "$IS_DIZINI/ozet_${AJAN}.csv" > "$IS_DIZINI/ozet_${AJAN}.txt" 2>&1 || true
cd "$TAU2_DIZINI"
.venv/bin/python "$DEPO/tau2_turkce/tau2_analiz.py" "$IS_DIZINI"/${DENEY}__${AJAN}__* > "$IS_DIZINI/analiz_${AJAN}.txt" 2>&1 || true
.venv/bin/python "$DEPO/tau2_turkce/persona_denetimi.py" "$IS_DIZINI"/${DENEY}__${AJAN}__* > "$IS_DIZINI/persona_${AJAN}.txt" 2>&1 || true
echo "bitti: $IS_DIZINI"
