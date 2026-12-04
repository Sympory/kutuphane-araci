# Savunma Notları (kişisel çalışma notu — README'ye kopyalanmaz)

## Karar kaydı (README'deki YZ bölümü için ham malzeme)

| Karar | YZ'nin önerisi | Benim seçimim | Kısa gerekçe |
|---|---|---|---|
| 3 — dataclass mı klasik sınıf mı | (a) dataclass | (a) dataclass | Tekrarlayan `__init__` yok, `frozen` ile kayıtlar değiştirilemez |
| 1 — iade edilmiş kitapta gecikme | (b) iade tarihine göre | (b) iade tarihine göre | Teslim edilmiş kitabın cezası her gün artmamalı |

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
