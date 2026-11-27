"""
Eşleştirme uçları: bayrak kapalıyken 404; çalıştırma fatura / POS / gider / yok dağılımı verir; onay hareketi "eşleşti" yapar,
belgeyi kilitler ve yeniden çalıştırmada korunur; red hareketi "yok" yapar; elle bağlama (fatura ve tür); kilitli belge 409;
"yok" önerisi onaylanamaz; ikinci karar 409; ölçüm sayıları ve denetim; kalibrasyon önerinin hükmünden sayılır (reddedilip elle
bağlanan öneri sayımda kalır); açıklamadaki fatura numarası bayrakla (K-28 b; numarayla bağlanan sayısı cevapta ve denetimde). Kırılırsa: onaylanan eşleşme yeniden çalıştırmada silinir, aynı belge iki harekete bağlanır ya da
düzeltilen öneriler ölçümden düşer.
"""

from __future__ import annotations

import psycopg
import pytest

from efatura_fikstur import MUKELLEF_VKN, fatura_xml
from ekstre_fikstur import ziraat_gibi_xlsx
from mizan_fikstur import mizan_calisma_kitabi
from yardimci import BASLIK, calisan_uygulama

MIZAN = {**BASLIK, "Content-Type": "application/octet-stream", "X-Dosya-Adi": "mizan.xlsx"}
XML = {**BASLIK, "Content-Type": "application/octet-stream", "X-Dosya-Adi": "fatura.xml"}
EKSTRE = {**BASLIK, "Content-Type": "application/octet-stream", "X-Dosya-Adi": "ekim.xlsx"}
YOK = "00000000-0000-0000-0000-000000000000"
HAREKETLER = [
    ("07.10.2026", "F1", "-15.432,00", "4.568,00", "HAVALE YILDIZ YEM SAN A.S."),
    ("08.10.2026", "F2", "-12,50", "4.555,50", "EFT UCRETI"),
    ("09.10.2026", "F3", "+1.200,00", "5.755,50", "POS TAHSILAT 123"),
    ("10.10.2026", "F4", "-999,00", "4.756,50", "BILINMEYEN ODEME"),
]


@pytest.fixture
def ortam(bos_veritabani: str):
    with calisan_uygulama(bos_veritabani, efatura_okuma=True, ekstre_okuma=True, banka_eslestirme=True, mizan_ice_aktarma=True) as istemci:
        m = istemci.post("/api/mukellefler", json={"unvan": "Örnek Gıda Ltd.", "vkn": MUKELLEF_VKN}, headers=BASLIK).json()["id"]
        assert istemci.post(f"/api/mukellefler/{m}/mizan", content=mizan_calisma_kitabi(), headers=MIZAN).status_code == 200
        belge = istemci.post(f"/api/mukellefler/{m}/belgeler", content=fatura_xml(), headers=XML).json()["belgeler"][0]["id"]
        ekstre = istemci.post(f"/api/mukellefler/{m}/ekstreler", content=ziraat_gibi_xlsx(devir="20.000,00", hareketler=HAREKETLER), headers=EKSTRE).json()
        assert ekstre["hareket_eklenen"] == 4, ekstre
        yield istemci, m, belge, ekstre["ekstreler"][0]["id"]


def _liste(istemci, m: str, **params: object) -> dict:
    cevap = istemci.get(f"/api/mukellefler/{m}/eslesmeler", params=params)
    assert cevap.status_code == 200, cevap.text
    return cevap.json()


def test_bayrak_kapaliyken(bos_veritabani: str):
    with calisan_uygulama(bos_veritabani, efatura_okuma=True, ekstre_okuma=True) as istemci:
        assert istemci.get("/api/oturum").json()["ozellikler"]["banka_eslestirme"] is False
        m = istemci.post("/api/mukellefler", json={"unvan": "A Ltd", "vkn": MUKELLEF_VKN}, headers=BASLIK).json()["id"]
        assert istemci.post(f"/api/mukellefler/{m}/eslestir", headers=BASLIK).status_code == 404
        assert istemci.get(f"/api/mukellefler/{m}/eslesmeler").status_code == 404


def test_calistir_onayla_reddet_ve_yeniden(ortam, bos_veritabani: str):
    istemci, m, belge, ekstre = ortam
    cevap = istemci.post(f"/api/mukellefler/{m}/eslestir", headers=BASLIK)
    assert cevap.status_code == 200, cevap.text
    s = cevap.json()
    assert (s["hareket"], s["belge"], s["fatura"], s["pos"], s["banka_gideri"], s["transfer"], s["yok"]) == (4, 1, 1, 1, 1, 0, 1)
    assert (s["yuksek"], s["orta"], s["dusuk"]) == (2, 1, 0) and s["sayilar"]["oneri"] == 4 and s["sayilar"]["bekleyen_hareket"] == 4
    liste = _liste(istemci, m)["eslesmeler"]
    sira = {e["aciklama"]: e for e in liste}
    fatura = sira["HAVALE YILDIZ YEM SAN A.S."]
    assert (fatura["tur"], fatura["seviye"], fatura["durum"], fatura["banka"], fatura["hesap_kodu"]) == ("fatura", "yuksek", "oneri", "Ziraat Bankası", "102.01.001")
    assert fatura["belgeler"][0]["id"] == belge and fatura["belgeler"][0]["numara"] == "ABC2026000000001" and fatura["belgeler"][0]["odenecek"] == "15432.00"
    assert [n["kod"] for n in fatura["nedenler"]] == ["tutar_eslesti", "ad_eslesti"]
    assert sira["EFT UCRETI"]["tur"] == "banka_gideri" and sira["POS TAHSILAT 123"]["tur"] == "pos"
    assert sira["BILINMEYEN ODEME"]["tur"] == "yok" and sira["BILINMEYEN ODEME"]["nedenler"][0]["kod"] == "aday_yok"
    assert _liste(istemci, m, tur="pos")["eslesmeler"][0]["aciklama"] == "POS TAHSILAT 123"
    assert istemci.get(f"/api/mukellefler/{m}/eslesmeler", params={"durum": "x"}).json()["alan"] == "durum"
    # Onay: hareket eşleşti, belge kilitli; yeniden çalıştırma onayı korur ve belgeyi aday saymaz
    onay = istemci.post(f"/api/mukellefler/{m}/eslesmeler/{fatura['id']}/onayla", headers=BASLIK)
    assert onay.status_code == 200 and onay.json()["durum"] == "onaylandi" and onay.json()["karar_veren"] == "yonetici"
    hareketler = {h["aciklama"]: h["eslesme_durumu"] for h in istemci.get(f"/api/mukellefler/{m}/ekstreler/{ekstre}").json()["hareketler"]}
    assert hareketler["HAVALE YILDIZ YEM SAN A.S."] == "eslesti"
    assert istemci.post(f"/api/mukellefler/{m}/eslesmeler/{fatura['id']}/onayla", headers=BASLIK).json()["kod"] == "karar_verilmis"
    yok = sira["BILINMEYEN ODEME"]
    assert istemci.post(f"/api/mukellefler/{m}/eslesmeler/{yok['id']}/onayla", headers=BASLIK).status_code == 400, "yok önerisi onaylanamaz"
    assert istemci.post(f"/api/mukellefler/{m}/eslesmeler/{yok['id']}/reddet", headers=BASLIK).json()["durum"] == "reddedildi"
    tekrar = istemci.post(f"/api/mukellefler/{m}/eslestir", headers=BASLIK).json()
    assert (tekrar["hareket"], tekrar["belge"], tekrar["yenilenen"]) == (2, 0, 2), "onaylı ve reddedilen hareket dışarıda; belge kilitli; iki öneri yenilendi"
    sayilar = _liste(istemci, m)["sayilar"]
    assert (sayilar["onaylanan"], sayilar["reddedilen"], sayilar["oneri"], sayilar["bekleyen_hareket"]) == (1, 1, 2, 2)
    assert sayilar["kalibrasyon"]["yuksek"] == {"karar": 1, "onay": 1}
    assert istemci.post(f"/api/mukellefler/{m}/eslesmeler/{YOK}/onayla", headers=BASLIK).status_code == 404
    with psycopg.connect(bos_veritabani) as bag:
        islemler = [x[0] for x in bag.execute("SELECT islem FROM denetim_kaydi WHERE islem LIKE 'esle%' ORDER BY id").fetchall()]
    assert islemler == ["eslestir", "eslesme_karar", "eslesme_karar", "eslestir"]


def test_elle_baglama(ortam):
    istemci, m, belge, ekstre = ortam
    istemci.post(f"/api/mukellefler/{m}/eslestir", headers=BASLIK)
    sira = {e["aciklama"]: e for e in _liste(istemci, m)["eslesmeler"]}
    yok = sira["BILINMEYEN ODEME"]
    yol = f"/api/mukellefler/{m}/hareketler/{yok['hareket_id']}/esle"
    elle = istemci.post(yol, json={"tur": "fatura", "belge_ids": [belge]}, headers=BASLIK)
    assert elle.status_code == 200, elle.text
    assert (elle.json()["durum"], elle.json()["tur"], elle.json()["belgeler"][0]["id"]) == ("elle", "fatura", belge)
    assert elle.json()["nedenler"][0]["kod"] == "elle" and elle.json()["nedenler"][0]["ayrinti"]["tutar_tutuyor"] is False, "999 ≠ 15432: elle bağlanır ama söylenir"
    hareketler = {h["aciklama"]: h["eslesme_durumu"] for h in istemci.get(f"/api/mukellefler/{m}/ekstreler/{ekstre}").json()["hareketler"]}
    assert hareketler["BILINMEYEN ODEME"] == "elle"
    # Aynı belge artık kilitli: başka hareket ona elle bağlanamaz; fatura dışı tür belge istemez
    fatura = sira["HAVALE YILDIZ YEM SAN A.S."]
    cakisma = istemci.post(f"/api/mukellefler/{m}/hareketler/{fatura['hareket_id']}/esle", json={"tur": "fatura", "belge_ids": [belge]}, headers=BASLIK)
    assert cakisma.status_code == 409 and cakisma.json()["kod"] == "cakisma"
    assert istemci.post(f"/api/mukellefler/{m}/hareketler/{fatura['hareket_id']}/esle", json={"tur": "pos", "belge_ids": [belge]}, headers=BASLIK).json()["alan"] == "belge_ids"
    assert istemci.post(f"/api/mukellefler/{m}/hareketler/{fatura['hareket_id']}/esle", json={"tur": "fatura", "belge_ids": []}, headers=BASLIK).json()["alan"] == "belge_ids"
    assert istemci.post(f"/api/mukellefler/{m}/hareketler/{fatura['hareket_id']}/esle", json={"tur": "fatura", "belge_ids": [YOK]}, headers=BASLIK).status_code == 404
    gider = istemci.post(f"/api/mukellefler/{m}/hareketler/{sira['EFT UCRETI']['hareket_id']}/esle", json={"tur": "banka_gideri"}, headers=BASLIK).json()
    assert (gider["durum"], gider["tur"], gider["belgeler"]) == ("elle", "banka_gideri", [])
    tekrar = istemci.post(f"/api/mukellefler/{m}/eslestir", headers=BASLIK).json()
    assert tekrar["hareket"] == 2 and tekrar["belge"] == 0, "elle bağlanan iki hareket ve kilitli belge dışarıda"
    assert _liste(istemci, m)["sayilar"]["elle"] == 2
    # Hareketin kendi kilidi kendine engel değil: aynı harekete aynı belge yeniden bağlanabilir (belge ekleme / bağı değiştirme yolu)
    yeniden = istemci.post(yol, json={"tur": "fatura", "belge_ids": [belge]}, headers=BASLIK)
    assert yeniden.status_code == 200 and yeniden.json()["durum"] == "elle", yeniden.text


def test_kalibrasyon_elle_duzeltmeyi_de_sayar(ortam):
    """Kırılırsa: müşavirin düzelttiği öneri sayımdan düşer, ekran "%100 onaylandı" der; ölçüm olduğundan iyi görünür (K-8)."""
    istemci, m, belge, _ = ortam
    istemci.post(f"/api/mukellefler/{m}/eslestir", headers=BASLIK)
    sira = {e["aciklama"]: e for e in _liste(istemci, m)["eslesmeler"]}
    kalibrasyon = lambda: _liste(istemci, m)["sayilar"]["kalibrasyon"]  # noqa: E731
    esle = lambda ad, govde: istemci.post(f"/api/mukellefler/{m}/hareketler/{sira[ad]['hareket_id']}/esle", json=govde, headers=BASLIK)  # noqa: E731
    # 1) Reddedilen öneri sonradan elle bağlanır: satır "elle" olur ama öneri sayımda red olarak durur
    fatura = sira["HAVALE YILDIZ YEM SAN A.S."]
    assert istemci.post(f"/api/mukellefler/{m}/eslesmeler/{fatura['id']}/reddet", headers=BASLIK).status_code == 200
    assert kalibrasyon()["yuksek"] == {"karar": 1, "onay": 0}
    assert esle("HAVALE YILDIZ YEM SAN A.S.", {"tur": "transfer"}).json()["durum"] == "elle"
    sayilar = _liste(istemci, m)["sayilar"]
    assert sayilar["kalibrasyon"]["yuksek"] == {"karar": 1, "onay": 0} and (sayilar["reddedilen"], sayilar["elle"]) == (0, 1)
    assert esle("HAVALE YILDIZ YEM SAN A.S.", {"tur": "transfer"}).status_code == 200, "aynı elle bağ yeniden kaydedilir"
    assert kalibrasyon()["yuksek"] == {"karar": 1, "onay": 0}, "elle bağı yeniden kaydetmek ıskayı isabete çevirmez"
    # 2) Öneri reddedilmeden doğrudan başka türe bağlanır: yine red (POS önerisi yüksek güvenliydi)
    assert esle("POS TAHSILAT 123", {"tur": "banka_gideri"}).status_code == 200
    assert kalibrasyon()["yuksek"] == {"karar": 2, "onay": 0}
    # 3) Öneriyle aynı bağ elle kurulur: onay sayılır; sonra değiştirilirse onay geri alınır
    assert esle("EFT UCRETI", {"tur": "banka_gideri"}).status_code == 200
    assert kalibrasyon()["orta"] == {"karar": 1, "onay": 1}
    assert esle("EFT UCRETI", {"tur": "transfer"}).status_code == 200
    assert kalibrasyon()["orta"] == {"karar": 1, "onay": 0}
    # 4) "Yok" önerisinin hükmü olmaz: elle bağlanması sayımı değiştirmez
    assert esle("BILINMEYEN ODEME", {"tur": "fatura", "belge_ids": [belge]}).status_code == 200
    assert kalibrasyon() == {"yuksek": {"karar": 2, "onay": 0}, "orta": {"karar": 1, "onay": 0}, "dusuk": {"karar": 0, "onay": 0}}


def test_aciklamadaki_fatura_numarasi_bayrakla(bos_veritabani: str):
    """K-28 b uçtan: bayrak açıkken açıklamada numarası ve satıcının adı geçen hareket o faturaya bağlanır, aynı tutarda adsız ikinci
    hareket faturayı istemez; numarayla bağlanan sayısı cevapta ve denetim kaydında (kural 22). Bayrak kapalıyken alan yok, iki hareket
    de aynı faturayı ister (paylaşılan → insana). Kırılırsa: numara yazan hareket yine insana düşer ya da kuralın kaç kez çalıştığı
    sayılamaz."""
    hareketler = [("07.10.2026", "N1", "-15.432,00", "4.568,00", "YILDIZ YEM SAN FT ABC2026000000001"),
                  ("08.10.2026", "N2", "-15.432,00", "-10.864,00", "EFT ODEME")]
    bayraklar = {"efatura_okuma": True, "ekstre_okuma": True, "banka_eslestirme": True, "mizan_ice_aktarma": True}
    with calisan_uygulama(bos_veritabani, **bayraklar) as istemci:
        m = istemci.post("/api/mukellefler", json={"unvan": "Örnek Gıda Ltd.", "vkn": MUKELLEF_VKN}, headers=BASLIK).json()["id"]
        assert istemci.post(f"/api/mukellefler/{m}/mizan", content=mizan_calisma_kitabi(), headers=MIZAN).status_code == 200
        assert istemci.post(f"/api/mukellefler/{m}/belgeler", content=fatura_xml(), headers=XML).status_code == 200
        ekstre = istemci.post(f"/api/mukellefler/{m}/ekstreler", content=ziraat_gibi_xlsx(devir="20.000,00", hareketler=hareketler), headers=EKSTRE)
        assert ekstre.json()["hareket_eklenen"] == 2, ekstre.text
        kapali = istemci.post(f"/api/mukellefler/{m}/eslestir", headers=BASLIK).json()
        assert ("numarayla" in kapali, kapali["fatura"], kapali["yok"]) == (False, 0, 2), "bayrak kapalıyken numaraya bakılmaz"
    with calisan_uygulama(bos_veritabani, **bayraklar, banka_fatura_numarasi=True) as istemci:
        acik = istemci.post(f"/api/mukellefler/{m}/eslestir", headers=BASLIK).json()
        assert (acik["numarayla"], acik["fatura"], acik["yok"]) == (1, 1, 1)
        sira = {e["aciklama"]: e for e in _liste(istemci, m)["eslesmeler"]}
        assert [n["kod"] for n in sira["YILDIZ YEM SAN FT ABC2026000000001"]["nedenler"]] == ["fatura_no_eslesti", "tutar_eslesti", "ad_eslesti"]
        assert sira["EFT ODEME"]["tur"] == "yok", "numarayla alınan fatura adsız hareketin adayı olmaz"
    with psycopg.connect(bos_veritabani) as bag:
        ayrinti = bag.execute("SELECT ayrinti FROM denetim_kaydi WHERE islem = 'eslestir' ORDER BY id DESC LIMIT 1").fetchone()[0]
    assert ayrinti["numarayla"] == 1, "kuralın kaç kez çalıştığı denetim kaydından sayılır"
