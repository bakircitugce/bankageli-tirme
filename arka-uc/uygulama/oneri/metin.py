"""
Metin yardımcıları — cari adı karşılaştırma ve fatura kalemi kategorisi. Dil modeli yok: kurallar açık, testli, ölçülebilir.

Ad karşılaştırma: Türkçe küçük harf (I → ı, İ → i), noktalama ayıklanır, hukuki ekler (A.Ş., Ltd., Şti., San., Tic. …) atılır,
kalan kelime kümeleri karşılaştırılır (Jaccard; "nakliyat"/"nakliye" gibi kök eşleşmesi tolerans). Kategori: kalem adındaki
kelimeden (akaryakıt, nakliye, kira …); eşleşmezse None — karar motorda NACE'ye göre verilir. Kayıt açıklamasından karşı tarafın
adı (T-20): rakamlı parçalar ve işlem kelimeleri atılır.
"""

from __future__ import annotations

import re
from decimal import Decimal

_HUKUKI = {"aş", "as", "ltd", "şti", "sti", "san", "tic", "ve", "sanayi", "ticaret", "limited", "anonim", "şirketi", "şirket", "ortaklığı",
           "koll", "kom", "inc", "co", "paz", "dış", "iç", "ith", "ihr", "ithalat", "ihracat"}
_AYIRICI = re.compile(r"[^\w]+", re.UNICODE)
# Kayıt açıklamasında karşı tarafın adı olmayan işlem kelimeleri (küçük harf, noktalamasız)
_ISLEM_KELIMELERI = {"ft", "fat", "fatura", "faturası", "faturasi", "no", "nolu", "nr", "tarihli", "ödeme", "odeme", "tahsilat", "tahsilatı",
                     "havale", "eft", "fast", "virman", "mahsup", "devir", "iade", "fiş", "fis", "dekont", "makbuz", "ref", "açılış", "kapanış"}

# kategori → kalem adında aranan kelimeler (küçük harf; alt dize eşleşmesi)
KATEGORILER: dict[str, tuple[str, ...]] = {
    "akaryakit": ("akaryakıt", "benzin", "motorin", "dizel", "lpg", "yakıt"),
    "nakliye": ("nakliye", "nakliyat", "kargo", "taşıma", "lojistik", "kurye"),
    "kira": ("kira",),
    "enerji": ("elektrik", "doğalgaz", "dogalgaz", "enerji"),
    "iletisim": ("telefon", "internet", "gsm", "haberleşme", "data hattı"),
    "bakim": ("bakım", "onarım", "tamir", "yedek parça", "servis ücreti"),
    "ofis": ("kırtasiye", "sarf malzeme", "ofis malzeme", "toner", "kartuş"),
    "yemek": ("yemek", "catering", "öğle yemeği"),
    "reklam": ("reklam", "tanıtım", "ilan", "sponsorluk"),
    "danismanlik": ("danışmanlık", "müşavirlik", "muhasebe", "avukat", "hukuk", "noter"),
    "sigorta": ("sigorta", "kasko", "poliçe"),
    "demirbas": ("bilgisayar", "laptop", "notebook", "yazıcı", "monitör", "klima", "buzdolabı", "mobilya", "masa", "sandalye", "dolap"),
    "tasit": ("otomobil", "kamyonet", "kamyon", "traktör", "forklift", "motosiklet"),
    "makine": ("makine", "makina", "tezgah", "jeneratör", "kompresör"),
    "hizmet": ("hizmet", "hizmeti", "yazılım", "lisans", "abonelik", "eğitim", "temizlik", "güvenlik", "işçilik", "montaj"),
}


def kucult(metin: str) -> str:
    """Türkçe küçük harf: I → ı, İ → i; sonra lower (ASCII lower 'I'yı 'i' yapar, Türkçede yanlıştır)."""
    return metin.replace("I", "ı").replace("İ", "i").lower()


def buyut(metin: str) -> str:
    """Türkçe büyük harf: i → İ, ı → I; sonra upper (ASCII upper 'i'yi 'I' yapar: "Çimento" → "ÇIMENTO", Türkçede yanlıştır)."""
    return metin.replace("ı", "I").replace("i", "İ").upper()


def kelimeler(metin: str) -> set[str]:
    """Hukuki ekler ve tek harfler atılmış kelime kümesi."""
    return {p for p in _AYIRICI.split(kucult(metin)) if len(p) > 1 and p not in _HUKUKI}


def _esit(a: str, b: str) -> bool:
    """Aynı kelime, ya da biri ötekinin başı (≥4 harf), ya da ilk altı harf aynı (nakliye/nakliyat, lojistik/lojistiği)."""
    if a == b:
        return True
    kisa, uzun = (a, b) if len(a) <= len(b) else (b, a)
    if len(kisa) >= 4 and uzun.startswith(kisa):
        return True
    return len(kisa) >= 6 and a[:6] == b[:6]


def benzerlik(a: str, b: str) -> Decimal:
    """0–1: ortak kelime / birleşim (kök eşleşmesi tolerans). Boş kümeyle 0."""
    ka, kb = kelimeler(a), kelimeler(b)
    if not ka or not kb:
        return Decimal("0")
    ortak = sum(1 for x in ka if any(_esit(x, y) for y in kb))
    birlesim = len(ka) + len(kb) - ortak
    return (Decimal(ortak) / Decimal(birlesim)).quantize(Decimal("0.01"))


def aciklama_temizle(metin: str) -> str:
    """Kayıt açıklamasından karşı tarafın adı: rakam içeren parçalar (fatura numarası, tarih, tutar) ve işlem kelimeleri (FT, ödeme,
    havale …) atılır; harf kalmazsa "". Örnek (takma): "FT ABC2026000000123 05/09 ARI YEM SAN." → "ARI YEM SAN." """
    parcalar = [p for p in metin.split() if not any(c.isdigit() for c in p) and kucult(p).strip(".,:;-/()") not in _ISLEM_KELIMELERI]
    sonuc = " ".join(parcalar).strip(" -/.,:;")
    return sonuc[:200] if any(c.isalpha() for c in sonuc) else ""


def kategori(kalem_adi: str) -> str | None:
    """Kalem adından kategori; ilk eşleşen kazanır (sıra: KATEGORILER). Eşleşme yoksa None."""
    metin = kucult(kalem_adi)
    for ad, kelimeler_ in KATEGORILER.items():
        if any(k in metin for k in kelimeler_):
            return ad
    return None


def ilk_harf(ad: str) -> str:
    """Cari harf grubu için adın ilk harfi, Türkçe büyük (ı → I, i → İ)."""
    for harf in kucult(ad).strip():
        if harf.isalpha():
            return buyut(harf)
    return ""
