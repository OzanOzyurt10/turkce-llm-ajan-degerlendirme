#!/usr/bin/env python3
"""Normalleştirme katmanını mini düzenekteki tüm Türkçe söyleyişler üzerinde sınar.

Çalıştırma:  python test_normallestirme.py
Her Türkçe söyleyiş için katmanın bulduğu tarih ve sayıların görevin beklenen
değeriyle uyuşup uyuşmadığını ve gereksiz not eklenip eklenmediğini denetler.
"""
from datetime import date

from mini_pipeline import TASKS, TODAY, phrasings
from normallestirme import normallestir, sayilari_bul, tarihleri_bul

BUGUN = date.fromisoformat(TODAY)
BEKLENEN = {  # görev -> (beklenen tarihler, beklenen sayılar)
    "T1_bu_cuma": ({"2026-11-20"}, set()),
    "T2_sube": (set(), set()),
    "T3_olumsuzluk": (set(), set()),
    "T4_isimle_arama": ({"2026-11-17"}, set()),
    "T5_sayi_bicimi": (set(), {1250.5}),
    "T6_haftaya_sali": ({"2026-11-24"}, set()),
}


def main():
    hata = 0
    for t in TASKS:
        want_d, want_n = BEKLENEN[t["id"]]
        for v in ("tr", "tr_hard"):
            for i, metin in enumerate(phrasings(t, v), 1):
                got_d = {x[2].isoformat() for x in tarihleri_bul(metin, BUGUN)}
                got_n = {round(x[2], 2) for x in sayilari_bul(metin)}
                ok = got_d == want_d and got_n == want_n
                hata += not ok
                print(f"{'ok ' if ok else 'HATA'} {t['id']:<16} {v:<7} {i}  tarih={sorted(got_d)} sayi={sorted(got_n)}  | {metin}")
    # Katman yazılırken görülmemiş ifadeler (bugün: 16 Kasım 2026 Pazartesi)
    ayri = [
        ("gelecek haftanın perşembesi gelsin", {"2026-11-26"}, set()),
        ("haftaya cumartesiye alın", {"2026-11-28"}, set()),
        ("pazartesi günü teslim edin", {"2026-11-23"}, set()),
        ("bugün gelebilir mi", {"2026-11-16"}, set()),
        ("öbür gün olsun", {"2026-11-18"}, set()),
        ("bu çarşamba evdeyim", {"2026-11-18"}, set()),
        ("onumuzdeki haftanin carsambasi uygun", {"2026-11-25"}, set()),
        ("tutar 3.499,90 TL olsun", set(), {3499.9}),
        ("iki bin beş yüz lira yapın", set(), {2500.0}),
        ("yüz elli lira kırk kuruş olsun", set(), {150.4}),
        ("bir siparişim var, kargom gelmedi", set(), set()),
        ("12.500 TL'lik siparişi iptal edin", set(), {12500.0}),
        ("TR100200302 nolu kargo 20.11.2026 tarihinde gelsin", {"2026-11-20"}, set()),
        ("teslimatı 24 Kasım'a alın", {"2026-11-24"}, set()),
        ("3 ocakta evde olurum", {"2027-01-03"}, set()),
    ]
    print("\nKatman yazılırken görülmemiş ifadeler:")
    for metin, want_d, want_n in ayri:
        got_d = {x[2].isoformat() for x in tarihleri_bul(metin, BUGUN)}
        got_n = {round(x[2], 2) for x in sayilari_bul(metin)}
        ok = got_d == want_d and got_n == want_n
        hata += not ok
        print(f"{'ok ' if ok else 'HATA'} tarih={sorted(got_d)} sayi={sorted(got_n)}  | {metin}")
    print()
    print(normallestir("TR100200302 haftaya saliya kalsin", BUGUN))
    print(f"\n{hata} hata")
    return hata


if __name__ == "__main__":
    raise SystemExit(1 if main() else 0)
