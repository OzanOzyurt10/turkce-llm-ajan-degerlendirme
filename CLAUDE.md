# Proje notları (Claude Code için)

Bu depo Ozan Özyurt'un İTÜ Bilgisayar Mühendisliği bitirme projesidir: **Türkçe Görevlerde Büyük Dil Modeli Ajanlarının Değerlendirilmesi ve İyileştirilmesi**. Danışman: Nizamettin Aydın, eş danışman: Fikret Sivrikaya. Kullanıcıyla Türkçe ve gündelik bir dille konuş.

## Nerede kaldık (23 Aralık 2026)

- README.md projenin tamamını anlatır: amaç, AS1–AS3, H1–H4, K1–K5 yerelleştirme kademeleri, bulgular, yol haritası.
- `docs/benchmark_analizi.md`: literatürdeki ajan benchmarklarının yöntem çözümlemesi ve ana düzeneğe aktarılan 11 karar (K1–K11).
- Önemli bulgu: τ-bench-LILT (arXiv 2611.07203) τ³-bench'i Türkçe dahil dört dile yerelleştirdi. Bu yüzden "ilk Türkçe" iddiası kullanılmaz. Katkı; açık modeller, kontrollü yerelleştirme basamakları, Türkçe güçlük katmanı, Türkçe hata sınıflaması, müdahaleler ve istatistiğe kaydırıldı.
- `uhem/`: İTÜ UHeM için vLLM + SLURM ana deney düzeneği. Sahte sunucuyla (`uhem/sahte_vllm.py`) uçtan uca sınandı. Gerçek UHeM'de henüz çalışmadı. `ayarlar.sh` içindeki hesap ve kuyruk adları doğrulanmalı.
- Pilot (qwen3:4b-instruct, 20 görev): en 2/20, tr 1/20, tr-x-zor 1/14 (6 görev kaldı; `tau2-bench\turkce\4_zor_devam.bat` ile devam ettirilebilir). Boş ajan 32 veritabanı görevinin 3'ünü (25, 50, 65) geçiyor; pilotta "başarılı" görev 50 bunlardan biri.
- Kullanıcının kararı: normalleştirme katmanı (AS3) erken; önce UHeM'de sağlam düzenek kurulacak, normalleştirme ana deneylerin hata dağılımına göre tasarlanacak.

## Sıradaki işler

1. İlerleme raporunu (Claude Docs, `docs/ilerleme_raporu.pdf`) benchmark analizi ve τ-bench-LILT bulgusuyla güncellemek.
2. τ-bench-LILT Türkçe verisinin (GitHub lilt/tau-bench-lilt, HF lilt-ai/tau-bench-lilt) kapsamını ve lisansını denetlemek; K4 (tam yerelleştirme) için kullanılabilir mi?
3. UHeM erişimi gelince: `uhem/BENIOKU.md` adımları, simülatör seçimi, boş ajan tabanı, çözülebilirlik denetimi, kalibrasyon.

## Kurallar

- Kullanıcının e-posta adresi gizlidir; depoya, commit'e ya da dış servislere yazılmaz. Commit e-postası: 215889477+OzanOzyurt10@users.noreply.github.com
- API anahtarları sohbete ya da depoya yazılmaz; betikler gizli girişle okur, ortam değişkeninde ya da `~/.config/turkce-ajan/` altında tutar.
- "HalletBench" adı kullanılmaz.
- Belgelerde ad "Ozan Özyurt", danışman "Nizamettin Aydın".
- Kullanıcının bilgisayarındaki proje klasörü: `C:\Users\Ozan\Desktop\Bitirme Çalışması` (tau2-bench kopyası ve pilot sonuçları orada).
