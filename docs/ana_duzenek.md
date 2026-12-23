# Ana deney düzeneği (`turkce_ajan`)

23 Aralık 2026. Mini düzeneğin (`mini_pipeline/`, 6 görev) ve 20 görevlik τ²-bench pilotunun yerini alan düzenek. Tasarımın literatürdeki dayanakları: [`pipeline_incelemesi.md`](pipeline_incelemesi.md).

## 1. Ölçek

| Alan | Görev | Türkçe görev metinlerinin kaynağı | K6/K7 |
|---|---:|---|---|
| Perakende (retail) | 114 (τ²'nin tamamı) | 57 BabelArena + 57 proje çevirisi | var |
| Havayolu (airline) | 50 (τ²'nin tamamı) | 50 BabelArena | var |
| Telekom (telecom) | 114 (τ² temel kümesi `base`) | 57 BabelArena + 57 kardeş çevirisi | yok (ad işlevsiz) |
| **Toplam** | **278** | | 164 görev |

Kademe × alan bileşimi: 6 kademe × 3 alan + 2 kademe × 2 alan = **22 koşu**. Bir model için, görev başına 3 denemeyle yaklaşık 5.000 konuşma eder (7 kademe: 278 × 6 + 164 × 2 = 1.996 görev-kademe, × 3 deneme = 5.988).

Karşılaştırma için: τ-bench-LILT dil başına bir alan (Türkçe yalnız bankacılık, 97 görev), BabelArena τ³ standart alt kümesi (Türkçe 57 + 50 + 57 = 164 görev, tek koşul) kullanır. Bu düzenek, aynı görevleri sekiz kontrollü koşulda ve tam τ² perakende/telekom kümeleriyle koşar.

## 2. Kademeler: neyi ölçer?

Ardışık kademeler arasında yalnızca bir etken değişir.

| Kademe | Müşteri | Araç açıklamaları | Veritabanı, politika, görev talimatı | Kişi adları | tau2 alanı | Dil paketi |
|---|---|---|---|---|---|---|
| K1 | İngilizce | İngilizce | İngilizce | İngilizce | `<alan>_k1` | `en-x-k` |
| K2 | Türkçe | İngilizce | İngilizce | İngilizce | `<alan>_k1` | `tr-x-k2` |
| K2Z | Gündelik, karaktersiz Türkçe | İngilizce | İngilizce | İngilizce | `<alan>_k1` | `tr-x-k2z` |
| K3 | İngilizce | **Türkçe** | İngilizce | İngilizce | `<alan>_k3` | `en-x-k` |
| K4 | Türkçe | Türkçe | **Türkçe** | İngilizce | `<alan>_k4` | `tr-x-k4` |
| K5 | Gündelik, karaktersiz Türkçe | Türkçe | Türkçe | İngilizce | `<alan>_k4` | `tr-x-k5` |
| K6 | Türkçe | Türkçe | Türkçe | **Türkçe** | `<alan>_k4ad` | `tr-x-k4` |
| K7 | Gündelik, karaktersiz Türkçe | Türkçe | Türkçe | **Türkçe** | `<alan>_k4ad` | `tr-x-k5` |

Raporlanan karşılaştırmalar (`ozet`, görev düzeyinde eşleşik, alan başına ve bütün alanlar birlikte):

| Çift | Ölçülen etken |
|---|---|
| K1 → K2 | müşteri dili |
| K1 → K3 | araç açıklamalarının dili |
| K2 → K4 | varlıkların (katalog, politika, araç, talimat) dili |
| K1 → K4 | tam yerelleştirme |
| K2 → K2Z, K4 → K5 | gündelik, Türkçe karaktersiz yazım (İngilizce ve Türkçe varlıklarla) |
| K4 → K6 | Türkçe kişi adları (doğru yazımla) |
| K5 → K7, K6 → K7 | Türkçe adlar × karaktersiz yazım; ad grubuna göre kırılımla (Bölüm 4) |

K1–K5, SEATauBench'in `english / l2_interaction / l2_tools / l2_domain` senaryolarına karşılık gelir. K2Z, K5, K6 ve K7 (Türkçe güçlük katmanı) bu projeye özgüdür.

## 3. Görevler ve Türkçe varlıklar

- **Kaynak:** BabelArena (Qwen, Apache-2.0) `tau3` Türkçe dosyaları: veritabanı, görevler, araç açıklamaları, politika (telekomda ek olarak teknik destek kılavuzu ve kullanıcı cihazı veritabanı). Sürüm, Hugging Face revizyonu `e8f095b…` ile sabittir. Her dosya SHA-256 ile doğrulanır (`turkce_ajan/kaynak_kilidi.json`). Veriler depoya konmaz; `veri/` altına indirilir.
- **Proje çevirisi (perakende, 57 görev):** BabelArena'nın çevirmediği 57 perakende görevi bu projede çevrildi (`turkce_ajan/ceviri/retail_proje.json`, Claude ile; yazarın gözden geçirmesi gerekiyor). Yalnız metin alanları çevrilir: talimat, arama nedeni, bilinen/bilinmeyen bilgi, doğal dil iddiaları. Eylemler, başlangıç durumu ve ölçütler kanonik görevden alınır. Kurallar BabelArena'nınkiyle aynıdır: "siz" hitabı, kimlikler ve tutarlar aynen, sözlük biçimli seçeneklerde anahtar İngilizce ve değer veritabanındaki biçimiyle. İddia sayısı kanonikle aynı olmazsa kurulum durur.
- **Kardeş çevirisi (telekom, 57 görev):** τ² telekom görevleri şablondan üretilir. BabelArena'nın çevirmediği 57 görevin her metin alanı, İngilizcesi birebir aynı olan bir BabelArena görevinde zaten çevrilmiştir. Bu görevlerin Türkçesi o "kardeş" görevden alınır, yeni çeviri yapılmaz. 56 görevin bütün alanlarını paylaşan bir kardeşi var; birinde alanlar ayrı ayrı eşlenir.
- **Çeviri kaynağı** her görev için `veri/k4/<alan>/ceviri_kaynagi.json` dosyasında tutulur (`babelarena`, `proje`, `babelarena_kardes`). `ozet` CSV'sinde `ceviri` sütunu olarak yer alır, böylece sonuçlar çevirmene göre ayrıştırılabilir.
- **Düzeltmeler** (`turkce_ajan/duzeltmeler.json`, gerekçeleriyle):
  - Perakendede 500 kullanıcıdan 60'ının adı sözcük anlamıyla çevrilmişti (Brown → Kahverengi), havayolunda 500 kullanıcının adresi çevrilmişti. Bunlar kanonik hallerine döndürüldü.
  - **Görev talimatlarında çevrilmiş kişi adları:** BabelArena 'Lei' adını Havaiceden 'çelenk' anlamıyla "Çelenk" (görev 74, 93, 95), 'Ahmed' soyadını "Ahmet" (görev 91) yapmıştı. Veritabanında bu adlarla kullanıcı olmadığı için müşteri kendini doğru tanıtsa bile ad ve posta koduyla doğrulama başarısız olurdu; yani bu dört görev BabelArena'nın Türkçe koşulunda çözülemiyordu. Düzeltildi.
  - Kimliğe ya da ada kesme işaretsiz yapışan ekler ayrıldı ("mei_kovacs_8020siniz", "Yusuf Rossisiniz", "John Smithsiniz").
  - 10 seçenek değerindeki dil bilgisi hatası düzeltildi ("AA pill" → "AA pil", "4 Fincanlar" → "4 Fincan"); veritabanında 182 yer değişti.
  - Telekom faturalarında yarı çevrilmiş 19 kalem açıklaması düzeltildi ("Veri Overage" → "Veri Aşımı").
  - BabelArena perakende kataloğundaki 302 seçenek değerinin 242'sini İngilizce bırakmış. Karşılaştırılabilirlik için bunlara dokunulmadı.

## 4. Türkçe güçlük katmanı: Türkçe kişi adları (K6, K7)

τ²'nin ad eşleştirmesi (`tau2.utils.text_match.fold_for_match`: NFD ayrıştırma, birleşen işaretleri atma, `casefold`) aksanları ve büyük/küçük harfi önemsemez. Ş, Ç, Ğ, Ö, Ü ve İ ayrıştırılabilen harflerdir; ASCII karşılıklarına inerler. Noktasız **ı** ise ayrışmayan ayrı bir harftir ve inmez:

| Veritabanında | Müşteri yazar | Sonuç |
|---|---|---|
| Emre Akıncı | Emre Akıncı | bulundu |
| Emre Akıncı | Emre Akinci | **User not found** |
| Mehmet Şahin | Mehmet Sahin | bulundu |
| Mehmet Bozkurt | Mehmet Bozkurt | bulundu |

Python `casefold` Türkçeye duyarlı olmadığı için "YILDIZ" de "Yıldız" ile eşleşmez. Türkçe karakter kullanmadan yazmak Türkçe sohbetlerde çok yaygındır (bkz. K2Z/K5). Bu yüzden Türkçe adlı bir müşteri, sırf yazım alışkanlığı yüzünden doğrulamada takılabilir. Görev yine çözülebilir kalır: ajan e-posta isteyebilir, adı Türkçe yazımıyla deneyebilir ya da müşteriye sorabilir.

**Yapım** (`turkce_ajan/turkce_adlar.py`, `turkce_adlar.json`):
- τ² perakende ve havayolu veritabanlarının ortak 30 adı ve 30 soyadı birebir Türkçe karşılıklarına eşlenir. Cinsiyet korunur. Chen ve Lei için iki cinsiyette de kullanılan Deniz ve Evren seçildi.
- Değişen yerler: veritabanındaki her `first_name`/`last_name` (kullanıcılar, kayıtlı yolcular, rezervasyon yolcuları); kimlik ve e-postalarda ASCII'ye katlanmış biçim (`yusuf_rossi_9620` → `riza_ilicak_9620`); görev talimatları, altın eylem argümanları ve iddialar. Politika ve araç açıklamaları K4 ile aynıdır.
- **Ad grupları** (görev başına): görevde işlevi olan adlara göre belirlenir. Bunlar altın eylem argümanlarındaki adlar ve, perakendede talimatta e-posta yoksa, ad + posta koduyla doğrulanacak müşterinin adıdır. Gruplar: `ı` (en az bir ad noktasız ı içerir), `tr_harf` (yalnız ş/ç/ğ/ö/ü/İ/I), `ascii`, `ad_yok` (e-postayla ya da kullanıcı kimliğiyle doğrulanan, yolcu adı geçmeyen görevler).
- Türkçe adların İngilizce adlara atanması, ad geçen görevlerin yaklaşık yarısı `ı` grubunda olacak biçimde dengelendi (tohum 1). Böylece K7'deki etki görev içi bir karşıtlıkla ölçülebilir: `ı` grubunda düşüş beklenir, `tr_harf` ve `ascii` gruplarında beklenmez.

| Alan | `ı` | `tr_harf` | `ascii` | `ad_yok` |
|---|---:|---:|---:|---:|
| Perakende | 44 | 24 | 20 | 26 |
| Havayolu | 6 | 5 | 0 | 39 |

`ozet`, K4 → K6, K5 → K7 ve K6 → K7 karşılaştırmalarını bu gruplara göre ayrıca raporlar.

## 5. Doğrulama (`varlik dogrula`)

Her kurulumda çalışır; sert hata varsa çıkış kodu 1'dir.

1. **Araç şemaları:** K3/K4 araçlarının parametre şemaları kanonikle aynı, açıklamaları çevrilmiş olmalı.
2. **Altın eylemler:** Her görevin altın eylemleri kanonik ve Türkçe ortamda yeniden oynatılır. Hangi adımın hata verdiği ve veritabanında (telekomda kullanıcı cihazında da) hangi alanların değiştiği iki tarafta aynı olmalıdır.
3. **Kimlikler:** Kanonik talimattaki sipariş, kullanıcı, ürün, rezervasyon, uçuş kimlikleri, telefon, e-posta, posta kodu ve tarihler Türkçe talimatta aynen bulunmalı ve kimliğe kesmesiz ek yapışmamalı.
4. **Kişi adları:** Veritabanındaki kişi adları Türkçe talimatta çevrilmeden ve eke yapışmadan geçmeli. ("Çelenk" ve "Ahmet" hataları bu denetimle bulundu.)
5. **K4ad:** Altın eylemler K4 ve K4ad ortamlarında oynatılır. Aynı adımlar hata vermeli ve K4'ün son veritabanı durumunun ad dönüşümü, K4ad'ın son durumuna birebir eşit olmalıdır.

Sonuç: perakende **114/114**, havayolu **50/50**, telekom **114/114** tutarlı; K4ad perakende **114/114**, havayolu **50/50**. Sert hata ve uyarı yok.

## 6. τ²-bench ile bağlantı

τ² kaynak koduna dokunulmaz. `turkce_ajan` aynı süreçte:

- 11 alanı τ² kaydına ekler: `{retail, airline, telecom}_{k1, k3, k4}` ve `{retail, airline}_k4ad`. Ortam hem koşuda hem puanlamada bu kurucularla kurulur; altın eylemler de aynı (Türkçe) veritabanında oynatılır.
- K3/K4/K4ad'da araçların davranışı aynıdır; yalnızca ajana giden açıklamalar Türkçedir. Araç işlevi sarılır ve docstring'i BabelArena çevirisiyle yeniden yazılır.
- Dil paketleri `canonical_scenario: false` ile bağlanır. Böylece τ²'nin kanonik İngilizce politikayı ve veritabanını dayatması engellenir.
- **Kişilik ataması:** τ² kişiliği görev kimliği ve tohumla seçer. Arayanın cinsiyeti biliniyorsa yalnız o cinsiyetteki kişilikler aday olur. τ² cinsiyeti 50'şer görev için verir. Perakende ve havayolunun kalan görevlerinde cinsiyet müşterinin adından türetilir. Türetme, τ²'nin cinsiyet verdiği bütün görevlerde τ² ile birebir aynı sonucu veriyor. Telekomda τ² cinsiyeti addan bağımsız dağıttığı için türetme yapılmaz. Aynı görev K4/K6'da ve K5/K7'de aynı kişilikle oynanır.
- τ²'nin alan adını `retail` diye aradığı üç yer eşlenir:
  - aktarma cümlesinin yerelleştirilmesi (K1/K3'te kanonik İngilizce cümle korunur),
  - simülatör istemindeki `Domain:` satırı,
  - tanılama için kimlik doğrulama araçları.
- Sonra τ²'nin kendi `run` komutu çağrılır. Koşucu, orkestratör, kullanıcı simülatörü ve puanlayıcı τ²'nindir.

Her koşu klasörüne `turkce_ajan_manifest.json` yazılır. İçinde kademe, alan, paket SHA-256, varlık manifesti, yargıç modeli, depo commit'i ve τ² komutu (anahtarsız) bulunur.

## 7. Puanlama

- **Ödül bileşenleri:**
  - Perakende: DB × NL_ASSERTION. 114 görevin 40'ında doğal dil iddiası var ve bunlar LLM yargıcıyla puanlanır.
  - Havayolu: DB × COMMUNICATE.
  - Telekom: ENV_ASSERTION (+ 20 görevde ACTION).
- τ²'nin varsayılan yargıcı gpt-5.4-mini'dir. `--yargic-llm` ile değiştirilir ve bütün kademelerde aynı tutulmalıdır.
- `communicate_info` alt-dize eşleşmesiyle puanlanır (`--communicate-scorer substring`).
- `ozet` her kademe için şunları verir: pass^1 (görev kümelemeli %95 GA), pass^k ve **yargıçsız** başarı (NL_ASSERTION dışındaki bütün bileşenler). Yargıçsız ölçüt, yargıcın dil yanlılığını denetlemekte kullanılır.
- **Boş ajan tabanı** (sahte sunucu; ajan bir okuma aracı çağırıp durur):

  | Alan | K1 | K4 | K6 |
  |---|---|---|---|
  | Perakende | 6/114 (%5,3) | 6/114 | 6/114 |
  | Havayolu | 23/50 (%46) | 23/50 | 23/50 |
  | Telekom | 0/114 | 0/114 | — |

  Bedava geçilen görevler kademeden bağımsızdır: perakende 10, 12, 25, 50, 57, 65; havayolu 23 reddetme görevi. Yargıçsız ölçütte perakendede 11 görev geçilir (veritabanını değiştirmeyip yalnız sözlü iddia bekleyen 5 görev daha).

  Havayolu görevlerinin yarıya yakını ajanın isteği **reddetmesini** bekler (veritabanı değişmez). Bu yüzden hiçbir şey yapmayan bir ajan bunları geçer. `ozet --bos <boş ajan koşuları>` bu görevleri çıkararak ikinci bir karşılaştırma verir. Havayolu sonuçları iki biçimde de raporlanmalıdır.

## 8. Komutlar

Bütün komutlar depo kökünden, tau2-bench ortamının Python'u ile çalıştırılır:

```bash
PY=<tau2-bench>/.venv/bin/python
$PY -m turkce_ajan varlik hepsi        # indir + düzelt + Türkçe adlar + doğrula (veri/k4/, veri/k4ad/)
$PY -m turkce_ajan paket               # 5 dil paketini tau2'ye yaz, 22 bileşimi tau2 yükleyicisiyle doğrula
$PY -m turkce_ajan kademeler           # kademe ve alan tablosu
$PY -m turkce_ajan kos --alan retail airline telecom --kademe hepsi --on-ek ana1__qwen35-27b \
    --yargic-llm <model> --yargic-llm-args '{...}' -- \
    --agent-llm <model> --agent-llm-args '{...}' --user-llm <model> --user-llm-args '{...}' \
    --communicate-scorer substring --num-trials 3 --max-steps 100 --max-concurrency 8 --auto-resume
$PY -m turkce_ajan ozet <tau2>/data/simulations/ana1__qwen35-27b__*__* --cikti ozet.csv \
    --bos <tau2>/data/simulations/bos__*
```

UHeM'de: `bash uhem/gonder.sh <ajan> --alanlar "retail airline telecom" --kademeler "K1 K2 K3 K4 K5 K6 K7" --yargic kullanici --tekrar 3` (bkz. `uhem/BENIOKU.md`).

## 9. Sınama durumu

- Sekiz kademe, üç alanda (22 bileşim) sahte OpenAI uyumlu sunucuyla (`uhem/sahte_vllm.py`) Windows'ta uçtan uca koşuldu. Kayıt, puanlama, manifest, özet, ad grubu kırılımı ve boş ajan süzgeci çalışıyor; telekomda K6/K7 atlanıyor.
- Ajana giden politika, araç açıklamaları, görev talimatı ve kişilik her kademede kayıtlardan denetlendi.
- Gerçek bir modelle henüz koşulmadı (UHeM erişimi bekleniyor).

## 10. Açık kararlar

1. **Yargıç modeli:** Müşteri simülatörüyle aynı model mi, ayrı bir güçlü model mi olacak? Yargıcın Türkçe iddiaları İngilizce iddialar kadar doğru puanlayıp puanlamadığı elle denetlenmeli; 40 perakende görevinden örneklem alınabilir.
2. **Proje çevirisinin gözden geçirilmesi:** 57 perakende görevinin çevirisi model yardımıyla yapıldı. Yazarın okuması ve gerekirse ikinci bir Türkçe okurun örneklem denetimi gerekiyor. Sonuçlar `ceviri` sütunuyla BabelArena çevirisinden ayrı da verilmeli.
3. **Katalog çevirisinin tamamlanması:** 242 İngilizce seçenek değeri. Bunlar çevrilirse K4 daha "tam" olur, ama BabelArena ile karşılaştırılabilirlik kaybolur.
4. **LILT düzeltmeleri:** LILT'in belirsiz bulup düzelttiği 16 perakende görevi artık tamamen kümede. Bunlar düzeltmeli ve düzeltmesiz raporlanmalı.
