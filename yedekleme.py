"""Şifreleme ve Yedekleme Aracı

Kullanım:
  python yedekleme.py anahtar      -> şifreleme anahtarı üretir (.env)
  python yedekleme.py yedekle      -> ornek_veri klasörünü şifreleyip yedekler
  python yedekleme.py dogrula      -> yedek bozulmuş mu, kontrol eder
  python yedekleme.py geri-yukle   -> yedeği açar ve dosyaların aynı olduğunu doğrular
  python yedekleme.py test         -> yedeği bilerek bozar, aracın uyarı verdiğini gösterir
"""
import hashlib
import json
import os
import shutil
import sys
import tempfile
from datetime import datetime
from pathlib import Path

from cryptography.fernet import Fernet, InvalidToken

KAYNAK = Path("ornek_veri")        # yedeklenecek klasör
YEDEK = Path("yedek")              # şifreli dosyaların yazıldığı klasör
GERI = Path("geri_yuklenen")       # geri yüklenen dosyalar
CIKTI = Path("outputs")            # manifesto ve raporlar
MANIFESTO = CIKTI / "manifest.json"
ENV_DOSYASI = Path(".env")
ENV_ADI = "YEDEK_ANAHTARI"


# ---------- Yardımcı fonksiyonlar ----------
def sha256(veri):
    """Verilen baytların SHA-256 özetini 64 karakterlik metin olarak döndürür."""
    return hashlib.sha256(veri).hexdigest()


def json_yaz(yol, icerik):
    yol.parent.mkdir(parents=True, exist_ok=True)
    yol.write_text(json.dumps(icerik, ensure_ascii=False, indent=2), encoding="utf-8")


def json_oku(yol):
    if not yol.exists():
        sys.exit(f"HATA: {yol} bulunamadı. Önce 'yedekle' komutunu çalıştırın.")
    return json.loads(yol.read_text(encoding="utf-8"))


# ---------- Anahtar ----------
def anahtar_uret():
    """Yeni anahtar üretir. Eskisi varsa üzerine yazmaz: eski yedekler açılamaz olurdu."""
    if ENV_DOSYASI.exists():
        sys.exit("HATA: .env zaten var. Üzerine yazılırsa eski yedekler açılamaz.")
    ENV_DOSYASI.write_text(f"{ENV_ADI}={Fernet.generate_key().decode()}\n", encoding="utf-8")
    print("Anahtar .env dosyasına yazıldı. Bu dosyayı GitHub'a yüklemeyin.")


def anahtar_oku():
    """Anahtarı önce ortam değişkeninde, yoksa .env dosyasında arar."""
    anahtar = os.environ.get(ENV_ADI)
    if not anahtar and ENV_DOSYASI.exists():
        for satir in ENV_DOSYASI.read_text(encoding="utf-8").splitlines():
            if satir.startswith(ENV_ADI + "="):
                anahtar = satir.split("=", 1)[1].strip()
    if not anahtar:
        sys.exit("HATA: Anahtar yok. Önce 'python yedekleme.py anahtar' çalıştırın.")
    try:
        Fernet(anahtar)                # biçimi yanlışsa burada ValueError oluşur
    except ValueError:
        sys.exit("HATA: Anahtar geçersiz. .env dosyasını kontrol edin.")
    return anahtar


# ---------- Ana işlemler ----------
def yedekle(kaynak, yedek, manifesto, anahtar):
    """Her dosyanın özetini alır, dosyayı şifreler ve bilgilerini manifestoya yazar."""
    fernet = Fernet(anahtar)
    kayitlar = []
    for yol in sorted(kaynak.rglob("*")):
        if not yol.is_file():
            continue
        ad = yol.relative_to(kaynak).as_posix()
        veri = yol.read_bytes()
        hedef = yedek / (ad + ".enc")
        hedef.parent.mkdir(parents=True, exist_ok=True)
        hedef.write_bytes(fernet.encrypt(veri))
        kayitlar.append({
            "dosya": ad,
            "sha256": sha256(veri),
            "tarih": datetime.now().isoformat(timespec="seconds"),
            "boyut": len(veri),
        })
    json_yaz(manifesto, kayitlar)
    return kayitlar


def dosya_coz(kayit, yedek, fernet):
    """Bir yedeği çözer ve (durum, veri) döndürür. Durum 'SAGLAM' değilse veri None olur."""
    yol = yedek / (kayit["dosya"] + ".enc")
    if not yol.exists():
        return "EKSIK: yedek dosyası yok", None
    try:
        veri = fernet.decrypt(yol.read_bytes())
    except InvalidToken:
        return "BOZUK: şifre çözülemedi (dosya değişmiş veya anahtar yanlış)", None
    if sha256(veri) != kayit["sha256"]:
        return "BOZUK: SHA-256 manifestodakiyle uyuşmuyor", None
    return "SAGLAM", veri


def dogrula(yedek, manifesto, anahtar):
    """Manifestodaki her dosyayı kontrol eder, {dosya: durum} sözlüğü döndürür."""
    fernet = Fernet(anahtar)
    return {k["dosya"]: dosya_coz(k, yedek, fernet)[0] for k in json_oku(manifesto)}


def geri_yukle(yedek, manifesto, hedef, anahtar):
    """Sağlam dosyaları geri yazar, sonra diskten tekrar okuyup özeti karşılaştırır."""
    fernet = Fernet(anahtar)
    sonuc = {}
    for kayit in json_oku(manifesto):
        durum, veri = dosya_coz(kayit, yedek, fernet)
        if veri is not None:
            yol = hedef / kayit["dosya"]
            yol.parent.mkdir(parents=True, exist_ok=True)
            yol.write_bytes(veri)
            ayni = sha256(yol.read_bytes()) == kayit["sha256"]
            durum = "AYNI" if ayni else "FARKLI: geri yüklenen dosya orijinalle aynı değil"
        sonuc[kayit["dosya"]] = durum
    return sonuc


# ---------- Bozulma testi ----------
def bozulma_testi():
    """Geçici bir klasörde yedek alır, yedeği üç şekilde bozar ve uyarı gelmesini bekler."""
    with tempfile.TemporaryDirectory() as gecici:
        kok = Path(gecici)
        kaynak, yedek, manifesto = kok / "kaynak", kok / "yedek", kok / "manifest.json"
        kaynak.mkdir()
        for ad in ["a.txt", "b.txt", "c.txt", "d.txt"]:
            (kaynak / ad).write_text(f"{ad} dosyasının içeriği", encoding="utf-8")
        anahtar = Fernet.generate_key()
        yedekle(kaynak, yedek, manifesto, anahtar)
        once = dogrula(yedek, manifesto, anahtar)

        # 1) a.txt: şifreli dosyanın ortasındaki tek baytı değiştir
        icerik = bytearray((yedek / "a.txt.enc").read_bytes())
        orta = len(icerik) // 2
        icerik[orta] = ord("A") if icerik[orta] != ord("A") else ord("B")
        (yedek / "a.txt.enc").write_bytes(icerik)
        # 2) b.txt: yerine başka bir geçerli yedeği (d.txt) koy
        shutil.copy(yedek / "d.txt.enc", yedek / "b.txt.enc")
        # 3) c.txt: yedeği sil
        (yedek / "c.txt.enc").unlink()

        sonra = dogrula(yedek, manifesto, anahtar)

    beklenen = {"a.txt": "BOZUK: şifre", "b.txt": "BOZUK: SHA-256", "c.txt": "EKSIK", "d.txt": "SAGLAM"}
    gecti = (all(d == "SAGLAM" for d in once.values())
             and all(sonra[ad].startswith(b) for ad, b in beklenen.items()))
    return {"bozmadan_once": once, "bozduktan_sonra": sonra, "test_gecti": gecti}


# ---------- Komut satırı ----------
def sonucu_bildir(sonuc, rapor_yolu, iyi_durum):
    """Sonucu ekrana ve JSON'a yazar. Sorun varsa uyarı verip hata koduyla (1) çıkar."""
    for dosya, durum in sonuc.items():
        print(f"  {dosya}: {durum}")
    json_yaz(rapor_yolu, sonuc)
    sorunlu = [d for d in sonuc.values() if d != iyi_durum]
    if sorunlu:
        sys.exit(f"UYARI: {len(sorunlu)} dosyada sorun var!")
    print(f"Sorun yok: {len(sonuc)} dosyanın tamamı {iyi_durum}.")


def main():
    komut = sys.argv[1] if len(sys.argv) == 2 else ""
    if komut == "anahtar":
        anahtar_uret()
    elif komut == "yedekle":
        if not KAYNAK.is_dir():
            sys.exit(f"HATA: {KAYNAK} klasörü bulunamadı.")
        kayitlar = yedekle(KAYNAK, YEDEK, MANIFESTO, anahtar_oku())
        print(f"{len(kayitlar)} dosya yedeklendi. Manifesto: {MANIFESTO}")
    elif komut == "dogrula":
        sonucu_bildir(dogrula(YEDEK, MANIFESTO, anahtar_oku()), CIKTI / "dogrulama.json", "SAGLAM")
    elif komut == "geri-yukle":
        sonuc = geri_yukle(YEDEK, MANIFESTO, GERI, anahtar_oku())
        sonucu_bildir(sonuc, CIKTI / "geri_yukleme.json", "AYNI")
    elif komut == "test":
        sonuc = bozulma_testi()
        json_yaz(CIKTI / "bozulma_testi.json", sonuc)
        for dosya, durum in sonuc["bozduktan_sonra"].items():
            print(f"  {dosya}: {durum}")
        print("TEST GEÇTİ" if sonuc["test_gecti"] else "TEST KALDI")
        sys.exit(0 if sonuc["test_gecti"] else 1)
    else:
        print(__doc__)


if __name__ == "__main__":
    main()
