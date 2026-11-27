"""
Z raporu okuyucusu, çözücüsü ve kontrolleri (iş listesi 6) — motor GEREKTİRMEZ: sözcükler konumlarıyla elde kurulur (zraporu_fikstur).
Gerçek fotoğraflarda görülen OCR bozulmaları uydurma değerlerle taklit edilir: yıldızın « okunması, ayraçtan sonra boşluk, binlik
ayracın virgül okunması, tutarın iki sözcüğe bölünmesi, etiket ile tutarın ayrı satıra düşmesi, yanlış okunan rakam.

Kırılırsa: TOPLAM ya da ödemeler yanlış alana yazılır; bozuk okunan tutar kontrolü tutmayan değerle kabul edilir; "%" okunmadığında
KDV dağılımı bulunamaz ya da yanlış orana yazılır; tutmayan Z raporu "tutarlı" sayılıp kayda gider; başka mükellefin Z'si kabul edilir;
kümülatif zincirdeki kopukluk (eksik gün) fark edilmez.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal as D

import pytest

from efatura_fikstur import BASKA_VKN, MUKELLEF_VKN
from uygulama.zraporu import cozucu, dogrulama, okuyucu
from uygulama.zraporu.model import KdvSatiri, ZAlanHatasi, ZRaporu
from uygulama.zraporu.tutar import tutar_oku
from zraporu_fikstur import Z_SATIRLARI, sahte_sayfa

BUGUN = date(2026, 11, 19)


def _oku(**ayar: object) -> tuple[ZRaporu, list[str]]:
    return cozucu.coz(okuyucu.adaylar(sahte_sayfa(**ayar), yeniden_oku=False))  # type: ignore[arg-type]


@pytest.mark.parametrize(("yazim", "tutar"), [("*1.234,56", "1234.56"), ("«9. 999, 99", "9999.99"), ("999,999,99", "999999.99"),
                                               ("“123,45", "123.45"), ("<99,99", "99.99"), ("1.234", None), ("12,3", None), ("", None),
                                               ("SAYISI", None)])
def test_ocr_tutar_yazimi(yazim: str, tutar: str | None):
    assert tutar_oku(yazim) == (D(tutar) if tutar else None)


def test_temiz_z_raporu_butun_alanlariyla_okunur():
    z, tutanlar = _oku()
    assert (z.tarih, z.saat, z.z_no, z.fis_no, z.cihaz_no, z.vkn, z.mali_fis_sayisi) == (
        date(2026, 11, 18), "21:45", "42", "7", "AB1234567890", MUKELLEF_VKN, 35)
    assert (z.toplam, z.topkdv, z.kumulatif_toplam, z.kumulatif_kdv) == (D("1301.00"), D("201.00"), D("123456.78"), D("12345.67"))
    assert z.odemeler == {"nakit": D("301.00"), "kredi_karti": D("1000.00")}
    assert z.kdv_dagilimi == [KdvSatiri(1, D("101.00"), D("1.00")), KdvSatiri(20, D("1200.00"), D("200.00"))], "oran matematikten (yüzde okunmadan)"
    assert tutanlar == ["odemeler", "dagilim"]


def test_etiket_ve_tutar_ayri_satira_dusse_de_bolunmus_tutar_ve_bozuk_yildizla_okunur():
    # gerçek fotoğraftaki gibi: tutarlar yarım satır aşağıda, "1.200,00" iki sözcük, yıldız « okunmuş
    z, tutanlar = _oku(kaydir=14, bol=True, yildiz="«")
    assert (z.toplam, z.topkdv, z.odemeler["kredi_karti"]) == (D("1301.00"), D("201.00"), D("1000.00")) and tutanlar == ["odemeler", "dagilim"]


def test_yanlis_okunan_rakam_kontrolleri_tutan_adaya_birakir():
    # TOPLAM'ın yıldızı rakam okunmuş ("41.301,00"); ikinci aday (aynı öbeğin başka yazımı) yoksa kontrol tutmaz, alan ilk adayla kalır
    z, tutanlar = _oku(degistir={"*1.301,00": "41.301,00"})
    assert z.toplam == D("41301.00") and tutanlar == [], "kontrolü tutmayan değer kabul edilmiş gibi işaretlenmez"
    kontroller = dogrulama.kontroller(z, MUKELLEF_VKN, None, BUGUN)
    assert next(k for k in kontroller if k["kod"] == "odeme_toplami")["sonuc"] == "hata" and z.kdv_dagilimi == []
    assert dogrulama.durum(z, kontroller) == "eksik", "dağılım çözülemedi: insana düşer"


def test_iki_aday_varsa_toplamlari_tutturan_secilir():
    adaylar = okuyucu.adaylar(sahte_sayfa(degistir={"*1.301,00": "41.301,00"}), yeniden_oku=False)
    adaylar.tutarlar["toplam"].append(D("1301.00"))  # rakam beyaz listesiyle yeniden okuma böyle ikinci aday ekler
    z, tutanlar = cozucu.coz(adaylar)
    assert z.toplam == D("1301.00") and tutanlar == ["odemeler", "dagilim"]


def test_dagilim_toplamlari_tutmazsa_bos_kalir():
    z, tutanlar = _oku(degistir={"*200,00": "*209,00"})  # %20'nin KDV'si yanlış: brütler TOPLAM'ı tutar ama KDV'ler TOPKDV'yi tutmaz
    assert z.kdv_dagilimi == [] and "dagilim" not in tutanlar
    assert dogrulama.durum(z, dogrulama.kontroller(z, MUKELLEF_VKN, None, BUGUN)) == "eksik"


def test_kontroller_tutarli_rapor():
    z, _ = _oku()
    kontroller = dogrulama.kontroller(z, MUKELLEF_VKN, None, BUGUN)
    assert {k["kod"]: k["sonuc"] for k in kontroller} == {"zorunlu": "gecti", "kdv_orani": "gecti", "dagilim_toplami": "gecti",
                                                         "kdv_toplami": "gecti", "odeme_toplami": "gecti", "vkn": "gecti", "tarih": "gecti",
                                                         "kumulatif": "gecti"}
    assert dogrulama.durum(z, kontroller) == "tutarli"


def _sonuc(z: ZRaporu, kod: str, vkn: str = MUKELLEF_VKN, onceki: ZRaporu | None = None) -> dict[str, object]:
    return next(k for k in dogrulama.kontroller(z, vkn, onceki, BUGUN) if k["kod"] == kod)


def test_kontroller_hatalari_yakalar():
    z, _ = _oku()
    assert _sonuc(ZRaporu(**{**z.__dict__, "odemeler": {"nakit": D("300.00"), "kredi_karti": D("1000.00")}}), "odeme_toplami")["sonuc"] == "hata"
    assert _sonuc(ZRaporu(**{**z.__dict__, "kdv_dagilimi": [KdvSatiri(20, D("1301.00"), D("201.00"))]}), "kdv_orani")["sonuc"] == "hata"
    assert _sonuc(z, "vkn", vkn=BASKA_VKN)["ayrinti"] == {"neden": "baska_mukellef", "vkn": MUKELLEF_VKN}, "başka mükellefin Z'si"
    assert _sonuc(ZRaporu(**{**z.__dict__, "tarih": date(2026, 11, 20)}), "tarih")["sonuc"] == "hata", "gelecek tarih"
    assert _sonuc(ZRaporu(**{**z.__dict__, "cihaz_no": ""}), "kumulatif")["ayrinti"] == {"neden": "cihaz_no_yok"}


def test_kumulatif_zincir():
    z, _ = _oku()
    onceki = ZRaporu(z_no="41", kumulatif_toplam=D("122155.78"), kumulatif_kdv=D("12144.67"))
    assert _sonuc(z, "kumulatif", onceki=onceki)["sonuc"] == "gecti", "122.155,78 + 1.301,00 = 123.456,78"
    kopuk = ZRaporu(z_no="41", kumulatif_toplam=D("122155.77"), kumulatif_kdv=D("12144.67"))
    assert _sonuc(z, "kumulatif", onceki=kopuk)["ayrinti"]["neden"] == "toplam"
    atlanan = ZRaporu(z_no="39", kumulatif_toplam=D("1.00"))
    assert _sonuc(z, "kumulatif", onceki=atlanan)["ayrinti"] == {"neden": "z_atlandi", "onceki_z": "39", "atlanan": 2}


def test_alanlar_ekrandan_gelirken_biçim_denetlenir():
    z, _ = _oku()
    assert ZRaporu.sozlukten(z.sozluk()) == z, "sözlük → model → sözlük kaybsız"
    for alan, deger in (("toplam", "1.301,00"), ("toplam", "-5.00"), ("tarih", "18.11.2026"), ("z_no", "4A2")):
        with pytest.raises(ZAlanHatasi) as hata:
            ZRaporu.sozlukten({**z.sozluk(), alan: deger})
        assert hata.value.alan == alan
    with pytest.raises(ZAlanHatasi):
        ZRaporu.sozlukten({**z.sozluk(), "kdv_dagilimi": [{"oran": 15, "brut": "10.00", "kdv": "1.30"}]})
    assert Z_SATIRLARI  # fikstür tek kaynak
