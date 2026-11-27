"""
Yeni cari kodu uçtan uca (T-25, K-35): birlikte yüklenen iki farklı yeni satıcı farklı kod alır, aynı satıcının ikinci faturası aynı
kodu alır; onaylanan yeni kod sonraki öneride sayılır. Onay kapısı: planda olmayan bir cari kodu başka karşı tarafa verilmişse kayıt
yazılmaz (409 cari_kodu_baskasinda; ret denetim kaydında sayılır), planda olan cariyi seçmek serbesttir. Hazır Luca dosyasında planda
olmayan hesaplar listelenir.
Kırılırsa: iki firmanın kaydı muhasebe programında tek cariye yazılır ya da yeni cari programda açılmadan dosya içe alınır.
"""

from __future__ import annotations

import psycopg
import pytest

from efatura_fikstur import BASKA_VKN, MUKELLEF_VKN, SATICI_VKN, fatura_xml
from mizan_fikstur import mizan_calisma_kitabi
from uygulama.kimlik import vkn_kontrol_hanesi
from yardimci import BASLIK, YONETICI, calisan_uygulama

HAM = {**BASLIK, "Content-Type": "application/octet-stream", "X-Dosya-Adi": "fatura.xml"}
MIZAN = {**BASLIK, "Content-Type": "application/octet-stream", "X-Dosya-Adi": "mizan.xlsx"}
BAYRAKLAR = {"efatura_okuma": True, "kayit_onerisi": True, "mizan_ice_aktarma": True, "onay_kuyrugu": True, "kayit_donemi": True, "luca_aktarim": True}
UCUNCU_VKN = "246813579" + vkn_kontrol_hanesi("246813579")
YAMAN, YUNUS = (BASKA_VKN, "Yaman Tarım Ltd."), (UCUNCU_VKN, "Yunus Hırdavat A.Ş.")


@pytest.fixture
def ortam(bos_veritabani: str):
    with calisan_uygulama(bos_veritabani, **BAYRAKLAR) as istemci:
        m = istemci.post("/api/mukellefler", json={"unvan": "Örnek Gıda Ltd.", "vkn": MUKELLEF_VKN}, headers=BASLIK).json()["id"]
        assert istemci.post(f"/api/mukellefler/{m}/mizan", content=mizan_calisma_kitabi(), headers=MIZAN).status_code == 200
        yield istemci, m


def _yukle(istemci, m: str, numara: str, **secenekler: object) -> str:
    sonuc = istemci.post(f"/api/mukellefler/{m}/belgeler", content=fatura_xml(numara=numara, tarih="2026-08-10", **secenekler), headers=HAM).json()
    assert sonuc["eklenen"] == 1 and sonuc["oneri"] == 1, sonuc
    return sonuc["belgeler"][0]["id"]


def _oneri(istemci, m: str, belge_id: str) -> dict:
    return istemci.get(f"/api/mukellefler/{m}/belgeler/{belge_id}/oneri").json()


def _cari(oneri: dict) -> str:
    return next(x["hesap_kodu"] for x in oneri["satirlar"] if x["hesap_kodu"].startswith("320"))


def _cariyle(oneri: dict, kod: str) -> list[dict[str, object]]:
    """Önerinin satırları; satıcı carisi verilen kodla değiştirilmiş (müşavirin düzeltmesi gibi)."""
    return [{"hesap_kodu": kod if x["hesap_kodu"].startswith("320") else x["hesap_kodu"], "hesap_adi": x["hesap_adi"], "borc": x["borc"],
             "alacak": x["alacak"]} for x in oneri["satirlar"]]


def test_iki_yeni_satici_ayri_kod_ayni_satici_ayni_kod(ortam):
    istemci, m = ortam
    b1 = _yukle(istemci, m, "ABC2026000000001")  # Yıldız Yem: planda yok, Y grubu da yok
    b2 = _yukle(istemci, m, "ABC2026000000002", satici=YAMAN)
    b3 = _yukle(istemci, m, "ABC2026000000003")  # yine Yıldız Yem
    kodlar = [_cari(_oneri(istemci, m, b)) for b in (b1, b2, b3)]
    assert kodlar == ["320.30.001", "320.30.002", "320.30.001"], "farklı firma farklı kod; aynı firma her belgede aynı kod"
    # Yeniden üretim kodu kaydırmaz: aynı karşı tarafın bekleyen önerisindeki kod korunur
    assert _cari(istemci.post(f"/api/mukellefler/{m}/belgeler/{b2}/oneri", headers=BASLIK).json()) == "320.30.002"
    # Birinci onaylanınca kodu eşlemeye geçer; yeni gelen üçüncü firma sıradaki boş kodu alır
    o1 = _oneri(istemci, m, b1)
    assert istemci.post(f"/api/onay/{o1['id']}/onayla", headers=BASLIK).json()["ogrenilen"]["cari"] == "320.30.001"
    assert _cari(_oneri(istemci, m, _yukle(istemci, m, "ABC2026000000004", satici=YUNUS))) == "320.30.003"
    dorduncu = _oneri(istemci, m, _yukle(istemci, m, "ABC2026000000005"))
    assert _cari(dorduncu) == "320.30.001" and "cari_onceki_kayit" in {n["kod"] for n in dorduncu["nedenler"]}


def test_onayda_yeni_kod_baska_karsi_tarafa_yazilmaz(ortam, bos_veritabani: str):
    istemci, m = ortam
    o1 = _oneri(istemci, m, _yukle(istemci, m, "ABC2026000000001"))
    o2 = _oneri(istemci, m, _yukle(istemci, m, "ABC2026000000002", satici=YAMAN))
    assert istemci.post(f"/api/onay/{o1['id']}/onayla", headers=BASLIK).status_code == 200
    # Müşavir ikinci firmanın kaydını yanlışlıkla birincinin yeni koduna yazmak istiyor: yazılmaz
    cevap = istemci.post(f"/api/onay/{o2['id']}/duzelt", json={"satirlar": _cariyle(o2, "320.30.001")}, headers=BASLIK)
    assert (cevap.status_code, cevap.json()["kod"], cevap.json()["hesap_kodu"]) == (409, "cari_kodu_baskasinda", "320.30.001"), cevap.text
    # T-45: cevap sıradaki boş kodu da söyler — bu firmanın kendi bekleyen kodu (320.30.002) dolu sayılmaz
    assert cevap.json()["siradaki"] == "320.30.002", cevap.text
    assert cevap.json()["hesap_adi"].startswith("YILDIZ YEM")
    assert len(istemci.get("/api/onay/kayitlar").json()["kayitlar"]) == 1, "reddedilen onay kayıt yazmaz"
    assert _oneri(istemci, m, o2["belge_id"])["durum"] == "bekliyor", "öneri kuyrukta kalır"
    # Kendi koduyla onay geçer; aynı firmanın koduna yeniden yazmak da serbesttir
    assert istemci.post(f"/api/onay/{o2['id']}/onayla", headers=BASLIK).json()["ogrenilen"]["cari"] == "320.30.002"
    o3 = _oneri(istemci, m, _yukle(istemci, m, "ABC2026000000003"))
    assert istemci.post(f"/api/onay/{o3['id']}/onayla", headers=BASLIK).status_code == 200
    # Kapının kaç kez devreye girdiği sayılabilir: reddedilen isteğin işlemi geri alınsa da denetim satırı kalır (ayrı bağlantı)
    with psycopg.connect(bos_veritabani) as bag:
        retler = bag.execute("SELECT kim, hedef, ayrinti->>'hesap_kodu' FROM denetim_kaydi WHERE islem = 'onay_cari_kodu_reddi'").fetchall()
    assert retler == [(YONETICI, o2["id"], "320.30.001")], "yalnız geri çevrilen onay sayılır; geçen onaylar bu adla yazılmaz"


def test_plandaki_cariyi_iki_karsi_taraf_paylasabilir(ortam):
    """Kapı yalnız planda OLMAYAN kod içindir: müşavir iki karşı tarafı bilerek var olan tek caride toplayabilir."""
    istemci, m = ortam
    o1 = _oneri(istemci, m, _yukle(istemci, m, "ABC2026000000001"))
    o2 = _oneri(istemci, m, _yukle(istemci, m, "ABC2026000000002", satici=YAMAN))
    assert (_cari(o1), _cari(o2)) == ("320.30.001", "320.30.002")
    for o in (o1, o2):
        cevap = istemci.post(f"/api/onay/{o['id']}/duzelt", json={"satirlar": _cariyle(o, "320.01.001")}, headers=BASLIK)
        assert cevap.status_code == 200 and cevap.json()["ogrenilen"]["cari"] == "320.01.001", cevap.text
    # Önerilip kullanılmayan yeni kodlar boşa çıkar: yalnız onay BEKLEYEN önerilerdeki kodlar dolu sayılır
    assert _cari(_oneri(istemci, m, _yukle(istemci, m, "ABC2026000000003", satici=YUNUS))) == "320.30.001"


def test_hazir_dosyada_yeni_hesaplar(ortam, bos_veritabani: str):
    istemci, m = ortam
    for numara, satici in (("ABC2026000000001", None), ("ABC2026000000002", YAMAN)):
        o = _oneri(istemci, m, _yukle(istemci, m, numara, **({"satici": satici} if satici else {})))
        assert istemci.post(f"/api/onay/{o['id']}/onayla", headers=BASLIK).status_code == 200
    a = istemci.post(f"/api/mukellefler/{m}/aktarim", headers=BASLIK).json()["aktarimlar"][0]
    yeni = a["yeni_hesaplar"]
    assert [(y["kod"], y["cari"]) for y in yeni] == [("320.30.001", True), ("320.30.002", True)], "planda olan hesaplar (770, 191.01.020) listede yok"
    assert yeni[0]["ad"].startswith("YILDIZ YEM") and yeni[1]["ad"].startswith("YAMAN TARIM")
    assert istemci.get(f"/api/mukellefler/{m}/aktarim").json()["aktarimlar"][0]["yeni_hesaplar"] == yeni
    sonra = istemci.post(f"/api/mukellefler/{m}/aktarim/{a['id']}/onayla", headers=BASLIK).json()["aktarimlar"][0]
    assert sonra["durum"] == "aktarildi" and "yeni_hesaplar" not in sonra, "liste yalnız hazır dosyada"


def test_plan_yokken_yeni_hesap_listesi_bilinmiyor(bos_veritabani: str):
    with calisan_uygulama(bos_veritabani, **BAYRAKLAR) as istemci:
        m = istemci.post("/api/mukellefler", json={"unvan": "Mizansız Ltd.", "vkn": MUKELLEF_VKN}, headers=BASLIK).json()["id"]
        o = _oneri(istemci, m, _yukle(istemci, m, "ABC2026000000001"))
        assert istemci.post(f"/api/onay/{o['id']}/onayla", headers=BASLIK).status_code == 200
        a = istemci.post(f"/api/mukellefler/{m}/aktarim", headers=BASLIK).json()["aktarimlar"][0]
        assert a["yeni_hesaplar"] is None, "mizan yüklenmemişse hangi hesabın yeni olduğu bilinmez: liste uydurulmaz"
