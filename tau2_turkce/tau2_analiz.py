#!/usr/bin/env python3
"""tau2-bench sonuclarini proje olcutlerine gore analiz eder.

Kullanim (tau2-bench klasorunde):
    uv run python turkce/tau2_analiz.py data/simulations/pilot_qwen3_4b_en data/simulations/pilot_qwen3_4b_tr ...

Her calistirma icin: basari orani (pass^1), gorev bazinda sonuc, hata turu,
konusma uzunlugu, token kullanimi ve dil tutarliligi. Birden fazla calistirma
verilirse ayni gorevler uzerinden yan yana karsilastirma da yazar.
Ayrintilar <calistirma>_analiz.csv dosyasina kaydedilir.

Hata turu, beklenen yazma islemleri (degisim, iade, adres, iptal...) ile ajanin
gercekten yaptigi arac cagrilari karsilastirilarak belirlenir:
  islem_yapilmadi      beklenen yazma islemi hic yapilmadi
  yanlis_arguman:<alan> dogru islem, yanlis deger (or. item_ids, address1, payment_method_id)
  yanlis_islem         beklenmeyen bir yazma islemi yapildi
  gereksiz_aktarim     gerekmedigi halde musteri temsilcisine aktarildi
  eksik_islem          beklenen islemlerin bir kismi yapildi
  konusma_hatasi       islemler dogru gorunuyor ama konusma hata ya da adim siniri ile bitti
"""
import csv
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

from tau2.data_model.simulation import Results

READ_PREFIXES = ("get_", "find_", "list_", "calculate", "think")
TR_WORDS = {"ve", "bir", "için", "icin", "sipariş", "siparis", "siparişiniz", "ürün", "urun", "iade",
            "değişim", "degisim", "adres", "teşekkür", "tesekkur", "evet", "hayır", "hayir", "lütfen",
            "lutfen", "merhaba", "tamam", "istiyorum", "numaralı", "nolu", "olarak", "ödeme", "odeme",
            "kartı", "karti", "bu", "mı", "mi", "misiniz", "musunuz", "değil", "degil", "yardımcı"}
EN_WORDS = {"the", "and", "your", "you", "order", "please", "thank", "thanks", "would", "like", "is",
            "for", "to", "of", "can", "i", "have", "has", "been", "my", "item", "exchange", "return"}


def lang_of(text):
    words = re.findall(r"[^\W\d_]+", (text or "").lower())
    tr = sum(1 for w in words if w in TR_WORDS or re.search(r"[çğışöü]", w))
    en = sum(1 for w in words if w in EN_WORDS)
    if tr == en == 0:
        return None
    return "tr" if tr > en else "en"


def is_write(name):
    return not name.startswith(READ_PREFIXES)


def tool_calls(sim):
    calls = []
    for m in sim.messages:
        for tc in (getattr(m, "tool_calls", None) or []):
            calls.append((tc.name, tc.arguments or {}))
    return calls


def classify(sim, task):
    ri = sim.reward_info
    if ri is not None and ri.reward == 1.0:
        return None
    term = str(getattr(sim.termination_reason, "value", sim.termination_reason))
    expected = [a for a in task.evaluation_criteria.actions if is_write(a.name)]
    done = [(n, a) for n, a in tool_calls(sim) if is_write(n)]
    exp_names = Counter(a.name for a in expected)
    done_names = Counter(n for n, _ in done)
    if done_names.get("transfer_to_human_agents") and not exp_names.get("transfer_to_human_agents"):
        return "gereksiz_aktarim"
    if expected and not done:
        return "islem_yapilmadi"
    for n in done_names:
        if n not in exp_names:
            return "yanlis_islem"
    # ayni isimli islem yapildi ama argumanlar farkli mi?
    for a in expected:
        same = [args for n, args in done if n == a.name]
        if not same:
            continue
        if any(args == a.arguments for args in same):
            continue
        best = min(same, key=lambda args: sum(args.get(k) != v for k, v in a.arguments.items()))
        diff = sorted(k for k, v in a.arguments.items() if best.get(k) != v)
        if diff:
            return "yanlis_arguman:" + ",".join(diff)
    if sum(done_names.values()) < sum(exp_names.values()):
        return "eksik_islem"
    # islemler dogru gorunuyor ama sonuc tutmadi: konusma hata/adim siniriyla bittiyse onu yaz
    if term not in ("user_stop", "agent_stop"):
        return "konusma_hatasi"
    return "diger"


def usage_tokens(sim):
    tot = 0
    for m in sim.messages:
        u = getattr(m, "usage", None)
        if isinstance(u, dict):
            tot += (u.get("prompt_tokens") or 0) + (u.get("completion_tokens") or 0)
    return tot


def analyse(path):
    path = Path(path)
    # tau2 kayitlari ya klasor (results.json + simulations/) ya da tek bir results.json
    # dosyasidir; klasorde simulations/ yoksa konusmalar results.json'in icindedir.
    if path.is_dir() and not (path / "simulations").is_dir() and (path / "results.json").is_file():
        res = Results.load(path / "results.json")
    else:
        res = Results.load(path)
    tasks = {t.id: t for t in res.tasks}
    info = res.info
    lang = getattr(info, "language", None) or "en"
    model = getattr(getattr(info, "agent_info", None), "llm", None) or "?"
    user_model = getattr(getattr(info, "user_info", None), "llm", None) or "?"
    rows, kinds = [], Counter()
    lang_user, lang_agent = Counter(), Counter()
    for sim in res.simulations:
        task = tasks[sim.task_id]
        kind = classify(sim, task)
        if kind:
            kinds[kind.split(":")[0] + (":" + kind.split(":")[1] if kind.startswith("yanlis_arguman") else "")] += 1
        for m in sim.messages:
            if m.role in ("user", "assistant") and getattr(m, "content", None):
                l = lang_of(m.content)
                if l:
                    (lang_user if m.role == "user" else lang_agent)[l] += 1
        rows.append({"run": path.name, "language": lang, "agent_model": model, "user_model": user_model,
                     "task_id": sim.task_id, "trial": sim.trial,
                     "reward": sim.reward_info.reward if sim.reward_info else None,
                     "error_type": kind or "",
                     "termination": str(getattr(sim.termination_reason, "value", sim.termination_reason)),
                     "turns": sum(1 for m in sim.messages if m.role in ("user", "assistant")),
                     "tokens": usage_tokens(sim)})
    n = len(rows)
    ok = sum(1 for r in rows if r["reward"] == 1.0)
    print(f"\n=== {path.name}  (dil: {lang}, ajan: {model}, musteri: {user_model}) ===")
    print(f"basari (pass^1): {ok}/{n} = {100 * ok / max(1, n):.0f}%")
    print(f"ort. mesaj sayisi: {sum(r['turns'] for r in rows) / max(1, n):.1f}   "
          f"ort. token: {sum(r['tokens'] for r in rows) / max(1, n):.0f}")
    print("bitis nedenleri:", dict(Counter(r["termination"] for r in rows)))
    print("hata turleri:", dict(kinds.most_common()) or "(yok)")
    tot_u, tot_a = sum(lang_user.values()), sum(lang_agent.values())
    if tot_u:
        print(f"musteri mesajlari Turkce: {lang_user['tr']}/{tot_u}   "
              f"ajan mesajlari Turkce: {lang_agent['tr']}/{tot_a}")
    if not rows:
        print("(bu calistirmada tamamlanmis konusma yok)")
        return path.name, {}
    out = path.parent / f"{path.name}_analiz.csv"
    with open(out, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    print(f"ayrinti: {out}")
    return path.name, {(r["task_id"], r["trial"]): r["reward"] for r in rows}


def main():
    runs = [analyse(p) for p in sys.argv[1:]]
    if len(runs) > 1:
        common = set.intersection(*(set(k for k, _ in r.keys()) for _, r in runs if r)) if any(r for _, r in runs) else set()
        print(f"\n=== Ayni {len(common)} gorev uzerinde karsilastirma ===")
        for name, r in runs:
            vals = [v for (t, _), v in r.items() if t in common]
            print(f"  {name:<40} {100 * sum(v == 1.0 for v in vals) / max(1, len(vals)):5.0f}%")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(__doc__)
    else:
        main()
