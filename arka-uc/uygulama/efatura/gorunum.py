"""
GİB görünümü (T-51; K-84) — faturanın kendi görünüm şablonu (XSLT) faturanın aslına uygulanır: müşavir faturayı e-fatura portalındaki
gibi görür. Şablonu faturayı gönderen yazar, güvenilmez sayılır:
- XSLT sunucuda (lxml / libxslt): tarayıcılar XSLT'yi kaldırdı (Chrome 156'da XSLTProcessor yok), Python'un kendi XSLT'si yok.
- Şablon dosya okuyamaz, yazamaz, ağa çıkamaz (XSLTAccessControl.DENY_ALL); DOCTYPE / ENTITY reddedilir, varlık genişletme ve ağdan
  DTD yükleme kapalı.
- Çıktı temizlenir: betik, çerçeve, nesne, form ve form öğeleri, bağlantı etiketleri (link / meta / base), svg / math atılır; on… olay
  öznitelikleri ve dışarı giden her adres (src, href …) silinir, yalnız data:image kalır; biçimde url(), @import ve expression() atılır;
  yorumlar atılır. Sayfa ayrıca kendi içerik güvenlik kuralıyla gider (BASLIKLAR: betik yok, ağ yok, yalnız satır içi biçim ve data: resim,
  yalnız Constat'ın kendi çerçevesinde) ve ekranda betiksiz çerçevede gösterilir. QR kod gibi betikle çizilen parçalar görünmez.
"""

from __future__ import annotations

import re

from lxml import etree, html

from .okuyucu import _YASAK

BASLIKLAR = {
    "Content-Security-Policy": "default-src 'none'; style-src 'unsafe-inline'; img-src data:; font-src data:; frame-ancestors 'self'; "
                               "base-uri 'none'; form-action 'none'",
    "X-Content-Type-Options": "nosniff",
    "Referrer-Policy": "no-referrer",
    "Cache-Control": "no-store",
}
YASAK_ETIKETLER = frozenset({"script", "noscript", "iframe", "frame", "frameset", "object", "embed", "applet", "base", "link", "meta", "form",
                             "input", "button", "select", "textarea", "svg", "math", "template", "portal"})
ADRES_OZNITELIKLERI = frozenset({"src", "href", "action", "formaction", "background", "poster", "srcset", "data", "xlink:href", "lowsrc",
                                 "dynsrc", "longdesc", "cite", "ping", "manifest", "codebase", "classid", "archive"})
_DISARI = re.compile(r"@import[^;]*;?|url\s*\([^)]*\)|expression\s*\(", re.IGNORECASE)


class GorunumHatasi(ValueError):
    """Şablon uygulanamadı (bozuk XML / XSLT, yasak erişim denemesi, boş çıktı)."""


def _ayristirici() -> etree.XMLParser:
    return etree.XMLParser(resolve_entities=False, no_network=True, load_dtd=False, dtd_validation=False, huge_tree=False)


def gib_gorunumu(xml: bytes, sablon: bytes) -> str:
    """Faturanın aslına şablonunu uygular; temizlenmiş HTML sayfası döner."""
    if _YASAK.search(xml[:4096]) or _YASAK.search(sablon[:4096]):
        raise GorunumHatasi("DOCTYPE/ENTITY bildirimi")
    try:
        donustur = etree.XSLT(etree.fromstring(sablon, _ayristirici()), access_control=etree.XSLTAccessControl.DENY_ALL)
        sonuc = str(donustur(etree.fromstring(xml, _ayristirici())))
    except (etree.XMLSyntaxError, etree.XSLTError) as hata:
        raise GorunumHatasi(str(hata)) from None
    if not sonuc.strip():
        raise GorunumHatasi("şablon boş sayfa üretti")
    return temizle(sonuc)


def temizle(metin: str) -> str:
    """Şablonun ürettiği HTML'den çalışabilen ve dışarı giden her şeyi atar (modül açıklaması)."""
    agac = html.document_fromstring(metin)
    for el in list(agac.iter()):
        if not isinstance(el.tag, str):  # yorum, işleme talimatı
            el.drop_tree()
            continue
        if el.tag.lower().rsplit("}", 1)[-1] in YASAK_ETIKETLER:
            el.drop_tree()
            continue
        for ad in list(el.attrib):
            kucuk, deger = ad.lower(), el.attrib[ad]
            if kucuk.startswith("on") or (kucuk in ADRES_OZNITELIKLERI and not deger.strip().lower().startswith("data:image/")):
                del el.attrib[ad]
            elif kucuk == "style":
                el.attrib[ad] = _DISARI.sub("", deger)
        if el.tag.lower() == "style" and el.text:
            el.text = _DISARI.sub("", el.text)
    return "<!DOCTYPE html>\n" + html.tostring(agac, encoding="unicode", method="html")
