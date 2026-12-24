# UHeM'de başlangıç: yapılacaklar

UHeM öğrenci proje hesabı 24 Aralık 2026'da onaylandı. Bu liste iki bölümden oluşur:
- **A:** Ozan'ın bir kez elle yapacakları (yaklaşık 30 dakika).
- **B:** Claude Code'un UHeM'de sırayla yapacakları.

B bölümündeki **DURAK** noktalarında Claude Code durur, kullanıcıya rapor verir ve onay bekler.

Bilinen UHeM gerçekleri (UHeM wiki, Aralık 2026):
- **Bağlantı:** Bağlantı OpenVPN üzerinden kurulur. GPU işleri **altay** kümesinden (`altay.uhem.itu.edu.tr`, çözülmezse `10.128.2.40`) gönderilir.
- **Kuyruklar:**
  - `a100q`: 1 × A100 80 GB, 64 çekirdek, en fazla 10 gün.
  - `a100x4q`: 4 × A100 80 GB NVLink, en fazla 10 gün.
  - Düğümün tamamı ayrılır; çekirdek sayısı 64'ün katı istenir.
- **Giriş düğümü:** Giriş düğümünde iş çalıştırılmaz. Kurulum, indirme ve hafif analiz yapılabilir; model sunma ve koşular yalnızca SLURM işiyle yapılır.
- **Diskler:** Ortak disk `/ari/users/<kullanıcı>`. Her GPU düğümünde, iş bitince silinen yerel bir `/YEREL` diski vardır.
- **İşletim sistemi:** GPU düğümleri Rocky Linux 8.5'tir (glibc 2.28). Bu yüzden vLLM ≥ 0.22 kullanılır. Bu sürümler CUDA 13 ister, yani **NVIDIA sürücüsü ≥ 580** gerekir. Sürücü sürümü ilk iş olarak ölçülür (B1).

## A. Ozan'ın yapacakları (bir kez)

1. **Şifre.** Onay e-postasındaki şifreyi ilk girişte değiştir. Şifreyi hiçbir sohbete ya da dosyaya yazma.
2. **VPN.**
   - OpenVPN Community istemcisini kur (openvpn.net).
   - Onay e-postasındaki VPN bağlantısından `openvpn-uhem-config.ovpn` dosyasını indir ve OpenVPN'e yükle.
   - UHeM kullanıcı adın ve sistem şifrenle bağlan. "IP değişmedi" uyarısı zararsızdır.
3. **SSH.** PowerShell'de: `ssh <kullanıcı_adı>@altay.uhem.itu.edu.tr`
4. **tmux.** Bağlantı kopsa da işler sürsün diye: `tmux new -s claude`. Sonra yeniden bağlanmak için `tmux attach -t claude`.
5. **Depo ve proje adı.**
   ```bash
   git clone https://github.com/OzanOzyurt10/turkce-llm-ajan-degerlendirme.git
   cd turkce-llm-ajan-degerlendirme
   echo 'export UHEM_HESAP=<proje_adı>' > uhem/ayarlar.yerel.sh   # depoya girmez (.gitignore)
   bash uhem/on_kontrol.sh
   ```
   `on_kontrol.sh` sonunda "KARARLAR" bölümünü yazar. `api.anthropic.com` erişilemiyorsa Claude Code UHeM'de çalışamaz. O durumda Claude Code kendi bilgisayarında kalır ve komutlar elle verilir.
6. **Claude Code.**
   ```bash
   curl -fsSL https://claude.ai/install.sh | bash
   claude
   ```
   Giriş için ekrana çıkan bağlantıyı kendi bilgisayarındaki tarayıcıda aç, verdiği kodu terminale yapıştır.
7. **İlk mesaj:** "uhem/YAPILACAKLAR.md'deki B bölümünü sırayla yap, DURAK noktalarında bana sor."

Paylaşılan bir kümede çalışıldığı için izin atlama (bypass) modu önerilmez. Sık tekrarlanan güvenli komutlara (`squeue`, `git status` gibi) izin isterken "her zaman izin ver" seçilebilir.

## B. Claude Code'un yapacakları (sırayla)

**B1. GPU ön kontrolü.**
- Komut: `bash uhem/on_kontrol.sh --gpu`. `a100q`'da 10 dakikalık bir iş açar.
- Ölçtükleri: GPU modeli ve belleği, NVIDIA sürücü sürümü, iş düğümlerinin internete çıkıp çıkamadığı.
- **DURAK:**
  - Sürücü < 580 ise vLLM kurulamaz. Seçenekler kullanıcıya sunulur: UHeM'e sürücü sorusu ya da Apptainer ile CUDA 12 konteyneri.
  - İş düğümleri internete çıkamıyorsa `--kullanici api:...` ve `--yargic api:...` kullanılamaz; simülatör ve yargıç UHeM'de sunulmalıdır.

**B2. Kurulum.**
- Komut: `bash uhem/kur.sh` (giriş düğümünde). Kurdukları: uv, tau2-bench (sabit commit), Türkçe varlıklar ve kademe paketleri, vLLM ortamı.
- BabelArena verisi Hugging Face'te erişim izni isterse, Ozan `hf auth login` komutunu kendisi çalıştırır. Token sohbete yazılmaz.

**B3. İlk model.**
- Komut: `bash uhem/model_indir.sh gptoss-20b` (yaklaşık 16 GB).
- Önce disk kotası `projelerim` ve `df -h /ari/users/$USER` ile denetlenir.

**B4. Duman sınaması (en fazla 2 saat).**
```bash
bash uhem/gonder.sh gptoss-20b --kullanici ayni --yargic kullanici --alanlar retail --kademeler K1 \
    --tekrar 1 --tau2-ek "--num-tasks 5" --sure 0-02:00:00 --deney duman1
```
- Denetlenecekler:
  - araç çağrısı ön sınaması (`arac_sinamasi_*.txt`),
  - vLLM günlüğü,
  - `turkce_ajan ozet` çıktısı,
  - konuşmaların İngilizce olması (K1).
- Sorun varsa düzeltilir ve depoya gönderilir.

**B5. Boş ajan tabanı.** Hiçbir şey yapmayan ajanın geçtiği görevler `ozet --bos` için gereklidir. GPU gerekmez. Kullanıcının bilgisayarında üretilmiş kayıtlar varsa onlar taşınır, yoksa sahte sunucuyla kısa bir işte üretilir.

**B6. Müşteri simülatörü seçimi.**
- Adaylar:
  - `gptoss-120b` (1 GPU),
  - `qwen35-122b-a10b` (4 GPU),
  - iş düğümleri internete çıkabiliyorsa bir API modeli.
- Deney: Her aday, aynı ajanla perakende K1, K4 ve K5 kademelerinde 10'ar görevde denenir.
- Ölçütler: persona denetimi (`tau2_turkce/persona_denetimi.py`), simülatör kaynaklı hata sayısı ve elle okunan 20 konuşma.
- Kısıt: Ajan ile simülatör aynı düğümde 4 GPU'yu aşamaz. `qwen35-122b-a10b` simülatör olacaksa simülatörü ayrı bir işte sunan bir yapı gerekir; bu henüz yazılmadı.
- **DURAK:** Seçim gerekçesiyle kullanıcıya sunulur ve `docs/ana_duzenek.md`'ye işlenir.

**B7. Kalibrasyon.**
- Bir güçlü ajanla (`gptoss-120b` ya da `qwen35-27b`) K1 perakendenin tamamı 1 tekrarla koşulur.
- Sonuç, yayımlanmış İngilizce sonuçlarla karşılaştırılır.
- Çok düşükse ana matrise geçilmez: önce ayrıştırıcı, sohbet şablonu ve simülatör denetlenir.

**B8. DURAK: Ana matris planı.**
- `projelerim` ile kalan kredi okunur.
- Model × alan × kademe × 3 tekrar için GPU-saat tahmini çıkarılır.
- Plan kullanıcıya sunulur. **Onay gelmeden 1 GPU-günden büyük iş gönderilmez.**

## Kurallar

- Şifre, VPN bilgisi, Hugging Face ve OpenAI anahtarları sohbete ya da depoya yazılmaz.
- OpenAI anahtarı gerekirse `~/.config/turkce-ajan/openai_key` dosyasına (`chmod 600`) kullanıcının kendisi yazar.
- Proje adı ve kullanıcı adı yalnızca `uhem/ayarlar.yerel.sh` dosyasında durur.
- Giriş düğümünde model sunulmaz, koşu yapılmaz. Bunlar `gonder.sh` ya da `srun` ile iş olarak verilir.
- Her adımın sonucu kısa bir notla `docs/ana_duzenek.md` "Sınama durumu" bölümüne eklenir ve depoya gönderilir.
