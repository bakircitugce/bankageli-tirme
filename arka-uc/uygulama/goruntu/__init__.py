"""
Görüntüden okuma katmanı (T-18) — metin katmanı olmayan belgeler için: taranmış PDF, fiş ve Z raporu fotoğrafı. Mantık Parity'nin
görüntüden okuma altyapısından alındı (okuyucular/ocr.py, ocr_yon.py, pdfium_kilidi.py; T-53, T-117, T-166), Constat'a sade yazıldı.

Akış: belge → gri görüntü (sayfa.py: PDF sayfası ya da fotoğraf) → okuma motoru (motor.py: Tesseract, bilgisayarın içinde, internetsiz)
→ sözcükler ve satırlar (satirlar.py) → yön düzeltmesi (yon.py: ters ya da yan çekilmiş sayfa) → okuyucuların ortak yardımcıları
(hucre.py: rakam hücresini yeniden okuma, harfe benzeyen rakamlar, sağa hizalı sütun).

Görüntüden okuma TEK BAŞINA GÜVENİLMEZ: üstüne kurulan her okuyucu (Z raporu, fiş, taranmış ekstre) belgenin kendi toplamlarını denetler;
tutmayan belge insana düşer (kural 9). Hatalar GoruntuHatasi (motor.py), kodlu.
"""
