#!/bin/bash
# Model agirliklarini giris dugumunde indirir (is dugumlerinde internet olmayabilir).
#   bash uhem/model_indir.sh <etiket> [<etiket> ...]     etiketler: uhem/modeller.tsv
# Erisim izni isteyen modeller icin once "hf auth login" ile kendi token'inizi girin.
set -euo pipefail
DEPO="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
source "$DEPO/uhem/ayarlar.sh"
[ $# -ge 1 ] || { echo "kullanim: $0 <etiket> ..."; exit 1; }
for ETIKET in "$@"; do
  SATIR="$(awk -F'\t' -v e="$ETIKET" '$1==e' "$DEPO/uhem/modeller.tsv")"
  [ -n "$SATIR" ] || { echo "modeller.tsv icinde yok: $ETIKET"; exit 1; }
  HF_MODEL="$(cut -f2 <<<"$SATIR")"
  HEDEF="$MODEL_DIZINI/$ETIKET"
  echo "== $ETIKET <- $HF_MODEL"
  "$VLLM_ENV/bin/hf" download "$HF_MODEL" --local-dir "$HEDEF" \
    --exclude "*.pth" "original/*" "metal/*"
  du -sh "$HEDEF"
done
