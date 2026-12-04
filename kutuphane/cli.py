"""Komut satırı arayüzü: argparse ile komutları okur ve ilgili işleme yönlendirir.

Çıkış kodları: 0 = başarılı, 1 = veri/işlem hatası (anlaşılır mesajla),
2 = hatalı komut satırı argümanı (argparse kendisi verir).
"""

import argparse
import sys
from datetime import date
from pathlib import Path

from kutuphane.hatalar import KutuphaneHatasi
from kutuphane.menu import menu_calistir
from kutuphane.model import Kutuphane
from kutuphane.rapor import (
    arama_metni,
    istatistik_metni,
    json_rapor,
    json_yaz,
    metin_rapor,
    uye_ceza_metni,
)
from kutuphane.veri import verileri_yukle
from kutuphane.web import web_baslat


def tarih_argumani(metin: str) -> date:
    """--bugun argümanını tarihe çevirir; geçersizse argparse'a anlaşılır hata verir."""
    try:
        return date.fromisoformat(metin)
    except ValueError:
        raise argparse.ArgumentTypeError(
            f"geçersiz tarih '{metin}' (YYYY-AA-GG biçiminde olmalı)"
        ) from None


def parser_olustur() -> argparse.ArgumentParser:
    """Programın komut satırı argümanlarını tanımlayan ayrıştırıcıyı döndürür."""
    parser = argparse.ArgumentParser(
        prog="python -m kutuphane",
        description="Kütüphane ödünç kayıtlarından gecikme ve ceza hesaplar. "
        "Komut verilmezse menü açılır.",
    )
    komut = parser.add_mutually_exclusive_group()
    komut.add_argument(
        "--gecikenler", action="store_true", help="geciken ödünçleri ve cezaları listeler"
    )
    komut.add_argument("--ceza", metavar="UYE_ID", help="bir üyenin toplam cezasını gösterir")
    komut.add_argument("--json", metavar="DOSYA", type=Path, help="JSON rapor dosyası yazar")
    komut.add_argument(
        "--istatistik", action="store_true", help="ortalama gecikme, en çok geciken üye vb."
    )
    komut.add_argument("--ara", metavar="METIN", help="kitap başlığında arar, kimde olduğunu gösterir")
    komut.add_argument("--web", action="store_true", help="tarayıcıda açılan web panelini başlatır")
    parser.add_argument(
        "--port", type=int, default=8000, help="--web için port numarası (varsayılan: 8000)"
    )
    parser.add_argument(
        "--veri",
        metavar="KLASOR",
        type=Path,
        default=Path("veri"),
        help="CSV dosyalarının klasörü (varsayılan: veri)",
    )
    parser.add_argument(
        "--bugun",
        metavar="YYYY-AA-GG",
        type=tarih_argumani,
        help="hesapta 'bugün' sayılacak tarih (varsayılan: bugünün tarihi)",
    )
    return parser


def yukleme_uyarilarini_yaz(kutuphane: Kutuphane) -> None:
    """Atlanan bozuk satırları ve sahipsiz ödünçleri stderr'e birer satırla bildirir."""
    for dosya, nedenler in kutuphane.atlananlar.items():
        if nedenler:
            print(f"Uyarı: {dosya} içinde {len(nedenler)} bozuk satır atlandı.", file=sys.stderr)
    for uyari in kutuphane.uyarilar:
        print(f"Uyarı: {uyari} (kayıt yine de yüklendi).", file=sys.stderr)


def uye_cezasi_komutu(kutuphane: Kutuphane, uye_id: str, bugun: date) -> int:
    """--ceza komutu: üye hiç bilinmiyorsa hata verir, yoksa toplam cezasını yazar."""
    if not kutuphane.uye_biliniyor_mu(uye_id):
        print(f"Hata: '{uye_id}' adlı bir üye bulunamadı.", file=sys.stderr)
        return 1
    print(uye_ceza_metni(kutuphane, uye_id, bugun))
    return 0


def main(argv: list[str] | None = None) -> int:
    """CLI'yi çalıştırır ve işletim sistemine dönecek çıkış kodunu verir."""
    argumanlar = parser_olustur().parse_args(argv)
    # Programda bugünün tarihinin alındığı tek yer burası; çekirdek tarihi parametre alır.
    bugun: date = argumanlar.bugun or date.today()

    try:
        kutuphane = verileri_yukle(argumanlar.veri)
        yukleme_uyarilarini_yaz(kutuphane)
        if argumanlar.gecikenler:
            print(metin_rapor(kutuphane, bugun))
        elif argumanlar.ceza is not None:
            return uye_cezasi_komutu(kutuphane, argumanlar.ceza, bugun)
        elif argumanlar.json is not None:
            json_yaz(json_rapor(kutuphane, bugun), argumanlar.json)
            print(f"JSON rapor yazıldı: {argumanlar.json}")
        elif argumanlar.istatistik:
            print(istatistik_metni(kutuphane, bugun))
        elif argumanlar.ara is not None:
            print(arama_metni(kutuphane, argumanlar.ara, bugun))
        elif argumanlar.web:
            return web_baslat(kutuphane, bugun, argumanlar.port)
        else:
            return menu_calistir(kutuphane, bugun)
    except (KutuphaneHatasi, ValueError) as hata:
        # ValueError örneği: --bugun, bir ödüncün alış tarihinden önce verilirse.
        print(f"Hata: {hata}", file=sys.stderr)
        return 1
    except OSError as hata:
        # Örneği: JSON dosyası yazılacak klasör yok veya yazma izni yok.
        print(f"Hata: dosya işlemi başarısız: {hata}", file=sys.stderr)
        return 1
    return 0
