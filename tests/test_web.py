"""web.py testleri: her sayfanın içeriği ve gerçek bir yerel sunucuya yapılan istekler."""

import json
import threading
import urllib.error
import urllib.request
from collections.abc import Iterator
from datetime import date
from decimal import Decimal
from pathlib import Path

import pytest

from kutuphane.model import Kutuphane
from kutuphane.veri import verileri_yukle
from kutuphane.web import (
    ara_sayfasi,
    gecikenler_sayfasi,
    genel_bakis_sayfasi,
    sunucu_olustur,
    tl,
    uye_sayfasi,
    yukleme_sayfasi,
)

BUGUN = date(2026, 12, 4)


@pytest.fixture
def kutuphane() -> Kutuphane:
    """Depodaki örnek veri."""
    return verileri_yukle(Path(__file__).parent.parent / "veri")


def test_tl_turkce_yazim() -> None:
    """Tutar virgüllü yazılır."""
    assert tl(Decimal("242.50")) == "242,50 TL"


def test_genel_bakis(kutuphane: Kutuphane) -> None:
    """Genel Bakış'ta özet sayılar, uyarı bandı ve üye toplamları görünür; menüde aktif."""
    html = genel_bakis_sayfasi(kutuphane, BUGUN, {})
    assert "590,00" in html
    assert "26,22" in html
    assert "4 bozuk satır" in html
    assert "242,50 TL" in html
    assert '<a class="nav-item active" href="/">' in html


def test_gecikenler(kutuphane: Kutuphane) -> None:
    """Geciken ödünçler sayfasında 9 kayıt ve iade durumu rozetleri var."""
    html = gecikenler_sayfasi(kutuphane, BUGUN, {})
    assert "9 kayıt" in html
    assert "Suç ve Ceza" in html
    assert "İade edildi" in html
    assert '<a class="nav-item active" href="/gecikenler">' in html


@pytest.mark.parametrize(
    ("sorgu", "beklenen"),
    [
        ({"uye": "u01"}, "110,00<small> TL</small>"),   # küçük harfle de bulunur
        ({"uye": "U99"}, "125,00<small> TL</small>"),   # Karar 2-b: kayıtsız ama ödüncü var
        ({"uye": "U98"}, "adlı bir üye bulunamadı"),
        ({}, "7 üye"),                                  # 6 kayıtlı + 1 kayıtsız (U99)
    ],
)
def test_uye_sayfasi(kutuphane: Kutuphane, sorgu: dict[str, str], beklenen: str) -> None:
    """Üye sorgusu sonucu ve bütün üyeler listesi sayfaya yazılır."""
    assert beklenen in uye_sayfasi(kutuphane, BUGUN, sorgu)


@pytest.mark.parametrize(
    ("sorgu", "beklenen"),
    [
        ({}, "12 kitap"),                         # arama yoksa bütün kitaplar
        ({"ara": "kurk"}, "Ayşe Yılmaz · 45 gündür"),
        ({"ara": "kuyucakli"}, "Rafta"),          # hiç ödünç alınmamış kitap
        ({"ara": "harry"}, "Eşleşen kitap yok"),
    ],
)
def test_ara_sayfasi(kutuphane: Kutuphane, sorgu: dict[str, str], beklenen: str) -> None:
    """Kitap arama sonuçları ve kitabın durumu (rafta / kimde) görünür."""
    assert beklenen in ara_sayfasi(kutuphane, BUGUN, sorgu)


def test_yukleme_sayfasi(kutuphane: Kutuphane) -> None:
    """Veri yükleme sayfası dosya başına sayıları ve atlama nedenlerini gösterir."""
    html = yukleme_sayfasi(kutuphane, BUGUN, {})
    assert "4 satır atlandı" in html
    assert "sütunu eksik" in html
    assert "U99" in html


def test_kullanici_girdisi_html_olarak_calismaz(kutuphane: Kutuphane) -> None:
    """Forma yazılan <script> etiketi kaçışlanır (escape), sayfada kod olarak çalışmaz."""
    html = ara_sayfasi(kutuphane, BUGUN, {"ara": "<script>alert(1)</script>"})
    assert "<script>alert(1)</script>" not in html
    assert "&lt;script&gt;" in html


@pytest.fixture
def adres(kutuphane: Kutuphane) -> Iterator[str]:
    """Boş bir portta gerçek sunucuyu arka planda başlatır, test bitince kapatır."""
    sunucu = sunucu_olustur(kutuphane, BUGUN, 0)  # 0: işletim sistemi boş port seçer
    is_parcacigi = threading.Thread(target=sunucu.serve_forever, daemon=True)
    is_parcacigi.start()
    yield f"http://127.0.0.1:{sunucu.server_address[1]}"
    sunucu.shutdown()
    sunucu.server_close()


@pytest.mark.parametrize("yol", ["/", "/gecikenler", "/uye?uye=U01", "/ara?ara=kurk", "/yukleme"])
def test_sunucu_sayfalari(adres: str, yol: str) -> None:
    """Menüdeki her sayfa sunucudan 200 koduyla HTML olarak gelir."""
    with urllib.request.urlopen(f"{adres}{yol}") as cevap:
        assert cevap.status == 200
        assert cevap.headers["Content-Type"].startswith("text/html")


def test_sunucu_css_ve_json(adres: str) -> None:
    """Sunucu CSS dosyasını ve JSON raporu doğru içerik türüyle verir."""
    with urllib.request.urlopen(f"{adres}/base.css") as cevap:
        assert cevap.headers["Content-Type"].startswith("text/css")
    with urllib.request.urlopen(f"{adres}/rapor.json") as cevap:
        assert json.loads(cevap.read().decode("utf-8"))["toplam_ceza"] == "590.00"


def test_sunucu_bilinmeyen_adres_404(adres: str) -> None:
    """Tanımsız adres 404 döner."""
    with pytest.raises(urllib.error.HTTPError) as hata:
        urllib.request.urlopen(f"{adres}/olmayan")
    assert hata.value.code == 404
