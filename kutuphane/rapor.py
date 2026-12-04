"""Rapor katmanı: metin rapor ve JSON rapor üretir (Decimal değerler string olarak yazılır).

Bu modül ekrana yazmaz; metin döndürür. Ekrana basmak CLI'nin ve menünün işidir.
Hesaplamaları kendisi yapmaz, cekirdek fonksiyonlarını çağırır.
"""

import json
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from pathlib import Path

from kutuphane.cekirdek import (
    geciken_oduncler,
    iade_edilmemis_oduncler,
    istatistik,
    kitap_ara,
    odunc_cezasi,
    odunc_gecikmesi,
    uye_toplam_ceza,
)
from kutuphane.model import Kutuphane, Odunc


@dataclass(frozen=True, slots=True)
class GecikenSatir:
    """Raporun bir satırı: geciken ödünç ve hesaplanmış gecikme/ceza bilgisi."""

    odunc: Odunc
    uye_adi: str
    kitap_adi: str
    gecikme: int
    ceza: Decimal


def geciken_satirlari(kutuphane: Kutuphane, bugun: date) -> list[GecikenSatir]:
    """Geciken ödünçleri, en çok gecikenden başlayarak rapor satırlarına çevirir.

    Metin rapor ve JSON rapor bu ortak listeyi kullanır; hesap tek yerde yapılır.
    """
    satirlar = [
        GecikenSatir(
            odunc=odunc,
            uye_adi=kutuphane.uye_adi(odunc.uye_id),
            kitap_adi=kutuphane.kitap_adi(odunc.kitap_id),
            gecikme=odunc_gecikmesi(odunc, bugun),
            ceza=odunc_cezasi(odunc, bugun),
        )
        for odunc in geciken_oduncler(kutuphane.oduncler, bugun)
    ]
    satirlar.sort(key=lambda satir: satir.gecikme, reverse=True)
    return satirlar


def uye_cezalari(kutuphane: Kutuphane, bugun: date) -> dict[str, Decimal]:
    """Cezası olan her üyenin toplam cezasını, büyükten küçüğe sıralı döndürür."""
    cezalar: dict[str, Decimal] = {}
    for odunc in geciken_oduncler(kutuphane.oduncler, bugun):
        if odunc.uye_id not in cezalar:
            cezalar[odunc.uye_id] = uye_toplam_ceza(odunc.uye_id, kutuphane.oduncler, bugun)
    return dict(sorted(cezalar.items(), key=lambda cift: cift[1], reverse=True))


def uye_ceza_metni(kutuphane: Kutuphane, uye_id: str, bugun: date) -> str:
    """Bir üyenin toplam cezasını tek satırlık metin olarak döndürür."""
    ceza = uye_toplam_ceza(uye_id, kutuphane.oduncler, bugun)
    return f"{kutuphane.uye_adi(uye_id)} ({uye_id}) — toplam ceza: {ceza} TL"


def metin_rapor(kutuphane: Kutuphane, bugun: date) -> str:
    """Geciken ödünçler ve üye bazında cezalardan oluşan okunur metin raporu döndürür."""
    satirlar = geciken_satirlari(kutuphane, bugun)
    cezalar = uye_cezalari(kutuphane, bugun)
    parcalar = [f"Kütüphane Raporu — {bugun.isoformat()}", ""]

    if not satirlar:
        parcalar.append("Geciken ödünç yok.")
        return "\n".join(parcalar)

    parcalar.append(f"Geciken ödünçler ({len(satirlar)}):")
    for satir in satirlar:
        durum = "iade edildi" if satir.odunc.iade_edildi_mi() else "iade edilmedi"
        parcalar.append(
            f"  {satir.odunc.odunc_id:<4} {satir.uye_adi:<22} {satir.gecikme:>4} gün"
            f" {satir.ceza:>8} TL  {durum:<14} {satir.kitap_adi}"
        )

    parcalar += ["", "Üye bazında toplam ceza:"]
    for uye_id, ceza in cezalar.items():
        parcalar.append(f"  {uye_id:<4} {kutuphane.uye_adi(uye_id):<22} {ceza:>8} TL")
    parcalar.append(f"  Genel toplam: {sum(cezalar.values(), Decimal('0.00'))} TL")
    return "\n".join(parcalar)


def istatistik_metni(kutuphane: Kutuphane, bugun: date) -> str:
    """Ek özellik: geciken ödünç istatistiklerini okunur metin olarak döndürür."""
    ozet = istatistik(kutuphane.oduncler, bugun)
    if ozet.en_cok_geciken_uye is None:
        return f"İstatistik — {bugun.isoformat()}\n  Geciken ödünç yok."
    return "\n".join(
        [
            f"İstatistik — {bugun.isoformat()}",
            f"  Geciken ödünç sayısı : {ozet.geciken_sayisi}",
            f"  Ortalama gecikme     : {ozet.ortalama_gecikme} gün",
            f"  En çok geciken üye   : {kutuphane.uye_adi(ozet.en_cok_geciken_uye)}"
            f" ({ozet.en_cok_geciken_uye})",
            f"  Toplam ceza          : {ozet.toplam_ceza} TL",
        ]
    )


def arama_metni(kutuphane: Kutuphane, aranan: str, bugun: date) -> str:
    """Ek özellik: başlığa göre bulunan kitapları ve şu an kimde olduklarını listeler."""
    bulunanlar = kitap_ara(list(kutuphane.kitaplar.values()), aranan)
    if not bulunanlar:
        return f"'{aranan}' ile eşleşen kitap bulunamadı."
    parcalar = [f"'{aranan}' için {len(bulunanlar)} kitap bulundu:"]
    for kitap in bulunanlar:
        parcalar.append(f"  {kitap.kitap_id:<4} {kitap.etiket()}")
        acik_oduncler = iade_edilmemis_oduncler(kitap.kitap_id, kutuphane.oduncler)
        if not acik_oduncler:
            parcalar.append("       rafta")
        for odunc in acik_oduncler:
            parcalar.append(
                f"       {kutuphane.uye_adi(odunc.uye_id)} üyesinde"
                f" ({odunc.odunc_id}, {odunc.gun_sayisi(bugun)} gündür)"
            )
    return "\n".join(parcalar)


def json_rapor(kutuphane: Kutuphane, bugun: date) -> dict[str, object]:
    """JSON'a yazılacak rapor sözlüğünü döndürür.

    Karar 5-a: Decimal tutarlar str() ile metne çevrilir ("40.00"); float'a
    çevrilmez, böylece kuruş hassasiyeti kaybolmaz. Tarihler ISO metnidir.
    """
    cezalar = uye_cezalari(kutuphane, bugun)
    return {
        "rapor_tarihi": bugun.isoformat(),
        "geciken_oduncler": [
            {
                "odunc_id": satir.odunc.odunc_id,
                "uye_id": satir.odunc.uye_id,
                "uye_adi": satir.uye_adi,
                "kitap_id": satir.odunc.kitap_id,
                "kitap": satir.kitap_adi,
                "alis_tarihi": satir.odunc.alis_tarihi.isoformat(),
                "iade_tarihi": (
                    satir.odunc.iade_tarihi.isoformat() if satir.odunc.iade_tarihi else None
                ),
                "gecikme_gunu": satir.gecikme,
                "ceza": str(satir.ceza),
            }
            for satir in geciken_satirlari(kutuphane, bugun)
        ],
        "uye_cezalari": [
            {"uye_id": uye_id, "uye_adi": kutuphane.uye_adi(uye_id), "toplam_ceza": str(ceza)}
            for uye_id, ceza in cezalar.items()
        ],
        "toplam_ceza": str(sum(cezalar.values(), Decimal("0.00"))),
        "atlanan_satir": {
            dosya: len(nedenler) for dosya, nedenler in kutuphane.atlananlar.items()
        },
        "uyarilar": kutuphane.uyarilar,
    }


def json_yaz(veri: dict[str, object], yol: Path) -> None:
    """Sözlüğü Türkçe karakterleri koruyarak, girintili JSON dosyası olarak yazar."""
    with yol.open("w", encoding="utf-8") as dosya:
        json.dump(veri, dosya, ensure_ascii=False, indent=2)
        dosya.write("\n")
