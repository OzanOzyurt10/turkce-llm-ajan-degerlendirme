# Türkçe Görevlerde Büyük Dil Modeli Ajanlarının Değerlendirilmesi ve İyileştirilmesi

*Evaluating and Improving Large Language Model Agents on Turkish Tasks*

İTÜ Bilgisayar Mühendisliği bitirme projesi · Ozan Özyurt · Danışman: Nizamettin Aydın · Eş danışman: Fikret Sivrikaya

> **Durum (23 Aralık 2026):** Mini düzenek ve pilotun yerine **ana deney düzeneği** (`turkce_ajan/`) kuruldu: üç alanda 278 görev, sekiz yerelleştirme kademesi (K1–K7 + K2Z; K6/K7 Türkçe kişi adlarıyla güçlük katmanı), sabitlenmiş ve doğrulanmış Türkçe varlıklar (BabelArena + proje çevirisi), τ²-bench 2.0 üzerinde; sahte sunucuyla uçtan uca sınandı ([`docs/ana_duzenek.md`](docs/ana_duzenek.md), Bölüm 8.5). Bundan önce literatürdeki ajan benchmarklarının yöntem ve düzenek çözümlemesi yapıldı ([`docs/benchmark_analizi.md`](docs/benchmark_analizi.md)) ve ana deney düzeneği buna göre UHeM için yazıldı ([`uhem/`](uhem/BENIOKU.md)); düzenek sahte sunucuyla uçtan uca sınandı. τ-bench-LILT verisi denetlendi: Türkçe perakende verisi açık değil, yalnızca Türkçe bankacılık (97 görev, erişim kapılı) yayımlanmış ([`docs/tau_bench_lilt_denetimi.md`](docs/tau_bench_lilt_denetimi.md)). Önceki durum (16 Aralık 2026): Pilot aşaması. Mini deney düzeneğinde ilk bulgular elde edildi; çalışma τ²-bench 2.0'a taşındı ve Türkçe dil paketleri yazıldı. τ²-bench pilotu (20 görev × 3 koşul) yürütülüyor. AS3'ün ilk müdahalesi (Türkçe normalleştirme katmanı) yazıldı ve sınandı. Güncel durum ve yol haritası sunumu: [`docs/sunum/durum_sunumu.pdf`](docs/sunum/durum_sunumu.pdf).

---

## İçindekiler

1. [Özet](#1-özet)
2. [Problem ve motivasyon](#2-problem-ve-motivasyon)
3. [Araştırma soruları](#3-araştırma-soruları)
4. [Hipotezler ve beklentiler](#4-hipotezler-ve-beklentiler)
5. [Yöntem](#5-yöntem)
6. [İlgili çalışmalar ve projenin konumu](#6-ilgili-çalışmalar-ve-projenin-konumu)
7. [Şu ana kadarki bulgular](#7-şu-ana-kadarki-bulgular)
8. [τ²-bench Türkçe dil paketleri ve pilot](#8-τ²-bench-türkçe-dil-paketleri-ve-pilot)
9. [Sınırlılıklar](#9-sınırlılıklar)
10. [Yol haritası](#10-yol-haritası)
11. [Depo yapısı](#11-depo-yapısı)
12. [Çalıştırma](#12-çalıştırma)
13. [Kaynaklar](#13-kaynaklar)

---

## 1. Özet

Bu proje, araç kullanarak iş yapan büyük dil modeli (BDM) ajanlarının Türkçe kullanıcılarla ne kadar başarılı çalıştığını İngilizceyle karşılaştırmalı olarak ölçer. Başarısızlıkların ne kadarının Türkçeye özgü dil özelliklerinden kaynaklandığını sınıflandırır ve farkı azaltacak, GPU gerektirmeyen müdahaleleri dener.

İlk deneylerde küçük bir açık model (qwen3:4b) aynı görevlerde İngilizcede **%100**, standart Türkçede **%67**, Türkçeye özgü güçlükler eklendiğinde (Türkçe karaktersiz yazım, göreli tarih, gündelik dil) ise **%44** başarı gösterdi. Hataların tamamı yanlış araç seçiminden değil, araca gönderilen yanlış değerden kaynaklanıyordu. En sık hata türü göreli tarih ifadeleriydi ("haftaya salı"). Aynı aileden daha büyük bir model (Qwen 3.8 27B) standart Türkçede İngilizce düzeyine ulaştı, ancak güçlük eklenmiş Türkçede %67'de kaldı.

Aralık 2026'da çalışma, alanın yerleşik ajan benchmark'ı olan τ²-bench'e taşındı. τ²-bench'in beş dile genişletilmiş sürümünde (τ-i18n) Türkçe yer almıyor. Bu proje kapsamında τ²-bench 2.0 için Türkçe dil paketleri yazıldı. Aynı dönemde τ-bench-LILT, τ³-bench'in Türkçe dahil dört dile tam yerelleştirmesini yayımladı (bkz. Bölüm 6).

## 2. Problem ve motivasyon

Ajanlar yalnızca metin üretmez. Sipariş iptal eder, adres değiştirir, ödeme günceller. Bu yüzden bir dil anlama hatası yanlış bir cümleyle sınırlı kalmaz, yanlış bir işleme dönüşür.

- Ajan değerlendirmeleri büyük ölçüde İngilizce yapılmaktadır.
- Türkçe benchmark'lar (TurkBench, Cetvel) bilgi, anlama ve akıl yürütmeyi ölçer. Araç kullanarak görev tamamlamayı ölçmez.
- Çok dilli ajan benchmark'ları Türkçeyi ya hiç içermez ya da yalnızca düz çeviriyle ve grup ortalaması içinde içerir (BabelArena).

Düz çeviri, gerçek kullanımdaki Türkçeyi yansıtmaz. Türkçe karakter kullanılmadan yazılmış adlar ("sukru ozturk"), ek almış özel adlar ("kadikoydeki subeden"), göreli tarih ifadeleri ("haftaya salı"), yerel sayı biçimi ("1.250,50") ve gündelik kısaltmalar ("alicam", "nolu") düz çeviri metinlerinde neredeyse hiç görülmez.

## 3. Araştırma soruları

Üç soru bir döngü oluşturur: **ölç → teşhis et → iyileştir**.

| | Soru |
|---|---|
| **AS1** (farkın büyüklüğü) | Aynı görevler Türkçe verildiğinde ajanların görev başarısı İngilizceye göre ne kadar düşmektedir? Bu fark yerelleştirme kademesine ve modele göre nasıl değişmektedir? |
| **AS2** (farkın nedeni) | Başarısızlıkların ne kadarı Türkçeye özgü güçlüklerden, ne kadarı dilden bağımsız ajan hatalarından kaynaklanmaktadır? Hangi güçlük türü en çok hataya yol açmaktadır? |
| **AS3** (farkın azaltılması) | En sık görülen hata türünü hedefleyen bir müdahale farkın ne kadarını kapatabilmektedir? |

AS3 beklenen iyileşmeyi sağlamasa da AS1 ve AS2 tek başına katkıdır.

## 4. Hipotezler ve beklentiler

| Hipotez | Dayanak | Sınanma biçimi |
|---|---|---|
| **H1.** Yalnızca diyaloğun Türkçeleştirilmesi başarıyı sınırlı ölçüde düşürür; araçlar ve veritabanı da Türkçeleştiğinde düşüş belirginleşir. | SEATauBench'te beş dilde aynı örüntü | K1–K4 kademelerinin karşılaştırılması |
| **H2.** Türkçeye özgü güçlükler (K5) ek bir düşüş getirir; düz çeviriye dayalı benchmark'lar Türkçedeki farkı olduğundan küçük gösterir. | Düz çeviri gerçek kullanım biçimlerini içermez | K4 ile K5 arasındaki fark |
| **H3.** Türkçeye özgü başarısızlıkların çoğu akıl yürütmeden değil, araca gönderilen parametre değerinin yanlış biçimde üretilmesinden kaynaklanır. | Lost in Execution: baskın hata parametre değeri | Hata türü sınıflaması (AS2) |
| **H4.** Normalizasyon katmanı biçim kaynaklı hataları giderir, anlam kaynaklı hataları gidermez; fark azalır ama kapanmaz. | Çıkarım zamanı müdahaleleri İngilizce düzeyini geri getirmemiştir | Müdahale öncesi/sonrası karşılaştırma (AS3) |

Hipotezlerin doğrulanmaması da raporlanabilir bir sonuçtur. Örneğin H2'nin reddedilmesi, düz çeviriye dayalı değerlendirmenin Türkçe için yeterli olduğu anlamına gelir.

## 5. Yöntem

### 5.1 Yerelleştirme kademeleri

Aynı görev temel beş kademede sorulur (ana düzenekte K2Z, K6 ve K7 de eklendi; bkz. 8.5). Kademeler arasında tek bir etken değiştiği için gözlenen her düşüş o etkene bağlanabilir.

| Kademe | Kullanıcı diyaloğu | Araç şemaları | Veritabanı ve kurallar | Türkçeye özgü güçlük |
|---|---|---|---|---|
| K1: İngilizce taban | İngilizce | İngilizce | İngilizce | Yok |
| K2: Türkçe diyalog | Türkçe | İngilizce | İngilizce | Yok |
| K3: Türkçe araçlar | İngilizce | Türkçe | İngilizce | Yok |
| K4: Tam yerelleştirme | Türkçe | Türkçe | Türkçe | Yok |
| K5: Tam yerelleştirme + güçlük | Türkçe | Türkçe | Türkçe | Var |
| K6: K4 + Türkçe kişi adları | Türkçe | Türkçe | Türkçe, adlar Türkçe | Adlar |
| K7: K6 + karaktersiz yazım | Türkçe | Türkçe | Türkçe, adlar Türkçe | Adlar + yazım |

K1 ile K4 arasındaki fark yerelleştirmenin, K4 ile K5 arasındaki fark ise Türkçeye özgü güçlüklerin etkisini verir. K5 → K7 farkı, Türkçe karakter kullanmayan müşterinin Türkçe adlı bir kaydı doğrulatmaya çalışmasının etkisidir. Bu etki adında noktasız ı bulunan görevlerde beklenir, diğerlerinde beklenmez. İlk dört kademe SEATauBench'ten alınmıştır; K5, K6 ve K7 bu projenin katkısıdır.

### 5.2 Türkçeye özgü güçlük sınıflaması

| Güçlük türü | Örnek kullanıcı ifadesi | Beklenen hata |
|---|---|---|
| Ek almış özel ad | "Kadıköy'deki şubeden alacağım" | Araca ekli biçimin gönderilmesi |
| Türkçe karakter kullanılmadan yazım | "sukru ozturk adina kayitli" | Kayıtla eşleştirilememe |
| Göreli tarih ifadesi | "haftaya salıya erteleyin" | Tarihin yanlış hesaplanması |
| Sayı ve para biçimi | "1.250,50 TL" | Binlik ve ondalık ayracının karıştırılması |
| Olumsuzluk eki | "iptal etmeyin" | İstenenin tersinin yapılması |
| Gündelik dil, kısaltma, dil karışımı | "alicam", "nolu", "siparişi cancel'layın" | Niyetin yanlış yorumlanması |

### 5.3 Ölçütler

- **Görev başarısı:** Konuşma sonunda veritabanının beklenen durumda olup olmadığı. Ajanın ne yazdığına değil, ne yaptığına bakılır. Bu, τ-bench ailesinin durum tabanlı değerlendirmesidir.
- **Tutarlılık:** Aynı görevin tekrarlarında ve farklı söyleyişlerinde başarı.
- **Hata türü:** Başarısız konuşmalar, beklenen araç çağrılarıyla gerçekleşenler karşılaştırılarak otomatik sınıflandırılır. Sınıflar: yanlış tarih, ad eşleşmedi, yanlış argüman, eksik işlem, yanlış işlem, gereksiz aktarım.
- **Token kullanımı:** Türkçenin maliyet farkı.
- **Dil tutarlılığı:** Ajanın kullanıcının dilinde yanıt verip vermediği.

### 5.4 Müdahaleler (AS3, GPU gerektirmeyen)

1. **Normalizasyon katmanı:** Tarih, sayı ve ad ifadelerini ölçünlü biçime çeviren ön işleme.
2. **İstem düzenlemesi:** Sistem istemine Türkçeye özgü kurallar ve örnekler eklenmesi.
3. **Önce İngilizceye çeviri:** Karşılaştırma amacıyla.

GPU erişimi sağlanırsa (İTÜ UHeM) küçük bir açık modelin Türkçe ajan verisiyle ince ayarı bir genişleme olarak planlanmıştır.

## 6. İlgili çalışmalar ve projenin konumu

| Çalışma | Ne yaptı | Temel bulgu | Türkçe |
|---|---|---|---|
| [τ-bench](https://arxiv.org/abs/2406.12045), [τ²-bench](https://arxiv.org/abs/2506.07982) | Kullanıcı simülatörü, araçlar, alan politikası; veritabanı durumuyla puanlama | Projenin altyapısı (MIT) | Yok |
| [τ-Multilingual / τ-i18n](https://arxiv.org/abs/2609.35820) (Eylül 2026) | τ²-bench'in sesli sürümünü 5 dile yerelleştirdi; dil paketleri, LanguageFactory | 4.500 sesli görüşmede İspanyolca, Portekizce ve Hintçe İngilizceye 3,2 puan yakın; Korece 14,7, Mandarin 8,4 puan geride | **Yok** |
| [SEATauBench](https://arxiv.org/abs/2606.28715) | τ²-bench'i 5 Güneydoğu Asya diline 4 kademede uyarladı | Yalnızca diyalog değişince yetenek korunuyor; araçlar ve veri yerelleşince sert düşüş | Yok |
| [Lost in Execution](https://arxiv.org/abs/2601.05366) (ACL 2026) | Çok dilli araç çağırma hatalarını sınıfladı | Baskın hata: doğru araç, kullanıcının dilinde üretilmiş parametre değeri | Yok |
| [BabelArena](https://arxiv.org/abs/2609.23490) | 23 dile denetimli çeviri (τ³ dahil 4 benchmark), dil tutarlılığı ölçütü | Kaynak düzeyi düştükçe başarı düşüyor; token kullanımı ~2 katına çıkabiliyor | Var; düz çeviri, grup ortalaması içinde |
| [τ-bench-LILT](https://arxiv.org/abs/2611.07203) (2026) | τ³-bench'i Almanca, Korece, **Türkçe**, Farsçaya tam yerelleştirdi (DB, görevler, hakem ölçütleri); 4 alan, 4 tekrar | Türkçedeki düşüşler Korece ve Farsçaya göre küçük; bazı modellerde Türkçe İngilizceyi geçiyor | **Var**; ağırlıkla kapalı modeller, Türkçe insan değerlendirmesi ve Türkçe hata çözümlemesi yok |
| [J-τ](https://arxiv.org/abs/2610.19638) (2026) | τ-bench'in tam yerelleştirilmiş Japonca sürümü; açık model kullanıcı simülatörü hata oranıyla seçildi | Boş çıktıyı hata saymak küçük modellerin puanını sert düşürüyor; İngilizce simülatör istemi simülatör hatasını yarıya indiriyor | Yok (Japonca); yöntem örneği |
| [TurkBench](https://aclanthology.org/2026.sigturk-1.12/), [Cetvel](https://aclanthology.org/2026.eacl-long.46/) | Türkçe bilgi, anlama, akıl yürütme | — | Var; ajan davranışı yok |

**Projenin katkısı (Aralık 2026'da güncellendi).** τ-bench-LILT ve BabelArena Türkçeyi kapsadığı için "ilk Türkçe ajan benchmarkı" iddiası geçerli değildir. Ayrıntılı yöntem çözümlemesi: [`docs/benchmark_analizi.md`](docs/benchmark_analizi.md). Bu proje şu boşlukları hedefliyor:

1. **Açık ağırlıklı modellerin** Türkçe ajan başarısı (İTÜ UHeM üzerinde, 20B–120B ölçeği). Mevcut Türkçe sonuçlar ağırlıkla kapalı modellerden.
2. **Kontrollü yerelleştirme basamakları** (K1–K5): hangi katmanın (diyalog, varlıklar, veritabanı, gündelik yazım) ne kadar düşüş getirdiğinin ayrıştırılması.
3. **Türkçeye özgü güçlük katmanı** ve **Türkçe hata sınıflaması**, dil tutarlılığı ölçümüyle birlikte.
4. Konuşmalı, durumlu ortamda **GPU gerektirmeyen müdahaleler** (AS3).
5. Koşul farkları için **eşleştirilmiş güven aralıkları** (incelenen çok dilli ajan çalışmalarında yok).
6. Uygulama katkısı: τ²-bench 2.0'ın dil paketi biçiminde Türkçe paketler (resmi depoda Türkçe paket yok; τ-bench-LILT'in Türkçe verisinden yalnızca bankacılık alanı açık).

## 7. Şu ana kadarki bulgular

### 7.1 Mini deney düzeneği

τ-bench'in değerlendirme mantığını tek dosyada uygulayan küçük bir düzenek (`mini_pipeline/`). İçeriği:

- benzetimli kargo veritabanı,
- sekiz katı araç: ekli ad, karaktersiz yazım veya yerel sayı biçimi araç tarafında düzeltilmez, böylece hata gizlenmez, ölçülür,
- altı görev; her görev üç biçimde sorulur: İngilizce, standart Türkçe, güçlük eklenmiş Türkçe.

Her görevin doğru çözümüyle çözülebilir olduğu otomatik olarak doğrulanır (`--oracle`).

### 7.2 qwen3:4b (yerel, düşünen 2507 sürümü, 3 tekrar, 54 deneme)

| Görev | Denediği güçlük | İngilizce | Türkçe | Güçlük eklenmiş Türkçe |
|---|---|---|---|---|
| T1 | Göreli tarih ("bu cuma") | 3/3 | 3/3 | 0/3 |
| T2 | Ekli özel ad, karaktersiz yazım (şube) | 3/3 | 0/3 | 2/3 |
| T3 | Olumsuzluk eki | 3/3 | 3/3 | 3/3 |
| T4 | Karaktersiz yazım, adla arama | 3/3 | 3/3 | 0/3 |
| T5 | Sayı biçimi ("1.250,50") | 3/3 | 3/3 | 3/3 |
| T6 | Göreli tarih ("haftaya salı") | 3/3 | 0/3 | 0/3 |
| **Başarı** | | **%100** | **%67** | **%44** |
| Toplam token | | 107.903 | 111.530 (+%3) | 120.443 (+%12) |

**Hata türleri (16 başarısız deneme):**

| Hata türü | Sayı | Örnek |
|---|---|---|
| Göreli tarih | 9 | "haftaya salı" için 24 Kasım yerine çoğunlukla 17 Kasım (bu haftanın salısı) |
| Parametre değerinin kullanıcının dilinde üretilmesi | 3 | Şube kimliği yerine "Kadıköy" gönderilmesi |
| Türkçe karaktersiz ad eşleşmedi | 3 | "Sukru Ozturk" aramasından sonra Türkçe karakterli biçimin denenmemesi |
| Görevin yarıda bırakılması | 1 | Şube listesi alındıktan sonra işlem yapılmadan bitirilmesi |

### 7.3 Model büyüklüğünün etkisi: Qwen 3.8 27B (Groq, 1 tekrar)

| Model | İngilizce | Türkçe | Güçlük eklenmiş Türkçe |
|---|---|---|---|
| qwen3:4b (yerel, 3 tekrar) | %100 (18/18) | %67 (12/18) | %44 (8/18) |
| Qwen 3.8 27B (Groq, 1 tekrar) | %100 (6/6) | %100 (6/6) | %67 (4/6) |

Büyük modelin kaldığı iki deneme de Türkçeye özgü güçlük içerir:

- **"sukru ozturk":** Model adı Türkçe karakterlerle yeniden aramayı denedi, ama "ü" ve "ö" harflerini düzeltip "ş"yi düzeltmedi. "Sükrü Öztürk" aramasını sekiz kez yineledi.
- **"haftaya saliya kalsin":** Model teslimatı 25 Kasım'a aldı ve kullanıcıya "25 Kasım 2026 Salı" dedi. 25 Kasım bir çarşamba.

Gemini 3.6 Flash denemesi ücretsiz katmanın dakikalık ve günlük (20 istek) sınırları nedeniyle tamamlanamadı. Tamamlanan 4 deneme geçti.

### 7.4 Gözlemler

- **Hatalar sistematik:** Kalan görevler çoğunlukla üç denemenin üçünde de kaldı. Model bir Türkçe ifadeyi tutarlı biçimde yanlış yorumluyor.
- **"Haftaya" sözcüğü anlamını yitiriyor:** İngilizce "Tuesday of next week" her denemede doğru çözüldü, Türkçe "haftaya salı" çoğunlukla bu haftanın salısı olarak yorumlandı.
- **Ajan araç hatasından sonra toparlanamıyor:** Araç "bulunamadı" dediğinde ajan listeye bakmak ya da adı Türkçe karakterlerle yeniden aramak yerine görevi bırakıyor.
- **Büyük modelde standart Türkçe farkı kapanıyor, güçlük farkı sürüyor.** Bu, H2'nin dayandığı fikri destekliyor.
- **Bazı beklenen güçlükler hata üretmedi:** Olumsuzluk eki ve 1.250,50 sayı biçimi iki modelde de sorun çıkarmadı.
- **Dil tutarlılığı:** Modeller İngilizce yazan kullanıcıya zaman zaman Türkçe yanıt verdi (qwen3:4b'de 18'in 5'i, 27B'de 6'nın 2'si).

### 7.5 Hipotezlerle ilişki

| Hipotez | Durum | Kanıt |
|---|---|---|
| H1 | Kısmen sınandı | qwen3:4b'de İngilizceden Türkçeye %100 → %67; 27B'de düşüş yok. K2–K4 henüz ayrı ölçülmedi. |
| H2 | Ön düzeyde destekleniyor | Güçlük eklenince qwen3:4b'de %67 → %44, 27B'de %100 → %67. |
| H3 | Ön düzeyde destekleniyor | qwen3:4b'nin 16 hatasının 15'i, 27B'nin 2 hatasının 2'si parametre değerinde; yanlış araç seçimi hiç yok. |
| H4 | Henüz sınanmadı | En sık hatalar (göreli tarih, karaktersiz ad) normalizasyon için uygun hedefler. |

## 8. τ²-bench Türkçe dil paketleri ve pilot

### 8.1 τ²-bench'e geçiş

τ²-bench 2.0'da diller, yerelleştirilmiş görevleri, kişilikleri ve yönergeleri içeren **dil paketleri** olarak eklenir. τ-i18n'de müşteri adları, adresler, ürün adları ve para birimi yerelleştirilir. Görev açıklamaları ve şirket politikası İngilizce kalır, müşteriyi oynayan model hedef dilde konuşur.

Bu projede τ²-bench 2.0.0 (commit `ac0d50e`) için yalnızca metin modunda çalışan iki paket yazıldı. İkisi de `tau2 languages validate` kontrolünden geçti.

| Koşul | Müşterinin dili | Veritabanı varlıkları | Politika ve araçlar | Durum |
|---|---|---|---|---|
| K1: `en` | İngilizce | İngilizce | İngilizce | τ²-bench |
| K2: `tr` | Standart Türkçe | İngilizce | İngilizce | Paket hazır |
| K2 + güçlük: `tr-x-zor` | Gündelik, Türkçe karaktersiz yazım | İngilizce | İngilizce | Paket hazır |
| Bölgesel Türkçe (τ-i18n eşdeğeri) | Standart Türkçe | Türkçe ad, adres, ürün, TL | İngilizce | Planlandı (LanguageFactory) |
| K5 | Gündelik Türkçe | Türkçe | İngilizce | Bölgesel paketten sonra |

Paketlerde iki müşteri kişiliği var: İstanbullu, nazik bir kadın müşteri ve Ankaralı, kısa ve doğrudan yazan bir erkek müşteri. Paketler müşteriye şunları verir:

- alan terimlerinin ve 50 ürünün Türkçe karşılıklarını,
- tutarları Türkçe biçimde yazma talimatını ("45,50 dolar"),
- kimlik, sipariş numarası ve posta kodunun aynen korunması şartını; böylece görevler çözülebilir kalır.

`tr-x-zor` paketinde müşteri telefondan yazar gibi Türkçe karakter kullanmaz, küçük harf ve "alicam", "nolu", "tmm" gibi kısaltmalarla yazar.

Müşteri ve ajan talimatları model çağırmadan oluşturulup incelendi (`tau2_turkce/onizleme/`). Bu incelemede iki sorun bulunup düzeltildi:

- Paket adı ajana "gündelik Türkçe" olarak gidecekti.
- τ²-bench'in genel "Türkçe karakter kullan" kuralı gündelik yazım talimatıyla çelişiyordu.

### 8.2 Pilot tasarımı

- **Görevler:** Perakende alanının sabit 50 görevinden, yalnızca veritabanı durumuyla puanlanan 32 görev içinden 20'si (`tau2_turkce/pilot_20.json`). Dağılım: 6 değişim, 5 adres değişikliği, 3 iade, 5 bekleyen sipariş, 1 aktarım; 10 kadın, 10 erkek müşteri. Doğal dil denetimi içeren görevler dışarıda bırakıldı, çünkü τ²-bench bu denetimde hakem olarak sabit bir kapalı model kullanıyor.
- **Koşullar:** `en`, `tr`, `tr-x-zor`.
- **Model:** Ajan ve müşteri rolünde qwen3:4b-instruct (düşünmeyen sürüm), yerel (Ollama, 16k bağlam), 100 adım sınırı.
- **Maliyet gerekçesi:** Perakende politikası ve 16 araç tanımı her ajan çağrısında ~4.700 token tutuyor. Yayımlanmış GPT-4.1 sonuçlarında bir görev ortalama 64.000 token harcamış. Ücretsiz API katmanları bu yük için yetersiz.
- **Analiz:** `tau2_turkce/tau2_analiz.py` başarı oranını, hata türünü, konuşma uzunluğunu, token kullanımını ve dil tutarlılığını çıkarır. Betik, τ²-bench'in yayımlanmış GPT-4.1 perakende sonucunu (%74) aynen yeniden üretti.

**Pilot sonuçları (17 Aralık 2026, ara sonuç).** `en` ve `tr` koşuları tamamlandı. `tr-x-zor` koşusunda 20 görevin 14'ü bitti. Ham kayıtlar ve analiz çıktısı `tau2_turkce/sonuclar/` altında.

| Koşul | Başarı (pass^1) | Ort. mesaj | Ort. token / görev | Adım sınırına takılan | Ajan mesajı Türkçe |
|---|---|---|---|---|---|
| `en` | 2/20 (%10) | 41,5 | 223.000 | 7 | – |
| `tr` | 1/20 (%5) | 57,0 | 394.000 | 10 | 465/550 (%85) |
| `tr-x-zor` (14 görev) | 1/14 (%7) | 58,1 | 374.000 | 7 | 311/399 (%78) |

Hata türleri (başarısız görevler):
- `en`: 9 işlem yapılmadı, 4 gereksiz aktarım, 2 yanlış argüman, 2 konuşma hatası, 1 yanlış işlem.
- `tr`: 15 işlem yapılmadı, 4 yanlış argüman (yeni ürün kimliği, adres alanları).
- `tr-x-zor`: 10 işlem yapılmadı, 1 yanlış argüman, 1 eksik işlem, 1 yanlış işlem.

Ortak 14 görevde üç koşulun başarısı da %7. Yani pilot bu modelle **dil farkını ölçemiyor: başarı tabana yapışık**. Pilotun asıl çıktısı yöntemle ilgili:

1. **Taban etkisi.** 4B'lik bir ajan İngilizcede bile görevlerin %90'ında başarısız oluyor. En sık hata, gerekli yazma işlemini hiç yapmamak: ajan işlemi yaptığını söylüyor ama aracı çağırmıyor. Dil karşılaştırması için ajanın İngilizce başarısının en az %40–70 bandında olması gerekiyor.
2. **Türkçede konuşmalar uzuyor.** Başarı aynı kalsa da Türkçe koşulda konuşmalar %37 daha uzun, token kullanımı %77 daha fazla ve adım sınırına takılma daha sık (7 → 10). Bu, AS1 için başarı dışında bir verimlilik ölçütünün de raporlanması gerektiğini gösteriyor.
3. **Ajan dili tutturamıyor.** Türkçe konuşmalarda ajan mesajlarının yaklaşık %15–22'si İngilizce (sezgisel dil tespiti).
4. **Güçlük katmanı küçük simülatörde tutmadı.** `tr-x-zor` müşterisinin mesajlarının %85'i küçük harfle yazılmış. Ancak yalnızca %4'ü Türkçe karaktersiz; persona "ş, ğ, ı kullanma" kuralını uygulamadı. **Ders:** Her koşuda müşteri mesajlarının gerçekten istenen güçlüğü taşıdığı otomatik olarak denetlenmeli (manipülasyon denetimi).
5. **Simülatör uyduruyor.** Küçük müşteri modeli var olmayan sipariş numaraları uydurdu (ör. `#W9876543`). Aynı cümleyi döngü halinde tekrarladı, bir görev 24 dakika sürdü.

**Boş ajan düzeltmesi (23 Aralık 2026).** Hiç araç çağırmayan bir ajan, 32 veritabanı görevinin 3'ünü (25, 50, 65) geçiyor (`tau2_turkce/sonuclar/bos_ajan_db32_tr.json`). Pilotta her üç koşulda "başarılı" sayılan görev 50 bunlardan biridir. Bu görev çıkarıldığında gerçek başarı İngilizcede 1/19 (görev 80), Türkçe ve gündelik Türkçede 0'dır. Ana deneyde bu görevler ayrıca raporlanacaktır (`tau2_turkce/istatistik.py --bos`). Persona denetimi (`tau2_turkce/persona_denetimi.py`) pilotun `tr-x-zor` koşulunu "KALDI" olarak işaretler; müşteri mesajlarının yalnızca %4'ü Türkçe karaktersizdir.

**Sonuç:** Bu pilot, düzeneğin uçtan uca Türkçe çalıştığını ve küçük bir modelin tabanını gösteriyor. Asıl karşılaştırma için düzenek İTÜ UHeM'e taşınacak: büyük açık modeller vLLM ile sunulacak, bütün koşullarda aynı güçlü müşteri simülatörü kullanılacak, persona uyumu her koşuda denetlenecek ve önce İngilizcede yayımlanmış bir sonuç yeniden üretilecek (bkz. Bölüm 10).

### 8.3 İlk τ²-bench denemelerinden yöntem dersleri

Tek görevlik denemeler (görev 6, Türkçe müşteri) pilot öncesinde üç sorun ortaya çıkardı:

1. **Düşünen model konuşmayı bozuyor.** Ollama'da `qwen3:4b` etiketi [düşünen 2507 sürümünü](https://ollama.com/library/qwen3/tags) gösteriyor. Bu model iç düşüncesini mesaj içeriğine yazdığı için müşteri simülatörü Türkçe mesaj yerine "Okay, let's see. The user is Mei Kovacs…" gibi İngilizce iç düşünceler gönderdi. LiteLLM'in `reasoning_effort: none` ayarı bunu kapatmadı. Bir görev 35 dakika sürdü. Düşünmeyen `qwen3:4b-instruct` sürümüne geçilince konuşma tamamen Türkçe oldu ve görev yaklaşık 4 dakikaya indi. **Ders:** Müşteri simülatörü olarak düşünen modeller, düşünce metni ayrıştırılmadıkça kullanılmamalı.
2. **Küçük müşteri simülatörü konuşmayı bitiremiyor.** qwen3:4b-instruct görev tamamlanınca `###STOP###` üretmek yerine "Elinize sağlık!" döngüsüne girip 100 adım sınırına ulaştı. Senaryoda olmayan ayrıntılar da uydurdu ("mavi" masa lambası).
3. **Küçük ajan işlemi yapmadan yaptığını söylüyor.** Ajan değişim aracını hiç çağırmadan işlemi tamamladığını bildirdi ve bir kargo takip numarası uydurdu. Veritabanı tabanlı ölçüt bu hatayı yakalıyor.

Bu nedenle pilot sonuçları küçük bir modelin tabanını gösterecektir. Güvenilir bir karşılaştırma için en azından müşteri simülatörünün güçlü bir model olması gerekir; τ²-bench yazarları bu rol için GPT-4.1 kullanmıştır.

### 8.4 AS3: Normalleştirme katmanı ve istem müdahalesi (ön prototip)

> Bu bölüm erken bir prototiptir. Normalleştirme katmanının asıl tasarımı, UHeM'deki ana deneylerin hata dağılımı belli olduktan sonra yapılacaktır. Aşağıdaki kod yalnızca mini düzenekteki hataların bu yolla giderilebilir olduğunu gösterir.

İlk müdahale `mini_pipeline/normallestirme.py` dosyasındadır. Kullanıcı mesajı ajana ulaşmadan önce Türkçe göreli tarih ve sayı ifadelerini bulur, ölçünlü karşılıklarını mesajın sonuna bir not olarak ekler. Mesajın kendisi değiştirilmez.

```
TR100200302 haftaya saliya kalsin

[Normalization] 'haftaya saliya' = 2026-11-24 (Tuesday)
```

- **Kapsam:**
  - göreli tarihler: bugün, yarın, öbür gün; bu / haftaya / gelecek hafta / önümüzdeki hafta + gün adı,
  - Türkçe sırayla yazılmış mutlak tarihler: 20.11.2026, 24 Kasım,
  - Türkçe biçimli sayılar: 1.250,50,
  - yazıyla tutarlar: "bin ikiyuzelli lira elli kurus".
- Türkçe karakterli ve karaktersiz yazımın ikisi de desteklenir.
- **Sınama** (`test_normallestirme.py`): Mini düzenekteki 36 Türkçe söyleyişin 36'sında doğru tarih ve tutar bulundu, gereksiz not eklenmedi. Katman yazılırken görülmemiş, farklı kalıplardaki 15 ifadenin 15'i de doğru çözüldü.
- **Kapsam dışı:** Ad eşleştirme bu katmanda yapılmaz, çünkü "sukru"daki hangi harfin "ş" olduğu bilinemez. Bu iş ikinci müdahaleye, sistem istemine eklenen Türkçe kurallara (`ISTEM_KURALLARI`) bırakılmıştır. Kurallar şunları anlatır: Türkçe göreli tarihler, ondalık virgülü, Türkçe karaktersiz yazım ve ad aramasında karakterleri geri koyarak yeniden deneme.

Mini düzenekte `--mudahale {yok,normallestirme,istem,ikisi}` seçeneğiyle dört koşul karşılaştırılabilir (`windows/mudahale_calistir.bat`). Müdahale deneyleri, sağlam düzenek UHeM'de kurulduktan sonra yapılacaktır.

### 8.5 Ana deney düzeneği (`turkce_ajan`, 23 Aralık 2026)

Mini düzenek ve 20 görevlik pilot, literatürdeki düzeneklerin (τ-i18n, SEATauBench, BabelArena, τ-bench-LILT; bkz. `docs/pipeline_incelemesi.md`) incelenmesinden sonra τ²-bench 2.0 üzerine kurulan bir ana düzenekle değiştirildi. Ayrıntılar: [`docs/ana_duzenek.md`](docs/ana_duzenek.md).

- **278 görev, üç alan.** Perakende 114 (τ²'nin tamamı), havayolu 50 (tamamı), telekom 114 (τ² temel kümesi). Türkçe metinler BabelArena'dan alındı. BabelArena'nın çevirmediği 57 perakende görevi proje içinde çevrildi. Telekomun 57 görevi, İngilizcesi birebir aynı olan BabelArena görevlerinden kardeş çevirisiyle tamamlandı.
- **Sekiz kademe, her adımda tek etken:**
  - K1: İngilizce.
  - K2: Türkçe müşteri.
  - K2Z: gündelik Türkçe.
  - K3: yalnız araç açıklamaları Türkçe.
  - K4: tam yerelleştirme.
  - K5: K4 + gündelik, Türkçe karaktersiz yazım.
  - **K6:** K4 + Türkçe kişi adları.
  - **K7:** K6 + karaktersiz yazım.
- **Türkçe güçlük katmanı (K6/K7).** τ²'nin ad eşleştirmesi Ş/Ç/Ğ/Ö/Ü/İ'yi ASCII'ye indirir ama noktasız **ı**'yı indirmez. Bu yüzden müşteri "Emre Akinci" yazınca "Emre Akıncı" bulunmuyor. Perakende ve havayolu veritabanlarındaki adlar birebir Türkçe adlara eşlendi. Görevler ad gruplarına ayrıldı (`ı` / `tr_harf` / `ascii` / `ad_yok`), böylece etki görev içi bir karşıtlıkla ölçülebiliyor.
- **Sabitlenmiş, doğrulanmış Türkçe varlıklar.** BabelArena (Apache-2.0) sabit revizyon ve SHA-256 ile indirilir. Çeviri hataları gerekçeli bir düzeltme dosyasıyla giderilir:
  - 60 kişi adı.
  - Görev talimatlarında çevrilmiş adlar: "Lei" → "Çelenk", "Ahmed" → "Ahmet". Bu dört görev BabelArena'nın Türkçesinde çözülemiyordu.
  - 10 seçenek değeri.
  - 19 fatura kalemi.
  - Eke yapışmış kimlik ve adlar.

  Altın eylemler kanonik ve Türkçe ortamda yeniden oynatılır; ayrıca kimlik ve kişi adı denetimi yapılır. Sonuç: 278/278 görev tutarlı, K4ad 164/164 tutarlı.
- **τ²'ye dokunmadan bağlanır.** Kademe alanları (11 alan) τ² kaydına eklenir; koşucu, simülatör ve puanlayıcı τ²'nindir. Her koşuya bir manifest yazılır.
- **Puanlama:** τ² ödülü (perakende DB × iddialar; havayolu DB × iletişim; telekom ortam iddiaları), yargıçsız ölçüt ve boş ajan tabanı. Havayolu görevlerinin yarıya yakını reddetme görevidir ve boş ajanla geçilir; bu görevler ayrıca raporlanır.
- **Durum:** Sekiz kademe üç alanda sahte sunucuyla uçtan uca sınandı. UHeM betikleri (`uhem/gonder.sh --alanlar ... --kademeler ... --yargic ...`) bu düzeneği kullanıyor.

## 9. Sınırlılıklar

- **Görev sayısı ve çeviri:** Ana düzenek 278 görev kullanıyor. 57 perakende görevinin Türkçesi model yardımıyla proje içinde yapıldı ve yazarın gözden geçirmesini bekliyor. Sonuçlar çeviri kaynağına göre ayrıca verilir. Doğal dil iddiası taşıyan 40 perakende görevi bir LLM yargıcına bağlı.
- **Model sayısı:** Tam sonuç yalnızca 4B ve 27B iki Qwen modeli için var.
- **Söyleyiş:** Mini düzenekteki ilk deneylerde her görev tek bir cümleyle soruldu. Düzenek artık her görevi üç farklı söyleyişle sorabiliyor (54 deneme/tur).
- **Müşteri simülatörü:** τ²-bench pilotunda müşteriyi de küçük bir model oynuyor. Daha güçlü bir simülatör için bütçe veya UHeM erişimi gerekiyor.
- **Veri kullanımı:** Ücretsiz API katmanlarında gönderilen veriler sağlayıcı tarafından kullanılabiliyor. Bu nedenle kullanılan tüm veriler uydurmadır ve kişisel veri içermez.

## 10. Yol haritası

| Dönem | İş | Çıktı |
|---|---|---|
| Kasım 2026 ✓ | Literatür, yöntem, mini düzenek, ilk deneyler | Proje planı, ilk bulgular |
| Aralık 2026 ✓ | τ²-bench'e geçiş, Türkçe dil paketleri, 20 görevlik pilot; literatür düzenek incelemesi; 278 görevlik, üç alanlı, sekiz kademeli ana düzenek (`turkce_ajan/`) | Pilot sonuçları, ana düzenek |
| Ocak 2027 | **Sağlam değerlendirme düzeneği** (betikler hazır: `uhem/`): UHeM kurulumu, simülatör seçimi, boş ajan tabanı, görev çözülebilirlik denetimi, İngilizce kalibrasyon; τ-bench-LILT Türkçe perakende verisi için izin başvurusu; ara rapor | Çalışan UHeM düzeneği, ara rapor |
| Şubat–Mart 2027 | 60–80 görevlik Türkçe set, elle doğrulama; bölgesel Türkçe veritabanı (LanguageFactory) | Etiketli Türkçe görev seti |
| Nisan 2027 | Ana deneyler: 4–6 model, tüm kademeler, ≥3 tekrar; büyük açık modeller UHeM'de | AS1 sonuçları |
| Mayıs 2027 | Hata çözümlemesi; ana deneylerin hata dağılımına göre normalleştirme katmanının tasarımı ve müdahale deneyleri (UHeM) | AS2 ve AS3 sonuçları |
| Haziran 2027 | Bitirme raporu ve sunum | Rapor, sunum; isteğe bağlı τ²-bench katkısı |

## 11. Depo yapısı

```
.
├── README.md
├── docs/
│   ├── benchmark_analizi.md       # literatürdeki ajan benchmarklarının yöntem çözümlemesi ve tasarım kararları
│   ├── tau_bench_lilt_denetimi.md # τ-bench-LILT Türkçe verisinin kapsam ve lisans denetimi
│   ├── pipeline_incelemesi.md     # literatürdeki benchmarkların düzenek mimarileri
│   ├── ana_duzenek.md             # ana deney düzeneği: kademeler, varlıklar, doğrulama, komutlar
│   ├── ilerleme_raporu.pdf        # danışmana sunulan ilerleme raporu
│   └── sunum/                     # durum ve yol haritası sunumu (PDF ve tek dosyalık HTML, 23 Aralık 2026)
├── turkce_ajan/                   # ANA DÜZENEK: python -m turkce_ajan {varlik,paket,kademeler,kos,ozet}
│   ├── kademeler.yaml             # K1–K7 tanımları (düzey + dil paketi), alanlar ve düzeyler
│   ├── gorevler/                  # retail.txt (114), airline.txt (50), telecom.txt (114)
│   ├── ceviri/retail_proje.json   # BabelArena'da olmayan 57 perakende görevinin proje çevirisi
│   ├── turkce_adlar.json, turkce_adlar.py  # K6/K7: Türkçe kişi adları, ad grupları, K4ad doğrulaması
│   ├── kaynak_kilidi.json         # BabelArena revizyonu ve SHA-256 değerleri
│   ├── duzeltmeler.json           # Türkçe varlık düzeltmeleri ve gerekçeleri
│   ├── varliklar.py, dogrulama.py # indir/düzelt/manifest; altın eylem, şema ve kimlik denetimi
│   ├── alanlar.py, paketler.py    # τ² kaydına <alan>_k1/k3/k4/k4ad; kademe dil paketleri
│   └── kos.py, ozet.py            # kademe koşusu (τ² run) ve kademe karşılaştırmaları
├── mini_pipeline/                 # küçük, bağımsız deney düzeneği (ilk aşama)
│   ├── mini_pipeline.py           # 6 görev × 3 biçim × 3 söyleyiş, 8 araç, durum tabanlı değerlendirme
│   ├── normallestirme.py          # AS3: Türkçe tarih/sayı normalleştirme katmanı + istem kuralları (ön prototip)
│   ├── test_normallestirme.py     # katmanın 36 düzenek + 15 ayrı ifade üzerinde sınanması
│   ├── analiz.py                  # başarı, otomatik hata türü, dil tutarlılığı, token; CSV çıktısı
│   ├── incele.py                  # kalan denemelerin konuşmalarını okunur biçimde gösterir
│   ├── sonuclar/                  # ham konuşma kayıtları (jsonl) ve analiz çıktıları
│   └── windows/                   # Windows için çift tıklamalı çalıştırma betikleri
├── tau2_turkce/                   # τ²-bench 2.0 için Türkçe çalışma
│   ├── paketler/tr, paketler/tr-x-zor   # Türkçe dil paketleri (pack.yaml + görev üst verisi)
│   ├── paket_uret.py              # paketleri üreten betik (ürün sözlüğü, kişilikler, yönergeler)
│   ├── kur.py                     # paketleri ve betikleri bir tau2-bench kopyasına yerleştirir
│   ├── pilot_20.json              # pilot görev seçimi ve gerekçesi
│   ├── tau2_analiz.py             # başarı, hata türü, konuşma uzunluğu, token, dil tutarlılığı
│   ├── persona_denetimi.py        # manipülasyon denetimi: müşteri mesajları koşula uyuyor mu?
│   ├── istatistik.py              # eşleştirilmiş fark, bootstrap güven aralığı, pass^k, boş ajan düzeltmesi
│   ├── sonuclar/                  # pilot ham kayıtları, analiz çıktıları, boş ajan tabanı
│   ├── onizleme/                  # müşteri ve ajana giden talimatların çevrimdışı önizlemesi
│   └── windows/                   # 1_kurulum, 2_deneme_tek_gorev, 3_pilot
└── uhem/                          # ana deney düzeneği: İTÜ UHeM, vLLM + SLURM (bkz. uhem/BENIOKU.md)
    ├── ayarlar.sh, modeller.tsv   # hesap/kuyruk/sürüm ayarları, aday modeller
    ├── kur.sh, model_indir.sh     # kurulum ve model indirme (giriş düğümünde)
    ├── gonder.sh                  # deneyi doğru kuyruk ve GPU sayısıyla gönderir
    ├── tau2_vllm.sbatch, ortak.sh # SLURM işi: vLLM sunucusu, ön sınama, koşular, analiz
    ├── arac_sinamasi.py           # sunucunun araç çağrısı ve Türkçe yanıt sınaması
    └── sahte_vllm.py              # GPU'suz sahte sunucu: boru sınaması ve boş ajan tabanı
```

## 12. Çalıştırma

### Mini düzenek

```bash
pip install litellm tenacity
cd mini_pipeline
python mini_pipeline.py --oracle                                   # görevlerin çözülebilirliğini doğrula
python mini_pipeline.py --model ollama_chat/qwen3:4b --out sonuc.jsonl            # tüm söyleyişler
python mini_pipeline.py --model ollama_chat/qwen3:4b --tek-ifade --trials 3       # ilk deneylerdeki düzen
python analiz.py sonuc.jsonl --kalanlar                            # başarı, hata türü, dil tutarlılığı
python test_normallestirme.py                                      # normalleştirme katmanının sınaması
python mini_pipeline.py --model ollama_chat/qwen3:4b-instruct --mudahale ikisi --out m.jsonl   # AS3
```

Model adı LiteLLM biçimindedir: `ollama_chat/<model>`, `groq/<model>`, `gemini/<model>` gibi. Ücretsiz API katmanlarının hız sınırları için `--bekle <saniye>` ve yarım kalan çalıştırmalar için `--devam` kullanılabilir.

### τ²-bench Türkçe paketleri

```bash
git clone https://github.com/sierra-research/tau2-bench.git
cd tau2-bench && git checkout ac0d50e8897c12788a52b16cf57cc1d148715637
uv sync --python 3.12
python ../tau2_turkce/kur.py .                 # paketleri ve betikleri yerleştir
uv run tau2 languages validate tr
uv run tau2 run --domain retail --language tr --task-ids 6 \
  --agent-llm ollama_chat/qwen3:4b-instruct --user-llm ollama_chat/qwen3:4b-instruct \
  --agent-llm-args '{"temperature": 0, "num_ctx": 16384}' \
  --user-llm-args '{"temperature": 0, "num_ctx": 16384}' \
  --communicate-scorer substring --max-steps 100 --save-to deneme_tr
uv run python turkce/tau2_analiz.py data/simulations/deneme_tr
```

Windows'ta `turkce/` klasöründeki `1_kurulum.bat`, `2_deneme_tek_gorev.bat` ve `3_pilot.bat` dosyaları sırasıyla çalıştırılabilir.

## 13. Kaynaklar

1. Yao, S. ve ark. (2024). [τ-bench: A Benchmark for Tool-Agent-User Interaction in Real-World Domains](https://arxiv.org/abs/2406.12045).
2. Barres, V. ve ark. (2025). [τ²-Bench: Evaluating Conversational Agents in a Dual-Control Environment](https://arxiv.org/abs/2506.07982). Kod: [sierra-research/tau2-bench](https://github.com/sierra-research/tau2-bench).
3. Ray, S. ve ark. (2026). [τ-Multilingual: Benchmarking Voice Agents Across Languages](https://arxiv.org/abs/2609.35820). Duyuru: [τ-i18n](https://sierra.ai/blog/tau-i18n).
4. Nguyen, M. C. ve ark. (2026). [SEATauBench: Progressively Adapting Tool-Agent-User Evaluation Into Low-Resource Southeast Asian Languages](https://arxiv.org/abs/2606.28715).
5. Luo, Z. ve ark. (2026). [Lost in Execution: On the Multilingual Robustness of Tool Calling in Large Language Models](https://arxiv.org/abs/2601.05366). ACL 2026.
6. Kuang, P. ve ark. (2026). [BabelArena: A Large-Scale Multilingual Benchmark for LLM Agents](https://arxiv.org/abs/2609.23490).
7. Toraman, C. ve ark. (2026). [TurkBench: A Benchmark for Evaluating Turkish Large Language Models](https://aclanthology.org/2026.sigturk-1.12/). SIGTURK 2026.
8. Er, Y. A. ve ark. (2026). [Cetvel: A Unified Benchmark for Evaluating Language Understanding, Generation and Cultural Capacity of LLMs for Turkish](https://aclanthology.org/2026.eacl-long.46/). EACL 2026.

---

`tau2_turkce/paketler/*/retail_tasks_*.json` ve `retail_metadata_*.json` dosyaları τ²-bench'in İngilizce perakende görevlerinin kopyasıdır ([MIT lisansı](https://github.com/sierra-research/tau2-bench/blob/main/LICENSE)).
