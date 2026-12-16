#!/usr/bin/env python3
"""Sonuc dosyasindaki konusmalari okunur bicimde yazdirir.
Kullanim:  python incele.py sonuc_qwen3_4b.jsonl            (sadece kalanlar)
           python incele.py sonuc_qwen3_4b.jsonl --hepsi    (hepsi)"""
import json, re, sys

path = sys.argv[1]
hepsi = "--hepsi" in sys.argv
for line in open(path, encoding="utf-8"):
    r = json.loads(line)
    if r["passed"] and not hepsi:
        continue
    print("=" * 70)
    print(r["task"], r["variant"], "deneme", r["trial"] + 1, "GECTI" if r["passed"] else "KALDI", r["error"] or "")
    for m in r["messages"]:
        role, c = m.get("role"), m.get("content")
        if role == "user":
            print("  KULLANICI:", c)
        elif role == "assistant":
            for tc in m.get("tool_calls") or []:
                print("  ARAC CAGRISI:", tc["function"]["name"], tc["function"]["arguments"])
            if isinstance(c, str):
                c = re.sub(r"<think>.*?</think>", "", c, flags=re.S).strip()
                if c:
                    print("  AJAN:", c[:300].replace("\n", " "))
        elif role == "tool":
            print("  ARAC CEVABI:", str(c)[:250])
