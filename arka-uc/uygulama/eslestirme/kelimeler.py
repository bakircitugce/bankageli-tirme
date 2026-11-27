"""
Banka açıklamasının sınıf kelimeleri (T-9) — eşleştirme motoru (motor.py _sinif) ve kesinti türü (kesinti.py, T-49) aynı listeden okur:
aynı kelimenin iki listesi iki ayrı hata demektir (motor.py'den taşındı; motor yeniden dışa verir). Açıklama ASCII'ye indirgenip
küçültülür (mizan.excel_okuyucu.anahtar), başına ve sonuna boşluk konur; kelime alt dize olarak aranır.
"""

POS_KELIMELERI = ("pos ", " pos", "uye isyeri", "kredi karti", "sanal pos", "kk tahsilat", "pos tah")
GIDER_KELIMELERI = ("ucret", "komisyon", "bsmv", "masraf", "hesap isletim", "kkdf", "damga vergisi")
TRANSFER_KELIMELERI = ("virman", "kendi hesab", "hesaplar arasi")
