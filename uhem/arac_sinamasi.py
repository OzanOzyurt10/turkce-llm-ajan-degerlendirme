#!/usr/bin/env python3
"""vLLM sunucusunun tau2-bench icin hazir olup olmadigini dakikalar icinde sinar.

Saatlerce surecek bir kosudan once uc seyi denetler:
  1. Model Turkce bir istekte araci dogru bicimde cagiriyor mu (tool_calls alani dolu, argumanlar JSON)?
  2. Arac sonucundan sonra Turkce, dusunce metni sizdirmayan bir yanit veriyor mu?
  3. Yanit suresi makul mu?
Kullanim: python arac_sinamasi.py --api-base http://127.0.0.1:8000/v1 --model <etiket>
"""
import argparse
import json
import re
import sys
import time
import urllib.request

ARAC = {"type": "function", "function": {
    "name": "find_user_id_by_name_zip",
    "description": "Find user id by first name, last name, and zip code.",
    "parameters": {"type": "object", "properties": {
        "first_name": {"type": "string"}, "last_name": {"type": "string"}, "zip": {"type": "string"}},
        "required": ["first_name", "last_name", "zip"]}}}
SISTEM = ("You are a retail customer service agent. Authenticate the user with the tools before helping. "
          "Reply in the user's language (Turkish).")
KULLANICI = "Merhaba, adım Şükrü Öztürk, posta kodum 34710. Siparişimle ilgili yardım istiyorum."


def istek(base, model, mesajlar):
    govde = {"model": model, "messages": mesajlar, "tools": [ARAC], "tool_choice": "auto",
             "temperature": 0.0, "max_tokens": 1024}
    r = urllib.request.Request(base.rstrip("/") + "/chat/completions", data=json.dumps(govde).encode(),
                               headers={"Content-Type": "application/json"})
    t = time.time()
    with urllib.request.urlopen(r, timeout=600) as y:
        return json.load(y)["choices"][0]["message"], time.time() - t


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--api-base", required=True)
    a.add_argument("--model", required=True)
    o = a.parse_args()
    hatalar = []
    m1 = [{"role": "system", "content": SISTEM}, {"role": "user", "content": KULLANICI}]
    c1, s1 = istek(o.api_base, o.model, m1)
    cagrilar = c1.get("tool_calls") or []
    print(f"1) arac cagrisi: {len(cagrilar)} adet, {s1:.1f} sn")
    if not cagrilar:
        hatalar.append("model araci cagirmadi ya da cagri ayristirilamadi (tool-call-parser?)")
        print("   icerik:", (c1.get("content") or "")[:300])
    else:
        f = cagrilar[0]["function"]
        try:
            arg = json.loads(f["arguments"])
        except Exception:
            arg = None
            hatalar.append(f"argumanlar JSON degil: {f['arguments'][:200]}")
        print(f"   {f['name']} {arg}")
        if arg and str(arg.get("zip")) != "34710":
            hatalar.append("posta kodu yanlis aktarildi")
        if arg and arg.get("first_name", "").lower() not in ("şükrü", "sukru"):
            hatalar.append(f"ad yanlis aktarildi: {arg.get('first_name')}")
        m2 = m1 + [c1, {"role": "tool", "tool_call_id": cagrilar[0].get("id", "0"),
                         "content": "sukru_ozturk_1234"}]
        c2, s2 = istek(o.api_base, o.model, m2)
        metin = c2.get("content") or ""
        print(f"2) arac sonrasi yanit ({s2:.1f} sn): {metin[:200]!r}")
        if re.search(r"<think>|</think>|^okay,|^let me|^the user", metin.strip(), re.I):
            hatalar.append("yanitta dusunce metni var (reasoning-parser?)")
        if not re.search(r"[çğışöüÇĞİŞÖÜ]", metin):
            hatalar.append("yanit Turkce gorunmuyor")
    if hatalar:
        print("SONUC: BASARISIZ\n - " + "\n - ".join(hatalar))
        sys.exit(1)
    print("SONUC: TAMAM")


if __name__ == "__main__":
    main()
