# Kütüphane Yönetim Aracı

Üye, kitap ve ödünç kayıtlarını CSV dosyalarından okuyup gecikme günlerini ve ceza tutarlarını (TL) hesaplayan bir konsol uygulaması. Hem etkileşimli menüyle hem de komut satırı argümanlarıyla kullanılır; metin ve JSON rapor üretir. Bozuk CSV satırları programı durdurmaz, atlanır ve sayılır.

**Ceza kuralı:** ödünç süresi 14 gün; aşan her gün için 2,50 TL. Hesap `Decimal` ile yapılır ve kuruşa yuvarlanır. İade edilmiş kitapta gecikme iade tarihine kadar sayılır (bkz. Tasarım Günlüğü).

## Kurulum ve çalıştırma

Python 3.10 veya üstü gerekir. Tek dış bağımlılık testler için `pytest`:

```
pip install pytest
```

Komutlar depo kök klasöründen çalıştırılır (`veri/` klasörü varsayılan olarak buradan okunur):

| Komut | Ne yapar |
|---|---|
| `python -m kutuphane` | Etkileşimli menüyü açar |
| `python -m kutuphane --gecikenler` | Geciken ödünçleri ve üye bazında cezaları listeler |
| `python -m kutuphane --ceza U01` | Bir üyenin toplam cezasını gösterir |
| `python -m kutuphane --json rapor.json` | JSON rapor dosyası yazar |
| `python -m kutuphane --istatistik` | Ek özellik: ortalama gecikme, en çok geciken üye, toplam ceza |
| `python -m kutuphane --ara kurk` | Ek özellik: kitap başlığında arar, kitabın kimde olduğunu gösterir |
| `python -m kutuphane --web` | Ek: web panelini başlatır → tarayıcıda `http://127.0.0.1:8000` (`--port` ile değiştirilebilir, Ctrl+C ile durur) |
| `python -m pytest -q` | Testleri çalıştırır |

Ortak seçenekler:
- `--veri KLASOR` — CSV klasörü (varsayılan `veri`)
- `--bugun YYYY-AA-GG` — hesapta "bugün" sayılacak tarih. Örnek veri 2026-12-04'e göre hazırlandığı için aşağıdaki çıktılar `--bugun 2026-12-04` ile alınmıştır.

**Çıkış kodları:** `0` başarılı, `1` veri/işlem hatası (dosya yok, başlık hatalı, üye bulunamadı…), `2` hatalı argüman.

### Örnek çıktı

```
> python -m kutuphane --ceza U01 --bugun 2026-12-04
Uyarı: odunc.csv içinde 4 bozuk satır atlandı.
Uyarı: O20: 'U99' adlı üye kayıtlı değil (kayıt yine de yüklendi).
Ayşe Yılmaz (U01) — toplam ceza: 110.00 TL
```

```
> python -m kutuphane --gecikenler --bugun 2026-12-04
Kütüphane Raporu — 2026-12-04

Geciken ödünçler (9):
  O07  Emre Çelik               97 gün   242.50 TL  iade edilmedi  Suç ve Ceza — Fyodor Dostoyevski (1866)
  O20  (kayıtsız üye U99)       50 gün   125.00 TL  iade edilmedi  Çalıkuşu — Reşat Nuri Güntekin (1922)
  O01  Ayşe Yılmaz              31 gün    77.50 TL  iade edilmedi  Kürk Mantolu Madonna — Sabahattin Ali (1943)
  ...
Üye bazında toplam ceza:
  U04  Emre Çelik               242.50 TL
  ...
  Genel toplam: 590.00 TL
```

```
> python -m kutuphane --istatistik --bugun 2026-12-04
İstatistik — 2026-12-04
  Geciken ödünç sayısı : 9
  Ortalama gecikme     : 26.22 gün
  En çok geciken üye   : Emre Çelik (U04)
  Toplam ceza          : 590.00 TL
```

JSON raporda para tutarları metin olarak yazılır (`"ceza": "242.50"`), böylece kuruş hassasiyeti kaybolmaz.

### Veri dosyaları

```
uyeler.csv:   uye_id,ad,soyad,eposta
kitaplar.csv: kitap_id,baslik,yazar,yil
odunc.csv:    odunc_id,uye_id,kitap_id,alis_tarihi,iade_tarihi
```

Tarihler `YYYY-AA-GG` biçimindedir; `iade_tarihi` boşsa kitap hâlâ üyededir. `veri/odunc.csv` içinde bilerek bırakılmış 4 bozuk satır (geçersiz tarih, boş alan, eksik sütun, iade tarihi alıştan önce) ve kayıtlı olmayan bir üyeye (U99) ait 1 ödünç vardır.

## Klasör yapısı ve katmanlar

```
kutuphane/
  __init__.py    paket tanımı, sürüm
  __main__.py    `python -m kutuphane` giriş noktası
  model.py       Uye, Kitap, Odunc, Kutuphane veri sınıfları
  cekirdek.py    saf iş mantığı: gecikme, ceza, istatistik, arama
  veri.py        CSV okuma, satır doğrulama, bozuk satır atlama
  rapor.py       metin ve JSON rapor üretimi
  cli.py         argparse komutları ve çıkış kodları
  menu.py        etkileşimli menü döngüsü
  web.py         tarayıcı paneli (yalnızca standart kütüphane: http.server)
  static/        web panelinin stil dosyası
  hatalar.py     projeye özel istisnalar
veri/            örnek CSV dosyaları
tests/           pytest testleri
```

Bağımlılık yönü tek yönlüdür: `cli / menu / web → rapor / veri → cekirdek → model`. `cekirdek.py` dosya okumaz, ekrana yazmaz ve bugünün tarihini kendisi almaz; yalnızca parametre alıp değer döndürür. Bugünün tarihi programda yalnızca `cli.py` içinde alınır.

## Haftaların projedeki karşılığı

| Hafta | Konu | Projede nerede |
|---|---|---|
| 1–2 | koşul, döngü, girdi | `menu.py` — `while True` ile seç → işlem → tekrar; geçersiz girdi tekrar sorulur |
| 3 | sınıflar | `model.py` — `Uye`, `Kitap`, `Odunc`, `Kutuphane` ve metotları (`tam_ad`, `etiket`, `iade_edildi_mi`, `gun_sayisi`…) |
| 4 | modüller | `kutuphane/` paketi, görevine göre ayrılmış katmanlar |
| 5 | dosya / istisna / CLI | `veri.py` CSV okuma, `hatalar.py` özel istisnalar, `cli.py` argparse |
| 6 | kalite | tip ipuçları, docstring'ler, pytest (`parametrize`, `raises`, fixture'lar) |
| 7 | proje / Git | GitHub deposu, katman katman anlamlı commit'ler, `.gitignore` |
| 8 | veri katmanı | bozuk satır temizleme ve sayma, `Decimal` ceza, JSON çıktı |

## Ek özellik

`--istatistik` geciken ödünçlerin ortalama gecikme gününü, en çok geciken üyeyi ve toplam cezayı gösterir; `--ara` ise kitap başlığında büyük/küçük harf ve Türkçe karakter farkı gözetmeden arama yapıp kitabın kimde olduğunu listeler (ikisi de menüde de var). Ayrıca `--web` ile aynı raporlar, özet sayılar, üye cezası sorgusu ve kitap araması tarayıcıda tek sayfalık bir panelde gösterilir; dış kütüphane kullanılmadan Python'un `http.server` modülüyle sunulur.

## Tasarım Günlüğü

<!-- Bu bölümü kendi cümlelerinle yaz. Aşağıdaki sorular yol göstermek için; yazınca soruları silebilirsin. -->

### İş mantığını neden ayrı bir modüle koydum?
- `cekirdek.py` neden dosya okumuyor, `print` etmiyor? Bunun testlere faydası ne oldu?
- `bugun` tarihini neden parametre olarak veriyorum?

### Para hesabı
- Ceza neden `float` değil `Decimal`? `Decimal("2.50")` ile `Decimal(2.50)` farkı ne?
- Neden `ROUND_HALF_UP` seçtim?

### Bozuk veri
- Bozuk satırı neden atlıyorum da programı durdurmuyorum? Dosya yoksa neden farklı davranıyorum?
- Kayıtlı olmayan üyeye ait ödüncü neden yükleyip uyarı vermeyi seçtim?

### İade edilmiş kitapta gecikme
- Föydeki formül her zaman bugüne göre sayıyor. Ben neden iade tarihine göre saydım? Bu kararın sonucu ne oldu?

### Sınıflar ve veri yapısı
- Neden `dataclass` ve `frozen=True`?
- Satır doğrulamayı neden tek bir genel `ayristir(satir, sema)` fonksiyonuyla yaptım?

### Hata yönetimi ve çıkış kodları
- Neden kendi istisna sınıflarımı yazdım? Kullanıcı neden traceback görmüyor?
- Uyarılar neden stderr'e yazılıyor?

### Zorlandığım yer / tekrar yapsam neyi farklı yapardım?

## Yapay Zekâ Kullanımı

<!-- Bu bölümü kendi cümlelerinle yaz. Aşağıdaki tablo bu oturumdaki karar noktalarının ham kaydıdır. -->

### Nerede yardım aldım
- (Kendi cümlelerinle: hangi aşamalarda YZ'den kod/öneri aldın, hangi kısımları kendin kontrol ettin veya değiştirdin, testleri nasıl doğruladın.)

### YZ'nin önerip değiştirdiğim/reddettiğim kararlar ve nedeni

Taslak kayıt — kendi cümlelerinle yeniden yaz:

| Karar | YZ'nin önerisi | Benim seçimim |
|---|---|---|
| Model sınıfları | `dataclass(frozen=True, slots=True)` | Kabul ettim |
| İade edilmiş kitapta gecikme | İade tarihine göre say | Kabul ettim |
| Kayıtlı olmayan üye/kitaplı ödünç | Bozuk sayıp atla | **Reddettim** — yükleyip uyarı veriyorum |
| Satır doğrulama | Her model için ayrı fonksiyon | **Reddettim** — tek genel `ayristir(satir, sema)` |
| Decimal'i JSON'a yazma | `str()` ile metin | Kabul ettim |
| Ek özellik | Yalnızca istatistik | **Değiştirdim** — istatistik + kitap arama ikisi birden |

- (Reddettiğin kararlardan en az birinin nedenini burada kendi cümlelerinle açıkla.)
