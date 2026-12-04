"""Saf iş mantığı: gecikme günü, Decimal ceza, filtreleme ve istatistik.

Bu modül dosya okumaz, ekrana yazmaz ve bugünün tarihini kendisi almaz;
yalnızca parametre alır ve değer döndürür.
"""

from dataclasses import dataclass
from datetime import date
from decimal import ROUND_HALF_UP, Decimal

from kutuphane.model import Kitap, Odunc

GUN_LIMITI = 14
GUNLUK_CEZA = Decimal("2.50")
KURUS = Decimal("0.01")
# Aramada "kürk" ile "kurk"u eşit saymak için Türkçe harfleri sade karşılığına çevirir.
TURKCE_HARFLER = str.maketrans("çğıöşü", "cgiosu")


def gecikme_gunu(alis: date, bugun: date, limit: int = GUN_LIMITI) -> int:
    """Ödünç süresi limiti aşan gün sayısını döndürür; aşım yoksa 0.

    Alış tarihi bugünden sonraysa kayıt anlamsızdır, ValueError fırlatır.
    """
    if alis > bugun:
        raise ValueError(f"Alış tarihi ({alis}) bugünden ({bugun}) sonra olamaz.")
    return max(0, (bugun - alis).days - limit)


def ceza_hesapla(gecikme: int, gunluk: Decimal = GUNLUK_CEZA) -> Decimal:
    """Gecikme gününü günlük cezayla çarpıp kuruşa yuvarlanmış TL tutarı döndürür."""
    if gecikme < 0:
        raise ValueError(f"Gecikme günü negatif olamaz: {gecikme}")
    return (gecikme * gunluk).quantize(KURUS, rounding=ROUND_HALF_UP)


def odunc_gecikmesi(odunc: Odunc, bugun: date) -> int:
    """Bir ödüncün gecikme gününü döndürür (Karar 1-b).

    Kitap iade edildiyse iade tarihine, edilmediyse bugüne kadar sayılır;
    böylece iade edilmiş kitabın cezası her gün artmaz.
    """
    if odunc.iade_tarihi is not None:
        bitis = odunc.iade_tarihi
    else:
        bitis = bugun
    return gecikme_gunu(odunc.alis_tarihi, bitis)


def odunc_cezasi(odunc: Odunc, bugun: date) -> Decimal:
    """Bir ödüncün TL cinsinden cezasını döndürür."""
    return ceza_hesapla(odunc_gecikmesi(odunc, bugun))


def geciken_oduncler(oduncler: list[Odunc], bugun: date) -> list[Odunc]:
    """Gecikme günü 0'dan büyük olan (yani cezası olan) ödünçleri döndürür."""
    return [o for o in oduncler if odunc_gecikmesi(o, bugun) > 0]


def uye_toplam_ceza(uye_id: str, oduncler: list[Odunc], bugun: date) -> Decimal:
    """Verilen üyenin bütün ödünçlerindeki cezaların toplamını döndürür."""
    toplam = Decimal("0.00")
    for odunc in oduncler:
        if odunc.uye_id == uye_id:
            toplam += odunc_cezasi(odunc, bugun)
    return toplam


@dataclass(frozen=True, slots=True)
class Istatistik:
    """Geciken ödünçlerin özet bilgisi (ek özellik)."""

    geciken_sayisi: int
    ortalama_gecikme: Decimal  # geciken ödünç başına ortalama gecikme günü
    en_cok_geciken_uye: str | None  # toplam gecikme günü en fazla olan üye; yoksa None
    toplam_ceza: Decimal


def istatistik(oduncler: list[Odunc], bugun: date) -> Istatistik:
    """Geciken ödünçlerden ortalama gecikme, en çok geciken üye ve toplam cezayı hesaplar.

    Hiç geciken yoksa sıfıra bölmemek için sıfır değerli bir özet döndürür.
    """
    gecikenler = geciken_oduncler(oduncler, bugun)
    if not gecikenler:
        return Istatistik(0, Decimal("0.00"), None, Decimal("0.00"))

    uye_gunleri: dict[str, int] = {}
    toplam_gun = 0
    toplam_ceza = Decimal("0.00")
    for odunc in gecikenler:
        gun = odunc_gecikmesi(odunc, bugun)
        toplam_gun += gun
        toplam_ceza += ceza_hesapla(gun)
        uye_gunleri[odunc.uye_id] = uye_gunleri.get(odunc.uye_id, 0) + gun

    ortalama = (Decimal(toplam_gun) / len(gecikenler)).quantize(KURUS, rounding=ROUND_HALF_UP)
    en_cok = max(uye_gunleri, key=lambda uye_id: uye_gunleri[uye_id])
    return Istatistik(len(gecikenler), ortalama, en_cok, toplam_ceza)


def arama_icin_sadelestir(metin: str) -> str:
    """Metni küçük harfe ve Türkçe karaktersiz hale getirir ("Kürk" → "kurk").

    Python'un lower() fonksiyonu "İ"yi "i̇" (noktalı iki karakter) yaptığı için
    büyük İ ve I önce elle çevrilir.
    """
    return metin.replace("İ", "i").replace("I", "ı").lower().translate(TURKCE_HARFLER)


def kitap_ara(kitaplar: list[Kitap], aranan: str) -> list[Kitap]:
    """Başlığında aranan metin geçen kitapları döndürür (büyük/küçük harf ve
    Türkçe karakter farkı gözetmez)."""
    aranan_sade = arama_icin_sadelestir(aranan.strip())
    return [k for k in kitaplar if aranan_sade in arama_icin_sadelestir(k.baslik)]


def iade_edilmemis_oduncler(kitap_id: str, oduncler: list[Odunc]) -> list[Odunc]:
    """Bir kitabın hâlâ iade edilmemiş ödünç kayıtlarını döndürür (boşsa kitap rafta)."""
    return [o for o in oduncler if o.kitap_id == kitap_id and not o.iade_edildi_mi()]
