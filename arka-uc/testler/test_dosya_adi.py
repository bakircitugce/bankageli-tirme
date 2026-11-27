"""
Yüklenen dosyanın adı (T-46): ekran adı yüzde kodlamasıyla gönderir — tarayıcı istek başlığında ı, İ, ş, ğ taşıyamaz; ad ham gidince
istek hiç gitmiyor, ekran "Sunucuya ulaşılamadı" diyordu (Tuğçe'nin "MİZAN …" dosyası). Sunucu adı tek yerde çözer
(uygulama/dosya_adi.py); bütün yükleme uçları (fatura, ekstre, defter, mizan, mizanın defter reddi, mizan çözümleme, dosya tanıma,
Z raporu) adı çözülmüş yazar: denetim kaydına, sakladığı belgeye, günlüğe. Kodlanmamış eski ad (curl) aynen kalır.
Kırılırsa: denetim kaydında, belge listesinde ya da Z raporunda dosya adı "M%C4%B0ZAN…" gibi okunmaz hâlde kalır.
"""

from __future__ import annotations

import logging
from urllib.parse import quote

import psycopg
import pytest
from PIL import Image
from starlette.requests import Request

from defter_fikstur import ALIS, SATIS, defter_xlsx
from efatura_fikstur import MUKELLEF_VKN, fatura_xml
from ekstre_fikstur import ziraat_gibi_xlsx
from goruntu_fikstur import jpeg_yaz
from mizan_fikstur import mizan_calisma_kitabi
from uygulama.dosya_adi import EN_UZUN, yuklenen_dosya_adi
from uygulama.goruntu import satirlar
from uygulama.zraporu import tutar
from yardimci import BASLIK, calisan_uygulama
from zraporu_fikstur import sahte_sayfa

BAYRAKLAR = {"mizan_ice_aktarma": True, "efatura_okuma": True, "ekstre_okuma": True, "defter_ice_aktarma": True, "tek_yukleme": True,
             "z_raporu_okuma": True}


def _istek(ad: str | None) -> Request:
    basliklar = [] if ad is None else [(b"x-dosya-adi", ad.encode("latin-1"))]
    return Request({"type": "http", "method": "POST", "path": "/", "headers": basliklar})


def _baslik(ad: str) -> dict[str, str]:
    """Ekranın gönderdiği gibi: ad yüzde kodlamasıyla (encodeURIComponent ile aynı: güvenli harfler dışında hepsi)."""
    return {**BASLIK, "Content-Type": "application/octet-stream", "X-Dosya-Adi": quote(ad, safe="!'()*-._~")}


def test_ad_cozulur_eski_ad_aynen_kalir():
    for ad in ("MİZAN Kasım şirket ğ çö.xlsx", "Şubat faturaları.zip", "100% doğru.xml", "a+b=c.xml"):
        assert yuklenen_dosya_adi(_istek(quote(ad, safe=""))) == ad
    assert yuklenen_dosya_adi(_istek("fatura.xml")) == "fatura.xml", "kodlanmamış ASCII ad (curl, eski ekran) değişmez"
    assert yuklenen_dosya_adi(_istek("yuzde%.xml")) == "yuzde%.xml", "geçersiz yüzde dizisi düşürülmez"
    assert yuklenen_dosya_adi(_istek(None)) == "" and yuklenen_dosya_adi(_istek(None), "ad yok") == "ad yok"
    assert yuklenen_dosya_adi(_istek("%E0%A4%A")) != "", "bozuk kodlama hata vermez"
    uzun = "ş" * 300
    assert yuklenen_dosya_adi(_istek(quote(uzun))) == "ş" * EN_UZUN, "sınır çözülmüş adda: 200 harf"


@pytest.fixture
def istemci(bos_veritabani: str, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(satirlar, "sayfa_okumasi", lambda resim, no: sahte_sayfa())  # Z raporu: görüntü okuma motoru sahte
    monkeypatch.setattr(tutar.hucre, "hucre_yeniden_oku", lambda *a, **k: "")
    with calisan_uygulama(bos_veritabani, **BAYRAKLAR) as ist:
        yield ist


def _son_dosya(url: str, islem: str) -> str:
    with psycopg.connect(url) as bag:
        satir = bag.execute("SELECT ayrinti->>'dosya' FROM denetim_kaydi WHERE islem = %s ORDER BY zaman DESC, id DESC LIMIT 1", (islem,)).fetchone()
    assert satir is not None, f"{islem} denetim kaydı yok"
    return str(satir[0])


def test_her_yukleme_ucu_adi_cozulmus_yazar(istemci, bos_veritabani: str, caplog: pytest.LogCaptureFixture):
    m = istemci.post("/api/mukellefler", json={"unvan": "Örnek Gıda Ltd.", "vkn": MUKELLEF_VKN}, headers=BASLIK).json()["id"]
    yuklemeler = [  # (uç, içerik, ad, denetim kaydının işlemi)
        (f"/api/mukellefler/{m}/mizan", mizan_calisma_kitabi(), "MİZAN Kasım.xlsx", "mizan_yukle"),
        (f"/api/mukellefler/{m}/belgeler", fatura_xml(), "Şubat faturası ğ.xml", "belge_yukle"),
        (f"/api/mukellefler/{m}/ekstreler", ziraat_gibi_xlsx(), "İş Bankası ekstresi.xlsx", "ekstre_yukle"),
        (f"/api/mukellefler/{m}/defter", defter_xlsx([ALIS, SATIS]), "Yevmiye defteri Ağustos.xlsx", "defter_yukle"),
        (f"/api/mukellefler/{m}/dosya-tani", fatura_xml(), "Tanınacak fatura ş.xml", "dosya_tani"),
        (f"/api/mukellefler/{m}/zraporlari", jpeg_yaz(Image.new("L", (40, 30), 255)), "Z raporu Şubat.jpg", "z_raporu_yukle"),
    ]
    for uc, icerik, ad, islem in yuklemeler:
        cevap = istemci.post(uc, content=icerik, headers=_baslik(ad))
        assert cevap.status_code == 200, (uc, cevap.text)
        assert _son_dosya(bos_veritabani, islem) == ad, uc
    # Sakladığı yerde de çözülmüş: belgenin kaynak dosyası, Z raporunun dosya adı
    assert istemci.get(f"/api/mukellefler/{m}/belgeler").json()["belgeler"][0]["kaynak_dosya"] == "Şubat faturası ğ.xml"
    assert istemci.get(f"/api/mukellefler/{m}/zraporlari").json()["z_raporlari"][0]["dosya_adi"] == "Z raporu Şubat.jpg"
    # Mizan ucu yevmiye defterini reddeder: ret kaydında da ad çözülmüş
    ret = istemci.post(f"/api/mukellefler/{m}/mizan", content=defter_xlsx([ALIS, SATIS]), headers=_baslik("Yanlış dosya İ.xlsx"))
    assert (ret.status_code, ret.json()["kod"]) == (400, "mizan_yevmiye_defteri")
    assert _son_dosya(bos_veritabani, "mizan_defter_reddi") == "Yanlış dosya İ.xlsx"
    # Çözümleme ucu adı yalnız günlüğe yazar
    with caplog.at_level(logging.INFO, logger="constat.mizan"):
        assert istemci.post("/api/mizan/cozumle", content=mizan_calisma_kitabi(), headers=_baslik("Çözümle MİZAN.xlsx")).status_code == 200
    assert "Çözümle MİZAN.xlsx" in caplog.text
