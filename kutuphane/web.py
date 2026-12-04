"""Web arayüzü: aynı raporları tarayıcıda, sol menülü beş sayfalık bir panel olarak gösterir.

Yalnızca Python'un standart kütüphanesi (http.server) kullanılır, dış bağımlılık yok.
Bu modül de menü gibi bir "arayüz" katmanıdır: hesap yapmaz, cekirdek ve rapor
fonksiyonlarını çağırıp sonucu HTML'e döker. Tasarım: Sympory UI (static/base.css).

Sayfalar:  /  Genel Bakış · /gecikenler · /uye · /ara · /yukleme  (+ /rapor.json)
"""

import json
import sys
from collections.abc import Callable
from datetime import date
from decimal import Decimal
from functools import partial
from html import escape
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from kutuphane.cekirdek import iade_edilmemis_oduncler, istatistik, kitap_ara, uye_toplam_ceza
from kutuphane.model import Kitap, Kutuphane
from kutuphane.rapor import geciken_satirlari, json_rapor, uye_cezalari

CSS_YOLU = Path(__file__).parent / "static" / "base.css"

# Sol menüdeki sayfalar: (adres, menüde görünen ad). Sıra menüdeki sıradır.
MENU = [
    ("/", "Genel Bakış"),
    ("/gecikenler", "Geciken ödünçler"),
    ("/uye", "Üye cezası"),
    ("/ara", "Kitap ara"),
    ("/yukleme", "Veri yükleme"),
]


def tl(tutar: Decimal) -> str:
    """Decimal tutarı Türkçe yazımla gösterir: Decimal("242.50") → "242,50 TL"."""
    return f"{tutar} TL".replace(".", ",")


def avatar_harfleri(kutuphane: Kutuphane, uye_id: str) -> str:
    """Avatar için üyenin ad-soyad baş harflerini döndürür ("Ayşe Yılmaz" → "AY").

    Kayıtsız üyenin adı bilinmediği için "?" döner.
    """
    uye = kutuphane.uyeler.get(uye_id)
    if uye is None:
        return "?"
    return (uye.ad[0] + uye.soyad[0]).upper()


def kisi_hucresi(kutuphane: Kutuphane, uye_id: str, alt_bilgi: str) -> str:
    """Tablolarda kullanılan "avatar + ad + alt bilgi" hücresini döndürür."""
    return (
        f'<div class="person"><div class="avatar">{escape(avatar_harfleri(kutuphane, uye_id))}</div>'
        f"<div><strong>{escape(kutuphane.uye_adi(uye_id))}</strong>"
        f"<span>{escape(alt_bilgi)}</span></div></div>"
    )


def kart(baslik: str, govde: str, sag: str = "") -> str:
    """Başlıklı bir kart döndürür; `sag` başlığın sağındaki küçük metindir."""
    return (
        f'<div class="card"><div class="card-head"><h2>{baslik}</h2>'
        f'<span class="muted small">{sag}</span></div>{govde}</div>'
    )


def bos_durum(baslik: str, aciklama: str = "") -> str:
    """Gösterilecek kayıt olmadığında tablo yerine konan açıklama kutusunu döndürür."""
    return f'<div class="empty"><h3>{baslik}</h3><p>{aciklama}</p></div>'


def tablo(basliklar: list[str], satirlar: list[str]) -> str:
    """Başlık listesinden ve hazır <tr> satırlarından bir tablo döndürür."""
    bas = "".join(f"<th>{b}</th>" for b in basliklar)
    return (
        f'<div class="table-wrap"><table class="table"><thead><tr>{bas}</tr></thead>'
        f'<tbody>{"".join(satirlar)}</tbody></table></div>'
    )


def iskelet(kutuphane: Kutuphane, aktif: str, baslik: str, aciklama: str, icerik: str) -> str:
    """Her sayfanın ortak çerçevesi: sol menü, üst başlık ve ortadaki içerik."""
    menu = "".join(
        f'<a class="nav-item{" active" if yol == aktif else ""}" href="{yol}"><span>{ad}</span></a>'
        for yol, ad in MENU
    )
    return f"""<!DOCTYPE html>
<html lang="tr">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{baslik} · Kütüphane Paneli</title>
<link rel="stylesheet" href="/base.css">
<style>
  a.nav-item, a.btn, .table a {{ text-decoration: none; }}
  .table a {{ color: inherit; }}
  .table td.num {{ white-space: nowrap; }}
  .sorgu-formu {{ display: flex; gap: 8px; }}
</style>
</head>
<body>
<div class="app">
  <aside class="sidebar" id="sidebar">
    <div class="brand">
      <div class="brand-mark"><svg viewBox="0 0 32 32" aria-hidden="true"><path d="M7 7h7a3 3 0 0 1 3 3v15a2 2 0 0 0-2-2H7zM25 7h-6a3 3 0 0 0-3 3" stroke="currentColor" stroke-width="2.4" fill="none" stroke-linecap="round" stroke-linejoin="round"/></svg></div>
      <div><div class="brand-name">Kütüphane</div><div class="brand-sub">Gecikme ve ceza takibi</div></div>
    </div>
    <nav class="nav">{menu}</nav>
    <div class="sidebar-foot">
      <div class="status ok"><span class="status-dot"></span>{len(kutuphane.oduncler)} ödünç yüklendi</div>
      <button class="theme-toggle" onclick="temaDegistir()">Tema</button>
    </div>
  </aside>
  <main class="main">
    <header class="topbar">
      <button class="menu-btn" onclick="document.getElementById('sidebar').classList.toggle('open')" aria-label="Menü">☰</button>
      <div class="topbar-title"><h1>{baslik}</h1><p>{aciklama}</p></div>
      <div class="topbar-actions"><a class="btn btn-primary" href="/rapor.json" download="rapor.json">JSON rapor indir</a></div>
    </header>
    <section class="view active">
{icerik}
    </section>
  </main>
</div>
<script>
  function temaDegistir() {{
    const kok = document.documentElement;
    kok.dataset.theme = kok.dataset.theme === 'dark' ? 'light' : 'dark';
    try {{ localStorage.setItem('tema', kok.dataset.theme); }} catch (e) {{ }}
  }}
  try {{ if (localStorage.getItem('tema') === 'dark') document.documentElement.dataset.theme = 'dark'; }} catch (e) {{ }}
</script>
</body>
</html>"""


# ---------------------------------------------------------------- sayfalar
# Her sayfa fonksiyonu aynı imzaya sahiptir: (kutuphane, bugun, sorgu) -> HTML metni.
# `sorgu`, adresteki ?uye=U01 gibi parametrelerin sözlüğüdür.


def genel_bakis_sayfasi(kutuphane: Kutuphane, bugun: date, sorgu: dict[str, str]) -> str:
    """Genel Bakış: uyarı bandı, dört özet sayı ve üye bazında toplam cezalar."""
    ozet = istatistik(kutuphane.oduncler, bugun)
    en_cok = "—"
    if ozet.en_cok_geciken_uye is not None:
        en_cok = escape(kutuphane.uye_adi(ozet.en_cok_geciken_uye))

    atlanan = sum(len(nedenler) for nedenler in kutuphane.atlananlar.values())
    bant = ""
    if atlanan or kutuphane.uyarilar:
        bant = (
            f'<div class="banner banner-warn"><strong>Dikkat:</strong> {atlanan} bozuk satır '
            f"atlandı, {len(kutuphane.uyarilar)} kayıt uyarıyla yüklendi. "
            '<a class="link" href="/yukleme">Ayrıntı →</a></div>'
        )

    geciken_sinifi = "stat-danger" if ozet.geciken_sayisi else ""
    ozet_html = f"""
<div class="stats">
  <div class="stat {geciken_sinifi}"><div class="stat-label">Geciken ödünç</div>
    <div class="stat-value num">{ozet.geciken_sayisi}</div><div class="stat-sub">14 günü aşan</div></div>
  <div class="stat stat-warn"><div class="stat-label">Ortalama gecikme</div>
    <div class="stat-value num">{str(ozet.ortalama_gecikme).replace(".", ",")}</div>
    <div class="stat-sub">gün, geciken başına</div></div>
  <div class="stat stat-warn"><div class="stat-label">Toplam ceza</div>
    <div class="stat-value num">{str(ozet.toplam_ceza).replace(".", ",")}</div>
    <div class="stat-sub">TL · günlük 2,50 TL</div></div>
  <div class="stat stat-muted"><div class="stat-label">En çok geciken</div>
    <div class="stat-value" style="font-size:20px">{en_cok}</div>
    <div class="stat-sub">toplam gecikme gününe göre</div></div>
</div>"""

    cezalar = uye_cezalari(kutuphane, bugun)
    satirlar = [
        f'<tr><td><a href="/uye?uye={escape(uye_id)}">{kisi_hucresi(kutuphane, uye_id, uye_id)}</a></td>'
        f'<td class="num"><strong>{tl(ceza)}</strong></td></tr>'
        for uye_id, ceza in cezalar.items()
    ]
    govde = tablo(["Üye", "Toplam ceza"], satirlar) if satirlar else bos_durum("Cezalı üye yok")
    toplamlar = kart("Üye bazında toplam ceza — en yüksekten", govde, f"{len(satirlar)} üye")

    return iskelet(
        kutuphane, "/", "Genel Bakış",
        f"Ödünç kayıtları {bugun.strftime('%d.%m.%Y')} tarihine göre hesaplandı · limit 14 gün",
        bant + ozet_html + toplamlar,
    )


def gecikenler_sayfasi(kutuphane: Kutuphane, bugun: date, sorgu: dict[str, str]) -> str:
    """Geciken ödünçler: en çok gecikenden başlayarak tablo (CLI'deki --gecikenler)."""
    satirlar = []
    for satir in geciken_satirlari(kutuphane, bugun):
        if satir.odunc.iade_edildi_mi():
            durum = '<span class="badge neutral">İade edildi</span>'
        else:
            durum = '<span class="badge danger">Üyede</span>'
        alt = f"{satir.odunc.uye_id} · {satir.odunc.odunc_id}"
        satirlar.append(
            f"<tr><td>{kisi_hucresi(kutuphane, satir.odunc.uye_id, alt)}</td>"
            f"<td>{escape(satir.kitap_adi)}</td>"
            f'<td class="num">{satir.odunc.alis_tarihi.strftime("%d.%m.%Y")}</td>'
            f"<td>{durum}</td>"
            f'<td class="num">{satir.gecikme} gün</td>'
            f'<td class="num"><strong>{tl(satir.ceza)}</strong></td></tr>'
        )
    if satirlar:
        govde = tablo(["Üye", "Kitap", "Alış", "Durum", "Gecikme", "Ceza"], satirlar)
    else:
        govde = bos_durum("Geciken ödünç yok", "Bütün kitaplar süresinde.")
    return iskelet(
        kutuphane, "/gecikenler", "Geciken ödünçler",
        "14 günü aşan ödünçler; iade edilenlerde gecikme iade tarihine kadar sayılır",
        kart("En çok gecikenden başlayarak", govde, f"{len(satirlar)} kayıt"),
    )


def uye_sayfasi(kutuphane: Kutuphane, bugun: date, sorgu: dict[str, str]) -> str:
    """Üye cezası: ID ile sorgu formu, sonucu ve bütün üyelerin listesi (CLI'deki --ceza)."""
    uye_id = sorgu.get("uye", "").upper()
    sonuc = ""
    if uye_id and kutuphane.uye_biliniyor_mu(uye_id):
        ceza = uye_toplam_ceza(uye_id, kutuphane.oduncler, bugun)
        if ceza:
            rozet = '<span class="badge danger">Ceza var</span>'
        else:
            rozet = '<span class="badge success">Ceza yok</span>'
        sonuc = f"""
  <div class="card-section">
    <div class="kicker"><span>{escape(kutuphane.uye_adi(uye_id))}</span><span>{escape(uye_id)}</span></div>
    <div style="display:flex;justify-content:space-between;align-items:flex-end">
      <div class="big-number">{str(ceza).replace(".", ",")}<small> TL</small></div>{rozet}</div>
  </div>"""
    elif uye_id:
        sonuc = (
            f'<div class="card-section"><div class="banner banner-warn"><strong>{escape(uye_id)}</strong>'
            " adlı bir üye bulunamadı.</div></div>"
        )
    form = f"""
<div class="card">
  <div class="card-section">
    <div class="kicker"><span>Üye cezası sorgula</span><span>örn. U01</span></div>
    <form method="get" action="/uye" class="sorgu-formu">
      <input name="uye" placeholder="Üye ID" value="{escape(uye_id)}" aria-label="Üye ID">
      <button class="btn btn-primary">Sorgula</button>
    </form>
  </div>{sonuc}
</div>"""

    # Kayıtlı üyeler + (Karar 2-b) yalnızca ödünç kaydında geçen kayıtsız üyeler.
    idler = list(kutuphane.uyeler)
    idler += sorted({o.uye_id for o in kutuphane.oduncler} - set(idler))
    satirlar = []
    for kimlik in idler:
        uye = kutuphane.uyeler.get(kimlik)
        alt = uye.eposta if uye else "kayıtlı değil"
        oduncleri = [o for o in kutuphane.oduncler if o.uye_id == kimlik]
        elinde = sum(1 for o in oduncleri if not o.iade_edildi_mi())
        satirlar.append(
            f'<tr><td><a href="/uye?uye={escape(kimlik)}">{kisi_hucresi(kutuphane, kimlik, alt)}</a></td>'
            f'<td class="num">{escape(kimlik)}</td><td class="num">{len(oduncleri)}</td>'
            f'<td class="num">{elinde}</td>'
            f'<td class="num"><strong>{tl(uye_toplam_ceza(kimlik, kutuphane.oduncler, bugun))}</strong></td></tr>'
        )
    liste = kart(
        "Bütün üyeler — sorgulamak için tıklayın",
        tablo(["Üye", "ID", "Ödünç", "Elinde", "Toplam ceza"], satirlar),
        f"{len(satirlar)} üye",
    )
    return iskelet(
        kutuphane, "/uye", "Üye cezası",
        "Bir üyenin bütün ödünçlerindeki cezaların toplamı", form + liste,
    )


def kitap_durumu(kutuphane: Kutuphane, kitap: Kitap, bugun: date) -> str:
    """Kitap rafta mı, yoksa kimde ve kaç gündür orada mı — rozet olarak döndürür."""
    acik = iade_edilmemis_oduncler(kitap.kitap_id, kutuphane.oduncler)
    if not acik:
        return '<span class="badge success">Rafta</span>'
    return " ".join(
        f'<span class="badge warning">{escape(kutuphane.uye_adi(o.uye_id))} · '
        f"{o.gun_sayisi(bugun)} gündür</span>"
        for o in acik
    )


def ara_sayfasi(kutuphane: Kutuphane, bugun: date, sorgu: dict[str, str]) -> str:
    """Kitap ara: başlıkta arama; arama yoksa bütün kitaplar listelenir (CLI'deki --ara)."""
    aranan = sorgu.get("ara", "")
    kitaplar = list(kutuphane.kitaplar.values())
    if aranan:
        kitaplar = kitap_ara(kitaplar, aranan)
        baslik = f'"{escape(aranan)}" için sonuçlar'
    else:
        baslik = "Bütün kitaplar"
    form = f"""
<div class="card"><div class="card-section">
  <div class="kicker"><span>Kitap ara</span><span>büyük/küçük harf ve Türkçe karakter fark etmez</span></div>
  <form method="get" action="/ara" class="sorgu-formu">
    <input name="ara" placeholder="örn. kurk" value="{escape(aranan)}" aria-label="Kitap adı">
    <button class="btn btn-primary">Ara</button>
  </form>
</div></div>"""
    satirlar = [
        f"<tr><td><strong>{escape(k.baslik)}</strong></td><td>{escape(k.yazar)}</td>"
        f'<td class="num">{k.yil}</td><td>{kitap_durumu(kutuphane, k, bugun)}</td></tr>'
        for k in kitaplar
    ]
    if satirlar:
        govde = tablo(["Başlık", "Yazar", "Yıl", "Durum"], satirlar)
    else:
        govde = bos_durum("Eşleşen kitap yok", "Başka bir kelimeyle deneyin.")
    return iskelet(
        kutuphane, "/ara", "Kitap ara", "Kitabın rafta mı yoksa hangi üyede mi olduğunu gösterir",
        form + kart(baslik, govde, f"{len(satirlar)} kitap"),
    )


def yukleme_sayfasi(kutuphane: Kutuphane, bugun: date, sorgu: dict[str, str]) -> str:
    """Veri yükleme: her CSV'den kaç kayıt okunduğu, atlanan satırlar ve nedenleri."""
    okunan = {
        "uyeler.csv": len(kutuphane.uyeler),
        "kitaplar.csv": len(kutuphane.kitaplar),
        "odunc.csv": len(kutuphane.oduncler),
    }
    satirlar = []
    for dosya, adet in okunan.items():
        atlanan = len(kutuphane.atlananlar.get(dosya, []))
        if atlanan:
            durum = f'<span class="badge warning">{atlanan} satır atlandı</span>'
        else:
            durum = '<span class="badge success">Sorunsuz</span>'
        satirlar.append(
            f'<tr><td class="num">{dosya}</td><td class="num">{adet}</td>'
            f'<td class="num">{atlanan}</td><td>{durum}</td></tr>'
        )
    dosyalar = kart("Dosyalar", tablo(["Dosya", "Okunan kayıt", "Atlanan satır", "Durum"], satirlar))

    maddeler = [
        f'<li class="bad"><strong>{escape(dosya)}</strong> · {escape(neden)}</li>'
        for dosya, nedenler in kutuphane.atlananlar.items()
        for neden in nedenler
    ]
    maddeler += [f"<li>{escape(uyari)} — yine de yüklendi</li>" for uyari in kutuphane.uyarilar]
    if maddeler:
        govde = f'<div class="card-pad"><ul class="reasons">{"".join(maddeler)}</ul></div>'
    else:
        govde = bos_durum("Sorun yok", "Bütün satırlar okundu.")
    nedenler = kart(
        "Atlanan satırlar ve uyarılar",
        govde,
        "kırmızı: atlandı · turuncu: uyarıyla yüklendi",
    )
    return iskelet(
        kutuphane, "/yukleme", "Veri yükleme",
        "Bozuk satırlar programı durdurmaz: atlanır, sayılır ve nedeni burada gösterilir",
        dosyalar + nedenler,
    )


SayfaFonksiyonu = Callable[[Kutuphane, date, dict[str, str]], str]
SAYFALAR: dict[str, SayfaFonksiyonu] = {
    "/": genel_bakis_sayfasi,
    "/gecikenler": gecikenler_sayfasi,
    "/uye": uye_sayfasi,
    "/ara": ara_sayfasi,
    "/yukleme": yukleme_sayfasi,
}


# ---------------------------------------------------------------- sunucu


class IstekIsleyici(BaseHTTPRequestHandler):
    """Tarayıcıdan gelen her GET isteğine sayfa, CSS veya JSON rapor ile cevap verir."""

    def __init__(self, kutuphane: Kutuphane, bugun: date, *args: object) -> None:
        """Veriyi saklar; ardından isteği işleyen üst sınıf kurucusunu çağırır.

        BaseHTTPRequestHandler isteği kendi __init__'i içinde işlediği için
        kutuphane ve bugun ondan ÖNCE atanmalıdır.
        """
        self.kutuphane = kutuphane
        self.bugun = bugun
        super().__init__(*args)

    def do_GET(self) -> None:
        """İstenen adrese göre doğru içeriği gönderir; bilinmeyen adrese 404 döner.

        Metodun adı http.server'ın kuralıdır: GET isteği gelince do_GET çağrılır.
        """
        adres = urlparse(self.path)
        sayfa_fonksiyonu = SAYFALAR.get(adres.path)
        if sayfa_fonksiyonu is not None:
            # ?uye=U01 → {"uye": "U01"}; parse_qs her anahtar için liste verir, ilkini alıyoruz.
            sorgu = {anahtar: degerler[0].strip() for anahtar, degerler in parse_qs(adres.query).items()}
            html = sayfa_fonksiyonu(self.kutuphane, self.bugun, sorgu)
            self.cevap_gonder(200, "text/html; charset=utf-8", html.encode("utf-8"))
        elif adres.path == "/base.css":
            self.cevap_gonder(200, "text/css; charset=utf-8", CSS_YOLU.read_bytes())
        elif adres.path == "/rapor.json":
            metin = json.dumps(json_rapor(self.kutuphane, self.bugun), ensure_ascii=False, indent=2)
            self.cevap_gonder(200, "application/json; charset=utf-8", metin.encode("utf-8"))
        else:
            self.cevap_gonder(404, "text/plain; charset=utf-8", "Sayfa bulunamadı".encode("utf-8"))

    def cevap_gonder(self, kod: int, icerik_turu: str, govde: bytes) -> None:
        """HTTP durum kodunu, başlıkları ve gövdeyi tarayıcıya yazar."""
        self.send_response(kod)
        self.send_header("Content-Type", icerik_turu)
        self.send_header("Content-Length", str(len(govde)))
        self.end_headers()
        self.wfile.write(govde)


def sunucu_olustur(kutuphane: Kutuphane, bugun: date, port: int) -> ThreadingHTTPServer:
    """Yalnızca bu bilgisayardan (127.0.0.1) erişilebilen web sunucusunu kurar.

    partial, IstekIsleyici'nin ilk iki argümanını (kutuphane, bugun) önceden doldurur;
    sunucu her istekte kalan argümanları kendisi verir.
    """
    return ThreadingHTTPServer(("127.0.0.1", port), partial(IstekIsleyici, kutuphane, bugun))


def web_baslat(kutuphane: Kutuphane, bugun: date, port: int) -> int:
    """Web sunucusunu başlatır, Ctrl+C'ye kadar çalıştırır; çıkış kodu döndürür."""
    # Veri hatası varsa (ValueError) sunucu açılmadan burada ortaya çıksın.
    genel_bakis_sayfasi(kutuphane, bugun, {})
    try:
        sunucu = sunucu_olustur(kutuphane, bugun, port)
    except OSError as hata:
        print(f"Hata: {port} portunda sunucu açılamadı ({hata}).", file=sys.stderr)
        return 1
    print(f"Web arayüzü: http://127.0.0.1:{port}  (durdurmak için Ctrl+C)")
    try:
        sunucu.serve_forever()
    except KeyboardInterrupt:
        print("\nSunucu durduruldu.")
    finally:
        sunucu.server_close()
    return 0
