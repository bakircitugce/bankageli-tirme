"""
Paket sabitleri (T-31 2. parça; T-41) — geliştirmede PAKET False: lisans yalnız LISANS_ZORUNLU ayarıyla denenir. Paket yapılırken
(kutu/arka-uc.Dockerfile, derleme aşaması — derlemeden ÖNCE, T-40) bu dosya, Geliştirici'nin açık anahtarı ve büroya özel gizli paket
iziyle birlikte PAKET = True olarak yeniden yazılır (paket_yaz.py): pakette lisans HER ZAMAN zorunludur, ortam değişkeniyle kapatılamaz
ya da başka bir açık anahtara çevrilemez; kurulum numarası paketin izini örtülü taşır (iz.py).
"""

PAKET = False
ACIK_ANAHTAR = ""
IZ = ""  # T-41 gizli paket izi (iz.py): teslim paketinde büroya özel 5 harf, yapımda gömülür; geliştirmede boş
