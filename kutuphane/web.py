"""Web arayüzü: aynı raporları tarayıcıda tek sayfalık bir panel olarak gösterir.

Yalnızca Python'un standart kütüphanesi (http.server) kullanılır, dış bağımlılık yok.
Bu modül de menü gibi bir "arayüz" katmanıdır: hesap yapmaz, cekirdek ve rapor
fonksiyonlarını çağırıp sonucu HTML'e döker. Tasarım: Sympory UI (static/base.css).
"""

import json
import sys
from datetime import date
from decimal import Decimal
from functools import partial
from html import escape
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from kutuphane.cekirdek import iade_edilmemis_oduncler, istatistik, kitap_ara, uye_toplam_ceza
from kutuphane.model import Kutuphane
from kutuphane.rapor import geciken_satirlari, json_rapor, uye_cezalari

CSS_YOLU = Path(__file__).parent / "static" / "base.css"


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


def ozet_kartlari(kutuphane: Kutuphane, bugun: date) -> str:
    """Sayfanın üstündeki dört özet sayıyı (istatistik ek özelliği) HTML olarak döndürür."""
    ozet = istatistik(kutuphane.oduncler, bugun)
    en_cok = "—"
    if ozet.en_cok_geciken_uye is not None:
        en_cok = escape(kutuphane.uye_adi(ozet.en_cok_geciken_uye))
    geciken_sinifi = "stat-danger" if ozet.geciken_sayisi else ""
    return f"""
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
    <div class="stat-value" style="font-size:20px">{en_cok}</div><div class="stat-sub">toplam gecikme gününe göre</div></div>
</div>"""


def geciken_tablosu(kutuphane: Kutuphane, bugun: date) -> str:
    """Geciken ödünçler kartını (tablo ya da boş durum) HTML olarak döndürür."""
    satirlar = geciken_satirlari(kutuphane, bugun)
    if not satirlar:
        govde = '<div class="empty"><h3>Geciken ödünç yok</h3><p>Bütün kitaplar süresinde.</p></div>'
    else:
        tablo_satirlari = []
        for satir in satirlar:
            if satir.odunc.iade_edildi_mi():
                durum = '<span class="badge neutral">İade edildi</span>'
            else:
                durum = '<span class="badge danger">Üyede</span>'
            tablo_satirlari.append(
                f"""<tr>
  <td><div class="person"><div class="avatar">{escape(avatar_harfleri(kutuphane, satir.odunc.uye_id))}</div>
    <div><strong>{escape(satir.uye_adi)}</strong><span>{escape(satir.odunc.uye_id)} · {escape(satir.odunc.odunc_id)}</span></div></div></td>
  <td>{escape(satir.kitap_adi)}</td>
  <td>{durum}</td>
  <td class="num">{satir.gecikme} gün</td>
  <td class="num"><strong>{tl(satir.ceza)}</strong></td>
</tr>"""
            )
        govde = f"""<div class="table-wrap"><table class="table">
<thead><tr><th>Üye</th><th>Kitap</th><th>Durum</th><th>Gecikme</th><th>Ceza</th></tr></thead>
<tbody>{"".join(tablo_satirlari)}</tbody></table></div>"""
    return f"""
<div class="card" id="gecikenler">
  <div class="card-head"><h2>Geciken ödünçler — en çok gecikenden başlayarak</h2>
    <span class="muted small">{len(satirlar)} kayıt</span></div>
  {govde}
</div>"""


def uye_sorgu_karti(kutuphane: Kutuphane, bugun: date, uye_id: str) -> str:
    """Üye cezası sorgu formunu ve (sorgu yapıldıysa) sonucunu HTML olarak döndürür."""
    sonuc = ""
    if uye_id and kutuphane.uye_biliniyor_mu(uye_id):
        ceza = uye_toplam_ceza(uye_id, kutuphane.oduncler, bugun)
        rozet = '<span class="badge danger">Ceza var</span>' if ceza else (
            '<span class="badge success">Ceza yok</span>'
        )
        sonuc = f"""
  <div class="card-section">
    <div class="kicker"><span>{escape(kutuphane.uye_adi(uye_id))}</span><span>{escape(uye_id)}</span></div>
    <div style="display:flex;justify-content:space-between;align-items:flex-end">
      <div class="big-number">{str(ceza).replace(".", ",")}<small> TL</small></div>{rozet}</div>
  </div>"""
    elif uye_id:
        sonuc = f"""
  <div class="card-section"><div class="banner banner-warn">
    <strong>{escape(uye_id)}</strong> adlı bir üye bulunamadı.</div></div>"""
    return f"""
<div class="card-section" id="uye">
  <div class="kicker"><span>Üye cezası sorgula</span></div>
  <form method="get" action="/#uye" style="display:flex;gap:8px">
    <input name="uye" placeholder="Üye ID (örn. U01)" value="{escape(uye_id)}" aria-label="Üye ID">
    <button class="btn btn-primary">Sorgula</button>
  </form>
</div>{sonuc}"""


def arama_karti(kutuphane: Kutuphane, aranan: str) -> str:
    """Kitap arama formunu ve (arama yapıldıysa) sonuçları HTML olarak döndürür."""
    sonuc = ""
    if aranan:
        bulunanlar = kitap_ara(list(kutuphane.kitaplar.values()), aranan)
        if not bulunanlar:
            sonuc = f'<p class="muted small">"{escape(aranan)}" ile eşleşen kitap yok.</p>'
        maddeler = []
        for kitap in bulunanlar:
            acik = iade_edilmemis_oduncler(kitap.kitap_id, kutuphane.oduncler)
            if acik:
                kimde = ", ".join(escape(kutuphane.uye_adi(o.uye_id)) for o in acik)
                maddeler.append(f'<li class="bad">{escape(kitap.etiket())} — <strong>{kimde}</strong> üyesinde</li>')
            else:
                maddeler.append(f'<li class="ok">{escape(kitap.etiket())} — rafta</li>')
        if maddeler:
            sonuc = f'<ul class="reasons">{"".join(maddeler)}</ul>'
    return f"""
<div class="card-section" id="ara">
  <div class="kicker"><span>Kitap ara</span><span>başlıkta</span></div>
  <form method="get" action="/#ara" style="display:flex;gap:8px;margin-bottom:12px">
    <input name="ara" placeholder="örn. kurk" value="{escape(aranan)}" aria-label="Kitap adı">
    <button class="btn btn-primary">Ara</button>
  </form>
  {sonuc}
</div>"""


def uye_toplamlari_karti(kutuphane: Kutuphane, bugun: date) -> str:
    """Üye bazında toplam cezalar kartını HTML olarak döndürür."""
    cezalar = uye_cezalari(kutuphane, bugun)
    satirlar = "".join(
        f'<tr><td>{escape(kutuphane.uye_adi(uye_id))} <span class="muted small">{escape(uye_id)}</span></td>'
        f'<td class="num">{tl(ceza)}</td></tr>'
        for uye_id, ceza in cezalar.items()
    )
    if not satirlar:
        govde = '<div class="empty"><h3>Cezalı üye yok</h3></div>'
    else:
        govde = f'<div class="table-wrap"><table class="table"><thead><tr><th>Üye</th><th>Toplam ceza</th></tr></thead><tbody>{satirlar}</tbody></table></div>'
    return f'<div class="card"><div class="card-head"><h2>Üye bazında toplam ceza</h2></div>{govde}</div>'


def yukleme_karti(kutuphane: Kutuphane) -> str:
    """CSV yüklemesinde atlanan satırları ve uyarıları gösteren kartı HTML olarak döndürür."""
    maddeler = [
        f'<li class="bad">{escape(dosya)} · {escape(neden)}</li>'
        for dosya, nedenler in kutuphane.atlananlar.items()
        for neden in nedenler
    ]
    maddeler += [f"<li>{escape(uyari)} (yine de yüklendi)</li>" for uyari in kutuphane.uyarilar]
    if not maddeler:
        govde = '<div class="empty"><h3>Sorun yok</h3><p>Bütün satırlar okundu.</p></div>'
    else:
        govde = f'<div class="card-pad"><ul class="reasons">{"".join(maddeler)}</ul></div>'
    return f'<div class="card"><div class="card-head"><h2>Veri yükleme raporu</h2></div>{govde}</div>'


def sayfa(kutuphane: Kutuphane, bugun: date, uye_id: str = "", aranan: str = "") -> str:
    """Bütün paneli tek bir HTML sayfası olarak döndürür (saf fonksiyon, test edilebilir)."""
    atlanan = sum(len(n) for n in kutuphane.atlananlar.values())
    uyari_bandi = ""
    if atlanan or kutuphane.uyarilar:
        uyari_bandi = (
            f'<div class="banner banner-warn"><strong>Dikkat:</strong> {atlanan} bozuk satır atlandı, '
            f'{len(kutuphane.uyarilar)} kayıt uyarıyla yüklendi. <a class="link" href="#yukleme">Ayrıntı →</a></div>'
        )
    return f"""<!DOCTYPE html>
<html lang="tr">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Kütüphane Paneli</title>
<link rel="stylesheet" href="/base.css">
<style>
  a.nav-item, a.btn {{ text-decoration: none; }}
  .table td.num {{ white-space: nowrap; }}
</style>
</head>
<body>
<div class="app">
  <aside class="sidebar" id="sidebar">
    <div class="brand">
      <div class="brand-mark"><svg viewBox="0 0 32 32" aria-hidden="true"><path d="M7 7h7a3 3 0 0 1 3 3v15a2 2 0 0 0-2-2H7zM25 7h-6a3 3 0 0 0-3 3" stroke="currentColor" stroke-width="2.4" fill="none" stroke-linecap="round" stroke-linejoin="round"/></svg></div>
      <div><div class="brand-name">Kütüphane</div><div class="brand-sub">Gecikme ve ceza takibi</div></div>
    </div>
    <nav class="nav">
      <a class="nav-item active" href="#gecikenler"><span>Geciken ödünçler</span></a>
      <a class="nav-item" href="#uye"><span>Üye cezası</span></a>
      <a class="nav-item" href="#ara"><span>Kitap ara</span></a>
      <a class="nav-item" href="#yukleme"><span>Veri yükleme</span></a>
    </nav>
    <div class="sidebar-foot">
      <div class="status ok"><span class="status-dot"></span>{len(kutuphane.oduncler)} ödünç yüklendi</div>
      <button class="theme-toggle" onclick="temaDegistir()">Tema</button>
    </div>
  </aside>
  <main class="main">
    <header class="topbar">
      <button class="menu-btn" onclick="document.getElementById('sidebar').classList.toggle('open')" aria-label="Menü">☰</button>
      <div class="topbar-title"><h1>Genel Bakış</h1>
        <p>Ödünç kayıtları {bugun.strftime("%d.%m.%Y")} tarihine göre hesaplandı · limit 14 gün</p></div>
      <div class="topbar-actions"><a class="btn btn-primary" href="/rapor.json" download="rapor.json">JSON rapor indir</a></div>
    </header>
    <section class="view active">
      {uyari_bandi}
      {ozet_kartlari(kutuphane, bugun)}
      <div class="grid-2">
        <div class="card">{uye_sorgu_karti(kutuphane, bugun, uye_id)}</div>
        <div class="card">{arama_karti(kutuphane, aranan)}</div>
      </div>
      {geciken_tablosu(kutuphane, bugun)}
      <div class="grid-2" id="yukleme">
        {uye_toplamlari_karti(kutuphane, bugun)}
        {yukleme_karti(kutuphane)}
      </div>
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
        if adres.path == "/":
            sorgu = parse_qs(adres.query)
            uye_id = sorgu.get("uye", [""])[0].strip().upper()
            aranan = sorgu.get("ara", [""])[0].strip()
            html = sayfa(self.kutuphane, self.bugun, uye_id, aranan)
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
    sayfa(kutuphane, bugun)  # Veri hatası varsa (ValueError) sunucu açılmadan burada ortaya çıksın.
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
