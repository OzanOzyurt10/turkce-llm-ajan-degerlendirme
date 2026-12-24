# Proje notları (Claude Code için)

Bu depo Ozan Özyurt'un İTÜ Bilgisayar Mühendisliği bitirme projesidir: **Türkçe Görevlerde Büyük Dil Modeli Ajanlarının Değerlendirilmesi ve İyileştirilmesi**. Danışman: Nizamettin Aydın, eş danışman: Fikret Sivrikaya. Kullanıcıyla Türkçe ve gündelik bir dille konuş.

## Nerede kaldık (23 Aralık 2026)

- README.md projenin tamamını anlatır: amaç, AS1–AS3, H1–H4, K1–K5 yerelleştirme kademeleri, bulgular, yol haritası.
- `docs/benchmark_analizi.md`: literatürdeki ajan benchmarklarının yöntem çözümlemesi ve ana düzeneğe aktarılan 11 karar (K1–K11).
- Önemli bulgu: τ-bench-LILT (arXiv 2611.07203) τ³-bench'i Türkçe dahil dört dile yerelleştirdi. Bu yüzden "ilk Türkçe" iddiası kullanılmaz. Katkı; açık modeller, kontrollü yerelleştirme basamakları, Türkçe güçlük katmanı, Türkçe hata sınıflaması, müdahaleler ve istatistiğe kaydırıldı.
- `uhem/`: İTÜ UHeM için vLLM + SLURM ana deney düzeneği. Sahte sunucuyla (`uhem/sahte_vllm.py`) uçtan uca sınandı. Gerçek UHeM'de henüz çalışmadı. `ayarlar.sh` içindeki hesap ve kuyruk adları doğrulanmalı.
- Pilot (qwen3:4b-instruct, 20 görev): en 2/20, tr 1/20, tr-x-zor 1/14 (6 görev kaldı; `tau2-bench\turkce\4_zor_devam.bat` ile devam ettirilebilir). Boş ajan 32 veritabanı görevinin 3'ünü (25, 50, 65) geçiyor; pilotta "başarılı" görev 50 bunlardan biri.
- τ-bench-LILT denetimi (`docs/tau_bench_lilt_denetimi.md`): Türkçe perakende verisi açık değil; açık Türkçe veri yalnızca bankacılık (97 görev, MIT, HF'de erişim kapılı, yeniden dağıtılamaz; indirilirse `lilt_veri/` altına, depoya girmez). LILT'in düzelttiği belirsiz perakende görevlerinden 66 ve 74 pilotta ve db32'de var (iptal nedeni eksik).
- İlerleme raporu (Claude Docs) 23 Aralık'ta güncellendi: yeni Bölüm 10 (τ-bench-LILT, katkı, K1–K11), "ilk Türkçe" iddiaları kaldırıldı; `docs/ilerleme_raporu.pdf` yeniden dışa aktarıldı.
- **Ana düzenek (`turkce_ajan/`, 23 Aralık):** Kullanıcı "dosyayı değil projeyi ilerlet", sonra "görevleri genişlet, literatüre girebilecek boyuta ulaşsın" dedi. Ayrıntı: `docs/ana_duzenek.md`.
  - Ölçek: 278 görev, üç alan.
    - Perakende 114: 57 BabelArena + 57 proje çevirisi (`ceviri/retail_proje.json`, Claude çevirisi, yazar gözden geçirmeli).
    - Havayolu 50.
    - Telekom 114: τ² base kümesi; 57 BabelArena + 57 "kardeş çevirisi", yani İngilizcesi aynı BabelArena görevinden alınan metin.
  - Kademeler: K1, K2, K2Z, K3, K4, K5, K6, K7 (`kademeler.yaml`). K6/K7 = K4/K5 + Türkçe kişi adları (`k4ad` düzeyi, yalnız perakende ve havayolu; `turkce_adlar.py/.json`).
  - Bulgu: τ² `fold_for_match` noktasız ı'yı katlamıyor ("Emre Akinci" ≠ "Emre Akıncı"). Ad grupları `ı` / `tr_harf` / `ascii` / `ad_yok`, K7'de görev içi karşıtlık için dengelendi.
  - Doğrulama: altın eylem, kimlik ve kişi adı denetimi, 278/278 tutarlı. K4ad, K4 son durumunun ad dönüşümüne eşit (164/164). BabelArena ad hataları düzeltildi: "Lei" → "Çelenk", "Ahmed" → "Ahmet"; bu 4 görev BabelArena Türkçesinde çözülemiyordu.
  - Kişilik cinsiyeti, τ²'nin vermediği perakende ve havayolu görevlerinde addan türetiliyor (τ²'nin verdiklerinde %100 uyumlu).
  - τ² koduna dokunulmaz. `alanlar.py` 11 alanı kaydeder, `kos.py` τ² `run`'ı çağırır (kayıt adı `<önek>__<alan>__<kademe>`).
  - Komutlar: `<tau2>/.venv/Scripts/python.exe -m turkce_ajan {varlik,paket,kademeler,kos,ozet}` (depo kökünden). UHeM: `gonder.sh --alanlar --kademeler --yargic`.
  - Boş ajan: havayolunun yarıya yakını reddetme görevi, bedava geçiliyor; `ozet --bos` ile ayrıca raporlanır.
- Kullanıcının kararı: normalleştirme katmanı (AS3) erken; önce UHeM'de sağlam düzenek kurulacak, normalleştirme ana deneylerin hata dağılımına göre tasarlanacak.

## Sıradaki işler

1. Kullanıcının gözden geçirmesi: `turkce_ajan/ceviri/retail_proje.json` (57 görev çevirisi) ve `turkce_adlar.json` (ad seçimi).
2. Ana düzenekte açık kararlar (`docs/ana_duzenek.md` Bölüm 10):
   - yargıç modeli ve Türkçe iddiaların elle denetimi (40 perakende görevi);
   - 242 çevrilmemiş seçenek değeri;
   - LILT'in düzelttiği 16 perakende görevi için düzeltmeli ve düzeltmesiz raporlama.
3. `tau2_analiz.py` ve `persona_denetimi.py`'yi yeni kayıt adlarıyla (`__<alan>__<kademe>`) sınamak; dil tutarlılığını GlotLID ile yeniden yazmak (LILT ayarı: tr eşiği 0,4).
4. **UHeM (24 Aralık 2026'da hesap onaylandı):** `uhem/YAPILACAKLAR.md` B bölümünü sırayla izle; DURAK noktalarında kullanıcıya sor. İlk adım: `bash uhem/on_kontrol.sh --gpu` (NVIDIA sürücüsü ≥ 580 mü, iş düğümleri internete çıkıyor mu).
5. İlerleme raporuna ana düzenek bölümü eklemek (kullanıcı isterse).

## Kurallar

- Kullanıcının e-posta adresi gizlidir; depoya, commit'e ya da dış servislere yazılmaz. Commit e-postası: 215889477+OzanOzyurt10@users.noreply.github.com
- API anahtarları sohbete ya da depoya yazılmaz; betikler gizli girişle okur, ortam değişkeninde ya da `~/.config/turkce-ajan/` altında tutar.
- "HalletBench" adı kullanılmaz.
- Belgelerde ad "Ozan Özyurt", danışman "Nizamettin Aydın".
- UHeM: proje ve kullanıcı adı yalnızca `uhem/ayarlar.yerel.sh` içinde (depoya girmez). Giriş düğümünde model sunulmaz, koşu yapılmaz; her şey SLURM işiyle. Kullanıcı onayı olmadan 1 GPU-günden büyük iş gönderilmez. Şifre ya da token sohbete yazılırsa kullanıcıyı uyar, tekrarlama.
- Kullanıcının bilgisayarındaki proje klasörü: `C:\Users\Ozan\Desktop\Bitirme Çalışması` (tau2-bench kopyası ve pilot sonuçları orada).
