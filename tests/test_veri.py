"""veri.py testleri: satır ayrıştırma, bozuk satır atlama ve dosya hataları."""

from collections.abc import Callable
from datetime import date
from pathlib import Path

import pytest

from kutuphane.hatalar import BaslikHatasi, VeriDosyasiBulunamadi
from kutuphane.model import Odunc
from kutuphane.veri import ODUNC_SEMASI, ayristir, csv_oku, verileri_yukle

CsvYaz = Callable[[str, list[str]], Path]

UYE_BASLIK = "uye_id,ad,soyad,eposta"
KITAP_BASLIK = "kitap_id,baslik,yazar,yil"
ODUNC_BASLIK = "odunc_id,uye_id,kitap_id,alis_tarihi,iade_tarihi"


def test_ayristir_gecerli_satir() -> None:
    """Geçerli satırın alanları doğru tiplere çevrilir; boş iade tarihi None olur."""
    satir = {
        "odunc_id": "O1",
        "uye_id": " U01 ",
        "kitap_id": "K01",
        "alis_tarihi": "2026-11-01",
        "iade_tarihi": "",
    }
    assert ayristir(satir, ODUNC_SEMASI) == {
        "odunc_id": "O1",
        "uye_id": "U01",
        "kitap_id": "K01",
        "alis_tarihi": date(2026, 11, 1),
        "iade_tarihi": None,
    }


@pytest.mark.parametrize(
    "bozuk_satir",
    [
        "O1,U01,K01,2025-13-40,",           # geçersiz tarih
        "O1,,K01,2026-11-01,",              # boş zorunlu alan
        "O1,U01,K01",                       # eksik sütun
        "O1,U01,K01,2026-11-01,,fazla",     # fazla sütun
        "O1,U01,K01,2026-11-10,2026-11-01",  # iade alıştan önce
    ],
)
def test_bozuk_satir_atlanir(csv_yaz: CsvYaz, bozuk_satir: str) -> None:
    """Her bozuk satır türü programı durdurmadan atlanır ve nedeni kaydedilir."""
    yol = csv_yaz("odunc.csv", [ODUNC_BASLIK, "O0,U01,K01,2026-11-01,", bozuk_satir])
    sonuc = csv_oku(yol, ODUNC_SEMASI, Odunc)
    assert len(sonuc.kayitlar) == 1
    assert sonuc.atlanan == 1
    assert sonuc.atlama_nedenleri[0].startswith("satır 3:")


def test_dosya_yoksa_hata(tmp_path: Path) -> None:
    """Olmayan dosya VeriDosyasiBulunamadi fırlatır."""
    with pytest.raises(VeriDosyasiBulunamadi):
        csv_oku(tmp_path / "yok.csv", ODUNC_SEMASI, Odunc)


def test_yanlis_baslik_hata(csv_yaz: CsvYaz) -> None:
    """Başlık şemayla uyuşmazsa BaslikHatasi fırlatılır ve mesajda iki başlık görünür."""
    yol = csv_yaz("odunc.csv", ["id,uye,kitap,alis,iade", "O1,U01,K01,2026-11-01,"])
    with pytest.raises(BaslikHatasi, match="Beklenen"):
        csv_oku(yol, ODUNC_SEMASI, Odunc)


def test_verileri_yukle_sahipsiz_odunc_uyari_verir(
    csv_yaz: CsvYaz, tmp_path: Path
) -> None:
    """Karar 2-b: kayıtlı olmayan üyenin ödüncü yüklenir ve uyarı listesine düşer."""
    csv_yaz("uyeler.csv", [UYE_BASLIK, "U01,Ayşe,Yılmaz,ayse@ornek.com"])
    csv_yaz("kitaplar.csv", [KITAP_BASLIK, "K01,Çalıkuşu,Reşat Nuri Güntekin,1922"])
    csv_yaz(
        "odunc.csv",
        [ODUNC_BASLIK, "O1,U01,K01,2026-11-01,", "O2,U99,K01,2026-11-01,", "O3,U01,K01,hata,"],
    )
    kutuphane = verileri_yukle(tmp_path)
    assert [o.odunc_id for o in kutuphane.oduncler] == ["O1", "O2"]
    assert len(kutuphane.uyarilar) == 1
    assert "U99" in kutuphane.uyarilar[0]
    assert len(kutuphane.atlananlar["odunc.csv"]) == 1
    assert kutuphane.uyeler["U01"].tam_ad() == "Ayşe Yılmaz"


def test_verileri_yukle_klasor_yoksa_hata(tmp_path: Path) -> None:
    """Olmayan veri klasörü VeriDosyasiBulunamadi fırlatır."""
    with pytest.raises(VeriDosyasiBulunamadi):
        verileri_yukle(tmp_path / "olmayan_klasor")


def test_ornek_veri_yuklenir() -> None:
    """Depodaki örnek veri: 4 bozuk satır atlanır, U99 ödüncü uyarıyla yüklenir."""
    kutuphane = verileri_yukle(Path(__file__).parent.parent / "veri")
    assert len(kutuphane.uyeler) == 6
    assert len(kutuphane.kitaplar) == 12
    assert len(kutuphane.oduncler) == 16
    assert len(kutuphane.atlananlar["odunc.csv"]) == 4
    assert len(kutuphane.uyarilar) == 1
