# Savunma Notları (kişisel çalışma notu — README'ye kopyalanmaz)

## Karar kaydı (README'deki YZ bölümü için ham malzeme)

| Karar | YZ'nin önerisi | Benim seçimim | Kısa gerekçe |
|---|---|---|---|
| 3 — dataclass mı klasik sınıf mı | (a) dataclass | (a) dataclass | Tekrarlayan `__init__` yok, `frozen` ile kayıtlar değiştirilemez |
| 1 — iade edilmiş kitapta gecikme | (b) iade tarihine göre | (b) iade tarihine göre | Teslim edilmiş kitabın cezası her gün artmamalı |
| 2 — kayıtlı olmayan üye/kitap ID'li ödünç | (a) bozuk sayıp atla | **(b) yükle + uyarı** ⟵ öneriyi reddettim | Gerekçeni kendi cümlenle yaz (örn. veri kaybolmasın, kütüphaneci üye kaydını sonradan düzeltebilir) |
| 4 — satır doğrulama | (a) her model için ayrı fonksiyon | **(b) genel `ayristir(satir, sema)`** ⟵ öneriyi reddettim | Gerekçeni kendi cümlenle yaz (örn. üç kez aynı kontrol kodu yazılmasın, yeni sütun = şemaya bir satır) |
| 5 — Decimal'i JSON'a yazma | (a) `str()` ile string | (a) `str()` ile string | Ek sınıf yok, ne yapıldığı satırda açıkça görünüyor |
| 6 — ek özellik | (a) istatistik | **ikisi birden** (istatistik + kitap arama) | Gerekçeni kendi cümlenle yaz |
| — (YZ'nin kendi fark ettiği) | Örnek veride aynı kitap aynı anda iki üyede görünüyordu | Kitap numaraları düzeltildi | Veri gerçekçi olsun; tutarlar değişmedi |

## Faz 0 — İskelet

### `kutuphane/__init__.py`
- Klasörü bir **paket** yapar; `import kutuphane` bu dosya sayesinde çalışır.
- `__version__` sürüm numarasını tek bir yerde tutar.

### `kutuphane/__main__.py`
- `python -m kutuphane` yazınca Python paketin içindeki `__main__.py` dosyasını çalıştırır.
- `raise SystemExit(main())`: `main()` bir sayı (çıkış kodu) döndürür; `SystemExit` bu sayıyı işletim sistemine iletir. 0 = başarılı, 0'dan farklı = hata.
- Asıl iş `cli.py`'de; bu dosya yalnızca "kapı". Böylece `main()` testlerde doğrudan çağrılabilir.

### `pyproject.toml`
- Proje adı, Python sürümü (3.10+) ve tek dış bağımlılık (`pytest`) burada yazılı.
- `testpaths = ["tests"]`: `python -m pytest` yalnızca `tests/` klasörüne bakar.

### `.gitignore`
- `__pycache__/`, `.pytest_cache/`: Python ve pytest'in otomatik ürettiği önbellek; kaynak kod değil, depoya girmemeli.
- `rapor*.json`: programın ürettiği çıktı; kod değil, her çalıştırmada değişir.
- `.venv/`, `.vscode/`, `.idea/`: kişisel ortam/editör dosyaları.

### Katman yapısı (modül docstring'lerinde yazıyor)
- `model` → `cekirdek` → `veri`/`rapor` → `cli`/`menu`: bağımlılık tek yönlü.
- `cekirdek.py` dosya okumaz, `print` etmez, `date.today()` çağırmaz → saf ve test edilebilir.

### Hocanın sorabileceği sorular
- **S:** `python -m kutuphane` ile `python kutuphane/cli.py` farkı ne?
  **C:** `-m` paketi modül olarak çalıştırır, `__main__.py`'yi bulur ve `from kutuphane...` importları doğru çözülür. Dosyayı doğrudan çalıştırınca paket bilgisi kaybolur, importlar bozulabilir.
- **S:** `main()` neden `sys.exit` yerine sayı döndürüyor?
  **C:** Test edilebilirlik: testte `main([...])` çağırıp dönen kodu kontrol edebilirim; program kapanmaz. Çıkışı yalnızca `__main__.py` yapar.
- **S:** `__pycache__` neden depoda yok?
  **C:** Python'un derlediği ara dosyalar; her makinede yeniden üretilir, `.gitignore` ile dışarıda tuttum.

---

## Faz 1 — Model (`kutuphane/model.py`)

**Karar 3:** Klasik sınıf yerine `@dataclass(frozen=True, slots=True)` seçtim.

- `@dataclass`, sınıfta yazdığım alanlara (`uye_id: str` gibi) bakıp `__init__`, `__repr__` ve `__eq__` metotlarını otomatik yazar. Yani `Uye("U01", "Ayşe", ...)` çağrısı, elle yazacağım `self.uye_id = uye_id ...` kodunun aynısını çalıştırır.
- `frozen=True`: nesne oluştuktan sonra alan değiştirilemez (`u.ad = "Can"` → `FrozenInstanceError`). Kayıtlar CSV'den okunan veridir; programın bir yerinde yanlışlıkla değişmesin istedim.
- `slots=True`: nesneye sonradan yeni alan eklenemez ve bellekte daha az yer kaplar (nesnede `__dict__` olmaz). Alan adını yanlış yazmak (`u.addd`) hataya dönüşür. Python 3.10 ile geldi.
- `iade_tarihi: date | None = None`: iade edilmemiş kitapta tarih yoktur; `None` bunu gösterir. Varsayılanı olan alan en sonda olmak zorunda (dataclass kuralı).
- Metotlar küçük ve tek işli: `tam_ad()`, `etiket()`, `iade_edildi_mi()`, `gun_sayisi(bugun)`. `gun_sayisi` `bugun`'ü parametre alır, `date.today()` çağırmaz; testte istediğim tarihi verebilirim.
- `__str__` yazmadım: ekrana basarken `tam_ad()`/`etiket()` kullanılıyor, kullanılmayan kod eklemedim.

### Hocanın sorabileceği sorular
- **S:** `frozen=True` ne sağlıyor?
  **C:** Nesne değiştirilemez olur. Alan atamaya çalışılırsa `FrozenInstanceError` fırlar. Ayrıca eşit nesneler hashlenebilir, yani küme/sözlük anahtarı olarak kullanılabilir.
- **S:** Dataclass ile elle `__init__` yazmanın farkı ne?
  **C:** Sonuç aynı; dataclass `__init__`, `__repr__`, `__eq__`'yu benim yerime üretir. Elle yazsaydım üç sınıf için aynı atama satırlarını tekrar tekrar yazmam gerekirdi.
- **S:** `iade_edildi_mi` neden `return self.iade_tarihi is not None`?
  **C:** `None` kontrolü `is` ile yapılır, çünkü `None` tek bir nesnedir. İade tarihi varsa kitap iade edilmiştir.

---

## Faz 2 — Çekirdek (`kutuphane/cekirdek.py`) ve testler

- **Saf fonksiyonlar:** dosya okumaz, `print` etmez, `date.today()` çağırmaz. Aynı girdiye her zaman aynı çıktıyı verir; bu yüzden testte sonucu kesin olarak bilebilirim.
- **Sabitler** dosyanın başında: `GUN_LIMITI = 14`, `GUNLUK_CEZA = Decimal("2.50")`, `KURUS = Decimal("0.01")`. Kural değişirse tek yerden değişir.
- `gecikme_gunu`: `max(0, (bugun - alis).days - limit)`. `max(0, ...)` sayesinde 14 günden az geçtiyse negatif değil 0 çıkar. Alış bugünden sonraysa `ValueError`.
- `ceza_hesapla`: `gecikme * gunluk` → `Decimal`; `.quantize(KURUS, rounding=ROUND_HALF_UP)` ile tam 2 ondalığa yuvarlanır (0 gecikme de `0.00` olur).
- **Karar 1-b** `odunc_gecikmesi` içinde: iade tarihi varsa bitiş = iade tarihi, yoksa bitiş = bugün. Diğer fonksiyonlar (`odunc_cezasi`, `geciken_oduncler`, `uye_toplam_ceza`) hep bunu kullanır; kural tek yerde.
- `geciken_oduncler`: cezası olan bütün ödünçler — gecikmeli iade edilmiş olanlar da dahil, çünkü onların da ödenecek cezası var. Böylece listenin toplamı üye cezalarıyla tutarlı.
- `uye_toplam_ceza`: `Decimal("0.00")` ile başlar, üyenin ödünçlerinin cezasını ekler. Hiç ödüncü olmayan üye için `0.00`.
- **Testler:** `conftest.py`'deki `bugun` ve `ornek_oduncler` fixture'ları birçok testte ortak kullanılır. `parametrize` aynı testi farklı girdilerle çalıştırır (sınır değerler: 14 ve 15 gün). `pytest.raises` hatanın gerçekten fırladığını doğrular.

### Hocanın sorabileceği sorular
- **S:** Neden `Decimal("2.50")` da `Decimal(2.50)` değil?
  **C:** `2.50` yazınca önce float oluşur; float ikilik sistemde bazı ondalıkları tam tutamaz (`0.1` gibi). `Decimal(0.1)` → `0.1000000000000000055...`. String verince sayı tam olarak yazdığım gibi saklanır. (2.50 tesadüfen tam temsil edilir ama kural olarak hep string kullanırım.)
- **S:** `quantize` ve `ROUND_HALF_UP` ne yapar?
  **C:** `quantize(Decimal("0.01"))` sayıyı 2 ondalık basamağa getirir. `ROUND_HALF_UP` okulda öğrendiğimiz yuvarlama: 5 ve üstü yukarı (`2.345` → `2.35`). Python'un varsayılanı "bankacı yuvarlaması"dır (çifte yuvarlar), para için bunu istemedim.
- **S:** `bugun` neden parametre?
  **C:** Fonksiyon içinde `date.today()` olsaydı sonuç her gün değişirdi ve test yazamazdım. Parametre olunca testte sabit tarih veriyorum, CLI'de ise `--bugun` ile demo tarihi seçilebiliyor.
- **S:** `parametrize` ne işe yarıyor?
  **C:** Aynı test fonksiyonunu listedeki her girdi–beklenen çifti için ayrı test olarak çalıştırır. Kod tekrarı olmadan sınır değerleri (14, 15 gün) tek tek denerim; biri bozulursa hangisi olduğu görünür.

---

## Faz 3 — Veri katmanı (`hatalar.py`, `veri.py`, `veri/*.csv`)

### `hatalar.py`
- `KutuphaneHatasi` taban sınıf; `VeriDosyasiBulunamadi` ve `BaslikHatasi` ondan türer. CLI tek `except KutuphaneHatasi` ile hepsini yakalar.
- Mesajı `__init__` içinde kuruyorum (`super().__init__(mesaj)`), böylece hatayı fırlatan yer sadece yolu verir, metni her yerde aynı olur.

### `veri.py`
- **Şema (Karar 4-b):** `ODUNC_SEMASI = {"alis_tarihi": tarih, ...}` → "sütun adı → dönüştürücü fonksiyon". Fonksiyonlar Python'da değer gibi sözlüğe konabilir; `donustur(ham)` diye çağırıyorum.
- **Dönüştürücüler:** `metin` (boşsa hata), `tarih` (`date.fromisoformat`), `bos_olabilir_tarih` (boş → `None`), `tam_sayi`. Hepsi sorun olursa `ValueError` fırlatır.
- **`ayristir`:** şemadaki her sütunu satırdan alır, `strip()` ile boşlukları siler, dönüştürür. Eksik sütun → `DictReader` o değeri `None` yapar → "sütun eksik". Fazla sütun → `DictReader` fazlalığı `None` anahtarına koyar → "fazla sütun".
- **`Sinif(**alanlar)`:** sözlüğü anahtar=değer argümanlarına açar. Sütun adları dataclass alan adlarıyla aynı olduğu için `Odunc(odunc_id=..., uye_id=..., ...)` çağrısına dönüşür.
- **Bozuk satır nasıl sayılıyor:** `csv_oku` içindeki `try/except ValueError`. Hata olursa satır listeye eklenmez, `atlama_nedenleri`'ne "satır N: neden" yazılır. `atlanan` ayrı bir sayaç değil, `len(atlama_nedenleri)` döndüren `@property`; iki ayrı değer tutup tutarsız kalma riski yok.
- **Satır numarası `start=2`:** 1. satır başlık; kullanıcı dosyayı açınca aynı satırı bulsun.
- **`Odunc.__post_init__`:** iade tarihi alıştan önceyse nesne hiç oluşmaz (`ValueError`) → aynı `except` ile atlanır. Kural modelin kendisinde, her yerden korunuyor.
- **Karar 2-b:** `sahipsiz_odunc_uyarilari` U99 gibi kayıtsız üyeli ödünçleri atlamaz, uyarı metni üretir.
- **`encoding="utf-8-sig"`:** Türkçe karakterler için UTF-8; `-sig` ayrıca Excel'in kaydettiği dosyalardaki görünmez BOM işaretini siler (yoksa ilk başlık `﻿uye_id` okunup başlık hatası verirdi). `newline=""` csv modülünün istediği ayar.
- **`raise ... from None`:** Python'un İngilizce hata mesajını ("month must be in 1..12") gizleyip yerine Türkçe mesaj koyar.

### Örnek veri (`veri/odunc.csv`)
- 15 geçerli ödünç + 4 bilerek bozuk satır (satır 17–20: hatalı tarih, boş üye, eksik sütun, iade alıştan önce) + 1 kayıtsız üye (U99, uyarıyla yüklenir).

### Hocanın sorabileceği sorular
- **S:** Bozuk satır nasıl tespit ediliyor, sayaç nerede artıyor?
  **C:** `ayristir` veya `Odunc.__post_init__` `ValueError` fırlatır; `csv_oku`'daki `except ValueError` satırı atlar ve `atlama_nedenleri`'ne ekler. Sayı = o listenin uzunluğu.
- **S:** Bozuk satırda neden programı durdurmuyorsun?
  **C:** Tek bir hatalı satır yüzünden bütün raporun çıkmaması kullanıcı için kötü. Atlıyorum ama sessizce değil: kaç satır ve neden atlandığı gösteriliyor.
- **S:** Dosya yoksa neden atlamıyorsun da hata fırlatıyorsun?
  **C:** Satır hatası yerel bir sorun, dosya yokluğu ise bütün veriyi etkiler; devam etmenin anlamı yok. Bu yüzden özel istisna fırlatıp CLI'de anlaşılır mesajla çıkıyorum.
- **S:** `**alanlar` ne yapıyor?
  **C:** Sözlüğü fonksiyona isimli argüman olarak açar: `{"ad": "Ayşe"}` → `ad="Ayşe"`.

---

## Faz 4 — Rapor (`kutuphane/rapor.py`)

- **Ekrana yazmaz, metin döndürür.** `print` CLI'nin ve menünün işi. Böylece raporu testte string olarak kontrol edebiliyorum ve aynı metni hem CLI hem menü kullanabiliyor.
- **Hesap yapmaz:** ceza ve gecikmeyi `cekirdek` fonksiyonlarından alır. Bağımlılık yönü: `rapor → cekirdek → model`.
- **`GecikenSatir` dataclass'ı:** bir geciken ödüncün rapor için gereken her şeyi (üye adı, kitap adı, gecikme, ceza). `geciken_satirlari` bu listeyi bir kez kurar; metin rapor da JSON rapor da bunu kullanır → iki rapor birbiriyle tutarsız olamaz.
- **Sıralama:** `sort(key=lambda satir: satir.gecikme, reverse=True)` → en çok geciken üstte. `key`, sıralamada neye bakılacağını söyleyen küçük fonksiyon.
- **Karar 5-a:** JSON sözlüğü kurulurken `str(satir.ceza)` → `"47.50"`. Float'a çevirmiyorum çünkü float kuruşu bozabilir ve `40.0` gibi sondaki sıfırı kaybeder.
- **`json_yaz`:** `ensure_ascii=False` → "Çalıkuşu" dosyada okunur kalır (`Ç` olmaz); `indent=2` → insan okuyabilir girinti; `encoding="utf-8"`.
- **`Kutuphane` sınıfını `model.py`'ye taşıdım:** rapor da bu sınıfı kullanıyor; `veri.py`'de kalsaydı rapor veri katmanına (yan katmana) bağımlı olurdu. `uye_adi`/`kitap_adi` metotları kayıtsız üye için "(kayıtsız üye U99)" döndürür (Karar 2-b'nin sonucu).
- **f-string hizalama:** `{ad:<22}` sola yaslı 22 karakter, `{ceza:>8}` sağa yaslı 8 karakter → tablo görünümü.

### Hocanın sorabileceği sorular
- **S:** Decimal'i JSON'a neden float olarak yazmıyorsun?
  **C:** `json` modülü Decimal'i tanımaz; float'a çevirirsem hassasiyet riski olur ve `40.00` → `40.0` olur. String olarak `"40.00"` tam değeri korur, okuyan taraf tekrar `Decimal("40.00")` yapabilir.
- **S:** `sum(cezalar.values(), Decimal("0.00"))` neden ikinci argüman var?
  **C:** `sum` varsayılan olarak `0` (int) ile başlar; liste boşsa sonuç `0` olur, `0.00` değil. Başlangıcı `Decimal("0.00")` verince sonuç her zaman iki ondalıklı Decimal.
- **S:** `metin_rapor` neden `print` etmiyor?
  **C:** Katman kuralı: rapor sadece üretir. Ekrana mı, dosyaya mı, teste mi gideceğine çağıran karar verir.

---

## Faz 5 — CLI (`kutuphane/cli.py`, `tests/test_cli.py`)

- **`parser_olustur`:** argümanları tanımlar. `--gecikenler`, `--ceza`, `--json` bir `add_mutually_exclusive_group` içinde → ikisi birden verilirse argparse hata verir. Hiçbiri verilmezse menü (Faz 6).
- **`type=Path`, `type=tarih_argumani`:** argparse metni bu fonksiyonlardan geçirir. `tarih_argumani` hatada `ArgumentTypeError` fırlatır; argparse bunu "geçersiz tarih" mesajı + kod 2'ye çevirir.
- **`bugun = argumanlar.bugun or date.today()`:** `date.today()`'in çağrıldığı tek yer. `--bugun` verilmediyse değer `None` olur, `or` gerçek bugünü seçer. Demo ve testlerde `--bugun 2026-12-04` ile sonuç sabit kalır.
- **Hata yakalama:** `KutuphaneHatasi` ve `ValueError` → "Hata: ..." mesajı stderr'e, kod 1. `OSError` (JSON yazılamazsa) → kod 1. Kullanıcı traceback görmez.
- **Uyarılar stderr'e:** "odunc.csv içinde 4 bozuk satır atlandı" ve U99 uyarısı. stdout'a sadece asıl çıktı gider; böylece `> dosya.txt` ile yönlendirilen raporda uyarılar karışmaz.
- **`--ceza` kuralı:** üye ne `uyeler`'de ne de herhangi bir ödünçte geçiyorsa (U98) → hata, kod 1. U99 kayıtsız ama ödüncü var → cezası gösterilir (Karar 2-b ile tutarlı).
- **`main(argv)`:** `argv=None` ise argparse `sys.argv`'yi okur; testte listeyi kendim veririm. `capsys` fixture'ı ekrana yazılanı yakalar.

### Çıkış kodları
- **0** = başarılı, **1** = veri/işlem hatası (dosya yok, başlık hatalı, üye yok, tarih tutarsız), **2** = komut satırı yanlış yazılmış (argparse'ın standart kodu). İşletim sistemi ve betikler bu sayıya bakarak programın başarılı olup olmadığını anlar (PowerShell'de `$LASTEXITCODE`).

### Hocanın sorabileceği sorular
- **S:** Uyarıları neden `print(..., file=sys.stderr)` ile yazıyorsun?
  **C:** stdout asıl çıktı, stderr hata/uyarı kanalı. Kullanıcı raporu dosyaya yönlendirirse uyarılar dosyaya karışmaz ama ekranda görünür.
- **S:** `mutually_exclusive_group` ne işe yarıyor?
  **C:** Gruptaki seçeneklerden en fazla birinin verilmesine izin verir. `--gecikenler --ceza U01` → argparse hata mesajı ve kod 2.
- **S:** `except` bloğunda neden `Exception` değil de belirli hatalar?
  **C:** Sadece beklediğim, kullanıcıya anlatabileceğim hataları yakalıyorum. Kodumdaki gerçek bir hatayı (bug) `Exception` ile yutsaydım gizlenirdi.

---

## Faz 7 — Ek özellikler: istatistik ve kitap arama

### İstatistik (`cekirdek.istatistik`, `--istatistik`)
- `Istatistik` dataclass'ı: geciken sayısı, ortalama gecikme (Decimal), en çok geciken üye, toplam ceza.
- **Boş liste:** hiç geciken yoksa erken `return` ile sıfır özet; yoksa ortalamada sıfıra bölme (`ZeroDivisionError`) olurdu. Testte iki durum: hiç ödünç yok / ödünç var ama gecikmemiş.
- **Ortalama Decimal ile:** `Decimal(toplam_gun) / len(...)` sonra `quantize` → `26.22`. Float kullanmadım.
- **En çok geciken:** `uye_gunleri` sözlüğünde üye başına toplam gecikme günü; `max(sozluk, key=lambda u: sozluk[u])` en büyük değerli anahtarı verir. `dict.get(uye_id, 0)` anahtar yoksa 0 döndürür.

### Kitap arama (`cekirdek.kitap_ara`, `--ara METIN`)
- `arama_icin_sadelestir`: büyük/küçük harf ve Türkçe karakter farkını yok eder ("Kürk" → "kurk"). Böylece "KURK", "kürk", "kurk" aynı sonucu verir.
- **İ sorunu:** Python'da `"İ".lower()` → `"i̇"` (i + görünmez nokta, 2 karakter). Bu yüzden önce `İ`→`i`, `I`→`ı` elle çevriliyor, sonra `lower()`.
- `str.maketrans("çğıöşü", "cgiosu")` + `translate`: harf harf çeviri tablosu.
- Sonuçta her kitabın kimde olduğu: `iade_edilmemis_oduncler` boşsa "rafta". Burada `Odunc.gun_sayisi(bugun)` kullanılıyor (Faz 1'de yazılan metot).

### Hocanın sorabileceği sorular
- **S:** Hiç geciken yoksa istatistik ne döndürüyor, neden?
  **C:** Sıfır değerli `Istatistik`, en çok geciken `None`. Ortalama için `len` ile bölüyorum; liste boşken bölmek `ZeroDivisionError` verirdi.
- **S:** Aramada neden sadece `lower()` yetmiyor?
  **C:** Türkçede İ/ı harfleri İngilizce kurala uymuyor; `lower()` "İ"yi bozuk iki karaktere çeviriyor ve "I"yı "ı" yerine "i" yapıyor. Ayrıca kullanıcı "ü" yerine "u" yazabilir.

---

## Ek — Web paneli (`kutuphane/web.py`, `web-arayuz` dalı)

- **Dış bağımlılık yok:** Python'un kendi `http.server` modülü. `ThreadingHTTPServer` her isteği ayrı iş parçacığında karşılar.
- **Yalnızca `127.0.0.1`:** sunucu sadece bu bilgisayardan açılabilir; ağdaki başkaları erişemez.
- **Arayüz katmanı:** menü gibi; hesap yapmaz, `cekirdek`/`rapor` fonksiyonlarını çağırıp HTML'e döker. `sayfa(...)` saf fonksiyon → HTML metnini döndürür, testte doğrudan kontrol ediliyor.
- **Beş sayfa, tek iskelet:** `iskelet(...)` sol menü + üst başlık + içerik çerçevesini kurar; her sayfa fonksiyonu (`genel_bakis_sayfasi`, `gecikenler_sayfasi`, `uye_sayfasi`, `ara_sayfasi`, `yukleme_sayfasi`) sadece kendi içeriğini üretip iskelete verir. Böylece menü HTML'i beş kez tekrar yazılmadı.
- **`SAYFALAR` sözlüğü:** adres → sayfa fonksiyonu (`"/uye": uye_sayfasi`). Fonksiyonlar sözlüğe değer olarak konabiliyor; hepsi aynı imzaya sahip `(kutuphane, bugun, sorgu)`. Yeni sayfa = sözlüğe bir satır + `MENU`'ye bir satır. Bazı sayfalar `sorgu`yu kullanmıyor ama imza aynı kalsın diye parametre var.
- **`IstekIsleyici.do_GET`:** adres `SAYFALAR`'da varsa o fonksiyonu çağırır; `/base.css` stil, `/rapor.json` JSON, diğerleri 404. Formlar `GET` ile gönderilir: `/uye?uye=U01`; `parse_qs` bu sorguyu sözlüğe çevirir.
- **`partial(IstekIsleyici, kutuphane, bugun)`:** sunucu her istek için işleyici sınıfından nesne oluşturur ama `kutuphane`'yi bilmez. `partial` ilk iki argümanı önceden doldurur. `BaseHTTPRequestHandler` isteği kendi `__init__`'inde işlediği için `self.kutuphane` atamasını `super().__init__`'ten ÖNCE yapıyorum.
- **`html.escape`:** kullanıcının forma yazdığı her şey kaçışlanır; `<script>` yazılırsa sayfada kod olarak çalışmaz (XSS önlemi). Testi var.
- **Tasarım:** Sympory UI (`static/base.css`); açık/koyu tema, mobil uyumlu. Tutarlar Türkçe yazımla (`242,50 TL`) — yalnızca gösterimde; hesap yine Decimal.

### Hocanın sorabileceği sorular
- **S:** Sunucu hangi tarihe göre hesaplıyor?
  **C:** CLI ile aynı: `--bugun` verildiyse o, yoksa bugün. Tarih sunucu başlarken bir kez belirleniyor ve `partial` ile işleyiciye veriliyor.
- **S:** Neden `escape` kullandın?
  **C:** Kullanıcı girdisi HTML'in içine yazılıyor; kaçışlanmasa biri `<script>` yazarak sayfada kod çalıştırabilirdi.
- **S:** Testte sunucuyu nasıl çalıştırdın?
  **C:** Port 0 verince işletim sistemi boş bir port seçiyor; sunucuyu arka plan iş parçacığında başlatıp `urllib` ile istek atıyorum, test bitince `shutdown()`.

---

## Faz 6 — Menü (`kutuphane/menu.py`, `tests/test_menu.py`)

- **`while True` döngüsü:** menüyü göster → `input` → seçime göre işlem → başa dön. Tek çıkış `0` (veya Ctrl+C / girdi sonu).
- **Seçimi metin olarak karşılaştırıyorum** (`secim == "1"`): `int()` çevirmediğim için harf girilse de `ValueError` olmaz; tanınmayan her şey `else` dalına düşüp "Geçersiz seçim" yazar ve döngü devam eder.
- **`KeyboardInterrupt` (Ctrl+C) ve `EOFError` (Ctrl+Z/Ctrl+D, girdi bitti)** yakalanıp "Çıkılıyor." ile kod 0 dönülür; traceback görünmez.
- **İş mantığı yok:** her seçenek `rapor`/`cekirdek` fonksiyonunu çağırıp sonucu `print` eder. CLI'deki `--ceza` ile aynı kontrolü kullansın diye "üye biliniyor mu" kuralını `Kutuphane.uye_biliniyor_mu` metoduna taşıdım (tek yerde).
- `.strip().upper()`: "u01 " yazılsa da "U01" aranır. `input(...).strip() or "rapor.json"`: boş bırakılırsa varsayılan dosya adı.
- **Test:** `monkeypatch.setattr("builtins.input", sahte_input)` ile `input` yerine hazır cevap listesi veriyorum; cevaplar bitince `EOFError` fırlatarak gerçek klavyenin kapanmasını taklit ediyor.

### Hocanın sorabileceği sorular
- **S:** Kullanıcı "abc" yazarsa ne olur?
  **C:** Hiçbir `if/elif` ile eşleşmez, `else` "Geçersiz seçim" yazar, `while True` başa döner ve menü tekrar gösterilir.
- **S:** Menüyü nasıl test ettin, klavye yokken?
  **C:** `monkeypatch` ile `input` fonksiyonunu test süresince kendi fonksiyonumla değiştirdim; sırayla "x", "9", "2", "u01", "0" cevaplarını veriyor. `capsys` ile ekrana yazılanı kontrol ettim.
