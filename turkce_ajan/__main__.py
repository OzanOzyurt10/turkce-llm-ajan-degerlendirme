"""Ana deney düzeneğinin tek giriş noktası. tau2-bench ortamının Python'u ile, depo kökünden çalıştırın:

    <tau2>/.venv/bin/python -m turkce_ajan varlik indir      # BabelArena Türkçe varlıkları (sabit revizyon, üç alan)
    <tau2>/.venv/bin/python -m turkce_ajan varlik hazirla    # düzeltmeler + manifest -> veri/k4, Türkçe adlar -> veri/k4ad
    <tau2>/.venv/bin/python -m turkce_ajan varlik dogrula    # altın eylem, şema ve kimlik denetimi
    <tau2>/.venv/bin/python -m turkce_ajan paket             # dil paketlerini tau2'ye yazar ve doğrular
    <tau2>/.venv/bin/python -m turkce_ajan kademeler         # kademe tablosu
    <tau2>/.venv/bin/python -m turkce_ajan kos --alan retail airline telecom --kademe K1 K4 --on-ek ... -- [tau2 run seçenekleri]
    <tau2>/.venv/bin/python -m turkce_ajan ozet <sonuç klasörleri> --cikti ozet.csv
"""
import argparse
import sys


def main(argv=None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    if not argv or argv[0] in ("-h", "--help"):
        print(__doc__)
        return 0
    komut, geri = argv[0], argv[1:]

    if komut == "varlik":
        p = argparse.ArgumentParser(prog="turkce_ajan varlik")
        p.add_argument("adim", choices=["indir", "hazirla", "dogrula", "hepsi"])
        p.add_argument("--alan", nargs="+", default=None, help="retail airline telecom (varsayılan: hepsi)")
        p.add_argument("--zorla", action="store_true")
        a = p.parse_args(geri)
        from . import varliklar
        from . import yapilandirma as y
        secilen = a.alan or list(y.ALANLAR)
        if a.adim in ("indir", "hepsi"):
            varliklar.indir(zorla=a.zorla)
        from . import turkce_adlar
        ad_alanlari = [s for s in secilen if s in turkce_adlar.ALANLAR]
        if a.adim in ("hazirla", "hepsi"):
            varliklar.hazirla_hepsi(secilen)
            for alan in ad_alanlari:
                turkce_adlar.hazirla(alan)
        if a.adim in ("dogrula", "hepsi"):
            from . import dogrulama
            kod = dogrulama.calistir(secilen)
            for alan in ad_alanlari:
                kod |= 1 if turkce_adlar.dogrula(alan) else 0
            return kod
        return 0

    if komut == "paket":
        from . import paketler
        return paketler.calistir(geri)

    if komut == "kademeler":
        from . import yapilandirma as y
        k = y.kademeler()
        for ad, d in k["kademeler"].items():
            alanlar = [a for a in y.ALANLAR if y.kademe_alanda_var_mi(ad, a)]
            print(f"{ad:4} düzey={d['duzey']:5} dil={d['dil']:9} alanlar={','.join(alanlar)}  {d['aciklama']}")
        for alan in y.ALANLAR:
            print(f"{alan:8} {len(y.gorev_kimlikleri(alan))} görev, düzeyler: {', '.join(y.duzeyler(alan))}")
        return 0

    if komut == "kos":
        from . import kos
        return kos.calistir(geri)

    if komut == "ozet":
        from . import ozet
        return ozet.calistir(geri)

    print(f"bilinmeyen komut: {komut}\n{__doc__}")
    return 2


if __name__ == "__main__":
    sys.exit(main())
