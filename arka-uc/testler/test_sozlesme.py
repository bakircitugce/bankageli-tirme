"""
Açılış sözleşmesi (T-31, K-52): bayrak kapalıyken kapı yok ve uçlar 404; açıkken girişten sonra hiçbir veri ucu açılmaz (403
sozlesme_kabul_edilmedi) — oturum bilgisi "gerekli" der, sözleşme metni okunur; "okudum" denmeden ya da eski sürümle kabul edilmez;
kabulden sonra uçlar açılır; kabul hukuki iz olarak denetime yazılır (sürüm, metnin özeti); her yeni girişte yeniden sorulur (oturum
başına); çıkış kabulsüz de çalışır. K-78: metin kesin (taslak değil), yasaklar açık kaynak bileşenlere uygulanmaz, LGPL istisnası
telif notuyla aynı.
Kırılırsa: kullanıcı sözleşmeyi görmeden ya da kabul etmeden programı kullanır, kabulün kanıtı kalmaz, ya da sözleşme LGPL'e aykırı olur.
"""

from __future__ import annotations

from pathlib import Path

import psycopg
import pytest
from fastapi.testclient import TestClient

from uygulama import sozlesme_metni
from yardimci import BASLIK, calisan_uygulama, giris

KOK = Path(__file__).resolve().parents[2]
LGPL_ISTISNASI = ("LGPL lisanslı bileşenleri (ör. psycopg) değiştirmek ve bu değişikliklerin hatalarını ayıklamak için gereken ölçüde "
                  "tersine mühendislik")


def test_metin_kesin_ve_yasaklar_acik_kaynak_bilesenlere_uygulanmaz():
    """K-78: müşteri paketinde açılan metin taslak değil (paket betiği taslak sürümde durur, K-77); 3. madde (yasaklar) açık kaynak
    bileşenleri ve LGPL istisnasını dışarıda bırakır. Kırılırsa müşteri "TASLAK" başlıklı metni kabul eder ya da sözleşme LGPL-3.0 md.
    4'e aykırı olarak kitaplığın değiştirilmesini ve onun için tersine mühendisliği yasaklar."""
    assert not sozlesme_metni.SURUM.lower().startswith("taslak") and "TASLAK" not in sozlesme_metni.METIN.upper()
    madde3 = next(p for p in sozlesme_metni.METIN.split("\n\n") if p.startswith("3. Yasaklar."))
    assert "Bu yasaklar Yazılımın içindeki açık kaynak bileşenlere uygulanmaz" in madde3
    assert LGPL_ISTISNASI in madde3


def test_sozlesmenin_lgpl_istisnasi_telif_notuyla_ayni():
    """K-78: sözleşme ile telif notu (LICENSE) aynı LGPL istisnasını söyler. Kırılırsa ikisinden biri değişir, öteki eski kalır."""
    lisans = KOK / "LICENSE"
    if not lisans.exists() and not (KOK / ".git").exists():
        pytest.skip("kutuda (deneme aşaması) LICENSE yok: karşılaştırma depoda koşar")
    assert LGPL_ISTISNASI in " ".join(lisans.read_text(encoding="utf-8").split())


def test_bayrak_kapaliyken_kapi_yok(bos_veritabani: str):
    with calisan_uygulama(bos_veritabani) as istemci:
        assert "sozlesme" not in istemci.get("/api/oturum").json()
        assert istemci.get("/api/mukellefler").status_code == 200
        assert istemci.get("/api/sozlesme").status_code == 404


def test_kabul_edilmeden_program_kullanilamaz(bos_veritabani: str):
    with calisan_uygulama(bos_veritabani, sozlesme=True) as istemci:
        assert istemci.get("/api/oturum").json()["sozlesme"] == {"gerekli": True}
        kapali = istemci.get("/api/mukellefler")
        assert (kapali.status_code, kapali.json()["kod"]) == (403, "sozlesme_kabul_edilmedi")
        assert istemci.post("/api/mukellefler", json={"unvan": "A Ltd", "vkn": "1234567890"}, headers=BASLIK).status_code == 403
        metin = istemci.get("/api/sozlesme").json()
        assert (metin["surum"], metin["kabul_edildi"], metin["ozet"]) == (sozlesme_metni.SURUM, False, sozlesme_metni.ozet())
        assert "Yasaklar" in metin["metin"]
        assert istemci.post("/api/sozlesme/kabul", json={"surum": sozlesme_metni.SURUM, "okudum": False}, headers=BASLIK).status_code == 400
        eski = istemci.post("/api/sozlesme/kabul", json={"surum": "eski-surum", "okudum": True}, headers=BASLIK)
        assert (eski.status_code, eski.json()["kod"]) == (409, "sozlesme_degisti")
        assert istemci.get("/api/mukellefler").status_code == 403, "eski sürümün kabulü kapıyı açmaz"
        assert istemci.post("/api/sozlesme/kabul", json={"surum": sozlesme_metni.SURUM, "okudum": True}, headers=BASLIK).status_code == 200
        assert istemci.get("/api/mukellefler").status_code == 200 and istemci.get("/api/oturum").json()["sozlesme"] == {"gerekli": False}
        # (ek istemciler `with` olmadan: kapanışları uygulamayı da kapatırdı)
        ikinci, ucuncu = TestClient(istemci.app), TestClient(istemci.app)
        assert giris(ikinci).status_code == 200, "aynı kullanıcı yeniden giriyor: her açılışta yeniden sorulur"
        assert ikinci.get("/api/mukellefler").status_code == 403
        assert giris(ucuncu).status_code == 200
        assert ucuncu.post("/api/sozlesme/kabul", json={"surum": sozlesme_metni.SURUM, "okudum": True}, headers=BASLIK).status_code == 200
        assert ikinci.get("/api/mukellefler").status_code == 403, "aynı anda açık başka oturumun kabulü bu oturumu açmaz (oturum başına)"
        assert ikinci.post("/api/oturum/cikis", headers=BASLIK).status_code == 200, "çıkış kabulsüz de çalışır"
    with psycopg.connect(bos_veritabani) as bag:
        assert bag.execute("SELECT ayrinti->>'surum', ayrinti->>'ozet' FROM denetim_kaydi WHERE islem = 'sozlesme_kabul'").fetchall() == [
            (sozlesme_metni.SURUM, sozlesme_metni.ozet())] * 2, "her kabul hukuki iz olarak kayıtlı"
