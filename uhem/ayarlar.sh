# shellcheck shell=bash
# UHeM ayarlari. Ilk kullanimda kendi hesap bilgilerinizle duzenleyin.
# Bu dosya hem kurulum betiginde hem de SLURM islerinde okunur.

# SLURM hesap (proje) adi: sbatch -A ile verilir. UHeM'in size verdigi proje adini yazin.
export UHEM_HESAP="${UHEM_HESAP:-PROJE_ADI}"

# Kuyruklar. Kaynak: UHeM kullanici notlari (a100q, gpu2dq, a100x4q). "spart" ile dogrulayin.
# a100x4q: 4 x A100 80GB, kredi tuketimi 1.5 kat; yalnizca cok GPU isteyen modeller icin.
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
export VLLM_SURUM="${VLLM_SURUM:-0.17.1}"                          # Qwen3.5 icin >= 0.17.0
export PYTHON_SURUM="3.12"

# GPU islerinde yuklenecek moduller ("module avail cuda" ile dogrulayin; vLLM tekerlegi
# kendi CUDA calisma kitaplarini getirir, modul cogunlukla yalnizca surucu uyumu icindir)
export UHEM_MODULLER="${UHEM_MODULLER:-cuda/cuda-12.1-a100q}"

# Is dugumlerinde internet olmayabilir: modeller giris dugumunde onceden indirilir.
export HF_HOME="$UHEM_KOK/hf_cache"
export XDG_CACHE_HOME="$UHEM_KOK/cache"
