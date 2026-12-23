"""Kademe dil paketlerini üretir, tau2 veri dizinine yazar ve tau2'nin kendi yükleyicisiyle doğrular.

  en-x-k    : K1 ve K3 (müşteri İngilizce); tau2'nin 'en' paketinin kişilikleri
  tr-x-k2   : K2  (Türkçe müşteri, İngilizce varlıklar)
  tr-x-k2z  : K2Z (K2 + gündelik, Türkçe karaktersiz yazım)
  tr-x-k4   : K4  (Türkçe müşteri, Türkçe varlıklar)
  tr-x-k5   : K5  (K4 + gündelik yazım)

Her paket üç alanın (retail, airline, telecom) ilgili düzeyine bağlanır, 'canonical_scenario: false'
ile: ortam, veritabanı ve politika alanın kendi kurucusundan (alanlar.py) gelir. Türkçe paketler aynı
iki kişiliği aynı sırayla taşır; kişilik seçimi tohum ve görev kimliğiyle belirlendiğinden her Türkçe
kademede aynı görev aynı kişilikle oynanır.
"""
import argparse
import importlib.util

import re

import yaml

from . import yapilandirma as y

# Alan terimleri: (İngilizce, Türkçe, not). Perakende terimleri tau2_turkce/paket_uret.py'dedir.
TERIMLER = {
    "airline": [
        ("reservation / booking", "rezervasyon", ""),
        ("reservation ID", "rezervasyon kodu", "also 'PNR'"),
        ("flight", "uçuş", ""),
        ("flight number", "uçuş numarası", "also 'sefer numarası'"),
        ("one-way", "tek yön", ""),
        ("round trip", "gidiş-dönüş", ""),
        ("cabin class", "kabin sınıfı", ""),
        ("basic economy", "basic economy", "natives often keep the fare name, or say 'en ucuz ekonomi'"),
        ("economy", "ekonomi", ""),
        ("business", "business", "brand-like class name, kept as is"),
        ("passenger", "yolcu", ""),
        ("date of birth", "doğum tarihi", ""),
        ("checked bag", "bagaj", "also 'valiz'; 'kabin bagajı' is carry-on"),
        ("travel insurance", "seyahat sigortası", ""),
        ("cancel", "iptal etmek", ""),
        ("change / modify", "değiştirmek", ""),
        ("refund", "para iadesi", "also 'paramı geri almak'"),
        ("delayed flight", "rötarlı uçuş", "also 'uçuşum rötar yaptı'"),
        ("cancelled flight", "iptal edilen uçuş", ""),
        ("connecting flight / layover", "aktarmalı uçuş", "also 'aktarma'"),
        ("nonstop flight", "direkt uçuş", "also 'aktarmasız'"),
        ("membership level (gold, silver, regular)", "üyelik seviyesi (gold, silver, regular)", ""),
        ("compensation", "tazminat", ""),
        ("travel certificate / voucher", "seyahat kuponu", "also 'hediye çeki'"),
        ("payment method", "ödeme yöntemi", ""),
        ("credit card", "kredi kartı", ""),
        ("gift card", "hediye kartı", ""),
        ("human agent", "müşteri temsilcisi", "also 'gerçek bir kişi' or 'yetkili biri'"),
    ],
    "telecom": [
        ("phone line", "hat", "also 'telefon hattım'"),
        ("phone number", "telefon numarası", ""),
        ("mobile data", "mobil veri", "also 'internet', 'mobil internet'"),
        ("no signal / no service", "sinyal yok", "also 'telefonum çekmiyor', 'şebeke yok'"),
        ("slow internet", "internet yavaş", ""),
        ("roaming", "yurt dışı dolaşım", "also 'roaming'"),
        ("airplane mode", "uçak modu", ""),
        ("Wi-Fi calling", "Wi-Fi araması", ""),
        ("SIM card", "SIM kart", ""),
        ("APN settings", "APN ayarları", ""),
        ("MMS / picture message", "MMS", "also 'resimli mesaj'"),
        ("restart / reboot", "yeniden başlatmak", "also 'kapatıp açmak'"),
        ("settings", "ayarlar", ""),
        ("app permissions", "uygulama izinleri", ""),
        ("data plan", "tarife", "also 'paket'"),
        ("data limit / data usage", "kota", "also 'internet kotam doldu'"),
        ("data refuel / top-up", "ek paket", "also 'ek internet paketi'"),
        ("bill", "fatura", ""),
        ("overdue bill", "gecikmiş fatura", ""),
        ("payment", "ödeme", ""),
        ("suspended line", "askıya alınmış hat", "also 'hattım kapatılmış'"),
        ("customer ID", "müşteri numarası", ""),
        ("human agent", "müşteri temsilcisi", "also 'gerçek bir kişi' or 'yetkili biri'"),
    ],
}

KIMLIK_TURLERI = {
    "retail": "user IDs, order numbers (such as #W1234567), item and product IDs, email addresses and zip codes",
    "airline": "user IDs, reservation codes (such as 8JX2WO), flight numbers (such as HAT170), dates, "
               "email addresses and payment IDs",
    "telecom": "phone numbers (such as 555-123-2002), customer IDs, line IDs, bill IDs and dates",
}


def _paket_uret():
    """tau2_turkce/paket_uret.py'deki kişilik ve perakende yönerge tanımları (tek kaynak)."""
    yol = y.DEPO / "tau2_turkce" / "paket_uret.py"
    spec = importlib.util.spec_from_file_location("paket_uret", yol)
    modul = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modul)
    return modul


def _tau2_kok():
    import tau2.utils
    return tau2.utils.DATA_DIR / "tau2" / "multilingual"


def _gundelik_yazim() -> list[str]:
    return ["", "### Casual typing (applies to everything you write)",
            "Even the Turkish terms above are typed in your casual phone style: without Turkish-"
            "specific letters and mostly lowercase."]


def yonerge(alan: str, zor: bool, varliklar_tr: bool) -> str:
    """Müşteri simülatörüne giden alan yönergesi."""
    pu = _paket_uret()
    if alan == "retail":
        if not varliklar_tr:
            return pu.text_guidelines(zor)
        tam = pu.text_guidelines(zor)
        bas, _, kalan = tam.partition("### Products and options")
        urun = ("### Products and options\n"
                "The store's catalog is in Turkish. Refer to products and option values the way your "
                "instructions name them, in natural Turkish; matching them to the catalog is the agent's job.\n")
        zor_kismi = kalan[kalan.index("### Casual typing"):] if "### Casual typing" in kalan else ""
        return bas + urun + ("\n" + zor_kismi if zor_kismi else "")

    satirlar = ["## LANGUAGE LOCALIZATION (Turkish)", "",
                "### Dates, numbers and amounts",
                "Write every date, number and amount with Turkish conventions and never mix English and "
                "Turkish words inside one value. Dates as '15 Mayıs 2024'; amounts with the currency word "
                "after the number, a decimal comma and a dot for thousands: '45,50 dolar', '1.250,75 dolar'.",
                "",
                "### Identifiers stay exact",
                f"Keep {KIMLIK_TURLERI[alan]} character-exact as given in your instructions: never "
                "translate, re-space or reformat them.",
                "",
                "### Domain terms — say them in Turkish",
                "Use these natural Turkish terms for the service vocabulary; do not switch into the English "
                "term mid-sentence. If your persona's register genuinely code-switches a term, the persona "
                "instructions take precedence."]
    for en, tr, not_ in TERIMLER[alan]:
        satirlar.append(f"- {en} → “{tr}”" + (f" ({not_}.)" if not_ else ""))
    if alan == "airline":
        satirlar += ["", "### Places and names",
                     "City names and airport codes (JFK, SFO) are said as Turkish speakers say them; "
                     "people's names stay as in your instructions."]
    if alan == "telecom":
        satirlar += ["", "### Your phone",
                     "When you perform an action on your phone, describe what you see in plain Turkish "
                     "(e.g. 'ayarlarda uçak modu açık görünüyor'). Tool calls on your device keep their "
                     "exact names and arguments."]
    if zor:
        satirlar += _gundelik_yazim()
    return "\n".join(satirlar) + "\n"


def _ad_cinsiyeti() -> dict:
    """İngilizce ad -> 'female'/'male'/None (iki cinsiyette kullanılan ad)."""
    m = y.json_oku(y.PAKET / "turkce_adlar.json")["adlar"]
    return {en: {"kadin": "female", "erkek": "male"}.get(v[1]) for en, v in m.items()}


def _cinsiyet_turet(gorev: dict, cinsiyet: dict) -> str | None:
    """Arayan müşterinin cinsiyeti: talimattaki ilk müşteri adı ya da kullanıcı kimliğinin ad parçası."""
    i = gorev["user_scenario"]["instructions"]
    metin = " ".join(str(i.get(k) or "") for k in ("known_info", "reason_for_call", "task_instructions"))
    for m in re.finditer(r"\b([a-z]+)_[a-z]+_\d{4}\b|\b([A-Z][a-z]+)\b", metin):
        ad = m.group(1).capitalize() if m.group(1) else m.group(2)
        if ad in cinsiyet:
            return cinsiyet[ad]  # ilk müşteri adı belirleyicidir; ortak adda None
    return None


def _meta_veri(alan: str) -> dict:
    """Görev meta verisi: τ²'nin kanonik cinsiyet bilgisi varsa taşınır; yoksa müşterinin adından türetilir
    (tau2 yalnız 50'şer görev için cinsiyet verir; Türkçe adlarla ad-kişilik cinsiyet uyumsuzluğu belirginleşir).
    İki cinsiyette de kullanılan adlarda (Chen→Deniz, Lei→Evren) cinsiyet verilmez."""
    yol = _tau2_kok() / "en" / f"{alan}_metadata_en.json"
    kanonik = y.json_oku(yol) if yol.exists() else {}
    from .varliklar import kanonik as kanonik_yollar
    gorevler = {str(g["id"]): g for g in y.json_oku(kanonik_yollar(alan)["gorevler"])}
    cinsiyet = _ad_cinsiyeti()
    meta = {}
    for gid in y.gorev_kimlikleri(alan):
        giris = {"canonical_task_id": gid}
        if gid in kanonik and kanonik[gid].get("caller_gender"):
            giris["caller_gender"] = kanonik[gid]["caller_gender"]
        elif alan != "telecom":  # telekomda τ² cinsiyeti addan bağımsız dağıtır (müşteri hep John Smith)
            turetilen = _cinsiyet_turet(gorevler[gid], cinsiyet)
            if turetilen:
                giris["caller_gender"] = turetilen
        meta[gid] = giris
    return meta


def _baglama(alan: str, duzey: str, dil: str, yonerge_metni: str | None) -> dict:
    b = {
        "revision": f"{dil}-{alan}_{duzey}-v2",
        "source": "registry",
        "task_metadata_file": f"{alan}_metadata.json",
        "canonical_scenario": False,
    }
    if yonerge_metni:
        b["text_guidelines"] = yonerge_metni
    return b


def paketler() -> dict[str, dict]:
    pu = _paket_uret()
    en = yaml.safe_load((_tau2_kok() / "en" / "pack.yaml").read_text(encoding="utf-8"))
    sonuc = {}

    en_k = {k: v for k, v in en.items() if k not in ("domains", "default_binding")}
    en_k.update(language="en-x-k", revision="en-x-k-v2",
                domains={y.alan_adi(a, d): _baglama(a, d, "en-x-k", None)
                         for a in y.ALANLAR for d in ("k1", "k3")})
    sonuc["en-x-k"] = en_k

    def turkce(dil: str, duzey_kumesi: tuple, zor: bool) -> dict:
        return {
            "schema_version": 3,
            "language": dil,
            "revision": f"{dil}-v2",
            "display_name": "Turkish",
            "name_order": "given_first",
            "agent_greeting": "Merhaba! Size nasıl yardımcı olabilirim?",
            "agent_language_clause": "Respond in Turkish using Latin script with correct Turkish "
                "characters; keep IDs, codes and catalog names exact where you must quote them; mirror "
                "the user's register and code-switching.",
            "personas": pu.personas(zor),
            "domains": {y.alan_adi(a, d): _baglama(a, d, dil, yonerge(a, zor, d in y.TURKCE_DUZEYLER))
                        for a in y.ALANLAR for d in duzey_kumesi if d in y.duzeyler(a)},
        }

    sonuc["tr-x-k2"] = turkce("tr-x-k2", ("k1",), False)
    sonuc["tr-x-k2z"] = turkce("tr-x-k2z", ("k1",), True)
    # K6/K7 (k4ad) aynı Türkçe paketleri kullanır: K4→K6 ve K5→K7 arasında yalnız kişi adları değişir.
    sonuc["tr-x-k4"] = turkce("tr-x-k4", ("k4", "k4ad"), False)
    sonuc["tr-x-k5"] = turkce("tr-x-k5", ("k4", "k4ad"), True)
    return sonuc


def yaz() -> list[str]:
    yazilan = []
    for dil, paket in paketler().items():
        hedef = _tau2_kok() / dil
        hedef.mkdir(parents=True, exist_ok=True)
        for eski in hedef.glob("*.json"):
            eski.unlink()
        (hedef / "pack.yaml").write_text(
            yaml.safe_dump(paket, allow_unicode=True, sort_keys=False, width=100), encoding="utf-8")
        for alan in y.ALANLAR:
            y.json_yaz(hedef / f"{alan}_metadata.json", _meta_veri(alan))
        yazilan.append(dil)
    return yazilan


def dogrula() -> list[str]:
    """Her kademe × alanı tau2'nin yükleyicisiyle açar; görev sayısını ve kişilik atamasını denetler."""
    from tau2.multilingual.runtime import load_language, resolve_task

    from . import alanlar

    alanlar.kaydet()
    hatalar = []
    for alan in y.ALANLAR:
        beklenen = set(y.gorev_kimlikleri(alan))
        for ad, k in y.kademeler()["kademeler"].items():
            if not y.kademe_alanda_var_mi(ad, alan):
                continue
            tau2_alani = y.alan_adi(alan, k["duzey"])
            try:
                yuklu = load_language(k["dil"], tau2_alani, mode="text")
                kimlikler = {t.id for t in yuklu.tasks}
                if kimlikler != beklenen:
                    hatalar.append(f"{ad}/{alan}: görev kümesi farklı ({len(kimlikler)} görev)")
                sayac: dict[str, int] = {}
                for t in yuklu.tasks:
                    bilgi = resolve_task(yuklu, t, seed=300)
                    pid = bilgi.persona.persona_id if bilgi.persona else "-"
                    sayac[pid] = sayac.get(pid, 0) + 1
                print(f"{ad:4} {alan:8} {k['dil']:9} {tau2_alani:11} görev={len(kimlikler)} kişilik={sayac}")
            except Exception as e:
                hatalar.append(f"{ad}/{alan}: {type(e).__name__}: {e}")
    return hatalar


def calistir(argv) -> int:
    p = argparse.ArgumentParser(prog="turkce_ajan paket")
    p.add_argument("--yalniz-dogrula", action="store_true")
    a = p.parse_args(argv)
    if not a.yalniz_dogrula:
        print("yazıldı:", ", ".join(yaz()), "->", _tau2_kok())
    hatalar = dogrula()
    for h in hatalar:
        print("HATA", h)
    return 1 if hatalar else 0
