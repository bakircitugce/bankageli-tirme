"""
Banka hareketinin carisi (iş listesi 10, T-9 b): okuyucu ikinci açıklama sütununu (İŞLEM'den sonra AÇIKLAMA) detay olarak alır; açıklama ve
mükerrer parmak izi değişmez; aynı döküm yeniden yüklenince eksik detay tamamlanır ve denetim kaydına yazılır. Cari kuralı: adın anlamlı
kelimelerinin hepsi açıklama + detayda (genel ekler, kısa kelime ve rakam sayılmaz; Türkçe harf / büyük harf farkı yok; kısaltmaya pay);
tek aday; eşitlikte yöne uyan kök, yine eşitse seçmez. Motor: sınıf ve fatura önce gelir; cari yalnız faturasız harekette ve belgesiz;
cariler verilmezse hiç çalışmaz; güven iki kelimede yüksek, tek kelimede orta. Uç: bayrak kapalıyken cari yok; açıkken mizandaki cari
önerilir, listede cari alanları, onaylanır.
Kırılırsa: carinin adını taşıyan sütun okunmaz, eski döküm yeniden yüklenince hareketler çiftlenir, yanlış cariye tahsilat önerilir ya da
onaylanan cari önerisi bir faturayı ödenmiş gösterir.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal

import psycopg
import pytest

from efatura_fikstur import MUKELLEF_VKN
from ekstre_fikstur import ZIRAAT_IBAN, bosluklu, xlsx_bayt, ziraat_gibi_xlsx
from mizan_fikstur import mizan_calisma_kitabi
from uygulama.ekstre import okuyucu as ekstre_okuyucu
from uygulama.eslestirme.cari import Cari, cari_bul
from uygulama.eslestirme.motor import Belge, Hareket, eslestir
from yardimci import BASLIK, calisan_uygulama

CARILER = [Cari("120.01.0001", "ALFA GIDA"), Cari("120.01.0007", "ARAS KASAP"), Cari("320.01.002", "ATLAS NAKLİYAT"),
           Cari("320.03.001", "ŞEN ÇİFTLİK"), Cari("120.05.0001", "KAYA YAPI"), Cari("320.05.0001", "KAYA YAPI"),
           Cari("120.01.0011", "DENİZ"), Cari("120.01.0012", "DENİZ"), Cari("120.01.0020", "AB 2026 GIDA ÜRÜNLERİ"),
           Cari("120.01.0030", "LTD ŞTİ"), Cari("120.01.0040", "BORA"), Cari("120.01.0001", "ALFA GIDA SANAYİ VE TİCARET LTD"),
           Cari("120.01.0034", "KARACA DIŞ TİCARET ŞİRKETİ")]
HAM = {**BASLIK, "Content-Type": "application/octet-stream"}


def _vakif_gibi() -> bytes:
    """Gerçek VakıfBank dökümünün düzeni (sahte değerler): önce İŞLEM (işlem türü), en sağda AÇIKLAMA (karşı tarafın adı)."""
    return xlsx_bayt([["HESAP HAREKETLERİ"], ["IBAN", bosluklu(ZIRAAT_IBAN)], [],
                      ["HESAP NO", "İŞLEM TARİHİ", "İŞLEM", "TUTAR", "BAKİYE", "VKN", "AÇIKLAMA"],
                      ["9", "07.10.2026", "GELEN EFT", "+1.200,00", "11.200,00", MUKELLEF_VKN, "ALFA GIDA SAN VE TIC LTD STI FT 12"],
                      ["9", "08.10.2026", "GİDEN HAVALE", "-300,00", "10.900,00", MUKELLEF_VKN, "ATLAS NAKL ODEME"]])


def test_okuyucu_ikinci_aciklama_sutunu_detay():
    [e] = ekstre_okuyucu.oku(_vakif_gibi())
    assert e.okuyucu == "hareket_tablosu/2"
    assert [(h.aciklama, h.detay) for h in e.hareketler] == [("GELEN EFT", "ALFA GIDA SAN VE TIC LTD STI FT 12"), ("GİDEN HAVALE", "ATLAS NAKL ODEME")], \
        "açıklama ilk sütun kalır (parmak izi değişmez), ikinci sütun detay"
    assert all(h.detay == "" for h in ekstre_okuyucu.oku(ziraat_gibi_xlsx())[0].hareketler), "tek açıklama sütununda detay yok"


@pytest.mark.parametrize(("aciklama", "tutar", "beklenen"), [
    ("GELEN EFT ALFA GIDA SAN VE TIC LTD STI", "100", ("120.01.0001", ("alfa", "gida"))),  # aynı hesabın iki adı: eşitlik sayılmaz, tek aday
    ("EFT ALFA", "100", None),  # adın bir kelimesi eksik
    ("HAVALE SEN CIFTLIK", "-50", ("320.03.001", ("sen", "ciftlik"))),  # Türkçe harf ve büyük harf farkı yok
    ("ATLAS NAKL ODEME", "-50", ("320.01.002", ("atlas", "nakliyat"))),  # bankanın kısaltması
    ("KAYA YAPI ODEME", "-50", ("320.05.0001", ("kaya", "yapi"))),  # aynı ad iki kökte: yöne uyan (çıkış → 320)
    ("KAYA YAPI TAHSILAT", "50", ("120.05.0001", ("kaya", "yapi"))),
    ("DENIZ EFT", "50", None),  # iki ayrı hesap aynı adla: seçmez
    ("GIDA URUNLERI AB 2026", "50", ("120.01.0020", ("gida", "urunleri"))),  # kısa kelime ve rakam sayılmaz
    ("LTD STI", "50", None),  # yalnız genel eklerden oluşan ad hiç eşleşmez
    ("HAVALE KARACA DIS TIC", "50", ("120.01.0034", ("karaca",))),  # Türkçesiz yazılmış ekler de (dis, sirketi) sayılmaz
])
def test_cari_kurali(aciklama: str, tutar: str, beklenen: tuple[str, tuple[str, ...]] | None):
    b = cari_bul(aciklama, Decimal(tutar), CARILER)
    assert (None if b is None else (b.cari.kod, b.kelimeler)) == beklenen


def test_motor_cari_yolu():
    hareketler = [Hareket("1", date(2026, 10, 7), Decimal("1200"), "GELEN EFT", "ALFA GIDA LTD"),  # ad yalnız detayda
                  Hareket("2", date(2026, 10, 7), Decimal("500"), "POS TAHSILAT ALFA GIDA"),  # sınıf önce
                  Hareket("3", date(2026, 10, 8), Decimal("-480"), "HAVALE ATLAS NAKLIYAT"),  # faturası var: fatura önce
                  Hareket("4", date(2026, 10, 9), Decimal("75"), "EFT BORA")]  # tek kelimelik ad
    fatura = Belge("b1", "ATL2026000000077", date(2026, 10, 6), "gelen", Decimal("480.00"), "ATLAS NAKLİYAT", "")
    sonuc = {e.hareket_id: e for e in eslestir(hareketler, [fatura], CARILER)}
    assert (sonuc["1"].tur, sonuc["1"].cari_kodu, sonuc["1"].cari_adi, sonuc["1"].belge_ids, sonuc["1"].seviye) == ("cari", "120.01.0001", "ALFA GIDA", [], "yuksek")
    assert sonuc["1"].nedenler[0].kod == "cari_adi_gecer" and sonuc["1"].nedenler[0].ayrinti["hesap"] == "120.01.0001"
    assert (sonuc["2"].tur, sonuc["3"].tur, sonuc["3"].belge_ids) == ("pos", "fatura", ["b1"])
    assert (sonuc["4"].tur, sonuc["4"].seviye, sonuc["4"].nedenler[0].kod) == ("cari", "orta", "cari_adi_kisa")
    assert [e.tur for e in eslestir(hareketler, [fatura])] == ["yok", "pos", "fatura", "yok"], "cariler verilmezse eskisi gibi"
    # İpucu faturası (aynı tutar ve karşı taraf ama tarihi pencerenin dışında) nedende kalır ama bağlanmaz: onaylanan cari önerisi onu
    # kilitlerse fatura ödenmiş sanılır ve gerçek ödemesinde aday çıkmaz
    erken = Hareket("5", date(2026, 10, 12), Decimal("1200"), "HAVALE ALFA GIDA")
    satis = Belge("b2", "ALF2026000000009", date(2026, 10, 25), "giden", Decimal("1200.00"), "ALFA GIDA", "")
    [e] = eslestir([erken], [satis], CARILER)
    assert (e.tur, e.belge_ids, [n.kod for n in e.nedenler]) == ("cari", [], ["cari_adi_gecer", "tarih_disi"])


@pytest.mark.parametrize("acik", [True, False])
def test_uc_bayrak_cari_onerisi_ve_onay(bos_veritabani: str, acik: bool):
    with calisan_uygulama(bos_veritabani, ekstre_okuma=True, banka_eslestirme=True, mizan_ice_aktarma=True, banka_cari_eslestirme=acik) as istemci:
        assert istemci.get("/api/oturum").json()["ozellikler"]["banka_cari_eslestirme"] is acik
        m = istemci.post("/api/mukellefler", json={"unvan": "Örnek Gıda Ltd.", "vkn": MUKELLEF_VKN}, headers=BASLIK).json()["id"]
        assert istemci.post(f"/api/mukellefler/{m}/mizan", content=mizan_calisma_kitabi(), headers={**HAM, "X-Dosya-Adi": "mizan.xlsx"}).status_code == 200
        hareketler = [("07.10.2026", "F1", "+1.200,00", "11.200,00", "HAVALE ALFA GIDA SAN TIC LTD")]
        assert istemci.post(f"/api/mukellefler/{m}/ekstreler", content=ziraat_gibi_xlsx(hareketler=hareketler),
                            headers={**HAM, "X-Dosya-Adi": "ekim.xlsx"}).json()["hareket_eklenen"] == 1
        ozet = istemci.post(f"/api/mukellefler/{m}/eslestir", headers=BASLIK).json()
        [e] = istemci.get(f"/api/mukellefler/{m}/eslesmeler").json()["eslesmeler"]
        if not acik:
            assert (ozet["cari"], e["tur"], e["cari_kodu"]) == (0, "yok", ""), "bayrak kapalıyken eskisi gibi"
            return
        assert (ozet["cari"], e["tur"], e["cari_kodu"], e["cari_adi"], e["belge_ids"]) == (1, "cari", "120.01.0001", "ALFA GIDA", [])
        assert istemci.post(f"/api/mukellefler/{m}/eslesmeler/{e['id']}/onayla", headers=BASLIK).status_code == 200
        [sonra] = istemci.get(f"/api/mukellefler/{m}/eslesmeler").json()["eslesmeler"]
        assert (sonra["durum"], sonra["cari_kodu"]) == ("onaylandi", "120.01.0001")
        elle = istemci.post(f"/api/mukellefler/{m}/hareketler/{e['hareket_id']}/esle", json={"tur": "cari", "belge_ids": []}, headers=BASLIK)
        assert (elle.status_code, elle.json()["alan"]) == (400, "tur"), "BANKA_ELLE_CARI kapalıyken cari elle bağlanmaz"


def test_ayni_dokum_yeniden_yuklenince_detay_tamamlanir(bos_veritabani: str):
    with calisan_uygulama(bos_veritabani, ekstre_okuma=True) as istemci:
        m = istemci.post("/api/mukellefler", json={"unvan": "Örnek Gıda Ltd.", "vkn": MUKELLEF_VKN}, headers=BASLIK).json()["id"]
        ilk = istemci.post(f"/api/mukellefler/{m}/ekstreler", content=_vakif_gibi(), headers={**HAM, "X-Dosya-Adi": "vakif.xlsx"}).json()
        assert ilk["hareket_eklenen"] == 2
        with psycopg.connect(bos_veritabani) as bag:  # okuyucu sürüm 1 ile yüklenmiş gibi: detay boş
            bag.execute("UPDATE ekstre_hareketleri SET detay = ''")
        tekrar = istemci.post(f"/api/mukellefler/{m}/ekstreler", content=_vakif_gibi(), headers={**HAM, "X-Dosya-Adi": "vakif.xlsx"}).json()
        ucuncu = istemci.post(f"/api/mukellefler/{m}/ekstreler", content=_vakif_gibi(), headers={**HAM, "X-Dosya-Adi": "vakif.xlsx"}).json()
        assert (tekrar["mukerrer"], tekrar["hareket_eklenen"], ucuncu["mukerrer"]) == (1, 0, 1), "hareketler çiftlenmez"
        with psycopg.connect(bos_veritabani) as bag:
            assert [r[0] for r in bag.execute("SELECT detay FROM ekstre_hareketleri ORDER BY islem_tarihi").fetchall()] == [
                "ALFA GIDA SAN VE TIC LTD STI FT 12", "ATLAS NAKL ODEME"]
            assert bag.execute("SELECT count(*) FROM ekstre_hareketleri").fetchone()[0] == 2  # type: ignore[index]
            assert bag.execute("SELECT count(*) FROM denetim_kaydi WHERE islem = 'ekstre_detay_tamamla'").fetchone()[0] == 1, "yalnız yazan yükleme"  # type: ignore[index]
