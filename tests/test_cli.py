"""cli.py testleri: komutların çıktısı ve çıkış kodları (0, 1, 2)."""

import json
from pathlib import Path

import pytest

from kutuphane.cli import main

VERI = str(Path(__file__).parent.parent / "veri")
ORTAK = ["--veri", VERI, "--bugun", "2026-12-04"]


def test_gecikenler(capsys: pytest.CaptureFixture[str]) -> None:
    """--gecikenler raporu stdout'a, bozuk satır uyarısını stderr'e yazar; kod 0."""
    assert main(["--gecikenler", *ORTAK]) == 0
    cikti = capsys.readouterr()
    assert "Genel toplam: 590.00 TL" in cikti.out
    assert "odunc.csv içinde 4 bozuk satır atlandı" in cikti.err


@pytest.mark.parametrize(
    ("uye_id", "beklenen_kod", "beklenen_metin"),
    [
        ("U01", 0, "Ayşe Yılmaz (U01) — toplam ceza: 110.00 TL"),
        ("U99", 0, "(kayıtsız üye U99) (U99) — toplam ceza: 125.00 TL"),  # Karar 2-b
        ("U98", 1, "'U98' adlı bir üye bulunamadı"),
    ],
)
def test_ceza(
    capsys: pytest.CaptureFixture[str], uye_id: str, beklenen_kod: int, beklenen_metin: str
) -> None:
    """--ceza: kayıtlı ve ödüncü olan üyede ceza, hiç bilinmeyen üyede hata (kod 1)."""
    assert main(["--ceza", uye_id, *ORTAK]) == beklenen_kod
    cikti = capsys.readouterr()
    assert beklenen_metin in cikti.out + cikti.err


def test_json(tmp_path: Path) -> None:
    """--json dosyayı yazar ve ceza tutarları string olarak okunur."""
    yol = tmp_path / "rapor.json"
    assert main(["--json", str(yol), *ORTAK]) == 0
    assert json.loads(yol.read_text(encoding="utf-8"))["toplam_ceza"] == "590.00"


def test_istatistik(capsys: pytest.CaptureFixture[str]) -> None:
    """--istatistik örnek veride 9 geciken, ortalama 26.22 gün, en çok U04 gösterir."""
    assert main(["--istatistik", *ORTAK]) == 0
    cikti = capsys.readouterr().out
    assert "Geciken ödünç sayısı : 9" in cikti
    assert "Ortalama gecikme     : 26.22 gün" in cikti
    assert "Emre Çelik (U04)" in cikti
    assert "Toplam ceza          : 590.00 TL" in cikti


def test_ara(capsys: pytest.CaptureFixture[str]) -> None:
    """--ara kitabı bulur ve kimde olduğunu, bulamazsa bunu söyler."""
    assert main(["--ara", "kurk", *ORTAK]) == 0
    cikti = capsys.readouterr().out
    assert "Kürk Mantolu Madonna" in cikti
    assert "Ayşe Yılmaz üyesinde (O01, 45 gündür)" in cikti
    assert main(["--ara", "yok böyle kitap", *ORTAK]) == 0
    assert "bulunamadı" in capsys.readouterr().out


def test_olmayan_veri_klasoru(capsys: pytest.CaptureFixture[str]) -> None:
    """Olmayan veri klasörü çökme yerine anlaşılır mesaj ve kod 1 verir."""
    assert main(["--gecikenler", "--veri", "olmayan_klasor"]) == 1
    assert "bulunamadı" in capsys.readouterr().err


def test_bugun_alis_tarihinden_once(capsys: pytest.CaptureFixture[str]) -> None:
    """--bugun bir ödüncün alış tarihinden önceyse traceback yerine mesaj ve kod 1."""
    assert main(["--gecikenler", "--veri", VERI, "--bugun", "2026-01-01"]) == 1
    assert "sonra olamaz" in capsys.readouterr().err


@pytest.mark.parametrize(
    "argumanlar",
    [
        ["--bugun", "2026-13-40"],              # geçersiz tarih
        ["--gecikenler", "--ceza", "U01"],      # aynı anda iki komut
    ],
)
def test_hatali_arguman_kod_2(argumanlar: list[str]) -> None:
    """Hatalı argümanlarda argparse SystemExit(2) ile çıkar."""
    with pytest.raises(SystemExit) as cikis:
        main(argumanlar)
    assert cikis.value.code == 2
