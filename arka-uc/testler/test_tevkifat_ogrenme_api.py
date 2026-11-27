"""
Tevkifat öğrenmesi uçta (T-26 b; K-36 a, d; K-61; bayrak TEVKIFAT_OGRENME, TEVKIFAT_TABLOSU ile): planın adlarında tevkifat işareti yok
(tablo adlardan boş). Müşavirin düzelttiği tevkifatlı kayıt tabloyu öğretir: cevapta ve denetimde "tevkifat", onay bekleyen öteki
tevkifatlı öneriler hemen yenilenir ("yenilenen_oneri"; tevkifatsız öneriye dokunulmaz) ve kaynağını söyler (tevkifat_onaydan); 5/10'da
sorumlu, tevkifatsız onaylı kayıtlardaki kullanımla ayrılır; ters çevrilen kayıt öğretmez; geçmiş defterin tevkifatlı fişi de öğretir
(tevkifat_defterden; izler bayraktan bağımsız yazılır, mükerrerde yeniden yazılmaz); KDV durumu öğrenilen sorumlu ve 360 hesabını sayar.
Bayrak kapalıyken: gövdede alan yok, öneri ve KDV durumu yalnız adlardan.
Kırılırsa: müşavir her tevkifatlı faturada aynı düzeltmeyi yapar; KDV durumu sorumlu sıfatıyla KDV'yi indirilecekle toplar (yanlış fark).
"""

from __future__ import annotations

import psycopg
import pytest

from defter_fikstur import Fis, defter_xlsx
from efatura_fikstur import MUKELLEF_VKN, fatura_xml
from mizan_fikstur import mizan_calisma_kitabi
from yardimci import BASLIK, calisan_uygulama

HAM = {**BASLIK, "Content-Type": "application/octet-stream"}
BAYRAKLAR = {"efatura_okuma": True, "kayit_onerisi": True, "mizan_ice_aktarma": True, "onay_kuyrugu": True, "kayit_donemi": True,
             "tevkifat_tablosu": True, "defter_ice_aktarma": True, "kdv_durumu": True}
YAPRAKLAR = [
    ("153.01.001", "TİCARİ MAL A", "300.000,00", "120.000,00"),
    ("191.01.020", "%20 İNDİRİLECEK KDV", "9.000,00", "9.000,00"),  # olağan: çok kullanılmış
    ("191.02.020", "%20 İNDİRİLECEK KDV (2)", "100,00", "100,00"),  # sorumlu sıfatıyla; adında yazmıyor
    ("320.01.001", "YILDIZ YEM SAN. A.Ş.", "50.000,00", "120.000,00"),
    ("360.01.005", "ÖDENECEK KDV A", "500,00", "500,00"),
    ("360.01.006", "ÖDENECEK KDV B", "900,00", "900,00"),  # en çok kullanılan: bugünkü yol bunu seçer
    ("740.01.001", "DEMİR ÇELİK", "1.000,00", "0,00"),
    ("770.01.028", "KIRTASİYE", "1.000,00", "0,00"),
]
KALEM = [{"ad": "İnşaat demiri", "miktar": "10", "birim": "C62", "fiyat": "100.00", "kdv": "20"}]  # matrah 1.000, KDV 200
UC_ONDA, BES_ONDA = {"kod": "625", "oran": "30"}, {"kod": "627", "oran": "50"}
DUZELTME = [  # 3/10: tevkifat 60, ödenecek 1.140 — büronun kalıbı
    {"hesap_kodu": "740.01.001", "hesap_adi": "DEMİR ÇELİK", "borc": "1000.00", "alacak": "0.00"},
    {"hesap_kodu": "191.01.020", "hesap_adi": "%20 İNDİRİLECEK KDV", "borc": "140.00", "alacak": "0.00"},
    {"hesap_kodu": "191.02.020", "hesap_adi": "%20 İNDİRİLECEK KDV (2)", "borc": "60.00", "alacak": "0.00"},
    {"hesap_kodu": "360.01.005", "hesap_adi": "ÖDENECEK KDV A", "borc": "0.00", "alacak": "60.00"},
    {"hesap_kodu": "320.01.001", "hesap_adi": "YILDIZ YEM SAN. A.Ş.", "borc": "0.00", "alacak": "1140.00"}]


def _mukellef(istemci) -> str:  # type: ignore[no-untyped-def]
    m = istemci.post("/api/mukellefler", json={"unvan": "Örnek Gıda Ltd.", "vkn": MUKELLEF_VKN}, headers=BASLIK).json()["id"]
    kitap = mizan_calisma_kitabi(YAPRAKLAR, donem="01/01/2026 - 30/09/2026")
    assert istemci.post(f"/api/mukellefler/{m}/mizan", content=kitap, headers={**HAM, "X-Dosya-Adi": "mizan.xlsx"}).status_code == 200
    return m


def _yukle(istemci, m: str, xml: bytes) -> str:  # type: ignore[no-untyped-def]
    cevap = istemci.post(f"/api/mukellefler/{m}/belgeler", content=xml, headers=HAM)
    assert cevap.status_code == 200, cevap.text
    return cevap.json()["belgeler"][0]["id"]


def _oneri(istemci, belge_id: str) -> dict:  # type: ignore[no-untyped-def]
    return next(o for o in istemci.get("/api/onay/kuyruk").json()["oneriler"] if o["belge_id"] == belge_id)


def _satirlar(o: dict) -> dict[str, tuple[str, str]]:
    return {s["hesap_kodu"]: (s["borc"], s["alacak"]) for s in o["satirlar"]}


def _neden(o: dict, kod: str) -> dict | None:
    return next((n["ayrinti"] for n in o["nedenler"] if n["kod"] == kod), None)


def _karar(istemci, belge_id: str, satirlar: list[dict] | None = None) -> dict:  # type: ignore[no-untyped-def,type-arg]
    o = _oneri(istemci, belge_id)
    cevap = (istemci.post(f"/api/onay/{o['id']}/duzelt", json={"satirlar": satirlar}, headers=BASLIK) if satirlar
             else istemci.post(f"/api/onay/{o['id']}/onayla", headers=BASLIK))
    assert cevap.status_code == 200, cevap.text
    return cevap.json()


def _izler(cevap: dict) -> set[tuple[str, str, str]]:
    return {(i["rol"], i["anahtar"], i["hesap_kodu"]) for i in cevap["tevkifat"]}


@pytest.mark.parametrize("acik", [True, False])
def test_duzeltme_ogrenilir_ve_bekleyen_tevkifatli_oneri_hemen_yenilenir(bos_veritabani: str, acik: bool):
    with calisan_uygulama(bos_veritabani, tevkifat_ogrenme=acik, **BAYRAKLAR) as istemci:
        assert istemci.get("/api/oturum").json()["ozellikler"]["tevkifat_ogrenme"] is acik
        m = _mukellef(istemci)
        b1 = _yukle(istemci, m, fatura_xml(numara="TEV2026000000001", kalemler=KALEM, tevkifat=UC_ONDA))
        b2 = _yukle(istemci, m, fatura_xml(numara="TEV2026000000002", kalemler=KALEM, tevkifat=UC_ONDA))
        b3 = _yukle(istemci, m, fatura_xml(numara="ABC2026000000003", kalemler=KALEM))  # tevkifatsız
        b4 = _yukle(istemci, m, fatura_xml(numara="TEV2026000000004", kalemler=KALEM, tevkifat=UC_ONDA))
        once, tevkifatsiz = _oneri(istemci, b2), _oneri(istemci, b3)
        assert _neden(once, "tevkifat_tablo_yok")["eksik"] == "kesinti,sorumlu" and "360.01.006" in _satirlar(once), "ön koşul"  # type: ignore[index]
        cevap = _karar(istemci, b1, DUZELTME)
        sonra = _oneri(istemci, b2)
        if not acik:
            assert "tevkifat" not in cevap and "yenilenen_oneri" not in cevap, "kapalıyken gövdede alan yok"
            assert sonra["satirlar"] == once["satirlar"] and sonra["olusturuldu"] == once["olusturuldu"]
            return
        assert _izler(cevap) == {("kesinti", "30", "360.01.005"), ("sorumlu", "20", "191.02.020"), ("matrah", "625", "740.01.001")}
        assert cevap["yenilenen_oneri"] == 2, "yalnız tevkifatlı bekleyen öneriler (b2, b4) yenilenir"
        assert _satirlar(sonra) == {s["hesap_kodu"]: (s["borc"], s["alacak"]) for s in DUZELTME}, "ikinci fatura büronun kalıbıyla"
        assert _neden(sonra, "tevkifat_onaydan") == {"hesap": "191.02.020,360.01.005,740.01.001"} and _neden(sonra, "tevkifat_tablo_yok") is None
        assert _oneri(istemci, b3)["olusturuldu"] == tevkifatsiz["olusturuldu"], "tevkifatsız öneriye dokunulmaz"
        with psycopg.connect(bos_veritabani) as bag:
            ayrinti = bag.execute("SELECT ayrinti FROM denetim_kaydi WHERE islem = 'onay_karar'").fetchone()[0]  # type: ignore[index]
        assert ayrinti["yenilenen_oneri"] == 2 and len(ayrinti["tevkifat"]) == 3, "denetimde sayılır (kural 22)"
        b4_once = _oneri(istemci, b4)["olusturuldu"]
        onay = _karar(istemci, b2)
        assert onay["yenilenen_oneri"] == 0 and len(onay["tevkifat"]) == 3, "değişmeden onayda yenileme yok"
        assert _oneri(istemci, b4)["olusturuldu"] == b4_once


def test_bes_onda_sorumlu_tevkifatsiz_onaylardaki_kullanimla(bos_veritabani: str):
    """5/10'da iki KDV satırı eşit: sorumlu, onaylanmış tevkifatsız alışlarda tek KDV hesabı olan kodun ÖTEKİSİ (SQL'in sayımı)."""
    with calisan_uygulama(bos_veritabani, tevkifat_ogrenme=True, **BAYRAKLAR) as istemci:
        m = _mukellef(istemci)
        olaganlar = [_yukle(istemci, m, fatura_xml(numara=f"ABC20260000001{i}", kalemler=KALEM)) for i in range(3)]
        tevkifatli = [_yukle(istemci, m, fatura_xml(numara=f"TEV20260000002{i}", kalemler=KALEM, tevkifat=BES_ONDA)) for i in range(2)]
        duzeltme = [{**DUZELTME[0]}, {**DUZELTME[1], "borc": "100.00"}, {**DUZELTME[2], "borc": "100.00"}, {**DUZELTME[3], "alacak": "100.00"},
                    {**DUZELTME[4], "alacak": "1100.00"}]
        assert ("sorumlu", "20", "191.02.020") not in _izler(_karar(istemci, tevkifatli[0], duzeltme)), "kanıt yokken öğrenilmez"
        for b in olaganlar:
            _karar(istemci, b)
            assert _satirlar(_kayit(bos_veritabani, b))["191.01.020"] == ("200.00", "0.00"), "ön koşul: tevkifatsız alışın KDV'si olağan hesapta"
        assert ("sorumlu", "20", "191.02.020") in _izler(_karar(istemci, tevkifatli[1], duzeltme)), "üç tevkifatsız onay: kanıt yeter"


def _kayit(url: str, belge_id: str) -> dict:  # type: ignore[type-arg]
    with psycopg.connect(url) as bag:
        satirlar = bag.execute("SELECT satirlar FROM kayitlar WHERE belge_id = %s", (belge_id,)).fetchone()[0]  # type: ignore[index]
    return {"satirlar": satirlar}


def test_ters_kayit_ogretmez_kdv_durumu_ogrenilenle(bos_veritabani: str):
    with calisan_uygulama(bos_veritabani, tevkifat_ogrenme=True, **BAYRAKLAR) as istemci:
        m = _mukellef(istemci)
        b1 = _yukle(istemci, m, fatura_xml(numara="TEV2026000000001", kalemler=KALEM, tevkifat=UC_ONDA))
        b2 = _yukle(istemci, m, fatura_xml(numara="TEV2026000000002", kalemler=KALEM, tevkifat=UC_ONDA))
        kayit_id = _karar(istemci, b1, DUZELTME)["kayit_id"]
        satir = istemci.get("/api/kdv-durumu", params={"ay": "2026-10", "mukellef_id": m}).json()["satirlar"][0]
        assert (satir["indirilecek"], satir["sorumlu_indirilecek"], satir["sorumlu_odenecek"]) == ("140.00", "60.00", "60.00"), \
            "öğrenilen sorumlu ve 360 hesabı KDV durumunda (adlarında yazmasa da)"
        ters = istemci.post(f"/api/onay/kayitlar/{kayit_id}/ters", json={"gerekce": "yanlış kayıt"}, headers=BASLIK)
        assert ters.status_code == 200, ters.text
        yeniden = istemci.post(f"/api/mukellefler/{m}/belgeler/{b2}/oneri", headers=BASLIK)
        assert yeniden.status_code == 200, yeniden.text
        assert _neden(_oneri(istemci, b2), "tevkifat_tablo_yok") is not None, "ters çevrilen kayıt öğretmez"


def test_kdv_durumu_bayrak_kapaliyken_adlardan(bos_veritabani: str):
    with calisan_uygulama(bos_veritabani, tevkifat_ogrenme=False, **BAYRAKLAR) as istemci:
        m = _mukellef(istemci)
        _karar(istemci, _yukle(istemci, m, fatura_xml(numara="TEV2026000000001", kalemler=KALEM, tevkifat=UC_ONDA)), DUZELTME)
        satir = istemci.get("/api/kdv-durumu", params={"ay": "2026-10", "mukellef_id": m}).json()["satirlar"][0]
        assert (satir["indirilecek"], satir["sorumlu_indirilecek"], satir["sorumlu_odenecek"]) == ("200.00", "0.00", "0.00")


UC_ONDA_FIS = Fis("03/09/2026", [(k, "HESAP", y, t, "FT DEF2026000000001") for k, y, t in (
    ("740.01.001", "B", "1000.00"), ("191.01.020", "B", "140.00"), ("191.02.020", "B", "60.00"), ("360.01.005", "A", "60.00"),
    ("320.01.001", "A", "1140.00"))], aciklama="YILDIZ YEM")
# Aynı gün, aynı satıcı, aynı açıklama, aynı alış tutarı — tevkifatsız: cari ve alış izi önceden yazılsın, ikinci defterde yeni olan
# yalnız tevkifat izi kalsın (yenilemeyi onun tetiklediği görülsün)
ESKI_FIS = Fis("03/09/2026", [(k, "HESAP", y, t, "FT DEF2026000000001") for k, y, t in (
    ("740.01.001", "B", "1000.00"), ("191.01.020", "B", "200.00"), ("320.01.001", "A", "1200.00"))], aciklama="YILDIZ YEM")


@pytest.mark.parametrize("acik", [True, False])
def test_defterden_ogrenilir_bekleyen_yenilenir(bos_veritabani: str, acik: bool):
    with calisan_uygulama(bos_veritabani, tevkifat_ogrenme=acik, **BAYRAKLAR) as istemci:
        m = _mukellef(istemci)
        ilk = istemci.post(f"/api/mukellefler/{m}/defter", content=defter_xlsx([ESKI_FIS]), headers={**HAM, "X-Dosya-Adi": "eski.xlsx"}).json()
        assert ilk["yeni_metin"] >= 1 and ilk.get("tevkifat_izi", {"fis": 0})["fis"] == 0, "ön koşul: cari izi yazıldı, tevkifat yok"
        b = _yukle(istemci, m, fatura_xml(numara="TEV2026000000009", kalemler=KALEM, tevkifat=UC_ONDA))
        govde = istemci.post(f"/api/mukellefler/{m}/defter", content=defter_xlsx([UC_ONDA_FIS]), headers={**HAM, "X-Dosya-Adi": "d.xlsx"}).json()
        with psycopg.connect(bos_veritabani) as bag:
            iz, alis = bag.execute("SELECT (SELECT count(*) FROM defter_tevkifat_izleri), (SELECT count(*) FROM alis_izleri)").fetchone()  # type: ignore[misc]
        assert (govde["yeni_metin"], alis) == (0, 1), "ön koşul: ikinci defterde cari ve alış izi yeni değil — yeni olan yalnız tevkifat izi"
        assert iz == 2, "izler bayraktan bağımsız yazılır (bayrak sonra açılınca defteri yeniden yüklemek gerekmesin)"
        o = _oneri(istemci, b)
        if not acik:
            assert "tevkifat_izi" not in govde and _neden(o, "tevkifat_tablo_yok") is not None
            yeniden = istemci.post(f"/api/mukellefler/{m}/belgeler/{b}/oneri", headers=BASLIK)
            assert yeniden.status_code == 200 and _neden(_oneri(istemci, b), "tevkifat_tablo_yok") is not None, "kapalıyken izler var ama öneri bakmaz"
            return
        assert govde["tevkifat_izi"] == {"fis": 1, "iz": 2, "yeni": 2} and govde["yenilenen_oneri"] == 1
        assert (_satirlar(o)["360.01.005"], _satirlar(o)["191.02.020"]) == (("0.00", "60.00"), ("60.00", "0.00"))
        assert _neden(o, "tevkifat_defterden") == {"hesap": "191.02.020,360.01.005"} and _neden(o, "tevkifat_onaydan") is None
        tekrar = istemci.post(f"/api/mukellefler/{m}/defter", content=defter_xlsx([UC_ONDA_FIS]), headers={**HAM, "X-Dosya-Adi": "d.xlsx"}).json()
        assert (tekrar["mukerrer"], tekrar["tevkifat_izi"]["yeni"], tekrar["yenilenen_oneri"]) == (True, 0, 0), "aynı fiş bir kez"
