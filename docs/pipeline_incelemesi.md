# Literatürdeki ajan benchmarkları pipeline'ı nasıl kuruyor?

*23 Aralık 2026. Kod düzeyinde incelenenler: τ²-bench 2.0.0 (yerel kopya), τ-bench-LILT, SEATauBench, BabelArena. J-τ'nun kodu yayımlanmadığı için makalesinden izlendi. Yöntem kararları (puanlama, istatistik) [`benchmark_analizi.md`](benchmark_analizi.md) dosyasındadır; bu belge pipeline mimarisine odaklanır.*

**Sonuç:** Değerli ajan benchmarklarının hepsi aynı sekiz parçalı pipeline'ı kurar. Çok dilli olanların hiçbiri bu pipeline'ı sıfırdan yazmaz: τ²/τ³-bench'i değiştirmeden ya da çatallayarak üstüne ince bir katman ekler. Bu katman dört işi yapar:
- kademeleri/senaryoları bir yapılandırma dosyasında tanımlar,
- yerelleştirilmiş varlıkları çevrimdışı ve sürümlü bir hatla üretir,
- çalışma anında doğru varlıkları yükler,
- dil ölçütlerini ve çözümlemeyi ekler.

Bizim büyük pipeline da böyle kurulmalıdır. Temel, τ²-bench 2.0'ın sabit bir commit'idir; üstüne `turkce_ajan` katmanı gelir: K1–K5 kademeleri, Türkçe varlık hattı, denetimler, çözümleme ve UHeM koşucusu. Mini pipeline'ın 6 görevi, tek mesajlık kullanıcısı ve sıralı koşucusu bu ölçeğe büyütülemez. Mini pipeline yalnızca yöntemin ilk sınaması olarak kalır.

## 1. Ortak iskelet

| # | Bileşen | Ne yapar | τ²-bench'teki karşılığı | Mini pipeline'da |
|---|---|---|---|---|
| 1 | Görev ve veri | Görev = gizli kullanıcı senaryosu + başarı ölçütleri (altın eylemler, iletilecek bilgi, doğal dil iddiaları). Alan = veritabanı anlık görüntüsü + politika belgesi | `data/tau2/domains/<alan>/tasks.json`, `db.json`, `policy.md`; `Task` şeması | 6 görev, sabit kargo veritabanı |
| 2 | Ortam ve araçlar | Durumlu veritabanı üzerinde çalışan araç işlevleri; JSON şeması işlevin docstring'inden üretilir | `domains/<alan>/tools.py`, `Environment`, `Tool` | 8 katı araç |
| 3 | Kullanıcı simülatörü | LLM, gizli talimatla müşteriyi oynar; kişilik, dil yönergesi, `###STOP###` | `user/`, dil paketlerindeki personalar | yok (tek mesaj) |
| 4 | Ajan | LLM + politika sistem istemi + araç şemaları | `agent/llm_agent.py` | var |
| 5 | Orkestratör | Tur döngüsü, adım sınırı, hata sınırı, sonlanma | `orchestrator/orchestrator.py` | basit döngü |
| 6 | Puanlayıcı | Altın eylemleri temiz veritabanında yeniden oynatıp son durumu karşılaştırır; ayrıca iletilecek bilgi ve LLM hakem | `evaluator/` | durum karşılaştırması |
| 7 | Koşucu ve kayıt | Eşzamanlılık, k deneme, sabit seed, kaldığı yerden devam, `results.json`, görüntüleyici | `runner/batch.py`, `checkpoint.py` | sıralı, CSV |
| 8 | Çözümleme | pass^k, hata sınıflaması, güven aralığı, şekiller | `metrics/` + `tau2_turkce/istatistik.py` | `analiz.py` |

Puanlayıcının bir özelliği pipeline tasarımını belirler. Ortam, puanlama sırasında da aynı alan kurucusundan yeniden kurulur. Bu yüzden bir kademenin varlıkları (veritabanı, politika, araçlar) koşuda ve puanlamada aynı yerden yüklenmelidir.

## 2. Çok dilli benchmarkların iskelete eklediği katman

| | τ-i18n (τ²-bench 2.0) | τ-bench-LILT | SEATauBench | BabelArena | J-τ |
|---|---|---|---|---|---|
| Temel | τ²-bench'in kendisi | τ³-bench v1.0.1 çatalı | τ²-bench `d11a970` çatalı + `src/seatau/` | 4 benchmark ailesi, her biri kendi sanal ortamında; tek `bench` CLI | τ-bench |
| Kademe/senaryo | Dil paketi (`--language`) | `--language`, `--data-lang` | `scenarios.yaml`: english, l2_tools, l2_interaction, l2_domain | dil başına tek koşul | tek, tam yerel |
| Varlık hattı | LanguageFactory: envanter → LLM ile toplu eşleme (ad, adres, para) → doğrulama → tek bütün inceleme → bölgesel paket | Anadil konuşanlarca hazırlanmış veri | Çevrimdışı çeviri: bileşen keşfi → segment çıkarma → korunan terimleri maskeleme → önce enum/literal geçişi, sonra düzyazı → biçimi koruyan yazıcılar → SHA-256 manifest | BabelFlow: çalışma anı veri akışını izleyip çevrilebilir metni bulur; görev, araç, veritabanı, simülatör ve hakem arasında tutarlı çevirir | Sözlükle çeviri; ad, adres, kimlik, para birimi ve saat dilimi değişir, araç koduna da işlenir |
| Çalışma anı | Paket ve görev digest'leri koşudan önce sabitlenir; değişen içerikle devam reddedilir | Yerel para, telefon ve saat araç davranışı; yerele duyarlı ödül | Yerel şemalar; ajanın yerel argümanları kanonik değere geri çevrilir; araç çıktıları yerelleştirilir | Dil son ekli dosyalar (`tasks_Turkish.json`), ortam değişkeniyle seçilir | — |
| Kalite güvencesi | Doğrulayıcılar + insan incelemesi; seçici onarım | Anadil gözden geçirme; 19 bozuk İngilizce görev düzeltildi | Excel tabanlı anotasyon akışı | Çok katmanlı doğrulama + insan onayı; dil başına 200 örnekle kalite puanı | 3 kişi; görev onarımı ve 3 koşuyla doğrulama |
| Dil ölçümü | — | GlotLID | fastText LID | LLM hakem (dil tutarlılığı) | dil değiştirme hatası |
| Simülatör | GPT-5.x | Gemini 3.5 Flash, insan değerlendirmesiyle seçildi | yapılandırılabilir | Gemini 3.5 Flash | hata oranıyla seçildi (GLM-5.2) |
| Çözümleme | `metrics/` | pass^1, pass^4 | simülasyonlar → `experiments.csv` → analizler → şekiller | `bench report`, `bench lang-check` | — |
| Türkçe | yok | yalnızca bankacılık açık | yok | τ³ dört alan, açık | yok |

## 3. Ortak desenler

1. **Koşucu yeniden yazılmaz.** Koşucu, puanlayıcı ve kayıt biçimi τ²-bench'ten gelir. Böylece sonuçlar yayımlanmış sonuçlarla karşılaştırılabilir ve görüntüleyici gibi araçlar bedavaya gelir.
2. **Yerelleştirme çevrimdışı ve sürümlü bir derleme adımıdır.** Çıktısı dosyalar ve bir manifesttir (kaynak digest'leri, model, tarih). Koşu bu digest'leri kaydeder.
3. **Korunacak değerler açıkça işaretlenir:** kimlikler, durum değerleri, araç adları. Kanonik değer ile yerel değer arasındaki fark ya bir eşleme tablosuyla (τ-i18n) ya da çalışma anı normalleştirmeyle (SEATauBench) çözülür.
4. **Kademeler kodda değil, yapılandırmada tanımlanır** (`scenarios.yaml`). Her kademe, hangi bileşenin hangi dilde olduğunu söyler.
5. **Kalite güvencesi iki katmanlıdır:** önce otomatik doğrulayıcılar (yapı, korunan değerler, altın eylemlerin yeniden oynatılması), sonra insan gözden geçirmesi.
6. **Dil tutarlılığı başarıdan ayrı bir ölçüttür.**
7. **Sonuçlar tek bir hattan geçer:** `results.json` → özet tablo → çözümleme → şekil.

## 4. Türkçe için hazır varlıklar

| Kaynak | İçerik | Lisans | Durum |
|---|---|---|---|
| Bu projenin `tr`, `tr-x-zor` dil paketleri | Türkçe müşteri personaları, terim sözlüğü (K2 ve güçlük) | MIT | hazır, pilotta kullanıldı |
| [BabelArena](https://huggingface.co/datasets/Qwen/BabelArena) τ³ perakende, Türkçe | 57 görev; ürün ve seçenek değerleri Türkçe veritabanı; Türkçe politika ve araç açıklamaları | Apache-2.0, açık | **kullanılabilir, düzeltme gerekir** (aşağıda) |
| [τ-bench-LILT](https://huggingface.co/datasets/lilt-ai/tau-bench-lilt) | Türkçe bankacılık (97 görev); perakende kapalı | MIT, erişim kapılı | bkz. [`tau_bench_lilt_denetimi.md`](tau_bench_lilt_denetimi.md) |
| τ-bench-LILT İngilizce düzeltmeleri | 16 perakende görevinin talimat düzeltmesi | MIT | 66 ve 74 bizim kümede |

**BabelArena Türkçe perakende ön denetimi.** Veriler Hugging Face revizyonu `e8f095b` üzerinden incelendi.
- **Görev kümesi:** 57 görev, 114 görevden seed 42 ile çekilmiş. τ²'nin sabit 50 göreviyle 24, 32 görevlik veritabanı kümemizle 19, pilotla 11 görev ortak.
- **Ad çevirileri:** 500 kullanıcıdan 60'ının adı yanlışlıkla çevrilmiş ("Brown" → "Kahverengi", "Lei" → "Çelenk", "Omar" → "Ömer"). 57 görevin hiçbiri bu kullanıcıları kullanmadığı için görevler bozulmamış. Yine de düzeltilmeleri gerekir, çünkü ajan arama sonuçlarında bu adları görebilir.
- **Seçenek değerleri:** Bazı değerler hatalı ("AA batteries" → "AA pill", "14 inches" → "14 İnçler").
- **Değerlendirme ölçütleri:** 21 görevde ölçütler çevrilmiş: 19 doğal dil iddiası, 4 iletilecek bilgi değeri, 2 eylem. Çeviri tutarsız: aynı görevde "white" → "beyaz" olmuş, "tactile" çevrilmemiş.
- **Varlık yerelleştirmesi yok:** Kişi adları, adresler ve dolar korunmuş. Yani bu veri "bölgesel" değil, "çevrilmiş alan" koşuludur. Bizim K4 tanımına (araçlar, veritabanı ve kurallar Türkçe) uyar.

## 5. Bizim büyük pipeline

```
                    kademeler.yaml (K1–K5: hangi bileşen hangi dilde)
                               │
  varlık hattı (çevrimdışı)    ▼              koşu (UHeM / yerel)                çözümleme
  BabelArena (sabit revizyon) ─► düzeltmeler ─► doğrulama ─► veri/k4 + manifest
                                                     │
  τ²-bench 2.0 (ac0d50e, değişmeden) ◄─ turkce_ajan: alan kaydı (retail_k3, retail_k4)
        │                                + dil paketleri (tr, tr-x-zor, tr-k4, tr-k5)
        ▼
  tau2 run (eşzamanlı, k deneme, seed, devam) ─► results.json ─► ozet.csv ─► istatistik ─► şekiller
        ▲
  denetimler: sunucu ön sınaması · boş ajan · altın eylem yeniden oynatma · persona · dil tutarlılığı
```

**Kademeler:**

| Kademe | Müşteri dili | Araç açıklamaları | Veritabanı ve politika | Görev talimatı | τ² karşılığı |
|---|---|---|---|---|---|
| K1 | İngilizce | İngilizce | İngilizce | İngilizce | `retail` + `en` |
| K2 | Türkçe | İngilizce | İngilizce | İngilizce (simülatör Türkçe konuşur) | `retail` + `tr` |
| K3 | İngilizce | **Türkçe** | İngilizce | İngilizce | `retail_k3` + `en` |
| K4 | Türkçe | Türkçe | **Türkçe** | **Türkçe** | `retail_k4` + `tr-k4` |
| K5 | Türkçe, gündelik ve karaktersiz | Türkçe | Türkçe | Türkçe | `retail_k4` + `tr-k5` |

**Kararlar:**
1. **Temel:** τ²-bench 2.0'a dokunulmaz. Katmanımız τ²'nin kendi uzantı noktalarını kullanır: alan kaydı (`registry.register_domain`) ve dil paketleri. Bu, SEATauBench ve BabelArena gibi çatal tutmaktan daha az bakım ister.
2. **Görev kümesi:** Ana küme BabelArena'nın 57 perakende görevidir, çünkü K4 için Türkçe görevi olan tek açık küme budur. BabelArena'nın Türkçe sonuçlarıyla dış karşılaştırma da sağlar. Hakem gerektirmeyen alt küme ayrıca raporlanır.
3. **Varlık hattı:** indir (sabit revizyon, SHA-256) → düzelt (`duzeltmeler.json`; her düzeltmenin gerekçesi var) → doğrula → manifest. Doğrulamada altın eylemler Türkçe veritabanında yeniden oynatılır; hata veren ya da durumu değiştirmeyen görev işaretlenir. Korunan kimlikler ve çevrilmemiş kalıntılar da taranır.
4. **Denetimler** her koşunun parçasıdır, ayrı bir iş değildir.
5. **Tek giriş noktası:** `python -m turkce_ajan ...`. UHeM betikleri yalnızca bunu çağırır.

## Kaynaklar

- τ²-bench 2.0.0: https://github.com/sierra-research/tau2-bench (yerel kopya, commit `ac0d50e`), özellikle `docs/language-packs.md`, `docs/database-localization.md`.
- τ-bench-LILT: https://github.com/lilt/tau-bench-lilt, https://huggingface.co/datasets/lilt-ai/tau-bench-lilt
- SEATauBench: https://github.com/SEACrowd/SEATauBench (commit `312f3e6`), `src/seatau/translation/README.md`, `data/seatau/scenarios.yaml`; makale: https://arxiv.org/abs/2606.28715
- BabelArena: https://github.com/QwenLM/BabelArena (commit `36960fb`), veri: https://huggingface.co/datasets/Qwen/BabelArena (revizyon `e8f095b`); makale: https://arxiv.org/abs/2609.23490
- J-τ: https://arxiv.org/abs/2610.19638 (kod bulunamadı)
