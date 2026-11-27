"""
Hesap planı geçmiş defterle tamamlanır (T-24, K-34 b) ve plan değişince onay bekleyen öneriler yeniden üretilir (T-24 (4)).
Bakiyeli mizan (yalnız bakiyesi olan hesaplar) + geçmiş defter: defterde görülüp planda olmayan hesaplar plana "defterden" eklenir,
düzen birleşik plandan yeniden çıkar; mizan ya da defter hangi sırayla gelirse gelsin plan aynıdır; aynı defter ikinci kez bir şey
değiştirmez. Bayrak HESAP_PLANI_DEFTERDEN kapalıyken plan yalnız mizandır, gövdelerde plan alanı yok.

Kırılırsa: bakiyeli mizanla çalışan mükellefte KDV, gider ve cari hesapları eksik kalır (gerçek örnekte 351 hesabın 279'u), öneri var
olan hesaba "yeni hesap" der; ya da eski öneri, plan değiştiği hâlde eski (belki başkasına açılmış) kodu taşımaya devam eder.
"""

from __future__ import annotations

import psycopg

from defter_fikstur import ALIS, Fis, defter_xlsx
from efatura_fikstur import MUKELLEF_VKN, fatura_xml
from mizan_fikstur import mizan_ikinci_duzen
from uygulama.kimlik import vkn_kontrol_hanesi
from yardimci import BASLIK, calisan_uygulama

BAYRAKLAR = {"mizan_ice_aktarma": True, "efatura_okuma": True, "kayit_onerisi": True, "defter_ice_aktarma": True, "onay_kuyrugu": True}
# Mizanda olmayan hesaplar: 191 ve altları bakiyesi sıfır (bakiyeli mizanda listelenmez), 320.05 / 320.05.001 ve 770.03 / 770.03.001 hiç yok
GIDER = Fis("12/09/2026", [("770.03.001", "KIRTASİYE GİDERLERİ", "B", "100.00", "FT KRT2026000000007 12/09 KAĞIT"),
                           ("191.01.020", "%20 İndirilecek KDV", "B", "20.00", "FT KRT2026000000007 12/09 KAĞIT"),
                           ("320.05.001", "KARTAL KIRTASİYE", "A", "120.00", "FT KRT2026000000007 12/09 KARTAL KIRTASIYE")],
            aciklama="KARTAL KIRTASİYE")
DEFTERDEN = {"191", "191.01", "191.01.020", "320.05", "320.05.001", "770.03", "770.03.001"}  # ana ve ara hesaplar da (defterde adlarıyla)


def _baslik(ad: str) -> dict[str, str]:
    return {**BASLIK, "Content-Type": "application/octet-stream", "X-Dosya-Adi": ad}


def _mukellef(istemci) -> str:
    return istemci.post("/api/mukellefler", json={"unvan": "Örnek Gıda Ltd.", "vkn": MUKELLEF_VKN}, headers=BASLIK).json()["id"]


def _mizan(istemci, m: str, **secenekler: object) -> dict:
    cevap = istemci.post(f"/api/mukellefler/{m}/mizan", content=mizan_ikinci_duzen(**secenekler), headers=_baslik("mizan.xlsx"))  # type: ignore[arg-type]
    assert cevap.status_code == 200, cevap.text
    return cevap.json()


def _defter(istemci, m: str, fisler: list[Fis]) -> dict:
    cevap = istemci.post(f"/api/mukellefler/{m}/defter", content=defter_xlsx(fisler), headers=_baslik("defter.xlsx"))
    assert cevap.status_code == 200, cevap.text
    return cevap.json()


def _plan(istemci, m: str) -> dict[str, str | None]:
    """kod → kaynak (bayrak kapalıyken gövdede kaynak yok: None)."""
    return {h["kod"]: h.get("kaynak") for h in istemci.get(f"/api/mukellefler/{m}/hesaplar").json()["hesaplar"]}


def test_bayrak_kapaliyken_plan_yalniz_mizan(bos_veritabani: str):
    with calisan_uygulama(bos_veritabani, **BAYRAKLAR) as istemci:
        m = _mukellef(istemci)
        mizan = _mizan(istemci, m, yalniz_bakiyeli=True)
        assert mizan["yalniz_bakiyeli"] is True and "defterden" not in mizan, "bayrak kapalıyken gövdede plan alanı yok (kural 8)"
        once = _plan(istemci, m)
        defter = _defter(istemci, m, [GIDER])
        assert "plan" not in defter
        sonra = _plan(istemci, m)
        assert sonra == once and set(sonra.values()) == {None} and not DEFTERDEN & set(sonra), "plan değişmez, kaynak gövdede yok"
        with psycopg.connect(bos_veritabani) as bag:  # defterin hesapları yine yazılır: bayrak sonra açılınca defteri yeniden yüklemek gerekmesin
            assert {k for (k,) in bag.execute("SELECT kod FROM defter_hesaplari")} >= DEFTERDEN


def test_plan_defterle_tamamlanir_duzen_yeniden_cikar_sira_fark_etmez(bos_veritabani: str):
    with calisan_uygulama(bos_veritabani, hesap_plani_defterden=True, **BAYRAKLAR) as istemci:
        m = _mukellef(istemci)
        mizan = _mizan(istemci, m, yalniz_bakiyeli=True)
        assert (mizan["yalniz_bakiyeli"], mizan["defterden"]) == (True, 0), "henüz defter yok"
        defter = _defter(istemci, m, [GIDER])
        assert defter["plan"]["mizan_var"] is True and defter["plan"]["defterden"] == len(DEFTERDEN)
        assert defter["plan"]["kokler"] == {"191": 3, "320": 2, "770": 2}
        plan = _plan(istemci, m)
        assert {k for k, v in plan.items() if v == "defter"} == DEFTERDEN and plan["320.03.001"] == "mizan"
        duzen = istemci.get(f"/api/mukellefler/{m}/duzen").json()["cozum"]
        assert duzen["defterden"]["hesap"] == len(DEFTERDEN)
        assert "191.01.020" in {k["kod"] for k in duzen["kdv"]}, "düzen birleşik plandan: defterden gelen KDV hesabı KDV düzeninde"
        assert "yalniz_bakiyeli_mizan" in duzen["bulgu_sayilari"], "dosyanın kendi bulgusu (yapı) kalır"
        with psycopg.connect(bos_veritabani) as bag:
            borc = bag.execute("SELECT borc, alacak FROM mukellef_hesaplari WHERE kod = '770.03.001'").fetchone()
        assert tuple(map(str, borc)) == ("0.00", "0.00"), "defterden gelen hesabın tutarı yok (tutarlar mizana ait)"
        # Aynı defter ikinci kez: plan değişmez, öneri yenilenmez
        tekrar = _defter(istemci, m, [GIDER])
        assert (tekrar["mukerrer"], tekrar["plan"]["defterden"], tekrar["yenilenen_oneri"]) == (True, len(DEFTERDEN), 0)
        # Mizan yeniden yüklenince defter hesapları yine plana girer
        assert _mizan(istemci, m, yalniz_bakiyeli=True)["defterden"] == len(DEFTERDEN)
        assert _plan(istemci, m) == plan
        # Sıra tersine: önce defter, sonra mizan — aynı plan
        m2 = istemci.post("/api/mukellefler", json={"unvan": "İkinci Ltd.", "vkn": "987654321" + vkn_kontrol_hanesi("987654321")}, headers=BASLIK)
        assert m2.status_code == 201, m2.text
        m2_id = m2.json()["id"]
        assert _defter(istemci, m2_id, [GIDER])["plan"] == {"mizan_var": False, "defterden": 0, "kokler": {}}, "mizan yokken plan kurulmaz"
        assert _mizan(istemci, m2_id, yalniz_bakiyeli=True)["defterden"] == len(DEFTERDEN)
        assert _plan(istemci, m2_id) == plan


def test_bekleyen_oneri_yenilenir_ertelenen_ertelenmis_kalir(bos_veritabani: str):
    with calisan_uygulama(bos_veritabani, hesap_plani_defterden=True, **BAYRAKLAR) as istemci:
        m = _mukellef(istemci)
        _mizan(istemci, m, yalniz_bakiyeli=True)
        yukleme = istemci.post(f"/api/mukellefler/{m}/belgeler", content=fatura_xml(), headers=_baslik("fatura.xml")).json()
        belge_id = yukleme["belgeler"][0]["id"]
        oneri = istemci.get(f"/api/mukellefler/{m}/belgeler/{belge_id}/oneri").json()
        assert "cari_yeni" in [n["kod"] for n in oneri["nedenler"]], "defter yokken satıcı tanınmaz"
        o_id = istemci.get("/api/onay/kuyruk").json()["oneriler"][0]["id"]
        assert istemci.post(f"/api/onay/{o_id}/ertele", headers=BASLIK).status_code == 200
        # Defter yüklenir: satıcının carisi geçmişten öğrenilir → bekleyen öneri yeniden üretilir
        defter = _defter(istemci, m, [ALIS, GIDER])
        assert defter["yenilenen_oneri"] == 1
        yeni = istemci.get(f"/api/mukellefler/{m}/belgeler/{belge_id}/oneri").json()
        cari = next(s["hesap_kodu"] for s in yeni["satirlar"] if s["hesap_kodu"].startswith("320"))
        assert cari == "320.03.001" and "cari_gecmis" in [n["kod"] for n in yeni["nedenler"]]
        kuyruk = istemci.get("/api/onay/kuyruk").json()["oneriler"]
        assert kuyruk[0]["ertelendi"] is not None, "müşavirin 'sonra' kararı plan değişince kaybolmaz"
        assert _defter(istemci, m, [ALIS, GIDER])["yenilenen_oneri"] == 0, "aynı defter ikinci kez: öğrenilen değişmedi, öneri yenilenmez"
        # Mizan yeniden yüklenince de yenilenir; denetim kaydında sayı
        assert _mizan(istemci, m, yalniz_bakiyeli=True)["yenilenen_oneri"] == 1
        with psycopg.connect(bos_veritabani) as bag:
            ayrinti = bag.execute("SELECT ayrinti FROM denetim_kaydi WHERE islem = 'mizan_yukle' ORDER BY id DESC LIMIT 1").fetchone()[0]
        assert (ayrinti["yenilenen_oneri"], ayrinti["yalniz_bakiyeli"], ayrinti["defterden"]) == (1, True, len(DEFTERDEN))
        # Onaylanan öneriye dokunulmaz
        assert istemci.post(f"/api/onay/{o_id}/onayla", headers=BASLIK).status_code == 200
        assert _mizan(istemci, m, yalniz_bakiyeli=True)["yenilenen_oneri"] == 0
        assert istemci.get(f"/api/mukellefler/{m}/belgeler/{belge_id}/oneri").json()["durum"] == "onaylandi"


def test_tutmayan_fisin_hesabi_plana_girmez_eski_yukleme_tamamlanir(bos_veritabani: str):
    """Tutmayan fiş öğrenmeye alınmaz (T-20 ile aynı kural); T-24'ten önce yüklenmiş defter yeniden yüklenince (mükerrer) hesapları yazılır
    ve plan tamamlanır. Kırılırsa: bozuk fişteki yanlış kod plana girer; ya da eski yüklemeli mükellefte plan hiç tamamlanmaz."""
    bozuk = Fis("26/09/2026", [("320.09.009", "SAHTE", "A", "10.00", "FT X 26/09 BOZUK CARI"), ("770.01.001", "GİDER", "B", "10.00", "")], toplam_farki="5.00")
    with calisan_uygulama(bos_veritabani, hesap_plani_defterden=True, **BAYRAKLAR) as istemci:
        m = _mukellef(istemci)
        _mizan(istemci, m, yalniz_bakiyeli=True)
        sonuc = _defter(istemci, m, [GIDER, bozuk])
        assert sonuc["tutmayan_fis"] == 1 and sonuc["plan"]["defterden"] == len(DEFTERDEN)
        assert not {"320.09", "320.09.009"} & set(_plan(istemci, m)), "tutmayan fişin hesabı plana girmez"
        with psycopg.connect(bos_veritabani) as bag:  # T-24'ten önceki yükleme gibi: defterin hesapları yok, plan yalnız mizan
            bag.execute("DELETE FROM defter_hesaplari")
            bag.execute("DELETE FROM mukellef_hesaplari WHERE kaynak = 'defter'")
        assert not DEFTERDEN & set(_plan(istemci, m))
        tekrar = _defter(istemci, m, [GIDER, bozuk])
        assert (tekrar["mukerrer"], tekrar["plan"]["defterden"]) == (True, len(DEFTERDEN)), "mükerrer yükleme hesapları tamamlar"
        assert {k for k, v in _plan(istemci, m).items() if v == "defter"} == DEFTERDEN
