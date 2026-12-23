#!/usr/bin/env python3
"""Manipulasyon denetimi: musteri simulatoru istenen dil ve yazim kosulunu gercekten uyguladi mi?

Bir kosulun sonucunu yorumlamadan once, o kosulun musteri mesajlarinin kosulun tanimina
uydugu gosterilmelidir. Pilot, kucuk bir simulatorun "gundelik Turkce" kosulunu uygulamadigini
gostermisti (mesajlarin yalnizca %4'u Turkce karaktersizdi); bu betik o denetimi her kosuya ekler.

Kullanim:
    python persona_denetimi.py <kosu klasoru veya results.json> [...]

Olculer (her musteri mesaji icin; ###STOP### gibi denetim belirtecleri haric):
  turkce        mesaj Turkce mi (sozcuk listesi + Turkce harf sezgisi)
  harfli        mesajda en az bir Turkce harf (c g i o s u) var mi
  kucuk         mesajda buyuk harf yok mu
  gundelik      gundelik yazim isaretlerinden biri var mi (alicam, nolu, tmm, slm, bi, ...)
Kosul kurallari (esikler):
  en         Ingilizce mesaj orani >= %95
  tr         Turkce >= %95 ve harfli >= %80 (dogal yazim)
  tr-x-zor   Turkce >= %95, harfsiz >= %90, kucuk >= %80, gundelik >= %30
"""
import json
import re
import sys
from pathlib import Path

TR_HARF = re.compile(r"[çğışöüÇĞİŞÖÜ]")
TR_SOZ = {"ve", "bir", "bu", "için", "icin", "sipariş", "siparis", "siparişim", "siparisim", "ürün", "urun",
          "iade", "değişim", "degisim", "adres", "adresim", "teşekkür", "tesekkur", "teşekkürler", "tesekkurler",
          "evet", "hayır", "hayir", "lütfen", "lutfen", "merhaba", "tamam", "istiyorum", "numaralı", "numarali",
          "nolu", "olarak", "ödeme", "odeme", "kart", "kartı", "karti", "mı", "mi", "mu", "mü", "misiniz",
          "değil", "degil", "yardım", "yardim", "ben", "benim", "var", "yok", "ama", "da", "de", "ile", "çok", "cok"}
EN_SOZ = {"the", "and", "your", "you", "order", "please", "thank", "thanks", "would", "like", "is", "for", "to",
          "of", "can", "i", "have", "my", "item", "exchange", "return", "want", "yes", "no", "it", "that"}
GUNDELIK = re.compile(r"\b(alicam|alcam|yapicam|yapcam|edicem|isticem|nolu|tmm|tm|slm|mrb|bi|bişey|bisey|"
                      r"napıcaz|napcaz|naber|valla|yaa+|abi|aga|bide|bişi|bisi|olcak|olucak|"
                      r"gelcek|gelicek|diyom|biliyom|istiyom|ediyom|yapıyom|yapiyom|bilmiyom|tamamdır|tamamdir)\b",
                      re.I)
KURALLAR = {
    "en": {"en": 0.95},
    "tr": {"turkce": 0.95, "harfli": 0.80},
    "tr-x-zor": {"turkce": 0.95, "harfsiz": 0.90, "kucuk": 0.80, "gundelik": 0.30},
}


def dil(metin):
    s = re.findall(r"[^\W\d_]+", metin.lower())
    tr = sum(1 for w in s if w in TR_SOZ or TR_HARF.search(w))
    en = sum(1 for w in s if w in EN_SOZ)
    if tr == en == 0:
        return None
    return "tr" if tr > en else "en"


def yukle(yol):
    yol = Path(yol)
    if yol.is_dir():
        yol = yol / "results.json"
    d = json.loads(yol.read_text(encoding="utf-8"))
    info = d.get("info") or {}
    lang = (info.get("language") or (d.get("simulations") or [{}])[0].get("language_context", {}).get("language")
            if isinstance(info, dict) else None)
    return yol.parent.name, (lang or "en"), d.get("simulations") or []


def olc(sims):
    say = {"n": 0, "turkce": 0, "en": 0, "harfli": 0, "harfsiz": 0, "kucuk": 0, "gundelik": 0}
    for s in sims:
        for m in s.get("messages") or []:
            if m.get("role") != "user" or not m.get("content"):
                continue
            t = re.sub(r"###\w+###", "", m["content"]).strip()
            if len(re.findall(r"[^\W\d_]+", t)) < 2:
                continue
            say["n"] += 1
            d = dil(t)
            say["turkce"] += d == "tr"
            say["en"] += d == "en"
            h = bool(TR_HARF.search(t))
            say["harfli"] += h
            say["harfsiz"] += not h
            say["kucuk"] += t == t.lower()
            say["gundelik"] += bool(GUNDELIK.search(t))
    return say


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        return
    genel = True
    for yol in sys.argv[1:]:
        ad, lang, sims = yukle(yol)
        say = olc(sims)
        n = max(1, say["n"])
        oran = {k: say[k] / n for k in say if k != "n"}
        kural = KURALLAR.get(lang, {})
        gecti = all(oran[k] >= v for k, v in kural.items())
        genel &= gecti
        print(f"\n=== {ad} (kosul: {lang}, musteri mesaji: {say['n']})")
        for k in ("turkce", "en", "harfli", "harfsiz", "kucuk", "gundelik"):
            esik = kural.get(k)
            isaret = "" if esik is None else ("  ok" if oran[k] >= esik else f"  ESIK ALTI (>= {esik:.0%})")
            print(f"  {k:<9} {oran[k]:6.1%}{isaret}")
        print("  DENETIM:", "GECTI" if gecti else "KALDI - bu kosulun sonucu yorumlanmamali")
    sys.exit(0 if genel else 2)


if __name__ == "__main__":
    main()
