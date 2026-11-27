"""
Benzer faturalar (T-56; K-86 g): onaydaki faturanın karşı tarafından aynı mükellefe aynı yönde gelen öteki faturalar — yeniden eskiye,
en çok 5; durum: kayıtlı (kaydın ana hesabıyla: cari, KDV dışındaki en büyük satır — öğrenmeyle aynı tanım), onay bekliyor, kaydı yok
(ters çevrilmiş); faturanın kendisi, başka karşı taraf ve öteki yön girmez; fatura olmayan belgede liste boş; bayrak kapalıyken 404.
Kırılırsa: müşavir yanlış firmanın ya da ters çevrilmiş kaydın hesabını "önceki fatura böyle yazılmış" diye görür.
"""

from __future__ import annotations

import uuid

import psycopg

from efatura_fikstur import BASKA_VKN, MUKELLEF_VKN, SATICI_VKN, fatura_xml
from mizan_fikstur import mizan_calisma_kitabi
from yardimci import BASLIK, calisan_uygulama

HAM = {**BASLIK, "Content-Type": "application/octet-stream"}
BAYRAKLAR = {"efatura_okuma": True, "kayit_onerisi": True, "onay_kuyrugu": True, "mizan_ice_aktarma": True, "kayit_donemi": True}
DUZELTME = [  # varsayılan fatura, gider yerine ticari mal (mizan fikstürünün planından)
    {"hesap_kodu": "153.01.001", "hesap_adi": "TİCARİ MAL A", "borc": "12860.00", "alacak": "0.00"},
    {"hesap_kodu": "191.01.020", "hesap_adi": "%20 İND. KDV", "borc": "2572.00", "alacak": "0.00"},
    {"hesap_kodu": "320.01.001", "hesap_adi": "ARI YEM SANAYİ LTD", "borc": "0.00", "alacak": "15432.00"},
]


def _yukle(istemci, m: str, numara: str, tarih: str, **secenek: object) -> str:  # type: ignore[no-untyped-def]
    """Öneri kimliği."""
    cevap = istemci.post(f"/api/mukellefler/{m}/belgeler", content=fatura_xml(numara=numara, tarih=tarih, **secenek), headers={**HAM, "X-Dosya-Adi": "f.xml"})
    belge_id = cevap.json()["belgeler"][0]["id"]
    return next(o["id"] for o in istemci.get("/api/onay/kuyruk").json()["oneriler"] if o["belge_id"] == belge_id)


def test_bayrak_kapaliyken_404(bos_veritabani: str):
    with calisan_uygulama(bos_veritabani, **BAYRAKLAR) as istemci:
        m = istemci.post("/api/mukellefler", json={"unvan": "Örnek Gıda Ltd.", "vkn": MUKELLEF_VKN}, headers=BASLIK).json()["id"]
        assert istemci.get(f"/api/onay/{_yukle(istemci, m, 'ABC2026000000001', '2026-10-01')}/benzer").status_code == 404


def test_ayni_karsi_taraf_durumlar_ve_sinir(bos_veritabani: str):
    with calisan_uygulama(bos_veritabani, pano=True, **BAYRAKLAR) as istemci:
        m = istemci.post("/api/mukellefler", json={"unvan": "Örnek Gıda Ltd.", "vkn": MUKELLEF_VKN}, headers=BASLIK).json()["id"]
        assert istemci.post(f"/api/mukellefler/{m}/mizan", content=mizan_calisma_kitabi(), headers={**HAM, "X-Dosya-Adi": "mizan.xlsx"}).status_code == 200
        o1 = _yukle(istemci, m, "ABC2026000000001", "2026-10-01")
        o2 = _yukle(istemci, m, "ABC2026000000002", "2026-10-02")
        _yukle(istemci, m, "ABC2026000000003", "2026-10-03")
        o4 = _yukle(istemci, m, "ABC2026000000004", "2026-10-04")
        _yukle(istemci, m, "BSK2026000000001", "2026-10-05", satici=(BASKA_VKN, "Başka Tedarik A.Ş."))  # başka karşı taraf
        # Öteki yön: mükellef satıcı, Yıldız alıcı (aynı VKN ama satış faturası)
        _yukle(istemci, m, "SAT2026000000001", "2026-10-06", satici=(MUKELLEF_VKN, "Örnek Gıda Ltd."), alici=(SATICI_VKN, "Yıldız Yem San. A.Ş."))
        assert istemci.post(f"/api/onay/{o1}/duzelt", json={"satirlar": DUZELTME}, headers=BASLIK).status_code == 200
        assert istemci.post(f"/api/onay/{o2}/onayla", headers=BASLIK).status_code == 200
        kayit = next(k for k in istemci.get("/api/onay/kayitlar").json()["kayitlar"] if k["oneri_id"] == o2)
        assert istemci.post(f"/api/onay/kayitlar/{kayit['id']}/ters", json={"gerekce": "yanlış", "yeniden_onaya": False}, headers=BASLIK).status_code == 200

        govde = istemci.get(f"/api/onay/{o4}/benzer").json()
        assert govde["karsi_taraf"] == "Yıldız Yem San. A.Ş."
        assert [(f["numara"], f["durum"], f.get("hesap")) for f in govde["faturalar"]] == [
            ("ABC2026000000003", "bekliyor", None),
            ("ABC2026000000002", "yok", None),  # ters çevrildi: geçerli kaydı yok, önerisi kapalı
            ("ABC2026000000001", "kayitli", {"kod": "153.01.001", "ad": "TİCARİ MAL A"}),  # ana satır: cari ve KDV dışındaki en büyük
        ], "kendisi, başka karşı taraf ve satış faturası girmez"
        ilk = govde["faturalar"][2]
        assert (ilk["tarih"], ilk["odenecek"], ilk["para_birimi"]) == ("2026-10-01", "15432.00", "TRY")

        for i in range(5, 9):
            _yukle(istemci, m, f"ABC202600000000{i}", f"2026-10-1{i}")
        son = istemci.get(f"/api/onay/{o4}/benzer").json()["faturalar"]
        assert [f["numara"] for f in son] == [f"ABC202600000000{i}" for i in (8, 7, 6, 5)] + ["ABC2026000000003"], "en çok 5, yeniden eskiye"


def test_fatura_olmayan_belgede_bos_bilinmeyen_oneride_404(bos_veritabani: str):
    with calisan_uygulama(bos_veritabani, pano=True, **BAYRAKLAR) as istemci:
        m = istemci.post("/api/mukellefler", json={"unvan": "Örnek Gıda Ltd.", "vkn": MUKELLEF_VKN}, headers=BASLIK).json()["id"]
        o1 = _yukle(istemci, m, "ABC2026000000001", "2026-10-01")
        o2 = _yukle(istemci, m, "ABC2026000000002", "2026-10-02")
        with psycopg.connect(bos_veritabani) as bag:  # Z raporu gibi: fatura değil
            bag.execute("UPDATE belgeler SET tur = 'z_raporu' WHERE id = (SELECT belge_id FROM kayit_onerileri WHERE id = %s)", (o2,))
        assert istemci.get(f"/api/onay/{o2}/benzer").json()["faturalar"] == []
        assert [f["numara"] for f in istemci.get(f"/api/onay/{o1}/benzer").json()["faturalar"]] == [], "Z raporu benzer fatura sayılmaz"
        cevap = istemci.get(f"/api/onay/{uuid.uuid4()}/benzer")
        assert (cevap.status_code, cevap.json()["kod"]) == (404, "bulunamadi")
