#!/usr/bin/env python3
"""Iki kosulun (ornegin en ve tr) basarisini gorev duzeyinde eslestirerek karsilastirir.

Miller (2024, "Adding Error Bars to Evals") onerilerine gore:
  * Her kosul icin basari orani ve gorev kumelemeli standart hata (tekrarlar ayni gorevin icinde).
  * Kosul farki gorev duzeyinde eslestirilmis farklar uzerinden hesaplanir; gorevleri yeniden
    ornekleyen bootstrap ile %95 guven araligi ve iki yonlu p degeri verilir.
  * pass^k (tau-bench): k bagimsiz denemenin hepsinin basarili olma olasiligi, gorev basina
    n denemeden C(c,k)/C(n,k) ile tahmin edilir.
  * Bos ajan tabani verilirse (--bos), hicbir sey yapmadan gecilen gorevler ayrica raporlanir
    ve sonuclar bu gorevler cikarilarak da yeniden hesaplanir (Zhu ve ark. 2025, ABC).
Sonlanmasi altyapi hatasi olan konusmalar (bos ya da bozuk model ciktisi) basarisiz sayilir.

Kullanim:
    python istatistik.py <kosu A> <kosu B> [--bos <bos ajan kosusu>] [--k 3] [--tekrar 10000]
"""
import argparse
import json
import random
from collections import defaultdict
from math import comb, sqrt
from pathlib import Path


def yukle(yol):
    yol = Path(yol)
    if yol.is_dir():
        yol = yol / "results.json"
    d = json.loads(yol.read_text(encoding="utf-8"))
    gorev = defaultdict(list)
    for s in d.get("simulations") or []:
        r = (s.get("reward_info") or {}).get("reward")
        gorev[str(s["task_id"])].append(1.0 if r == 1.0 else 0.0)
    return yol.parent.name, dict(gorev)


def oran_ve_se(gorev):
    # gorev ortalamalarinin ortalamasi; kumelemeli SE = gorev ortalamalarinin SE'si
    ort = [sum(v) / len(v) for v in gorev.values()]
    n = len(ort)
    m = sum(ort) / n
    se = sqrt(sum((x - m) ** 2 for x in ort) / (n - 1) / n) if n > 1 else float("nan")
    return m, se, n


def pass_k(gorev, k):
    deg = []
    for v in gorev.values():
        n, c = len(v), int(sum(v))
        if n >= k:
            deg.append(comb(c, k) / comb(n, k))
    return (sum(deg) / len(deg), len(deg)) if deg else (float("nan"), 0)


def eslesik(a, b, tekrar, tohum=0):
    ortak = sorted(set(a) & set(b), key=lambda x: (len(x), x))
    fark = [sum(b[t]) / len(b[t]) - sum(a[t]) / len(a[t]) for t in ortak]
    n = len(fark)
    m = sum(fark) / n
    rnd = random.Random(tohum)
    boot = []
    for _ in range(tekrar):
        o = [fark[rnd.randrange(n)] for _ in range(n)]
        boot.append(sum(o) / n)
    boot.sort()
    lo, hi = boot[int(0.025 * tekrar)], boot[int(0.975 * tekrar) - 1]
    # isaret kaydirma ile p: H0 altinda gorev farklarinin isareti simetrik
    uc = sum(1 for _ in range(tekrar)
             if abs(sum(f if rnd.random() < 0.5 else -f for f in fark) / n) >= abs(m) - 1e-12)
    se = sqrt(sum((x - m) ** 2 for x in fark) / (n - 1) / n) if n > 1 else float("nan")
    kazan = sum(1 for f in fark if f > 0)
    kayip = sum(1 for f in fark if f < 0)
    return {"n": n, "fark": m, "se": se, "ga": (lo, hi), "p": (uc + 1) / (tekrar + 1),
            "B_iyi": kazan, "A_iyi": kayip, "esit": n - kazan - kayip}


def rapor(a_ad, a, b_ad, b, k, tekrar, baslik):
    print(f"\n--- {baslik}")
    for ad, g in ((a_ad, a), (b_ad, b)):
        m, se, n = oran_ve_se(g)
        pk, nk = pass_k(g, k)
        print(f"  {ad:<45} pass^1 {100*m:5.1f} ± {100*1.96*se:4.1f}  (n={n} gorev)   pass^{k} {100*pk:5.1f} (n={nk})")
    e = eslesik(a, b, tekrar)
    print(f"  fark (B - A) {100*e['fark']:+5.1f} puan, %95 GA [{100*e['ga'][0]:+.1f}, {100*e['ga'][1]:+.1f}], "
          f"SE {100*e['se']:.1f}, p = {e['p']:.3f}  (eslesik {e['n']} gorev)")
    print(f"  gorev bazinda: B daha iyi {e['B_iyi']}, A daha iyi {e['A_iyi']}, esit {e['esit']}")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("a")
    p.add_argument("b")
    p.add_argument("--bos")
    p.add_argument("--k", type=int, default=3)
    p.add_argument("--tekrar", type=int, default=10000)
    o = p.parse_args()
    a_ad, a = yukle(o.a)
    b_ad, b = yukle(o.b)
    rapor(a_ad, a, b_ad, b, o.k, o.tekrar, "tum gorevler")
    if o.bos:
        _, z = yukle(o.bos)
        bedava = sorted((t for t, v in z.items() if sum(v) == len(v)), key=lambda x: (len(x), x))
        print(f"\nbos ajanla gecilen gorevler ({len(bedava)}): {' '.join(bedava)}")
        a2 = {t: v for t, v in a.items() if t not in bedava}
        b2 = {t: v for t, v in b.items() if t not in bedava}
        if a2 and b2:
            rapor(a_ad, a2, b_ad, b2, o.k, o.tekrar, "bos ajanla gecilen gorevler cikarilarak")


if __name__ == "__main__":
    main()
