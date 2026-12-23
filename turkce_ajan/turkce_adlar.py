"""K4ad düzeyi: Türkçe kişi adlarıyla güçlük katmanı (K6, K7).

K4 varlıklarındaki kişi adları `turkce_adlar.json` eşlemesiyle birebir Türkçe adlara çevrilir:
  * veritabanı: first_name/last_name taşıyan her kayıt (kullanıcılar, kayıtlı yolcular, rezervasyon yolcuları)
  * kullanıcı kimlikleri ve e-postalar: ad parçaları ASCII'ye katlanır (yusuf_rossi_9620 → yigit_simsek_9620)
  * görevler: talimatlar, altın eylem argümanları ve doğal dil iddiaları aynı eşlemeyle
Politika ve araç açıklamaları K4 ile aynıdır; K4 → K6 arasında yalnız kişi adları değişir.

Doğrulama: her görevin altın eylemleri K4 ve K4ad ortamlarında yeniden oynatılır. Aynı adımlar hata
vermeli ve K4'ün son durumunun ad dönüşümü, K4ad'ın son durumuna birebir eşit olmalıdır.

Ad grubu (çözümleme için, görev başına): altın eylem argümanlarındaki kişi adları ve, talimatta
e-posta yoksa, müşterinin kendi adı (ad + posta koduyla doğrulanır) üzerinden
  'ı'       : en az bir ad noktasız ı içerir (τ² fold_for_match bunu i'ye indirmez)
  'tr_harf' : Türkçe harf var ama ı yok (ş, ç, ğ, ö, ü, İ ve I ASCII karşılığına katlanır)
  'ascii'   : adlar Türkçe harf içermez
  'ad_yok'  : görevde işlevi olan kişi adı yok (ör. e-postayla ya da kullanıcı kimliğiyle doğrulama)
"""
import copy
import json
import re

from . import yapilandirma as y

ALANLAR = ("retail", "airline")
_ASCII = str.maketrans("çğıöşüÇĞİÖŞÜ", "cgiosuCGIOSU")
_TR_HARF = set("çğıöşüÇĞİÖŞÜ")


def ascii_katla(metin: str) -> str:
    return metin.translate(_ASCII).lower()


def esleme() -> tuple[dict, dict]:
    m = y.json_oku(y.PAKET / "turkce_adlar.json")
    return {k: v[0] for k, v in m["adlar"].items()}, dict(m["soyadlar"])


class Donusturucu:
    def __init__(self):
        self.ad, self.soyad = esleme()
        self.kucuk_ad = {k.lower(): ascii_katla(v) for k, v in self.ad.items()}
        self.kucuk_soyad = {k.lower(): ascii_katla(v) for k, v in self.soyad.items()}
        hepsi = {**self.ad, **self.soyad}
        if len(set(self.ad.values())) != len(self.ad) or len(set(self.soyad.values())) != len(self.soyad):
            raise SystemExit("turkce_adlar.json: eşleme birebir değil")
        if len(set(self.kucuk_ad.values())) != len(self.kucuk_ad) or \
                len(set(self.kucuk_soyad.values())) != len(self.kucuk_soyad):
            raise SystemExit("turkce_adlar.json: ASCII katlaması çakışıyor")
        ek = y.json_oku(y.PAKET / "turkce_adlar.json").get("yalniz_gorev_metninde", {})
        self.hepsi = hepsi
        self.metin_eslemesi = {**hepsi, **ek}
        alternatif = "|".join(sorted(map(re.escape, self.metin_eslemesi), key=len, reverse=True))
        self.ad_deseni = re.compile(rf"(?<!\w)({alternatif})(?!\w)")
        self.kimlik_deseni = re.compile(r"\b([a-z]+)_([a-z]+)_(\d+)\b")
        self.eposta_deseni = re.compile(r"\b([a-z]+)\.([a-z]+)(\d*)@")
        self.sayac: dict[str, int] = {}

    def _kimlik(self, m):
        a, s, n = m.groups()
        if a in self.kucuk_ad and s in self.kucuk_soyad:
            return f"{self.kucuk_ad[a]}_{self.kucuk_soyad[s]}_{n}"
        return m.group(0)

    def _eposta(self, m):
        a, s, n = m.groups()
        if a in self.kucuk_ad and s in self.kucuk_soyad:
            return f"{self.kucuk_ad[a]}.{self.kucuk_soyad[s]}{n}@"
        return m.group(0)

    def _ad(self, m):
        self.sayac[m.group(1)] = self.sayac.get(m.group(1), 0) + 1
        return self.metin_eslemesi[m.group(1)]

    def metin(self, s: str, adlar: bool = True) -> str:
        s = self.kimlik_deseni.sub(self._kimlik, s)
        s = self.eposta_deseni.sub(self._eposta, s)
        return self.ad_deseni.sub(self._ad, s) if adlar else s

    def _ad_alanlari(self, nesne):
        if isinstance(nesne, dict):
            for anahtar, tablo in (("first_name", self.ad), ("last_name", self.soyad)):
                if isinstance(nesne.get(anahtar), str):
                    if nesne[anahtar] not in tablo:
                        raise SystemExit(f"eşlemede olmayan {anahtar}: {nesne[anahtar]}")
                    nesne[anahtar] = tablo[nesne[anahtar]]
            for v in nesne.values():
                self._ad_alanlari(v)
        elif isinstance(nesne, list):
            for v in nesne:
                self._ad_alanlari(v)

    def db(self, db: dict) -> dict:
        """Veritabanında adlar yalnız yapısal ad alanlarında değişir (adres, ürün adı vb. metinlere dokunulmaz)."""
        db = copy.deepcopy(db)
        self._ad_alanlari(db)
        return json.loads(self.metin(json.dumps(db, ensure_ascii=False), adlar=False))

    def gorevler(self, gorevler: list) -> list:
        return json.loads(self.metin(json.dumps(gorevler, ensure_ascii=False)))


_EPOSTA = re.compile(r"[\w.+-]+@[\w-]+(?:\.[A-Za-z]+)+")


def gorev_adlari(gorev: dict, db_adlari: set[tuple[str, str]], alan: str) -> list[str]:
    """Görevde işlevi olan kişi adları: altın eylem argümanlarındaki adlar ve, perakendede talimatta e-posta
    yoksa, müşterinin kendi adı (ad + posta koduyla doğrulanacağı için; τ² altın eylemleri aramayı her zaman
    içermez). Havayolunda müşteri kullanıcı kimliğiyle doğrulanır; ad yalnız yolcu argümanlarında işlevlidir."""
    metin = json.dumps(gorev["evaluation_criteria"].get("actions") or [], ensure_ascii=False)
    adlar = re.findall(r'"(?:first_name|last_name)": "([^"]+)"', metin)
    talimat = json.dumps(gorev["user_scenario"]["instructions"], ensure_ascii=False)
    if alan == "retail" and not _EPOSTA.search(talimat):
        for ad, soyad in db_adlari:
            if re.search(rf"(?<!\w){re.escape(ad)} {re.escape(soyad)}(?!\w)", talimat):
                adlar += [ad, soyad]
    return adlar


def ad_grubu(adlar: list[str]) -> str:
    if not adlar:
        return "ad_yok"
    if any("ı" in a for a in adlar):
        return "ı"
    if any(set(a) & _TR_HARF for a in adlar):
        return "tr_harf"
    return "ascii"


def _db_adlari(db: dict) -> set[tuple[str, str]]:
    return {(u["name"]["first_name"], u["name"]["last_name"]) for u in db.get("users", {}).values()}


def hazirla(alan: str) -> dict:
    kaynak = y.k4(alan)
    if not (kaynak / "manifest.json").exists():
        raise SystemExit(f"{alan}: önce 'varlik hazirla' (K4) çalıştırılmalı")
    d = Donusturucu()
    hedef = y.turkce_dizin(alan, "k4ad")
    db = d.db(y.json_oku(kaynak / "db.json"))
    gorevler = d.gorevler(y.json_oku(kaynak / "tasks.json"))
    y.json_yaz(hedef / "db.json", db)
    y.json_yaz(hedef / "tasks.json", gorevler)
    # Dönüşümden sonra İngilizce ad kalmamalı (yapısal ad alanlarında ve görev metinlerinde)
    kalan = sorted({m.group(1) for m in d.ad_deseni.finditer(json.dumps(gorevler, ensure_ascii=False))})
    kalan_db = sorted(set(re.findall(r'"(?:first_name|last_name)": "([^"]+)"', json.dumps(db, ensure_ascii=False)))
                      & set(d.hepsi))
    if kalan or kalan_db:
        raise SystemExit(f"{alan}: dönüşüm sonrası İngilizce ad kaldı: {kalan} {kalan_db}")
    gruplar = {}
    db_adlari = _db_adlari(db)
    for g in gorevler:
        adlar = gorev_adlari(g, db_adlari, alan)
        gruplar[str(g["id"])] = {"grup": ad_grubu(adlar), "adlar": sorted(set(adlar))}
    y.json_yaz(hedef / "ad_gruplari.json", gruplar)
    sayim = {}
    for v in gruplar.values():
        sayim[v["grup"]] = sayim.get(v["grup"], 0) + 1
    manifest = {
        "alan": alan,
        "duzey": "k4ad",
        "k4_manifesti": y.json_oku(kaynak / "manifest.json"),
        "turkce_adlar_sha256": y.sha256(y.PAKET / "turkce_adlar.json"),
        "dosyalar": {f.name: y.sha256(f) for f in sorted(hedef.glob("*.json")) if f.name != "manifest.json"},
        "gorev": len(gorevler),
        "ad_gruplari": sayim,
        "gorev_metninde_degisen_ad": dict(sorted(d.sayac.items())),
    }
    y.json_yaz(hedef / "manifest.json", manifest)
    print(f"{alan}: k4ad görev={len(gorevler)} ad grupları={sayim} -> {hedef}")
    return manifest


def dogrula(alan: str) -> list[str]:
    from tau2.data_model.tasks import Task

    from . import alanlar
    from .dogrulama import _durum, _puanlanan

    alanlar.kaydet()
    d = Donusturucu()
    sert = []
    k4 = {g.id: g for g in alanlar.gorevler(alan, "tr")}
    ad = {g.id: g for g in alanlar.gorevler(alan, "tr_ad")}
    kur4, kurad = alanlar.ortam_kurucusu(alan, "k4"), alanlar.ortam_kurucusu(alan, "k4ad")

    def oynat(kurucu, gorev):
        ortam = kurucu()
        if gorev.initial_state:
            ortam.set_state(gorev.initial_state.initialization_data, gorev.initial_state.initialization_actions, [])
        hatalar = []
        for eylem in gorev.evaluation_criteria.actions or []:
            try:
                ortam.make_tool_call(eylem.name, requestor=eylem.requestor, **eylem.arguments)
                hatalar.append(None)
            except Exception as e:
                hatalar.append(str(e))
        return hatalar, _durum(ortam)["db"]

    tutarli = 0
    for gid, g4 in k4.items():
        gad = ad[gid]
        beklenen = Task.model_validate(d.gorevler([g4.model_dump()])[0])
        if [_puanlanan(a) for a in beklenen.evaluation_criteria.actions or []] != \
                [_puanlanan(a) for a in gad.evaluation_criteria.actions or []]:
            sert.append(f"{alan} {gid}: altın eylemler dönüşümle uyuşmuyor")
        h4, s4 = oynat(kur4, g4)
        had, sad = oynat(kurad, gad)
        if [h is None for h in h4] != [h is None for h in had]:
            sert.append(f"{alan} {gid}: altın eylem hataları farklı k4={h4} k4ad={had}")
            continue
        if d.db(s4) != sad:
            sert.append(f"{alan} {gid}: son durum, K4 son durumunun ad dönüşümüne eşit değil")
            continue
        tutarli += 1
    print(f"{alan:8} k4ad doğrulama: görev={len(k4)} tutarlı={tutarli} sert_hata={len(sert)}")
    y.json_yaz(y.turkce_dizin(alan, "k4ad") / "dogrulama.json", {"gorev": len(k4), "tutarli": tutarli, "sert_hatalar": sert})
    return sert


def calistir(alanlar_=ALANLAR) -> int:
    sert = []
    for alan in alanlar_:
        hazirla(alan)
    for alan in alanlar_:
        sert += dogrula(alan)
    for s in sert:
        print("HATA ", s)
    return 1 if sert else 0
