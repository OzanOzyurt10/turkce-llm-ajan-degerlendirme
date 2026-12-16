#!/usr/bin/env python3
"""AS3, müdahale 1: Türkçe normalleştirme katmanı.

Kullanıcı mesajı ajana ulaşmadan önce Türkçe göreli tarih ve sayı ifadeleri bulunur,
ölçünlü karşılıkları mesajın sonuna bir not olarak eklenir. Mesajın kendisi
değiştirilmez; böylece ajan kullanıcının sözlerini görmeye devam eder.

    >>> normallestir("TR100200302 haftaya saliya kalsin", bugun=date(2026, 11, 16))
    "TR100200302 haftaya saliya kalsin\\n\\n[Normalization] 'haftaya saliya' = 2026-11-24 (Tuesday)"

Türkçe karakterli ve karaktersiz yazım birlikte desteklenir ("salı" / "sali").
Kapsam: bugün, yarın, öbür gün; bu / haftaya / gelecek hafta / önümüzdeki hafta + gün adı;
Türkçe biçimli sayılar (1.250,50) ve yazıyla tutarlar (bin iki yüz elli lira elli kuruş).
Ad eşleştirme bu katmanda yapılmaz: hangi harfin Türkçe karakter olduğu bilinemez,
bu iş istem müdahalesine (istem_kurallari) bırakılmıştır.
"""
import re
from datetime import date, timedelta

# Uzunluğu koruyan katlama: indeksler orijinal metinle aynı kalır.
_KATLA = str.maketrans({"ç": "c", "Ç": "c", "ğ": "g", "Ğ": "g", "ı": "i", "I": "i", "İ": "i",
                        "ö": "o", "Ö": "o", "ş": "s", "Ş": "s", "ü": "u", "Ü": "u"})


def katla(metin: str) -> str:
    out = metin.translate(_KATLA)
    return "".join(c.lower() if len(c.lower()) == 1 else c for c in out)


GUNLER = {"pazartesi": 0, "sali": 1, "carsamba": 2, "persembe": 3, "cuma": 4,
          "cumartesi": 5, "pazar": 6}
GUN_EN = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
_GUN = r"(pazartesi|cumartesi|carsamba|persembe|pazar|sali|cuma)[a-z]*"
_SONRAKI = r"(?:haftaya|gelecek\s+hafta(?:nin|ki)?|onumuzdeki\s+hafta(?:nin|ki)?|bir\s+sonraki\s+hafta(?:nin|ki)?)"
_BU = r"(?:bu\s+hafta(?:nin|ki)?|bu)"

DESENLER = [
    ("sonraki", re.compile(rf"\b{_SONRAKI}\s+{_GUN}(?:\s+gun[a-z]*)?")),
    ("bu", re.compile(rf"\b{_BU}\s+{_GUN}(?:\s+gun[a-z]*)?")),
    ("bu_sonra", re.compile(rf"\b{_GUN}(?:\s+\w+){{0,4}}?\s+bu\s+haftaki\b")),
    ("yalin", re.compile(rf"\b{_GUN}(?:\s+gun[a-z]*)?")),
    ("bugun", re.compile(r"\bbugun[a-z]*")),
    ("yarin", re.compile(r"\byarin[a-z]*")),
    ("obur", re.compile(r"\b(?:obur|ertesi)\s+gun[a-z]*")),
]


def _tarih(tur, gun, bugun):
    pazartesi = bugun - timedelta(days=bugun.weekday())
    if tur == "bugun":
        return bugun
    if tur == "yarin":
        return bugun + timedelta(days=1)
    if tur == "obur":
        return bugun + timedelta(days=2)
    g = GUNLER[gun]
    if tur == "sonraki":
        return pazartesi + timedelta(days=7 + g)
    if tur in ("bu", "bu_sonra"):
        return pazartesi + timedelta(days=g)
    # yalın gün adı: bugünden sonraki ilk o gün
    ileri = (g - bugun.weekday()) % 7 or 7
    return bugun + timedelta(days=ileri)


AYLAR = {"ocak": 1, "subat": 2, "mart": 3, "nisan": 4, "mayis": 5, "haziran": 6, "temmuz": 7,
         "agustos": 8, "eylul": 9, "ekim": 10, "kasim": 11, "aralik": 12}
_SAYISAL = re.compile(r"(?<![\w.])(\d{1,2})[./](\d{1,2})[./](\d{4})(?![\w.]*\d)")
_AY_ADI = re.compile(r"\b(\d{1,2})\s+(" + "|".join(AYLAR) + r")[a-z]*(?:\s+(\d{4}))?")


def _mutlak(k, metin, bugun, dolu):
    """Türkçe sırayla yazılmış mutlak tarihler: 20.11.2026, 20/11/2026, 20 Kasım (2026)."""
    out = []
    for m in _SAYISAL.finditer(k):
        g, a, y = int(m.group(1)), int(m.group(2)), int(m.group(3))
        try:
            out.append((m, date(y, a, g)))
        except ValueError:
            continue
    for m in _AY_ADI.finditer(k):
        g, a = int(m.group(1)), AYLAR[m.group(2)]
        y = int(m.group(3)) if m.group(3) else bugun.year
        try:
            t = date(y, a, g)
        except ValueError:
            continue
        if not m.group(3) and t < bugun:  # yıl yazılmamış ve geçmişte kalıyorsa: gelecek yıl
            t = date(y + 1, a, g)
        out.append((m, t))
    bulunan = []
    for m, t in out:
        if any(dolu[m.start():m.end()]):
            continue
        for i in range(m.start(), m.end()):
            dolu[i] = True
        bulunan.append((m.start(), metin[m.start():m.end()], t))
    return bulunan


def tarihleri_bul(metin, bugun):
    k = katla(metin)
    dolu = [False] * len(k)
    bulunan = _mutlak(k, metin, bugun, dolu)
    for tur, desen in DESENLER:
        for m in desen.finditer(k):
            if any(dolu[m.start():m.end()]):
                continue
            gun = None
            if m.groups():
                gun = next((x for x in m.groups() if x in GUNLER), None)
            if tur in ("sonraki", "bu", "bu_sonra", "yalin") and gun is None:
                continue
            for i in range(m.start(), m.end()):
                dolu[i] = True
            t = _tarih(tur, gun, bugun)
            bulunan.append((m.start(), metin[m.start():m.end()], t))
    return sorted(bulunan)


SAYILAR = {"sifir": 0, "bir": 1, "iki": 2, "uc": 3, "dort": 4, "bes": 5, "alti": 6, "yedi": 7,
           "sekiz": 8, "dokuz": 9, "on": 10, "yirmi": 20, "otuz": 30, "kirk": 40, "elli": 50,
           "altmis": 60, "yetmis": 70, "seksen": 80, "doksan": 90, "yuz": 100, "bin": 1000,
           "milyon": 1_000_000}
_PARCA = sorted(SAYILAR, key=len, reverse=True)


def _parcala(kelime):
    """'ikiyuzelli' -> ['iki','yuz','elli']; sayı değilse None."""
    out, i = [], 0
    while i < len(kelime):
        for p in _PARCA:
            if kelime.startswith(p, i):
                out.append(p)
                i += len(p)
                break
        else:
            return None
    return out


def _deger(parcalar):
    toplam, grup = 0, 0
    for p in parcalar:
        v = SAYILAR[p]
        if v == 100:
            grup = (grup or 1) * 100
        elif v >= 1000:
            toplam += (grup or 1) * v
            grup = 0
        else:
            grup += v
    return toplam + grup


def sayilari_bul(metin):
    k = katla(metin)
    bulunan = []
    for m in re.finditer(r"(?<![\w.,])\d{1,3}(?:\.\d{3})+(?:,\d+)?(?![\w.,]*\d)|(?<![\w.,])\d+,\d+(?![\w.,]*\d)", k):
        s = m.group()
        bulunan.append((m.start(), metin[m.start():m.end()], float(s.replace(".", "").replace(",", "."))))
    # yazıyla tutarlar: bir sayı dizisi, ardından lira/tl ve isteğe bağlı kuruş kısmı
    kelimeler = [(w.start(), w.end(), w.group()) for w in re.finditer(r"[a-z]+", k)]
    i = 0
    while i < len(kelimeler):
        j, parcalar = i, []
        while j < len(kelimeler):
            p = _parcala(kelimeler[j][2])
            if p is None:
                break
            parcalar += p
            j += 1
        birim = kelimeler[j][2] if j < len(kelimeler) else ""
        # tek başına "bir" gibi sözcükleri sayı saymamak için: ya ardından para birimi gelmeli
        # ya da dizide yüz/bin/milyon geçmeli
        if parcalar and (birim in ("lira", "tl") or {"yuz", "bin", "milyon"} & set(parcalar)):
            deger, son = float(_deger(parcalar)), kelimeler[j - 1][1]
            if birim in ("lira", "tl"):
                son = kelimeler[j][1]
                # kuruş kısmı
                t, kp = j + 1, []
                while t < len(kelimeler) and _parcala(kelimeler[t][2]) is not None:
                    kp += _parcala(kelimeler[t][2])
                    t += 1
                if kp and t < len(kelimeler) and kelimeler[t][2].startswith("kurus"):
                    deger += _deger(kp) / 100
                    son = kelimeler[t][1]
                    j = t
            bulunan.append((kelimeler[i][0], metin[kelimeler[i][0]:son], deger))
            i = j + 1
        else:
            i = max(j, i + 1)
    return sorted(bulunan)


def normallestir(metin: str, bugun: date) -> str:
    notlar = [f"'{s}' = {t.isoformat()} ({GUN_EN[t.weekday()]})" for _, s, t in tarihleri_bul(metin, bugun)]
    notlar += [f"'{s}' = {v:.2f}" for _, s, v in sayilari_bul(metin)]
    if not notlar:
        return metin
    return metin + "\n\n[Normalization] " + "; ".join(notlar)


# AS3, müdahale 2: sistem istemine eklenen Türkçe kurallar
ISTEM_KURALLARI = """
Turkish-language rules (the customer may write in Turkish):
- Relative dates: weeks start on Monday. "bu <day>" / "bu haftaki <day>" = that day of the current week.
  "haftaya <day>", "gelecek hafta <day>", "önümüzdeki hafta <day>" = that day of NEXT week (not the
  coming one in this week). "yarın" = tomorrow, "öbür gün" = the day after tomorrow.
- Numbers: Turkish uses '.' as thousands separator and ',' as decimal separator: "1.250,50" = 1250.50.
  Amounts may be written in words: "bin iki yüz elli lira elli kuruş" = 1250.50.
- Customers often type without Turkish letters (s=ş, c=ç, g=ğ, i=ı, o=ö, u=ü) and attach suffixes to
  names ("kadikoydeki" = "Kadıköy" + "-deki"). If a lookup by name fails, retry with the Turkish letters
  restored and suffixes removed, or list the records and match them yourself.
- Never pass a name where a tool expects an ID: look the ID up first.
"""
