#!/bin/bash
# UHeM on kontrolu: kurulumdan once ortamin duzenege uygun olup olmadigini olcer.
#   bash uhem/on_kontrol.sh          # giris dugumu denetimleri (hafif, saniyeler surer)
#   bash uhem/on_kontrol.sh --gpu    # + a100q'da 10 dakikalik kisa bir is: surucu, GPU, is dugumu interneti
# Ciktinin sonundaki KARARLAR bolumu, kur.sh'tan once neyin degistirilmesi gerektigini soyler.
set -uo pipefail
: "${USER:=$(id -un)}"
DEPO="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
# shellcheck disable=SC1091
source "$DEPO/uhem/ayarlar.sh"
KARAR=()
baslik() { printf '\n== %s\n' "$1"; }
var_mi() { command -v "$1" >/dev/null 2>&1 && echo "var ($(command -v "$1"))" || echo "YOK"; }
ag() { local K; K="$(curl -s -o /dev/null -w '%{http_code}' --max-time 8 "$1" 2>/dev/null)"; [ "$K" != "000" ] && echo "erisiliyor ($K)" || echo "ERISILEMIYOR"; }

baslik "Dugum ve isletim sistemi"
echo "dugum: $(hostname)"
grep -E '^(PRETTY_NAME)=' /etc/os-release 2>/dev/null
GLIBC="$(ldd --version 2>/dev/null | head -1 | grep -oE '[0-9]+\.[0-9]+$')"
echo "glibc: ${GLIBC:-bilinmiyor}"
case "$(hostname)" in altay*|*altay*) ;; *) KARAR+=("Bu dugum altay degil gibi. GPU islerini altay.uhem.itu.edu.tr'den gonderin (wiki: a100q/a100x4q altay kumesinde).");; esac

baslik "Araclar"
for K in git curl tmux screen uv sbatch squeue spart projelerim isler module; do printf '%-11s %s\n' "$K" "$(var_mi "$K")"; done
command -v tmux >/dev/null 2>&1 || command -v screen >/dev/null 2>&1 || KARAR+=("tmux da screen de yok: Claude Code ve uzun komutlar SSH kopunca durur.")

baslik "Proje ve disk"
echo "UHEM_HESAP=$UHEM_HESAP   UHEM_KOK=$UHEM_KOK"
[ "$UHEM_HESAP" = "PROJE_ADI" ] && KARAR+=("UHEM_HESAP ayarlanmamis: uhem/ayarlar.yerel.sh dosyasina 'export UHEM_HESAP=<proje adi>' yazin.")
command -v projelerim >/dev/null 2>&1 && projelerim 2>/dev/null | head -20
df -h "/ari/users/$USER" 2>/dev/null | tail -1
[ -d "/ari/users/$USER" ] || KARAR+=("/ari/users/$USER yok; UHEM_KOK'u ev dizininize gore ayarlayin.")

baslik "Giris dugumunden internet"
for U in https://pypi.org https://huggingface.co https://github.com https://api.anthropic.com https://api.openai.com https://claude.ai; do
  printf '%-28s %s\n' "$U" "$(ag "$U")"
done
[ "$(ag https://huggingface.co)" = "ERISILEMIYOR" ] && KARAR+=("Giris dugumu huggingface.co'ya erisemiyor: modeller ve BabelArena varliklari baska yoldan (rclone/scp) getirilmeli.")
[ "$(ag https://api.anthropic.com)" = "ERISILEMIYOR" ] && KARAR+=("Giris dugumu api.anthropic.com'a erisemiyor: Claude Code UHeM'de calismaz; kendi bilgisayarinizda calistirip SSH ile yonetin.")

if [ "${1:-}" = "--gpu" ]; then
  baslik "a100q'da kisa sinama isi (en fazla 10 dakika)"
  CIKTI="$(srun -A "$UHEM_HESAP" -p "$UHEM_KUYRUK_TEK" -N 1 -n 64 --gres=gpu:1 -t 00:10:00 bash -c '
    echo "dugum: $(hostname)"
    nvidia-smi --query-gpu=name,memory.total,driver_version --format=csv,noheader
    for U in https://pypi.org https://huggingface.co https://api.openai.com; do
      K=$(curl -s -o /dev/null -w "%{http_code}" --max-time 8 "$U"); echo "is dugumu -> $U : $K"; done' 2>&1)"
  echo "$CIKTI"
  SURUCU="$(echo "$CIKTI" | grep -oE ', [0-9]+\.[0-9]+(\.[0-9]+)?$' | head -1 | tr -d ', ')"
  ANA="${SURUCU%%.*}"
  if [ -z "$ANA" ]; then
    KARAR+=("GPU isi calismadi ya da surucu okunamadi; yukaridaki ciktiya bakin (hesap adi, kuyruk, kota).")
  elif [ "$ANA" -ge 580 ]; then
    echo "surucu $SURUCU: vLLM $VLLM_SURUM (CUDA 13) ile uyumlu"
  else
    KARAR+=("NVIDIA surucusu $SURUCU < 580: pip'teki vLLM >= 0.22 (CUDA 13) calismaz; daha eski vLLM'ler (CUDA 12) ise Rocky 8.5'te kurulamiyor (glibc 2.31+ ister). Secenekler: UHeM'e surucu guncellemesi sormak; Apptainer varsa vLLM'in CUDA 12 konteyner imajini denemek. Kur.sh'i calistirmadan once karar verin.")
  fi
  grep -q "api.openai.com : 000" <<<"$CIKTI" && KARAR+=("Is dugumleri internete cikamiyor: --kullanici api:... ve --yargic api:... kullanilamaz; musteri simulatoru ve yargic UHeM'de vLLM ile sunulmali.")
fi

baslik "KARARLAR"
if [ ${#KARAR[@]} -eq 0 ]; then echo "Engel gorunmuyor. Sonraki adim: bash uhem/kur.sh"; else printf -- '- %s\n' "${KARAR[@]}"; fi
