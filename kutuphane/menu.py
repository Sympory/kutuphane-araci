"""Etkileşimli menü: seçenek göster → işlem yap → tekrar sor döngüsü.

Menü iş mantığı içermez; hesabı cekirdek, metni rapor modülü üretir.
Menünün işi kullanıcıdan girdi almak ve sonucu ekrana basmaktır.
"""

from datetime import date
from pathlib import Path

from kutuphane.model import Kutuphane
from kutuphane.rapor import (
    arama_metni,
    istatistik_metni,
    json_rapor,
    json_yaz,
    metin_rapor,
    uye_ceza_metni,
)

SECENEKLER = """
===== Kütüphane Menüsü =====
1) Geciken ödünçleri listele
2) Üye cezası sorgula
3) JSON rapor kaydet
4) İstatistik
5) Kitap ara
0) Çıkış"""


def uye_cezasi_sor(kutuphane: Kutuphane, bugun: date) -> None:
    """Üye ID'si sorar ve o üyenin toplam cezasını yazar."""
    uye_id = input("Üye ID (örn. U01): ").strip().upper()
    if kutuphane.uye_biliniyor_mu(uye_id):
        print(uye_ceza_metni(kutuphane, uye_id, bugun))
    else:
        print(f"'{uye_id}' adlı bir üye bulunamadı.")


def json_kaydet(kutuphane: Kutuphane, bugun: date) -> None:
    """Dosya adı sorar (boşsa rapor.json) ve JSON raporu oraya yazar."""
    dosya = Path(input("Dosya adı [rapor.json]: ").strip() or "rapor.json")
    try:
        json_yaz(json_rapor(kutuphane, bugun), dosya)
    except OSError as hata:
        print(f"Dosya yazılamadı: {hata}")
        return
    print(f"JSON rapor yazıldı: {dosya}")


def kitap_ara_sor(kutuphane: Kutuphane, bugun: date) -> None:
    """Aranacak metni sorar; boş değilse eşleşen kitapları yazar."""
    aranan = input("Kitap adında aranacak metin: ").strip()
    if not aranan:
        print("Boş arama yapılamaz.")
        return
    print(arama_metni(kutuphane, aranan, bugun))


def menu_calistir(kutuphane: Kutuphane, bugun: date) -> int:
    """Kullanıcı 0 girene kadar menüyü gösterir; çıkış kodu olarak 0 döndürür.

    Ctrl+C (KeyboardInterrupt) ve girdinin bitmesi (EOFError) de düzgün çıkış sayılır.
    """
    try:
        while True:
            print(SECENEKLER)
            secim = input("Seçiminiz: ").strip()
            if secim == "0":
                print("Güle güle.")
                return 0
            elif secim == "1":
                print(metin_rapor(kutuphane, bugun))
            elif secim == "2":
                uye_cezasi_sor(kutuphane, bugun)
            elif secim == "3":
                json_kaydet(kutuphane, bugun)
            elif secim == "4":
                print(istatistik_metni(kutuphane, bugun))
            elif secim == "5":
                kitap_ara_sor(kutuphane, bugun)
            else:
                print(f"Geçersiz seçim: '{secim}'. Lütfen 0-5 arası bir sayı girin.")
    except (KeyboardInterrupt, EOFError):
        print("\nÇıkılıyor.")
        return 0
