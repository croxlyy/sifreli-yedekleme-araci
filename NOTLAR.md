# Notlar: ne denedim, ne yanlış gitti, nasıl düzelttim

## Geliştirme sırasında (yapay zekâ desteğiyle)
- Bozulma testi için ilk fikir, şifreli dosyada tek bir baytı değiştirmekti. Bu durumda hatayı SHA-256 değil Fernet yakaladı, çünkü Fernet şifreyi çözmeden önce kendi imzasını (HMAC) kontrol ediyor.
- Yani bu test SHA-256 kontrolünün çalıştığını göstermiyordu. Teste ikinci bir durum eklendi: bir yedeğin yerine başka bir geçerli yedek kondu. Fernet bunu kabul etti, farkı SHA-256 yakaladı.
- Anahtar yerine "abc" gibi geçersiz bir değer verilince program uzun bir ValueError dökümüyle kapandı. Anahtar okunurken biçimi kontrol edilip anlaşılır bir hata mesajı verildi.
- `anahtar` komutu ikinci kez çalıştırılınca eski anahtarın üzerine yazılması eski yedekleri açılamaz hale getirirdi. Bu yüzden `.env` varsa komut durup uyarı veriyor.
- İlk `.gitignore` dosyasında `yedek/` ve `geri_yuklenen/` klasörleri yoktu, sonradan eklendi.

## Kendi bilgisayarımda çalıştırırken
- Komutları ilk çalıştırdığımda altısı da "Python was not found" hatası verdi. Python 3.15.3 bilgisayarımda kuruluydu ama terminal onu `python` adıyla bulamıyordu.
- `python` yerine `py` yazınca sorun çözüldü. `cryptography` kütüphanesi zaten kuruluydu.
- Sonra beş komutun hepsi doğru sonuç verdi: üç dosya SAGLAM, üçü de geri yüklemede AYNI çıktı, bozulma testi geçti.
- Her çalıştırmada `outputs/` içindeki dosyalar yenileniyor. Teslim edeceğim çıktılar provada değişmesin diye klasörün bir kopyasını ayırdım.
