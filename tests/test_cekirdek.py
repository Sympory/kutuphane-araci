"""cekirdek.py'deki saf fonksiyonların testleri: gecikme günü ve Decimal ceza."""

from datetime import date, timedelta
from decimal import Decimal

import pytest

from kutuphane.cekirdek import (
    ceza_hesapla,
    gecikme_gunu,
    geciken_oduncler,
    odunc_gecikmesi,
    uye_toplam_ceza,
)
from kutuphane.model import Odunc

BUGUN = date(2026, 12, 4)


@pytest.mark.parametrize(
    ("gecen_gun", "beklenen"),
    [
        (0, 0),    # aynı gün alınmış
        (1, 0),    # limitin çok altında
        (14, 0),   # tam sınır: 14. gün hâlâ gecikme değil
        (15, 1),   # sınırı 1 gün aşmış
        (30, 16),  # 30 - 14 = 16 gün gecikme
    ],
)
def test_gecikme_gunu(gecen_gun: int, beklenen: int) -> None:
    """Alıştan bu yana geçen güne göre gecikme günü doğru hesaplanır."""
    alis = BUGUN - timedelta(days=gecen_gun)
    assert gecikme_gunu(alis, BUGUN) == beklenen


def test_gecikme_gunu_gelecek_tarihli_alis_hata_verir() -> None:
    """Bugünden sonraki bir alış tarihi ValueError fırlatır."""
    with pytest.raises(ValueError):
        gecikme_gunu(BUGUN + timedelta(days=1), BUGUN)


@pytest.mark.parametrize(
    ("gecikme", "beklenen"),
    [
        (0, Decimal("0.00")),
        (1, Decimal("2.50")),
        (16, Decimal("40.00")),
    ],
)
def test_ceza_hesapla(gecikme: int, beklenen: Decimal) -> None:
    """Gecikme günü × 2.50 TL, iki ondalığa yuvarlanmış olarak döner."""
    assert ceza_hesapla(gecikme) == beklenen


def test_ceza_hesapla_negatif_gecikme_hata_verir() -> None:
    """Negatif gecikme günü ValueError fırlatır."""
    with pytest.raises(ValueError):
        ceza_hesapla(-1)


def test_ceza_decimal_doner_float_donmez() -> None:
    """Ceza tipi Decimal'dir ve tam iki ondalık basamaklıdır."""
    sonuc = ceza_hesapla(3)
    assert isinstance(sonuc, Decimal)
    assert not isinstance(sonuc, float)
    assert str(sonuc) == "7.50"


def test_iade_edilen_kitapta_gecikme_iade_tarihine_gore(
    ornek_oduncler: list[Odunc], bugun: date
) -> None:
    """Karar 1-b: iade edilmiş kitapta gecikme bugüne değil iade tarihine göre sayılır."""
    gecikmeli_iade = ornek_oduncler[1]
    zamaninda_iade = ornek_oduncler[3]
    assert odunc_gecikmesi(gecikmeli_iade, bugun) == 10
    assert odunc_gecikmesi(zamaninda_iade, bugun) == 0


def test_geciken_oduncler(ornek_oduncler: list[Odunc], bugun: date) -> None:
    """Yalnızca gecikme günü 0'dan büyük olan ödünçler listelenir."""
    sonuc = geciken_oduncler(ornek_oduncler, bugun)
    assert [o.odunc_id for o in sonuc] == ["O1", "O2"]


@pytest.mark.parametrize(
    ("uye_id", "beklenen"),
    [
        ("U01", Decimal("72.50")),  # 47.50 + 25.00
        ("U02", Decimal("0.00")),   # ödünçleri var ama gecikme yok
        ("U99", Decimal("0.00")),   # hiç ödüncü yok
    ],
)
def test_uye_toplam_ceza(
    ornek_oduncler: list[Odunc], bugun: date, uye_id: str, beklenen: Decimal
) -> None:
    """Üyenin bütün ödünçlerindeki cezalar toplanır."""
    assert uye_toplam_ceza(uye_id, ornek_oduncler, bugun) == beklenen
