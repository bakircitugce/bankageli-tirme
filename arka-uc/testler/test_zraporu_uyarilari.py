"""
Z raporu uyarıları (T-21 c (2)(3); K-40): tek fotoğrafta birden çok Z raporu ("Z NO" iki kez) sezilirse kontrollerde "tek tek çekin"
uyarısı (durum değiştirmez, düzeltmede de kalır); aynı gün hem Z raporu hem satış faturası varsa İKİ önerinin de nedeninde uyarı — hangisi
önce gelirse gelsin; tutar düşülmez (müşavirin cevabı), güven biraz düşer, neden kayıtlı (sayılır).
Kırılırsa: iki raporlu fotoğraf tek rapor sanılıp yanlış alanlarla kaydedilir; aynı satış hem Z'den hem faturadan iki kez gelir de
müşavir fark etmez.
"""

from __future__ import annotations

import psycopg
import pytest
from PIL import Image

from efatura_fikstur import MUKELLEF_VKN, fatura_xml
from mizan_fikstur import mizan_calisma_kitabi
from uygulama.goruntu import satirlar
from goruntu_fikstur import jpeg_yaz
from uygulama.zraporu import okuyucu, tutar
from yardimci import BASLIK, calisan_uygulama
from zraporu_fikstur import Z_SATIRLARI, sahte_sayfa

BAYRAKLAR = {"mizan_ice_aktarma": True, "efatura_okuma": True, "kayit_onerisi": True, "onay_kuyrugu": True, "z_raporu_okuma": True}
SATIS = {"satici": (MUKELLEF_VKN, "Örnek Gıda Ltd."), "alici": ("1234567890", "Beta Ticaret A.Ş."), "tarih": "2026-11-18"}


@pytest.fixture
def ortam(bos_veritabani: str, monkeypatch: pytest.MonkeyPatch):
    sayfalar = {"sayfa": sahte_sayfa()}
    monkeypatch.setattr(satirlar, "sayfa_okumasi", lambda resim, no: sayfalar["sayfa"])
    monkeypatch.setattr(tutar.hucre, "hucre_yeniden_oku", lambda *a, **k: "")
    with calisan_uygulama(bos_veritabani, **BAYRAKLAR) as istemci:
        m = istemci.post("/api/mukellefler", json={"unvan": "Örnek Gıda Ltd.", "vkn": MUKELLEF_VKN}, headers=BASLIK).json()["id"]
        assert istemci.post(f"/api/mukellefler/{m}/mizan", content=mizan_calisma_kitabi(),
                            headers={**BASLIK, "Content-Type": "application/octet-stream", "X-Dosya-Adi": "mizan.xlsx"}).status_code == 200
        yield istemci, m, sayfalar


def _z(istemci, m: str) -> dict:
    foto = jpeg_yaz(Image.new("L", (40, 30), 255))
    cevap = istemci.post(f"/api/mukellefler/{m}/zraporlari", content=foto, headers={**BASLIK, "Content-Type": "application/octet-stream", "X-Dosya-Adi": "z.jpg"})
    assert cevap.status_code == 200, cevap.text
    return cevap.json()


def _fatura(istemci, m: str, numara: str) -> str:
    y = istemci.post(f"/api/mukellefler/{m}/belgeler", content=fatura_xml(numara=numara, **SATIS),
                     headers={**BASLIK, "Content-Type": "application/octet-stream", "X-Dosya-Adi": f"{numara}.xml"})
    return y.json()["belgeler"][0]["id"]


def _nedenler(istemci, m: str, belge_id: str) -> list[str]:
    return [n["kod"] for n in istemci.get(f"/api/mukellefler/{m}/belgeler/{belge_id}/oneri").json()["nedenler"]]


def test_birden_cok_rapor_sezilir():
    assert okuyucu.birden_cok_rapor(sahte_sayfa(Z_SATIRLARI + Z_SATIRLARI)) is True
    assert okuyucu.birden_cok_rapor(sahte_sayfa()) is False, "tek raporda Z NO bir kez"


def test_iki_raporlu_fotografta_uyari_duzeltmede_de_kalir(ortam):
    istemci, m, sayfalar = ortam
    sayfalar["sayfa"] = sahte_sayfa(Z_SATIRLARI + Z_SATIRLARI)
    z = _z(istemci, m)
    tek = [k for k in z["kontroller"] if k["kod"] == "tek_rapor"]
    assert tek == [{"kod": "tek_rapor", "sonuc": "uyari", "ayrinti": {}}]
    duz = istemci.post(f"/api/mukellefler/{m}/zraporlari/{z['id']}/duzelt", json={"alanlar": z["alanlar"]}, headers=BASLIK).json()
    assert any(k["kod"] == "tek_rapor" for k in duz["kontroller"]), "fotoğrafla ilgili uyarı düzeltmede kaybolmaz"


def test_ayni_gun_z_ve_satis_faturasi_iki_oneride_de_uyari(ortam, bos_veritabani: str):
    istemci, m, _ = ortam
    once = _fatura(istemci, m, "SAT2026000000001")
    assert "ayni_gun_z_fatura" not in _nedenler(istemci, m, once), "Z gelmeden uyarı yok"
    z = _z(istemci, m)
    assert z["durum"] == "tutarli"
    assert "ayni_gun_z_fatura" in _nedenler(istemci, m, z["belge_id"]), "Z'nin önerisinde uyarı"
    assert "ayni_gun_z_fatura" in _nedenler(istemci, m, once), "önce gelen faturanın bekleyen önerisine de eklendi"
    sonra = _fatura(istemci, m, "SAT2026000000002")
    assert "ayni_gun_z_fatura" in _nedenler(istemci, m, sonra), "sonra gelen faturada da"
    with psycopg.connect(bos_veritabani) as bag:
        sayi = bag.execute("SELECT count(*) FROM kayit_onerileri WHERE nedenler @> '[{\"kod\": \"ayni_gun_z_fatura\"}]'").fetchone()[0]
        z_nedeni = bag.execute("SELECT nedenler FROM kayit_onerileri WHERE belge_id = %s", (z["belge_id"],)).fetchone()[0]
    assert sayi == 3, "uyarı kayıtlı: sayılabilir"
    assert sum(1 for n in z_nedeni if n["kod"] == "ayni_gun_z_fatura") == 1, "aynı uyarı iki kez eklenmez"
