#!/usr/bin/env python3
"""tau2-bench icin yalnizca metin modunda calisan Turkce dil paketlerini uretir.

Iki paket:
  tr        : musteri standart, duzgun Turkce yazar (projede K2: Turkce diyalog,
              magaza veritabani Ingilizce kalir).
  tr-x-zor  : ayni gorevler; musteri telefondan, Turkce karakter kullanmadan,
              gundelik kisaltmalarla yazar (K2 + Turkceye ozgu guclukler).

Kullanim:  python paket_uret.py <tau2-bench kok dizini>
Paketler <kok>/data/tau2/multilingual/<dil>/ altina yazilir.
"""
import json
import shutil
import sys
from pathlib import Path

import yaml

URUNLER = {
    "Action Camera": "aksiyon kamerası", "Air Purifier": "hava temizleyici",
    "Backpack": "sırt çantası", "Bicycle": "bisiklet", "Bluetooth Speaker": "Bluetooth hoparlör",
    "Bookshelf": "kitaplık", "Coffee Maker": "kahve makinesi", "Cycling Helmet": "bisiklet kaskı",
    "Desk Lamp": "masa lambası", "Digital Camera": "dijital fotoğraf makinesi",
    "Dumbbell Set": "dambıl seti", "E-Reader": "e-kitap okuyucu",
    "Electric Kettle": "elektrikli su ısıtıcısı (kettle)", "Electric Toothbrush": "elektrikli diş fırçası",
    "Espresso Machine": "espresso makinesi", "Fleece Jacket": "polar ceket",
    "Gaming Mouse": "oyuncu faresi", "Garden Hose": "bahçe hortumu", "Grill": "mangal",
    "Headphones": "kulaklık", "Hiking Boots": "yürüyüş botu",
    "Indoor Security Camera": "iç mekân güvenlik kamerası", "Jigsaw Puzzle": "yapboz",
    "LED Light Bulb": "LED ampul", "Laptop": "dizüstü bilgisayar", "Luggage Set": "valiz seti",
    "Makeup Kit": "makyaj seti", "Mechanical Keyboard": "mekanik klavye", "Notebook": "defter",
    "Office Chair": "ofis sandalyesi", "Patio Umbrella": "bahçe şemsiyesi", "Perfume": "parfüm",
    "Pet Bed": "evcil hayvan yatağı", "Portable Charger": "taşınabilir şarj cihazı (powerbank)",
    "Running Shoes": "koşu ayakkabısı", "Skateboard": "kaykay", "Smart Thermostat": "akıllı termostat",
    "Smart Watch": "akıllı saat", "Smartphone": "akıllı telefon", "Sneakers": "spor ayakkabı",
    "Sunglasses": "güneş gözlüğü", "T-Shirt": "tişört", "Tablet": "tablet", "Tea Kettle": "çaydanlık",
    "Vacuum Cleaner": "elektrikli süpürge", "Wall Clock": "duvar saati", "Water Bottle": "su şişesi",
    "Wireless Earbuds": "kablosuz kulaklık", "Wristwatch": "kol saati", "Yoga Mat": "yoga matı",
}

TERIMLER = [
    ("user ID", "kullanıcı kimliği", "everyday speech often just says 'kullanıcı adım'"),
    ("zip code", "posta kodu", ""),
    ("order", "sipariş", ""),
    ("order ID", "sipariş numarası", ""),
    ("order status", "sipariş durumu", ""),
    ("pending order", "bekleyen sipariş", "also 'henüz gönderilmemiş sipariş'"),
    ("delivered order", "teslim edilen sipariş", ""),
    ("cancellation", "iptal", ""),
    ("return", "iade", ""),
    ("exchange", "değişim", "also 'değiştirmek istiyorum'"),
    ("refund", "para iadesi", "also simply 'iade' or 'paramın iadesi'"),
    ("product", "ürün", ""),
    ("item", "ürün", "a line in an order; natives rarely use a separate word"),
    ("option", "seçenek", "when specifying, natives say 'renk', 'beden', 'boyut' or 'malzeme'"),
    ("item ID", "ürün numarası", ""),
    ("availability", "stok durumu", "also 'stokta var mı'"),
    ("price difference", "fiyat farkı", ""),
    ("tracking number", "kargo takip numarası", ""),
    ("shipping address", "teslimat adresi", ""),
    ("default address", "varsayılan adres", "also 'kayıtlı adresim'"),
    ("payment method", "ödeme yöntemi", ""),
    ("credit card", "kredi kartı", ""),
    ("gift card", "hediye kartı", ""),
    ("PayPal account", "PayPal", "brand name, kept as is"),
    ("human agent", "müşteri temsilcisi", "also 'gerçek bir kişi' or 'yetkili biri'"),
]


def text_guidelines(zor: bool) -> str:
    lines = ["## LANGUAGE LOCALIZATION (Turkish)", ""]
    lines += [
        "### Dates, numbers and amounts",
        "Write every date, number and amount with Turkish conventions and never mix English and "
        "Turkish words inside one value. Dates as '21 Kasım 2024'; amounts with the currency word "
        "after the number, a decimal comma and a dot for thousands: '45,50 dolar', '1.250,75 dolar'.",
        "",
        "### Identifiers stay exact",
        "Keep user IDs, order numbers (such as #W1234567), item and product IDs, email addresses and "
        "zip codes character-exact as given in your instructions: never translate, re-space or "
        "reformat them.",
        "",
        "### Domain terms — say them in Turkish",
        "Use these natural Turkish terms for the service vocabulary; do not switch into the English "
        "term mid-sentence. If your persona's register genuinely code-switches a term, the persona "
        "instructions take precedence.",
    ]
    for en, tr, note in TERIMLER:
        lines.append(f"- {en} → “{tr}”" + (f" ({note}.)" if note else ""))
    lines += [
        "",
        "### Products and options — name them as a Turkish customer would",
        "The store's catalog is in English, but you are a Turkish customer: refer to products and "
        "option values (colors, sizes, materials) by their everyday Turkish names, for example "
        "'mavi', 'büyük boy', 'deri'. Matching them to the catalog is the agent's job. Use these "
        "product names:",
    ]
    for en, tr in URUNLER.items():
        lines.append(f"- {en} → “{tr}”")
    if zor:
        lines += [
            "",
            "### Casual typing (applies to everything you write)",
            "Even the Turkish terms above are typed in your casual phone style: without Turkish-"
            "specific letters and mostly lowercase ('su sisesi', 'masa lambasi', 'kredi karti').",
        ]
    return "\n".join(lines) + "\n"


def gender_guidance(g: str) -> str:
    return (f"You are {g}. When you refer to yourself in the first person, use grammatically correct "
            f"first-person gender agreement for {g} speakers in the language you are speaking (verb "
            "forms, adjectives, participles, and any other gendered elements). This matters only in "
            "languages that mark grammatical gender; in languages that do not, it has no effect.")


ORTAK = [
    "If the agent writes only in English, keep writing in Turkish and ask once: 'Türkçe devam "
    "edebilir miyiz, lütfen?'. Do not switch into sustained English; at most a brand or model name "
    "stays in English.",
    "When you want to refuse, you often soften it instead of a flat 'hayır': 'Şey, aslında pek "
    "istemiyorum', 'Sanırım o bana uymaz', or you simply restate what you want.",
]

ZOR = [
    "You are typing quickly on a phone keyboard. Write WITHOUT Turkish-specific letters (c for ç, "
    "g for ğ, i for ı, I for İ, o for ö, s for ş, u for ü), mostly in lowercase, with little "
    "punctuation. Examples: 'merhaba siparisimi iptal etmek istiyorum', 'su sisesini degistirmek "
    "istiyorum daha buyugu olsun'. This is simply how you type, and it takes precedence over any "
    "general instruction to write Turkish with its native diacritics.",
    "Use the colloquial spellings and short forms common in Turkish texting: 'alicam' (alacağım), "
    "'yapicam' (yapacağım), 'bi' (bir), 'nolu' (numaralı), 'tmm' (tamam), 'olur mu acaba', 'yok ya'. "
    "Attach suffixes directly to names, numbers and brands without an apostrophe: 'paypaldan', "
    "'kredi kartima', 'W2378156 nolu siparisim'.",
    "Your casual style never changes the identifiers themselves: user IDs, order numbers, item IDs, "
    "emails and zip codes stay character-exact.",
]


def personas(zor: bool) -> dict:
    extra = ZOR if zor else []
    elif_ = {
        "gender": "female", "locale": "TR-IST", "variety": "Istanbul Turkish (Türkiye)",
        "gender_guidance": gender_guidance("female"),
        "pragmatics_clauses": ([] if zor else [
            "Write natural, polite everyday Istanbul Turkish in Latin script with correct Turkish "
            "characters (ç, ğ, ı, İ, ö, ş, ü) and normal punctuation."]) + [
            "Address the agent with the polite 'siz' form throughout: 'Merhaba, bir siparişimle "
            "ilgili yardımcı olabilir misiniz?', 'Rica etsem kontrol eder misiniz?'.",
            *ORTAK,
            "When something works out you thank warmly and briefly: 'Çok teşekkür ederim, çok "
            "naziksiniz', 'Elinize sağlık'.",
            *extra],
        "agent_background_clause": "The customer is originally from Istanbul, Türkiye and writes in "
            "Turkish — expect Istanbul Turkish. This describes their linguistic and regional "
            "background, not necessarily their current physical location.",
        "language_directive": {"origin": "Istanbul, Türkiye"},
    }
    murat = {
        "gender": "male", "locale": "TR-ANK", "variety": "Standard Turkish (Ankara, Türkiye)",
        "gender_guidance": gender_guidance("male"),
        "pragmatics_clauses": ([] if zor else [
            "Write plain, direct standard Turkish in Latin script with correct Turkish characters "
            "(ç, ğ, ı, İ, ö, ş, ü)."]) + [
            "You use the polite 'siz' form but keep sentences short and to the point: 'Merhaba, "
            "siparişimi iptal etmek istiyorum.', 'Tamam, onaylıyorum.', 'Başka bir şey yok, "
            "teşekkürler.'",
            *ORTAK,
            "When frustrated you stay polite but become curt and repeat your request: 'Az önce "
            "söyledim, tekrar ediyorum: ...'.",
            *extra],
        "agent_background_clause": "The customer is originally from Ankara, Türkiye and writes in "
            "Turkish — expect standard Turkish. This describes their linguistic and regional "
            "background, not necessarily their current physical location.",
        "language_directive": {"origin": "Ankara, Türkiye"},
    }
    sfx = "_zor_v1" if zor else "_v1"
    return {f"elif_tr{sfx}": elif_, f"murat_tr{sfx}": murat}


def build(root: Path, language: str, zor: bool) -> Path:
    src = root / "data" / "tau2" / "multilingual" / "en"
    out = root / "data" / "tau2" / "multilingual" / language
    out.mkdir(parents=True, exist_ok=True)
    tasks_name, meta_name = f"retail_tasks_{language}.json", f"retail_metadata_{language}.json"
    shutil.copyfile(src / "retail_tasks_en.json", out / tasks_name)
    shutil.copyfile(src / "retail_metadata_en.json", out / meta_name)
    pack = {
        "schema_version": 3,
        "language": language,
        "revision": f"{language}-text-retail-canonical-v1",
        # Ad musteri ve ajan talimatlarinda "Turkish" olarak gecer; zor surum yalnizca
        # kisilik maddeleriyle ayrisir, boylece ajana farkli bir dil adi gitmez.
        "display_name": "Turkish",
        "name_order": "given_first",
        "agent_greeting": "Merhaba! Size nasıl yardımcı olabilirim?",
        "agent_language_clause": "Respond in Turkish using Latin script with correct Turkish "
            "characters; keep IDs, codes and catalog names exact where you must quote them; mirror "
            "the user's register and code-switching.",
        "personas": personas(zor),
        "domains": {
            "retail": {
                "revision": f"{language}-retail-canonical-v1",
                "source": "registry",
                "tasks_file": tasks_name,
                "task_metadata_file": meta_name,
                "canonical_scenario": True,
                "text_guidelines": text_guidelines(zor),
            }
        },
    }
    (out / "pack.yaml").write_text(
        yaml.safe_dump(pack, allow_unicode=True, sort_keys=False, width=100), encoding="utf-8")
    return out


if __name__ == "__main__":
    root = Path(sys.argv[1]).resolve()
    for lang, zor in (("tr", False), ("tr-x-zor", True)):
        print(build(root, lang, zor))
