"""Saf iş mantığı: gecikme günü, Decimal ceza, filtreleme ve istatistik.

Bu modül dosya okumaz, ekrana yazmaz ve bugünün tarihini kendisi almaz;
yalnızca parametre alır ve değer döndürür.
"""

from datetime import date
from decimal import ROUND_HALF_UP, Decimal

from kutuphane.model import Odunc

GUN_LIMITI = 14
GUNLUK_CEZA = Decimal("2.50")
KURUS = Decimal("0.01")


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
