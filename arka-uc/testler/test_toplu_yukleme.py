"""
Toplu fatura yükleme (T-50, K-83) yalnız ekrandır: sunucuda yeni uç yok, dosyalar faturanın kendi ucuna (POST …/belgeler) sırayla gider.
Bayrak TOPLU_YUKLEME oturum gövdesinde ekrana gider (kapalı başlar). Sırayla yüklenen iki dosyada aynı fatura varsa ikincisi "zaten
vardı" sayılır; bu mükellefin olmayan tek fatura dosyası 400 ilgisiz_belge (ekran özete yazar, sıradaki dosyaya geçer).
Kırılırsa: bayrak açıkken ekran toplu yüklemeyi göstermez (ya da kapalıyken gösterir); aynı fatura iki dosyadan iki kez kaydedilir.
"""

from __future__ import annotations

from efatura_fikstur import BASKA_VKN, MUKELLEF_VKN, fatura_xml
from uygulama.ayarlar import ayarlari_oku
from yardimci import BASLIK, calisan_uygulama

HAM = {**BASLIK, "Content-Type": "application/octet-stream"}


def test_bayrak_ortamdan_okunur_kapali_baslar():
    """Pakette compose.yaml TOPLU_YUKLEME: "true" verir; ortamdan okunmasaydı özellik pakette sessizce kapalı kalırdı."""
    url = "postgresql://k:s@localhost:5490/constat"
    assert ayarlari_oku({"VERITABANI_URL": url}).toplu_yukleme is False
    assert ayarlari_oku({"VERITABANI_URL": url, "TOPLU_YUKLEME": "true"}).toplu_yukleme is True


def test_bayrak_oturumda_kapali_baslar(bos_veritabani: str):
    with calisan_uygulama(bos_veritabani) as istemci:
        assert istemci.get("/api/oturum").json()["ozellikler"]["toplu_yukleme"] is False
    with calisan_uygulama(bos_veritabani, toplu_yukleme=True) as istemci:
        assert istemci.get("/api/oturum").json()["ozellikler"]["toplu_yukleme"] is True


def test_sirayla_iki_dosyada_ayni_fatura_bir_kez_kaydedilir(bos_veritabani: str):
    with calisan_uygulama(bos_veritabani, efatura_okuma=True, toplu_yukleme=True) as istemci:
        m = istemci.post("/api/mukellefler", json={"unvan": "Örnek Gıda Ltd.", "vkn": MUKELLEF_VKN}, headers=BASLIK).json()["id"]
        uc = f"/api/mukellefler/{m}/belgeler"
        ayni = fatura_xml(numara="ABC2026000000201")  # aynı fatura (aynı ETTN) iki ayrı dosyada: biri paketten çıkmış kopya
        bir = istemci.post(uc, content=ayni, headers={**HAM, "X-Dosya-Adi": "a.xml"})
        iki = istemci.post(uc, content=ayni, headers={**HAM, "X-Dosya-Adi": "a-kopya.xml"})
        assert (bir.json()["eklenen"], iki.json()["eklenen"], iki.json()["mukerrer"]) == (1, 0, 1)
        baska = istemci.post(uc, content=fatura_xml(numara="XYZ2026000000001", alici=(BASKA_VKN, "Başka Ltd.")), headers={**HAM, "X-Dosya-Adi": "b.xml"})
        assert (baska.status_code, baska.json()["kod"]) == (400, "ilgisiz_belge")
        assert [b["numara"] for b in istemci.get(uc).json()["belgeler"]] == ["ABC2026000000201"]
