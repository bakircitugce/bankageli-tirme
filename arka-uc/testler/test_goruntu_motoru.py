"""
Görüntüden okuma — GERÇEK motorla (T-18): kurulum paketinin taşıdığı Tesseract'ın sürümü ve modelleri; görüntü PDF'in ve telefon
fotoğrafının satırları (Türkçe harfler dahil); ters taranmış ve yan çekilmiş sayfanın yönü; rakam hücresinin beyaz listeyle yeniden
okunuşu. Motor kutudadır: bu dosya geliştirme bilgisayarında gerekçesiyle atlanır, kutuda zorunlu koşar (conftest.py, AGENTS.md §4).
Değerler uydurmadır.

Kırılırsa: paket motorsuz ya da Türkçe modelsiz yapılır (görüntü belgeler okunamaz); Türkçe harfler bozuk okunur; ters taranmış belge
anlamsız okunur; yan çekilmiş fotoğraf okunmaz; rakam hücresi yeniden okunamaz.
"""

from __future__ import annotations

import re

import pytest

from goruntu_fikstur import goruntu_pdf_yaz, jpeg_yaz, kayipsiz_pdf_yaz, sayfa_ciz
from uygulama.goruntu import hucre, motor, satirlar

pytestmark = pytest.mark.goruntu_motoru

SATIRLAR = ["Z RAPORU", "FİŞ NO: 0042", "TARİH: 18/11/2026 SAAT: 21:45", "ŞEKER ÇAY GÖZLÜK IĞDIR", "KDV %20 *1.234,56", "TOPLAM *7.407,36",
            "NAKİT *2.407,36", "KREDİ KARTI *5.000,00"]


def _metinler(okuma: list[satirlar.SayfaOkumasi]) -> list[str]:
    return [s.metin for o in okuma for s in o.satirlar]


def _ayni(okunan: list[str], beklenen: list[str] = SATIRLAR) -> bool:
    """Satır satır birebir; yalnız '%' işareti her karakterle eşleşir. 🔴 Motor '%' işaretini güvenilir okumuyor (kutuda ölçüldü,
    18.11.2026: "KDV %20" → "KDV “20", "KDV X20"); Z raporu okuyucusu KDV oranını işaretten bağımsız aramalı."""
    return len(okunan) == len(beklenen) and all(re.fullmatch(re.escape(b).replace("%", "."), o) for o, b in zip(okunan, beklenen))


def test_paketin_motoru_ve_modelleri():
    assert motor.eksik_modeller() == [] and {"tur", "eng", "osd"} <= set(motor.diller())


def test_goruntu_pdf_satirlari_turkce_harflerle_okunur():
    okuma = satirlar.oku(goruntu_pdf_yaz([SATIRLAR]))
    assert _ayni(_metinler(okuma)), _metinler(okuma)
    assert (len(okuma), okuma[0].aci, okuma[0].uyarilar) == (1, 0, ()) and okuma[0].guven is not None and okuma[0].guven > 80


def test_ters_taranmis_sayfa_dondurulup_okunur():
    okuma = satirlar.oku(goruntu_pdf_yaz([SATIRLAR], aci=180))
    assert (okuma[0].aci, okuma[0].uyarilar) == (180, ()) and _ayni(_metinler(okuma)), _metinler(okuma)


def test_yan_cekilmis_fotograf_exif_ile_ya_da_yon_tespitiyle_dik_okunur():
    fis = sayfa_ciz(SATIRLAR, genislik=1240, yukseklik=900)
    yan = fis.rotate(90, expand=True)  # yazı aşağıdan yukarı: dik okumak için 90° saat yönünde dönmeli
    exifli = satirlar.oku(jpeg_yaz(yan, exif_yonu=6))
    assert exifli[0].aci == 0 and _ayni(_metinler(exifli)), "telefonun EXIF yönü uygulanır; yön tespitine gerek kalmaz"
    exifsiz = satirlar.oku(jpeg_yaz(yan))  # mesajlaşma uygulaması EXIF'i silmiş
    assert exifsiz[0].aci == 90 and _ayni(_metinler(exifsiz)), (exifsiz[0].aci, _metinler(exifsiz))


def test_rakam_hucresi_beyaz_listeyle_yeniden_okunur():
    okuma = satirlar.oku(kayipsiz_pdf_yaz([sayfa_ciz(["ODEME TUTARI            -1.234,56", "KALAN BAKIYE            98.765,43"])]))
    sayfa_okumasi = okuma[0]
    for satir, beklenen in zip(sayfa_okumasi.satirlar, ("-1.234,56", "98.765,43"), strict=True):
        son = satir.sozcukler[-1]
        metin, parcalar = hucre.sutun_metni(satir, son.sag)
        assert hucre.rakamlastir(metin) == beklenen
        assert hucre.hucre_yeniden_oku(sayfa_okumasi.resim, parcalar) == beklenen
