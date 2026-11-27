"""
Faturanın aslı (T-51; K-84) — GİB görünümü için faturanın asıl XML'i saklanır. İçindeki gömülü görünüm şablonu (UBL-TR'de
cac:AdditionalDocumentReference → cac:Attachment → cbc:EmbeddedDocumentBinaryObject, base64; belge türü "XSLT" ya da dosya adı .xslt)
ayrılır: şablon büro başına bir kez saklanır (aynı şablon yüzlerce faturada; depo.asil_yaz), faturanın XML'inde yalnız o base64 metin
boşaltılır, geri kalanı bayt bayt aynı kalır. Tek dosyada birden çok fatura (SBDH zarfı) varsa her fatura ayrı yazılır. Okuyucunun kuralı
burada da geçerli: DOCTYPE / ENTITY bildirimi olan XML'e dokunulmaz. Okunamayan dosyada boş sonuç (okuyucu zaten açık hata verir).
"""

from __future__ import annotations

import base64
import binascii
import hashlib
import re
import xml.etree.ElementTree as ET
from dataclasses import dataclass

from .okuyucu import _INVOICE, _YASAK, NS

EN_BUYUK_SABLON = 2 * 1024 * 1024
XSL = b"http://www.w3.org/1999/XSL/Transform"


@dataclass(frozen=True)
class Asil:
    """Bir faturanın aslı: şablonu boşaltılmış XML ve (varsa) gömülü görünüm şablonu."""
    ettn: str
    xml: bytes
    sablon: bytes | None

    @property
    def sablon_ozeti(self) -> str | None:
        return hashlib.sha256(self.sablon).hexdigest() if self.sablon is not None else None


def faturalarin_asli(bayt: bytes) -> dict[str, Asil]:
    """Dosyadaki her faturanın aslı, ETTN'ye göre."""
    if _YASAK.search(bayt[:4096]):
        return {}
    try:
        kok = ET.fromstring(bayt)
    except ET.ParseError:
        return {}
    faturalar = [(kok, bayt)] if kok.tag == _INVOICE else [(f, ET.tostring(f, encoding="utf-8")) for f in kok.iter(_INVOICE)]
    sonuc: dict[str, Asil] = {}
    for fatura, ham in faturalar:
        ettn = (fatura.findtext("cbc:UUID", "", NS) or "").strip()
        if ettn:
            xml, sablon = _sablonu_ayir(fatura, ham)
            sonuc[ettn] = Asil(ettn, xml, sablon)
    return sonuc


def _sablonu_ayir(fatura: ET.Element, ham: bytes) -> tuple[bytes, bytes | None]:
    for ref in fatura.findall("cac:AdditionalDocumentReference", NS):
        nesne = ref.find("cac:Attachment/cbc:EmbeddedDocumentBinaryObject", NS)
        metin = (nesne.text or "") if nesne is not None else ""
        if not metin.strip():
            continue
        tur = " ".join(filter(None, (ref.findtext("cbc:DocumentType", "", NS), ref.findtext("cbc:DocumentTypeCode", "", NS)))).upper()
        if "XSLT" not in tur and not (nesne.get("filename") or "").lower().endswith((".xslt", ".xsl")):  # type: ignore[union-attr]
            continue
        try:
            sablon = base64.b64decode(re.sub(r"\s", "", metin), validate=True)
        except (binascii.Error, ValueError):
            continue
        if len(sablon) > EN_BUYUK_SABLON or XSL not in sablon:
            continue
        return _bosalt(ham, metin), sablon
    return ham, None


def _bosalt(ham: bytes, metin: str) -> bytes:
    """Şablonun base64 metnini XML'den çıkarır (bulunamazsa XML olduğu gibi kalır: yer kazancı yok, zarar da yok). XML okuyucusu satır
    sonlarını \\n'e çevirir; dosyada \\r\\n varsa o biçimiyle de aranır."""
    for aday in (metin, metin.replace("\n", "\r\n")):
        parca = aday.encode("ascii", "ignore")
        if parca and parca in ham:
            return ham.replace(parca, b"", 1)
    return ham
