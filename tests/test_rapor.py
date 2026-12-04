"""rapor.py testleri: metin rapor içeriği ve JSON'da Decimal'in string yazılması."""

import json
from datetime import date
from pathlib import Path

import pytest

from kutuphane.model import Kitap, Kutuphane, Odunc, Uye
from kutuphane.rapor import json_rapor, json_yaz, metin_rapor, uye_ceza_metni


@pytest.fixture
def kutuphane(ornek_oduncler: list[Odunc]) -> Kutuphane:
    """conftest'teki örnek ödünçlerle küçük bir kütüphane (U02 bilerek kayıtsız)."""
    return Kutuphane(
        uyeler={"U01": Uye("U01", "Ayşe", "Yılmaz", "ayse@ornek.com")},
        kitaplar={
            "K01": Kitap("K01", "Çalıkuşu", "Reşat Nuri Güntekin", 1922),
            "K02": Kitap("K02", "Yaban", "Yakup Kadri Karaosmanoğlu", 1932),
        },
        oduncler=ornek_oduncler,
        atlananlar={"odunc.csv": ["satır 9: örnek neden"]},
        uyarilar=[],
    )


def test_json_ceza_string_olarak_yazilir(kutuphane: Kutuphane, bugun: date) -> None:
    """Karar 5-a: ceza tutarları float değil "47.50" gibi string olarak yer alır."""
    rapor = json_rapor(kutuphane, bugun)
    cezalar = [satir["ceza"] for satir in rapor["geciken_oduncler"]]
    assert cezalar == ["47.50", "25.00"]
    assert rapor["toplam_ceza"] == "72.50"
    assert rapor["uye_cezalari"] == [
        {"uye_id": "U01", "uye_adi": "Ayşe Yılmaz", "toplam_ceza": "72.50"}
    ]
    assert rapor["atlanan_satir"] == {"odunc.csv": 1}


def test_json_dosyasi_tekrar_okunabilir(
    kutuphane: Kutuphane, bugun: date, tmp_path: Path
) -> None:
    """Yazılan JSON dosyası geri okunduğunda aynı sözlüğü verir, Türkçe karakter korunur."""
    rapor = json_rapor(kutuphane, bugun)
    yol = tmp_path / "rapor.json"
    json_yaz(rapor, yol)
    icerik = yol.read_text(encoding="utf-8")
    assert json.loads(icerik) == rapor
    assert "Çalıkuşu" in icerik  # ensure_ascii=False: Ç gibi kaçışlar yok


def test_metin_rapor_icerigi(kutuphane: Kutuphane, bugun: date) -> None:
    """Metin raporda tarih, geciken ödünçler, ceza tutarları ve genel toplam görünür."""
    metin = metin_rapor(kutuphane, bugun)
    assert "2026-12-04" in metin
    assert "Ayşe Yılmaz" in metin
    assert "47.50 TL" in metin
    assert "Genel toplam: 72.50 TL" in metin


def test_metin_rapor_geciken_yoksa(bugun: date) -> None:
    """Hiç geciken ödünç yoksa rapor bunu açıkça söyler."""
    bos = Kutuphane(uyeler={}, kitaplar={}, oduncler=[], atlananlar={}, uyarilar=[])
    assert "Geciken ödünç yok." in metin_rapor(bos, bugun)


def test_uye_ceza_metni_kayitsiz_uye(kutuphane: Kutuphane, bugun: date) -> None:
    """Kayıtsız üyenin adı yerine bunu belirten metin gösterilir."""
    assert uye_ceza_metni(kutuphane, "U02", bugun) == (
        "(kayıtsız üye U02) (U02) — toplam ceza: 0.00 TL"
    )
