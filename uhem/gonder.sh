#!/bin/bash
# Bir deney isini SLURM'a gonderir.
#   bash uhem/gonder.sh <ajan etiketi> [secenekler]
# Secenekler (ortam degiskeni olarak da verilebilir):
#   --kullanici api:gpt-4.1-2025-04-14 | vllm:<etiket> | ayni   (varsayilan: api:gpt-4.1-2025-04-14)
#   --kademeler "K1 K2 K3 K4 K5 K6 K7"   --alanlar "retail airline telecom"
#   --yargic kullanici|api:<model>|vllm   --tekrar 3
#   --eszamanli 8                  --deney ana1         --sure 2-00:00:00
#   --tau2-ek "--num-tasks 5"     (tau2 run'a eklenecek bayraklar; ornegin kisa bir sinama icin)
#   --kuru                         (sbatch komutunu yazar, gondermez)
set -euo pipefail
DEPO="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
source "$DEPO/uhem/ayarlar.sh"
[ $# -ge 1 ] || { sed -n 2,10p "$0"; exit 1; }
AJAN="$1"; shift
KULLANICI="${KULLANICI:-api:gpt-4.1-2025-04-14}"; KADEMELER="${KADEMELER:-K1 K2 K3 K4 K5 K6 K7}"
ALANLAR="${ALANLAR:-retail airline telecom}"
YARGIC="${YARGIC:-kullanici}"; TEKRAR="${TEKRAR:-3}"; ESZAMANLI="${ESZAMANLI:-8}"
DENEY="${DENEY:-deney_$(date +%Y%m%d)}"; SURE="${SURE:-2-00:00:00}"; TAU2_EK="${TAU2_EK:-}"; KURU=0
while [ $# -gt 0 ]; do
  case "$1" in
    --kullanici) KULLANICI="$2"; shift 2 ;;  --kademeler) KADEMELER="$2"; shift 2 ;;
    --alanlar) ALANLAR="$2"; shift 2 ;;
    --yargic) YARGIC="$2"; shift 2 ;;        --tekrar) TEKRAR="$2"; shift 2 ;;
    --eszamanli) ESZAMANLI="$2"; shift 2 ;;  --deney) DENEY="$2"; shift 2 ;;
    --sure) SURE="$2"; shift 2 ;;            --kuru) KURU=1; shift ;;
    --tau2-ek) TAU2_EK="$2"; shift 2 ;;
    *) echo "bilinmeyen secenek: $1"; exit 1 ;;
  esac
done
gpu_sayisi() { awk -F'\t' -v e="$1" '$1==e {print $3}' "$DEPO/uhem/modeller.tsv"; }
G="$(gpu_sayisi "$AJAN")"; [ -n "$G" ] || { echo "modeller.tsv icinde yok: $AJAN"; exit 1; }
case "$KULLANICI" in
  vllm:*) GK="$(gpu_sayisi "${KULLANICI#vllm:}")"; [ -n "$GK" ] || { echo "yok: $KULLANICI"; exit 1; }; G=$((G + GK)) ;;
esac
[ "$G" -le 4 ] || { echo "toplam $G GPU gerekiyor; bir dugumde en fazla 4 var"; exit 1; }
if [ "$G" -eq 1 ]; then KUYRUK="$UHEM_KUYRUK_TEK"; else KUYRUK="$UHEM_KUYRUK_COK"; fi
# UHeM dugumun tamamini ayirir ve 64'un katlari ister (a100q ve a100x4q dugumleri 64 cekirdekli)
CPU=64
KOMUT=(sbatch -A "$UHEM_HESAP" -p "$KUYRUK" --gres="gpu:$G" -n "$CPU" -t "$SURE"
       -J "tau2-$AJAN" -D "$GUNLUK_DIZINI"
       --export="ALL,DEPO=$DEPO,AJAN=$AJAN,KULLANICI=$KULLANICI,KADEMELER=$KADEMELER,ALANLAR=$ALANLAR,YARGIC=$YARGIC,TEKRAR=$TEKRAR,ESZAMANLI=$ESZAMANLI,DENEY=$DENEY,TAU2_EK=$TAU2_EK"
       "$DEPO/uhem/tau2_vllm.sbatch")
echo "${KOMUT[*]}"
[ "$KURU" -eq 1 ] && exit 0
mkdir -p "$GUNLUK_DIZINI"
"${KOMUT[@]}"
