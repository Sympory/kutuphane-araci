"""Testlerde ortak kullanılan fixture'lar (örnek nesneler, geçici CSV dosyaları)."""

from collections.abc import Callable
from datetime import date
from pathlib import Path

import pytest

from kutuphane.model import Odunc


@pytest.fixture
def csv_yaz(tmp_path: Path) -> Callable[[str, list[str]], Path]:
    """Geçici klasöre satırlardan bir CSV dosyası yazan yardımcı fonksiyon döndürür."""

    def yaz(ad: str, satirlar: list[str]) -> Path:
        """Satırları alt alta yazıp oluşan dosyanın yolunu döndürür."""
        yol = tmp_path / ad
        yol.write_text("\n".join(satirlar) + "\n", encoding="utf-8")
        return yol

    return yaz


@pytest.fixture
def bugun() -> date:
    """Testlerde sabit "bugün" tarihi; gerçek tarihe bağlı kalmamak için."""
    return date(2026, 12, 4)


@pytest.fixture
def ornek_oduncler() -> list[Odunc]:
    """bugun = 2026-12-04 için gecikme durumları bilinen dört ödünç kaydı."""
    return [
        # İade edilmemiş, 33 gün geçmiş → 19 gün gecikme → 47.50 TL
        Odunc("O1", "U01", "K01", date(2026, 11, 1)),
        # 24 günde iade edilmiş → 10 gün gecikme → 25.00 TL (iade tarihine göre)
        Odunc("O2", "U01", "K02", date(2026, 10, 1), date(2026, 10, 25)),
        # İade edilmemiş, 9 gün geçmiş → gecikme yok
        Odunc("O3", "U02", "K03", date(2026, 11, 25)),
        # 9 günde iade edilmiş → gecikme yok (bugüne göre sayılsaydı gecikmiş olurdu)
        Odunc("O4", "U02", "K04", date(2026, 10, 1), date(2026, 10, 10)),
    ]
