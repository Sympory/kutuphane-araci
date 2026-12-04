# Savunma Notları (kişisel çalışma notu — README'ye kopyalanmaz)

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
