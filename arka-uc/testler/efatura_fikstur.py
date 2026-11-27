"""
UBL-TR fatura fikstürü — gerçek biçimli ama sahte e-fatura / e-arşiv XML'i üretir (taraflar, kalemler, KDV, tevkifat,
ödeme). Tutarlar Decimal ile hesaplanır; `boz` ile belge toplamları kasten bozulur (doğrulama testleri). Kişi, firma ve
numaralar uydurmadır; VKN'ler sağlamadan geçer (kimlik.vkn_kontrol_hanesi).
"""

from __future__ import annotations

import base64
import io
import uuid
import zipfile
from decimal import ROUND_HALF_UP, Decimal

from uygulama.kimlik import vkn_kontrol_hanesi

KURUS = Decimal("0.01")
MUKELLEF_VKN = "385012345" + vkn_kontrol_hanesi("385012345")
SATICI_VKN = "123456789" + vkn_kontrol_hanesi("123456789")
BASKA_VKN = "987654321" + vkn_kontrol_hanesi("987654321")

_NS = ('xmlns="urn:oasis:names:specification:ubl:schema:xsd:Invoice-2" '
       'xmlns:cac="urn:oasis:names:specification:ubl:schema:xsd:CommonAggregateComponents-2" '
       'xmlns:cbc="urn:oasis:names:specification:ubl:schema:xsd:CommonBasicComponents-2" '
       'xmlns:ext="urn:oasis:names:specification:ubl:schema:xsd:CommonExtensionComponents-2"')

VARSAYILAN_KALEMLER = [
    {"ad": "Piliç yemi", "miktar": "1200", "birim": "KGM", "fiyat": "10.30", "kdv": "20", "kod": "PY-01"},
    {"ad": "Nakliye", "miktar": "1", "birim": "C62", "fiyat": "500.00", "kdv": "20"},
]


def tckn_uret(ilk_dokuz: str = "100000001") -> str:
    h = [int(k) for k in ilk_dokuz]
    onuncu = ((h[0] + h[2] + h[4] + h[6] + h[8]) * 7 - (h[1] + h[3] + h[5] + h[7])) % 10
    onbirinci = (sum(h) + onuncu) % 10
    return f"{ilk_dokuz}{onuncu}{onbirinci}"


def _taraf(kimlik: str, ad: str, sahis: bool = False) -> str:
    sema = "TCKN" if sahis else "VKN"
    if sahis:
        ad_kismi, soyad = ad.rsplit(" ", 1)
        isim = f"<cac:Person><cbc:FirstName>{ad_kismi}</cbc:FirstName><cbc:FamilyName>{soyad}</cbc:FamilyName></cac:Person>"
        unvan = ""
    else:
        isim = ""
        unvan = f"<cac:PartyName><cbc:Name>{ad}</cbc:Name></cac:PartyName>"
    return (f"<cac:Party><cac:PartyIdentification><cbc:ID schemeID=\"{sema}\">{kimlik}</cbc:ID></cac:PartyIdentification>{unvan}"
            "<cac:PostalAddress><cbc:StreetName>Sanayi Cad. No 5</cbc:StreetName><cbc:CitySubdivisionName>Ceyhan</cbc:CitySubdivisionName>"
            "<cbc:CityName>Adana</cbc:CityName><cac:Country><cbc:Name>Türkiye</cbc:Name></cac:Country></cac:PostalAddress>"
            f"<cac:PartyTaxScheme><cac:TaxScheme><cbc:Name>Ceyhan</cbc:Name></cac:TaxScheme></cac:PartyTaxScheme>{isim}</cac:Party>")


def _para(d: Decimal, pb: str) -> str:
    return f' currencyID="{pb}">{d.quantize(KURUS)}'


def fatura_govdesi(*, numara: str = "ABC2026000000001", ettn: str | None = None, tarih: str = "2026-10-05", profil: str = "TEMELFATURA",
                   tur: str = "SATIS", para_birimi: str = "TRY", satici: tuple[str, str] = (SATICI_VKN, "Yıldız Yem San. A.Ş."),
                   alici: tuple[str, str] = (MUKELLEF_VKN, "Örnek Gıda Ltd."), alici_sahis: bool = False,
                   kalemler: list[dict[str, str]] | None = None, iskonto: str = "0.00", tevkifat: dict[str, str] | None = None,
                   odeme: dict[str, str] | None = None, notlar: tuple[str, ...] = (), boz: dict[str, str] | None = None,
                   baslik_vergi: str | None = None, diger_vergiler: list[dict[str, str]] | None = None, satir_vergisiz: bool = False,
                   yuvarlama: str = "0.00", gizli_matrah: str = "0.00", matrah_kaydir: str = "0.00", kur: dict[str, str] | None = None,
                   iade_referansi: tuple[str, str] | None = None, sablon: bytes | None = None) -> str:
    """Invoice gövdesi (xml bildirimi olmadan; zarf içine konabilir).

    Gerçek faturalarda görülen yapılar (15.11.2026 örnek paketi; burada sahte tutarlarla): `baslik_vergi` başlıktaki vergi tutarını
    alt toplamlardan ayırır ("net" = KDV − tevkifat; ya da açık tutar: KDV dışı vergiyi içermeyen başlık); `diger_vergiler` KDV
    dışı vergi alt toplamı ekler ({kod, oran, matrah, tutar}); `satir_vergisiz` kalemlere vergi yazmaz; `yuvarlama`
    PayableRoundingAmount yazar ve ödenecek tutara katar; `gizli_matrah` kalemlerde görünmeyen tutarı belge matrahına ve KDV'sine
    katar; `matrah_kaydir` yalnız ilk KDV alt toplamının matrahını kaydırır (belge toplamları değişmez); `kur` belge düzeyi kur yazar
    (T-16 PricingExchangeRate: {oran, kaynak [belgenin para birimi], hedef [TRY], tarih [belge tarihi]})."""
    kalemler = kalemler if kalemler is not None else VARSAYILAN_KALEMLER
    boz = boz or {}
    pb = para_birimi
    satirlar, mal_hizmet, kdv_oranlara = [], Decimal("0.00"), {}
    tevkifatli_kdv = Decimal("0.00")  # T-26: kalemde "tevkifatsiz" varsa o kalem tevkifata girmez (karışık fatura)
    for i, k in enumerate(kalemler, 1):
        miktar, fiyat, oran = Decimal(k["miktar"]), Decimal(k["fiyat"]), Decimal(k["kdv"])
        satir_iskonto = Decimal(k.get("iskonto", "0"))
        tutar = (miktar * fiyat - satir_iskonto).quantize(KURUS)
        kdv = Decimal(k["kdv_tutari"]) if "kdv_tutari" in k else (tutar * oran / 100).quantize(KURUS, rounding=ROUND_HALF_UP)
        mal_hizmet += tutar
        matrah_t, kdv_t = kdv_oranlara.get(oran, (Decimal("0.00"), Decimal("0.00")))
        kdv_oranlara[oran] = (matrah_t + tutar, kdv_t + kdv)
        isk = (f"<cac:AllowanceCharge><cbc:ChargeIndicator>false</cbc:ChargeIndicator><cbc:Amount{_para(satir_iskonto, pb)}</cbc:Amount>"
               f"<cbc:BaseAmount{_para(miktar * fiyat, pb)}</cbc:BaseAmount></cac:AllowanceCharge>") if satir_iskonto else ""
        kalem_tevkifati = tevkifat if tevkifat and not k.get("tevkifatsiz") else None
        tevkifatli_kdv += kdv if kalem_tevkifati else Decimal("0.00")
        tevk_satir = (f"<cac:WithholdingTaxTotal><cbc:TaxAmount{_para((kdv * Decimal(tevkifat['oran']) / 100), pb)}</cbc:TaxAmount><cac:TaxSubtotal>"
                      f"<cbc:TaxableAmount{_para(kdv, pb)}</cbc:TaxableAmount><cbc:TaxAmount{_para((kdv * Decimal(tevkifat['oran']) / 100), pb)}</cbc:TaxAmount>"
                      f"<cbc:Percent>{tevkifat['oran']}</cbc:Percent><cac:TaxCategory><cac:TaxScheme><cbc:Name>KDV Tevkifat</cbc:Name>"
                      f"<cbc:TaxTypeCode>{tevkifat['kod']}</cbc:TaxTypeCode></cac:TaxScheme></cac:TaxCategory></cac:TaxSubtotal></cac:WithholdingTaxTotal>") if kalem_tevkifati else ""
        kod = f"<cac:SellersItemIdentification><cbc:ID>{k['kod']}</cbc:ID></cac:SellersItemIdentification>" if k.get("kod") else ""
        satir_vergi = "" if satir_vergisiz else (
            f"<cac:TaxTotal><cbc:TaxAmount{_para(kdv, pb)}</cbc:TaxAmount><cac:TaxSubtotal><cbc:TaxableAmount{_para(tutar, pb)}</cbc:TaxableAmount>"
            f"<cbc:TaxAmount{_para(kdv, pb)}</cbc:TaxAmount><cbc:Percent>{oran}</cbc:Percent><cac:TaxCategory><cac:TaxScheme><cbc:Name>KDV</cbc:Name>"
            "<cbc:TaxTypeCode>0015</cbc:TaxTypeCode></cac:TaxScheme></cac:TaxCategory></cac:TaxSubtotal></cac:TaxTotal>")
        satirlar.append(
            f"<cac:InvoiceLine><cbc:ID>{i}</cbc:ID><cbc:InvoicedQuantity unitCode=\"{k['birim']}\">{miktar}</cbc:InvoicedQuantity>"
            f"<cbc:LineExtensionAmount{_para(tutar, pb)}</cbc:LineExtensionAmount>{isk}"
            f"{satir_vergi}{tevk_satir}"
            f"<cac:Item><cbc:Name>{k['ad']}</cbc:Name>{kod}</cac:Item><cac:Price><cbc:PriceAmount{_para(fiyat, pb)}</cbc:PriceAmount></cac:Price></cac:InvoiceLine>"
        )
    gizli = Decimal(gizli_matrah)
    if gizli:  # kalemlerde yok, belge matrahında var (ör. kalemleştirilmemiş tüketim vergisi ya da hizmet bedeli)
        ilk_oran = next(iter(kdv_oranlara))
        matrah_t, kdv_t = kdv_oranlara[ilk_oran]
        kdv_oranlara[ilk_oran] = (matrah_t + gizli, kdv_t + (gizli * ilk_oran / 100).quantize(KURUS, rounding=ROUND_HALF_UP))
        mal_hizmet += gizli
    belge_iskonto = Decimal(iskonto)
    vergiler_haric = mal_hizmet - belge_iskonto
    kdv_toplam = sum((k for _, k in kdv_oranlara.values()), Decimal("0.00"))
    diger_vergiler = diger_vergiler or []
    diger_toplam = sum((Decimal(v["tutar"]) for v in diger_vergiler), Decimal("0.00"))
    vergiler_dahil = vergiler_haric + kdv_toplam + diger_toplam
    tevkifat_tutar = (tevkifatli_kdv * Decimal(tevkifat["oran"]) / 100).quantize(KURUS, rounding=ROUND_HALF_UP) if tevkifat else Decimal("0.00")
    yuvarlama_tutari = Decimal(yuvarlama)
    odenecek = vergiler_dahil - tevkifat_tutar + yuvarlama_tutari
    if baslik_vergi is None:
        baslik = kdv_toplam + diger_toplam
    else:
        baslik = kdv_toplam + diger_toplam - tevkifat_tutar if baslik_vergi == "net" else Decimal(baslik_vergi)
    kaydir = Decimal(matrah_kaydir)
    alt_toplamlar = "".join(
        f"<cac:TaxSubtotal><cbc:TaxableAmount{_para(Decimal(v['matrah']), pb)}</cbc:TaxableAmount><cbc:TaxAmount{_para(Decimal(v['tutar']), pb)}</cbc:TaxAmount>"
        f"<cbc:Percent>{v['oran']}</cbc:Percent><cac:TaxCategory><cac:TaxScheme><cbc:Name>{v.get('ad', 'Vergi')}</cbc:Name>"
        f"<cbc:TaxTypeCode>{v['kod']}</cbc:TaxTypeCode></cac:TaxScheme></cac:TaxCategory></cac:TaxSubtotal>"
        for v in diger_vergiler)
    alt_toplamlar += "".join(
        f"<cac:TaxSubtotal><cbc:TaxableAmount{_para(m + (kaydir if sira == 0 else 0), pb)}</cbc:TaxableAmount><cbc:TaxAmount{_para(v, pb)}</cbc:TaxAmount><cbc:Percent>{oran}</cbc:Percent>"
        f"<cac:TaxCategory><cac:TaxScheme><cbc:Name>KDV</cbc:Name><cbc:TaxTypeCode>0015</cbc:TaxTypeCode></cac:TaxScheme></cac:TaxCategory></cac:TaxSubtotal>"
        for sira, (oran, (m, v)) in enumerate(sorted(kdv_oranlara.items())))
    tevk = (f"<cac:WithholdingTaxTotal><cbc:TaxAmount{_para(tevkifat_tutar, pb)}</cbc:TaxAmount><cac:TaxSubtotal>"
            f"<cbc:TaxableAmount{_para(tevkifatli_kdv, pb)}</cbc:TaxableAmount><cbc:TaxAmount{_para(tevkifat_tutar, pb)}</cbc:TaxAmount><cbc:Percent>{tevkifat['oran']}</cbc:Percent>"
            f"<cac:TaxCategory><cac:TaxScheme><cbc:Name>KDV Tevkifat</cbc:Name><cbc:TaxTypeCode>{tevkifat['kod']}</cbc:TaxTypeCode></cac:TaxScheme></cac:TaxCategory>"
            f"</cac:TaxSubtotal></cac:WithholdingTaxTotal>") if tevkifat else ""
    odeme_xml = ""
    if odeme:
        odeme_xml = (f"<cac:PaymentMeans><cbc:PaymentMeansCode>{odeme['kod']}</cbc:PaymentMeansCode><cbc:PaymentDueDate>{odeme.get('vade', '')}</cbc:PaymentDueDate>"
                     f"<cac:PayeeFinancialAccount><cbc:ID>{odeme.get('iban', '')}</cbc:ID></cac:PayeeFinancialAccount></cac:PaymentMeans>"
                     f"<cac:PaymentTerms><cbc:Note>{odeme.get('not', '')}</cbc:Note></cac:PaymentTerms>")
    kur_xml = (f"<cac:PricingExchangeRate><cbc:SourceCurrencyCode>{kur.get('kaynak', pb)}</cbc:SourceCurrencyCode>"
               f"<cbc:TargetCurrencyCode>{kur.get('hedef', 'TRY')}</cbc:TargetCurrencyCode><cbc:CalculationRate>{kur['oran']}</cbc:CalculationRate>"
               f"<cbc:Date>{kur.get('tarih', tarih)}</cbc:Date></cac:PricingExchangeRate>") if kur else ""
    toplam = {"LineExtensionAmount": mal_hizmet, "TaxExclusiveAmount": vergiler_haric, "TaxInclusiveAmount": vergiler_dahil,
              "AllowanceTotalAmount": belge_iskonto, **({"PayableRoundingAmount": yuvarlama_tutari} if yuvarlama_tutari else {}), "PayableAmount": odenecek}
    para_toplam = "".join(f"<cbc:{ad}{_para(Decimal(boz.get(ad, deger)), pb)}</cbc:{ad}>" for ad, deger in toplam.items())
    return (f"<Invoice {_NS}><ext:UBLExtensions><ext:UBLExtension><ext:ExtensionContent/></ext:UBLExtension></ext:UBLExtensions>"
            f"<cbc:UBLVersionID>2.1</cbc:UBLVersionID><cbc:CustomizationID>TR1.2</cbc:CustomizationID><cbc:ProfileID>{profil}</cbc:ProfileID>"
            f"<cbc:ID>{numara}</cbc:ID><cbc:CopyIndicator>false</cbc:CopyIndicator><cbc:UUID>{ettn or uuid.uuid4()}</cbc:UUID>"
            f"<cbc:IssueDate>{tarih}</cbc:IssueDate><cbc:IssueTime>10:15:00</cbc:IssueTime><cbc:InvoiceTypeCode>{tur}</cbc:InvoiceTypeCode>"
            + "".join(f"<cbc:Note>{n}</cbc:Note>" for n in notlar)
            + f"<cbc:DocumentCurrencyCode>{pb}</cbc:DocumentCurrencyCode><cbc:LineCountNumeric>{len(kalemler)}</cbc:LineCountNumeric>"
            + (f"<cac:BillingReference><cac:InvoiceDocumentReference><cbc:ID>{iade_referansi[0]}</cbc:ID><cbc:IssueDate>{iade_referansi[1]}</cbc:IssueDate>"
               "</cac:InvoiceDocumentReference></cac:BillingReference>" if iade_referansi else "")
            + (f"<cac:AdditionalDocumentReference><cbc:ID>{numara}</cbc:ID><cbc:IssueDate>{tarih}</cbc:IssueDate><cbc:DocumentType>XSLT</cbc:DocumentType>"
               f"<cac:Attachment><cbc:EmbeddedDocumentBinaryObject characterSetCode=\"UTF-8\" encodingCode=\"Base64\" filename=\"{numara}.xslt\" "
               f"mimeCode=\"application/xml\">{base64.encodebytes(sablon).decode('ascii')}</cbc:EmbeddedDocumentBinaryObject></cac:Attachment>"
               "</cac:AdditionalDocumentReference>" if sablon is not None else "")
            + f"<cac:AccountingSupplierParty>{_taraf(*satici)}</cac:AccountingSupplierParty>"
            f"<cac:AccountingCustomerParty>{_taraf(*alici, sahis=alici_sahis)}</cac:AccountingCustomerParty>{odeme_xml}{kur_xml}"
            f"<cac:TaxTotal><cbc:TaxAmount{_para(baslik, pb)}</cbc:TaxAmount>{alt_toplamlar}</cac:TaxTotal>{tevk}"
            f"<cac:LegalMonetaryTotal>{para_toplam}</cac:LegalMonetaryTotal>{''.join(satirlar)}</Invoice>")


def fatura_xml(**secenekler: object) -> bytes:
    return ('<?xml version="1.0" encoding="UTF-8"?>\n' + fatura_govdesi(**secenekler)).encode("utf-8")  # type: ignore[arg-type]


def zarf_xml(*govdeler: str) -> bytes:
    """SBDH zarfı: birden çok fatura tek dosyada (entegratör paketleri böyle gelebilir)."""
    return ('<?xml version="1.0" encoding="UTF-8"?><sh:StandardBusinessDocument xmlns:sh="http://www.unece.org/cefact/namespaces/StandardBusinessDocumentHeader">'
            '<sh:StandardBusinessDocumentHeader><sh:HeaderVersion>1.0</sh:HeaderVersion></sh:StandardBusinessDocumentHeader>'
            + "".join(govdeler) + "</sh:StandardBusinessDocument>").encode("utf-8")


def zip_paketi(dosyalar: dict[str, bytes]) -> bytes:
    tampon = io.BytesIO()
    with zipfile.ZipFile(tampon, "w", zipfile.ZIP_DEFLATED) as z:
        for ad, bayt in dosyalar.items():
            z.writestr(ad, bayt)
    return tampon.getvalue()


# T-51: GİB görünümü testleri için uydurma görünüm şablonu (gerçek bir şablon değil; UBL-TR alanlarını tabloya döker). Gerçek faturalarda
# şablonu gönderen yazar ve içinde betik (QR kod), dış adres, logo bulunabilir: güvenlik testleri kendi kötü şablonlarını yazar.
ORNEK_SABLON = """<?xml version="1.0" encoding="UTF-8"?>
<xsl:stylesheet version="1.0" xmlns:xsl="http://www.w3.org/1999/XSL/Transform" exclude-result-prefixes="inv cac cbc"
  xmlns:inv="urn:oasis:names:specification:ubl:schema:xsd:Invoice-2"
  xmlns:cac="urn:oasis:names:specification:ubl:schema:xsd:CommonAggregateComponents-2"
  xmlns:cbc="urn:oasis:names:specification:ubl:schema:xsd:CommonBasicComponents-2">
  <xsl:output method="html" encoding="UTF-8"/>
  <xsl:template match="/inv:Invoice">
    <html><head><title>e-Belge</title>
      <style>body{font-family:Tahoma,Arial,sans-serif;font-size:12px;margin:24px;color:#111} table{border-collapse:collapse}
        .cizgili td,.cizgili th{border:1px solid #333;padding:3px 6px} .baslik{font-size:18px;font-weight:bold} .sag{text-align:right}
        .kutu{border:1px solid #333;padding:6px;margin:8px 0}</style></head>
    <body>
      <table style="width:100%"><tr>
        <td style="width:60%;vertical-align:top"><b><xsl:value-of select="cac:AccountingSupplierParty/cac:Party/cac:PartyName/cbc:Name"/></b><br/>
          <xsl:value-of select="cac:AccountingSupplierParty/cac:Party/cac:PostalAddress/cbc:StreetName"/><br/>
          Vergi Dairesi: <xsl:value-of select="cac:AccountingSupplierParty/cac:Party/cac:PartyTaxScheme/cac:TaxScheme/cbc:Name"/><br/>
          VKN: <xsl:value-of select="cac:AccountingSupplierParty/cac:Party/cac:PartyIdentification/cbc:ID"/></td>
        <td class="baslik" style="text-align:center">e-FATURA</td></tr></table>
      <div class="kutu"><b>SAYIN</b><br/><xsl:value-of select="cac:AccountingCustomerParty/cac:Party/cac:PartyName/cbc:Name"/><br/>
        VKN: <xsl:value-of select="cac:AccountingCustomerParty/cac:Party/cac:PartyIdentification/cbc:ID"/></div>
      <table class="cizgili" style="margin-left:auto"><tr><th>Fatura No</th><td><xsl:value-of select="cbc:ID"/></td></tr>
        <tr><th>Fatura Tarihi</th><td><xsl:value-of select="cbc:IssueDate"/></td></tr>
        <tr><th>Senaryo</th><td><xsl:value-of select="cbc:ProfileID"/></td></tr></table>
      <p>ETTN: <xsl:value-of select="cbc:UUID"/></p>
      <table class="cizgili" style="width:100%"><tr><th>Sıra</th><th>Mal Hizmet</th><th>Miktar</th><th>Birim Fiyat</th><th>Mal Hizmet Tutarı</th></tr>
        <xsl:for-each select="cac:InvoiceLine"><tr><td><xsl:value-of select="cbc:ID"/></td><td><xsl:value-of select="cac:Item/cbc:Name"/></td>
          <td class="sag"><xsl:value-of select="cbc:InvoicedQuantity"/></td><td class="sag"><xsl:value-of select="cac:Price/cbc:PriceAmount"/></td>
          <td class="sag"><xsl:value-of select="cbc:LineExtensionAmount"/></td></tr></xsl:for-each></table>
      <table class="cizgili" style="margin-left:auto;margin-top:8px">
        <tr><th>Hesaplanan KDV</th><td class="sag"><xsl:value-of select="cac:TaxTotal/cbc:TaxAmount"/></td></tr>
        <tr><th>Ödenecek Tutar</th><td class="sag"><xsl:value-of select="cac:LegalMonetaryTotal/cbc:PayableAmount"/></td></tr></table>
      <xsl:for-each select="cbc:Note"><p><b>Not: </b><xsl:value-of select="."/></p></xsl:for-each>
    </body></html>
  </xsl:template>
</xsl:stylesheet>
""".encode("utf-8")
