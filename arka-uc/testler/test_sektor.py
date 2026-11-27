"""
Sektöre göre sınıflandırma (T-28; K-48): alış kalemi mükellefin faaliyet konusuna (NACE kodları ve tanımları) giriyorsa kelime
kategorisinden önce mal alışıdır (ticaret 153, imalat 150, hizmet 740); tanınmayan kalemde sektörün varsayılanı (imalat 150, hizmet 740;
ticaret bugünkü gibi 153). Genel gider kelimeleri her sektörde gider kalır; demirbaş / taşıt / makine yalnız o malı satan (ticaret)
firmada maldır. Sektör verilmezse (bayrak kapalı) motor eskisi gibi.
Kırılırsa: bilgisayar satan firmanın bilgisayar alışı demirbaşa gider (Tuğçe'nin e-postasındaki hata); hizmet firmasının maliyeti genel
gidere düşer; ya da gevşek eşleşme ("kara" taşıtı ↔ "kargo") gideri mala çevirir.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal

from efatura_fikstur import fatura_xml
from uygulama.efatura.okuyucu import oku as fatura_oku
from uygulama.oneri.motor import ETKI, Oneri, oneri_uret
from uygulama.oneri.plan_secici import Plan
from uygulama.oneri.sektor import govde, ortusur, sektor_kur, sektor_tipi

BUGUN = date(2026, 11, 21)
BILGISAYARCI = ("47.41.01", "Bilgisayarların, bilgisayar donanımlarının ve yazılımlarının perakende ticareti")
YAZILIMCI = ("62.01.01", "Bilgisayar programlama faaliyetleri")
FIRINCI = ("10.71.01", "Ekmek ve taze fırıncılık ürünleri imalatı")
AKARYAKITCI = ("47.30.01", "Motorlu kara taşıtı ve motosiklet yakıtının perakende ticareti")
_HESAPLAR = [("150", "İLK MADDE VE MALZEME"), ("150.01", "İLK MADDE VE MALZEME"), ("150.01.001", "UN VE KATKILAR"),
             ("153", "TİCARİ MALLAR"), ("153.01", "TİCARİ MALLAR"), ("153.01.001", "TİCARİ MALLAR"),
             ("253", "TESİS MAKİNE VE CİHAZLAR"), ("253.01", "TESİS MAKİNE VE CİHAZLAR"), ("253.01.001", "MAKİNELER"),
             ("255", "DEMİRBAŞLAR"), ("255.01", "DEMİRBAŞLAR"), ("255.01.001", "BÜRO DEMİRBAŞLARI"),
             ("740", "HİZMET ÜRETİM MALİYETİ"), ("740.01", "HİZMET ÜRETİM MALİYETİ"), ("740.01.001", "HİZMET ÜRETİM MALİYETİ"),
             ("770", "GENEL YÖNETİM GİDERLERİ"), ("770.01", "GENEL YÖNETİM GİDERLERİ"), ("770.01.001", "GENEL YÖNETİM GİDERLERİ"),
             ("770.01.002", "ELEKTRİK GİDERLERİ"), ("770.01.003", "BAKIM ONARIM GİDERLERİ")]


def _plan() -> Plan:
    satirlar = [{"kod": k, "ad": a, "ust": k.rsplit(".", 1)[0] if "." in k else None, "yaprak": k.count(".") == 2,
                 "borc": Decimal("100"), "alacak": Decimal("0")} for k, a in _HESAPLAR]
    return Plan.satirlardan(satirlar, {"giderler": [{"kod": "770.01.002", "ad": "ELEKTRİK GİDERLERİ"},
                                                    {"kod": "770.01.003", "ad": "BAKIM ONARIM GİDERLERİ"}]})


def _oneri(kalem: str, nace: tuple[str, str], sektor_acik: bool = True) -> Oneri:
    f = fatura_oku(fatura_xml(kalemler=[{"ad": kalem, "miktar": "1", "birim": "C62", "fiyat": "1000.00", "kdv": "20"}])).sozluk()
    sektor = sektor_kur([nace[0]], [nace[1]]) if sektor_acik else None
    return oneri_uret(f, "gelen", _plan(), [], nace[0], "7A", False, BUGUN, sektor=sektor)  # type: ignore[arg-type]


def _ana(o: Oneri) -> tuple[str, str]:
    """(ana satırın hesabı, öneri kaynağı) — cari, KDV dışındaki tek borç satırı."""
    ana = [s for s in o.satirlar if s.borc > 0 and not s.hesap_kodu.startswith(("191", "320"))]
    assert len(ana) == 1, [s.hesap_kodu for s in o.satirlar]
    return ana[0].hesap_kodu, o.kaynak


def _neden(o: Oneri, kod: str) -> dict[str, object] | None:
    return next((n.ayrinti for n in o.nedenler if n.kod == kod), None)


def test_bilgisayar_satan_firmanin_bilgisayar_alisi_maldir():
    """Tuğçe'nin e-postasındaki örnek: aynı alış bir firmada demirbaş, bilgisayar satan firmada mal."""
    kapali = _oneri("Dizüstü bilgisayar", BILGISAYARCI, sektor_acik=False)
    acik = _oneri("Dizüstü bilgisayar", BILGISAYARCI)
    assert _ana(kapali) == ("255.01.001", "kelime"), "sektör kapalıyken eskisi gibi demirbaş"
    assert _ana(acik) == ("153.01.001", "sektor"), "faaliyet konusu: ticari mal"
    assert _neden(acik, "hesap_sektor") is not None and ETKI["hesap_sektor"] == Decimal("-0.10")
    yazilimci = _oneri("Dizüstü bilgisayar", YAZILIMCI)
    assert _ana(yazilimci) == ("255.01.001", "kelime"), "hizmet firmasının bilgisayarı demirbaş kalır (o malı satmıyor; K-49 b)"


def test_faaliyetle_ortusen_gider_kelimesi_mala_doner_ortusmeyen_gider_kalir():
    """Faaliyet konusu bir kelime kategorisini kapsıyorsa (kırtasiyeci gibi) mal; tanımla örtüşen kelime kategoriyi tetikleyen kelime
    değilse gider kalır: akaryakıt istasyonunda "taşıt bakım hizmeti" bakım gideridir."""
    kirtasiyeci = ("47.62.01", "Kırtasiye ürünlerinin perakende ticareti")
    assert _ana(_oneri("Kırtasiye malzemesi", kirtasiyeci, sektor_acik=False))[0].startswith("770")
    assert _ana(_oneri("Kırtasiye malzemesi", kirtasiyeci)) == ("153.01.001", "sektor")
    assert _ana(_oneri("Taşıt bakım hizmeti", AKARYAKITCI)) == ("770.01.003", "kelime"), "örtüşen 'taşıt' bakımı tetiklemiyor"
    assert _ana(_oneri("Elektrik bedeli", YAZILIMCI)) == ("770.01.002", "kelime"), "genel gider kelimesi her sektörde gider"


def test_taninmayan_kalemde_sektorun_varsayilani():
    """K-48 c: hizmet → 740 (K-42), imalat → 150; ticaret bugünkü gibi 153 (kaynak 'varsayilan' değişmez); sektör kapalıyken 770."""
    assert _ana(_oneri("Veri seti", YAZILIMCI, sektor_acik=False)) == ("770", "varsayilan"), "genel gider yaprağı eşlenmemiş: üst hesap"
    hizmet = _oneri("Veri seti", YAZILIMCI)
    assert _ana(hizmet) == ("740.01.001", "sektor_varsayilan") and _neden(hizmet, "hesap_sektor_varsayilan") is not None
    assert ETKI["hesap_sektor_varsayilan"] == Decimal("-0.25") and ETKI["hesap_sektor_varsayilan"] < ETKI["hesap_sektor"]
    assert _ana(_oneri("Ambalaj poşeti", FIRINCI)) == ("150.01.001", "sektor_varsayilan")
    assert _ana(_oneri("Veri seti", BILGISAYARCI)) == ("153.01.001", "varsayilan"), "ticarette davranış aynı"


def test_imalatta_faaliyet_hammaddesi_ilk_madde_makinesi_sabit_kiymet():
    assert _ana(_oneri("Ekmeklik un", FIRINCI)) == ("150.01.001", "sektor"), "'ekmeklik' gövdesi 'ekmek': faaliyet konusu"
    assert _ana(_oneri("Ekmek dilimleme makinesi", FIRINCI)) == ("253.01.001", "kelime"), "üretenin makinesi sabit kıymet adayı (K-49 b)"
    makineci = ("28.30.01", "Tarım ve ormancılık makinelerinin imalatı")
    assert _ana(_oneri("Hasat makinesi", makineci)) == ("253.01.001", "kelime"),         "'makine' tanımla da örtüşse makine imalatçısının makine alışı ilk madde değil (o malı satmıyor; K-49 b)"


def test_govde_ve_ortusme_gevsek_eslesmeyi_engeller():
    assert govde("yemlerin") == "yem" and govde("kasaplıkları") == "kasap" and govde("bilgisayarların") == "bilgisayar"
    assert govde("ekmeklik") == "ekmek" and govde("etlerinin") == "etler"
    assert ortusur("bilgisayar", govde("bilgisayarlar")) and ortusur("kuruyemiş"[:4], "kuru")
    assert not ortusur(govde("kara"), "kargo") and not ortusur("yem", "yemek"), "üç-dört harfli gövde yalnız eşitlikte"
    s = sektor_kur([AKARYAKITCI[0]], [AKARYAKITCI[1]])
    assert s is not None and not s.kendi_faaliyeti("Kargo ücreti") and s.kendi_faaliyeti("Motorin")


def test_sektor_tipi_ve_kodsuz_mukellef():
    assert [sektor_tipi(k) for k in ("46.32.01", "10.71.01", "62.01.01", "55.10.01", None, "")] == ["ticaret", "imalat", "hizmet", None, None, None]
    assert sektor_kur([], ["Bilgisayar"]) is None, "kod yoksa sektör yok: motor eskisi gibi"
    s = sektor_kur(["55.10.01"], ["Otel ve benzeri konaklama yerleri"])
    assert s is not None and s.tip is None and not s.kendi_faaliyeti("Otel odası"), "sektör tipi bilinmiyorsa (b) çalışmaz"
    assert _ana(_oneri("Veri seti", ("55.10.01", "Otel ve benzeri konaklama yerleri"))) == ("770", "varsayilan")
