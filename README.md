# Şifreleme ve Yedekleme Aracı

## Problem
Yedek almak tek başına yetmez. Yedek başkasının eline geçerse okunamamalı, bozulursa bu fark edilmeli ve geri yüklenen dosya orijinaliyle aynı olmalıdır. Bu araç bir klasördeki dosyaları Fernet ile şifreleyip yedekler, her dosyanın SHA-256 özetini bir JSON manifestosuna yazar, yedeği doğrular ve geri yüklenen dosyaların aynı olduğunu otomatik kontrol eder.

## Veri kaynağı
Veriler bu proje için hazırlanmış sahte dosyalardır, gerçek kişi verisi yoktur: [ornek_veri](https://github.com/croxlyy/sifreli-yedekleme-araci/tree/main/ornek_veri)

## Çalıştırma
Python 3.9 veya üzeri gerekir.

```
pip install -r requirements.txt
python yedekleme.py anahtar
python yedekleme.py yedekle
python yedekleme.py dogrula
python yedekleme.py geri-yukle
python yedekleme.py test
```

Windows'ta `python` komutu bulunamazsa yerine `py` yazılır (ör. `py yedekleme.py yedekle`).

Anahtar `.env` dosyasına yazılır. Bu dosya `.gitignore` içindedir ve depoya yüklenmez. Anahtar istenirse `YEDEK_ANAHTARI` ortam değişkeniyle de verilebilir.

## Akış şeması
```mermaid
flowchart TD
  subgraph Y["1) Yedekleme"]
    A([Başla]) --> B["Anahtarı oku<br/>ortam değişkeni veya .env"]
    B --> C["Sıradaki dosyayı oku"]
    C --> D["SHA-256 özetini al"]
    D --> E["Fernet ile şifrele<br/>yedek/dosya.enc olarak yaz"]
    E --> F["Ad, hash, tarih, boyut<br/>bilgisini listeye ekle"]
    F --> G{"Dosya kaldı mı?"}
    G -- Evet --> C
    G -- Hayır --> H["outputs/manifest.json yaz"]
  end
  subgraph R["2) Doğrulama ve geri yükleme"]
    K["Manifestodan sıradaki kaydı al"] --> L{"Yedek dosyası var mı?"}
    L -- Evet --> M{"Şifre çözüldü mü?"}
    M -- Evet --> N{"SHA-256 manifestoyla aynı mı?"}
    N -- Evet --> O["SAĞLAM<br/>geri yüklemede: dosyayı yaz,<br/>hash'i tekrar karşılaştır"]
    L -- Hayır --> U["UYARI VER<br/>EKSİK / BOZUK"]
    M -- Hayır --> U
    N -- Hayır --> U
    O --> Q{"Kayıt kaldı mı?"}
    U --> Q
    Q -- Evet --> K
    Q -- Hayır --> S["Sonucu ekrana ve JSON raporuna yaz"]
    S --> Z([Bitir])
  end
```

## Sonuçlar

| Dosya | Boyut (bayt) | Doğrulama | Geri yükleme |
|---|---|---|---|
| ayarlar/uygulama.json | 65 | SAGLAM | AYNI |
| envanter.csv | 58 | SAGLAM | AYNI |
| notlar.txt | 101 | SAGLAM | AYNI |

**Bozulma testi** (`python yedekleme.py test`):

| Yedeğe yapılan | Aracın sonucu | Yakalayan kontrol |
|---|---|---|
| Tek bayt değiştirildi | BOZUK | Fernet (HMAC) |
| Yerine başka bir geçerli yedek kondu | BOZUK | SHA-256 |
| Yedek silindi | EKSIK | Dosya varlık kontrolü |
| Dokunulmadı | SAGLAM | - |

Program çıktıları `outputs/` klasöründedir: `manifest.json`, `dogrulama.json`, `geri_yukleme.json`, `bozulma_testi.json`.

## 3-2-1 kuralı açısından değerlendirme
Kural: verinin 3 kopyası olsun, 2 farklı ortamda dursun, 1 kopya başka bir yerde saklansın.

| Şart | Araç tek başına | Nasıl sağlanır |
|---|---|---|
| 3 kopya | Hayır (orijinal + 1 yedek = 2) | `yedek/` ve `outputs/manifest.json` bir yere daha kopyalanır |
| 2 farklı ortam | Hayır (aynı disk) | Kopyalardan biri harici diske alınır |
| 1 uzak kopya | Hayır | Bir kopya buluta yüklenir, dosyalar şifreli olduğu için içerik okunamaz |

Anahtar, yedeklerle aynı yerde tutulmamalıdır.

## Sınırlılıklar
1. Anahtar kaybolursa yedekler açılamaz, kurtarma yolu yoktur.
2. Dosyalar belleğe bütün olarak okunur, bu yüzden çok büyük dosyalar için uygun değildir.
3. Yalnızca son yedek tutulur, eski sürümlere dönülemez.
4. Manifesto şifreli veya imzalı değildir: dosya adları ve boyutları görünür, manifestoyu da değiştirebilen biri iki yedeğin yerini fark ettirmeden değiştirebilir.
