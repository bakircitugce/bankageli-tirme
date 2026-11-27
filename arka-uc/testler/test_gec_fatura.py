"""
Geç gelen fatura (T-17 b; K-39, K-47): fiş yılı belge yılından sonraysa alış faturasının gider ve mal satırları 689'a gider, KDV
indirilecek hesapta kalır; KDV dönemi belge yılını izleyen yılın aralığını aşarsa KDV de 689'a; demirbaş satırına dokunulmaz (not);
tutar ve sıra değişmez, borç = alacak korunur. 689 hesabı: müşavirin seçtiği → adında amacı geçen → genel → özel olmayan tek yaprak →
"yeni hesap"; özel amaçlı yaprak (ÖİV, finansman gider kısıtlaması) kendiliğinden seçilmez. Önizleme ucu kaydetmez; iade ve aynı yıl
için uygulanmaz; bayrak kapalıyken 404. Onayda: geç gelen alıştan kural öğrenilmez (cari öğrenilir), müşavirin 689 seçimi yer
eşlemesiyle hatırlanır ve sonraki faturada kullanılır, süresi geçmiş KDV 191'de kalırsa "sure_gecmis_kdv" uyarısı (denetimde de).
Kırılırsa: önceki yılın gideri bu yılın giderine ya da süresi geçmiş KDV indirime girer, satıcının olağan faturaları 689'a
öğrenilir, müşavirin her yıl başında aynı düzeltmeyi elle yapması sürer.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal

import psycopg
import pytest

from efatura_fikstur import MUKELLEF_VKN, fatura_xml
from mizan_fikstur import mizan_calisma_kitabi, varsayilan_yapraklar
from uygulama.oneri.plan_secici import STANDART, Plan, Secim
from uygulama.onay import gec_fatura as gf
from yardimci import BASLIK, calisan_uygulama

HAM = {**BASLIK, "Content-Type": "application/octet-stream"}
BAYRAKLAR = {"efatura_okuma": True, "kayit_onerisi": True, "mizan_ice_aktarma": True, "onay_kuyrugu": True, "kayit_donemi": True}
YAPRAKLAR_689 = [("689.01.002", "DİĞER OLAĞANDIŞI GİDER VE ZARARLAR", "100,00", "0,00"), ("689.01.003", "ÖZEL İLETİŞİM VERGİSİ", "50,00", "0,00"),
                 ("689.01.004", "FİNANSMAN GİDER KISITLAMASI", "900,00", "0,00")]
GENEL = Secim("689.01.002", "DİĞER OLAĞANDIŞI GİDER VE ZARARLAR", "genel")


def _satir(kod: str, borc: str = "0.00", alacak: str = "0.00") -> dict[str, object]:
    return {"hesap_kodu": kod, "hesap_adi": f"AD {kod}", "borc": borc, "alacak": alacak, "aciklama": "", "yeni_hesap": False}


SATIRLAR = [_satir("770.01.001", "1000.00"), _satir("153.01.001", "500.00"), _satir("255.01.001", "300.00"), _satir("191.01.020", "360.00"),
            _satir("320.01.001", alacak="2160.00")]


def _plan(yapraklar: list[tuple[str, str]], ust_689: bool = True) -> Plan:
    satirlar = [{"kod": "689", "ad": "DİĞER OLAĞANDIŞI GİDER VE ZARARLAR (-)", "ust": None, "yaprak": False}] if ust_689 else []
    satirlar += [{"kod": k, "ad": a, "ust": "689", "yaprak": True, "borc": "1"} for k, a in yapraklar]
    return Plan.satirlardan(satirlar, None)


def test_durum_ve_rol():
    belge = date(2025, 12, 20)
    assert not gf.durum(belge, date(2025, 12, 31), date(2025, 12, 1)).var, "aynı yıl: olağan kayıt"
    assert gf.durum(belge, date(2026, 1, 5), date(2026, 12, 1)) == gf.Durum(gider=True, kdv=False), "KDV izleyen yılın aralığına dek indirilir"
    assert gf.durum(belge, date(2027, 1, 5), date(2027, 1, 1)) == gf.Durum(gider=True, kdv=True)
    assert gf.durum(belge, date(2025, 12, 31), date(2027, 1, 1)) == gf.Durum(gider=True, kdv=True), "KDV süresi geçtiyse gider de 689'a"
    assert [gf.rol(k) for k in ("191.01.020", "255.01.001", "264", "153.01.001", "770.01.005", "632.01", "320.01.001", "360.01", "689.01.002")] == [
        "kdv", "sabit", "sabit", "mal", "gider", "gider", "diger", "diger", "diger"]


def test_kur_gider_ve_mal_689a_kdv_kalir_demirbas_dokunulmaz():
    s = gf.kur(SATIRLAR, gf.Durum(gider=True, kdv=False), GENEL, GENEL, 2025)
    assert [x["hesap_kodu"] for x in s.satirlar] == ["689.01.002", "689.01.002", "255.01.001", "191.01.020", "320.01.001"]
    assert [(x["borc"], x["alacak"]) for x in s.satirlar] == [(x["borc"], x["alacak"]) for x in SATIRLAR], "tutar ve sıra aynı"
    assert sum(Decimal(str(x["borc"])) for x in s.satirlar) == sum(Decimal(str(x["alacak"])) for x in s.satirlar)
    assert s.satirlar[0]["hesap_adi"] == GENEL.ad and s.satirlar[0]["yeni_hesap"] is False
    assert [n["kod"] for n in s.nedenler] == ["gec_fatura_gider", "gec_fatura_mal", "gec_fatura_kdv_kalir", "gec_fatura_sabit"]
    assert s.nedenler[2]["son_donem"] == "2026-12"


def test_kur_kdv_suresi_gecince_kdv_de_689a_yeni_hesap_soylenir():
    yeni = Secim("689", STANDART["689"], "standart", yeni=True)
    s = gf.kur(SATIRLAR, gf.Durum(gider=True, kdv=True), GENEL, yeni, 2025)
    assert [x["hesap_kodu"] for x in s.satirlar] == ["689.01.002", "689.01.002", "255.01.001", "689", "320.01.001"]
    assert s.satirlar[3]["yeni_hesap"] is True
    assert [n["kod"] for n in s.nedenler] == ["gec_fatura_gider", "gec_fatura_mal", "gec_fatura_kdv", "gec_fatura_sabit", "gec_fatura_hesap_yok"]
    assert s.nedenler[-1]["hesap"] == "689"
    assert gf.kur(SATIRLAR, gf.Durum(gider=False, kdv=False), GENEL, GENEL, 2025).satirlar == SATIRLAR, "kural yoksa satırlar aynı"


def test_hesap_secimi_sirasi():
    gercek = [(k, a) for k, a, _, _ in YAPRAKLAR_689]
    assert (gf.hesap_sec(_plan(gercek), None, "gider").kod, gf.hesap_sec(_plan(gercek), None, "kdv").kod) == ("689.01.002", "689.01.002"), "genel yaprak"
    kdvli = gercek + [("689.01.005", "İNDİRİLEMEYEN KDV")]
    assert gf.hesap_sec(_plan(kdvli), None, "kdv").kod == "689.01.005", "adında KDV geçen"
    assert gf.hesap_sec(_plan(kdvli + [("689.01.006", "GEÇMİŞ YIL GİDERLERİ")]), None, "gider").kod == "689.01.006"
    assert gf.hesap_sec(_plan(gercek), "689.01.004", "gider").durum == "hatirlanan", "müşavirin seçimi önce gelir"
    assert gf.hesap_sec(_plan(gercek), "689.09.999", "gider").kod == "689.01.002", "planda olmayan seçim atlanır"
    ozel = gf.hesap_sec(_plan([("689.01.003", "ÖZEL İLETİŞİM VERGİSİ")]), None, "gider")
    assert (ozel.kod, ozel.durum, ozel.yeni) == ("689", "ust", True), "özel amaçlı yaprak kendiliğinden seçilmez"
    assert gf.hesap_sec(_plan([("689.01.007", "KIRA FARKLARI")]), None, "gider").durum == "tek"
    assert gf.hesap_sec(None, None, "gider") == Secim("689", STANDART["689"], "standart", yeni=True)


def test_hatirlanacak_ve_sure_gecmis_kdv():
    d = gf.Durum(gider=True, kdv=True)
    son = [_satir("689.01.006", "1000.00"), _satir("689.01.006", "500.00"), _satir("255.01.001", "300.00"), _satir("689.01.005", "360.00"),
           _satir("320.01.001", alacak="2160.00")]
    assert gf.hatirlanacak(SATIRLAR, son, d) == {"gider": "689.01.006", "kdv": "689.01.005"}
    assert gf.hatirlanacak(SATIRLAR, son[:-1], d) == {}, "satır sayısı değişince yer eşlenmez"
    assert gf.hatirlanacak(SATIRLAR, son, gf.Durum(gider=True, kdv=False)) == {"gider": "689.01.006"}
    assert gf.sure_gecmis_kdv(SATIRLAR, d) and not gf.sure_gecmis_kdv(son, d)
    assert not gf.sure_gecmis_kdv(SATIRLAR, gf.Durum(gider=True, kdv=False)), "süre geçmediyse 191 doğru yer"


def _ortam(istemci) -> str:
    m = istemci.post("/api/mukellefler", json={"unvan": "Örnek Gıda Ltd.", "vkn": MUKELLEF_VKN}, headers=BASLIK).json()["id"]
    kitap = mizan_calisma_kitabi([*varsayilan_yapraklar(), *YAPRAKLAR_689])
    assert istemci.post(f"/api/mukellefler/{m}/mizan", content=kitap, headers={**HAM, "X-Dosya-Adi": "mizan.xlsx"}).status_code == 200
    return m


def _oneri(istemci, m: str, numara: str) -> dict:  # type: ignore[no-untyped-def]
    belge = istemci.post(f"/api/mukellefler/{m}/belgeler", content=fatura_xml(numara=numara, tarih="2025-12-20"), headers=HAM).json()["belgeler"][0]
    return next(o for o in istemci.get("/api/onay/kuyruk").json()["oneriler"] if o["belge_id"] == belge["id"])


def _onizle(istemci, oneri_id: str, fis: str, kdv: str):  # type: ignore[no-untyped-def]
    return istemci.post(f"/api/onay/{oneri_id}/gec-fatura", json={"fis_tarihi": fis, "kdv_donemi": kdv}, headers=BASLIK)


def test_onizleme_onay_hatirlama_ve_uyari(bos_veritabani: str):
    with calisan_uygulama(bos_veritabani, gec_fatura=True, **BAYRAKLAR) as istemci:
        assert istemci.get("/api/oturum").json()["ozellikler"]["gec_fatura"] is True
        m = _ortam(istemci)
        o = _oneri(istemci, m, "ABC2025000000101")
        gider = next(s for s in o["satirlar"] if gf.rol(s["hesap_kodu"]) == "gider")
        ayni_yil = _onizle(istemci, o["id"], "2025-12-31", "2025-12").json()
        assert (ayni_yil["uygulanir"], ayni_yil["satirlar"]) == (False, o["satirlar"])
        cevap = _onizle(istemci, o["id"], "2026-01-10", "2026-01").json()
        assert cevap["uygulanir"] is True
        kodlar = [s["hesap_kodu"] for s in cevap["satirlar"]]
        assert kodlar[o["satirlar"].index(gider)] == "689.01.002" and any(k.startswith("191") for k in kodlar), "gider 689'a, KDV yerinde"
        assert [n["kod"] for n in cevap["nedenler"]] == ["gec_fatura_gider", "gec_fatura_kdv_kalir"]
        gecmis = _onizle(istemci, o["id"], "2027-01-10", "2027-01").json()
        assert not any(s["hesap_kodu"].startswith("191") for s in gecmis["satirlar"]), "KDV süresi geçince KDV de 689'a"
        assert next(x for x in istemci.get("/api/onay/kuyruk").json()["oneriler"] if x["id"] == o["id"])["satirlar"] == o["satirlar"], "önizleme kaydetmez"
        # müşavir başka bir 689 yaprağı seçip kaydeder → kural öğrenilmez, cari öğrenilir, seçim hatırlanır
        secilen = [{**s, "hesap_kodu": "689.01.004", "hesap_adi": "FİNANSMAN GİDER KISITLAMASI"} if s["hesap_kodu"] == "689.01.002" else s
                   for s in cevap["satirlar"]]
        s = istemci.post(f"/api/onay/{o['id']}/duzelt", json={"satirlar": secilen, "fis_tarihi": "2026-01-10", "kdv_donemi": "2026-01"}, headers=BASLIK)
        assert s.status_code == 200, s.text
        s = s.json()
        assert (s["uyarilar"], s["gec_fatura"]["hatirlanan"], s["ogrenilen"]["kural"]) == (["onceki_yil_faturasi"], {"gider": "689.01.004"}, None)
        assert s["ogrenilen"]["cari"] is not None, "cari eşlemesi geç faturada da öğrenilir"
        ikinci = _oneri(istemci, m, "ABC2025000000102")
        kodlar = [x["hesap_kodu"] for x in _onizle(istemci, ikinci["id"], "2026-02-01", "2026-02").json()["satirlar"]]
        assert "689.01.004" in kodlar, "müşavirin seçimi sonraki faturada kullanılır"
        # KDV süresi geçmiş ama 191 yerinde bırakıldı → açık uyarı (kaydı durdurmaz)
        u = istemci.post(f"/api/onay/{ikinci['id']}/onayla", json={"fis_tarihi": "2027-01-10", "kdv_donemi": "2027-01"}, headers=BASLIK).json()
        assert u["uyarilar"] == ["onceki_yil_faturasi", "sure_gecmis_kdv"]
    with psycopg.connect(bos_veritabani) as bag:
        assert bag.execute("SELECT count(*) FROM kayit_kurallari").fetchone() == (0,), "geç gelen alıştan kural adayı açılmaz"
        assert bag.execute("SELECT gec_fatura_hesaplari FROM mukellefler").fetchone() == ({"gider": "689.01.004"},)
        denetim = bag.execute("SELECT ayrinti->'uyarilar' FROM denetim_kaydi WHERE islem = 'onay_karar' ORDER BY id DESC LIMIT 1").fetchone()
        assert denetim == (["onceki_yil_faturasi", "sure_gecmis_kdv"],), "uyarı denetimde sayılır"


def test_bayrak_kapaliyken_uc_yok_ve_ogrenme_yine_atlanir(bos_veritabani: str):
    with calisan_uygulama(bos_veritabani, **BAYRAKLAR) as istemci:
        assert istemci.get("/api/oturum").json()["ozellikler"]["gec_fatura"] is False
        m = _ortam(istemci)
        o = _oneri(istemci, m, "ABC2025000000201")
        assert _onizle(istemci, o["id"], "2026-01-10", "2026-01").status_code == 404
        elle = [{**s, "hesap_kodu": "689.01.002"} if gf.rol(s["hesap_kodu"]) == "gider" else s for s in o["satirlar"]]
        assert elle != o["satirlar"]
        s = istemci.post(f"/api/onay/{o['id']}/duzelt", json={"satirlar": elle, "fis_tarihi": "2026-01-10", "kdv_donemi": "2026-01"}, headers=BASLIK).json()
        assert "gec_fatura" not in s and s["ogrenilen"]["kural"] is None, "bayrak kapalı: alan yok; elle 689 da kural olarak öğrenilmez"
        normal = _oneri(istemci, m, "ABC2025000000202")
        n = istemci.post(f"/api/onay/{normal['id']}/onayla", json={"fis_tarihi": "2025-12-22", "kdv_donemi": "2025-12"}, headers=BASLIK).json()
        assert n["ogrenilen"]["kural"] is not None, "aynı yıl faturasından kural öğrenilmeye devam eder"


@pytest.mark.parametrize("neden", ["iade_satistan"])
def test_iade_alis_sayilmaz(neden: str):
    assert gf.alis_mi({"yon": "gelen", "tur": "efatura", "nedenler": []})
    assert not gf.alis_mi({"yon": "gelen", "tur": "efatura", "nedenler": [{"kod": neden}]})
    assert not gf.alis_mi({"yon": "giden", "tur": "efatura", "nedenler": []}) and not gf.alis_mi({"yon": "gelen", "tur": "z_raporu", "nedenler": []})
