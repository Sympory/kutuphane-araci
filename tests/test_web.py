"""web.py testleri: HTML sayfa içeriği ve gerçek bir yerel sunucuya yapılan istekler."""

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
from kutuphane.web import sayfa, sunucu_olustur, tl

BUGUN = date(2026, 12, 4)


@pytest.fixture
def kutuphane() -> Kutuphane:
    """Depodaki örnek veri."""
    return verileri_yukle(Path(__file__).parent.parent / "veri")


def test_tl_turkce_yazim() -> None:
    """Tutar virgüllü yazılır."""
    assert tl(Decimal("242.50")) == "242,50 TL"


def test_sayfa_icerigi(kutuphane: Kutuphane) -> None:
    """Ana sayfada özet sayılar, geciken üye ve uyarı bandı görünür."""
    html = sayfa(kutuphane, BUGUN)
    assert "590,00" in html
    assert "Emre Çelik" in html
    assert "4 bozuk satır atlandı" in html


@pytest.mark.parametrize(
    ("uye_id", "aranan", "beklenen"),
    [
        ("U01", "", "110,00<small> TL</small>"),
        ("U98", "", "adlı bir üye bulunamadı"),
        ("", "kurk", "Ayşe Yılmaz</strong> üyesinde"),
        ("", "harry", "eşleşen kitap yok"),
    ],
)
def test_sayfa_formlar(kutuphane: Kutuphane, uye_id: str, aranan: str, beklenen: str) -> None:
    """Üye sorgusu ve kitap araması sonuçları sayfaya yazılır."""
    assert beklenen in sayfa(kutuphane, BUGUN, uye_id, aranan)


def test_kullanici_girdisi_html_olarak_calismaz(kutuphane: Kutuphane) -> None:
    """Forma yazılan <script> etiketi kaçışlanır (escape), sayfada kod olarak çalışmaz."""
    html = sayfa(kutuphane, BUGUN, aranan="<script>alert(1)</script>")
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


def test_sunucu_sayfa_css_ve_json(adres: str) -> None:
    """Sunucu sayfayı, CSS dosyasını ve JSON raporu doğru içerik türüyle verir."""
    with urllib.request.urlopen(f"{adres}/?uye=u01") as cevap:
        assert cevap.status == 200
        assert "110,00" in cevap.read().decode("utf-8")
    with urllib.request.urlopen(f"{adres}/base.css") as cevap:
        assert cevap.headers["Content-Type"].startswith("text/css")
    with urllib.request.urlopen(f"{adres}/rapor.json") as cevap:
        assert json.loads(cevap.read().decode("utf-8"))["toplam_ceza"] == "590.00"


def test_sunucu_bilinmeyen_adres_404(adres: str) -> None:
    """Tanımsız adres 404 döner."""
    with pytest.raises(urllib.error.HTTPError) as hata:
        urllib.request.urlopen(f"{adres}/olmayan")
    assert hata.value.code == 404
