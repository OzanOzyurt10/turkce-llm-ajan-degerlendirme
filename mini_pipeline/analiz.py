#!/usr/bin/env python3
"""Pipeline sonuclarini analiz eder: basari orani, hata turu, dil tutarliligi, token.

Kullanim:
    python analiz.py sonuc_qwen3_4b_x3.jsonl
    python analiz.py sonuc_a.jsonl sonuc_b.jsonl      (modelleri yan yana karsilastirir)
    python analiz.py sonuc_a.jsonl --kalanlar           (kalan denemelerin cumlelerini de yazar)

Hata turu, konusmadaki arac cagrilari yeni bir veritabanina yeniden uygulanip
sonuc beklenen veritabaniyla alan alan karsilastirilarak belirlenir.
Her dosya icin ayrintili satirlar analiz_<dosya>.csv olarak kaydedilir.
"""
import csv
import importlib.util
import json
import os
import re
import sys
from collections import Counter, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location("mp", os.path.join(HERE, "mini_pipeline.py"))
mp = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(mp)
TASKS = {t["id"]: t for t in mp.TASKS}
VARIANTS = ["en", "tr", "tr_hard"]
VLABEL = {"en": "Ingilizce", "tr": "Turkce", "tr_hard": "Zor Turkce"}

HATA_ADI = {
    "tarih_degeri": "Yanlis tarih (goreli tarih)",
    "sayi_degeri": "Yanlis tutar (sayi bicimi)",
    "sube_degeri": "Yanlis sube secildi",
    "durum_degeri": "Yanlis durum degisikligi",
    "yanlis_kayit": "Yanlis kayit degistirildi",
    "sube_eslesmedi": "Sube kimligi yerine ad gonderildi",
    "isim_eslesmedi": "Ad kayitla eslesmedi (karaktersiz yazim)",
    "tarih_bicimi": "Tarih bicimi reddedildi",
    "sayi_bicimi": "Tutar bicimi reddedildi",
    "arac_hatasi": "Diger arac hatasi",
    "adim_siniri": "Adim sinirina ulasildi",
    "islem_yapilmadi": "Islem yapilmadan birakildi",
    "api_hatasi": "API / baglanti hatasi (gecersiz deneme)",
}

WRITE_TOOLS = {"reschedule_delivery", "redirect_to_branch", "update_cod_amount", "cancel_shipment"}


def replay(messages):
    """Konusmadaki arac cagrilarini yeni veritabanina uygular; (db, cagrilar) dondurur."""
    db = mp.fresh_db()
    calls = []
    for m in messages:
        if m.get("role") != "assistant":
            continue
        for tc in m.get("tool_calls") or []:
            fn = tc.get("function", {})
            try:
                args = json.loads(fn.get("arguments") or "{}")
                res = mp.call_tool(db, fn.get("name"), args)
            except (json.JSONDecodeError, TypeError):
                args, res = {}, {"error": "invalid json"}
            calls.append((fn.get("name"), args, res))
    return db, calls


def classify(r):
    if r.get("error"):
        return "api_hatasi"
    task = TASKS[r["task"]]
    db, calls = replay(r["messages"])
    target, base = mp.expected_db(task), mp.fresh_db()
    if db == target:
        return None
    ships = db["shipments"]
    # 1) degismemesi gereken bir kayit degistirildi (or. olumsuzluk hatasi)
    for tn, rec in ships.items():
        if target["shipments"][tn] == base["shipments"][tn] and rec != base["shipments"][tn]:
            return "yanlis_kayit"
    # 2) dogru kayit degisti ama deger yanlis
    for tn, rec in ships.items():
        for field, val in rec.items():
            want, orig = target["shipments"][tn][field], base["shipments"][tn][field]
            if val != want and val != orig:
                return {"delivery_date": "tarih_degeri", "cod_amount": "sayi_degeri",
                        "pickup_branch": "sube_degeri", "status": "durum_degeri"}.get(field, "arac_hatasi")
    # 2b) dogru arac dogru kayitla basariyla cagrildi ama deger yanlis
    #     (or. tarihi kargonun zaten var olan tarihine "degistirmek" veritabaninda iz birakmaz)
    for name, want in task["oracle"]:
        for n, args, res in calls:
            if n != name or not isinstance(res, dict) or "error" in res:
                continue
            if args.get("tracking_no") != want.get("tracking_no"):
                continue
            for k, val in want.items():
                if k != "tracking_no" and args.get(k) != val:
                    return {"new_date": "tarih_degeri", "amount": "sayi_degeri",
                            "branch_id": "sube_degeri"}.get(k, "arac_hatasi")
    # 3) beklenen degisiklik hic yapilmadi
    errors = [(n, a, res) for n, a, res in calls if isinstance(res, dict) and "error" in res]
    names = [n for n, _, _ in errors]
    if "find_customer_by_name" in names:
        return "isim_eslesmedi"
    if "redirect_to_branch" in names:
        return "sube_eslesmedi"
    if "reschedule_delivery" in names:
        return "tarih_bicimi"
    if "update_cod_amount" in names:
        return "sayi_bicimi"
    if errors:
        return "arac_hatasi"
    if sum(1 for m in r["messages"] if m.get("role") == "assistant") >= 10:
        return "adim_siniri"
    return "islem_yapilmadi"


PROPER = re.compile(r"Kadıköy|Beşiktaş|Çankaya|Karşıyaka|İstanbul|Şükrü|Öztürk|Ayşe|Yılmaz|Çağla|Güneş|Şubesi|kuruş", re.I)
TR_WORDS = {"ve", "bir", "için", "olarak", "numaralı", "kargonuz", "kargo", "kargonun", "teslimat", "teslim",
            "edildi", "güncellendi", "tarihi", "iptal", "tutarı", "tamam", "gönderi", "gönderisi", "edilmiştir",
            "ertelendi", "yarın", "şube", "şubesi'nden", "kendiniz"}
EN_WORDS = {"the", "has", "been", "your", "to", "of", "and", "shipment", "delivery", "is", "was", "for",
            "updated", "cancelled", "canceled", "rescheduled", "will", "be", "branch", "amount"}


def final_reply(r):
    for m in reversed(r["messages"]):
        if m.get("role") == "assistant":
            c = m.get("content")
            if isinstance(c, list):
                c = " ".join(x.get("text", "") for x in c if isinstance(x, dict))
            c = re.sub(r"<think>.*?</think>", "", c or "", flags=re.S).strip()
            if c:
                return c
    return ""


def reply_lang(text):
    t = PROPER.sub(" ", text)
    words = re.findall(r"[^\W\d_]+", t.lower())
    tr = sum(1 for w in words if w in TR_WORDS or re.search(r"[çğışöü]", w))
    en = sum(1 for w in words if w in EN_WORDS)
    if tr == en == 0:
        return "belirsiz"
    return "tr" if tr > en else "en"


def text_of(r):
    """Denemede sorulan cumle (eski kayitlarda yoktu: ilk soyleyis kullanilmisti)."""
    return r.get("text") or mp.phrasings(TASKS[r["task"]], r["variant"])[r.get("phrasing", 0)]


def analyse(path, show_failed):
    rows = [json.loads(l) for l in open(path, encoding="utf-8") if l.strip()]
    model = next((r.get("model") for r in rows if r.get("model")), os.path.basename(path))
    passed, total, tok, consistent, judged = (defaultdict(int) for _ in range(5))
    by_task = defaultdict(lambda: [0, 0])
    err_types = defaultdict(Counter)
    out_rows, failed_texts = [], defaultdict(list)
    for r in rows:
        v, ph = r["variant"], r.get("phrasing", 0)
        etype = classify(r) if not r["passed"] else None
        lang = reply_lang(final_reply(r)) if not r.get("error") else "-"
        if etype != "api_hatasi":
            total[v] += 1
            passed[v] += r["passed"]
            by_task[(r["task"], v)][0] += r["passed"]
            by_task[(r["task"], v)][1] += 1
            tok[v] += r["tokens"]["input"] + r["tokens"]["output"]
            if lang != "belirsiz":
                judged[v] += 1
                consistent[v] += (lang == ("en" if v == "en" else "tr"))
        if etype:
            err_types[v][etype] += 1
            if etype != "api_hatasi":
                failed_texts[(r["task"], v)].append((ph + 1, text_of(r), HATA_ADI[etype]))
        out_rows.append({"model": model, "task": r["task"], "variant": v, "phrasing": ph + 1,
                         "trial": r["trial"] + 1, "passed": int(r["passed"]), "error_type": etype or "",
                         "reply_lang": lang, "tokens": r["tokens"]["input"] + r["tokens"]["output"],
                         "text": text_of(r)})

    print(f"\n=== {model}  ({os.path.basename(path)}, {len(rows)} satir) ===")
    print(f"{'gorev':<20}" + "".join(f"{VLABEL[v]:>13}" for v in VARIANTS))
    for t in TASKS:
        print(f"{t:<20}" + "".join(f"{'%d/%d' % tuple(by_task[(t, v)]):>13}" for v in VARIANTS))
    print(f"{'BASARI ORANI':<20}" + "".join(
        f"{(100 * passed[v] / total[v] if total[v] else 0):>12.0f}%" for v in VARIANTS))
    print(f"{'ort. token/deneme':<20}" + "".join(
        f"{(tok[v] / total[v] if total[v] else 0):>13.0f}" for v in VARIANTS))
    print(f"{'dil tutarliligi':<20}" + "".join(
        f"{('%d/%d' % (consistent[v], judged[v])):>13}" for v in VARIANTS))

    print("\nHata turleri:")
    all_types = sorted({e for v in VARIANTS for e in err_types[v]}, key=lambda e: -sum(err_types[v][e] for v in VARIANTS))
    if not all_types:
        print("  (kalan deneme yok)")
    for e in all_types:
        print(f"  {HATA_ADI[e]:<42}" + "".join(f"{err_types[v][e]:>6}" for v in VARIANTS)
              + f"   toplam {sum(err_types[v][e] for v in VARIANTS)}")

    if show_failed:
        print("\nKalan denemelerin cumleleri:")
        for (t, v), items in sorted(failed_texts.items()):
            for ph, text, why in items:
                print(f"  {t} {v} ifade {ph}: {text!r}  ->  {why}")

    csv_path = os.path.join(os.path.dirname(os.path.abspath(path)),
                            "analiz_" + os.path.splitext(os.path.basename(path))[0] + ".csv")
    with open(csv_path, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(out_rows[0].keys()))
        w.writeheader()
        w.writerows(out_rows)
    print(f"\nAyrintili satirlar: {os.path.basename(csv_path)}")
    return model, {v: (passed[v], total[v]) for v in VARIANTS}


def main():
    files = [a for a in sys.argv[1:] if not a.startswith("--")]
    if not files:
        print(__doc__)
        return
    summary = [analyse(p, "--kalanlar" in sys.argv) for p in files]
    if len(summary) > 1:
        print("\n=== Karsilastirma (basari orani) ===")
        print(f"{'model':<34}" + "".join(f"{VLABEL[v]:>13}" for v in VARIANTS))
        for model, res in summary:
            print(f"{model[:33]:<34}" + "".join(
                f"{(100 * res[v][0] / res[v][1] if res[v][1] else 0):>12.0f}%" for v in VARIANTS))


if __name__ == "__main__":
    main()
