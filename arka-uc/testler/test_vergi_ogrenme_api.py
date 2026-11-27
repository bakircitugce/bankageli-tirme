"""
KDV dışı vergilerde öğrenme uçta (T-27 b; K-38 c, K-62; bayrak VERGI_OGRENME): müşavirin elektrik tüketim vergisini ayrı hesaba taşıdığı
düzeltme o türü öğretir — cevapta ve denetimde "vergi", onay bekleyen öteki KDV dışı vergili öneriler hemen yenilenir (vergisiz öneriye
dokunulmaz), öneri "vergi_onaydan" der; son karar kazanır (sonraki düzeltme gidere katarsa "ana"); ters çevrilen kayıt öğretmez; geç gelen
faturanın kaydından öğrenilmez. Bayrak kapalıyken gövdede alan yok, öneri bugünkü gibi (vergi ana satıra).
Kırılırsa: müşavir her elektrik faturasında aynı düzeltmeyi yapar ya da geç gelen faturanın 689'u vergi türüne yapışır.
"""

from __future__ import annotations

import psycopg
import pytest

from efatura_fikstur import MUKELLEF_VKN, fatura_xml
from mizan_fikstur import mizan_calisma_kitabi
from yardimci import BASLIK, calisan_uygulama

HAM = {**BASLIK, "Content-Type": "application/octet-stream"}
BAYRAKLAR = {"efatura_okuma": True, "kayit_onerisi": True, "mizan_ice_aktarma": True, "onay_kuyrugu": True, "kayit_donemi": True}
YAPRAKLAR = [("153.01.001", "TİCARİ MAL A", "300.000,00", "120.000,00"), ("191.01.020", "%20 İNDİRİLECEK KDV", "9.000,00", "9.000,00"),
             ("320.01.001", "YILDIZ YEM SAN. A.Ş.", "50.000,00", "120.000,00"), ("770.01.007", "MUHTELİF GİDERLER", "800,00", "0,00"),
             ("770.01.024", "ELEKTRİK GİDERLERİ", "5.000,00", "0,00")]
ELEKTRIK = [{"ad": "Elektrik enerjisi", "miktar": "1", "birim": "C62", "fiyat": "1000.00", "kdv": "20"}]
ETV = [{"kod": "4071", "oran": "1", "matrah": "1000.00", "tutar": "10.00", "ad": "ELEKTRİK TÜKETİM VERGİSİ"}]


def _satir(kod: str, borc: str = "0.00", alacak: str = "0.00") -> dict[str, str]:
    return {"hesap_kodu": kod, "hesap_adi": kod, "borc": borc, "alacak": alacak}


AYRI = [_satir("770.01.024", "1000.00"), _satir("770.01.007", "10.00"), _satir("191.01.020", "200.00"), _satir("320.01.001", alacak="1210.00")]
KATILMIS = [_satir("770.01.024", "1010.00"), _satir("191.01.020", "200.00"), _satir("320.01.001", alacak="1210.00")]


def _mukellef(istemci) -> str:  # type: ignore[no-untyped-def]
    m = istemci.post("/api/mukellefler", json={"unvan": "Örnek Gıda Ltd.", "vkn": MUKELLEF_VKN}, headers=BASLIK).json()["id"]
    kitap = mizan_calisma_kitabi(YAPRAKLAR, donem="01/01/2026 - 30/09/2026")
    assert istemci.post(f"/api/mukellefler/{m}/mizan", content=kitap, headers={**HAM, "X-Dosya-Adi": "mizan.xlsx"}).status_code == 200
    return m


def _yukle(istemci, m: str, numara: str, vergiler: list | None = ETV, tarih: str = "2026-10-05") -> str:  # type: ignore[no-untyped-def,type-arg]
    cevap = istemci.post(f"/api/mukellefler/{m}/belgeler", content=fatura_xml(numara=numara, tarih=tarih, kalemler=ELEKTRIK, diger_vergiler=vergiler),
                         headers=HAM)
    assert cevap.status_code == 200, cevap.text
    return cevap.json()["belgeler"][0]["id"]


def _oneri(istemci, belge_id: str) -> dict:  # type: ignore[no-untyped-def]
    return next(o for o in istemci.get("/api/onay/kuyruk").json()["oneriler"] if o["belge_id"] == belge_id)


def _satirlar(o: dict) -> dict[str, tuple[str, str]]:
    return {s["hesap_kodu"]: (s["borc"], s["alacak"]) for s in o["satirlar"]}


def _duzelt(istemci, belge_id: str, satirlar: list[dict[str, str]], **tarih: str) -> dict:  # type: ignore[no-untyped-def]
    cevap = istemci.post(f"/api/onay/{_oneri(istemci, belge_id)['id']}/duzelt", json={"satirlar": satirlar, **tarih}, headers=BASLIK)
    assert cevap.status_code == 200, cevap.text
    return cevap.json()


@pytest.mark.parametrize("acik", [True, False])
def test_duzeltme_turu_ogretir_bekleyen_vergili_oneri_hemen_yenilenir(bos_veritabani: str, acik: bool):
    with calisan_uygulama(bos_veritabani, vergi_ogrenme=acik, **BAYRAKLAR) as istemci:
        assert istemci.get("/api/oturum").json()["ozellikler"]["vergi_ogrenme"] is acik
        m = _mukellef(istemci)
        e1, e2 = _yukle(istemci, m, "ELK2026000000001"), _yukle(istemci, m, "ELK2026000000002")
        vergisiz = _yukle(istemci, m, "ABC2026000000003", vergiler=None)
        once, vergisiz_once = _oneri(istemci, e2), _oneri(istemci, vergisiz)
        assert _satirlar(once)["770.01.024"] == ("1010.00", "0.00"), "ön koşul: vergi bugün ana satıra katılıyor"
        cevap = _duzelt(istemci, e1, AYRI)
        sonra = _oneri(istemci, e2)
        if not acik:
            assert "vergi" not in cevap and "yenilenen_oneri" not in cevap and sonra["olusturuldu"] == once["olusturuldu"]
            yeniden = istemci.post(f"/api/mukellefler/{m}/belgeler/{e2}/oneri", headers=BASLIK)
            assert yeniden.status_code == 200 and _satirlar(_oneri(istemci, e2))["770.01.024"] == ("1010.00", "0.00"), "kapalıyken öğrenilen okunmaz"
            return
        assert [(i["anahtar"], i["hesap_kodu"]) for i in cevap["vergi"]] == [("4071", "770.01.007")] and cevap["yenilenen_oneri"] == 1
        assert _satirlar(sonra) == {s["hesap_kodu"]: (s["borc"], s["alacak"]) for s in AYRI}, "ikinci fatura büronun kalıbıyla"
        assert next(n["ayrinti"] for n in sonra["nedenler"] if n["kod"] == "vergi_onaydan")["hesap"] == "770.01.007"
        assert _oneri(istemci, vergisiz)["olusturuldu"] == vergisiz_once["olusturuldu"], "vergisiz öneriye dokunulmaz"
        with psycopg.connect(bos_veritabani) as bag:
            ayrinti = bag.execute("SELECT ayrinti FROM denetim_kaydi WHERE islem = 'onay_karar'").fetchone()[0]  # type: ignore[index]
        assert ayrinti["vergi"][0]["hesap_kodu"] == "770.01.007" and ayrinti["yenilenen_oneri"] == 1, "denetimde sayılır (kural 22)"
        e5 = _yukle(istemci, m, "ELK2026000000005")
        e5_once = _oneri(istemci, e5)["olusturuldu"]
        onay = istemci.post(f"/api/onay/{_oneri(istemci, e2)['id']}/onayla", headers=BASLIK).json()
        assert onay["yenilenen_oneri"] == 0 and _oneri(istemci, e5)["olusturuldu"] == e5_once, "değişmeden onayda yenileme yok"


def test_son_karar_kazanir(bos_veritabani: str):
    with calisan_uygulama(bos_veritabani, vergi_ogrenme=True, **BAYRAKLAR) as istemci:
        m = _mukellef(istemci)
        e1, e2 = _yukle(istemci, m, "ELK2026000000001"), _yukle(istemci, m, "ELK2026000000002")
        _duzelt(istemci, e1, AYRI)
        ikinci = _duzelt(istemci, e2, KATILMIS)
        assert [(i["anahtar"], i["hesap_kodu"]) for i in ikinci["vergi"]] == [("4071", "")], "gidere katıldı: 'ana'"
        e3 = _yukle(istemci, m, "ELK2026000000003")
        assert "770.01.007" not in _satirlar(_oneri(istemci, e3)), "son karar 'ana': ayrı satır yok"


def test_ters_cevrilen_kayit_ogretmez(bos_veritabani: str):
    with calisan_uygulama(bos_veritabani, vergi_ogrenme=True, **BAYRAKLAR) as istemci:
        m = _mukellef(istemci)
        kayit_id = _duzelt(istemci, _yukle(istemci, m, "ELK2026000000001"), AYRI)["kayit_id"]
        assert "770.01.007" in _satirlar(_oneri(istemci, _yukle(istemci, m, "ELK2026000000002"))), "ön koşul: öğrenildi"
        ters = istemci.post(f"/api/onay/kayitlar/{kayit_id}/ters", json={"gerekce": "deneme"}, headers=BASLIK)
        assert ters.status_code == 200, ters.text
        assert "770.01.007" not in _satirlar(_oneri(istemci, _yukle(istemci, m, "ELK2026000000004"))), "ters çevrilen kayıt öğretmez"


def test_gec_gelen_faturadan_ogrenilmez(bos_veritabani: str):
    with calisan_uygulama(bos_veritabani, vergi_ogrenme=True, **BAYRAKLAR) as istemci:
        m = _mukellef(istemci)
        eski = _yukle(istemci, m, "ELK2025000000099", tarih="2025-12-20")
        cevap = _duzelt(istemci, eski, AYRI, fis_tarihi="2026-01-15", kdv_donemi="2026-01")
        assert "vergi" not in cevap, "fiş yılı belge yılından büyük: geç gelen fatura, öğrenilmez (T-17 b)"
        yeni = _yukle(istemci, m, "ELK2026000000005")
        assert "770.01.007" not in _satirlar(_oneri(istemci, yeni))
