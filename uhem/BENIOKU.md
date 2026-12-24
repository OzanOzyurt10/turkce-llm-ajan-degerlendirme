# UHeM'de ana deney düzeneği

Bu klasör, τ²-bench Türkçe deneylerini İTÜ UHeM'de açık ağırlıklı modellerle çalıştırır. Tasarım kararlarının gerekçesi için [`docs/benchmark_analizi.md`](../docs/benchmark_analizi.md) dosyasına bakın.

## Ne yapar?

Her SLURM işi şu adımları izler:
1. Ajan modelini vLLM ile bir GPU düğümünde sunar.
2. İsteğe bağlı olarak müşteri simülatörü modelini aynı düğümde ikinci bir sunucuda açar.
3. Araç çağrısı ön sınamasını yapar (`arac_sinamasi.py`). Ayrıştırıcı yanlışsa ya da düşünce metni sızıyorsa iş saatler harcanmadan durur.
4. Seçilen alan ve kademelerde (üç alan, 278 görev; K1–K7, K6/K7 yalnız perakende ve havayolu) ana düzenekle (`python -m turkce_ajan kos`) τ²-bench koşularını yapar. Kademeler ve gerekçesi: [`docs/ana_duzenek.md`](../docs/ana_duzenek.md).
5. Kademe özetini (`turkce_ajan ozet`), analizi (`tau2_analiz.py`) ve persona denetimini (`persona_denetimi.py`) çıkarır.

> **Başlangıç sırası ve UHeM'e özgü notlar:** [`YAPILACAKLAR.md`](YAPILACAKLAR.md). Kurulumdan önce `bash uhem/on_kontrol.sh --gpu` çalıştırın.

## Kurulum (tek sefer, giriş düğümünde)

```bash
git clone https://github.com/OzanOzyurt10/turkce-llm-ajan-degerlendirme.git
cd turkce-llm-ajan-degerlendirme
echo 'export UHEM_HESAP=<proje_adı>' > uhem/ayarlar.yerel.sh   # depoya girmez
bash uhem/on_kontrol.sh --gpu        # sürücü, internet, kota denetimi
bash uhem/kur.sh                     # uv, tau2-bench (sabit sürüm), Türkçe varlıklar + doğrulama, kademe paketleri, vLLM
bash uhem/model_indir.sh gptoss-20b  # modeller giriş düğümünde indirilir
```

`ayarlar.sh` dosyasındaki kuyruk adları (`a100q`, `a100x4q`) ve CUDA modül adı UHeM kullanıcı notlarından alınmıştır. İlk girişte şu komutlarla doğrulayın:
- `spart` (kuyruklar),
- `module avail cuda` (modül adları),
- bir GPU işinde `nvidia-smi` (GPU belleği).

Özellikle `a100q` kuyruğundaki GPU'ların 40 GB mı 80 GB mı olduğu, `modeller.tsv` dosyasındaki GPU sayılarını belirler.

## Bir deney gönderme

```bash
# Kuru çalıştırma: yalnızca sbatch komutunu yazar
bash uhem/gonder.sh gptoss-20b --kuru

# Açık ajan + API müşteri simülatörü (tau2 varsayılanı GPT-4.1), bütün alan ve kademeler, yargıç = müşteri modeli, 3 tekrar
# (yaklaşık 6.000 konuşma; önce --alanlar retail --kademeler "K1" --tekrar 1 ile kalibrasyon önerilir)
bash uhem/gonder.sh gptoss-20b --kullanici api:gpt-4.1-2025-04-14 --alanlar "retail airline telecom" \
    --kademeler "K1 K2 K2Z K3 K4 K5 K6 K7" --yargic kullanici --tekrar 3 --deney ana1

# Tamamen yerel: ajan ve müşteri UHeM'de (4 GPU'lu düğüm)
bash uhem/gonder.sh gptoss-20b --kullanici vllm:qwen35-122b-a10b --deney yerel1
```

API kullanılan durumlarda (`--kullanici api:...` ya da `--yargic api:...`) OpenAI anahtarı depoya değil, `~/.config/turkce-ajan/openai_key` dosyasına yazılır (`chmod 600`). İş düğümlerinden internete çıkış olup olmadığı UHeM'de sınanmalıdır. Çıkış yoksa yalnızca yerel simülatör kullanılabilir.

## Dosyalar

| Dosya | Görev |
|---|---|
| `ayarlar.sh` | hesap, kuyruk, yol ve sürüm ayarları |
| `modeller.tsv` | aday modeller: GPU sayısı, tensör paralelliği, araç ve düşünce ayrıştırıcıları |
| `kur.sh`, `model_indir.sh` | kurulum ve model indirme |
| `on_kontrol.sh` | kurulumdan önce: glibc, internet, kota; `--gpu` ile sürücü ve iş düğümü interneti |
| `gonder.sh` | işi doğru kuyruk ve GPU sayısıyla gönderir (`--tau2-ek` ile kısa sınamalar) |
| `tau2_vllm.sbatch`, `ortak.sh` | işin kendisi |
| `arac_sinamasi.py` | vLLM sunucusunun araç çağrısı ve Türkçe yanıt sınaması |
| `sahte_vllm.py` | GPU gerektirmeyen sahte sunucu: düzeneğin borularını sınamak ve boş ajan tabanını ölçmek için |
| `gorevler_db32.txt` | pilotun 32 veritabanı görevi (eski mini düzenek; ana düzenek `turkce_ajan/gorevler/<alan>.txt` kullanır) |

## Yerelde doğrulama (GPU gerekmez)

Bu klasördeki iş, sahte sunucuyla bir dizüstünde baştan sona sınanmıştır: vLLM yerine `sahte_vllm.py` başlatıldı, 2 dil × 32 görev koşuldu, analiz ve persona denetimi çıktıları üretildi. Aynı sınama, hiçbir şey yapmayan ajanın 32 görevin 3'ünü (25, 50, 65) geçtiğini gösterdi. Bu görevler `istatistik.py --bos` ile ayrıca raporlanır.
