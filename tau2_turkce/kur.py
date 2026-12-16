#!/usr/bin/env python3
"""Turkce dil paketlerini ve calistirma dosyalarini bir tau2-bench kopyasina yerlestirir.

Kullanim:
    python tau2_turkce/kur.py <tau2-bench klasoru>

Paketler tau2-bench 2.0.0 ile (commit ac0d50e8897c12788a52b16cf57cc1d148715637) hazirlanip
dogrulandi. Yerlestirdikten sonra tau2-bench klasorunde:
    uv run tau2 languages validate tr
    uv run tau2 languages validate tr-x-zor
"""
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent


def main() -> None:
    if len(sys.argv) != 2:
        print(__doc__)
        sys.exit(1)
    root = Path(sys.argv[1]).resolve()
    langs = root / "data" / "tau2" / "multilingual"
    if not langs.is_dir():
        sys.exit(f"{root} bir tau2-bench klasoru gibi gorunmuyor (data/tau2/multilingual yok).")
    for pack in (HERE / "paketler").iterdir():
        shutil.copytree(pack, langs / pack.name, dirs_exist_ok=True)
        print("paket:", langs / pack.name)
    target = root / "turkce"
    target.mkdir(exist_ok=True)
    for name in ("paket_uret.py", "tau2_analiz.py", "pilot_20.json"):
        shutil.copy2(HERE / name, target / name)
    for bat in (HERE / "windows").glob("*.bat"):
        shutil.copy2(bat, target / bat.name)
    print("calistirma dosyalari:", target)


if __name__ == "__main__":
    main()
