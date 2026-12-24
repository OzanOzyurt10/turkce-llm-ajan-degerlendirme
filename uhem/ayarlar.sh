# shellcheck shell=bash
# UHeM ayarlari. Ilk kullanimda kendi hesap bilgilerinizle duzenleyin.
# Bu dosya hem kurulum betiginde hem de SLURM islerinde okunur.
# Kisisel degerler (proje adi gibi) depoya yazilmaz: uhem/ayarlar.yerel.sh dosyasina
# "export UHEM_HESAP=..." seklinde yazin; o dosya .gitignore'dadir ve once okunur.
_AYAR_DIZINI="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck disable=SC1091
[ -f "$_AYAR_DIZINI/ayarlar.yerel.sh" ] && source "$_AYAR_DIZINI/ayarlar.yerel.sh"

# SLURM hesap (proje) adi: sbatch -A ile verilir. UHeM'in size verdigi proje adini yazin.
export UHEM_HESAP="${UHEM_HESAP:-PROJE_ADI}"

# Kuyruklar (UHeM wiki, "Altay sistemine is vermek"): islerin hepsi altay kumesinde.
#   a100q   : a101-a130, 1 x A100 80GB PCIe, 64 cekirdek, 512 GB, en fazla 10 gun
#   a100x4q : a141-a150, 4 x A100 80GB NVLink, 64 cekirdek, 1 TB, en fazla 10 gun
# Dugumun tamami ayrilir; cekirdek sayisi 64'un kati istenir. Giris dugumunde is calistirilmaz.
export UHEM_KUYRUK_TEK="${UHEM_KUYRUK_TEK:-a100q}"
export UHEM_KUYRUK_COK="${UHEM_KUYRUK_COK:-a100x4q}"

# Calisma kok dizini (modeller, ortamlar, sonuclar burada durur)
export UHEM_KOK="${UHEM_KOK:-/ari/users/$USER/turkce-ajan}"
export MODEL_DIZINI="$UHEM_KOK/modeller"
export TAU2_DIZINI="$UHEM_KOK/tau2-bench"
export VLLM_ENV="$UHEM_KOK/env/vllm"
export SONUC_DIZINI="$UHEM_KOK/sonuclar"
export GUNLUK_DIZINI="$UHEM_KOK/gunlukler"

# Surumler: deneyler bu surumlere sabitlenir (tekrarlanabilirlik)
export TAU2_COMMIT="ac0d50e8897c12788a52b16cf57cc1d148715637"   # tau2-bench 2.0.0
# vLLM 0.22 ve sonrasi manylinux_2_28 tekerlegi verir (Rocky Linux 8.5'in glibc 2.28'i ile kurulur;
# 0.15-0.19 glibc 2.31, 0.20 glibc 2.35 ister ve kurulamaz). Bu surumler CUDA 13 ile gelir ve
# NVIDIA surucusu >= 580 ister. Surucu daha eskiyse uhem/on_kontrol.sh uyarir.
export VLLM_SURUM="${VLLM_SURUM:-0.35.0}"
export PYTHON_SURUM="3.12"

# GPU islerinde yuklenecek moduller ("module avail cuda" ile dogrulayin; vLLM tekerlegi
# kendi CUDA calisma kitaplarini getirir, modul cogunlukla yalnizca surucu uyumu icindir)
export UHEM_MODULLER="${UHEM_MODULLER:-cuda/cuda-12.1-a100q}"

# Is dugumlerinde internet olmayabilir: modeller giris dugumunde onceden indirilir.
export HF_HOME="$UHEM_KOK/hf_cache"
export XDG_CACHE_HOME="$UHEM_KOK/cache"
