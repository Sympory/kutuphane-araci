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
