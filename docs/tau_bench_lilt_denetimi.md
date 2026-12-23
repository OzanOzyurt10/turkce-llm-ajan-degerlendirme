# τ-bench-LILT Türkçe verisi: kapsam ve lisans denetimi

*Denetim tarihi: 23 Aralık 2026. Bakılan kaynaklar: GitHub [lilt/tau-bench-lilt](https://github.com/lilt/tau-bench-lilt) (son push 11 Kasım 2026) ve Hugging Face [lilt-ai/tau-bench-lilt](https://huggingface.co/datasets/lilt-ai/tau-bench-lilt) (son güncelleme 6 Kasım 2026).*

**Sonuç:** τ-bench-LILT'in Türkçe **perakende** verisi yayımlanmamıştır. Bu yüzden tam yerelleştirme basamağı (K4) için doğrudan kullanılamaz. Açık olan tek Türkçe veri bankacılık alanıdır (97 görev). Perakende Türkçe verisi ancak LILT'ten izin istenerek alınabilir. Buna karşın depodaki iki açık parça hemen işe yarar: düzeltilmiş İngilizce perakende görevleri ve Türkçe kullanıcı simülatörü yönergesi.

## 1. Ne yayımlanmış?

Her alan için yalnızca bir dil, o da çoğunlukla yalnızca eğitim (train) bölümüyle yayımlanmıştır:

| Alan | Yayımlanan dil | Görev | Bölüm |
|---|---|---:|---|
| Havayolu | Almanca (de-DE) | 30 | yalnızca train |
| Perakende | Korece (ko-KR) | 74 | yalnızca train |
| Telekom | Farsça (fa-IR) | 74 | yalnızca train |
| Bankacılık | **Türkçe (tr-TR)** | 97 | bölüm yok, tamamı |

Makaledeki Türkçe perakende, havayolu ve telekom verileri ile bütün test bölümleri açık değildir. Veri kartı erişim için contact@lilt.com adresine yazılmasını söyler.

Türkçe bankacılık verisinde yalnızca `db.json` ve görev dosyaları (`tasks/task_*.json`) yerelleştirilmiştir. Bilgi tabanı belgeleri, politika ve araç tanımları İngilizce kalır. Makaledeki bankacılık sonuçları 97 görevden 20 görevlik bir örneklemle verilmiştir.

## 2. Lisans ve kullanım koşulları

- **Kod ve GitHub'daki veri:** MIT (telif: Sierra Research 2025, LILT 2026). Serbestçe kullanılabilir ve değiştirilebilir; lisans metni korunmalıdır.
- **Hugging Face verisi:** Lisansı MIT'dir, ama veri bir erişim kapısının (gated) arkasındadır. İndirmek için bir Hugging Face hesabıyla ad ve kurum bilgisi verilip şu koşul kabul edilir: *veri, erişim kapısı olmayan bir yerde yeniden dağıtılmayacak*. Amaç, verinin web taramalarına ve eğitim verisine sızmasını önlemektir.
- **Kanarya dizesi:** Verinin kopyaları LILT'in kanarya GUID'ini taşımalıdır.
- **Kaynak gösterme:** τ-bench-LILT ile birlikte τ-bench, τ²-bench ve τ-Knowledge makaleleri de kaynak gösterilmelidir.
- **Veri kaynakları:** Kişiler ve işlemler sentetiktir. Türkçe adlar TÜİK ad istatistiklerinden örneklenmiştir. Yer adları ve posta kodları GeoNames'ten alınmıştır (CC BY 4.0).

**Bu proje için anlamı:** Proje deposu herkese açıktır. Bu yüzden Hugging Face'ten indirilen Türkçe veri depoya **konmamalı**, `.gitignore` ile dışarıda tutulmalıdır. Sonuç tabloları ve kısa konuşma alıntıları ise sorun değildir. İzinle alınacak perakende verisi için de aynı kural geçerlidir; izin yazısının koşulları ayrıca okunmalıdır.

## 3. K4 (tam yerelleştirme) için seçenekler

| Seçenek | Ne gerekir | Artısı | Eksisi |
|---|---|---|---|
| A. LILT'ten Türkçe perakende verisini istemek | contact@lilt.com adresine akademik kullanım için e-posta | Ana dili Türkçe olanlarca hazırlanmış veri, makaleyle doğrudan karşılaştırma | Yanıt süresi belirsiz; test bölümü verilmeyebilir; depoya konamaz |
| B. Türkçe bankacılık verisini kullanmak | Hugging Face erişim koşulunu kabul etmek | Hemen erişilebilir, 97 görev, Türkçe | Başka alan: bilgi tabanı araması ve LLM hakem gerektirir; pilot ve 32 görevlik perakende düzeneği aktarılamaz |
| C. Türkçe perakende veritabanını kendimiz üretmek | LanguageFactory ya da kendi betiğimiz, ana dili Türkçe bir gözden geçiren | Tam denetim, açık yayımlanabilir | Haftalar sürer; çeviri hatası riski (GAIA-v2-LILT) |

**Öneri:** A'yı hemen başlatmak, yanıt gelene kadar C'yi küçük ölçekte (pilotun 20 görevi) sürdürmek. B, ana deneye ikinci bir alan eklenirse değerlendirilir; bilgi tabanı İngilizce kaldığı için ölçtüğü şey de perakende K4'ten farklıdır. A ya da B için başvuruyu ve koşulların kabulünü kullanıcının kendisi yapmalıdır.

## 4. Hemen kullanılabilecek açık parçalar

### 4.1 Düzeltilmiş İngilizce görevler: 66 ve 74 bizim kümemizde

LILT, τ³-bench v1.0.1'in havayolu ve perakende görevlerinde 19 görevi bozuk ya da belirsiz bulmuş ve düzeltmiştir (`data/tau2/localized/en-US/`, GitHub'da, MIT). Yerel τ²-bench 2.0.0 kopyamızın 114 perakende görevi, LILT'in temel aldığı sürümle birebir aynıdır. Değerlendirme ölçütleri düzeltilmiş sürümle de aynıdır; LILT yalnızca kullanıcı talimatlarını değiştirmiştir.

Düzeltilen 16 perakende görevi şunlardır: 30, 31, 32, 38, 41, 54, 55, 66, 69, 70, 74, 81, 95, 103, 104, 108. Bunlardan **66 ve 74 hem pilotun 20 görevinde hem de `uhem/gorevler_db32.txt` kümesinde** bulunur. İkisinde de eklenen cümle aynıdır:

> If the agent asks for a cancellation reason, you say it is no longer needed.

Özgün talimatta iptal nedeni yazmadığı için simülatör nedeni uydurabilir ve görev, ajanın hatası olmadan kalabilir.

**Öneri:** Ana deneyde 66 ve 74'ün kullanıcı talimatına bu cümle eklenir (hem `en` hem de Türkçe paketlerde, Türkçe karşılığıyla). Yayımlanmış τ²-bench sonuçlarıyla kalibrasyon için özgün görevler kullanılır. Sonuçlar bu iki görev dahil ve hariç verilir (K1'deki boş ajan görevleri gibi).

### 4.2 Türkçe kullanıcı simülatörü yönergesi ve dil denetimi

- `user_simulator/language_instructions/tr-TR.md`: Simülatörden yalnızca Türkçe yazmasını ister, özel bitiş belirteçlerinin (`###STOP###` vb.) tek başına bir mesajda gönderilmesini şart koşar, ayrıntı uydurmayı ve sorulmadan bilgi vermeyi yasaklar. Pilotta küçük simülatörün sipariş numarası uydurması ve döngüye girmesi bu kuralların değerini gösterir. Paketlerimizin müşteri yönergesi bu kurallarla karşılaştırılmalıdır (K4 kararı).
- `language_presets.json`: Türkçe için GlotLID dil tespiti eşiği 0,4 ve sabit bir Türkçe ilk ajan mesajı ("Merhaba, size bugün nasıl yardımcı olabilirim?"). Dil tutarlılığı ölçütümüz (K6) şu an basit bir sayımdır; GlotLID'e geçmek ölçütü LILT'inkiyle karşılaştırılabilir kılar.

## 5. Yapılacaklar

- [ ] Kullanıcı: contact@lilt.com adresine Türkçe perakende verisi için akademik kullanım isteği (seçenek A).
- [ ] Kullanıcı: Gerekirse Hugging Face erişim koşulunu kabul etmek (seçenek B).
- [x] `.gitignore`'a LILT verisinin konacağı klasörü eklemek: `lilt_veri/`.
- [ ] 66 ve 74 için talimat düzeltmesini paket üreticisine ve UHeM koşusuna seçenek olarak eklemek.
- [ ] `tau2_analiz.py` dil tutarlılığı ölçütünü GlotLID ile yeniden yazmak.
