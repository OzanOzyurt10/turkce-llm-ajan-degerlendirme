#!/bin/bash
# Tek seferlik kurulum. UHeM giris dugumunde (internet olan yerde) calistirin:
#   bash uhem/kur.sh
# Yaptiklari: uv kurar, tau2-bench'i sabit surumde indirir, Turkce varliklari indirip dogrular,
# kademe paketlerini yerlestirir,
# vLLM icin ayri bir Python ortami kurar. tau2 ve vLLM ayri ortamlarda durur, cunku
# bagimliliklari (litellm, openai, pydantic surumleri) cakisabilir.
set -euo pipefail
DEPO="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
source "$DEPO/uhem/ayarlar.sh"

mkdir -p "$UHEM_KOK" "$MODEL_DIZINI" "$SONUC_DIZINI" "$GUNLUK_DIZINI" "$HF_HOME" "$XDG_CACHE_HOME" "$(dirname "$VLLM_ENV")"

if ! command -v uv >/dev/null 2>&1; then
  echo "[1/4] uv kuruluyor"
  curl -LsSf https://astral.sh/uv/install.sh | sh
  export PATH="$HOME/.local/bin:$PATH"
else
  echo "[1/4] uv hazir: $(uv --version)"
fi

echo "[2/4] tau2-bench $TAU2_COMMIT"
if [ ! -d "$TAU2_DIZINI/.git" ]; then
  git clone https://github.com/sierra-research/tau2-bench.git "$TAU2_DIZINI"
fi
git -C "$TAU2_DIZINI" fetch --quiet origin
git -C "$TAU2_DIZINI" checkout --quiet "$TAU2_COMMIT"
(cd "$TAU2_DIZINI" && uv sync --python "$PYTHON_SURUM")

echo "[3/4] Ana duzenek: varliklar (BabelArena, sabit surum) ve kademe paketleri"
(cd "$DEPO" && "$TAU2_DIZINI/.venv/bin/python" -m turkce_ajan varlik hepsi)
(cd "$DEPO" && "$TAU2_DIZINI/.venv/bin/python" -m turkce_ajan paket)
# Eski mini duzenek paketleri (pilotla karsilastirma icin)
"$TAU2_DIZINI/.venv/bin/python" "$DEPO/tau2_turkce/kur.py" "$TAU2_DIZINI"

echo "[4/4] vLLM $VLLM_SURUM ortami"
if [ ! -x "$VLLM_ENV/bin/vllm" ]; then
  uv venv --python "$PYTHON_SURUM" "$VLLM_ENV"
  VIRTUAL_ENV="$VLLM_ENV" uv pip install "vllm==$VLLM_SURUM" "huggingface_hub[cli]"
fi
"$VLLM_ENV/bin/python" -c "import vllm; print('vllm', vllm.__version__)"

echo
echo "Kurulum tamam. Sonraki adim: modelleri indirin"
echo "  bash uhem/model_indir.sh qwen35-27b"
