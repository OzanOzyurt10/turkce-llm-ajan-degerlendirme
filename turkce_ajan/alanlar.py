"""Kademe alanlarının tau2 kaydına eklenmesi (tau2 kaynak koduna dokunmadan), üç alan × üç düzey.

tau2, ortamı hem koşuda hem puanlamada `registry.get_env_constructor(<alan>)` ile kurar ve
puanlamada alan adını ortamın kendisinden (`Environment.domain_name`) alır. Bu yüzden her
kademe alanı kendi adını taşır; altın eylemler de aynı varlıklarla yeniden oynatılır.

  <alan>_k1 : kanonik İngilizce varlıklar (tau2'nin kendi alanıyla aynı kod yolu)
  <alan>_k3 : kanonik veritabanı ve politika, Türkçe araç açıklamaları
  <alan>_k4 : Türkçe veritabanı, politika, araç açıklamaları ve görevler (veri/k4/<alan>)
  <alan>_k4ad: k4 + Türkçe kişi adları (veri/k4ad/<alan>; yalnız perakende ve havayolu)
<alan> ∈ {retail, airline, telecom}. Ortamlar tau2'nin kendi get_environment işlevleriyle kurulur;
yalnızca adı, (k4'te) varlıkları ve (k3/k4'te) ajana giden araç açıklamaları değişir.
"""
import functools
from typing import Optional

from tau2.data_model.tasks import Task
from tau2.environment.environment import Environment
from tau2.environment.tool import as_tool

from . import yapilandirma as y

def tum_alanlar() -> list[str]:
    return [y.alan_adi(a, d) for a in y.ALANLAR for d in y.duzeyler(a)]


# --- araç açıklamaları ------------------------------------------------------------------

def _tek_satir(metin: str) -> str:
    return " ".join((metin or "").split())


def _turkce_docstring(ozgun: str, ceviri: dict) -> str:
    """Özgün Google biçimli docstring'in açıklamalarını çeviriyle değiştirir; Returns korunur."""
    from docstring_parser import parse

    doc = parse(ozgun or "")
    satirlar = [ceviri.get("short_desc") or doc.short_description or ""]
    if ceviri.get("long_desc"):
        satirlar.append(ceviri["long_desc"])
    parametreler = ceviri.get("params", {})
    if doc.params:
        satirlar += ["", "Args:"]
        for p in doc.params:
            satirlar.append(f"    {p.arg_name}: {_tek_satir(parametreler.get(p.arg_name) or p.description)}")
    if doc.returns is not None:
        satirlar += ["", "Returns:"]
        tur = f"{doc.returns.type_name}: " if doc.returns.type_name else ""
        satirlar.append(f"    {tur}{_tek_satir(doc.returns.description)}")
    return "\n".join(satirlar)


def _turkcelestir(arac_takimi, aciklamalar: dict) -> None:
    """Araçların davranışı aynı kalır; yalnızca get_tools'un ürettiği şemalar Türkçe açıklama taşır."""
    ozgun_get_tools = arac_takimi.get_tools

    def get_tools(include: Optional[list[str]] = None):
        araclar = ozgun_get_tools(include)
        for ad in list(araclar):
            ceviri = aciklamalar.get(ad)
            if not ceviri:
                continue
            ozgun = getattr(arac_takimi, ad)

            @functools.wraps(ozgun)
            def sarmal(*a, __f=ozgun, **k):
                return __f(*a, **k)

            sarmal.__doc__ = _turkce_docstring(ozgun.__doc__, ceviri)
            araclar[ad] = as_tool(sarmal)
        return araclar

    arac_takimi.get_tools = get_tools


# --- varlıklar (bir kez okunur, her ortam için kopyalanır) ---------------------------------

_ON_BELLEK: dict = {}


def _bellekte(anahtar, uret):
    if anahtar not in _ON_BELLEK:
        _ON_BELLEK[anahtar] = uret()
    return _ON_BELLEK[anahtar]


def _db_sinifi(alan: str):
    if alan == "retail":
        from tau2.domains.retail.data_model import RetailDB
        return RetailDB
    if alan == "airline":
        from tau2.domains.airline.data_model import FlightDB
        return FlightDB
    from tau2.domains.telecom.data_model import TelecomDB
    return TelecomDB


def _k4_db(alan: str, duzey: str = "k4"):
    # tau2'nin okuyucusu kodlama belirtmez (Windows'ta cp1254); Türkçe veriyi UTF-8 ile okuyoruz.
    return _bellekte(("db", alan, duzey), lambda: _db_sinifi(alan).model_validate(
        y.json_oku(y.turkce_dizin(alan, duzey) / "db.json"))).model_copy(deep=True)


def _k4_kullanici_db():
    from tau2.domains.telecom.user_data_model import TelecomUserDB
    return _bellekte(("kdb", "telecom"), lambda: TelecomUserDB.model_validate(
        y.json_oku(y.k4("telecom") / "user_db.json"))).model_copy(deep=True)


def _k4_politika(alan: str) -> str:
    def uret():
        ana = (y.k4(alan) / "policy.md").read_text(encoding="utf-8")
        if alan != "telecom":
            return ana
        # tau2 telecom get_environment ile aynı birleştirme (manual politika).
        destek = (y.k4(alan) / "tech_support.md").read_text(encoding="utf-8")
        return ("<main_policy>\n" + ana + "\n</main_policy>\n"
                + "<tech_support_policy>\n" + destek + "\n</tech_support_policy>")
    return _bellekte(("politika", alan), uret)


def _arac_aciklamalari(alan: str) -> dict:
    return _bellekte(("araclar", alan), lambda: y.json_oku(y.k4(alan) / "tools.json"))


def _tau2_kurucu(alan: str):
    if alan == "retail":
        from tau2.domains.retail.environment import get_environment
        return get_environment
    if alan == "airline":
        from tau2.domains.airline.environment import get_environment
        return get_environment
    from tau2.domains.telecom.environment import get_environment_manual_policy
    return get_environment_manual_policy


# --- ortam kurucuları ---------------------------------------------------------------------

def ortam_kurucusu(alan: str, duzey: str):
    ad = y.alan_adi(alan, duzey)
    kurucu = _tau2_kurucu(alan)

    def kur(db=None, solo_mode: bool = False, policy: Optional[str] = None, regional_settings=None,
            user_db=None, **kw) -> Environment:
        arg = dict(kw)
        if duzey in y.TURKCE_DUZEYLER:
            if policy is not None:
                # Kanonik senaryo bağlaması İngilizce politikayı dayatırsa K4 sessizce bozulur.
                raise ValueError(f"{ad} dışarıdan politika kabul etmez; dil paketi canonical_scenario: false olmalı")
            db = _k4_db(alan, duzey) if db is None else db
            policy = _k4_politika(alan)
            if alan == "telecom":
                user_db = _k4_kullanici_db() if user_db is None else user_db
        if db is not None:
            arg["db"] = db
        if policy is not None:
            arg["policy"] = policy
        if regional_settings is not None:
            arg["regional_settings"] = regional_settings
        if user_db is not None:
            arg["user_db"] = user_db
        ortam = kurucu(solo_mode=solo_mode, **arg)
        ortam.domain_name = ad
        if duzey != "k1":
            _turkcelestir(ortam.tools, _arac_aciklamalari(alan))
        return ortam

    kur.__name__ = f"ortam_{ad}"
    return kur


# --- görevler -----------------------------------------------------------------------------

def _gorevler(alan: str, kaynak: str) -> list[Task]:
    """kaynak: 'kanonik', 'tr' (k4) ya da 'tr_ad' (k4ad). Görev kümesine göre süzülmüş, kimlik sırasıyla."""
    def uret():
        if kaynak in ("tr", "tr_ad"):
            ham = y.json_oku(y.turkce_dizin(alan, "k4ad" if kaynak == "tr_ad" else "k4") / "tasks.json")
        else:
            from .varliklar import kanonik
            ham = y.json_oku(kanonik(alan)["gorevler"])
            if isinstance(ham, dict) and "tasks" in ham:
                ham = ham["tasks"]
        kimlikler = y.gorev_kimlikleri(alan)
        sozluk = {str(g["id"]): g for g in ham}
        return [Task.model_validate(sozluk[k]) for k in kimlikler if k in sozluk]
    return [g.model_copy(deep=True) for g in _bellekte(("gorevler", alan, kaynak), uret)]


def gorevler(alan: str, kaynak: str) -> list[Task]:
    """Talimatlardaki alan adı taban alanda kalır (doğrulama ve yeniden oynatma için)."""
    return _gorevler(alan, kaynak)


def _gorev_yukleyici(alan: str, duzey: str):
    ad = y.alan_adi(alan, duzey)
    kaynak = {"k4": "tr", "k4ad": "tr_ad"}.get(duzey, "kanonik")

    def yukle(task_split_name: Optional[str] = None) -> list[Task]:
        # tau2 bağlama denetimi talimattaki alan adının bağlanan alanla aynı olmasını ister.
        # Simülatör isteminde yine taban alan görünür (_alan_adi_eslemesi).
        sonuc = []
        for g in _gorevler(alan, kaynak):
            if hasattr(g.user_scenario.instructions, "domain"):
                g.user_scenario.instructions.domain = ad
            sonuc.append(g)
        return sonuc

    return yukle


# --- kayıt ----------------------------------------------------------------------------------

def kaydet() -> None:
    """Dokuz alanı tau2 kaydına ekler; aynı süreçte ikinci çağrı etkisizdir."""
    from tau2.registry import registry

    if "retail_k1" in registry.get_domains():
        return
    for alan in y.ALANLAR:
        bolumler = {"base": y.gorev_kimlikleri(alan)}
        for duzey in y.duzeyler(alan):
            ad = y.alan_adi(alan, duzey)
            registry.register_domain(ortam_kurucusu(alan, duzey), ad)
            registry.register_tasks(_gorev_yukleyici(alan, duzey), ad,
                                    get_task_splits=lambda b=bolumler: b)
    _alan_adi_eslemesi()


def _alan_adi_eslemesi() -> None:
    """tau2'de alan adını taban adla ('retail', 'airline', 'telecom') arayan yerler kademe alanlarını da tanısın.

    - runner.build.localized_transfer_policy: Türkçe koşularda aktarma cümlesini yerelleştirir;
      İngilizce özel paketler (en-x-k) kanonik İngilizce cümleyi korur.
    - StructuredUserInstructions.__str__: simülatör istemindeki 'Domain:' satırı taban adı gösterir,
      böylece kademeler arasında simülatöre giden metin alan adı yüzünden değişmez.
    - judges.tool_use.AUTH_TOOLS: kimlik doğrulama araçları (sonradan çalışan tanılama).
    Başka hiçbir davranış değişmez.
    """
    import tau2.runner.build as build
    from tau2.data_model.tasks import StructuredUserInstructions

    ozgun = build.localized_transfer_policy
    if getattr(ozgun, "_turkce_ajan", False):
        return

    def eslenmis(policy: str, domain: str, language: str) -> str:
        taban = y.taban_alan(domain)
        if taban != domain:
            domain = taban
            if language.split("-")[0] == "en":
                language = "en"
        return ozgun(policy, domain, language)

    eslenmis._turkce_ajan = True
    build.localized_transfer_policy = eslenmis

    ozgun_str = StructuredUserInstructions.__str__

    def talimat_metni(self) -> str:
        taban = y.taban_alan(self.domain)
        if taban != self.domain:
            return ozgun_str(self.model_copy(update={"domain": taban}))
        return ozgun_str(self)

    StructuredUserInstructions.__str__ = talimat_metni

    try:
        from tau2.judges.tool_use import AUTH_TOOLS
    except ImportError:  # tanılama modülü yoksa koşu etkilenmez
        return
    for ad in tum_alanlar():
        taban = y.taban_alan(ad)
        if taban in AUTH_TOOLS:
            AUTH_TOOLS.setdefault(ad, AUTH_TOOLS[taban])
