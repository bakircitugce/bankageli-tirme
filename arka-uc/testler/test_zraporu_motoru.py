"""
Z raporu — GERÇEK motorla (kutuda; motor ya da model yoksa bu bilgisayarda atlanır, conftest.py): uydurma bir Z raporu fiş
genişliğinde çizilir ve telefon fotoğrafı gibi JPEG yazılır; okuyucu ve çözücü bütün alanları bulur. "%" motorda okunmadığı için
KDV dağılımı oranları tutarların matematiğinden gelir. Yan çekilmiş fotoğraf (EXIF'siz) da aynı sonucu verir.

Kırılırsa: gerçek motorun okuduğu Z raporunda alanlar yanlış eşlenir ya da bulunamaz (sahte sözcüklerle geçen testler yetmez).
"""

from __future__ import annotations

import io
from datetime import date
from decimal import Decimal as D

import pytest
from PIL import Image

from efatura_fikstur import MUKELLEF_VKN
from goruntu_fikstur import jpeg_yaz, kayipsiz_pdf_yaz
from uygulama.goruntu import satirlar
from uygulama.zraporu import cozucu, okuyucu, sayfalar
from uygulama.zraporu.model import KdvSatiri
from zraporu_fikstur import Z_SATIRLARI, z_resmi

pytestmark = pytest.mark.goruntu_motoru


@pytest.mark.parametrize("aci", [0, 90])
def test_cizilen_z_raporu_gercek_motorla_okunur(aci: int):
    okuma = satirlar.oku(jpeg_yaz(z_resmi().rotate(aci, expand=True)))[0]
    z, tutanlar = cozucu.coz(okuyucu.adaylar(okuma))
    assert (z.tarih, z.saat, z.z_no, z.fis_no, z.cihaz_no, z.vkn, z.mali_fis_sayisi) == (
        date(2026, 11, 18), "21:45", "42", "7", "AB1234567890", MUKELLEF_VKN, 35)
    assert (z.toplam, z.topkdv, z.kumulatif_toplam, z.kumulatif_kdv) == (D("1301.00"), D("201.00"), D("123456.78"), D("12345.67"))
    assert z.odemeler == {"nakit": D("301.00"), "kredi_karti": D("1000.00")}
    assert z.kdv_dagilimi == [KdvSatiri(1, D("101.00"), D("1.00")), KdvSatiri(20, D("1200.00"), D("200.00"))]
    assert tutanlar == ["odemeler", "dagilim"] and okuma.aci == (90 if aci else 0)


def test_cok_sayfali_pdf_her_sayfa_ayri_z_raporu():
    """T-21 c (K-40 a): üç sayfalık taranmış PDF'in HER sayfası gerçek motorla ayrı okunur — kendi Z no'su, kendi toplamları — ve kendi
    sayfa görüntüsüyle döner; ikinci sayfa yan taranmışsa dik okunur ve dik saklanır. Kırılırsa: çok sayfalı taramadan tek Z raporu çıkar."""

    def z(no: int) -> Image.Image:
        return z_resmi([(s, g) for s, g in Z_SATIRLARI if not s.startswith("Z NO")] + [(f"Z NO: {no:04d}", "")])

    okunan = sayfalar.oku(kayipsiz_pdf_yaz([z(41), z(42).rotate(90, expand=True), z(43)]))
    assert [(s.no, s.rapor.z_no, s.rapor.toplam, s.rapor.topkdv, s.okuma["hata"], s.okuma["sayfa"], s.okuma["sayfa_sayisi"], s.gorsel_turu) for s in okunan] == [
        (1, "41", D("1301.00"), D("201.00"), None, 1, 3, "image/jpeg"), (2, "42", D("1301.00"), D("201.00"), None, 2, 3, "image/jpeg"),
        (3, "43", D("1301.00"), D("201.00"), None, 3, 3, "image/jpeg")]
    assert [s.okuma["aci"] for s in okunan] == [0, 90, 0]
    boyutlar = [Image.open(io.BytesIO(s.gorsel)).size for s in okunan]
    assert boyutlar[0] == boyutlar[1] == boyutlar[2] == z(41).size, "yan taranan sayfa dik saklanır; her sayfa kendi boyutunda"
