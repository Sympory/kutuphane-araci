"""Veri modeli: Uye, Kitap ve Odunc sınıfları ile küçük yardımcı metotları."""

from dataclasses import dataclass
from datetime import date


@dataclass(frozen=True, slots=True)
class Uye:
    """Kütüphaneye kayıtlı bir üye."""

    uye_id: str
    ad: str
    soyad: str
    eposta: str

    def tam_ad(self) -> str:
        """Üyenin adını ve soyadını tek metin olarak döndürür."""
        return f"{self.ad} {self.soyad}"


@dataclass(frozen=True, slots=True)
class Kitap:
    """Kütüphanedeki bir kitap."""

    kitap_id: str
    baslik: str
    yazar: str
    yil: int

    def etiket(self) -> str:
        """Kitabı "Başlık — Yazar (Yıl)" biçiminde döndürür."""
        return f"{self.baslik} — {self.yazar} ({self.yil})"


@dataclass(frozen=True, slots=True)
class Odunc:
    """Bir üyenin bir kitabı ödünç alma kaydı."""

    odunc_id: str
    uye_id: str
    kitap_id: str
    alis_tarihi: date
    iade_tarihi: date | None = None

    def __post_init__(self) -> None:
        """İade tarihi alış tarihinden önceyse geçersiz kaydı hiç oluşturmaz."""
        if self.iade_tarihi is not None and self.iade_tarihi < self.alis_tarihi:
            raise ValueError(
                f"iade tarihi ({self.iade_tarihi}) alış tarihinden "
                f"({self.alis_tarihi}) önce olamaz"
            )

    def iade_edildi_mi(self) -> bool:
        """Kitap iade edildiyse True, hâlâ üyedeyse False döndürür."""
        return self.iade_tarihi is not None

    def gun_sayisi(self, bugun: date) -> int:
        """Alış tarihinden verilen güne kadar geçen gün sayısını döndürür."""
        return (bugun - self.alis_tarihi).days


@dataclass(frozen=True, slots=True)
class Kutuphane:
    """CSV dosyalarından yüklenen bütün veri ve yükleme sırasındaki sorunlar."""

    uyeler: dict[str, Uye]
    kitaplar: dict[str, Kitap]
    oduncler: list[Odunc]
    atlananlar: dict[str, list[str]]  # dosya adı → atlanan satırların nedenleri
    uyarilar: list[str]  # Karar 2-b: yüklenen ama sahibi bulunamayan ödünçler

    def uye_biliniyor_mu(self, uye_id: str) -> bool:
        """Üye kayıtlıysa veya (Karar 2-b gereği) bir ödünçte geçiyorsa True döndürür."""
        return uye_id in self.uyeler or any(o.uye_id == uye_id for o in self.oduncler)

    def uye_adi(self, uye_id: str) -> str:
        """Üyenin tam adını, kayıtlı değilse bunu belirten bir metni döndürür."""
        uye = self.uyeler.get(uye_id)
        if uye is None:
            return f"(kayıtsız üye {uye_id})"
        return uye.tam_ad()

    def kitap_adi(self, kitap_id: str) -> str:
        """Kitabın etiketini, kayıtlı değilse bunu belirten bir metni döndürür."""
        kitap = self.kitaplar.get(kitap_id)
        if kitap is None:
            return f"(kayıtsız kitap {kitap_id})"
        return kitap.etiket()
