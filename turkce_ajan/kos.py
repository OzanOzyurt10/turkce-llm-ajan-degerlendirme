"""Kademe koşusu: kademe alanlarını tau2 kaydına ekler, sonra tau2'nin kendi `run` komutunu çağırır.

    python -m turkce_ajan kos --alan retail airline telecom --kademe K1 K4 \\
        --on-ek deney1__qwen35-27b --yargic-llm ... -- \\
        --agent-llm openai/qwen --agent-llm-args '{...}' --user-llm ... --num-trials 3

'--' sonrasındaki her şey tau2 run'a aynen gider. Başlatıcı yalnızca --domain, --language,
--task-ids (verilmediyse), --seed (verilmediyse 300) ve --save-to ekler. Her (alan, kademe) için
sonuç klasörünün yanına bir koşu manifesti yazar. Kayıt adı: <on-ek>__<alan>__<kademe>.
"""
import argparse
import datetime
import json
import os
import subprocess
import sys

from . import yapilandirma as y

YASAK = {"--domain", "--language", "--save-to", "--output", "--benchmark", "--workers"}


def _git_surumu(yol) -> str:
    try:
        return subprocess.run(["git", "-C", str(yol), "rev-parse", "HEAD"], capture_output=True,
                              text=True, check=True).stdout.strip()
    except Exception:
        return "bilinmiyor"


def _manifest(alan: str, kademe: str, tanim: dict, tau2_argv: list[str]) -> dict:
    import tau2
    import tau2.utils

    paket = tau2.utils.DATA_DIR / "tau2" / "multilingual" / tanim["dil"]
    m = {
        "alan": alan,
        "kademe": kademe,
        "tau2_alani": y.alan_adi(alan, tanim["duzey"]),
        "dil": tanim["dil"],
        "aciklama": tanim["aciklama"],
        "baslangic": datetime.datetime.now().isoformat(timespec="seconds"),
        "tau2_surumu": getattr(tau2, "__version__", "bilinmiyor"),
        "tau2_commit_kilit": y.kilit()["tau2"]["commit"],
        "depo_commit": _git_surumu(y.DEPO),
        "kademeler_sha256": y.sha256(y.PAKET / "kademeler.yaml"),
        "gorev_kumesi_sha256": y.sha256(y.PAKET / y.kademeler()["alanlar"][alan]["gorev_kumesi"]),
        "paket_sha256": y.sha256(paket / "pack.yaml"),
        "tau2_argv": [a for a in tau2_argv if "api_key" not in a.lower()],
    }
    if tanim["duzey"] != "k1":
        dizin = y.turkce_dizin(alan, tanim["duzey"]) if tanim["duzey"] in y.TURKCE_DUZEYLER else y.k4(alan)
        m["varlik_manifesti"] = y.json_oku(dizin / "manifest.json")
    return m


def _yargici_ayarla(model: str | None, argumanlar: dict) -> dict:
    """tau2 yargıç modelini komut satırından almaz; sabiti değerlendirici modülünde değiştiririz."""
    from tau2.evaluator import evaluator_nl_assertions as nl

    if model:
        nl.DEFAULT_LLM_NL_ASSERTIONS = model
        nl.DEFAULT_LLM_NL_ASSERTIONS_ARGS = argumanlar
    gizli = {k: v for k, v in nl.DEFAULT_LLM_NL_ASSERTIONS_ARGS.items() if "key" not in k.lower()}
    return {"model": nl.DEFAULT_LLM_NL_ASSERTIONS, "argumanlar": gizli}


def _secenek_var(argv: list[str], *adlar: str) -> bool:
    return any(a == ad or a.startswith(ad + "=") for a in argv for ad in adlar)


def calistir(argv: list[str]) -> int:
    if os.name == "nt" and not sys.flags.utf8_mode:
        # tau2 dosyaları kodlama belirtmeden açıyor; Windows'ta Türkçe veriler için UTF-8 kipi şart.
        ortam = dict(os.environ, PYTHONUTF8="1")
        return subprocess.run([sys.executable, "-m", "turkce_ajan", "kos", *argv], env=ortam).returncode

    if "--" in argv:
        i = argv.index("--")
        bizim, tau2_ek = argv[:i], argv[i + 1:]
    else:
        bizim, tau2_ek = argv, []
    p = argparse.ArgumentParser(prog="turkce_ajan kos")
    p.add_argument("--alan", nargs="+", default=list(y.ALANLAR), help="retail airline telecom (varsayılan: hepsi)")
    p.add_argument("--kademe", nargs="+", required=True, help="K1 K2 ... ya da 'hepsi'")
    p.add_argument("--on-ek", required=True, help="kayıt adı ön eki: <deney>__<model>")
    p.add_argument("--kuru", action="store_true", help="tau2 komutlarını yazdır, çalıştırma")
    p.add_argument("--yargic-llm", help="doğal dil iddialarını puanlayan model (tau2 varsayılanı: "
                   "gpt-5.4-mini); bütün kademelerde aynı tutulmalıdır.")
    p.add_argument("--yargic-llm-args", default="{}", help="yargıç için litellm argümanları (JSON)")
    a = p.parse_args(bizim)

    yasakli = [s for s in YASAK if _secenek_var(tau2_ek, s)]
    if yasakli:
        raise SystemExit(f"bu seçenekleri başlatıcı belirler: {', '.join(sorted(yasakli))}")
    if _secenek_var(tau2_ek, "--task-ids") and len(a.alan) > 1:
        raise SystemExit("--task-ids tek bir alanla kullanılabilir")

    tanimlar = y.kademeler()["kademeler"]
    secilen = list(tanimlar) if a.kademe == ["hepsi"] else a.kademe
    bilinmeyen = [k for k in secilen if k not in tanimlar] + [x for x in a.alan if x not in y.ALANLAR]
    if bilinmeyen:
        raise SystemExit(f"bilinmeyen kademe/alan: {bilinmeyen}; tanımlı: {list(tanimlar)}, {list(y.ALANLAR)}")
    for alan in a.alan:
        for k in secilen:
            d = tanimlar[k]["duzey"]
            if d == "k1" or not y.kademe_alanda_var_mi(k, alan):
                continue
            dizin = y.turkce_dizin(alan, d) if d in y.TURKCE_DUZEYLER else y.k4(alan)
            if not (dizin / "manifest.json").exists():
                raise SystemExit(f"{k} için önce: python -m turkce_ajan varlik hepsi  ({alan}/{d} varlıkları yok)")

    from . import alanlar
    alanlar.kaydet()
    yargic = _yargici_ayarla(a.yargic_llm, json.loads(a.yargic_llm_args))
    from tau2.cli import main as tau2_main
    import tau2.utils

    sonuc = 0
    for alan in a.alan:
        for kademe in secilen:
            tanim = tanimlar[kademe]
            if not y.kademe_alanda_var_mi(kademe, alan):
                print(f"=== {alan} {kademe}: bu alanda tanımlı değil (düzey {tanim['duzey']}), atlandı", flush=True)
                continue
            kayit = f"{a.on_ek}__{alan}__{kademe}"
            tau2_argv = ["run", "--domain", y.alan_adi(alan, tanim["duzey"]), "--language", tanim["dil"],
                         "--save-to", kayit]
            if not _secenek_var(tau2_ek, "--task-ids", "--num-tasks"):
                tau2_argv += ["--task-ids", *y.gorev_kimlikleri(alan)]
            if not _secenek_var(tau2_ek, "--seed"):
                tau2_argv += ["--seed", "300"]
            tau2_argv += tau2_ek
            gosterim = " ".join(x if len(x) < 50 else x[:47] + "..." for x in tau2_argv)
            if len(gosterim) > 400:
                gosterim = gosterim[:400] + " ..."
            print(f"=== {alan} {kademe}: {tanim['aciklama']}\n    tau2 {gosterim}", flush=True)
            if a.kuru:
                continue
            manifest = _manifest(alan, kademe, tanim, tau2_argv)
            manifest["yargic"] = yargic
            eski = sys.argv
            sys.argv = ["tau2", *tau2_argv]
            try:
                tau2_main()
                kod = 0
            except SystemExit as e:
                kod = e.code if isinstance(e.code, int) else (0 if e.code is None else 1)
            finally:
                sys.argv = eski
            manifest["bitis"] = datetime.datetime.now().isoformat(timespec="seconds")
            manifest["cikis_kodu"] = kod
            hedef = tau2.utils.DATA_DIR / "simulations" / kayit
            if hedef.is_dir():
                y.json_yaz(hedef / "turkce_ajan_manifest.json", manifest)
            else:
                y.json_yaz(tau2.utils.DATA_DIR / "simulations" / f"{kayit}.turkce_ajan_manifest.json", manifest)
            sonuc = sonuc or kod
    return sonuc
