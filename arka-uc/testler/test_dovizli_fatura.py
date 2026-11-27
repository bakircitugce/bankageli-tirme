"""
Dövizli fatura (T-16): faturadaki kur (PricingExchangeRate) okunur (okunamayan oran belgeyi düşürmez, 0 olur); bayrak açıkken tutarlar
TL'ye çevrilir — cari satırı ödenecek × kur (kuruşu kuruşuna); tek oranlı faturada TL tutarlar ödenecekten geriye (K-37,
test_doviz_geriye.py), kayıt dengeli; güven orta; kur yoksa, geçersizse ya da ödenecek tutarda yuvarlama varsa öneri
yok (doviz_kur_yok); bayrak kapalıyken eskisi gibi (doviz_v1_yok); satış da dengeli; uçta kuyruk öğesi belgenin para birimini taşır.
Kırılırsa: dolar tutarı TL gibi deftere girer, kayıt dengesiz çıkar, kur farkı sessizce yutulur ya da ekranda dolar ₺ diye görünür.
"""

from __future__ import annotations

from datetime import date
from decimal import ROUND_HALF_UP, Decimal

import pytest

from efatura_fikstur import MUKELLEF_VKN, SATICI_VKN, fatura_xml
from mizan_fikstur import mizan_calisma_kitabi
from uygulama.efatura.dogrulama import dogrula
from uygulama.efatura.model import Kur
from uygulama.efatura.okuyucu import oku as fatura_oku
from uygulama.mizan.cozumle import cozumle
from uygulama.mizan.excel_okuyucu import oku as mizan_oku
from uygulama.mizan.hesap_plani import kur as plan_kur
from uygulama.oneri.motor import ETKI, Oneri, oneri_uret
from uygulama.oneri.plan_secici import Plan
from yardimci import BASLIK, calisan_uygulama

BUGUN = date(2026, 11, 4)
NACE = "46.32.01"
KURUS = Decimal("0.01")
KUR = Decimal("34.5678")
TEVKIFATLI = {"tur": "TEVKIFAT", "tevkifat": {"kod": "620", "oran": "50"}}  # örnek paketin tek dövizli faturası gibi: alış, tevkifatlı


@pytest.fixture(scope="module")
def plan() -> Plan:
    belge = mizan_oku(mizan_calisma_kitabi())
    hp = plan_kur(belge)
    return Plan.satirlardan([{"kod": h.kod, "ad": h.ad, "ust": h.ust, "yaprak": h.yaprak, "borc": h.borc, "alacak": h.alacak} for h in hp.hesaplar.values()], cozumle(belge))


def _belge(**secenekler: object) -> dict:
    """Uçtaki gibi: okunur, doğrulanır (uyarılar öneriye girer), sözlüğe çevrilir."""
    f = fatura_oku(fatura_xml(**secenekler))
    f.uyarilar = dogrula(f)
    return f.sozluk()


def _f(**secenekler: object) -> dict:
    return _belge(para_birimi="USD", **secenekler)


def _tl(deger: object) -> Decimal:
    return (Decimal(str(deger)) * KUR).quantize(KURUS, rounding=ROUND_HALF_UP)


def _kok(o: Oneri, kok: str, yon: str) -> Decimal:
    return sum((s.borc if yon == "B" else s.alacak for s in o.satirlar if s.hesap_kodu.startswith(kok)), Decimal("0"))


def test_kur_okunur_okunamayan_oran_belgeyi_dusurmez():
    f = fatura_oku(fatura_xml(para_birimi="USD", kur={"oran": "34.5678"}))
    assert f.kur == Kur("USD", "TRY", KUR, "2026-10-05")
    assert f.sozluk()["kur"] == {"kaynak_para": "USD", "hedef_para": "TRY", "oran": "34.5678", "tarih": "2026-10-05"}
    assert fatura_oku(fatura_xml(para_birimi="USD", kur={"oran": "otuz"})).kur.oran == 0  # type: ignore[union-attr]
    assert fatura_oku(fatura_xml()).kur is None


def test_dovizli_alis_tl_kaydi(plan: Plan):
    f = _f(kur={"oran": "34.5678"}, **TEVKIFATLI)
    t = f["toplamlar"]
    o = oneri_uret(f, "gelen", plan, [], NACE, "7A", False, BUGUN, doviz_acik=True)
    assert o.uygulanabilir and sum(s.borc for s in o.satirlar) == sum(s.alacak for s in o.satirlar), "kayıt dengeli"
    assert _kok(o, "320", "A") == _tl(t["odenecek"]), "çapa: cari = ödenecek × kur"
    assert (_kok(o, "191", "B"), _kok(o, "360", "A")) == (_tl(t["kdv"]), _tl(t["tevkifat"]))
    ana = _tl(t["odenecek"]) - _tl(t["kdv"]) + _tl(t["tevkifat"])
    assert sum((s.borc for s in o.satirlar if s.hesap_kodu[:3] not in ("191", "320")), Decimal("0")) == ana, "matrah farktan"
    neden = next(n for n in o.nedenler if n.kod == "doviz_kur")
    assert neden.ayrinti == {"para_birimi": "USD", "kur": "34.5678", "tarih": "2026-10-05", "doviz_tutar": t["odenecek"], "tutar": str(_tl(t["odenecek"]))}
    assert ana == _tl(t["vergiler_haric"]) and "doviz_yuvarlama" not in {n.kod for n in o.nedenler}, "fark yoksa yuvarlama nedeni yok"
    tl = oneri_uret(_belge(**TEVKIFATLI), "gelen", plan, [], NACE, "7A", False, BUGUN)
    assert tl.guven - o.guven == -ETKI["doviz_kur"] == Decimal("0.10"), "aynı fatura TL olsaydı: yalnız kur nedeni kadar düşük"


def test_doviz_toplami_tutmayan_belgede_cari_yine_odenecek_x_kur(plan: Plan):
    """Gerçek faturadaki gibi: döviz toplamları kendi içinde 1 sent tutmuyor; cari yine ödenecek × kur, TL tutarlar K-37 yoluyla kendi
    içinde tutarlı (KDV = matrah × oran), kayıt dengeli; belge doğrulaması hata verdiği için yine insana düşer."""
    f = _f(kur={"oran": "34.5678"}, boz={"PayableAmount": "15432.01"})
    t = f["toplamlar"]
    o = oneri_uret(f, "gelen", plan, [], NACE, "7A", False, BUGUN, doviz_acik=True)
    assert sum(s.borc for s in o.satirlar) == sum(s.alacak for s in o.satirlar) and _kok(o, "320", "A") == _tl(t["odenecek"])
    matrah = sum((s.borc for s in o.satirlar if s.hesap_kodu[:3] not in ("191", "320")), Decimal("0"))
    assert _kok(o, "191", "B") == (matrah * Decimal("0.20")).quantize(KURUS, rounding=ROUND_HALF_UP) or "doviz_kalan" in {n.kod for n in o.nedenler}
    assert "doviz_geriye" in {n.kod for n in o.nedenler}
    assert next(k for k in o.kontroller if k.kod == "belge_dogrulamasi").sonuc == "hata", "döviz toplamı tutmayan belge yine insana düşer"


@pytest.mark.parametrize(("secenek", "acik", "kod"), [
    ({}, True, "doviz_kur_yok"),
    ({"kur": {"oran": "34.5678", "hedef": "EUR"}}, True, "doviz_kur_yok"),
    ({"kur": {"oran": "0"}}, True, "doviz_kur_yok"),
    ({"kur": {"oran": "34.5678"}, "yuvarlama": "0.40"}, True, "doviz_kur_yok"),  # yuvarlamanın para birimi belli değil: çevrilmez
    ({"kur": {"oran": "34.5678"}}, False, "doviz_v1_yok"),  # bayrak kapalı: eskisi gibi
])
def test_kur_yoksa_ya_da_bayrak_kapaliysa_oneri_yok(plan: Plan, secenek: dict, acik: bool, kod: str):
    o = oneri_uret(_f(**secenek), "gelen", plan, [], NACE, "7A", False, BUGUN, doviz_acik=acik)
    assert (o.uygulanabilir, o.satirlar, [(n.kod, n.ayrinti) for n in o.nedenler]) == (False, [], [(kod, {"para_birimi": "USD"})])


def test_dovizli_satis_dengeli(plan: Plan):
    f = _f(kur={"oran": "34.5678"}, satici=(MUKELLEF_VKN, "Örnek Gıda Ltd."), alici=(SATICI_VKN, "Beta Ticaret A.Ş."))
    t = f["toplamlar"]
    o = oneri_uret(f, "giden", plan, [], NACE, "7A", False, BUGUN, doviz_acik=True)
    assert o.uygulanabilir and sum(s.borc for s in o.satirlar) == sum(s.alacak for s in o.satirlar)
    assert (_kok(o, "120", "B"), _kok(o, "391", "A"), _kok(o, "600", "A")) == (_tl(t["odenecek"]), _tl(t["kdv"]), _tl(t["odenecek"]) - _tl(t["kdv"]))


@pytest.mark.parametrize("acik", [True, False])
def test_uc_bayrak_ve_kuyrukta_para_birimi(bos_veritabani: str, acik: bool):
    with calisan_uygulama(bos_veritabani, mizan_ice_aktarma=True, efatura_okuma=True, kayit_onerisi=True, onay_kuyrugu=True, dovizli_oneri=acik) as istemci:
        assert istemci.get("/api/oturum").json()["ozellikler"]["dovizli_oneri"] is acik
        m = istemci.post("/api/mukellefler", json={"unvan": "Örnek Gıda Ltd.", "vkn": MUKELLEF_VKN}, headers=BASLIK).json()["id"]
        ham = {**BASLIK, "Content-Type": "application/octet-stream"}
        assert istemci.post(f"/api/mukellefler/{m}/mizan", content=mizan_calisma_kitabi(), headers={**ham, "X-Dosya-Adi": "mizan.xlsx"}).status_code == 200
        xml = fatura_xml(para_birimi="USD", kur={"oran": "34.5678"}, **TEVKIFATLI)
        belge = istemci.post(f"/api/mukellefler/{m}/belgeler", content=xml, headers={**ham, "X-Dosya-Adi": "usd.xml"}).json()["belgeler"][0]
        assert istemci.get(f"/api/mukellefler/{m}/belgeler/{belge['id']}").json()["icerik"]["kur"]["oran"] == "34.5678"
        oneri = istemci.get(f"/api/mukellefler/{m}/belgeler/{belge['id']}/oneri").json()
        kuyruk = [o for o in istemci.get("/api/onay/kuyruk").json()["oneriler"] if o["belge_id"] == belge["id"]]
        if acik:
            assert oneri["uygulanabilir"] and "doviz_kur" in [n["kod"] for n in oneri["nedenler"]]
            assert [o["para_birimi"] for o in kuyruk] == ["USD"], "ekran tutarın yanına ₺ değil belgenin para birimini yazar"
        else:
            assert not oneri["uygulanabilir"] and [n["kod"] for n in oneri["nedenler"]] == ["doviz_v1_yok"] and kuyruk == [], "eskisi gibi"
