"""
Karşı hesabı öğrenme (T-9 c ikinci kısım (3); K-43, K-59; bayrak BANKA_KARSI_HESAP): faturası ve carisi olmayan banka hareketi elle bir
karşı hesaba bağlanır (planın yaprağı; banka ve cari dışında, ad sunucudan); geçmiş defterin banka fişleri (tutarlı, içinde 102 satırı
olan fişin 102 dışı satırları; açıklama temizlenmiş) ve müşavirin kararları bellek olur; benzer açıklamalı harekete o hesap önerilir —
kökü 120 / 320 ise "cari", değilse "hesap"; ortaklar ve kasa ayrıca işaretlenir ve hiçbir zaman yüksek güvenle gelmez; en iyi eşleşmeyi
cari ile cari olmayan hesap paylaşıyorsa öneri yok (ortağa giden harekete cari önerilmez). Banka günü fişi seçilen hesabı yazar. Defter
izleri bayraktan bağımsız yazılır, mükerrer yüklemede tamamlanır. Bayrak kapalıyken "hesap" bağlanmaz, motor belleğe bakmaz.
Kırılırsa: maaş, ortak ya da kasa hareketi her ay yeniden sorulur, ortağa giden ödeme bir cariye ya da yanlış hesaba güvenle önerilir,
ortak / kasa hareketi kendiliğinden yazılabilir hâle gelir ya da banka hareketi kayda dönmez.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal

import psycopg
import pytest

from defter_fikstur import ALIS, TOPLU_ODEME, Fis, defter_xlsx
from efatura_fikstur import MUKELLEF_VKN
from ekstre_fikstur import ziraat_gibi_xlsx
from mizan_fikstur import mizan_calisma_kitabi
from uygulama.defter import okuyucu as defter_okuyucu
from uygulama.defter.banka_ogrenme import banka_izleri
from uygulama.eslestirme.motor import Hareket, eslestir
from uygulama.eslestirme.ogrenme import Ogrenilen, ogrenilen_hesap
from yardimci import BASLIK, calisan_uygulama

HAM = {**BASLIK, "Content-Type": "application/octet-stream"}
BAYRAKLAR = {"ekstre_okuma": True, "banka_eslestirme": True, "mizan_ice_aktarma": True, "banka_karsi_hesap": True}
GUN = date(2026, 10, 7)
SGK = Fis("12/09/2026", [("770.02.001", "SGK İŞVEREN PAYI", "B", "3000.00", "SGK PRIM ODEMESI EYLUL"),
                         ("102.01.001", "ZİRAAT BANKASI", "A", "3000.00", "SGK")], aciklama="SGK")
SGK_EKIM = Fis("12/10/2026", [("770.02.001", "SGK İŞV. PAYI", "B", "3100.00", "SGK PRIM ODEMESI EYLUL"),
                              ("102.01.001", "ZİRAAT BANKASI", "A", "3100.00", "SGK")], aciklama="SGK")
ATM = Fis("15/09/2026", [("100.01.001", "MERKEZ KASA", "B", "500.00", ""), ("102.01.001", "ZİRAAT BANKASI", "A", "500.00", "")], aciklama="ATM PARA CEKME")
BOZUK_BANKA = Fis("16/09/2026", [("770.01.001", "AKARYAKIT", "B", "50.00", "AKARYAKIT ODEME TUTMAYAN"),
                                 ("102.01.001", "ZİRAAT BANKASI", "A", "50.00", "")], toplam_farki="5.00")


def _ogrenilen(kod: str, ad: str, metin: str) -> Ogrenilen:
    return Ogrenilen(kod, ad, metin)


def test_defter_banka_izleri_yalniz_tutarli_banka_fislerinden():
    defter = defter_okuyucu.oku(defter_xlsx([ALIS, SGK, ATM, TOPLU_ODEME, BOZUK_BANKA, SGK_EKIM]))
    izler = banka_izleri(defter)
    assert [(iz.hesap_kodu, iz.hesap_adi, iz.metin) for iz in izler] == [("100.01.001", "MERKEZ KASA", "ATM PARA CEKME"),
                                                                         ("770.02.001", "SGK İŞV. PAYI", "SGK PRIM ODEMESI EYLUL")], \
        "faturanın fişi banka fişi değil; 'ÖDEME' gibi yalnız işlem kelimesi kalan satır ve tutmayan fiş girmez; satır açıklaması yoksa fişinki"
    sgk = izler[1]
    assert (sgk.ilk_tarih, sgk.son_tarih) == (date(2026, 9, 12), date(2026, 10, 12)), "aynı hesap + metin tek iz; ad en son fiştekidir"


def test_ogrenilen_hesap_cari_disi_ve_engel():
    # Bellek metinleri temizlenmiş hâliyle (depo bellek_satiri ile böyle yazar): 'HAVALE' işlem kelimesidir, metne girmez
    bellek = [_ogrenilen("770.02.001", "SGK İŞVEREN PAYI", "GIDEN SGK PRIM ODEMESI"), _ogrenilen("320.03.001", "CAN AMBALAJ", "AHMET YILMAZ"),
              _ogrenilen("331.01.001", "AHMET YILMAZ", "AHMET YILMAZ")]
    assert ogrenilen_hesap("HAVALE AHMET YILMAZ 9", bellek[:2]) is not None, "tek hesap varken öneri gelir (eşitlik sınaması anlamlı olsun)"
    o = ogrenilen_hesap("GIDEN EFT SGK PRIM ODEMESI 0012", bellek)
    assert o is not None and o[0].kod == "770.02.001"
    assert ogrenilen_hesap("HAVALE AHMET YILMAZ 9", bellek) is None, "aynı kalıp hem cariye hem ortağa yazılmış: öneri yok"


def test_motor_hesap_turu_ortak_kasa_ve_engel():
    bellek = [_ogrenilen("770.02.001", "SGK İŞVEREN PAYI", "GIDEN SGK PRIM ODEMESI"), _ogrenilen("100.01.001", "MERKEZ KASA", "ATM PARA CEKME"),
              _ogrenilen("320.01.002", "ATLAS NAKLİYAT", "GIDEN KARGO BEDELI"), _ogrenilen("320.03.001", "CAN AMBALAJ", "AHMET YILMAZ"),
              _ogrenilen("331.01.001", "AHMET YILMAZ", "AHMET YILMAZ")]
    hareketler = [Hareket("1", GUN, Decimal("-3000"), "GIDEN EFT SGK PRIM ODEMESI 123"), Hareket("2", GUN, Decimal("-500"), "ATM PARA CEKME 55"),
                  Hareket("3", GUN, Decimal("-100"), "GIDEN EFT KARGO BEDELI 77"), Hareket("4", GUN, Decimal("-900"), "HAVALE AHMET YILMAZ 9")]
    sonuc = {e.hareket_id: e for e in eslestir(hareketler, [], (), bellek=bellek)}
    sgk, kasa, kargo, ortak = sonuc["1"], sonuc["2"], sonuc["3"], sonuc["4"]
    assert (sgk.tur, sgk.cari_kodu, sgk.cari_adi, sgk.seviye, [n.kod for n in sgk.nedenler][:1]) == ("hesap", "770.02.001", "SGK İŞVEREN PAYI", "orta", ["hesap_ogrenildi"])
    assert "ortak_kasa" not in {n.kod for n in sgk.nedenler}
    assert (kasa.tur, kasa.cari_kodu, str(kasa.guven), kasa.seviye) == ("hesap", "100.01.001", "0.750", "orta")
    assert [n.kod for n in kasa.nedenler][:2] == ["hesap_ogrenildi", "ortak_kasa"], "kasa önerilir ama işaretli (K-43 e)"
    assert (kargo.tur, kargo.cari_kodu, kargo.nedenler[0].kod) == ("cari", "320.01.002", "cari_ogrenildi"), "120 / 320 öğrenilirse cari türü"
    assert (ortak.tur, ortak.cari_kodu) == ("yok", ""), "en iyi eşleşmeyi cari ile ortak paylaşıyor: öneri yok"


def _kur(istemci, hareketler: list[tuple[str, str, str, str, str]]) -> str:
    m = istemci.post("/api/mukellefler", json={"unvan": "Örnek Gıda Ltd.", "vkn": MUKELLEF_VKN}, headers=BASLIK).json()["id"]
    assert istemci.post(f"/api/mukellefler/{m}/mizan", content=mizan_calisma_kitabi(), headers={**HAM, "X-Dosya-Adi": "mizan.xlsx"}).status_code == 200
    yuklenen = istemci.post(f"/api/mukellefler/{m}/ekstreler", content=ziraat_gibi_xlsx(devir="20.000,00", hareketler=hareketler),
                            headers={**HAM, "X-Dosya-Adi": "ekim.xlsx"}).json()
    assert yuklenen["hareket_eklenen"] == len(hareketler), yuklenen
    return m


def _eslesmeler(istemci, m: str) -> dict[str, dict]:
    return {e["aciklama"]: e for e in istemci.get(f"/api/mukellefler/{m}/eslesmeler").json()["eslesmeler"]}


def _bagla(istemci, m: str, e: dict, **govde: object):
    return istemci.post(f"/api/mukellefler/{m}/hareketler/{e['hareket_id']}/esle", json={"tur": "hesap", "belge_ids": [], **govde}, headers=BASLIK)


def test_bayrak_kapaliyken_hesap_yok_ve_bellege_bakilmaz(bos_veritabani: str):
    with calisan_uygulama(bos_veritabani, **{**BAYRAKLAR, "banka_karsi_hesap": False, "defter_ice_aktarma": True}) as istemci:
        assert istemci.get("/api/oturum").json()["ozellikler"]["banka_karsi_hesap"] is False
        m = _kur(istemci, [("21.10.2026", "F1", "-3.000,00", "17.000,00", "SGK PRIM ODEMESI EYLUL 0001")])
        yukle = istemci.post(f"/api/mukellefler/{m}/defter", content=defter_xlsx([SGK]), headers={**HAM, "X-Dosya-Adi": "defter.xlsx"}).json()
        assert "banka_izi" not in yukle, "bayrak kapalıyken gövdede alan yok"
        with psycopg.connect(bos_veritabani) as bag:
            assert bag.execute("SELECT count(*) FROM defter_banka_izleri").fetchone()[0] == 1, "iz bayraktan bağımsız yazılır"  # type: ignore[index]
        ozet = istemci.post(f"/api/mukellefler/{m}/eslestir", headers=BASLIK).json()
        [e] = _eslesmeler(istemci, m).values()
        assert ("ogrenilen" not in ozet, e["tur"]) == (True, "yok"), "bayrak kapalıyken motor belleğe bakmaz"
        cevap = _bagla(istemci, m, e, hesap_kodu="770.02.001")
        assert (cevap.status_code, cevap.json()["alan"]) == (400, "tur")


def test_elle_hesap_baglama_ogrenme_ortak_kasa_ve_banka_fisi(bos_veritabani: str):
    hareketler = [("07.10.2026", "F1", "-3.000,00", "17.000,00", "GIDEN EFT SGK PRIM ODEMESI 0012"),
                  ("08.10.2026", "F2", "-500,00", "16.500,00", "ATM PARA CEKME 0001"),
                  ("21.10.2026", "F3", "-3.100,00", "13.400,00", "GIDEN EFT SGK PRIM ODEMESI 0099"),
                  ("22.10.2026", "F4", "-400,00", "13.000,00", "ATM PARA CEKME 0002")]
    bayraklar = {**BAYRAKLAR, "kayit_onerisi": True, "onay_kuyrugu": True, "banka_fisi": True}
    with calisan_uygulama(bos_veritabani, **bayraklar) as istemci:
        assert istemci.get("/api/oturum").json()["ozellikler"]["banka_karsi_hesap"] is True
        m = _kur(istemci, hareketler)
        ilk = istemci.post(f"/api/mukellefler/{m}/eslestir", headers=BASLIK).json()
        assert (ilk["yok"], ilk["ogrenilen"]) == (4, 0)
        e = _eslesmeler(istemci, m)
        f1, f2 = e["GIDEN EFT SGK PRIM ODEMESI 0012"], e["ATM PARA CEKME 0001"]
        for govde, alan in (({"hesap_kodu": "102.01.001"}, "hesap_kodu"), ({"hesap_kodu": "120.01.0001"}, "hesap_kodu"),
                            ({"hesap_kodu": "770.02"}, "hesap_kodu"), ({"hesap_kodu": "999.01.001"}, "hesap_kodu"),
                            ({"hesap_kodu": "770.02.001", "tur": "pos"}, "hesap_kodu")):
            cevap = _bagla(istemci, m, f1, **govde)
            assert (cevap.status_code, cevap.json()["alan"]) == (400, alan), (govde, cevap.text)
        b = _bagla(istemci, m, f1, hesap_kodu="770.02.001")
        assert b.status_code == 200, b.text
        assert (b.json()["tur"], b.json()["cari_kodu"], b.json()["cari_adi"], b.json()["durum"]) == ("hesap", "770.02.001", "SGK İŞVEREN PAYI", "elle")
        assert b.json()["nedenler"] == [{"kod": "elle", "ayrinti": {"hesap": "770.02.001", "ad": "SGK İŞVEREN PAYI"}}]
        assert _bagla(istemci, m, f2, hesap_kodu="100.01.001").status_code == 200
        ikinci = istemci.post(f"/api/mukellefler/{m}/eslestir", headers=BASLIK).json()
        assert (ikinci["ogrenilen"], ikinci["hesap"], ikinci["yok"]) == (2, 2, 0)
        e = _eslesmeler(istemci, m)
        f3, f4 = e["GIDEN EFT SGK PRIM ODEMESI 0099"], e["ATM PARA CEKME 0002"]
        assert (f3["tur"], f3["cari_kodu"], f3["seviye"], f3["nedenler"][0]["kod"]) == ("hesap", "770.02.001", "orta", "hesap_ogrenildi")
        assert (f4["tur"], f4["cari_kodu"], f4["seviye"], [n["kod"] for n in f4["nedenler"]][:2]) == ("hesap", "100.01.001", "orta", ["hesap_ogrenildi", "ortak_kasa"])
        assert istemci.post(f"/api/mukellefler/{m}/eslesmeler/{f3['id']}/onayla", headers=BASLIK).status_code == 200
        assert istemci.get(f"/api/mukellefler/{m}/eslesmeler").json()["sayilar"]["kalibrasyon"]["orta"] == {"karar": 1, "onay": 1}
        with psycopg.connect(bos_veritabani) as bag:
            elle = [r[0] for r in bag.execute("SELECT ayrinti->>'hesap_kodu' FROM denetim_kaydi WHERE islem = 'eslesme_elle' ORDER BY zaman").fetchall()]
        assert elle == ["770.02.001", "100.01.001"]
        # Banka günü fişi seçilen karşı hesapları yazar
        assert istemci.post(f"/api/mukellefler/{m}/banka-fisleri", headers=BASLIK).json()["oneri"] >= 1
        kodlar = {s["hesap_kodu"] for o in istemci.get("/api/onay/kuyruk").json()["oneriler"] if o["tur"] == "banka" for s in o["satirlar"]}
        assert {"770.02.001", "100.01.001"} <= kodlar


def test_gecmis_defterin_banka_izinden_oneri_ve_mukerrerde_tamamlama(bos_veritabani: str):
    with calisan_uygulama(bos_veritabani, **{**BAYRAKLAR, "defter_ice_aktarma": True}) as istemci:
        m = _kur(istemci, [("21.10.2026", "F1", "-3.000,00", "17.000,00", "SGK PRIM ODEMESI EYLUL 0001")])
        ilk = istemci.post(f"/api/mukellefler/{m}/defter", content=defter_xlsx([ALIS, SGK, ATM]), headers={**HAM, "X-Dosya-Adi": "defter.xlsx"}).json()
        assert ilk["banka_izi"] == {"iz": 2, "yeni": 2}
        with psycopg.connect(bos_veritabani) as bag:  # izler yazılmadan önce yüklenmiş defter gibi
            bag.execute("DELETE FROM defter_banka_izleri")
        tekrar = istemci.post(f"/api/mukellefler/{m}/defter", content=defter_xlsx([ALIS, SGK, ATM]), headers={**HAM, "X-Dosya-Adi": "kopya.xlsx"}).json()
        ucuncu = istemci.post(f"/api/mukellefler/{m}/defter", content=defter_xlsx([ALIS, SGK, ATM]), headers={**HAM, "X-Dosya-Adi": "kopya.xlsx"}).json()
        assert (tekrar["mukerrer"], tekrar["banka_izi"], ucuncu["banka_izi"]) == (True, {"iz": 2, "yeni": 2}, {"iz": 2, "yeni": 0}), \
            "mükerrer yükleme eksik izleri tamamlar, ikinci kez yazmaz"
        ozet = istemci.post(f"/api/mukellefler/{m}/eslestir", headers=BASLIK).json()
        [e] = _eslesmeler(istemci, m).values()
        assert (ozet["ogrenilen"], e["tur"], e["cari_kodu"], e["nedenler"][0]["kod"]) == (1, "hesap", "770.02.001", "hesap_ogrenildi"), \
            "geçmiş defterin banka fişindeki kalıp (müşavirin hiçbir seçimi yokken)"


@pytest.mark.parametrize("defter_acik", [True, False])
def test_defter_izleri_yalniz_defter_bayragiyla_bellekte(bos_veritabani: str, defter_acik: bool):
    """Geçmiş defter bayrağı kapatılırsa (izler veritabanında dursa da) motor onlara bakmaz: öteki defter öğrenmeleriyle aynı kural."""
    with calisan_uygulama(bos_veritabani, **{**BAYRAKLAR, "defter_ice_aktarma": True}) as istemci:
        m = _kur(istemci, [("21.10.2026", "F1", "-3.000,00", "17.000,00", "SGK PRIM ODEMESI EYLUL 0001")])
        assert istemci.post(f"/api/mukellefler/{m}/defter", content=defter_xlsx([SGK]), headers={**HAM, "X-Dosya-Adi": "d.xlsx"}).status_code == 200
    with calisan_uygulama(bos_veritabani, **{**BAYRAKLAR, "defter_ice_aktarma": defter_acik}) as istemci:
        mid = istemci.get("/api/mukellefler").json()["mukellefler"][0]["id"]
        istemci.post(f"/api/mukellefler/{mid}/eslestir", headers=BASLIK)
        [e] = _eslesmeler(istemci, mid).values()
        assert e["tur"] == ("hesap" if defter_acik else "yok")
