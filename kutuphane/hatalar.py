"""Projeye özel istisna sınıfları.

Hepsi KutuphaneHatasi'ndan türer; böylece CLI tek bir `except KutuphaneHatasi`
ile hepsini yakalayıp kullanıcıya anlaşılır bir mesaj gösterebilir.
"""

from pathlib import Path


class KutuphaneHatasi(Exception):
    """Bu projenin bütün özel hatalarının taban sınıfı."""


class VeriDosyasiBulunamadi(KutuphaneHatasi):
    """Beklenen veri klasörü veya CSV dosyası yok."""

    def __init__(self, yol: Path) -> None:
        """Bulunamayan yolu mesaja ekler."""
        super().__init__(f"Veri dosyası veya klasörü bulunamadı: {yol}")


class BaslikHatasi(KutuphaneHatasi):
    """CSV dosyasının başlık satırı beklenen sütunlarla uyuşmuyor."""

    def __init__(self, yol: Path, beklenen: list[str], bulunan: list[str]) -> None:
        """Beklenen ve bulunan başlıkları mesajda yan yana gösterir."""
        super().__init__(
            f"{yol.name} başlığı hatalı.\n"
            f"  Beklenen: {', '.join(beklenen)}\n"
            f"  Bulunan:  {', '.join(bulunan)}"
        )
