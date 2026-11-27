"""
GİB görünümü (T-51; K-84): yüklemede faturanın aslı saklanır, gömülü görünüm şablonu ayrılır ve büro başına bir kez durur; GET
…/gib-gorunumu faturanın kendi şablonuyla çizilmiş sayfayı kendi içerik güvenlik kuralıyla verir. Şablonu gönderen yazar (güvenilmez):
betik, olay öznitelikleri, dış adresler, çerçeveler atılır; dosya okuma ve ağ erişimi kapalı (şablon uygulanamaz → 422). Aslı eksik eski
belge aynı dosya yeniden yüklenince tamamlanır. Bayrak kapalıyken uç 404, aslı saklanmaz, gövdelerde alan yok.
Kırılırsa: müşavir faturanın aslını göremez; ya da kötü bir şablon Constat'ın sayfasında betik çalıştırır, dışarıya istek atar, sunucudaki
bir dosyayı ekrana taşır; ya da aynı şablon her faturada yeniden saklanıp veritabanını şişirir.
"""

from __future__ import annotations

import base64
import gzip
import logging
from pathlib import Path

import psycopg
import pytest

from efatura_fikstur import BASKA_VKN, MUKELLEF_VKN, ORNEK_SABLON, fatura_govdesi, fatura_xml, zarf_xml
from uygulama.efatura import asil, gorunum
from yardimci import BASLIK, calisan_uygulama

HAM = {**BASLIK, "Content-Type": "application/octet-stream"}
BAYRAKLAR = {"efatura_okuma": True, "isleme_merkezi": True}
KOTU_SABLON = b"""<xsl:stylesheet version="1.0" xmlns:xsl="http://www.w3.org/1999/XSL/Transform"><xsl:template match="/"><html><body onload="alert(1)">
<script>alert(2)</script><img src="http://disari.example/iz.png"/><img src="data:image/png;base64,iVBORw0KGgo="/><a href="javascript:alert(3)">tikla</a>
<div style="background:url(http://disari.example/b.png);color:red">fatura metni</div><iframe src="http://disari.example/"></iframe>
<form action="http://disari.example/"><input name="x"/></form><link rel="stylesheet" href="http://disari.example/s.css"/><xsl:comment>yorum</xsl:comment></body></html>
</xsl:template></xsl:stylesheet>"""
# Yorum xsl:comment ile: şablonun kendi <!-- --> yorumu çıktıya hiç geçmez, temizliği ölçmezdi (bozmada yakalandı).


def _gizli_dosya(klasor: Path) -> Path:
    """Sunucudaki bir dosya. XML olmalı: düz metni document() zaten okuyamaz, test dosya erişiminin kapalı olduğunu ölçmezdi (bozmada
    yakalandı — erişim denetimi kaldırılınca da yeşildi)."""
    gizli = klasor / "gizli.xml"
    gizli.write_text("<gizli>COK-GIZLI-ICERIK</gizli>", encoding="utf-8")
    return gizli


def _yukle(istemci, m: str, bayt: bytes, ad: str = "fatura.xml"):  # type: ignore[no-untyped-def]
    return istemci.post(f"/api/mukellefler/{m}/belgeler", content=bayt, headers={**HAM, "X-Dosya-Adi": ad})


def _mukellef(istemci) -> str:  # type: ignore[no-untyped-def]
    return istemci.post("/api/mukellefler", json={"unvan": "Örnek Gıda Ltd.", "vkn": MUKELLEF_VKN}, headers=BASLIK).json()["id"]


def _belgeler(istemci, m: str) -> dict[str, str]:  # type: ignore[no-untyped-def]
    return {b["numara"]: b["id"] for b in istemci.get(f"/api/mukellefler/{m}/belgeler").json()["belgeler"]}


def test_sablon_ayrilir_xml_kuculur_zarfta_her_fatura_ayri():
    x = fatura_xml(numara="ABC2026000000001", sablon=ORNEK_SABLON)
    (a,) = asil.faturalarin_asli(x).values()
    assert a.sablon == ORNEK_SABLON and len(a.sablon_ozeti or "") == 64
    assert len(a.xml) < len(x) and b"ABC2026000000001" in a.xml, "yalnız şablonun base64 metni boşaltılır"
    crlf = x.replace(b"\n", b"\r\n")
    a2 = asil.faturalarin_asli(crlf)[a.ettn]
    assert a2.sablon == ORNEK_SABLON and len(a2.xml) < len(crlf) - len(ORNEK_SABLON), "satır sonları \\r\\n olan dosyada da boşaltılır"
    zarf = zarf_xml(fatura_govdesi(numara="Z1", sablon=ORNEK_SABLON), fatura_govdesi(numara="Z2"))
    sonuc = sorted(asil.faturalarin_asli(zarf).values(), key=lambda s: b"Z2" in s.xml)
    assert [s.sablon is not None for s in sonuc] == [True, False] and b"Z1" in sonuc[0].xml and b"Z2" not in sonuc[0].xml
    assert asil.faturalarin_asli(b"<!DOCTYPE x><x/>") == {} and asil.faturalarin_asli(b"bozuk") == {}
    xslt_degil = fatura_xml(numara="P1", sablon=b"%PDF-1.4 bu bir pdf")  # XSLT ad alanı yok: şablon sayılmaz
    assert next(iter(asil.faturalarin_asli(xslt_degil).values())).sablon is None


def test_kotu_sablonun_ciktisi_temizlenir():
    sayfa = gorunum.gib_gorunumu(b"<a/>", KOTU_SABLON)
    for yasak in ("<script", "onload", "alert(", "disari.example", "<iframe", "<form", "<input", "<link", "javascript:", "yorum"):
        assert yasak not in sayfa, yasak
    assert "data:image/png;base64" in sayfa and "fatura metni" in sayfa and "color:red" in sayfa


def test_sablon_dosya_okuyamaz_aga_cikamaz(tmp_path: Path):
    gizli = _gizli_dosya(tmp_path)
    for sablon in (f'<xsl:stylesheet version="1.0" xmlns:xsl="http://www.w3.org/1999/XSL/Transform"><xsl:template match="/"><x>'
                   f'<xsl:copy-of select="document(\'{gizli.as_uri()}\')"/></x></xsl:template></xsl:stylesheet>'.encode(),
                   b'<xsl:stylesheet version="1.0" xmlns:xsl="http://www.w3.org/1999/XSL/Transform"><xsl:include href="http://disari.example/a.xsl"/>'
                   b"</xsl:stylesheet>",
                   b'<!DOCTYPE x [<!ENTITY e "y">]><xsl:stylesheet version="1.0" xmlns:xsl="http://www.w3.org/1999/XSL/Transform">'
                   b'<xsl:template match="/"><p>sayfa</p></xsl:template></xsl:stylesheet>'):  # kabul edilse sayfa üretirdi
        with pytest.raises(gorunum.GorunumHatasi):
            gorunum.gib_gorunumu(b"<a/>", sablon)


def test_bayrak_kapaliyken_uc_yok_asil_saklanmaz(bos_veritabani: str):
    with calisan_uygulama(bos_veritabani, efatura_okuma=True) as istemci:
        m = _mukellef(istemci)
        cevap = _yukle(istemci, m, fatura_xml(numara="ABC2026000000010", sablon=ORNEK_SABLON)).json()
        assert "asil" not in cevap
        b = _belgeler(istemci, m)["ABC2026000000010"]
        assert "gib_gorunumu" not in istemci.get(f"/api/mukellefler/{m}/belgeler/{b}").json()
        kapali = istemci.get(f"/api/mukellefler/{m}/belgeler/{b}/gib-gorunumu")
        assert (kapali.status_code, kapali.json()["kod"]) == (404, "bulunamadi"), "uç yok (görünüm yok değil)"
    with psycopg.connect(bos_veritabani) as bag:
        assert bag.execute("SELECT count(*) FROM belgeler WHERE asil IS NOT NULL").fetchone()[0] == 0
        assert bag.execute("SELECT count(*) FROM belge_sablonlari").fetchone()[0] == 0


def test_asil_saklanir_sablon_bir_kez_gorunum_cizilir(bos_veritabani: str):
    with calisan_uygulama(bos_veritabani, **BAYRAKLAR) as istemci:
        m = _mukellef(istemci)
        for numara, sablon in (("ABC2026000000011", ORNEK_SABLON), ("ABC2026000000012", ORNEK_SABLON), ("ABC2026000000013", None)):
            assert _yukle(istemci, m, fatura_xml(numara=numara, sablon=sablon), f"{numara}.xml").json()["asil"] == 1
        b = _belgeler(istemci, m)
        assert istemci.get(f"/api/mukellefler/{m}/belgeler/{b['ABC2026000000011']}").json()["gib_gorunumu"] is True
        assert istemci.get(f"/api/mukellefler/{m}/belgeler/{b['ABC2026000000013']}").json()["gib_gorunumu"] is False
        sayfa = istemci.get(f"/api/mukellefler/{m}/belgeler/{b['ABC2026000000011']}/gib-gorunumu")
        assert sayfa.status_code == 200 and sayfa.headers["content-type"].startswith("text/html")
        assert "ABC2026000000011" in sayfa.text and "Yıldız Yem" in sayfa.text
        kural = sayfa.headers["content-security-policy"]
        assert "default-src 'none'" in kural and "frame-ancestors 'self'" in kural and "script-src" not in kural, "betik hiç yok"
        assert sayfa.headers["x-content-type-options"] == "nosniff" and sayfa.headers["cache-control"] == "no-store"
        yok = istemci.get(f"/api/mukellefler/{m}/belgeler/{b['ABC2026000000013']}/gib-gorunumu")
        assert (yok.status_code, yok.json()["kod"]) == (404, "gib_gorunumu_yok")
    with psycopg.connect(bos_veritabani) as bag:
        assert bag.execute("SELECT count(*) FROM belge_sablonlari").fetchone()[0] == 1, "aynı şablon büro başına bir kez"
        assert bag.execute("SELECT count(*) FROM belgeler WHERE asil IS NOT NULL").fetchone()[0] == 3
        (ham,) = bag.execute("SELECT asil FROM belgeler WHERE numara = 'ABC2026000000011'").fetchone()
        sablonun_izi = base64.b64encode(ORNEK_SABLON)[:60]  # faturada şablon base64 olarak gömülü
        assert b"ABC2026000000011" in gzip.decompress(ham) and sablonun_izi not in gzip.decompress(ham)


def test_eski_belgenin_asli_ayni_dosyayla_tamamlanir(bos_veritabani: str):
    x = fatura_xml(numara="ABC2026000000020", sablon=ORNEK_SABLON)
    with calisan_uygulama(bos_veritabani, efatura_okuma=True) as istemci:
        m = _mukellef(istemci)
        assert _yukle(istemci, m, x).json()["eklenen"] == 1
    with calisan_uygulama(bos_veritabani, **BAYRAKLAR) as istemci:
        cevap = _yukle(istemci, m, x).json()
        assert (cevap["mukerrer"], cevap["asil"]) == (1, 1), "mükerrer yükleme eksik aslı tamamlar"
        assert _yukle(istemci, m, x).json()["asil"] == 0, "aslı olan belgeye yeniden yazılmaz"
        b = _belgeler(istemci, m)["ABC2026000000020"]
        assert istemci.get(f"/api/mukellefler/{m}/belgeler/{b}/gib-gorunumu").status_code == 200


def test_kotu_sablonlu_fatura_temiz_ya_da_422(bos_veritabani: str, tmp_path: Path, caplog: pytest.LogCaptureFixture):
    gizli = _gizli_dosya(tmp_path)
    okuyan = (f'<xsl:stylesheet version="1.0" xmlns:xsl="http://www.w3.org/1999/XSL/Transform"><xsl:template match="/"><x>'
              f'<xsl:copy-of select="document(\'{gizli.as_uri()}\')"/></x></xsl:template></xsl:stylesheet>').encode()
    with calisan_uygulama(bos_veritabani, **BAYRAKLAR) as istemci:
        m = _mukellef(istemci)
        _yukle(istemci, m, fatura_xml(numara="KOT2026000000001", sablon=KOTU_SABLON), "kotu.xml")
        _yukle(istemci, m, fatura_xml(numara="KOT2026000000002", sablon=okuyan), "okuyan.xml")
        _yukle(istemci, m, fatura_xml(numara="KOT2026000000003", alici=(BASKA_VKN, "Başka Ltd."), sablon=ORNEK_SABLON), "ilgisiz.xml")
        b = _belgeler(istemci, m)
        assert set(b) == {"KOT2026000000001", "KOT2026000000002"}, "bu mükellefin olmayan fatura (ve aslı) eklenmez"
        temiz = istemci.get(f"/api/mukellefler/{m}/belgeler/{b['KOT2026000000001']}/gib-gorunumu").text
        assert "<script" not in temiz and "onload" not in temiz and "disari.example" not in temiz and "fatura metni" in temiz
        with caplog.at_level(logging.WARNING, logger="constat.efatura"):
            cevap = istemci.get(f"/api/mukellefler/{m}/belgeler/{b['KOT2026000000002']}/gib-gorunumu")
        assert (cevap.status_code, cevap.json()["kod"]) == (422, "gib_gorunumu_uretilemedi")
        assert "COK-GIZLI-ICERIK" not in cevap.text and "GİB görünümü üretilemedi" in caplog.text
