"""Varlık doğrulaması: yerelleştirilmiş düzey, kanonik düzeyle aynı görevi mi tanımlıyor? (üç alan)

Denetimler (J-τ'nun görev onarımı ve SEATauBench'in korunan değer denetiminin karşılığı):
  1. Araç şemaları : k3/k4 araçlarının parametre şemaları, açıklamalar dışında kanonikle aynı mı?
  2. Altın eylemler: Görevin altın eylemleri iki ortamda da aynı adımlarda mı hata veriyor,
                     veritabanında (telekomda kullanıcı cihazında da) aynı alanları mı değiştiriyor?
  3. Kimlikler     : Kanonik talimattaki kimlikler (sipariş, kullanıcı, ürün, rezervasyon, uçuş,
                     telefon, e-posta, posta kodu, tarih) Türkçe talimatta aynen var mı, eksiz mi?
  4. Kişi adları   : Veritabanındaki kişi adları Türkçe talimatta çevrilmeden ve eke yapışmadan geçiyor mu?
                     (BabelArena'da 'Lei' → 'Çelenk', 'Ahmed' → 'Ahmet' gibi çeviriler yakalandı.)
Sert hata varsa çıkış kodu 1'dir; uyarılar raporlanır.
"""
import copy
import json
import re

from . import alanlar
from . import yapilandirma as y

KIMLIK_DESENLERI = [
    r"#W\d{7}",                                        # perakende sipariş
    r"\b[a-z]+_[a-z]+_\d{4}\b",                        # kullanıcı
    r"\b\d{10}\b",                                     # ürün / çeşit
    r"[\w.+-]+@[\w-]+(?:\.[A-Za-z]+)+",                # e-posta
    r"\b\d{5}\b",                                      # posta kodu
    r"\bHAT\d{3}\b",                                   # uçuş
    r"\b(?=[A-Z0-9]*\d)(?=[A-Z0-9]*[A-Z])[A-Z0-9]{6}\b",  # rezervasyon
    r"\b\d{3}-\d{3}-\d{4}\b",                          # telefon
    r"\b\d{4}-\d{2}-\d{2}\b",                          # ISO tarih
]
# Kimliğe kesmesiz yapışmış Türkçe ek (simülatör kimliği yanlış kopyalayabilir)
YAPISIK = re.compile(r"(?:#W\d{7}|\b[a-z]+_[a-z]+_\d{4}|\b\d{10}|\bHAT\d{3}|\b\d{3}-\d{3}-\d{4})[a-zçğıöşü]")


def _aciklamasiz(sema):
    if isinstance(sema, dict):
        return {k: _aciklamasiz(v) for k, v in sema.items() if k not in ("description", "title")}
    if isinstance(sema, list):
        return [_aciklamasiz(v) for v in sema]
    return sema


def arac_semalari(alan: str) -> list[str]:
    hatalar = []
    kanonik = {t.name: t.openai_schema for t in alanlar.ortam_kurucusu(alan, "k1")().get_tools()}
    for duzey in ("k3", "k4"):
        ad = y.alan_adi(alan, duzey)
        araclar = {t.name: t.openai_schema for t in alanlar.ortam_kurucusu(alan, duzey)().get_tools()}
        if araclar.keys() != kanonik.keys():
            hatalar.append(f"{ad}: araç listesi farklı")
        for arac, sema in araclar.items():
            if _aciklamasiz(sema["function"]["parameters"]) != _aciklamasiz(kanonik[arac]["function"]["parameters"]):
                hatalar.append(f"{ad}.{arac}: parametre şeması farklı")
            if sema["function"]["description"] == kanonik[arac]["function"]["description"]:
                hatalar.append(f"{ad}.{arac}: açıklama çevrilmemiş")
    return hatalar


def _degisen_yollar(once, sonra, yol=""):
    if isinstance(once, dict) and isinstance(sonra, dict):
        yollar = set()
        for k in set(once) | set(sonra):
            if k not in once or k not in sonra:
                yollar.add(f"{yol}/{k}")
            else:
                yollar |= _degisen_yollar(once[k], sonra[k], f"{yol}/{k}")
        return yollar
    if isinstance(once, list) and isinstance(sonra, list) and len(once) == len(sonra):
        yollar = set()
        for i, (a, b) in enumerate(zip(once, sonra)):
            yollar |= _degisen_yollar(a, b, f"{yol}/{i}")
        return yollar
    return set() if once == sonra else {yol}


def _durum(ortam) -> dict:
    d = {"db": ortam.tools.db.model_dump()}
    if getattr(ortam, "user_tools", None) is not None and getattr(ortam.user_tools, "db", None) is not None:
        d["kullanici"] = ortam.user_tools.db.model_dump()
    return copy.deepcopy(d)


def _oynat(kurucu, gorev):
    ortam = kurucu()
    ilk = gorev.initial_state
    if ilk:
        ortam.set_state(ilk.initialization_data, ilk.initialization_actions, [])
    once = _durum(ortam)
    hatalar = []
    for i, eylem in enumerate(gorev.evaluation_criteria.actions or []):
        try:
            ortam.make_tool_call(eylem.name, requestor=eylem.requestor, **eylem.arguments)
            if hasattr(ortam, "sync_tools"):
                ortam.sync_tools()
            hatalar.append(None)
        except Exception as e:  # puanlayıcı da hatayı atlayıp sürer
            hatalar.append(f"{i}:{eylem.name}: {e}")
    return hatalar, _degisen_yollar(once, _durum(ortam))


def _puanlanan(eylem):
    """Puanlayıcının gerçekten karşılaştırdığı kısım (compare_args yoksa bütün argümanlar)."""
    args = eylem.arguments if eylem.compare_args is None else {
        k: v for k, v in eylem.arguments.items() if k in eylem.compare_args}
    return eylem.name, eylem.requestor, args


def _kimlikler(metin: str) -> set[str]:
    return {m for desen in KIMLIK_DESENLERI for m in re.findall(desen, metin)}


def _talimat(gorev) -> str:
    return json.dumps(gorev.user_scenario.model_dump(), ensure_ascii=False)


def _kisi_adlari(alan: str) -> set[str]:
    """Kanonik veritabanındaki kişi adları (perakende/havayolu kullanıcıları ve yolcular, telekom müşterileri)."""
    from .varliklar import _toml_ya_da_json, kanonik
    db = _toml_ya_da_json(kanonik(alan)["db"])
    metin = json.dumps(db, ensure_ascii=False)
    adlar = set(re.findall(r'"(?:first_name|last_name)": "([^"]+)"', metin))
    for tam in re.findall(r'"full_name": "([^"]+)"', metin):
        adlar |= set(tam.split())
    return adlar


def _ad_denetimi(adlar: set[str], en_metin: str, tr_metin: str) -> list[str]:
    """Kanonik talimattaki kişi adları Türkçe talimatta aynen ve eksiz (ya da kesmeyle) geçmeli."""
    en_metin = re.sub(KIMLIK_DESENLERI[3], "", en_metin)
    gecen = set(re.findall(r"\b([A-Z][a-z]+)\b", en_metin)) & adlar
    return sorted(a for a in gecen if not re.search(rf"\b{a}(?![a-zçğıöşü])", tr_metin))


def altin_eylemler(alan: str) -> tuple[list[str], list[str], list[dict]]:
    sert, uyari, satirlar = [], [], []
    kisi_adlari = _kisi_adlari(alan)
    kanonik = {g.id: g for g in alanlar.gorevler(alan, "kanonik")}
    turkce = {g.id: g for g in alanlar.gorevler(alan, "tr")}
    if kanonik.keys() != turkce.keys():
        sert.append(f"{alan}: görev kimlikleri farklı")
    k1, k4 = alanlar.ortam_kurucusu(alan, "k1"), alanlar.ortam_kurucusu(alan, "k4")
    for gid in kanonik:
        en, tr = kanonik[gid], turkce[gid]
        en_eylem = [_puanlanan(a) for a in en.evaluation_criteria.actions or []]
        tr_eylem = [_puanlanan(a) for a in tr.evaluation_criteria.actions or []]
        if en_eylem != tr_eylem:
            fark = [(a, b) for a, b in zip(en_eylem, tr_eylem) if a != b][:2]
            sert.append(f"{alan} {gid}: puanlanan altın eylemler kanonikten farklı {fark}")
        en_ilk = json.dumps((en.initial_state.model_dump() if en.initial_state else None), sort_keys=True)
        tr_ilk = json.dumps((tr.initial_state.model_dump() if tr.initial_state else None), sort_keys=True)
        if en_ilk != tr_ilk:
            uyari.append(f"{alan} {gid}: başlangıç durumu kanonikten farklı")
        h_en, d_en = _oynat(k1, en)
        h_tr, d_tr = _oynat(k4, tr)
        hata_ornegi_ayni = [h is None for h in h_en] == [h is None for h in h_tr]
        if not hata_ornegi_ayni:
            sert.append(f"{alan} {gid}: altın eylem hataları farklı; en={h_en} tr={h_tr}")
        if d_en != d_tr:
            sert.append(f"{alan} {gid}: değişen alanlar farklı; yalnız en={sorted(d_en - d_tr)[:4]} "
                        f"yalnız tr={sorted(d_tr - d_en)[:4]}")
        eksik = sorted(_kimlikler(_talimat(en)) - _kimlikler(_talimat(tr)))
        if eksik:
            sert.append(f"{alan} {gid}: Türkçe talimatta eksik kimlik {eksik}")
        yapisik = YAPISIK.findall(_talimat(tr))
        if yapisik:
            sert.append(f"{alan} {gid}: kimliğe kesmesiz yapışık ek {yapisik}")
        ad_eksik = _ad_denetimi(kisi_adlari, _talimat(en), _talimat(tr))
        if ad_eksik:
            sert.append(f"{alan} {gid}: Türkçe talimatta kişi adı değişmiş ya da eke yapışmış {ad_eksik}")
            eksik = eksik or ad_eksik
        satirlar.append({"alan": alan, "gorev": gid, "eylem": len(en_eylem), "durum_degistiren": bool(d_en),
                         "altin_hata": sum(h is not None for h in h_en),
                         "tutarli": hata_ornegi_ayni and d_en == d_tr and not eksik and not yapisik})
    return sert, uyari, satirlar


def calistir(secilen=y.ALANLAR) -> int:
    alanlar.kaydet()
    tum_sert, tum_uyari, tum_satir = [], [], []
    for alan in secilen:
        sert = arac_semalari(alan)
        s2, uyari, satirlar = altin_eylemler(alan)
        sert += s2
        ozet = {"gorev": len(satirlar), "durum_degistirmeyen": sum(not s["durum_degistiren"] for s in satirlar),
                "tutarli": sum(s["tutarli"] for s in satirlar), "sert_hata": len(sert), "uyari": len(uyari)}
        y.json_yaz(y.k4(alan) / "dogrulama.json",
                   {"ozet": ozet, "sert_hatalar": sert, "uyarilar": uyari, "gorevler": satirlar})
        print(f"{alan:8} {json.dumps(ozet, ensure_ascii=False)}")
        tum_sert += sert
        tum_uyari += uyari
        tum_satir += satirlar
    for s in tum_sert:
        print("HATA ", s)
    for u in tum_uyari[:30]:
        print("uyarı", u)
    if len(tum_uyari) > 30:
        print(f"... {len(tum_uyari) - 30} uyarı daha (veri/k4/<alan>/dogrulama.json)")
    return 1 if tum_sert else 0
