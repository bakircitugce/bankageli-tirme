"""
Dövizli fatura, K-37 ve kur girişi (T-16 b, T-16 c): tek KDV oranlı faturada TL tutarlar ödenecekten geriye kurulur (cari = ödenecek ×
kur; matrah = cari ÷ (1 + oran × (1 − tevkifat oranı)); KDV = matrah × oran; tevkifat = KDV × tevkifat oranı; kalan kuruş matraha);
çok oranlı, KDV dışı vergili, iskontolu ya da kısmi tevkifatlı faturada eski yol (her tutar × kur, matrah farktan) ve nedeni; eski yolda
tevkifat satırları da TL'ye çevrilir. Faturada kur yoksa müşavirin girdiği kur kullanılır (uç; denetim kaydı; faturanın kuru varsa,
TL belgede, onaylı kayıtta ya da bayrak kapalıyken reddedilir).
Kırılırsa: TL'de KDV ≠ matrah × oran ve tevkifat ≠ KDV × oran (büronun fişiyle kuruş farkı; gerçek örnekte eski yol KDV'de +4, tevkifatta
−22 kuruş şaşıyordu); dövizli tevkifat satırı döviz tutarıyla kalır; kur girilemeyen dövizli fatura hiç önerilmez.
"""

from __future__ import annotations

from datetime import date
from decimal import ROUND_HALF_UP, Decimal

import psycopg
import pytest

from efatura_fikstur import MUKELLEF_VKN, fatura_xml
from uygulama.efatura.dogrulama import dogrula
from uygulama.efatura.okuyucu import oku as fatura_oku
from uygulama.oneri import doviz
from uygulama.oneri.motor import Oneri, oneri_uret
from uygulama.oneri.servis import elle_kurla
from yardimci import BASLIK, calisan_uygulama

BUGUN = date(2026, 11, 21)
KUR = Decimal("34.5678")
K = Decimal("0.01")
KALEM = [{"ad": "Yazılım geliştirme", "miktar": "3", "birim": "C62", "fiyat": "1234.57", "kdv": "20"}]
TEVKIFATLI = {"tur": "TEVKIFAT", "tevkifat": {"kod": "620", "oran": "50"}}


def _y(d: Decimal) -> Decimal:
    return d.quantize(K, rounding=ROUND_HALF_UP)


def _f(**secenekler: object) -> dict:
    f = fatura_oku(fatura_xml(para_birimi="USD", **{"kur": {"oran": str(KUR)}, "kalemler": KALEM, **secenekler}))
    f.uyarilar = dogrula(f)
    return f.sozluk()


def _kok(o: Oneri, kok: str, yon: str) -> Decimal:
    return sum((s.borc if yon == "B" else s.alacak for s in o.satirlar if s.hesap_kodu.startswith(kok)), Decimal("0"))


def _nedenler(o: Oneri) -> dict[str, dict]:
    return {n.kod: n.ayrinti for n in o.nedenler}


def test_tek_oranli_tevkifatli_alis_odenecekten_geriye_tutarli():
    f = _f(**TEVKIFATLI)
    t = f["toplamlar"]
    o = oneri_uret(f, "gelen", None, [], "46.39.03", "7A", False, BUGUN, doviz_acik=True)
    cari, kdv, tev = _kok(o, "320", "A"), _kok(o, "191", "B"), _kok(o, "360", "A")
    matrah = sum((s.borc for s in o.satirlar if s.hesap_kodu[:3] not in ("191", "320")), Decimal("0"))
    assert cari == _y(Decimal(t["odenecek"]) * KUR), "çapa: cari = ödenecek × kur"
    assert matrah + kdv == cari + tev, "kayıt dengeli"
    assert "doviz_geriye" in _nedenler(o)
    # K-37 formülü bağımsız hesapla: matrah = cari ÷ (1 + 0,20 × (1 − 0,5)); KDV = matrah × 0,20; tevkifat = KDV × 0,5; kalan matraha
    b_matrah = _y(cari / (1 + Decimal("0.20") * (1 - Decimal("0.5"))))
    b_kdv = _y(b_matrah * Decimal("0.20"))
    b_tev = _y(b_kdv * Decimal("0.5"))
    b_kalan = cari - (b_matrah + b_kdv - b_tev)
    assert (kdv, tev, matrah) == (b_kdv, b_tev, b_matrah + b_kalan), "TL tutarlar K-37 formülüyle"
    assert abs(b_kalan) <= Decimal("0.02") and (("doviz_kalan" in _nedenler(o)) == (b_kalan != 0)), "kalan kuruş yalnız kuruş; varsa nedeni"
    eski_kdv, eski_tev = _y(Decimal(t["kdv"]) * KUR), _y(Decimal(t["tevkifat"]) * KUR)
    assert (kdv, tev) != (eski_kdv, eski_tev), "bu örnekte eski yol (her tutar × kur) başka sonuç verir: test gerçekten ayırt ediyor"


def test_satis_da_geriye():
    f = _f(satici=(MUKELLEF_VKN, "Örnek Gıda Ltd."), alici=("1234567890", "Beta A.Ş."))
    o = oneri_uret(f, "giden", None, [], "46.39.03", "7A", False, BUGUN, doviz_acik=True)
    cari, kdv, satis = _kok(o, "120", "B"), _kok(o, "391", "A"), _kok(o, "600", "A")
    assert cari == kdv + satis and kdv == _y(satis * Decimal("0.20")) and "doviz_geriye" in _nedenler(o)


@pytest.mark.parametrize(("secenek", "engel"), [
    ({"kalemler": [*KALEM, {"ad": "Kitap", "miktar": "1", "birim": "C62", "fiyat": "100.33", "kdv": "10"}]}, "cok_oran"),
    ({"iskonto": "10.00"}, "iskonto"),
    ({"diger_vergiler": [{"kod": "4081", "oran": "10", "matrah": "3703.71", "tutar": "370.37", "ad": "ÖİV"}]}, "diger_vergi"),
    ({**TEVKIFATLI, "kalemler": [*KALEM, {"ad": "Kargo", "miktar": "1", "birim": "C62", "fiyat": "50.00", "kdv": "20", "tevkifatsiz": "1"}]}, "kismi_tevkifat"),
])
def test_k37_yetmezse_eski_yol_ve_nedeni(secenek: dict, engel: str):
    f = _f(**secenek)
    o = oneri_uret(f, "gelen", None, [], "46.39.03", "7A", False, BUGUN, doviz_acik=True)
    n = _nedenler(o)
    assert "doviz_geriye" not in n and n["doviz_tutar_tutar"] == {"engel": engel}
    assert sum(s.borc for s in o.satirlar) == sum(s.alacak for s in o.satirlar) and _kok(o, "320", "A") == _y(Decimal(f["toplamlar"]["odenecek"]) * KUR)
    assert _kok(o, "191", "B") == sum((_y(Decimal(v["tutar"]) * KUR) for v in f["vergiler"] if v["tur_kodu"] == "0015"), Decimal("0")), "KDV × kur"


def test_eski_yolda_tevkifat_satirlari_da_tl():
    f = _f(**{**TEVKIFATLI, "kalemler": [*KALEM, {"ad": "Kitap", "miktar": "1", "birim": "C62", "fiyat": "100.33", "kdv": "10"}]})
    c = doviz.tl_cevir(f)
    assert c is not None and not c.geriye and c.engel == "cok_oran"
    tl = c.fatura
    asil = f["tevkifatlar"][0]
    tv = tl["tevkifatlar"][0]  # type: ignore[index]
    assert (tv["matrah"], tv["tutar"]) == (str(_y(Decimal(asil["matrah"]) * KUR)), str(_y(Decimal(asil["tutar"]) * KUR))), "tevkifat satırı TL"
    assert sum((Decimal(x["tutar"]) for x in tl["tevkifatlar"]), Decimal("0")) == Decimal(tl["toplamlar"]["tevkifat"])  # type: ignore[index]


def test_elle_kur_yalniz_kur_yoksa_ve_nedeniyle():
    kursuz = _f(kur=None)
    assert elle_kurla(kursuz, None) is kursuz
    elle = elle_kurla(kursuz, {"oran": "34.5678", "tarih": "2026-11-20"})
    assert elle["kur"] == {"kaynak_para": "USD", "hedef_para": "TRY", "oran": "34.5678", "tarih": "2026-11-20", "elle": True}
    o = oneri_uret(elle, "gelen", None, [], "46.39.03", "7A", False, BUGUN, doviz_acik=True)
    assert o.uygulanabilir and _nedenler(o)["doviz_kur_elle"] == {"para_birimi": "USD", "kur": "34.5678", "tarih": "2026-11-20"}
    kurlu = _f()
    assert elle_kurla(kurlu, {"oran": "99"})["kur"]["oran"] == str(KUR), "faturanın kuru varsa müşavirin kuru kullanılmaz"


def test_kur_ucu(bos_veritabani: str):
    ham = {**BASLIK, "Content-Type": "application/octet-stream"}
    with calisan_uygulama(bos_veritabani, efatura_okuma=True, kayit_onerisi=True, onay_kuyrugu=True, dovizli_oneri=True) as istemci:
        m = istemci.post("/api/mukellefler", json={"unvan": "Örnek Gıda Ltd.", "vkn": MUKELLEF_VKN}, headers=BASLIK).json()["id"]

        def yukle(xml: bytes, ad: str) -> str:
            return istemci.post(f"/api/mukellefler/{m}/belgeler", content=xml, headers={**ham, "X-Dosya-Adi": ad}).json()["belgeler"][0]["id"]

        kursuz = yukle(fatura_xml(numara="USD2026000000001", para_birimi="USD", kalemler=KALEM), "u1.xml")
        kurlu = yukle(fatura_xml(numara="USD2026000000002", para_birimi="USD", kur={"oran": "34.5678"}, kalemler=KALEM), "u2.xml")
        tl = yukle(fatura_xml(numara="TRY2026000000003", kalemler=KALEM), "t.xml")
        yol = f"/api/mukellefler/{m}/belgeler/{{}}/kur"
        assert not istemci.get(f"/api/mukellefler/{m}/belgeler/{kursuz}/oneri").json()["uygulanabilir"], "kur yok: öneri yok"
        assert istemci.post(yol.format(kurlu), json={"oran": "35"}, headers=BASLIK).json()["kod"] == "kur_var"
        assert istemci.post(yol.format(tl), json={"oran": "35"}, headers=BASLIK).json()["kod"] == "doviz_degil"
        for bozuk in ("0", "-1", "abc", "1.1234567"):
            c = istemci.post(yol.format(kursuz), json={"oran": bozuk}, headers=BASLIK)
            assert (c.status_code, c.json()["kod"], c.json()["alan"]) == (400, "kur_gecersiz", "oran"), bozuk
        cevap = istemci.post(yol.format(kursuz), json={"oran": "34,5678", "tarih": "2026-10-04"}, headers=BASLIK)
        assert cevap.status_code == 200, cevap.text
        o = cevap.json()
        assert o["uygulanabilir"] and "doviz_kur_elle" in [n["kod"] for n in o["nedenler"]]
        yeniden = istemci.post(f"/api/mukellefler/{m}/belgeler/{kursuz}/oneri", headers=BASLIK).json()
        assert yeniden["uygulanabilir"], "müşavirin kuru saklanır: yeniden üretilen öneri de o kurla"
        with psycopg.connect(bos_veritabani) as bag:
            ayrinti = bag.execute("SELECT ayrinti FROM denetim_kaydi WHERE islem = 'belge_kur'").fetchone()[0]
            assert (ayrinti["oran"], ayrinti["tarih"], ayrinti["uygulanabilir"]) == ("34.5678", "2026-10-04", True)
    with calisan_uygulama(bos_veritabani, efatura_okuma=True, kayit_onerisi=True, dovizli_oneri=False) as istemci:
        assert istemci.post(f"/api/mukellefler/{m}/belgeler/{kursuz}/kur", json={"oran": "35"}, headers=BASLIK).status_code == 404
