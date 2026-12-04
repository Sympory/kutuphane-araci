"""menu.py testleri: input() yerine hazır cevap listesi verilerek menü döngüsü denenir."""

from collections.abc import Iterator
from datetime import date
from pathlib import Path

import pytest

from kutuphane.menu import menu_calistir
from kutuphane.model import Kutuphane
from kutuphane.veri import verileri_yukle

BUGUN = date(2026, 12, 4)


@pytest.fixture
def kutuphane() -> Kutuphane:
    """Depodaki örnek veri."""
    return verileri_yukle(Path(__file__).parent.parent / "veri")


def cevaplari_ver(monkeypatch: pytest.MonkeyPatch, cevaplar: list[str]) -> None:
    """input() çağrılarını sırayla verilen cevaplarla değiştirir; cevaplar bitince EOFError."""
    akis: Iterator[str] = iter(cevaplar)

    def sahte_input(_soru: str = "") -> str:
        """Gerçek input() yerine sıradaki hazır cevabı döndürür."""
        try:
            return next(akis)
        except StopIteration:
            raise EOFError from None

    monkeypatch.setattr("builtins.input", sahte_input)


def test_gecersiz_girdi_coktermez_ve_tekrar_sorar(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str], kutuphane: Kutuphane
) -> None:
    """Harf ve aralık dışı sayı uyarı verir; ardından geçerli işlem yapılır, 0 ile çıkılır."""
    cevaplari_ver(monkeypatch, ["x", "9", "2", "u01", "0"])
    assert menu_calistir(kutuphane, BUGUN) == 0
    cikti = capsys.readouterr().out
    assert cikti.count("Geçersiz seçim") == 2
    assert "Ayşe Yılmaz (U01) — toplam ceza: 110.00 TL" in cikti
    assert "Güle güle." in cikti


def test_json_kaydet_ve_bos_arama(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    kutuphane: Kutuphane,
    tmp_path: Path,
) -> None:
    """3 seçeneği dosyayı yazar; 5 seçeneğinde boş arama reddedilir."""
    yol = tmp_path / "menu_rapor.json"
    cevaplari_ver(monkeypatch, ["3", str(yol), "5", "  ", "0"])
    assert menu_calistir(kutuphane, BUGUN) == 0
    assert yol.exists()
    assert "Boş arama yapılamaz." in capsys.readouterr().out


def test_girdi_biterse_duzgun_cikar(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str], kutuphane: Kutuphane
) -> None:
    """Ctrl+Z/Ctrl+D (EOFError) traceback yerine düzgün çıkışla sonuçlanır."""
    cevaplari_ver(monkeypatch, ["4"])
    assert menu_calistir(kutuphane, BUGUN) == 0
    cikti = capsys.readouterr().out
    assert "Ortalama gecikme" in cikti
    assert "Çıkılıyor." in cikti
