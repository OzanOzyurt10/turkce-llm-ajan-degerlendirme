"""Ortak yollar ve yapılandırma dosyalarının okunması."""
import hashlib
import json
import os
from pathlib import Path

import yaml

PAKET = Path(__file__).resolve().parent
DEPO = PAKET.parent
# Türetilmiş veriler (indirilen ve düzeltilen varlıklar) depoya girmez.
VERI = Path(os.environ.get("TURKCE_AJAN_VERI", DEPO / "veri"))
KAYNAK = VERI / "kaynak" / "babelarena"
ALANLAR = ("retail", "airline", "telecom")


def k4(alan: str) -> Path:
    """Bir alanın düzeltilmiş Türkçe varlıkları."""
    return VERI / "k4" / alan


def turkce_dizin(alan: str, duzey: str) -> Path:
    """Türkçe varlık düzeyinin (k4, k4ad) veri dizini."""
    return VERI / duzey / alan


TURKCE_DUZEYLER = ("k4", "k4ad")


def json_oku(yol: Path):
    return json.loads(Path(yol).read_text(encoding="utf-8"))


def json_yaz(yol: Path, veri) -> None:
    Path(yol).parent.mkdir(parents=True, exist_ok=True)
    Path(yol).write_text(json.dumps(veri, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def sha256(yol: Path) -> str:
    return hashlib.sha256(Path(yol).read_bytes()).hexdigest()


def kademeler() -> dict:
    return yaml.safe_load((PAKET / "kademeler.yaml").read_text(encoding="utf-8"))


def kilit() -> dict:
    return json_oku(PAKET / "kaynak_kilidi.json")


def duzeltmeler() -> dict:
    return json_oku(PAKET / "duzeltmeler.json")


def gorev_kimlikleri(alan: str) -> list[str]:
    dosya = PAKET / kademeler()["alanlar"][alan]["gorev_kumesi"]
    return [s.strip() for s in dosya.read_text(encoding="utf-8").splitlines() if s.strip()]


def duzeyler(alan: str) -> list[str]:
    """Alanda tanımlı varlık düzeyleri (bir düzey 'alanlar' ile sınırlanabilir)."""
    return [d for d, t in kademeler()["duzeyler"].items() if alan in t.get("alanlar", ALANLAR)]


def kademe_alanda_var_mi(kademe: str, alan: str) -> bool:
    return kademeler()["kademeler"][kademe]["duzey"] in duzeyler(alan)


def alan_adi(alan: str, duzey: str) -> str:
    """tau2 kayıt adı, örn. retail_k4."""
    return f"{alan}_{duzey}"


def taban_alan(tau2_alani: str) -> str:
    """retail_k4 -> retail; kademe alanı değilse olduğu gibi."""
    taban, _, duzey = tau2_alani.rpartition("_")
    return taban if taban in ALANLAR and duzey in kademeler()["duzeyler"] else tau2_alani
