"""
UBL-TR kod tabloları — ekranda insan okunur ad için. Kaynak: GİB UBL-TR kod listeleri (e-Fatura paketi). Oranlar burada
TUTULMAZ: tevkifat ve KDV oranı belgenin kendisinden okunur; tablo yalnız kodu adlandırır. Bilinmeyen kod olduğu gibi döner.
"""

from __future__ import annotations

PROFILLER = {
    "TEMELFATURA": "Temel fatura",
    "TICARIFATURA": "Ticari fatura",
    "EARSIVFATURA": "e-Arşiv fatura",
    "IHRACAT": "İhracat faturası",
    "YOLCUBERABERFATURA": "Yolcu beraber fatura",
    "KAMU": "Kamu faturası",
    "HKS": "Hal kayıt sistemi faturası",
    "ENERJI": "Enerji faturası",
}

FATURA_TURLERI = {
    "SATIS": "Satış",
    "IADE": "İade",
    "TEVKIFAT": "Tevkifat",
    "ISTISNA": "İstisna",
    "OZELMATRAH": "Özel matrah",
    "IHRACKAYITLI": "İhraç kayıtlı",
    "SGK": "SGK",
    "KOMISYONCU": "Komisyoncu",
    "KONAKLAMAVERGISI": "Konaklama vergisi",
    "HKSSATIS": "HKS satış",
    "HKSKOMISYONCU": "HKS komisyoncu",
    "SEVK": "Sevk",
    "TEVKIFATIADE": "Tevkifat iade",
}

# Vergi türü kodları (UBL-TR TaxTypeCode). 🔴 T-37 (22.11.2026): resmî listeyle karşılaştırıldı — GİB UBL-TR Kod Listeleri vergi türleri
# (V1.43'ü izleyen tablo, 29 kod) ve GİB "Vergi Türleri" sayfası (intvrg.gib.gov.tr/vergi_turleri_tr.html). Eskiden 7 adın anlamı yanlıştı
# (1048'e "elektrik ve havagazı tüketim vergisi", 9021'e "kültür ve turizm bakanlığı kesintisi" yazılmıştı; 0073–0077 kaymıştı) ve 4071
# dahil 11 kod yoktu (T-35'te Öğrenilenler'de "4071 4071" göründü). Adlar ekranda yalnız faturada ad yazmıyorsa görünür. 0059 iki kaynakta
# da yok, doğrulanamadı (silinmedi); 9015 UBL tablosunda yok, GİB'in genel listesinde var.
VERGI_TURLERI = {
    "0003": "Gelir vergisi stopajı",
    "0011": "Kurumlar vergisi stopajı",
    "0015": "KDV",
    "0021": "Banka muameleleri vergisi",
    "0022": "Sigorta muameleleri vergisi",
    "0059": "Konaklama vergisi",
    "0061": "Kaynak kullanımı destekleme fonu kesintisi",
    "0071": "ÖTV (petrol ve doğalgaz ürünleri)",
    "0073": "ÖTV (kolalı gazoz, alkollü içecekler ve tütün mamulleri)",
    "0074": "ÖTV (dayanıklı tüketim ve diğer mallar)",
    "0075": "ÖTV (alkollü içecekler)",
    "0076": "ÖTV (tütün mamulleri)",
    "0077": "ÖTV (kolalı gazozlar)",
    "1047": "Damga vergisi",
    "1048": "Damga vergisi (5035 sayılı Kanun)",
    "4071": "Elektrik ve havagazı tüketim vergisi",
    "4080": "Özel iletişim vergisi",
    "4081": "Özel iletişim vergisi (5035 sayılı Kanun)",  # T-27: eskiden "Telsiz ücreti" yazıyordu (yanlış; gerçek faturada ÖİV)
    "4171": "Petrol ve doğalgaz ürünlerine ilişkin ÖTV tevkifatı",
    "8001": "Borsa tescil ücreti",
    "8002": "Enerji fonu",
    "8004": "TRT payı",
    "8005": "Elektrik tüketim vergisi",
    "8006": "Telsiz kullanım ücreti",
    "8007": "Telsiz ruhsat ücreti",
    "8008": "Çevre temizlik vergisi",
    "9015": "KDV tevkifatı",
    "9021": "Banka ve sigorta muameleleri vergisi (4961 sayılı Kanun)",
    "9040": "Mera fonu",
    "9077": "ÖTV (motorlu taşıtlar, tescile tabi olanlar)",
    "9944": "Belediyelere ödenen hal rüsumu",
}

TEVKIFAT_KODLARI = {
    "601": "Yapım işleri ile bu işlerle birlikte ifa edilen mühendislik-mimarlık ve etüt-proje hizmetleri",
    "602": "Etüt, plan-proje, danışmanlık, denetim ve benzeri hizmetler",
    "603": "Makine, teçhizat, demirbaş ve taşıtlara ait tadil, bakım ve onarım hizmetleri",
    "604": "Yemek servis hizmeti",
    "605": "Organizasyon hizmeti",
    "606": "İşgücü temin hizmetleri",
    "607": "Özel güvenlik hizmeti",
    "608": "Yapı denetim hizmetleri",
    "609": "Fason olarak yaptırılan tekstil ve konfeksiyon işleri, çanta ve ayakkabı dikim işleri ve bu işlere aracılık hizmetleri",
    "610": "Turistik mağazalara verilen müşteri bulma / götürme hizmetleri",
    "611": "Spor kulüplerinin yayın, reklam ve isim hakkı gelirlerine konu işlemleri",
    "612": "Temizlik hizmeti",
    "613": "Çevre ve bahçe bakım hizmetleri",
    "614": "Servis taşımacılığı hizmeti",
    "615": "Her türlü baskı ve basım hizmetleri",
    "616": "Diğer hizmetler (5018 sayılı Kanun kapsamındaki idare, kurum ve kuruluşlara)",
    "617": "Hurda metalden elde edilen külçe teslimleri",
    "618": "Hurda metalden elde edilenler dışındaki bakır, çinko, alüminyum ve kurşun külçe teslimleri",
    "619": "Bakır, çinko, alüminyum ve kurşun ürünlerinin teslimi",
    "620": "İstisnadan vazgeçenlerin hurda ve atık teslimi",
    "621": "Metal, plastik, lastik, kauçuk, kâğıt ve cam hurda ve atıklardan elde edilen hammadde teslimi",
    "622": "Pamuk, tiftik, yün ve yapağı ile ham post ve deri teslimleri",
    "623": "Ağaç ve orman ürünleri teslimi",
    "624": "Yük taşımacılığı hizmeti",
    "625": "Ticari reklam hizmetleri",
    "626": "Diğer teslimler",
    "627": "Demir-çelik ve alaşımlarından mamul ürünlerin teslimi",
}

# UN/ECE Rec 20 — faturalarda en sık görülen birimler
BIRIMLER = {
    "C62": "Adet", "NIU": "Adet", "KGM": "Kilogram", "GRM": "Gram", "TNE": "Ton", "LTR": "Litre", "MLT": "Mililitre",
    "MTR": "Metre", "CMT": "Santimetre", "MMT": "Milimetre", "KMT": "Kilometre", "MTK": "Metrekare", "MTQ": "Metreküp",
    "HUR": "Saat", "MIN": "Dakika", "DAY": "Gün", "MON": "Ay", "ANN": "Yıl", "SET": "Set", "PR": "Çift", "PA": "Paket",
    "PK": "Paket", "BX": "Kutu", "CT": "Karton", "BG": "Torba", "KWH": "Kilovat-saat", "MWH": "Megavat-saat",
    "D61": "Dakika", "CCT": "Taşıma kapasitesi (ton)", "NCL": "Hücre", "B32": "Kilogram-metre kare", "LPA": "Litre saf alkol",
}

# UN/ECE 4461 ödeme şekilleri (UBL-TR'de kullanılanlar)
ODEME_YONTEMLERI = {
    "1": "Belirtilmemiş",
    "10": "Nakit",
    "20": "Çek",
    "30": "Havale / EFT",
    "42": "Banka hesabına ödeme",
    "48": "Banka kartı",
    "49": "Otomatik ödeme talimatı",
    "54": "Kredi kartı",
    "97": "Takas / mahsup",
    "ZZZ": "Karşılıklı anlaşma",
}


def ad(tablo: dict[str, str], kod: str) -> str:
    """Tablodaki ad; bilinmeyen kod olduğu gibi döner (uydurma yok)."""
    return tablo.get(kod, kod)
