"""K4/K5 varlık hattı: BabelArena Türkçe varlıklarını indirir, düzeltir, manifest yazar (üç alan).

Adımlar (SEATauBench ve τ-i18n'deki çevrimdışı derleme adımının karşılığı):
  1. indir   : sabit Hugging Face revizyonundan dosyaları alır, SHA-256 ile doğrular.
  2. hazirla : duzeltmeler.json kurallarını uygular, veri/k4/<alan>/ altına yazar, manifest üretir.
Doğrulama (altın eylemlerin yeniden oynatılması) ayrı modüldedir: dogrulama.py.
"""
import copy
import datetime
import json
import tomllib
import urllib.request
from pathlib import Path

from . import yapilandirma as y


def _toml_ya_da_json(yol: Path):
    metin = Path(yol).read_text(encoding="utf-8")
    return tomllib.loads(metin) if str(yol).endswith(".toml") else json.loads(metin)


def _kaynak(alan: str, ad: str) -> Path:
    return y.KAYNAK / y.kilit()["babelarena"]["alanlar"][alan][ad][0]


def indir(zorla: bool = False) -> None:
    kilit = y.kilit()["babelarena"]
    for alan, dosyalar in kilit["alanlar"].items():
        for goreli, beklenen in dosyalar.values():
            hedef = y.KAYNAK / goreli
            if hedef.exists() and not zorla and y.sha256(hedef) == beklenen:
                continue
            hedef.parent.mkdir(parents=True, exist_ok=True)
            url = f"{kilit['url_kok']}/{goreli}".replace(" ", "%20")
            print("indiriliyor:", goreli)
            with urllib.request.urlopen(url, timeout=300) as yanit:
                hedef.write_bytes(yanit.read())
            gercek = y.sha256(hedef)
            if gercek != beklenen:
                hedef.unlink()
                raise SystemExit(f"SHA-256 uyuşmuyor: {goreli}\n beklenen {beklenen}\n gelen    {gercek}")
    print("kaynak dosyalar doğrulandı:", y.KAYNAK)


def kanonik(alan: str) -> dict:
    """τ²'nin kanonik (İngilizce) veritabanı ve görev dosyası yolları."""
    if alan == "retail":
        from tau2.domains.retail.utils import RETAIL_DB_PATH as db, RETAIL_TASK_SET_PATH as gorev
        return {"db": db, "gorevler": gorev}
    if alan == "airline":
        from tau2.domains.airline.utils import AIRLINE_DB_PATH as db, AIRLINE_TASK_SET_PATH as gorev
        return {"db": db, "gorevler": gorev}
    if alan == "telecom":
        from tau2.domains.telecom.utils import (
            TELECOM_DB_PATH as db, TELECOM_TASK_SET_PATH as gorev, TELECOM_USER_DB_PATH as kdb)
        return {"db": db, "gorevler": gorev, "kullanici_db": kdb}
    raise KeyError(alan)


def _yoldaki(tr, en, parcalar: list[str], yol: str = ""):
    """Desene uyan her (ebeveyn_tr, anahtar, kanonik_değer, tam_yol) dörtlüsü. '*' her anahtar/sıra."""
    if not parcalar:
        return
    bas, kalan = parcalar[0], parcalar[1:]
    if isinstance(tr, dict):
        anahtarlar = list(tr) if bas == "*" else ([bas] if bas in tr else [])
        for k in anahtarlar:
            en_k = en.get(k) if isinstance(en, dict) else None
            if kalan:
                yield from _yoldaki(tr[k], en_k, kalan, f"{yol}/{k}")
            else:
                yield tr, k, en_k, f"{yol}/{k}"
    elif isinstance(tr, list):
        siralar = range(len(tr)) if bas == "*" else ([int(bas)] if bas.isdigit() and int(bas) < len(tr) else [])
        for i in siralar:
            en_i = en[i] if isinstance(en, list) and i < len(en) else None
            if kalan:
                yield from _yoldaki(tr[i], en_i, kalan, f"{yol}/{i}")
            else:
                yield tr, i, en_i, f"{yol}/{i}"


def kanonige_dondur(db_tr: dict, db_en: dict, desen: str) -> list[dict]:
    kayit = []
    for ebeveyn, anahtar, en_deger, yol in _yoldaki(db_tr, db_en, desen.split("/")):
        if en_deger is None:
            raise SystemExit(f"kanonik karşılık yok: {yol}")
        if ebeveyn[anahtar] != en_deger:
            kayit.append({"yol": yol, "eski": ebeveyn[anahtar], "yeni": en_deger})
            ebeveyn[anahtar] = copy.deepcopy(en_deger)
    return kayit


def _secenekleri_duzelt(db_tr: dict, degisiklikler: dict) -> dict:
    sayac: dict[str, int] = {}

    def duzelt(secenekler: dict) -> None:
        for anahtar, deger in list(secenekler.items()):
            yeni = degisiklikler.get(anahtar, {}).get(deger)
            if yeni is not None:
                secenekler[anahtar] = yeni
                k = f"{anahtar}: {deger} -> {yeni}"
                sayac[k] = sayac.get(k, 0) + 1

    for urun in db_tr["products"].values():
        for cesit in urun["variants"].values():
            duzelt(cesit["options"])
    for siparis in db_tr["orders"].values():
        for kalem in siparis["items"]:
            duzelt(kalem["options"])
    return sayac


def _metinde_degistir(nesne, eslemeler: list[tuple[str, str]]):
    if isinstance(nesne, str):
        for eski, yeni in eslemeler:
            nesne = nesne.replace(eski, yeni)
        return nesne
    if isinstance(nesne, list):
        return [_metinde_degistir(x, eslemeler) for x in nesne]
    if isinstance(nesne, dict):
        return {k: _metinde_degistir(v, eslemeler) for k, v in nesne.items()}
    return nesne


_KARDES_ALANLARI = (
    ("description", "purpose"),
    ("user_scenario", "persona"),
    ("user_scenario", "instructions", "reason_for_call"),
    ("user_scenario", "instructions", "known_info"),
    ("user_scenario", "instructions", "unknown_info"),
    ("user_scenario", "instructions", "task_instructions"),
)


def _al(d, yol):
    for k in yol:
        d = (d or {}).get(k)
    return d


def _koy(d, yol, deger):
    for k in yol[:-1]:
        d = d[k]
    d[yol[-1]] = deger


def _kardes_cevirisi(alan: str, gorevler: list, yollar: dict, kaynak_haritasi: dict) -> list:
    """BabelArena görevlerinden İngilizce→Türkçe alan eşlemesi kurup kalan görevlere uygular.

    Önce bütün metin alanları aynı olan bir kardeş aranır (tutarlı tek çeviri); yoksa her alan
    ayrı ayrı, İngilizcesi aynı olan bir BabelArena görevinden alınır. Seçim sıralı ve belirlenimcidir.
    """
    kanonik_gorevler = {str(g["id"]): g for g in y.json_oku(yollar["gorevler"])}
    ba = {str(g["id"]): g for g in gorevler}
    sirali = sorted(ba)
    imza = lambda g: tuple(json.dumps(_al(g, yol), ensure_ascii=False) for yol in _KARDES_ALANLARI)
    tam = {}
    alan_esle = {}
    for gid in sirali:
        en = kanonik_gorevler[gid]
        tam.setdefault(imza(en), gid)
        for yol in _KARDES_ALANLARI:
            alan_esle.setdefault((yol, json.dumps(_al(en, yol), ensure_ascii=False)), gid)
    # Aktarma özeti (compare_args boş; puanlanmaz ama ajanın gördüğü örnek değil, yine de Türkçeleştirilir)
    ozet_esle = {}
    for gid in sirali:
        for a, b in zip(kanonik_gorevler[gid]["evaluation_criteria"].get("actions") or [],
                        ba[gid]["evaluation_criteria"].get("actions") or []):
            if "summary" in a.get("arguments", {}):
                ozet_esle.setdefault(a["arguments"]["summary"], b["arguments"]["summary"])

    kayit = []
    for gid in y.gorev_kimlikleri(alan):
        if gid in ba:
            continue
        g = copy.deepcopy(kanonik_gorevler[gid])
        kardes = tam.get(imza(g))
        kaynaklar = {}
        for yol in _KARDES_ALANLARI:
            kaynak = kardes or alan_esle.get((yol, json.dumps(_al(g, yol), ensure_ascii=False)))
            if kaynak is None:
                raise SystemExit(f"{alan} {gid}: {'/'.join(yol)} için kardeş görev yok")
            _koy(g, yol, copy.deepcopy(_al(ba[kaynak], yol)))
            kaynaklar["/".join(yol)] = kaynak
        for a in g["evaluation_criteria"].get("actions") or []:
            ozet = a.get("arguments", {}).get("summary")
            if ozet is not None:
                if ozet not in ozet_esle:
                    raise SystemExit(f"{alan} {gid}: aktarma özeti için karşılık yok: {ozet}")
                a["arguments"]["summary"] = ozet_esle[ozet]
        gorevler.append(g)
        kaynak_haritasi[gid] = "babelarena_kardes"
        kayit.append({"gorev": gid, "tam_kardes": kardes, "alan_kaynaklari": None if kardes else kaynaklar})
    return kayit


def hazirla(alan: str) -> dict:
    kilit = y.kilit()["babelarena"]
    for goreli, beklenen in kilit["alanlar"][alan].values():
        if not (y.KAYNAK / goreli).exists() or y.sha256(y.KAYNAK / goreli) != beklenen:
            raise SystemExit(f"kaynak eksik ya da değişmiş: {goreli}; önce 'varlik indir' çalıştırın")
    kurallar = y.duzeltmeler()
    yollar = kanonik(alan)
    db_tr = _toml_ya_da_json(_kaynak(alan, "db"))
    db_en = _toml_ya_da_json(yollar["db"])
    gorevler = y.json_oku(_kaynak(alan, "gorevler"))
    rapor: dict = {}

    rapor["kisisel_veri"] = [d for desen in kurallar["kisisel_veri"]["yollar"].get(alan, [])
                             for d in kanonige_dondur(db_tr, db_en, desen)]

    if alan in kurallar.get("secenek_degerleri", {}):
        degisiklikler = kurallar["secenek_degerleri"][alan]["degisiklikler"]
        rapor["secenek_degerleri"] = _secenekleri_duzelt(db_tr, degisiklikler)
        eslemeler = [(e, n) for d in degisiklikler.values() for e, n in d.items()]
        once = json.dumps(gorevler, ensure_ascii=False)
        gorevler = _metinde_degistir(gorevler, eslemeler)
        rapor["secenek_degerleri_gorevlerde"] = once != json.dumps(gorevler, ensure_ascii=False)

    if alan in kurallar.get("veritabani_metinleri", {}):
        k = kurallar["veritabani_metinleri"][alan]
        rapor["veritabani_metinleri"] = [d for desen in k.get("kanonik_yollar", [])
                                         for d in kanonige_dondur(db_tr, db_en, desen)]
        eslemeler = [tuple(e) for e in k["degisiklikler"]]
        for ebeveyn, anahtar, _, yol in _yoldaki(db_tr, db_en, k["yol"].split("/")):
            yeni = _metinde_degistir(ebeveyn[anahtar], eslemeler)
            if yeni != ebeveyn[anahtar]:
                rapor["veritabani_metinleri"].append({"yol": yol, "eski": ebeveyn[anahtar], "yeni": yeni})
                ebeveyn[anahtar] = yeni

    rapor["gorev_metinleri"] = []
    for kural in kurallar.get("gorev_metinleri", {}).get(alan, {}).get("degisiklikler", []):
        hedef = next(g for g in gorevler if str(g["id"]) == kural["gorev"])
        metin = json.dumps(hedef, ensure_ascii=False)
        if kural["eski"] not in metin:
            raise SystemExit(f"{alan} görev {kural['gorev']}: düzeltilecek metin bulunamadı: {kural['eski']}")
        yeni = json.loads(metin.replace(kural["eski"], kural["yeni"]))
        hedef.clear()
        hedef.update(yeni)
        rapor["gorev_metinleri"].append(kural)

    # Proje çevirisi: BabelArena'da Türkçesi olmayan görevler (yalnızca metin alanları çevrilir;
    # eylemler, başlangıç durumu ve ölçütler kanonik görevden alınır).
    kaynak_haritasi = {str(g["id"]): "babelarena" for g in gorevler}
    proje_yolu = y.PAKET / "ceviri" / f"{alan}_proje.json"
    if proje_yolu.exists():
        proje = y.json_oku(proje_yolu)
        kanonik_gorevler = {str(g["id"]): g for g in y.json_oku(yollar["gorevler"])}
        for gid, metin in proje["gorevler"].items():
            if gid in kaynak_haritasi:
                raise SystemExit(f"{alan} {gid}: hem BabelArena'da hem proje çevirisinde var")
            g = copy.deepcopy(kanonik_gorevler[gid])
            talimat = g["user_scenario"]["instructions"]
            for alan_adi in ("task_instructions", "reason_for_call", "known_info", "unknown_info"):
                talimat[alan_adi] = metin[alan_adi]
            if "nl_assertions" in metin:
                eski = g["evaluation_criteria"].get("nl_assertions") or []
                if len(eski) != len(metin["nl_assertions"]):
                    raise SystemExit(f"{alan} {gid}: doğal dil iddiası sayısı kanonikten farklı")
                g["evaluation_criteria"]["nl_assertions"] = metin["nl_assertions"]
            gorevler.append(g)
            kaynak_haritasi[gid] = "proje"
        rapor["proje_cevirisi"] = {"dosya": proje_yolu.name, "sha256": y.sha256(proje_yolu),
                                   "gorev": len(proje["gorevler"])}

    # Kardeş çevirisi (telekom): τ² telekom görevleri şablondan üretilir; BabelArena'nın çevirmediği
    # görevlerin her metin alanı, İngilizcesi birebir aynı olan bir BabelArena görevinde geçer.
    # Bu görevlerin Türkçesi o kardeş görevden alınır; yeni çeviri yapılmaz.
    if alan in kurallar.get("kardes_cevirisi", {}):
        rapor["kardes_cevirisi"] = _kardes_cevirisi(alan, gorevler, yollar, kaynak_haritasi)

    istenen = set(y.gorev_kimlikleri(alan))
    bulunan = {str(g["id"]) for g in gorevler}
    if not istenen <= bulunan:
        raise SystemExit(f"{alan}: Türkçe karşılığı olmayan görev: {sorted(istenen - bulunan)}")
    sira = {gid: i for i, gid in enumerate(y.gorev_kimlikleri(alan))}
    gorevler = sorted((g for g in gorevler if str(g["id"]) in istenen), key=lambda g: sira[str(g["id"])])

    hedef = y.k4(alan)
    y.json_yaz(hedef / "db.json", db_tr)
    y.json_yaz(hedef / "tasks.json", gorevler)
    y.json_yaz(hedef / "tools.json", y.json_oku(_kaynak(alan, "araclar")))
    y.json_yaz(hedef / "ceviri_kaynagi.json", {gid: kaynak_haritasi[gid] for gid in sira if gid in istenen})
    (hedef / "policy.md").write_text(_kaynak(alan, "politika").read_text(encoding="utf-8"), encoding="utf-8")
    ciktilar = ["db.json", "tasks.json", "tools.json", "policy.md"]
    if alan == "telecom":
        y.json_yaz(hedef / "user_db.json", _toml_ya_da_json(_kaynak(alan, "kullanici_db")))
        (hedef / "tech_support.md").write_text(
            _kaynak(alan, "teknik_destek").read_text(encoding="utf-8"), encoding="utf-8")
        ciktilar += ["user_db.json", "tech_support.md"]

    ozet = {
        "kisisel_veri": len(rapor["kisisel_veri"]),
        "secenek_degerleri": sum(rapor.get("secenek_degerleri", {}).values()),
        "veritabani_metinleri": len(rapor.get("veritabani_metinleri", [])),
        "gorev_metinleri": len(rapor["gorev_metinleri"]),
        "gorev": len(gorevler),
        "proje_cevirisi": sum(1 for g in gorevler if kaynak_haritasi[str(g["id"])] == "proje"),
        "kardes_cevirisi": sum(1 for g in gorevler if kaynak_haritasi[str(g["id"])] == "babelarena_kardes"),
    }
    manifest = {
        "alan": alan,
        "olusturma": datetime.datetime.now().isoformat(timespec="seconds"),
        "kaynak": {"depo": "Qwen/BabelArena", "revizyon": kilit["revizyon"], "lisans": kilit["lisans"],
                   "dosyalar": kilit["alanlar"][alan]},
        "duzeltmeler_sha256": y.sha256(y.PAKET / "duzeltmeler.json"),
        "proje_cevirisi": rapor.get("proje_cevirisi"),
        "ciktilar": {ad: y.sha256(hedef / ad) for ad in ciktilar},
        "ozet": ozet,
    }
    y.json_yaz(hedef / "manifest.json", manifest)
    y.json_yaz(hedef / "duzeltme_kaydi.json", rapor)
    print(f"{alan}: {json.dumps(ozet, ensure_ascii=False)} -> {hedef}")
    return manifest


def hazirla_hepsi(alanlar=y.ALANLAR) -> None:
    for alan in alanlar:
        hazirla(alan)
