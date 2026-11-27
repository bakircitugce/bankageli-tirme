"""
UBL-TR XML okuyucu — e-Fatura ve e-Arşiv faturasını (tek Invoice ya da SBDH zarfı içindeki Invoice'lar) Fatura modeline çevirir.

Güvenlik: DOCTYPE / ENTITY bildirimi olan XML reddedilir (varlık genişletme saldırıları; UBL faturada DOCTYPE olmaz).
Tutarlar XSD biçimindedir (nokta ondalık, "1234.56") ve doğrudan Decimal'e çevrilir; Türkçe biçim burada beklenmez.
Zorunlu alan yoksa (ETTN, numara, tarih) EFaturaOkumaHatasi; öteki eksikler uyarı olarak dogrulama.py'de işaretlenir.
İmza (ext:UBLExtensions) okunmaz, doğrulanmaz: imza doğrulama entegratörün işi (T-8 sonrası).
"""

from __future__ import annotations

import re
import xml.etree.ElementTree as ET
from decimal import Decimal, InvalidOperation

from . import kodlar
from ..kimlik import kimlik_turu
from .model import Fatura, Kalem, Kur, Odeme, Referans, Taraf, Tevkifat, Toplamlar, Vergi

NS = {
    "inv": "urn:oasis:names:specification:ubl:schema:xsd:Invoice-2",
    "cbc": "urn:oasis:names:specification:ubl:schema:xsd:CommonBasicComponents-2",
    "cac": "urn:oasis:names:specification:ubl:schema:xsd:CommonAggregateComponents-2",
    "sh": "http://www.unece.org/cefact/namespaces/StandardBusinessDocumentHeader",
}
_INVOICE = f"{{{NS['inv']}}}Invoice"
_SIFIR = Decimal("0.00")
_KDV = "0015"
_YASAK = re.compile(rb"<!\s*(DOCTYPE|ENTITY)", re.IGNORECASE)


class EFaturaOkumaHatasi(ValueError):
    """Dosya UBL-TR fatura olarak okunamadı."""


def oku_hepsi(bayt: bytes, kaynak_dosya: str = "") -> list[Fatura]:
    """Bir XML dosyasındaki bütün faturalar: tek Invoice ya da zarf (StandardBusinessDocument) içindekiler."""
    if _YASAK.search(bayt[:4096]):
        raise EFaturaOkumaHatasi("DOCTYPE/ENTITY bildirimi olan XML kabul edilmez")
    try:
        kok = ET.fromstring(bayt)
    except ET.ParseError as hata:
        raise EFaturaOkumaHatasi(f"XML çözümlenemedi: {hata}") from None
    faturalar = [kok] if kok.tag == _INVOICE else list(kok.iter(_INVOICE))
    if not faturalar:
        raise EFaturaOkumaHatasi("UBL Invoice bulunamadı (kök etiketi: %s)" % kok.tag.split("}")[-1])
    return [_fatura(f, kaynak_dosya) for f in faturalar]


def oku(bayt: bytes, kaynak_dosya: str = "") -> Fatura:
    """Tek fatura bekleyen çağrılar için; dosyada birden çok fatura varsa ilkini verir."""
    return oku_hepsi(bayt, kaynak_dosya)[0]


def _metin(e: ET.Element | None, yol: str) -> str:
    if e is None:
        return ""
    bulunan = e.find(yol, NS)
    return (bulunan.text or "").strip() if bulunan is not None else ""


def _tutar(e: ET.Element | None, yol: str, varsayilan: Decimal | None = _SIFIR) -> Decimal | None:
    metin = _metin(e, yol)
    if not metin:
        return varsayilan
    try:
        return Decimal(metin)
    except InvalidOperation:
        raise EFaturaOkumaHatasi(f"tutar çözülemedi: {yol} = {metin!r}") from None


def _para(e: ET.Element | None, yol: str) -> Decimal:
    deger = _tutar(e, yol, _SIFIR)
    return (deger if deger is not None else _SIFIR).quantize(Decimal("0.01"))


def _taraf(parti: ET.Element | None) -> Taraf:
    kimlik = ""
    for kimlik_el in parti.findall("cac:PartyIdentification/cbc:ID", NS) if parti is not None else []:
        if (kimlik_el.get("schemeID") or "").upper() in ("VKN", "TCKN"):
            kimlik = (kimlik_el.text or "").strip()
            break
    unvan = _metin(parti, "cac:PartyName/cbc:Name")
    if not unvan:
        unvan = " ".join(p for p in (_metin(parti, "cac:Person/cbc:FirstName"), _metin(parti, "cac:Person/cbc:FamilyName")) if p)
    adres_parcalari = (_metin(parti, "cac:PostalAddress/cbc:StreetName"), _metin(parti, "cac:PostalAddress/cbc:BuildingName"),
                       _metin(parti, "cac:PostalAddress/cbc:BuildingNumber"))
    return Taraf(
        kimlik=kimlik,
        kimlik_turu=kimlik_turu(kimlik) if kimlik else None,
        unvan=unvan,
        vergi_dairesi=_metin(parti, "cac:PartyTaxScheme/cac:TaxScheme/cbc:Name"),
        il=_metin(parti, "cac:PostalAddress/cbc:CityName"),
        ilce=_metin(parti, "cac:PostalAddress/cbc:CitySubdivisionName"),
        adres=" ".join(p for p in adres_parcalari if p),
    )


def _vergi_alt_toplamlari(kapsayan: ET.Element, yol: str) -> list[Vergi]:
    vergiler = []
    for toplam in kapsayan.findall(yol, NS):
        for alt in toplam.findall("cac:TaxSubtotal", NS):
            kod = _metin(alt, "cac:TaxCategory/cac:TaxScheme/cbc:TaxTypeCode")
            vergiler.append(Vergi(
                tur_kodu=kod,
                ad=_metin(alt, "cac:TaxCategory/cac:TaxScheme/cbc:Name") or kodlar.ad(kodlar.VERGI_TURLERI, kod),
                oran=_tutar(alt, "cbc:Percent", None),
                matrah=_para(alt, "cbc:TaxableAmount"),
                tutar=_para(alt, "cbc:TaxAmount"),
                istisna_kodu=_metin(alt, "cac:TaxCategory/cbc:TaxExemptionReasonCode"),
                istisna_nedeni=_metin(alt, "cac:TaxCategory/cbc:TaxExemptionReason"),
            ))
    return vergiler


def _kalem(satir: ET.Element) -> Kalem:
    miktar_el = satir.find("cbc:InvoicedQuantity", NS)
    birim = (miktar_el.get("unitCode") or "").strip() if miktar_el is not None else ""
    iskonto = _SIFIR
    for ic in satir.findall("cac:AllowanceCharge", NS):
        if _metin(ic, "cbc:ChargeIndicator").lower() == "false":
            iskonto += _para(ic, "cbc:Amount")
    kdv_orani, kdv_tutari, diger = None, _SIFIR, _SIFIR
    for v in _vergi_alt_toplamlari(satir, "cac:TaxTotal"):
        if v.tur_kodu == _KDV:
            kdv_orani, kdv_tutari = v.oran, kdv_tutari + v.tutar
        else:
            diger += v.tutar
    tevkifat = satir.find("cac:WithholdingTaxTotal/cac:TaxSubtotal", NS)
    return Kalem(
        sira=_metin(satir, "cbc:ID"),
        ad=_metin(satir, "cac:Item/cbc:Name"),
        aciklama=_metin(satir, "cac:Item/cbc:Description"),
        miktar=(_tutar(satir, "cbc:InvoicedQuantity", _SIFIR) or _SIFIR).normalize(),
        birim=birim,
        birim_adi=kodlar.ad(kodlar.BIRIMLER, birim),
        birim_fiyat=(_tutar(satir, "cac:Price/cbc:PriceAmount", _SIFIR) or _SIFIR),
        iskonto=iskonto,
        tutar=_para(satir, "cbc:LineExtensionAmount"),
        kdv_orani=kdv_orani,
        kdv_tutari=kdv_tutari,
        diger_vergi=diger,
        tevkifat_orani=_tutar(tevkifat, "cbc:Percent", None) if tevkifat is not None else None,
        satici_kodu=_metin(satir, "cac:Item/cac:SellersItemIdentification/cbc:ID"),
    )


def _odeme(kok: ET.Element) -> Odeme | None:
    arac = kok.find("cac:PaymentMeans", NS)
    sart = _metin(kok, "cac:PaymentTerms/cbc:Note")
    if arac is None and not sart:
        return None
    kod = _metin(arac, "cbc:PaymentMeansCode")
    return Odeme(
        yontem_kodu=kod,
        yontem=kodlar.ad(kodlar.ODEME_YONTEMLERI, kod) if kod else "",
        vade=_metin(arac, "cbc:PaymentDueDate"),
        iban=_metin(arac, "cac:PayeeFinancialAccount/cbc:ID").replace(" ", ""),
        aciklama=sart,
    )


def _fatura(kok: ET.Element, kaynak_dosya: str) -> Fatura:
    ettn, numara, tarih = _metin(kok, "cbc:UUID"), _metin(kok, "cbc:ID"), _metin(kok, "cbc:IssueDate")
    for ad_, deger in (("ETTN (UUID)", ettn), ("fatura numarası (ID)", numara), ("tarih (IssueDate)", tarih)):
        if not deger:
            raise EFaturaOkumaHatasi(f"zorunlu alan yok: {ad_}")
    profil = _metin(kok, "cbc:ProfileID")
    vergiler = _vergi_alt_toplamlari(kok, "cac:TaxTotal")
    tevkifatlar = [
        Tevkifat(kod=v.tur_kodu, ad=kodlar.ad(kodlar.TEVKIFAT_KODLARI, v.tur_kodu), oran=v.oran, matrah=v.matrah, tutar=v.tutar)
        for v in _vergi_alt_toplamlari(kok, "cac:WithholdingTaxTotal")
    ]
    para = kok.find("cac:LegalMonetaryTotal", NS)
    # 🔴 Vergi toplamı alt toplamlardan (TaxSubtotal) alınır, başlıktaki TaxTotal/TaxAmount'tan değil. Gerçek faturalarda başlık
    # tutarı tevkifat düşülmüş yazılıyor (KDV − tevkifat) ya da KDV dışı vergiyi içermeyebiliyor; alt toplamlar her vergiyi tam
    # yazar ve TaxInclusiveAmount onlarla tutar. 15.11.2026 örnek paketi: yedi tevkifatlı faturanın yedisi ve bir elektrik
    # faturası başlık tutarıyla "vergiler dahil tutmuyor" diye yanlış işaretlendi. Alt toplam yoksa başlık tutarına düşülür.
    baslik_vergi = sum((_para(t, "cbc:TaxAmount") for t in kok.findall("cac:TaxTotal", NS)), _SIFIR)
    toplamlar = Toplamlar(
        mal_hizmet=_para(para, "cbc:LineExtensionAmount"),
        iskonto=_para(para, "cbc:AllowanceTotalAmount"),
        ek_ucret=_para(para, "cbc:ChargeTotalAmount"),
        vergiler_haric=_para(para, "cbc:TaxExclusiveAmount"),
        vergi=sum((v.tutar for v in vergiler), _SIFIR) if vergiler else baslik_vergi,
        kdv=sum((v.tutar for v in vergiler if v.tur_kodu == _KDV), _SIFIR),
        vergiler_dahil=_para(para, "cbc:TaxInclusiveAmount"),
        tevkifat=sum((_para(t, "cbc:TaxAmount") for t in kok.findall("cac:WithholdingTaxTotal", NS)), _SIFIR),
        yuvarlama=_para(para, "cbc:PayableRoundingAmount"),
        odenecek=_para(para, "cbc:PayableAmount"),
    )
    return Fatura(
        belge_turu="earsiv" if profil == "EARSIVFATURA" else "efatura",
        profil=profil,
        tur=_metin(kok, "cbc:InvoiceTypeCode"),
        ettn=ettn,
        numara=numara,
        tarih=tarih,
        saat=_metin(kok, "cbc:IssueTime"),
        para_birimi=_metin(kok, "cbc:DocumentCurrencyCode") or "TRY",
        satici=_taraf(kok.find("cac:AccountingSupplierParty/cac:Party", NS)),
        alici=_taraf(kok.find("cac:AccountingCustomerParty/cac:Party", NS)),
        kalemler=[_kalem(s) for s in kok.findall("cac:InvoiceLine", NS)],
        vergiler=vergiler,
        tevkifatlar=tevkifatlar,
        toplamlar=toplamlar,
        odeme=_odeme(kok),
        notlar=[(n.text or "").strip() for n in kok.findall("cbc:Note", NS) if (n.text or "").strip()],
        iade_referanslari=[Referans(_metin(r, "cbc:ID"), _metin(r, "cbc:IssueDate")) for r in kok.findall("cac:BillingReference/cac:InvoiceDocumentReference", NS)
                           if _metin(r, "cbc:ID")],
        kaynak_dosya=kaynak_dosya,
        kur=_kur(kok),
    )


def _kur(kok: ET.Element) -> Kur | None:
    """T-16: belge düzeyi kur (PricingExchangeRate). Oran alanı yoksa None; okunamayan oran 0 olur (belge yine okunur, doğrulama
    kur_gecersiz der — kur yüzünden bütün fatura reddedilmez)."""
    e = kok.find("cac:PricingExchangeRate", NS)
    metin = _metin(e, "cbc:CalculationRate")
    if e is None or not metin:
        return None
    try:
        oran = Decimal(metin)
    except InvalidOperation:
        oran = Decimal("0")
    return Kur(_metin(e, "cbc:SourceCurrencyCode"), _metin(e, "cbc:TargetCurrencyCode"), oran if oran.is_finite() else Decimal("0"),
               _metin(e, "cbc:Date"))


def yon_belirle(fatura: Fatura, mukellef_kimlik: str) -> str | None:
    """Mükellefe göre yön: satıcı mükellefse 'giden' (satış), alıcı mükellefse 'gelen' (alış); ikisi de değilse None."""
    if fatura.satici.kimlik and fatura.satici.kimlik == mukellef_kimlik:
        return "giden"
    if fatura.alici.kimlik and fatura.alici.kimlik == mukellef_kimlik:
        return "gelen"
    return None
