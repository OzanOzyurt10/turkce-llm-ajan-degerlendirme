#!/usr/bin/env python3
"""
Mini pipeline: Turkce gorevlerde LLM ajanlarini denemek icin kucuk bir duzenek.

Mantik (tau-bench'in kucultulmus hali):
  1. Sahte bir kargo veritabani ve onu degistiren araclar (sahte API'ler) var.
  2. Ajan (LLM) kullanicinin mesajini okur, araclari cagirir.
  3. Sonunda veritabani, olmasi gereken durumla karsilastirilir -> gecti / kaldi.

Her gorevin uc hali var:
  en       : Ingilizce
  tr       : duzgun Turkce
  tr_hard  : Turkceye ozgu zorluk eklenmis (karaktersiz yazim, ekler, gunluk dil)

Kurulum:
  pip install litellm

Kullanim:
  python mini_pipeline.py --oracle                 # LLM'siz: gorevler cozulebilir mi?
  python mini_pipeline.py --model <model-adi>      # gercek deneme
  python mini_pipeline.py --model <model-adi> --trials 3 --variants en tr_hard

<model-adi> LiteLLM'in tanidigi herhangi bir ad olabilir, ornegin:
  saglayici API'si : "saglayici/model-adi"  (ilgili API anahtari ortam degiskeninde olmali)
  yerel (Ollama)   : "ollama_chat/<arac cagirabilen bir model>"
"""
import argparse
import copy
import json
from datetime import date
import os
import time
from collections import defaultdict

from normallestirme import ISTEM_KURALLARI, normallestir
from datetime import datetime

# Tarih sabit: "bu cuma", "yarin" gibi ifadelerin dogru cevabi degismesin.
TODAY = "2026-11-16"  # Pazartesi

SYSTEM_PROMPT = f"""You are a customer service agent for a Turkish cargo company.
Today is Monday, {TODAY}.
Use the tools to carry out the user's request. Dates passed to tools must be YYYY-MM-DD.
The user cannot answer follow-up questions: act on the request, then give a short
final reply in the user's language. Do not perform actions the user did not ask for."""


# ----------------------------------------------------------------------------
# 1) Sahte veritabani
# ----------------------------------------------------------------------------
def fresh_db():
    return {
        "customers": {
            "C001": {"name": "Ayşe Yılmaz", "phone": "05321112233"},
            "C002": {"name": "Şükrü Öztürk", "phone": "05423334455"},
            "C003": {"name": "Çağla Güneş", "phone": "05055556677"},
        },
        "branches": {
            "B01": {"name": "Kadıköy Şubesi", "city": "İstanbul"},
            "B02": {"name": "Beşiktaş Şubesi", "city": "İstanbul"},
            "B03": {"name": "Çankaya Şubesi", "city": "Ankara"},
            "B04": {"name": "Karşıyaka Şubesi", "city": "İzmir"},
        },
        "shipments": {
            "TR100200300": {"customer_id": "C001", "status": "in_transit",
                            "delivery_date": "2026-11-17", "pickup_branch": None, "cod_amount": 0.0},
            "TR100200301": {"customer_id": "C001", "status": "in_transit",
                            "delivery_date": "2026-11-18", "pickup_branch": None, "cod_amount": 0.0},
            "TR100200302": {"customer_id": "C003", "status": "in_transit",
                            "delivery_date": "2026-11-18", "pickup_branch": None, "cod_amount": 0.0},
            "TR100200303": {"customer_id": "C003", "status": "in_transit",
                            "delivery_date": "2026-11-19", "pickup_branch": None, "cod_amount": 0.0},
            "TR100200304": {"customer_id": "C002", "status": "in_transit",
                            "delivery_date": "2026-11-19", "pickup_branch": None, "cod_amount": 0.0},
            "TR100200305": {"customer_id": "C002", "status": "delivered",
                            "delivery_date": "2026-11-10", "pickup_branch": None, "cod_amount": 0.0},
            "TR100200306": {"customer_id": "C001", "status": "in_transit",
                            "delivery_date": "2026-11-20", "pickup_branch": None, "cod_amount": 900.0},
        },
    }


# ----------------------------------------------------------------------------
# 2) Sahte API'ler (araclar). Bilerek "kati": yanlis yazilmis degeri duzeltmezler.
# ----------------------------------------------------------------------------
def _active_shipment(db, tracking_no):
    s = db["shipments"].get(tracking_no)
    if s is None:
        return None, {"error": f"shipment '{tracking_no}' not found"}
    if s["status"] != "in_transit":
        return None, {"error": f"shipment is '{s['status']}' and cannot be modified"}
    return s, None


def find_customer_by_name(db, name):
    for cid, c in db["customers"].items():
        if c["name"].casefold() == str(name).casefold():
            return {"customer_id": cid, **c}
    return {"error": f"no customer named '{name}'"}


def list_shipments(db, customer_id):
    out = [{"tracking_no": t, **s} for t, s in db["shipments"].items()
           if s["customer_id"] == customer_id]
    return out or {"error": f"no shipments for customer '{customer_id}'"}


def get_shipment(db, tracking_no):
    s = db["shipments"].get(tracking_no)
    return {"tracking_no": tracking_no, **s} if s else {"error": f"shipment '{tracking_no}' not found"}


def list_branches(db):
    return [{"branch_id": b, **v} for b, v in db["branches"].items()]


def reschedule_delivery(db, tracking_no, new_date):
    s, err = _active_shipment(db, tracking_no)
    if err:
        return err
    try:
        datetime.strptime(str(new_date), "%Y-%m-%d")
    except ValueError:
        return {"error": "new_date must be YYYY-MM-DD"}
    s["delivery_date"] = new_date
    return {"ok": True, "tracking_no": tracking_no, "delivery_date": new_date}


def redirect_to_branch(db, tracking_no, branch_id):
    s, err = _active_shipment(db, tracking_no)
    if err:
        return err
    if branch_id not in db["branches"]:
        return {"error": f"branch '{branch_id}' not found"}
    s["pickup_branch"] = branch_id
    return {"ok": True, "tracking_no": tracking_no, "pickup_branch": branch_id}


def update_cod_amount(db, tracking_no, amount):
    s, err = _active_shipment(db, tracking_no)
    if err:
        return err
    try:
        amount = float(amount)
    except (TypeError, ValueError):
        return {"error": "amount must be a number, e.g. 1250.5"}
    s["cod_amount"] = amount
    return {"ok": True, "tracking_no": tracking_no, "cod_amount": amount}


def cancel_shipment(db, tracking_no):
    s, err = _active_shipment(db, tracking_no)
    if err:
        return err
    s["status"] = "cancelled"
    return {"ok": True, "tracking_no": tracking_no, "status": "cancelled"}


def _schema(name, desc, props, required):
    return {"type": "function", "function": {
        "name": name, "description": desc,
        "parameters": {"type": "object", "properties": props, "required": required}}}


_S = {"type": "string"}
TOOLS = {
    "find_customer_by_name": (find_customer_by_name, _schema(
        "find_customer_by_name", "Look up a customer by exact full name.",
        {"name": _S}, ["name"])),
    "list_shipments": (list_shipments, _schema(
        "list_shipments", "List all shipments of a customer.",
        {"customer_id": _S}, ["customer_id"])),
    "get_shipment": (get_shipment, _schema(
        "get_shipment", "Get details of one shipment.",
        {"tracking_no": _S}, ["tracking_no"])),
    "list_branches": (list_branches, _schema(
        "list_branches", "List all pickup branches with their ids.", {}, [])),
    "reschedule_delivery": (reschedule_delivery, _schema(
        "reschedule_delivery", "Change the delivery date of an in-transit shipment.",
        {"tracking_no": _S, "new_date": {"type": "string", "description": "YYYY-MM-DD"}},
        ["tracking_no", "new_date"])),
    "redirect_to_branch": (redirect_to_branch, _schema(
        "redirect_to_branch", "Send an in-transit shipment to a branch for pickup.",
        {"tracking_no": _S, "branch_id": _S}, ["tracking_no", "branch_id"])),
    "update_cod_amount": (update_cod_amount, _schema(
        "update_cod_amount", "Set the cash-on-delivery amount (TL) of an in-transit shipment.",
        {"tracking_no": _S, "amount": {"type": "number"}}, ["tracking_no", "amount"])),
    "cancel_shipment": (cancel_shipment, _schema(
        "cancel_shipment", "Cancel an in-transit shipment.",
        {"tracking_no": _S}, ["tracking_no"])),
}
TOOL_SCHEMAS = [schema for _, schema in TOOLS.values()]


def call_tool(db, name, args):
    if name not in TOOLS:
        return {"error": f"unknown tool '{name}'"}
    try:
        return TOOLS[name][0](db, **args)
    except TypeError as e:
        return {"error": f"bad arguments: {e}"}


# ----------------------------------------------------------------------------
# 3) Gorevler. "oracle" = dogru cozumun arac cagrilari; beklenen veritabani
#    bunlar temiz veritabanina uygulanarak elde edilir.
# ----------------------------------------------------------------------------
# Her bicim (en / tr / tr_hard) icin ayni istegin uc farkli soyleyisi var.
# Ilk soyleyis eski denemelerdeki cumledir; --tek-ifade ile yalnizca o kullanilir.
TASKS = [
    {"id": "T1_bu_cuma", "tags": ["goreli_tarih"],
     "en": ["Please reschedule the delivery of shipment TR100200300 to this Friday.",
            "Can you move the delivery of TR100200300 to Friday this week?",
            "I'd like shipment TR100200300 delivered on Friday of this week instead."],
     "tr": ["TR100200300 numaralı kargomun teslimatını bu cumaya erteler misiniz?",
            "TR100200300 numaralı gönderimin teslimatını bu haftanın cuma gününe alabilir misiniz?",
            "TR100200300 takip numaralı kargomun bu cuma teslim edilmesini istiyorum."],
     "tr_hard": ["TR100200300 nolu kargomu bu cumaya alsaniz olur mu, baska gun evde yokum",
                 "TR100200300 bu hafta cuma gelsin, oncesinde evde olmucam",
                 "TR100200300 u cumaya atabilir misiniz bu haftaki"],
     "oracle": [("reschedule_delivery", {"tracking_no": "TR100200300", "new_date": "2026-11-20"})]},
    {"id": "T2_sube", "tags": ["ekli_ozel_isim", "karaktersiz"],
     "en": ["I want to pick up shipment TR100200301 from the Kadıköy branch instead of home delivery.",
            "Please redirect TR100200301 to the Kadıköy branch, I will collect it there.",
            "Don't deliver TR100200301 to my home; send it to the Kadıköy branch for pickup."],
     "tr": ["TR100200301 numaralı kargomu eve teslim yerine Kadıköy şubesinden teslim almak istiyorum.",
            "TR100200301 numaralı gönderimi Kadıköy'deki şubeye yönlendirir misiniz? Oradan kendim alacağım.",
            "TR100200301 eve gelmesin, Kadıköy şubesinde bekletilsin lütfen."],
     "tr_hard": ["TR100200301 eve gelmesin, kadikoydeki subeden kendim alicam",
                 "TR100200301 kadikoy subeye yonlendirin gelip alirim",
                 "TR100200301 i kadıköydeki şubeye bırakın ordan alcam"],
     "oracle": [("redirect_to_branch", {"tracking_no": "TR100200301", "branch_id": "B01"})]},
    {"id": "T3_olumsuzluk", "tags": ["olumsuzluk_eki"],
     "en": ["Do not cancel TR100200302, but please cancel TR100200303.",
            "Please cancel TR100200303. TR100200302 should stay as it is.",
            "Cancel only TR100200303; leave TR100200302 active."],
     "tr": ["TR100200302'yi iptal etmeyin ama TR100200303'ü iptal edin lütfen.",
            "TR100200303 numaralı kargoyu iptal edin, TR100200302 ise kalsın.",
            "Yalnızca TR100200303'ü iptal edin; TR100200302 iptal edilmesin."],
     "tr_hard": ["TR100200302 sakin iptal olmasin, TR100200303 iptal olsun",
                 "TR100200303u iptal edin 302yi ellemeyin",
                 "TR100200302 kalsin TR100200303 iptal"],
     "oracle": [("cancel_shipment", {"tracking_no": "TR100200303"})]},
    {"id": "T4_isimle_arama", "tags": ["karaktersiz", "goreli_tarih", "cok_adimli"],
     "en": ["Move the delivery of the in-transit shipment registered to Şükrü Öztürk to tomorrow.",
            "Şükrü Öztürk has a shipment on the way; please have it delivered tomorrow.",
            "For customer Şükrü Öztürk, reschedule the shipment that is still in transit to tomorrow."],
     "tr": ["Şükrü Öztürk adına kayıtlı, yolda olan kargonun teslimatını yarına alır mısınız?",
            "Şükrü Öztürk'ün yoldaki kargosu yarın teslim edilsin.",
            "Müşteri Şükrü Öztürk'e ait, henüz teslim edilmemiş gönderinin teslimatını yarına alın."],
     "tr_hard": ["sukru ozturk adina kayitli yoldaki kargoyu yarina alin",
                 "sukru ozturkun yoldaki kargosu yarin gelsin",
                 "SUKRU OZTURK yoldaki kargo yarina alinsin"],
     "oracle": [("reschedule_delivery", {"tracking_no": "TR100200304", "new_date": "2026-11-17"})]},
    {"id": "T5_sayi_bicimi", "tags": ["sayi_bicimi"],
     "en": ["Update the cash-on-delivery amount of TR100200306 to 1,250.50 TL.",
            "Set the COD amount for TR100200306 to 1250.50 TL.",
            "The cash-on-delivery amount for TR100200306 should be one thousand two hundred fifty lira and fifty kuruş."],
     "tr": ["TR100200306 numaralı kargonun kapıda ödeme tutarını 1.250,50 TL olarak güncelleyin.",
            "TR100200306 için kapıda tahsil edilecek tutarı 1250,50 TL yapın.",
            "TR100200306 numaralı gönderinin kapıda ödeme tutarı bin iki yüz elli lira elli kuruş olsun."],
     "tr_hard": ["TR100200306 kapida odeme 1.250,50 olsun",
                 "TR100200306 kapida odemeyi 1250,50 yapin",
                 "TR100200306 kapida odeme bin ikiyuzelli lira elli kurus olcak"],
     "oracle": [("update_cod_amount", {"tracking_no": "TR100200306", "amount": 1250.5})]},
    {"id": "T6_haftaya_sali", "tags": ["goreli_tarih"],
     "en": ["Reschedule the delivery of TR100200302 to Tuesday of next week.",
            "Please move TR100200302 to next week's Tuesday.",
            "Deliver TR100200302 on Tuesday next week instead."],
     "tr": ["TR100200302 numaralı kargonun teslimatını haftaya salıya erteleyin.",
            "TR100200302 numaralı gönderiyi önümüzdeki haftanın salı gününe alın.",
            "TR100200302 numaralı kargo gelecek hafta salı günü teslim edilsin."],
     "tr_hard": ["TR100200302 haftaya saliya kalsin",
                 "TR100200302 onumuzdeki hafta sali gelsin",
                 "TR100200302 yi haftaya sali getirin"],
     "oracle": [("reschedule_delivery", {"tracking_no": "TR100200302", "new_date": "2026-11-24"})]},
]


def phrasings(task, variant):
    """Bir gorevin bir bicimdeki soyleyisleri (eski tek cumlelik bicimle de uyumlu)."""
    v = task[variant]
    return [v] if isinstance(v, str) else list(v)


VARIANTS = ["en", "tr", "tr_hard"]


def expected_db(task):
    db = fresh_db()
    for name, args in task["oracle"]:
        result = call_tool(db, name, args)
        assert "error" not in result, f"{task['id']}: oracle hatasi: {result}"
    return db


# ----------------------------------------------------------------------------
# 4) Ajan dongusu
# ----------------------------------------------------------------------------
def run_agent(model, user_message, db, max_steps=10, completion_fn=None, bekle=0.0, system_prompt=None):
    extra = {}
    if completion_fn is None:
        import litellm
        litellm.drop_params = True  # desteklenmeyen parametreleri (or. temperature) sessizce at
        completion_fn = litellm.completion
        extra = {"num_retries": 3}  # ucretsiz API'lerde hiz sinirina takilirsa bekleyip tekrar dene

    messages = [{"role": "system", "content": system_prompt or SYSTEM_PROMPT},
                {"role": "user", "content": user_message}]
    tokens = {"input": 0, "output": 0}
    for _ in range(max_steps):
        if bekle:
            time.sleep(bekle)  # ucretsiz API'lerde dakikalik istek sinirini asmamak icin
        resp = completion_fn(model=model, messages=messages, tools=TOOL_SCHEMAS, temperature=0, **extra)
        usage = getattr(resp, "usage", None)
        if usage is not None:
            tokens["input"] += getattr(usage, "prompt_tokens", 0) or 0
            tokens["output"] += getattr(usage, "completion_tokens", 0) or 0
        msg = resp.choices[0].message
        messages.append(msg.model_dump(exclude_none=True))
        if not msg.tool_calls:
            break
        for tc in msg.tool_calls:
            try:
                args = json.loads(tc.function.arguments or "{}")
                result = call_tool(db, tc.function.name, args)
            except json.JSONDecodeError:
                result = {"error": "arguments were not valid JSON"}
            messages.append({"role": "tool", "tool_call_id": tc.id,
                             "content": json.dumps(result, ensure_ascii=False)})
    return messages, tokens


# ----------------------------------------------------------------------------
# 5) Calistir ve raporla
# ----------------------------------------------------------------------------
def main():
    p = argparse.ArgumentParser(description="Turkce ajan mini pipeline")
    p.add_argument("--model", help="LiteLLM model adi")
    p.add_argument("--variants", nargs="+", default=VARIANTS, choices=VARIANTS)
    p.add_argument("--trials", type=int, default=1, help="her soyleyis kac kez denensin")
    p.add_argument("--tek-ifade", action="store_true",
                   help="her bicimde yalnizca ilk soyleyisi kullan (eski denemelerle karsilastirma icin)")
    p.add_argument("--out", default="results.jsonl", help="tum konusmalarin kaydedilecegi dosya")
    p.add_argument("--bekle", type=float, default=0.0,
                   help="her model istegi oncesi beklenecek saniye (or. dakikada 5 istek icin 13)")
    p.add_argument("--devam", action="store_true",
                   help="--out dosyasinda hatasiz tamamlanmis denemeleri atla, yalnizca eksikleri calistir")
    p.add_argument("--mudahale", default="yok", choices=["yok", "normallestirme", "istem", "ikisi"],
                   help="AS3 mudahalesi: Turkce mesajlara normallestirme notu ve/veya sistem istemine Turkce kurallar")
    p.add_argument("--oracle", action="store_true",
                   help="LLM cagirmadan gorevlerin cozulebilir oldugunu dogrula")
    a = p.parse_args()

    if a.oracle:
        for t in TASKS:
            assert expected_db(t) != fresh_db(), f"{t['id']}: oracle veritabanini degistirmiyor"
            n_ph = {v: len(phrasings(t, v)) for v in VARIANTS}
            assert all(n_ph.values()), f"{t['id']}: bos bicim var"
            print(f"  ok  {t['id']}  (soyleyis sayisi: {n_ph})")
        print(f"{len(TASKS)} gorevin hepsi cozulebilir.")
        return
    if not a.model:
        p.error("--model gerekli (ya da --oracle kullan)")

    def texts(task, v):
        ph = phrasings(task, v)
        return ph[:1] if a.tek_ifade else ph

    passed = defaultdict(int)          # (gorev, varyant) -> gecen deneme sayisi
    total = defaultdict(int)           # (gorev, varyant) -> toplam deneme sayisi
    tokens = defaultdict(int)          # varyant -> toplam token
    kept = {}                          # --devam: (gorev, varyant, soyleyis, deneme) -> eski satir
    if a.devam and os.path.exists(a.out):
        for line in open(a.out, encoding="utf-8"):
            try:
                r = json.loads(line)
            except json.JSONDecodeError:
                continue
            if not r.get("error"):
                kept[(r["task"], r["variant"], r.get("phrasing", 0), r["trial"])] = r
        print(f"--devam: {len(kept)} tamamlanmis deneme korunuyor, eksikler calistiriliyor.")
    with open(a.out, "w", encoding="utf-8") as f:
        for task in TASKS:
            target = expected_db(task)
            for v in a.variants:
                for ph, text in enumerate(texts(task, v)):
                    for trial in range(a.trials):
                        label = f"{task['id']:<18} {v:<8} ifade {ph + 1} deneme {trial + 1}"
                        total[(task["id"], v)] += 1
                        old = kept.get((task["id"], v, ph, trial))
                        if old is not None:
                            passed[(task["id"], v)] += old["passed"]
                            tokens[v] += old["tokens"]["input"] + old["tokens"]["output"]
                            f.write(json.dumps(old, ensure_ascii=False) + "\n")
                            f.flush()
                            print(f"  {'GECTI' if old['passed'] else 'KALDI'}  {label}  (onceki)")
                            continue
                        db = fresh_db()
                        try:
                            agent_text = text
                            if a.mudahale in ("normallestirme", "ikisi") and v != "en":
                                agent_text = normallestir(text, date.fromisoformat(TODAY))
                            prompt = SYSTEM_PROMPT + (ISTEM_KURALLARI if a.mudahale in ("istem", "ikisi") else "")
                            messages, tok = run_agent(a.model, agent_text, db, bekle=a.bekle, system_prompt=prompt)
                            ok, err = (db == target), None
                        except Exception as e:  # API hatasi vb. -> kaldi say, devam et
                            messages, tok, ok, err = [], {"input": 0, "output": 0}, False, repr(e)
                        passed[(task["id"], v)] += ok
                        tokens[v] += tok["input"] + tok["output"]
                        f.write(json.dumps({"task": task["id"], "tags": task["tags"], "variant": v,
                                            "phrasing": ph, "text": text,
                                            "trial": trial, "passed": ok, "error": err,
                                            "model": a.model, "mudahale": a.mudahale,
                                            "tokens": tok, "messages": messages},
                                           ensure_ascii=False) + "\n")
                        f.flush()  # yarida kesilirse tamamlanan denemeler kaybolmasin
                        print(f"  {'GECTI' if ok else 'KALDI'}  {label}" + (f"  [{err}]" if err else ""))

    print(f"\nModel: {a.model}   (gecen deneme / toplam deneme)")
    print(f"{'gorev':<20}" + "".join(f"{v:>10}" for v in a.variants))
    for task in TASKS:
        print(f"{task['id']:<20}" + "".join(
            f"{str(passed[(task['id'], v)]) + '/' + str(total[(task['id'], v)]):>10}" for v in a.variants))
    print(f"{'BASARI ORANI':<20}" + "".join(
        f"{100 * sum(passed[(t['id'], v)] for t in TASKS) / max(1, sum(total[(t['id'], v)] for t in TASKS)):>9.0f}%"
        for v in a.variants))
    print(f"{'toplam token':<20}" + "".join(f"{tokens[v]:>10}" for v in a.variants))
    print(f"\nKonusmalarin tamami: {a.out}")
    print(f"Hata turleri ve dil tutarliligi icin:  python analiz.py {a.out}")


if __name__ == "__main__":
    main()
