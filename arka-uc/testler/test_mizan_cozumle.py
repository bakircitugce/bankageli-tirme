"""
Mizan çözümlemesi: yapı, toplamlar, düzen, bankalar, bulgular. Kırılırsa: Constat mükellefin düzenini yanlış öğrenir
(yanlış genişlikte cari açar, KDV'yi yanlış alt koda yazar) ya da tutarsızlıkları sessizce geçer.
"""

from __future__ import annotations

import json

import pytest

from uygulama.mizan.cozumle import cozumle
from uygulama.mizan.excel_okuyucu import oku
from mizan_fikstur import mizan_calisma_kitabi, mizan_ikinci_duzen


@pytest.fixture(scope="module")
def sonuc() -> dict:
    return cozumle(oku(mizan_calisma_kitabi()))


def _bulgular(sonuc: dict, kod: str) -> list[dict]:
    return [b for b in sonuc["bulgular"] if b["kod"] == kod]


def test_json_uyumlu_ve_tutarlar_metin(sonuc: dict):
    json.dumps(sonuc)
    assert sonuc["toplamlar"]["borc"] == sonuc["toplamlar"]["alacak"]
    assert isinstance(sonuc["toplamlar"]["borc"], str) and sonuc["baslangic"] == "2026-01-01"


def test_mizan_tutuyor_ve_yollar_tutarli(sonuc: dict):
    assert sonuc["toplamlar"]["tutuyor"] is True and sonuc["toplamlar"]["fark"] == "0.00"
    assert sonuc["toplamlar"]["yollar_tutarli"] is True
    assert _bulgular(sonuc, "mizan_tutmuyor") == [] and _bulgular(sonuc, "toplamlar_tutarsiz") == []


def test_kademeler(sonuc: dict):
    k = sonuc["kademeler"]
    assert k["sinif"] == 6 and k["hesap"] >= 15 and k["alt1"] >= 17 and k["alt2"] >= 31
    assert sonuc["yaprak_sayisi"] == k["alt2"]


def test_kirik_numaralandirma_yakalanir(sonuc: dict):
    kayit = next(n for n in sonuc["numaralandirma"] if n["ust"] == "120.01")
    assert kayit["kirik"] is True and kayit["genislikler"] == [4, 5] and kayit["adet"] == 10
    bulgu = _bulgular(sonuc, "numaralandirma_kirik")
    assert len(bulgu) == 1 and bulgu[0]["hesap"] == "120.01" and bulgu[0]["ayrinti"]["ornekler"] == ["0001", "00010"]


def test_cari_harf_gruplamasi(sonuc: dict):
    assert sonuc["cari_gruplama"]["120"] == {"gruplama": "harf", "grup_sayisi": 2, "cari_sayisi": 11}
    assert sonuc["cari_gruplama"]["320"]["gruplama"] == "harf" and sonuc["cari_gruplama"]["320"]["cari_sayisi"] == 3


def test_kdv_alt_kod_duzeni(sonuc: dict):
    oranlar = {k["kod"]: k["oran"] for k in sonuc["kdv"]}
    assert oranlar["191.01.001"] == 1 and oranlar["191.01.010"] == 10 and oranlar["191.01.020"] == 20
    assert _bulgular(sonuc, "kdv_orani_uyumsuz")[0]["hesap"] == "391.01.020"
    assert _bulgular(sonuc, "kdv_orani_okunamadi")[0]["hesap"] == "191.18.001"


def test_satislarda_ikili_duzen(sonuc: dict):
    bulgu = _bulgular(sonuc, "ikili_duzen")
    assert len(bulgu) == 1 and bulgu[0]["ayrinti"] == {"oran": 1, "gruplar": ["600.01", "600.99"]}


def test_maliyet_secenegi_ve_giderler(sonuc: dict):
    assert sonuc["maliyet_secenegi"] == "7A"
    kodlar = {g["kod"] for g in sonuc["giderler"]}
    assert {"770.01.001", "770.02.001", "760.01.005"} <= kodlar and "761.01.001" not in kodlar


def test_bankalar_iban_ve_bulgular(sonuc: dict):
    bankalar = {b["kod"]: b for b in sonuc["bankalar"]}
    assert len(bankalar) == 5
    assert bankalar["102.01.001"]["banka"] == "Ziraat Bankası" and bankalar["102.01.001"]["iban_gecerli"] is True
    assert bankalar["102.01.003"]["iban_maskeli"] is True and bankalar["102.01.003"]["banka"] == "Halkbank"
    assert bankalar["102.01.004"]["banka_ad"] == "VakıfBank" and bankalar["102.01.004"]["banka_iban"] == "İş Bankası"
    assert _bulgular(sonuc, "banka_adi_iban_uyusmuyor")[0]["hesap"] == "102.01.004"
    assert _bulgular(sonuc, "iban_maskeli")[0]["hesap"] == "102.01.003"
    assert {b["hesap"] for b in _bulgular(sonuc, "uyuyan_hesap")} == {"102.01.003", "102.01.005"}


def test_pos_bakiyesi_bilgisi(sonuc: dict):
    assert sonuc["pos"][0]["pos"] is True and sonuc["pos"][0]["borc_bakiyesi"] == "30000.00"
    assert _bulgular(sonuc, "pos_bakiyesi")[0]["hesap"] == "108.01.001"


def test_bulgu_sayilari_ve_siralama(sonuc: dict):
    sayilar = sonuc["bulgu_sayilari"]
    assert sayilar["numaralandirma_kirik"] == 1 and sayilar["ikili_duzen"] == 1 and sayilar["uyuyan_hesap"] == 2
    seviyeler = [b["seviye"] for b in sonuc["bulgular"]]
    assert seviyeler == sorted(seviyeler, key={"hata": 0, "uyari": 1, "bilgi": 2}.get)


def test_tutmayan_mizan_hata_bulgusu():
    yapraklar = [("100.01.001", "KASA", "100,00", "0,00"), ("600.01.001", "SATIŞ %1", "0,00", "90,00")]
    s = cozumle(oku(mizan_calisma_kitabi(yapraklar=yapraklar, dengele=False, toplam_satiri=False)))
    assert s["toplamlar"]["tutuyor"] is False and s["toplamlar"]["fark"] == "10.00"
    assert s["bulgular"][0]["kod"] == "mizan_tutmuyor" and s["bulgular"][0]["seviye"] == "hata"


def test_yalniz_bakiyeli_mizan_nedeni_ve_caresiyle():
    """K-34 a (T-24): yalnız bakiyesi olan hesapları taşıyan mizan "toplamlar tutarsız" değil, nedeni ve çaresiyle tek uyarı verir;
    aynı firmanın açık mizanında uyarı yok. Kırılırsa: müşavir mizanın neden eksik olduğunu bilmez (gerçek örnekte defterin kullandığı
    351 hesabın 279'u bakiyeli mizanda yoktu; yalnız bu mizanla cari önerisinin %23'ü doğru) ya da tam mizana yanlış uyarı çıkar."""
    bakiyeli = cozumle(oku(mizan_ikinci_duzen(yalniz_bakiyeli=True)))
    acik = cozumle(oku(mizan_ikinci_duzen()))
    tb, ta = bakiyeli["toplamlar"], acik["toplamlar"]
    assert (tb["yalniz_bakiyeli"], tb["tutuyor"], tb["hareketi_tutmayan_ust"] > 0, tb["bakiyesi_tutmayan_ust"]) == (True, True, True, 0)
    assert [b["kod"] for b in bakiyeli["bulgular"] if b["kod"] in ("yalniz_bakiyeli_mizan", "toplamlar_tutarsiz", "alt_hesaplar_tutmuyor")] == [
        "yalniz_bakiyeli_mizan"], "nedeni söyleyen tek uyarı; 'toplamlar tutarsız' ve 'alt hesaplar tutmuyor' onun yerine çıkmaz"
    assert (ta["yalniz_bakiyeli"], ta["yollar_tutarli"], ta["hareketi_tutmayan_ust"], ta["bakiyesi_tutmayan_ust"]) == (False, True, 0, 0)
    assert not {"yalniz_bakiyeli_mizan", "alt_hesaplar_tutmuyor", "toplamlar_tutarsiz"} & set(acik["bulgu_sayilari"])
    assert bakiyeli["kayit_sayisi"] < acik["kayit_sayisi"]


def test_bakiyesi_olan_hesap_eksikse_alt_hesaplar_tutmuyor():
    """Bakiyesi olan bir hesap dökümde yoksa (bozuk ya da süzülmüş döküm) mizan "yalnız bakiyeli" sayılmaz ve sessiz de geçmez. Eskiden
    üst hesaplar yazıldığı için sınıf ve 3 haneli toplamlar yine tutuyor, hiçbir bulgu çıkmıyordu. Kırılırsa: eksik cari ya da banka
    hesabıyla kurulan plan sessizce kabul edilir."""
    s = cozumle(oku(mizan_ikinci_duzen(atla=("120.01.0002",))))
    assert (s["toplamlar"]["yollar_tutarli"], s["toplamlar"]["yalniz_bakiyeli"]) == (True, False)
    bulgu = next(b for b in s["bulgular"] if b["kod"] == "alt_hesaplar_tutmuyor")
    assert bulgu["seviye"] == "uyari" and bulgu["ayrinti"]["ornekler"] == ["120.01"] and bulgu["ayrinti"]["bakiye"] == 1
    # Bakiyesi sıfır bir yaprak eksik ama başka sıfır bakiyeli yapraklar listede: döküm süzülmüş, "yalnız bakiyeli" değil
    s2 = cozumle(oku(mizan_ikinci_duzen(atla=("191.01.001",))))
    assert (s2["toplamlar"]["yalniz_bakiyeli"], s2["toplamlar"]["hareketi_tutmayan_ust"] > 0, s2["toplamlar"]["bakiyesi_tutmayan_ust"]) == (False, True, 0)
    assert "alt_hesaplar_tutmuyor" in s2["bulgu_sayilari"] and "yalniz_bakiyeli_mizan" not in s2["bulgu_sayilari"]
    # Bakiyeli mizanda ayrıca bakiyesi olan bir hesap da eksikse: net bakiye tutmaz, "yalnız bakiyeli" denmez (eksik hesap uyarısı)
    s3 = cozumle(oku(mizan_ikinci_duzen(yalniz_bakiyeli=True, atla=("120.01.0002",))))
    assert (s3["toplamlar"]["yalniz_bakiyeli"], s3["toplamlar"]["bakiyesi_tutmayan_ust"] > 0) == (False, True)
    assert "alt_hesaplar_tutmuyor" in s3["bulgu_sayilari"] and "yalniz_bakiyeli_mizan" not in s3["bulgu_sayilari"]
