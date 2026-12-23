# Ajan benchmarkları yöntem olarak ne yapıyor? Ana düzenek için çıkarımlar

*Hazırlanma tarihi: 23 Aralık 2026. Kaynaklar belgenin sonunda.*

Bu belge iki soruya yanıt verir. Birincisi, literatürdeki ajan benchmarkları "benchmark" olarak tam olarak ne yapıyor: görevi nasıl kuruyor, ortamı ve kullanıcıyı nasıl canlandırıyor, başarıyı nasıl puanlıyor, sonucu nasıl raporluyor, başka dillere nasıl taşıyor? İkincisi, bu yöntemlerden hangileri bu projenin ana düzeneğine (İTÜ UHeM'de çalışacak büyük deney) alınmalı?

**Kısa sonuç:**
1. Güvenilir bir çok dilli ajan benchmarkı dört katmanda karar verir:
   - görev ve ortam (durumlu bir veritabanı),
   - kullanıcı simülatörü,
   - puanlama (son durum karşılaştırması ve bunun açıkları),
   - raporlama (tekrarlı denemeler, pass^k, istatistik, verimlilik).
2. Son bir yılda τ-bench ailesi Japonca, Almanca, Korece, Farsça ve **Türkçe** için yerelleştirildi. Yani "ilk Türkçe τ-bench" iddiası artık geçerli değildir.
3. Bu projenin katkısı aşağıdaki boşluklara kaydırılmalıdır:
   - açık ağırlıklı modeller,
   - kontrollü yerelleştirme basamakları,
   - Türkçeye özgü güçlükler ve hata sınıflaması,
   - GPU gerektirmeyen müdahaleler,
   - istatistiksel titizlik.

---

## 1. Benchmarkların ortak iskeleti

Konuşmalı araç kullanımı benchmarklarının neredeyse hepsi aynı döngüyü kurar:

```
görev tanımı ──► kullanıcı simülatörü (LLM) ◄──► ajan (değerlendirilen model) ◄──► araçlar ──► veritabanı
                                                                                      │
                                    puanlama: son veritabanı durumu = beklenen durum? ◄┘
                                              (+ iletilmesi gereken bilgi, + LLM hakem)
```

Benchmarklar dört noktada birbirinden ayrılır:

| Karar | Seçenekler | Örnek |
|---|---|---|
| Ortam | durumsuz API çağrısı / durumlu veritabanı | BFCL durumsuz; τ-bench, ToolSandbox, AppWorld durumlu |
| Kullanıcı | sabit diyalog kaydı (off-policy) / canlı LLM kullanıcı (on-policy) | BFCL ve API-Bank kayıtlı; τ-bench ve ToolSandbox canlı |
| Puanlama | çağrı biçimi eşleşmesi (AST) / son durum / ara kilometre taşları / LLM hakem | BFCL AST; τ-bench son durum; ToolSandbox kilometre taşları ve mayınlar |
| Raporlama | tek deneme / k deneme ve pass^k / güven aralığı | τ-bench pass^k; çoğu çalışmada güven aralığı yok |

## 2. Benchmark benchmark ne yapıyor?

### 2.1 Temel İngilizce benchmarklar

**τ-bench (Yao ve ark., 2024)** müşteri hizmetleri ajanını perakende ve havayolu alanlarında ölçer.
- **Kurulum:**
  - Ajan bir politika belgesi ve araç listesi alır.
  - Kullanıcıyı, gizli bir görev talimatıyla bir LLM oynar.
- **Puanlama:** Konuşma bitince veritabanının son durumu beklenen durumla karşılaştırılır. İsteğe bağlı olarak ajanın belirli bilgileri iletip iletmediğine bakılır.
- **pass^k:** τ-bench'in asıl yeniliği bu ölçüttür. Aynı görev k kez denenir; pass^k, k denemenin **hepsinin** başarılı olma olasılığıdır. Ajanın tutarlılığını ölçer.
- **Yazarların kabul ettiği sınırlar:** Simülatör hataları, ve hesaplama ya da uzun bağlam gerektiren adımlarda kullanıcının yanılması.

**τ²-bench (Barres ve ark., 2025)** "ikili kontrol" ekler: telekom alanında kullanıcı da kendi cihazında araç kullanır.
- **Simülatör hataları:** Hatalı konuşma oranı perakendede 50 konuşmanın %40'ı, havayolunda 100 konuşmanın %47'si. Bunların bir kısmı zararsız, bir kısmı görevi engelleyen hatalar.
- **2.0 sürümündeki değişiklikler:**
  - 50 görevlik sabit alt kümeler,
  - İngilizce perakende ve telekomda 50 gözden geçirilmiş görev,
  - dil paketleri,
  - doğal dil denetimlerinde sabit LLM hakemler.
- **Karşılaştırılabilirlik:** Bu değişiklikler 1.x sonuçlarıyla doğrudan karşılaştırmayı bozar. Depodaki yayımlanmış 1.x perakende görevlerinin 7'sinde beklenen işlemler 2.0'da değişmiştir.

**τ-Knowledge / τ³ (Shi ve ark., 2026)** bankacılık alanında yapılandırılmamış bilgi arama ekler.
- Simülatör güvenilirliği elle ölçülmüştür: 194 konuşmanın 4'ünde görevi etkileyen kullanıcı hatası bulunmuştur.

**ToolSandbox (Lu ve ark., 2025)** durumlu araçlar, araçlar arası örtük bağımlılıklar ve canlı kullanıcı simülatörü sunar.
- **Puanlama:** "Kilometre taşları" (olması gereken ara olaylar) ve "mayınlar" (olmaması gereken olaylar) üzerinden yapılır. Böylece farklı ama doğru yollar da kabul edilir.
- **Simülatör hataları:** Yaklaşık %7 halüsinasyon ve %1 talimat dışına çıkma ölçülmüştür.

**BFCL** tek turlu, durumsuz fonksiyon çağırma ölçer.
- Çağrının biçimini soyut söz dizimi ağacı (AST) üzerinden beklenen çağrıyla eşleştirir.
- Hızlı ve kesindir, ama konuşma ve durum yoktur.

### 2.2 Benchmarkların doğruluğu üzerine çalışmalar

**ABC, Agentic Benchmark Checklist (Zhu ve ark., 2025)** iki geçerlilik türü tanımlar:
- **görev geçerliliği:** görev ancak hedeflenen yetenekle çözülebilmelidir;
- **sonuç geçerliliği:** puan gerçekten başarıyı göstermelidir.

On popüler benchmarkta göreli olarak %100'e varan aşırı ya da eksik tahmin bulmuşlardır. τ-bench için somut bulgu şudur: veritabanını değiştirmeyen ve iletilecek bilgi içermeyen görevlerde **hiçbir şey yapmayan ajan başarılı sayılır**.

> **Bu projedeki doğrulama:** Sahte sunucuyla "boş ajan" çalıştırıldı (`uhem/sahte_vllm.py`). Hiçbir araç çağırmayan bir ajan, veritabanıyla puanlanan 32 perakende görevinin 3'ünü (25, 50, 65) geçiyor. Pilotta "başarılı" sayılan görev 50 bunlardan biridir. Yani pilotta gerçek başarı İngilizcede 1 görev (80), Türkçede 0 görevdir.

**Lost in Simulation (2026)** simüle kullanıcıların insanlar yerine güvenilir bir vekil olup olmadığını τ-bench perakende görevlerinde gerçek kullanıcılarla sınar. Bulgular:
- Kullanıcı modelini değiştirmek ajan başarısını 9 puana kadar oynatır.
- Simülatör bazı kullanıcı gruplarını (ör. farklı lehçe konuşanlar) daha kötü temsil eder.

Bu nedenle **simülatör seçimi deneyin bir parametresidir ve raporlanmalıdır.**

**Miller (2024), "Adding Error Bars to Evals"** değerlendirmeyi bir deney olarak ele alır. Önerileri:
- ortalamanın standart hatası,
- ilişkili sorular için kümelenmiş standart hata,
- iki model ya da koşul karşılaştırılırken **soru düzeyinde eşleştirilmiş farklar**,
- önceden güç analizi.

Kümelenmiş standart hatalar, popüler değerlendirmelerde saf standart hatanın üç katından fazla çıkabilir.

### 2.3 Çok dilli ajan benchmarkları

**τ-Multilingual / τ-i18n (Sierra, 2026)**
- **Kapsam:** τ²-bench'in resmi çok dilli uzantısı. Yalnızca sesli değerlendirme yapar; dilleri İspanyolca, Portekizce, Hintçe, Korece ve Çince. Türkçe yok.
- **Yerelleştirme:** Varlıklar (ad, adres, ürün, para birimi) yerelleştirilir; politika ve düzyazı İngilizce kalır.
- **Sonuç:** Korece ve Çince İngilizcenin belirgin gerisindedir.

**τ-bench-LILT (Uhlig, Mokhtari, Arslan, Kim, Wuebker; 2026)** τ³-bench'in Almanca, Korece, **Türkçe** ve Farsça uzantısıdır. Bu projeyle en çok örtüşen çalışmadır.
- **Kapsam:** Havayolu (50), perakende (114), telekom (114) ve bankacılık (20 görevlik örneklem).
- **Yerelleştirilenler:** Müşteri veritabanı, görev talimatları, kişilikler, beklenen veritabanı durumları ve hakem ölçütleri. Kullanıcı simülatörü istemleri anadil konuşanlarla iyileştirilmiştir.
- **İngilizce kalanlar:** Ajan sistem istemi, politika ve araç tanımları.
- **Kurulum:** Kullanıcı simülatörü bütün dillerde Gemini 3.5 Flash'tır. Her görev 4 kez denenir; pass^1 ve pass^4 raporlanır.
- **Türkçe sonuçlar:**
  - Türkçedeki düşüşler Korece ve Farsçaya göre genelde küçüktür.
  - Bazı model-alan çiftlerinde Türkçe İngilizceyi geçer.
  - Perakende pass^4 değerleri modelden modele 32,5 ile 86,0 arasında değişir.
- **Boşluklar:**
  - Türkçe için insan değerlendirmesi ve Türkçeye özgü hata çözümlemesi yoktur.
  - Yanlış dilde yanıt, dil tespiti ve halüsinasyon ölçümü gelecek çalışmaya bırakılmıştır.
  - Her alan için yalnızca bir dilin eğitim bölümü yayımlanmıştır.

**J-τ (Yano ve ark., 2026)** τ-bench'in tamamen yerelleştirilmiş Japonca sürümüdür. Yöntem açısından en öğretici çalışmadır.
- **Yerelleştirme:**
  - Politika, araç tanımları, veritabanı ve talimatlar bir sözlükle çevrilmiştir.
  - Ad, adres, telefon ve kullanıcı kimlikleri Japonca karşılıklarla değiştirilmiştir.
  - Para birimi ve saat dilimi dönüştürülmüştür; bu değişiklikler veritabanına ve araç kodlarına da işlenmiştir.
- **İnceleme ve görev onarımı:**
  - Üç kişi elle gözden geçirme yapmıştır.
  - Geçersiz görevler onarılmış ve bir modelle üç kez çalıştırılarak denetlenmiştir.
- **Puanlama düzeltmesi:**
  - Boş ya da bozuk JSON çıktıları ajan hatası sayılır; yalnızca kullanıcı simülatörü hataları atılır.
  - Bu düzeltme küçük modellerin puanını büyük ölçüde düşürmüştür. Qwen3.5-4B havayolunda 93,3'ten 28,7'ye inmiştir.
- **Kullanıcı simülatörü:**
  - Adaylar ölçülen hata oranına göre seçilmiştir; açık ağırlıklı GLM-5.2-FP8 en az hatayı yapmıştır.
  - Simülatör istemini İngilizce vermek perakendede simülatör hatalarını yaklaşık yarıya indirmiştir.
- **Japoncaya özgü hatalar:**
  - soyadı-önce ad sırası,
  - katakana adların romaji kayıtlarla eşleşmemesi,
  - konuşma ortasında dil değiştirme,
  - İngilizce enum değerleri.

**BabelArena (2026)** 23 dili kapsar; Türkçe orta kaynaklı grupta yer alır. Dört ajan benchmarkını (τ³ dahil) uyarlar.
- **Uyarlama:** Her çalışma zamanı metin alanını "korunacak", "serbest çevrilecek" ve "ortak sözlükle çevrilecek" olarak sınıflar. Çeviriyi üç bağımsız doğrulayıcıdan ve insan onayından geçirir.
- **Ölçütler:** Her görev 3 kez denenir; pass^1 ve pass^3 hesaplanır. Ayrıca bir **dil tutarlılığı** ölçütü vardır: konuşmada başka dilde tek bir ajan cümlesi varsa 0 alır.
- **Bulgular:**
  - Düşük kaynaklı dillerde aynı tur sayısıyla 1,7–2,1 kat daha fazla girdi tokenı harcanır.
  - Dil değişimlerinin yaklaşık %91'i İngilizceye olur, çoğunlukla araç çağrısından önce.
- **Sınır:** Güven aralığı ya da anlamlılık testi raporlanmamıştır.

**MAPS (Hofman ve ark., 2026)** GAIA, SWE-bench, MATH ve bir güvenlik benchmarkını 11 dile çevirir. Hem başarı hem güvenlik düşer; düşüş çevrilmiş girdi miktarıyla ilişkilidir.

**GAIA-v2-LILT (Kim ve ark., 2026)** makine çevirisiyle uyarlanmış ajan benchmarklarında görevin işleyişinin bozulabildiğini gösterir. Örnekler:
- soru ile cevabın uyuşmaması,
- kültürel olarak yersiz bağlam.

İşlevsel ve kültürel uyum denetimi eklendiğinde ölçülen başarı ortalama yaklaşık 20 puan artmıştır. Yani **ölçülen dil farkının önemli bir kısmı çeviri hatasından gelebilir.**

**Lost in Execution / MLCL (Luo ve ark., 2026)** BFCL'yi Çince, Hintçe ve İgboca'ya taşır. Üç koşul karşılaştırılır:
- İngilizce,
- tamamen çevrilmiş,
- bağlam çevrilip parametre değerleri İngilizce bırakılmış.

Baskın hata "parametre değeri dil uyuşmazlığı"dır: model anlamca doğru ama yanlış dilde bir değer üretir (ör. "New York" yerine yerel yazımı). Önce İngilizceye çevirmek ve sonradan değerleri çevirmek gibi ağırlık değiştirmeyen müdahaleler bu hatayı azaltır, ama İngilizce düzeye çıkaramaz. Bu bulgu **H3 ve AS3** ile doğrudan ilişkilidir.

### 2.4 Türkçe bağlam

**TurkBench (Toraman ve ark., 2026)** 21 alt görevde 8.151 örnekle Türkçe bilgi, anlama, akıl yürütme ve talimat izlemeyi ölçer. Ajan davranışı ölçmez.

**BIRDTurk (2026)** BIRD metinden SQL'e benchmarkını Türkçeye uyarlar. Türkçede tutarlı bir düşüş bulur, ancak ajan tabanlı akıl yürütme diller arasında daha dayanıklıdır.

## 3. Karşılaştırma tablosu

| Benchmark | Ne ölçer | Ortam | Kullanıcı | Puanlama | Çok dillilik | Bilinen açık |
|---|---|---|---|---|---|---|
| τ-bench | politika uyumlu müşteri hizmeti | durumlu DB | LLM | son DB durumu (+ iletilen bilgi) | yok | boş ajan bazı görevleri geçer |
| τ²-bench 2.0 | + ikili kontrol | durumlu DB | LLM | DB + LLM hakem | dil paketleri (ses) | simülatör hatası %40–47 |
| ToolSandbox | durum bağımlılığı | durumlu | LLM | kilometre taşı / mayın | yok | elle yazılmış taşlar |
| BFCL | çağrı biçimi | durumsuz | yok | AST eşleşmesi | topluluk çatalları | konuşma yok |
| τ-bench-LILT | yerelleştirilmiş müşteri hizmeti | yerel DB | Gemini 3.5 Flash | τ³ ölçütleri | de, ko, **tr**, fa | Türkçe insan değerlendirmesi ve dil ölçümü yok |
| J-τ | Japonca müşteri hizmeti | yerel DB | GLM-5.2 (açık) | DB, boş çıktı = hata | ja | tek modelle çözülebilirlik |
| BabelArena | 23 dilde ajan | karışık | Gemini | + dil tutarlılığı | 23 dil (tr dahil) | güven aralığı yok |
| MLCL | çok dilli fonksiyon çağırma | durumsuz | yok | BFCL eşleşmesi | zh, hi, ig | tek tur |

## 4. Ana düzeneğe aktarılan kararlar

Her karar bir kaynağa dayanır ve depoda bir bileşene karşılık gelir.

| # | Karar | Dayanak | Düzenekteki karşılığı | Durum |
|---|---|---|---|---|
| K1 | **Boş ajan tabanı** her görev kümesi için ölçülür. Hiçbir şey yapmadan geçilen görevler ayrıca raporlanır ve sonuçlar bu görevler çıkarılarak da verilir. | ABC | `uhem/sahte_vllm.py`, `tau2_turkce/istatistik.py --bos` | hazır (32 görevde 3) |
| K2 | **Çözülebilirlik denetimi:** Türkçe görevler güçlü bir modelle 3 kez çalıştırılır; en az ikisinde başarısız olanlar elle incelenir. | J-τ, τ-bench-LILT (10 görev hatası) | UHeM ilk işi | plan |
| K3 | **Boş ya da bozuk model çıktısı ajan hatasıdır.** Altyapı hatası ayrı sayılır ama başarı payına girmez. | J-τ | `istatistik.py` | hazır |
| K4 | **Kullanıcı simülatörü ölçülerek seçilir:** adaylar küçük bir pilotta hata oranı ve persona uyumuyla karşılaştırılır. Simülatör istemi İngilizce kalır, dil yönergesiyle Türkçe konuşur. | J-τ, τ-bench-LILT, Lost in Simulation | `uhem/modeller.tsv` (`--kullanici`) | plan |
| K5 | **Manipülasyon denetimi:** her koşulda müşteri mesajlarının gerçekten Türkçe ya da gündelik yazımda olduğu ölçülür; denetimi geçemeyen koşul yorumlanmaz. | pilot bulgusu, BabelArena | `tau2_turkce/persona_denetimi.py` | hazır (pilot zor koşulu kaldı) |
| K6 | **Ölçütler:** pass^1 ve pass^k (k=3), dil tutarlılığı, token ve tur sayısı, döngü ve adım sınırı, Türkçeye özgü hata sınıfları. | τ-bench, BabelArena, MLCL, J-τ | `tau2_analiz.py`, `istatistik.py` | kısmen hazır |
| K7 | **İstatistik:** görev kümelemeli standart hata, görev düzeyinde eşleştirilmiş farklar, bootstrap güven aralığı, işaret çevirme testi. | Miller 2024 | `istatistik.py` | hazır |
| K8 | **Yerelleştirme basamakları** (K1–K5 kademeleri) ayrı koşullar olarak çalıştırılır. Böylece çeviri hatası ile dil etkisi ayrıştırılır. Mevcut `tr` paketi "diyalog Türkçe, varlıklar İngilizce" koşuludur (MLCL'deki kısmi çeviriye karşılık gelir). | GAIA-v2-LILT, MLCL, τ-i18n | dil paketleri + yerel DB | kısmen (tam yerelleştirme eksik) |
| K9 | **Hata kaynağı ayrımı:** her başarısızlık ajan, kullanıcı ya da değerlendirme kaynaklı olarak etiketlenir. Kullanıcı kaynaklı olanlar atılır ve sayıları raporlanır. | J-τ, τ-Knowledge | tau2 inceleme özelliği + elle örneklem | plan |
| K10 | **Tekrarlanabilirlik:** sürümler (tau2 commit, vLLM, model) sabitlenir. Sıcaklık 0, sabit seed. Her koşunun yapılandırması ve maliyeti (GPU saati / API $) kaydedilir. | HAL, Miller | `uhem/ayarlar.sh`, `gonder.sh` | hazır |
| K11 | **Sunucu doğrulaması:** her işin başında araç çağrısı ayrıştırma ve düşünce metni sızıntısı sınanır (pilotta qwen3:4b'nin düşünce sızıntısı yaşandı). | pilot, vLLM belgeleri | `uhem/arac_sinamasi.py` | hazır |

## 5. Projenin konumu: τ-bench-LILT sonrası

τ-bench-LILT ve BabelArena Türkçeyi kapsadığı için projenin katkı iddiaları şöyle güncellenmelidir.

**Artık iddia edilemeyecek olan:** "Türkçe ajan değerlendirmesi yapan ilk çalışma" ya da "ilk Türkçe τ-bench".

**Hâlâ açık olan ve bu projenin doldurabileceği boşluklar:**

1. **Açık ağırlıklı modeller.** τ-bench-LILT'in Türkçe tablosu ağırlıkla kapalı modellerden oluşur; açık ağırlıklı modeller azdır (ör. Nemotron 3 Ultra, Command A+) ve hepsi büyük ölçeklidir. Kurumların kendi sunucusunda çalıştırabileceği 20B–120B ölçekli açık modellerin Türkçe ajan başarısı ölçülmemiştir. Bunu UHeM sağlar.
2. **Kontrollü yerelleştirme basamakları.** Mevcut çalışmalar tek bir "yerelleştirilmiş" koşul raporlar. Hangi katmanın (diyalog, varlıklar, veritabanı, gündelik yazım) ne kadar düşüş getirdiği ayrıştırılmamıştır. Bu doğrudan H1 ve H2'dir.
3. **Türkçeye özgü güçlükler.** Türkçe karaktersiz yazım, eklerin özel adlara bitişik yazılması, göreli tarih ifadeleri ve ondalık virgül gibi güçlükler hiçbir çalışmada ayrı bir koşul değildir.
4. **Türkçe hata sınıflaması ve dil tutarlılığı.** τ-bench-LILT Türkçe hatalarını ayrıca incelememiş, yanlış dilde yanıtı ölçmeyi gelecek çalışmaya bırakmıştır.
5. **GPU gerektirmeyen müdahaleler (AS3).** MLCL çeviri tabanlı müdahaleleri tek turlu ortamda denemiştir. Konuşmalı ve durumlu bir ortamda Türkçe için denenmemişlerdir.
6. **İstatistik.** İncelenen çok dilli ajan çalışmalarının hiçbiri koşul farkları için eşleştirilmiş güven aralığı vermez.

**Önerilen eylem:** τ-bench-LILT'in Türkçe verisinin (GitHub: lilt/tau-bench-lilt, Hugging Face: lilt-ai/tau-bench-lilt) hangi bölümlerinin ve hangi lisansla yayımlandığı denetlenmelidir. Türkçe perakende verisi kullanılabiliyorsa:
- Tam yerelleştirme basamağı (K4) için kendi veritabanımızı sıfırdan üretmek yerine bu veri kullanılabilir. Bu aylar kazandırır ve dış karşılaştırılabilirlik sağlar.
- Projenin emeği yukarıdaki 2–6. maddelere ayrılır.

**Denetim sonucu (23 Aralık 2026, ayrıntı: [`tau_bench_lilt_denetimi.md`](tau_bench_lilt_denetimi.md)):**
- Türkçe perakende verisi yayımlanmamıştır. Açık olan tek Türkçe veri bankacılıktır (97 görev; MIT, erişim kapılı, yeniden dağıtılamaz). Perakende için LILT'ten izin istenmesi gerekir.
- LILT'in belirsiz bulup düzelttiği perakende görevlerinden 66 ve 74, pilotta ve 32 görevlik kümede vardır. İkisinde de kullanıcı talimatında iptal nedeni eksiktir. Bu iki görev K2 ve K9 kapsamında ayrıca işaretlenir.
- LILT'in Türkçe simülatör yönergesi ve GlotLID dil tespiti ayarları açıktır (MIT). K4 ve K6 için kullanılabilir.

## 6. Ana deney protokolü (taslak)

1. **Sunucu ve simülatör seçimi.** 2–3 simülatör adayı, 10 görevlik bir altkümede, güçlü bir ajanla karşılaştırılır.
   - Ölçütler: persona denetimi, tau2'nin kullanıcı hatası incelemesi ve elle 20 konuşma incelemesi.
   - Seçilen simülatör bütün deney boyunca sabitlenir.
2. **Taban ölçümleri.**
   - Boş ajan tabanı alınır (K1).
   - Görev çözülebilirliği denetlenir (K2).
   - Kalibrasyon yapılır: İngilizcede en az bir model, uygun bir yayımlanmış sonuca yakın çıkmalıdır. Bunun için ya 1.x sürümüyle GPT-4.1-mini perakende sonucu (%66,0) API ile, ya da 2.0'da yayımlanmış bir açık model sonucu kullanılır.
3. **Ana matris.**
   - Modeller: 4–5 açık model (UHeM).
   - Koşullar: K1 (en), K2 (diyalog tr), K4 (tam yerel), K5 (gündelik tr).
   - Görevler: perakende 50; hakem bütçesi yoksa veritabanıyla puanlanan 32.
   - Tekrar: 3.
   - Güç notu: Görev düzeyindeki farkların standart sapması 0,3 civarındaysa, %80 güçle ayırt edilebilecek en küçük fark 50 görevde yaklaşık 12, 32 görevde yaklaşık 15 puandır. Daha küçük farklar için görev sayısı artırılmalıdır. Pilot verisi bu varsayımı sınamaya yetmez; UHeM'deki ilk koşudan sonra yeniden hesaplanmalıdır.
4. **Çözümleme.**
   - Koşul farkları eşleştirilmiş güven aralığıyla verilir (K7).
   - Hata kaynağı ayrılır (K9), Türkçe hata sınıflaması yapılır, dil tutarlılığı ve verimlilik raporlanır.
5. **Müdahaleler (AS3).** Normalleştirme ve istem kuralları ana deneyin hata dağılımına göre tasarlanır, aynı protokolle sınanır.

## Kaynaklar

- Yao ve ark. (2024). τ-bench: A Benchmark for Tool-Agent-User Interaction in Real-World Domains. https://arxiv.org/abs/2406.12045
- Barres ve ark. (2025). τ²-bench: Evaluating Conversational Agents in a Dual-Control Environment. https://github.com/sierra-research/tau2-bench
- Shi ve ark. (2026). τ-Knowledge: Evaluating Conversational Agents over Unstructured Knowledge. https://arxiv.org/abs/2603.04370
- Sierra (2026). τ-Multilingual: Benchmarking Voice Agents Across Languages. arXiv 2609.35820
- Uhlig, Mokhtari, Arslan, Kim, Wuebker (2026). τ-bench-LILT: Evaluating Conversational Agents on Realistic Multilingual Tool-Use Tasks. https://arxiv.org/abs/2611.07203
- Yano, Hirako, Yamagiwa, Hirobuchi (2026). J-τ: A Fully Localized Japanese Benchmark for Tool-Agent-User Interaction. https://arxiv.org/abs/2610.19638
- BabelArena: A Large-Scale Multilingual Benchmark for LLM Agents (2026). https://arxiv.org/abs/2609.23490
- Hofman ve ark. (2026). MAPS: A Multilingual Benchmark for Agent Performance and Security. Findings of EACL 2026. https://arxiv.org/abs/2505.15935
- Kim, Uhlig, Wuebker (2026). GAIA-v2-LILT: Multilingual Adaptation of Agent Benchmark beyond Translation. https://arxiv.org/abs/2604.24929
- Luo ve ark. (2026). Lost in Execution: On the Multilingual Robustness of Tool Calling in LLMs. https://arxiv.org/abs/2601.05366
- Lu ve ark. (2025). ToolSandbox. Findings of NAACL 2025. https://arxiv.org/abs/2408.04682
- Zhu ve ark. (2025). Establishing Best Practices for Building Rigorous Agentic Benchmarks. NeurIPS 2025 D&B. https://arxiv.org/abs/2507.02825
- Lost in Simulation: LLM-Simulated Users are Unreliable Proxies for Human Users in Agentic Evaluations (2026). https://arxiv.org/abs/2601.17087
- Miller (2024). Adding Error Bars to Evals. https://arxiv.org/abs/2411.00640
- Toraman ve ark. (2026). TurkBench. SIGTURK 2026. https://arxiv.org/abs/2601.07020
- BIRDTurk (2026). https://arxiv.org/abs/2602.03633
