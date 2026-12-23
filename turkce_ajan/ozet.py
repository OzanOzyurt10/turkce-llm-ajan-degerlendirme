"""Koşu sonuçlarını tek tabloya toplar ve kademe karşılaştırmalarını raporlar.

    python -m turkce_ajan ozet <kayıt klasörleri...> [--cikti ozet.csv] [--bos <boş ajan koşuları...>]

Her kayıt klasörü (tau2 data/simulations/<ad>) results.json ve turkce_ajan_manifest.json taşır.
Kayıt adı '<deney>__<model>__<alan>__<kademe>' biçimindedir (alan ve kademe manifestten okunur).

Çıktılar:
  * uzun tablo (CSV): model, kademe, görev, deneme, ödül, DB ödülü, NL ödülü, sonlanma, tur, araç çağrısı
  * kademe tablosu: pass^1 ± %95 (görev kümelemeli), pass^k, yargıçsız başarı (NL_ASSERTION hariç bileşenler)
  * eşleşik karşılaştırmalar: yalnızca bir etkenin değiştiği kademe çiftleri (istatistik.py yöntemi)
"""
import argparse
import csv
import importlib.util
import json
from collections import defaultdict
from pathlib import Path

from . import yapilandirma as y

# Ardışık kademe çiftleri: her biri tek bir etkeni ölçer.
KARSILASTIRMALAR = [
    ("K1", "K2", "müşteri dili (İng. -> Türkçe)"),
    ("K1", "K3", "araç açıklamaları (İng. -> Türkçe)"),
    ("K2", "K4", "varlıklar (katalog, politika, araç, talimat Türkçe)"),
    ("K1", "K4", "tam yerelleştirme"),
    ("K2", "K2Z", "Türkçeye özgü güçlük, İng. varlıklarla"),
    ("K4", "K5", "Türkçeye özgü güçlük, Türkçe varlıklarla"),
    ("K4", "K6", "Türkçe kişi adları (doğru yazım)"),
    ("K5", "K7", "Türkçe kişi adları × Türkçe karaktersiz yazım"),
    ("K6", "K7", "Türkçe karaktersiz yazım, Türkçe adlarla"),
]
# Ad grubu kırılımı verilen karşılaştırmalar (turkce_adlar.py; 'ı' grubu ad eşleştirmesinde katlanmaz)
AD_GRUBU_KARSILASTIRMALARI = {("K5", "K7"), ("K6", "K7"), ("K4", "K6")}


def _istatistik():
    spec = importlib.util.spec_from_file_location("istatistik", y.DEPO / "tau2_turkce" / "istatistik.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def _satirlar(klasor: Path) -> list[dict]:
    sonuc = json.loads((klasor / "results.json").read_text(encoding="utf-8"))
    manifest_yolu = klasor / "turkce_ajan_manifest.json"
    manifest = json.loads(manifest_yolu.read_text(encoding="utf-8")) if manifest_yolu.exists() else {}
    parcalar = klasor.name.split("__")
    kademe = manifest.get("kademe", parcalar[-1])
    alan = manifest.get("alan", parcalar[-2] if len(parcalar) >= 2 else "?")
    model = parcalar[-3] if len(parcalar) >= 3 else klasor.name
    kaynak_yolu = y.k4(alan) / "ceviri_kaynagi.json" if alan in y.ALANLAR else None
    ceviri = y.json_oku(kaynak_yolu) if kaynak_yolu and kaynak_yolu.exists() else {}
    grup_yolu = y.turkce_dizin(alan, "k4ad") / "ad_gruplari.json" if alan in y.ALANLAR else None
    ad_gruplari = y.json_oku(grup_yolu) if grup_yolu and grup_yolu.exists() else {}
    satirlar = []
    for s in sonuc.get("simulations") or []:
        ri = s.get("reward_info") or {}
        kirilim = ri.get("reward_breakdown") or {}
        mesajlar = s.get("messages") or []
        satirlar.append({
            "kayit": klasor.name,
            "model": model,
            "alan": alan,
            "kademe": kademe,
            "gorev": str(s["task_id"]),
            "ceviri": ceviri.get(str(s["task_id"]), "babelarena"),
            "ad_grubu": ad_gruplari.get(str(s["task_id"]), {}).get("grup", "-"),
            "deneme": s.get("trial"),
            "odul": 1.0 if ri.get("reward") == 1.0 else 0.0,
            # Yargıçsız ölçüt: LLM yargıcına bağlı NL_ASSERTION dışındaki bütün bileşenler
            # (DB, ENV_ASSERTION, ACTION, COMMUNICATE). Bileşen yoksa ödülün kendisi.
            "yargicsiz": (1.0 if all(v == 1.0 for k, v in kirilim.items() if k != "NL_ASSERTION") else 0.0)
                         if any(k != "NL_ASSERTION" for k in kirilim) else (1.0 if ri.get("reward") == 1.0 else 0.0),
            "db": kirilim.get("DB"),
            "nl": kirilim.get("NL_ASSERTION"),
            "env": kirilim.get("ENV_ASSERTION"),
            "sonlanma": s.get("termination_reason"),
            "tur": sum(1 for m in mesajlar if m.get("role") in ("assistant", "user")),
            "arac_cagrisi": sum(len(m.get("tool_calls") or []) for m in mesajlar if m.get("role") == "assistant"),
        })
    return satirlar


def _bedava(bos_kayitlari: list[Path]) -> set[str]:
    """Boş ajanın bütün denemelerde geçtiği görevler, 'alan/kimlik' biçiminde."""
    sonuc: dict[str, list[float]] = defaultdict(list)
    for k in bos_kayitlari:
        for r in _satirlar(k):
            sonuc[f"{r['alan']}/{r['gorev']}"].append(r["odul"])
    return {t for t, v in sonuc.items() if v and sum(v) == len(v)}


def calistir(argv) -> int:
    p = argparse.ArgumentParser(prog="turkce_ajan ozet")
    p.add_argument("kayitlar", nargs="+", type=Path)
    p.add_argument("--cikti", type=Path)
    p.add_argument("--bos", type=Path, nargs="+", default=[],
                   help="boş ajan koşuları (alan başına): bedava geçilen görevler ayrıca çıkarılır")
    p.add_argument("--k", type=int, default=3)
    p.add_argument("--tekrar", type=int, default=10000)
    a = p.parse_args(argv)

    satirlar = [r for k in a.kayitlar for r in _satirlar(k)]
    if not satirlar:
        raise SystemExit("hiç simülasyon bulunamadı")
    if a.cikti:
        with a.cikti.open("w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=list(satirlar[0]))
            w.writeheader()
            w.writerows(satirlar)
        print("yazıldı:", a.cikti)

    ist = _istatistik()
    bedava = _bedava(a.bos) if a.bos else set()
    if bedava:
        print(f"boş ajanla geçilen görevler ({len(bedava)}): {' '.join(sorted(bedava))}")

    # (model, alan) -> kademe -> 'alan/görev' -> [ödüller]; alan '*' bütün alanların birleşimi
    tablo: dict = defaultdict(lambda: defaultdict(lambda: defaultdict(list)))
    db_tablo: dict = defaultdict(lambda: defaultdict(lambda: defaultdict(list)))
    for r in satirlar:
        anahtar = f"{r['alan']}/{r['gorev']}"
        for alan in (r["alan"], "*"):
            tablo[(r["model"], alan)][r["kademe"]][anahtar].append(r["odul"])
            db_tablo[(r["model"], alan)][r["kademe"]][anahtar].append(r["yargicsiz"])

    ad_grubu = {f"{r['alan']}/{r['gorev']}": r["ad_grubu"] for r in satirlar}
    sira = list(y.kademeler()["kademeler"])
    alan_sayisi = defaultdict(set)
    for r in satirlar:
        alan_sayisi[r["model"]].add(r["alan"])
    for (model, alan), kademeler in sorted(tablo.items(), key=lambda x: (x[0][0], x[0][1] == "*", x[0][1])):
        if alan == "*" and len(alan_sayisi[model]) < 2:
            continue
        print(f"\n=== {model} — {'bütün alanlar' if alan == '*' else alan}")
        for kademe in sorted(kademeler, key=lambda k: sira.index(k) if k in sira else 99):
            g = kademeler[kademe]
            m, se, n = ist.oran_ve_se(g)
            pk, nk = ist.pass_k(g, a.k)
            dm, _, _ = ist.oran_ve_se(db_tablo[(model, alan)][kademe])
            print(f"  {kademe:4} pass^1 {100*m:5.1f} ± {100*1.96*se:4.1f} (n={n})  pass^{a.k} {100*pk:5.1f} (n={nk})"
                  f"  yargıçsız {100*dm:5.1f}")
        for kA, kB, etken in KARSILASTIRMALAR:
            if kA in kademeler and kB in kademeler:
                for baslik, suzgec in (("tüm görevler", set()), ("boş ajanla geçilenler hariç", bedava)):
                    if baslik != "tüm görevler" and not suzgec:
                        continue
                    A = {t: v for t, v in kademeler[kA].items() if t not in suzgec}
                    B = {t: v for t, v in kademeler[kB].items() if t not in suzgec}
                    if len(set(A) & set(B)) < 2:
                        continue
                    e = ist.eslesik(A, B, a.tekrar)
                    if (kA, kB) in AD_GRUBU_KARSILASTIRMALARI and baslik == "tüm görevler":
                        for grup in ("ı", "tr_harf", "ascii", "ad_yok"):
                            Ag = {t: v for t, v in A.items() if ad_grubu.get(t) == grup}
                            Bg = {t: v for t, v in B.items() if ad_grubu.get(t) == grup}
                            if len(set(Ag) & set(Bg)) >= 2:
                                eg = ist.eslesik(Ag, Bg, a.tekrar)
                                print(f"  {kA}->{kB} [ad grubu {grup}] fark {100*eg['fark']:+5.1f} puan, %95 GA "
                                      f"[{100*eg['ga'][0]:+.1f}, {100*eg['ga'][1]:+.1f}], n={len(set(Ag) & set(Bg))}")
                    print(f"  {kA}->{kB} [{etken}; {baslik}] fark {100*e['fark']:+5.1f} puan, %95 GA "
                          f"[{100*e['ga'][0]:+.1f}, {100*e['ga'][1]:+.1f}], p={e['p']:.3f}, "
                          f"görev: {kB} iyi {e['B_iyi']} / {kA} iyi {e['A_iyi']} / eşit {e['esit']}")
    return 0
