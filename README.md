# Kütüphane Yönetim Aracı

Üye, kitap ve ödünç kayıtlarını CSV dosyalarından okuyup gecikme günlerini ve ceza tutarlarını (TL) hesaplayan bir konsol uygulaması. Hem etkileşimli menüyle hem de komut satırı argümanlarıyla kullanılır; metin ve JSON rapor üretir. Bozuk CSV satırları programı durdurmaz, atlanır ve sayılır. Ek olarak aynı bilgileri tarayıcıda gösteren beş sayfalık bir web paneli vardır ([aşağıda ekran görüntüleriyle](#web-paneli)).

![Web paneli — Genel Bakış](docs/ekran/1-genel-bakis.png)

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

Tarihler `YYYY-AA-GG` biçimindedir; `iade_tarihi` boşsa kitap hâlâ üyededir. Örnek veride 6 üye, 12 kitap (ikisi hiç ödünç alınmamış, rafta) ve 20 ödünç satırı vardır. `veri/odunc.csv` içinde bilerek bırakılmış 4 bozuk satır (geçersiz tarih, boş alan, eksik sütun, iade tarihi alıştan önce) ve kayıtlı olmayan bir üyeye (U99) ait 1 ödünç vardır.

## Web paneli

```
python -m kutuphane --web --bugun 2026-12-04
```

Komut çalışınca terminalde `Web arayüzü: http://127.0.0.1:8000` yazar; bu adres tarayıcıda açılır. Sunucu yalnızca bu bilgisayardan erişilebilir (`127.0.0.1`) ve `Ctrl+C` ile durdurulur. Port doluysa `--port 8080` gibi başka bir port verilebilir.

Panel ek bir kütüphane kullanmaz: Python'un kendi `http.server` modülüyle çalışır (`kutuphane/web.py`). Menü gibi bir **arayüz katmanıdır**; hiçbir hesabı kendisi yapmaz, konsol komutlarının kullandığı aynı `cekirdek` ve `rapor` fonksiyonlarını çağırıp sonucu HTML olarak gösterir. Bu yüzden web'de görülen her sayı konsoldaki sayıyla birebir aynıdır. Para tutarları ekranda Türkçe yazımla gösterilir (`242,50 TL`), hesap yine `Decimal` ile yapılır.

Her sayfanın solunda aynı menü vardır; açık olan sayfa menüde vurgulanır. Sol alttaki **Tema** düğmesi açık/koyu tema arasında geçiş yapar, sağ üstteki **JSON rapor indir** düğmesi `--json` komutunun ürettiği raporun aynısını indirir. Sayfa dar ekranda (telefon) tek sütuna geçer, menü ☰ düğmesiyle açılır.

| Sayfa | Adres | Konsoldaki karşılığı |
|---|---|---|
| Genel Bakış | `/` | `--istatistik` + `--gecikenler`'in üye toplamları |
| Geciken ödünçler | `/gecikenler` | `--gecikenler` |
| Üye cezası | `/uye?uye=U01` | `--ceza U01` |
| Kitap ara | `/ara?ara=kurk` | `--ara kurk` |
| Veri yükleme | `/yukleme` | her çalıştırmada stderr'e yazılan uyarılar |
| (dosya) | `/rapor.json` | `--json rapor.json` |

### 1. Genel Bakış (`/`)

![Genel Bakış](docs/ekran/1-genel-bakis.png)

Panelin açılış sayfası; kütüphanenin durumunu tek bakışta özetler.

- **Uyarı bandı (turuncu):** CSV'den okunurken atlanan bozuk satır sayısı ve uyarıyla yüklenen kayıt sayısı. "Ayrıntı →" bağlantısı Veri yükleme sayfasına gider. Sorun yoksa band hiç görünmez.
- **Dört özet kart** (ek özellik olan istatistik, `cekirdek.istatistik` fonksiyonu):
  - *Geciken ödünç:* 14 günü aşan ödünç sayısı (örnekte 9). Geciken varsa kartın üst çizgisi kırmızıdır.
  - *Ortalama gecikme:* geciken ödünç başına ortalama gecikme günü, `Decimal` ile hesaplanıp kuruş gibi iki basamağa yuvarlanır (26,22).
  - *Toplam ceza:* bütün gecikmelerin toplam cezası (590,00 TL).
  - *En çok geciken:* toplam gecikme günü en fazla olan üye (Emre Çelik).
- **Üye bazında toplam ceza tablosu:** cezası olan her üye, en yüksek cezadan başlayarak. Bir satıra tıklayınca o üyenin Üye cezası sayfası açılır. Kayıtlı olmayan U99, adı bilinmediği için "(kayıtsız üye U99)" ve "?" avatarıyla gösterilir.

### 2. Geciken ödünçler (`/gecikenler`)

![Geciken ödünçler](docs/ekran/2-gecikenler.png)

Ceza doğuran bütün ödünçlerin listesi; en çok gecikenden en aza doğru sıralıdır (`rapor.geciken_satirlari`).

- **Sütunlar:** üye (ad, üye ID'si ve ödünç ID'si), kitap, alış tarihi, durum, gecikme günü, ceza.
- **Durum rozeti:** *Üyede* (kırmızı) kitap hâlâ iade edilmemiş, cezası her gün 2,50 TL artıyor demektir. *İade edildi* (gri) kitap geç teslim edilmiş, cezası iade tarihinde sabitlenmiştir.
- **İade kuralı:** iade edilmiş kitapta gecikme bugüne değil iade tarihine kadar sayılır. Örneğin Ayşe Yılmaz'ın *Tutunamayanlar* kitabı 27 günde iade edilmiş: 27 − 14 = 13 gün → 32,50 TL ve bu tutar artık değişmez.
- Tam 14 günde olan ödünçler (sınır) bu listede yer almaz; gecikme 15. günde başlar.
- Hiç geciken yoksa tablo yerine "Geciken ödünç yok" mesajı görünür.

### 3. Üye cezası (`/uye`)

![Üye cezası](docs/ekran/3-uye-cezasi.png)

Bir üyenin bütün ödünçlerindeki cezaların toplamını sorgular (`cekirdek.uye_toplam_ceza`).

- **Sorgu kutusu:** üye ID'si yazılıp *Sorgula*'ya basılır. Küçük harf de kabul edilir (`u01` → `U01`). Sonuç büyük puntoyla gösterilir; yanındaki rozet *Ceza var* (kırmızı) ya da *Ceza yok* (yeşil) der.
- Var olmayan bir ID (örn. `U98`) girilirse turuncu kutuda "U98 adlı bir üye bulunamadı" yazar; sayfa bozulmaz.
- **Bütün üyeler tablosu:** her üyenin e-postası, ID'si, toplam ödünç sayısı, şu an elinde kaç kitap olduğu ve toplam cezası. Satıra tıklamak o üyeyi sorgular, yani ID'yi ezbere bilmek gerekmez.
- Listenin sonunda kayıtlı olmayan U99 da görünür: üyeler dosyasında yok ama ödünç kaydı var. Bu kayıt silinmek yerine uyarıyla yüklenir (bkz. Tasarım Günlüğü), bu yüzden cezası da hesaplanır.

### 4. Kitap ara (`/ara`)

![Kitap ara — bütün kitaplar](docs/ekran/4-kitap-ara.png)

Kitapların rafta mı yoksa hangi üyede mi olduğunu gösterir (ek özellik, `cekirdek.kitap_ara`).

- Arama yapılmadığında **bütün kitaplar** listelenir.
- **Durum rozeti:** *Rafta* (yeşil) kitap şu an kimsede değil. Turuncu rozet kitabın hangi üyede olduğunu ve kaç gündür onda kaldığını yazar (örn. "Ayşe Yılmaz · 45 gündür").
- **Arama** kitap başlığında yapılır; büyük/küçük harf ve Türkçe karakter farkı gözetilmez. `KURK`, `kürk` ve `kurk` aynı sonucu verir; `ince` yazınca *İnce Memed* bulunur:

![Kitap ara — "KURK" araması](docs/ekran/5-kitap-ara-sonuc.png)

- Eşleşen kitap yoksa "Eşleşen kitap yok" mesajı görünür.

### 5. Veri yükleme (`/yukleme`)

![Veri yükleme](docs/ekran/6-veri-yukleme.png)

CSV dosyaları okunurken ne olduğunu gösterir (`veri.verileri_yukle`).

- **Dosyalar tablosu:** üç CSV dosyasının her birinden kaç kayıt okunduğu ve kaç satırın atlandığı. Sorunsuz dosya yeşil, satır atlanan dosya turuncu rozetle gösterilir.
- **Atlanan satırlar ve uyarılar:** her bozuk satırın dosyası, satır numarası ve nedeni. Kırmızı noktalı satırlar atlanmıştır; turuncu noktalı satır (U99) atlanmamış, uyarıyla yüklenmiştir.
- Satır numaraları dosyadaki gerçek satırdır (1. satır başlık olduğu için ilk veri satırı 2'dir); dosyayı açıp hatalı satırı doğrudan bulmak mümkündür.
- Konsol komutlarında aynı bilgi her çalıştırmada `stderr`'e tek satırlık uyarı olarak yazılır.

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

`--istatistik` geciken ödünçlerin ortalama gecikme gününü, en çok geciken üyeyi ve toplam cezayı gösterir; `--ara` ise kitap başlığında büyük/küçük harf ve Türkçe karakter farkı gözetmeden arama yapıp kitabın kimde olduğunu listeler (ikisi de menüde de var). Ayrıca `--web` ile aynı raporlar, özet sayılar, üye cezası sorgusu ve kitap araması tarayıcıda beş sayfalık bir panelde gösterilir; dış kütüphane kullanılmadan Python'un `http.server` modülüyle sunulur.

## Tasarım Günlüğü

### İade edilmiş kitapta gecikme
Föydeki formül gecikmeyi her zaman bugüne göre sayıyor. Ben kitap iade edildiyse iade tarihine göre saydım, çünkü kitabı teslim etmiş birinin cezası her gün artmaya devam etmemeli; gerçek bir kütüphanede ceza teslim edildiği gün kesilir.

### Kayıtlı olmayan üyeye ait ödünç
U99 gibi üyeler dosyasında olmayan birine ait ödüncü atlamadım, yükleyip uyarı veriyorum. Veri kaybolmasın diye: üye kaydı eksik olabilir ama kitap gerçekten birinde ve cezası gerçek. Atlasaydım 125 TL'lik ceza raporda hiç görünmezdi; böyle olunca kütüphaneci uyarıyı görüp üye kaydını sonradan düzeltebilir.

### Satır doğrulama
Üç dosya için ayrı ayrı fonksiyon yazmak yerine tek bir genel `ayristir(satir, sema)` kullandım. Böylece boş alan, eksik sütun ve tarih kontrollerini üç kez yazmadım; yeni bir sütun eklemek şemaya bir satır eklemek demek ve hata mesajları her dosyada aynı biçimde çıkıyor.

### Bozuk veri
Bozuk satırda programı durdurmuyorum, çünkü tek bir hatalı satır yüzünden bütün raporun çıkmaması kötü olurdu. Ama sessizce de atlamıyorum: kaç satırın neden atlandığı her çalıştırmada gösteriliyor. Dosyanın hiç olmaması farklı bir durum; o zaman devam etmenin anlamı yok ve program anlaşılır bir hata mesajıyla çıkıyor.

### Ek özellikler
Tek ek özellik yerine üçünü birden yaptım: istatistik yöneticiye genel durumu gösteriyor, arama kütüphanecinin "bu kitap nerede?" sorusunu cevaplıyor, web paneli de terminal bilmeyen birinin aynı bilgileri görebilmesi için.

### Zorlandığım yer
En çok istatistik hesabında zorlandım.

### Tekrar yapsam
Baştan yapsam yine aynı şekilde yapardım.(Yaptıklarımdan pişman deilim aklım hala yapamadıklarımda :)

## Yapay Zekâ Kullanımı

### Nerede yardım aldım
Kodun yazımında baştan sona Claude Code (yapay zekâ kod asistanı) kullandım. Proje aşama aşama ilerledi (iskelet, model, çekirdek, veri, rapor, CLI, menü, ek özellikler, web paneli, README); her aşamanın sonunda yapılanı inceleyip onay verdim ve commit'ler bu aşamalara göre atıldı. Karar gereken yerlerde YZ seçenekleri artı/eksileriyle sundu, seçimi ben yaptım. Bu README'deki tasarım gerekçelerini de YZ'nin açıklamalarından yararlanarak netleştirdim.

Komutları kendim çalıştırıp denedim ve her aşamada YZ'nin hazırladığı savunma notlarını okudum. Testler (`python -m pytest -q`) her aşamada çalıştırıldı.

### YZ'nin önerip değiştirdiğim/reddettiğim kararlar

| Karar | YZ'nin önerisi | Benim seçimim |
|---|---|---|
| Model sınıfları | `dataclass(frozen=True, slots=True)` | Kabul ettim |
| İade edilmiş kitapta gecikme | İade tarihine göre say | Kabul ettim |
| Kayıtlı olmayan üye/kitaplı ödünç | Bozuk sayıp atla | **Reddettim** — yükleyip uyarı veriyorum |
| Satır doğrulama | Her model için ayrı fonksiyon | **Reddettim** — tek genel `ayristir(satir, sema)` |
| Decimal'i JSON'a yazma | `str()` ile metin | Kabul ettim |
| Ek özellik | Yalnızca istatistik | **Değiştirdim** — istatistik + kitap arama ikisi birden |
| Web paneli | (önerilmedi) | **Ben istedim** — her menü seçeneği ayrı sayfa olacak şekilde |

Kayıtlı olmayan üyeli ödünçte YZ satırı bozuk sayıp atlamayı önerdi; ben veri kaybolmasın diye reddettim, çünkü o ödüncün cezası gerçek. Gerekçenin ayrıntısı Tasarım Günlüğü'nde.
