"""
Tanınmayan PDF ekstrelerin bankaya göre sayımı (T-5 c, K-29): banka önce ilk sayfadaki IBAN'dan, yoksa ilk sayfanın üst satırlarındaki
addan tahmin edilir (hareket açıklamasındaki karşı banka sayılmaz); tanınmayan ve metinsiz PDF yükleme hatası döndürse de AYRI
bağlantıyla sayılır — aynı dosya bir kez, yeniden yükleme deneme olarak; ölçüm panosunda banka başına, en çok belgesi olan önce, mükellef
ve dönem süzgeciyle; her sayım denetim kaydında. PDF bayrağı kapalıyken sayım yok ve ölçüm gövdesinde alan yok.
Kırılırsa: hangi bankanın PDF okuyucusunun önce yazılacağı rakamla değil tahminle seçilir (K-8) — sayım sessizce sıfır kalır (geri
alınan işlemle birlikte silinir) ya da başka bankaya yazılır.
"""

from __future__ import annotations

from datetime import timedelta

import psycopg
import pytest

from efatura_fikstur import BASKA_VKN, MUKELLEF_VKN
from pdf_yazici import pdf_yaz
from uygulama.donem.servis import bugun
from uygulama.ekstre import okuyucu
from uygulama.ekstre.model import OkumaHatasi
from uygulama.iban import kontrol_haneleri
from yardimci import BASLIK, calisan_uygulama

_GOVDE = "00062" + "0" + "0000000123456789"[-16:]  # Garanti BBVA banka kodu + sahte hesap
GARANTI_IBAN = f"TR{kontrol_haneleri(_GOVDE)}{_GOVDE}"


def _hata(icerik: bytes) -> OkumaHatasi:
    with pytest.raises(OkumaHatasi) as hata:
        okuyucu.oku(icerik, pdf_acik=True)
    return hata.value


def _ozet(ust: list[str], alt: list[str] | None = None) -> bytes:
    """Tanınmayan düzende tek sayfa: üst satırlar, sonra 20 hareket satırı, en sonda `alt` satırlar (hareket açıklaması gibi)."""
    satirlar = [*ust, *(f"0{g % 9 + 1}.10.2026 HAVALE {g} 100,00" for g in range(20)), *(alt or [])]
    return pdf_yaz([[(40, 800 - 12 * i, s) for i, s in enumerate(satirlar)]])


def test_banka_iban_once_ad_yalniz_ust_satirlarda():
    assert _hata(_ozet(["HESAP OZETI", "AKBANK T.A.S.", f"IBAN: {GARANTI_IBAN}"])).banka == "Garanti BBVA", "IBAN addan önce gelir"
    assert _hata(_ozet(["AKBANK T.A.S.", "HESAP OZETI"])).banka == "Akbank", "IBAN yoksa üst satırdaki ad"
    assert _hata(_ozet(["HESAP OZETI"], alt=["HALKBANK A.S. HESABINA EFT 250,00"])).banka is None, "hareket açıklamasındaki karşı banka sayılmaz"
    metinsiz = _hata(pdf_yaz([[]]))
    assert (metinsiz.kod, metinsiz.banka) == ("pdf_metinsiz", None)


def _yukle(istemci, m: str, icerik: bytes, ad: str = "ozet.pdf") -> dict:  # type: ignore[no-untyped-def]
    cevap = istemci.post(f"/api/mukellefler/{m}/ekstreler", content=icerik, headers={**BASLIK, "Content-Type": "application/octet-stream", "X-Dosya-Adi": ad})
    assert cevap.status_code == 400, cevap.text
    return cevap.json()


def _olcum(istemci, **sorgu: str) -> dict:  # type: ignore[no-untyped-def]
    cevap = istemci.get("/api/olcum", params=sorgu)
    assert cevap.status_code == 200, cevap.text
    return cevap.json()


def test_taninmayan_pdf_bankaya_gore_sayilir(bos_veritabani: str):
    garanti = _ozet(["HESAP OZETI", f"IBAN: {GARANTI_IBAN}"])
    with calisan_uygulama(bos_veritabani, ekstre_okuma=True, ekstre_pdf=True, olcum_panosu=True) as istemci:
        m = istemci.post("/api/mukellefler", json={"unvan": "Örnek Gıda Ltd.", "vkn": MUKELLEF_VKN}, headers=BASLIK).json()["id"]
        baska = istemci.post("/api/mukellefler", json={"unvan": "Başka Ltd.", "vkn": BASKA_VKN}, headers=BASLIK).json()["id"]
        for _ in range(2):  # aynı dosya iki kez: bir belge, iki deneme
            assert (_yukle(istemci, m, garanti)["neden"]) == "pdf_taninmadi"
        _yukle(istemci, m, _ozet(["EKSTRE", f"IBAN: {GARANTI_IBAN}", "DONEM 10.2026"]))
        _yukle(istemci, m, _ozet(["AKBANK T.A.S.", "HESAP OZETI"]))
        assert _yukle(istemci, m, pdf_yaz([[]]), "taranmis.pdf")["neden"] == "pdf_metinsiz"
        bekle = [{"banka": "Garanti BBVA", "neden": "pdf_taninmadi", "belge": 2, "deneme": 3},
                 {"banka": "Akbank", "neden": "pdf_taninmadi", "belge": 1, "deneme": 1},
                 {"banka": None, "neden": "pdf_metinsiz", "belge": 1, "deneme": 1}]
        assert _olcum(istemci)["pdf_taninmayan"] == bekle, "en çok belgesi olan banka önce; bilinmeyen en sonda"
        assert _olcum(istemci, mukellef_id=m)["pdf_taninmayan"] == bekle
        assert _olcum(istemci, mukellef_id=baska)["pdf_taninmayan"] == [], "başka mükellefin sayımı karışmaz"
        # "yarın" Türkiye gününe göre (program günü Türkiye saatiyle sayar; makinenin günü gece 00–03 arası UTC'de bir gün geride kalır)
        assert _olcum(istemci, bas=(bugun() + timedelta(days=1)).isoformat())["pdf_taninmayan"] == [], "dönem ilk yüklemeye göre"
        assert istemci.get(f"/api/mukellefler/{m}/ekstreler").json()["ekstreler"] == [], "hatalı yükleme ekstre yazmaz"
    with psycopg.connect(bos_veritabani) as bag:
        denetim = bag.execute("SELECT ayrinti->>'banka', ayrinti->>'neden', (ayrinti->>'yeni')::boolean FROM denetim_kaydi "
                              "WHERE islem = 'ekstre_pdf_taninmadi' ORDER BY id").fetchall()
    assert denetim == [("Garanti BBVA", "pdf_taninmadi", True), ("Garanti BBVA", "pdf_taninmadi", False), ("Garanti BBVA", "pdf_taninmadi", True),
                       ("Akbank", "pdf_taninmadi", True), ("", "pdf_metinsiz", True)], "her deneme denetim kaydında"


def test_pdf_bayragi_kapaliyken_sayim_yok(bos_veritabani: str):
    with calisan_uygulama(bos_veritabani, ekstre_okuma=True, olcum_panosu=True) as istemci:
        m = istemci.post("/api/mukellefler", json={"unvan": "Örnek Gıda Ltd.", "vkn": MUKELLEF_VKN}, headers=BASLIK).json()["id"]
        assert _yukle(istemci, m, _ozet(["AKBANK T.A.S."]))["kod"] == "bicim_desteklenmiyor"
        assert "pdf_taninmayan" not in _olcum(istemci), "bayrak kapalıyken gövdede alan yok"
    with psycopg.connect(bos_veritabani) as bag:
        assert bag.execute("SELECT count(*) FROM ekstre_pdf_taninmayan").fetchone() == (0,)
