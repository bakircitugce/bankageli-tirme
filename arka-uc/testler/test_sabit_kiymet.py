"""
Sabit kıymet değerlendirmesi (T-29; K-49): demirbaşta yıl sınırının (VUK 313; ayar) altı gider ("doğrudan gider yazılabilir", 770'in
"gider yazılabilen küçük demirbaşlar" yaprağı), üstü sabit kıymet; birim altında toplam üstündeyse sabit kıymet ama "takım mı?" notu;
yılın sınırı ayarda yoksa tutar kontrolü yapılmaz; makine ve taşıtta alt sınır yok; sabit kıymet önerisi en çok orta güven, ayrıntısında
üç soru ve cevaba göre hesaplar; resmî listeden faydalı ömür. Bayrak kapalıyken (sınırlar None) demirbaş eskisi gibi.
Kırılırsa: 300 TL'lik sandalye sabit kıymete gider (amortisman yükü) ya da 30.000 TL'lik bilgisayar gidere; sınırı olmayan yıl için
uydurma sınır kullanılır; sabit kıymet yüksek güvenle soru sorulmadan geçer.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal

import pytest

from efatura_fikstur import fatura_xml
from uygulama.ayarlar import AyarEksik, ayarlari_oku
from uygulama.efatura.okuyucu import oku as fatura_oku
from uygulama.oneri.motor import ETKI, Oneri, oneri_uret
from uygulama.oneri.plan_secici import Plan
from uygulama.oneri.sektor import sektor_kur

BUGUN = date(2026, 11, 21)
SINIRLAR = {2026: Decimal("12000")}
_HESAPLAR = [("253", "TESİS MAKİNE VE CİHAZLAR"), ("253.01", "TESİS MAKİNE VE CİHAZLAR"), ("253.01.001", "MAKİNELER"),
             ("254", "TAŞITLAR"), ("254.01", "TAŞITLAR"), ("254.01.001", "TAŞITLAR"),
             ("255", "DEMİRBAŞLAR"), ("255.01", "DEMİRBAŞLAR"), ("255.01.001", "BÜRO DEMİRBAŞLARI"),
             ("258", "YAPILMAKTA OLAN YATIRIMLAR"), ("258.01", "YAPILMAKTA OLAN YATIRIMLAR"), ("258.01.001", "YAPILMAKTA OLAN YATIRIMLAR"),
             ("153", "TİCARİ MALLAR"), ("153.01", "TİCARİ MALLAR"), ("153.01.001", "TİCARİ MALLAR"),
             ("770", "GENEL YÖNETİM GİDERLERİ"), ("770.01", "GENEL YÖNETİM GİDERLERİ"), ("770.01.001", "GENEL YÖNETİM GİDERLERİ"),
             ("770.01.004", "GİDER YAZILABİLEN KÜÇÜK DEMİRBAŞLAR"), ("770.01.003", "BAKIM ONARIM GİDERLERİ")]


def _plan(cikar: tuple[str, ...] = ()) -> Plan:
    satirlar = [{"kod": k, "ad": a, "ust": k.rsplit(".", 1)[0] if "." in k else None, "yaprak": k.count(".") == 2,
                 "borc": Decimal("100"), "alacak": Decimal("0")} for k, a in _HESAPLAR if k not in cikar]
    return Plan.satirlardan(satirlar, {"giderler": [{"kod": "770.01.003", "ad": "BAKIM ONARIM GİDERLERİ"}]})


def _oneri(ad: str, miktar: str, fiyat: str, *, tarih: str = "2026-10-05", sinirlar=SINIRLAR, plan: Plan | None = None,
           nace: str = "46.32.01", sektor=None) -> Oneri:
    f = fatura_oku(fatura_xml(tarih=tarih, kalemler=[{"ad": ad, "miktar": miktar, "birim": "C62", "fiyat": fiyat, "kdv": "20"}])).sozluk()
    return oneri_uret(f, "gelen", plan or _plan(), [], nace, "7A", False, BUGUN, sektor=sektor, sabit_kiymet_sinirlari=sinirlar)  # type: ignore[arg-type]


def _ana(o: Oneri) -> str:
    ana = [s.hesap_kodu for s in o.satirlar if s.borc > 0 and not s.hesap_kodu.startswith(("191", "320"))]
    assert len(ana) == 1, ana
    return ana[0]


def _neden(o: Oneri) -> tuple[str, dict[str, object]] | None:
    kodlar = ("sabit_kiymet", "sabit_kiymet_takim", "sabit_kiymet_sinir_yok", "demirbas_gider", "demirbas_gider_hesap_yok")
    return next(((n.kod, n.ayrinti) for n in o.nedenler if n.kod in kodlar), None)


def test_sinirin_altindaki_demirbas_gider_yazilabilir():
    o = _oneri("Sandalye", "2", "1500.00")
    assert _ana(o) == "770.01.004", "küçük demirbaş hesabı (Tuğçe: 770 altında 'gider yazılabilen küçük demirbaşlar')"
    kod, a = _neden(o)  # type: ignore[misc]
    assert kod == "demirbas_gider" and (a["tutar"], a["sinir"], a["yil"]) == ("3000.00", "12000", 2026)
    assert a["alternatifler"]["sabit"]["kod"] == "255.01.001", "müşavir isterse sabit kıymet (yazılabilir: seçimlik)"  # type: ignore[index]
    yok = _oneri("Sandalye", "2", "1500.00", plan=_plan(cikar=("770.01.004",)))
    assert _ana(yok) == "770" and _neden(yok)[0] == "demirbas_gider_hesap_yok"  # type: ignore[index]
    assert next(s for s in yok.satirlar if s.hesap_kodu == "770").yeni_hesap, "hesap yoksa üst hesap, 'hesabı açın'"


def test_sinirin_ustundeki_demirbas_sabit_kiymet_orta_guven_uc_soru(monkeypatch: pytest.MonkeyPatch):
    o = _oneri("Dizüstü bilgisayar", "1", "30000.00")
    assert _ana(o) == "255.01.001"
    kod, a = _neden(o)  # type: ignore[misc]
    assert kod == "sabit_kiymet" and a["sorular"] == ["kullanim_suresi", "varlik_turu", "kullanima_hazir"]
    assert (a["liste_no"], a["omur"], a["oran"]) == ("4.1", 4, "25,00"), "resmî listeden faydalı ömür"
    alt = a["alternatifler"]  # type: ignore[assignment]
    assert (alt["gider"]["kod"], alt["bakim"]["kod"], alt["yatirim"]["kod"], alt["sabit"]["kod"]) == ("770.01.004", "770.01.003", "258.01.001", "255.01.001")
    assert o.guven <= Decimal("0.80") and o.seviye != "yuksek", "sabit kıymet hiçbir zaman yüksek güvenle gelmez (K-49 e)"
    # Tavan nedenlerin etkisinden bağımsız: etkiler sıfır olsa da (taban 0,95) sabit kıymet önerisi 0,80'i geçmez
    for kod in list(ETKI):
        monkeypatch.setitem(ETKI, kod, Decimal("0"))
    tavan = _oneri("Dizüstü bilgisayar", "1", "30000.00")
    assert tavan.guven == Decimal("0.800") and tavan.seviye == "orta", tavan.nedenler


def test_birim_altinda_toplam_ustunde_takim_notu():
    o = _oneri("Ofis sandalyesi", "10", "1500.00")
    assert _ana(o) == "255.01.001" and _neden(o)[0] == "sabit_kiymet_takim"  # type: ignore[index]
    assert ETKI["sabit_kiymet_takim"] < ETKI["sabit_kiymet"] < 0


def test_yilin_siniri_yoksa_tutar_kontrolu_yapilmaz():
    o = _oneri("Sandalye", "1", "300.00", tarih="2027-01-15")
    assert _ana(o) == "255.01.001" and _neden(o)[0] == "sabit_kiymet_sinir_yok", "2027 sınırı ayarda yok: uydurulmaz"
    assert "sinir" not in _neden(o)[1]  # type: ignore[index]


def test_makine_ve_tasitta_alt_sinir_yok():
    m = _oneri("Hava kompresörü", "1", "5000.00")
    assert _ana(m) == "253.01.001" and _neden(m)[0] == "sabit_kiymet" and _neden(m)[1]["liste_no"] == "3.41"  # type: ignore[index]
    t = _oneri("Kamyonet", "1", "900000.00")
    assert _ana(t) == "254.01.001" and _neden(t)[1]["omur"] == 4  # type: ignore[index]
    k = _oneri("Kamyon", "1", "2500000.00")
    assert "omur" not in _neden(k)[1], "kamyon hafif mi ağır mı belli değil: ömür yazılmaz, müşavir seçer"  # type: ignore[index]


def test_bayrak_kapaliyken_eskisi_gibi_ve_ticarette_kendi_mali_degerlendirilmez():
    kapali = _oneri("Sandalye", "1", "300.00", sinirlar=None)
    assert _ana(kapali) == "255.01.001" and _neden(kapali) is None
    bilgisayarci = sektor_kur(["47.40.01"], ["Bilgisayarların, çevre donanımlarının ve yazılımların perakende ticareti"])
    o = _oneri("Dizüstü bilgisayar", "1", "30000.00", nace="47.40.01", sektor=bilgisayarci)
    assert _ana(o) == "153.01.001" and _neden(o) is None, "o malı satan firma: mal, sabit kıymet adayı değil (K-49 b)"


def test_sinir_tablosu_ayari():
    temel = {"VERITABANI_URL": "postgresql://x"}
    assert ayarlari_oku(temel).sabit_kiymet_tablosu is None, "bayrak kapalıyken motor sınıra bakmaz"
    assert ayarlari_oku({**temel, "SABIT_KIYMET": "true"}).sabit_kiymet_tablosu == {2026: Decimal("12000")}
    acik = ayarlari_oku({**temel, "SABIT_KIYMET": "true", "SABIT_KIYMET_SINIRLARI": "2027:15000.50, 2026:12000"})
    assert acik.sabit_kiymet_tablosu == {2026: Decimal("12000"), 2027: Decimal("15000.50")}
    for bozuk in ("2026=12000", "2026:", "26:100", "2026:-5", "2026:100,2026:200"):
        with pytest.raises(AyarEksik):
            ayarlari_oku({**temel, "SABIT_KIYMET_SINIRLARI": bozuk})


def test_uctan_uca_bayrak_ve_sinir_ayardan(bos_veritabani: str):
    """Yükleme anında öneri sabit kıymet değerlendirmesiyle (bayrak açık, sınır ayardan); bayrak kapalıyken yeniden üretilen öneri eskisi gibi."""
    from dataclasses import replace

    from efatura_fikstur import MUKELLEF_VKN
    from yardimci import BASLIK, calisan_uygulama

    xml = fatura_xml(kalemler=[{"ad": "Dizüstü bilgisayar", "miktar": "1", "birim": "C62", "fiyat": "30000.00", "kdv": "20"}])
    with calisan_uygulama(bos_veritabani, efatura_okuma=True, kayit_onerisi=True, sabit_kiymet=True, sabit_kiymet_sinirlari=((2026, "40000"),)) as istemci:
        m = istemci.post("/api/mukellefler", json={"unvan": "Örnek Gıda Ltd.", "vkn": MUKELLEF_VKN}, headers=BASLIK).json()["id"]
        y = istemci.post(f"/api/mukellefler/{m}/belgeler", content=xml, headers={**BASLIK, "Content-Type": "application/octet-stream", "X-Dosya-Adi": "f.xml"})
        yol = f"/api/mukellefler/{m}/belgeler/{y.json()['belgeler'][0]['id']}/oneri"
        neden = next(n for n in istemci.get(yol).json()["nedenler"] if n["kod"].startswith(("sabit_", "demirbas_")))
        assert neden["kod"] == "demirbas_gider_hesap_yok" and neden["ayrinti"]["sinir"] == "40000", "sınır ayardan (2026: 40.000 verildi); plan yok"
        istemci.app.state.ayarlar = replace(istemci.app.state.ayarlar, sabit_kiymet=False)
        kapali = istemci.post(yol, headers=BASLIK).json()
        assert not [n for n in kapali["nedenler"] if n["kod"].startswith(("sabit_", "demirbas_"))], "bayrak kapalıyken değerlendirme yok"
        assert any(s["hesap_kodu"] == "255" for s in kapali["satirlar"]), "eskisi gibi demirbaş"
