"""Veri katmanı: CSV dosyalarını okur, satırları doğrular, bozuk satırları atlar ve sayar.

Karar 4-b: Her model için ayrı fonksiyon yerine tek bir genel `ayristir(satir, sema)`
fonksiyonu var. Şema, "sütun adı → o sütunun metnini doğru tipe çeviren fonksiyon"
sözlüğüdür. Sütun adları model sınıfının alan adlarıyla aynı olduğu için ayrıştırılan
sözlük doğrudan `Sinif(**alanlar)` ile nesneye dönüşür.

Karar 2-b: Kayıtlı olmayan üyeye/kitaba ait ödünç satırı atlanmaz; yüklenir ve
uyarı listesine yazılır.
"""

import csv
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path
from typing import Generic, TypeVar

from kutuphane.hatalar import BaslikHatasi, VeriDosyasiBulunamadi
from kutuphane.model import Kitap, Odunc, Uye

T = TypeVar("T")
Sema = dict[str, Callable[[str], object]]


def metin(deger: str) -> str:
    """Boş olmaması gereken metin alanını döndürür; boşsa ValueError."""
    if not deger:
        raise ValueError("boş bırakılamaz")
    return deger


def tarih(deger: str) -> date:
    """YYYY-MM-DD biçimindeki metni tarihe çevirir; geçersizse ValueError."""
    metin(deger)  # boşsa "boş bırakılamaz" hatası burada fırlar
    try:
        return date.fromisoformat(deger)
    except ValueError:
        raise ValueError("YYYY-AA-GG biçiminde geçerli bir tarih değil") from None


def bos_olabilir_tarih(deger: str) -> date | None:
    """Boş metni None'a, dolu metni tarihe çevirir (iade edilmemiş kitap için)."""
    if not deger:
        return None
    return tarih(deger)


def tam_sayi(deger: str) -> int:
    """Metni tam sayıya çevirir; boş veya sayı değilse ValueError."""
    metin(deger)  # boşsa "boş bırakılamaz" hatası burada fırlar
    try:
        return int(deger)
    except ValueError:
        raise ValueError("tam sayı değil") from None


UYE_SEMASI: Sema = {"uye_id": metin, "ad": metin, "soyad": metin, "eposta": metin}
KITAP_SEMASI: Sema = {"kitap_id": metin, "baslik": metin, "yazar": metin, "yil": tam_sayi}
ODUNC_SEMASI: Sema = {
    "odunc_id": metin,
    "uye_id": metin,
    "kitap_id": metin,
    "alis_tarihi": tarih,
    "iade_tarihi": bos_olabilir_tarih,
}


@dataclass
class YuklemeSonucu(Generic[T]):
    """Bir CSV dosyasından okunan geçerli kayıtlar ve atlanan satırların nedenleri."""

    kayitlar: list[T] = field(default_factory=list)
    atlama_nedenleri: list[str] = field(default_factory=list)

    @property
    def atlanan(self) -> int:
        """Atlanan satır sayısı (her atlanan satırın bir nedeni vardır)."""
        return len(self.atlama_nedenleri)


@dataclass
class Kutuphane:
    """Üç CSV dosyasından yüklenen bütün veri ve yükleme sırasındaki sorunlar."""

    uyeler: dict[str, Uye]
    kitaplar: dict[str, Kitap]
    oduncler: list[Odunc]
    atlananlar: dict[str, list[str]]  # dosya adı → atlanan satırların nedenleri
    uyarilar: list[str]  # Karar 2-b: yüklenen ama sahibi bulunamayan ödünçler


def ayristir(satir: dict[str | None, str | None], sema: Sema) -> dict[str, object]:
    """Bir CSV satırını şemaya göre doğrulayıp tipleri çevrilmiş sözlük döndürür.

    Eksik sütun, fazla sütun, boş zorunlu alan veya hatalı değerde ValueError fırlatır.
    """
    if None in satir:
        raise ValueError("fazla sütun var")
    alanlar: dict[str, object] = {}
    for sutun, donustur in sema.items():
        ham = satir.get(sutun)
        if ham is None:
            raise ValueError(f"'{sutun}' sütunu eksik")
        try:
            alanlar[sutun] = donustur(ham.strip())
        except ValueError as hata:
            raise ValueError(f"'{sutun}' geçersiz ('{ham}'): {hata}") from hata
    return alanlar


def csv_oku(yol: Path, sema: Sema, sinif: Callable[..., T]) -> YuklemeSonucu[T]:
    """CSV dosyasını okuyup her geçerli satırı `sinif` nesnesine çevirir.

    Dosya yoksa VeriDosyasiBulunamadi, başlık şemayla uyuşmazsa BaslikHatasi
    fırlatır. Bozuk satırlar programı durdurmaz: atlanır ve nedeni kaydedilir.
    """
    if not yol.is_file():
        raise VeriDosyasiBulunamadi(yol)
    sonuc: YuklemeSonucu[T] = YuklemeSonucu()
    # utf-8-sig: Excel'in dosya başına koyduğu BOM işaretini de temizler.
    with yol.open(encoding="utf-8-sig", newline="") as dosya:
        okuyucu = csv.DictReader(dosya)
        beklenen = list(sema)
        bulunan = list(okuyucu.fieldnames or [])
        if bulunan != beklenen:
            raise BaslikHatasi(yol, beklenen, bulunan)
        # Satır numarası 2'den başlar, çünkü 1. satır başlık.
        for satir_no, satir in enumerate(okuyucu, start=2):
            try:
                sonuc.kayitlar.append(sinif(**ayristir(satir, sema)))
            except ValueError as hata:
                sonuc.atlama_nedenleri.append(f"satır {satir_no}: {hata}")
    return sonuc


def sahipsiz_odunc_uyarilari(
    oduncler: list[Odunc], uyeler: dict[str, Uye], kitaplar: dict[str, Kitap]
) -> list[str]:
    """Kayıtlı olmayan üyeye veya kitaba ait ödünçler için uyarı metinleri üretir."""
    uyarilar: list[str] = []
    for odunc in oduncler:
        if odunc.uye_id not in uyeler:
            uyarilar.append(f"{odunc.odunc_id}: '{odunc.uye_id}' adlı üye kayıtlı değil")
        if odunc.kitap_id not in kitaplar:
            uyarilar.append(f"{odunc.odunc_id}: '{odunc.kitap_id}' adlı kitap kayıtlı değil")
    return uyarilar


def verileri_yukle(klasor: Path) -> Kutuphane:
    """Klasördeki uyeler.csv, kitaplar.csv ve odunc.csv dosyalarını birlikte yükler."""
    if not klasor.is_dir():
        raise VeriDosyasiBulunamadi(klasor)
    uye_sonucu = csv_oku(klasor / "uyeler.csv", UYE_SEMASI, Uye)
    kitap_sonucu = csv_oku(klasor / "kitaplar.csv", KITAP_SEMASI, Kitap)
    odunc_sonucu = csv_oku(klasor / "odunc.csv", ODUNC_SEMASI, Odunc)

    uyeler = {uye.uye_id: uye for uye in uye_sonucu.kayitlar}
    kitaplar = {kitap.kitap_id: kitap for kitap in kitap_sonucu.kayitlar}
    return Kutuphane(
        uyeler=uyeler,
        kitaplar=kitaplar,
        oduncler=odunc_sonucu.kayitlar,
        atlananlar={
            "uyeler.csv": uye_sonucu.atlama_nedenleri,
            "kitaplar.csv": kitap_sonucu.atlama_nedenleri,
            "odunc.csv": odunc_sonucu.atlama_nedenleri,
        },
        uyarilar=sahipsiz_odunc_uyarilari(odunc_sonucu.kayitlar, uyeler, kitaplar),
    )
