"""
Banka günü fişi (T-9 c; K-27): onaylanan / elle bağlanan eşleşmeler 102 hesabı ve gün başına TEK fişe girer — faturalı ödemede karşı hesap
faturanın kaydındaki cari, POS 108, banka gideri 780, transfer 102 üst hesabı (müşavir seçer); "yok" fişe girmez; her gün bir belge (aynı
gün ikinci belge olmaz), öneri onay kuyruğuna düşer, güven en çok orta; onaylanmış fişi olan güne dokunulmaz; bayrak kapalıyken 404.
Kırılırsa: banka hareketi kayda dönmez (müşavir elle girer), yanlış cariye ya da tek yönlü yazılır, onaylı fiş sessizce değişir.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal

import psycopg

from efatura_fikstur import MUKELLEF_VKN, fatura_xml
from ekstre_fikstur import ziraat_gibi_xlsx
from mizan_fikstur import mizan_calisma_kitabi
from uygulama.aktarim.luca import fis_aciklamasi
from uygulama.oneri.banka import banka_oneri_uret
from yardimci import BASLIK, calisan_uygulama

HAM = {**BASLIK, "Content-Type": "application/octet-stream"}
HAREKETLER = [
    ("07.10.2026", "F1", "-15.432,00", "4.568,00", "HAVALE YILDIZ YEM SAN A.S."),
    ("08.10.2026", "F2", "-12,50", "4.555,50", "EFT UCRETI"),
    ("09.10.2026", "F3", "+1.200,00", "5.755,50", "POS TAHSILAT 123"),
    ("10.10.2026", "F4", "-999,00", "4.756,50", "BILINMEYEN ODEME"),
]
BAYRAKLAR = {"efatura_okuma": True, "ekstre_okuma": True, "banka_eslestirme": True, "mizan_ice_aktarma": True, "kayit_onerisi": True, "onay_kuyrugu": True}


def _kur(istemci, onaylanmayan: str = "") -> str:
    m = istemci.post("/api/mukellefler", json={"unvan": "Örnek Gıda Ltd.", "vkn": MUKELLEF_VKN}, headers=BASLIK).json()["id"]
    assert istemci.post(f"/api/mukellefler/{m}/mizan", content=mizan_calisma_kitabi(), headers={**HAM, "X-Dosya-Adi": "mizan.xlsx"}).status_code == 200
    istemci.post(f"/api/mukellefler/{m}/belgeler", content=fatura_xml(), headers={**HAM, "X-Dosya-Adi": "f.xml"})
    istemci.post(f"/api/mukellefler/{m}/ekstreler", content=ziraat_gibi_xlsx(devir="20.000,00", hareketler=HAREKETLER), headers={**HAM, "X-Dosya-Adi": "e.xlsx"})
    istemci.post(f"/api/mukellefler/{m}/eslestir", headers=BASLIK)
    for e in istemci.get(f"/api/mukellefler/{m}/eslesmeler").json()["eslesmeler"]:
        if e["tur"] != "yok" and e["aciklama"] != onaylanmayan:
            assert istemci.post(f"/api/mukellefler/{m}/eslesmeler/{e['id']}/onayla", headers=BASLIK).status_code == 200
    return m


def _banka_onerileri(istemci) -> dict[str, dict]:
    return {o["tarih"]: o for o in istemci.get("/api/onay/kuyruk").json()["oneriler"] if o["tur"] == "banka"}


def test_bayrak_kapaliyken_uc_yok(bos_veritabani: str):
    with calisan_uygulama(bos_veritabani, **BAYRAKLAR) as istemci:
        m = istemci.post("/api/mukellefler", json={"unvan": "A Ltd", "vkn": MUKELLEF_VKN}, headers=BASLIK).json()["id"]
        assert istemci.post(f"/api/mukellefler/{m}/banka-fisleri", headers=BASLIK).status_code == 404
        assert istemci.get("/api/oturum").json()["ozellikler"]["banka_fisi"] is False


def test_gun_basina_fis_karsi_hesaplar_ve_kilitli_gun(bos_veritabani: str):
    with calisan_uygulama(bos_veritabani, banka_fisi=True, **BAYRAKLAR) as istemci:
        m = _kur(istemci, onaylanmayan="POS TAHSILAT 123")
        ilk = istemci.post(f"/api/mukellefler/{m}/banka-fisleri", headers=BASLIK).json()
        assert (ilk["gun"], ilk["hareket"]) == (2, 2), "onaylanmamış (öneri durumundaki) eşleşme fişe girmez"
        pos = next(e for e in istemci.get(f"/api/mukellefler/{m}/eslesmeler").json()["eslesmeler"] if e["aciklama"] == "POS TAHSILAT 123")
        assert istemci.post(f"/api/mukellefler/{m}/eslesmeler/{pos['id']}/onayla", headers=BASLIK).status_code == 200
        yok = next(e for e in istemci.get(f"/api/mukellefler/{m}/eslesmeler").json()["eslesmeler"] if e["aciklama"] == "BILINMEYEN ODEME")
        assert istemci.post(f"/api/mukellefler/{m}/hareketler/{yok['hareket_id']}/esle", json={"tur": "yok"}, headers=BASLIK).status_code == 200
        sonuc = istemci.post(f"/api/mukellefler/{m}/banka-fisleri", headers=BASLIK).json()
        assert sonuc == {"gun": 3, "hareket": 3, "oneri": 3, "kilitli_gun": 0, "hesapsiz_hareket": 0}, "elle 'yok' işaretlenen hareket de fişe girmez"
        # (T-17 kapalı: kuyrukta belge türü yine gelir — ekran banka fişini fatura sanmasın)
        oneriler = _banka_onerileri(istemci)
        assert set(oneriler) == {"2026-10-07", "2026-10-08", "2026-10-09"}
        odeme = {s["hesap_kodu"]: (s["borc"], s["alacak"]) for s in oneriler["2026-10-07"]["satirlar"]}
        cari = next(k for k in odeme if k.startswith("320"))
        belge = next(b for b in istemci.get(f"/api/mukellefler/{m}/belgeler").json()["belgeler"])
        fatura_carisi = next(s["hesap_kodu"] for s in istemci.get(f"/api/mukellefler/{m}/belgeler/{belge['id']}/oneri").json()["satirlar"]
                             if s["hesap_kodu"].startswith("320"))
        assert cari == fatura_carisi and cari != "320", "karşı hesap faturanın carisi (üst hesap değil)"
        assert odeme == {cari: ("15432.00", "0.00"), "102.01.001": ("0.00", "15432.00")}, "ödeme: satıcının carisi borç, banka alacak"
        assert oneriler["2026-10-07"]["kaynak"] == "banka" and Decimal(oneriler["2026-10-07"]["guven"]) <= Decimal("0.80")
        assert oneriler["2026-10-07"]["odenecek"] == "15432.00", "tutar fişin toplamı (çıkış da sayılır; 0 görünmesin)"
        masraf = {s["hesap_kodu"][:3]: (s["borc"], s["alacak"]) for s in oneriler["2026-10-08"]["satirlar"]}
        assert masraf == {"780": ("12.50", "0.00"), "102": ("0.00", "12.50")}, "banka gideri 780"
        pos = {s["hesap_kodu"][:3]: (s["borc"], s["alacak"]) for s in oneriler["2026-10-09"]["satirlar"]}
        assert pos == {"102": ("1200.00", "0.00"), "108": ("0.00", "1200.00")}, "POS yatışı: banka borç, 108 alacak"
        with psycopg.connect(bos_veritabani) as bag:
            assert bag.execute("SELECT count(*) FROM belgeler WHERE tur = 'banka'").fetchone()[0] == 3
            assert bag.execute("SELECT ayrinti FROM denetim_kaydi WHERE islem = 'banka_fisleri' ORDER BY id DESC LIMIT 1").fetchone()[0]["oneri"] == 3
        # Ödeme gününün fişi onaylanır: yeniden hazırlamada o güne dokunulmaz, aynı gün ikinci belge olmaz
        assert istemci.post(f"/api/onay/{oneriler['2026-10-07']['id']}/onayla", headers=BASLIK).status_code == 200
        with psycopg.connect(bos_veritabani) as bag:  # onaydan sonra hareketin açıklaması değişmiş olsun: onaylı günün belgesi yine eskisi
            bag.execute("UPDATE ekstre_hareketleri SET aciklama = 'SONRADAN DEGISTI' WHERE aciklama = 'HAVALE YILDIZ YEM SAN A.S.'")
        ikinci = istemci.post(f"/api/mukellefler/{m}/banka-fisleri", headers=BASLIK).json()
        assert (ikinci["gun"], ikinci["kilitli_gun"], ikinci["oneri"]) == (3, 1, 2)
        with psycopg.connect(bos_veritabani) as bag:
            assert bag.execute("SELECT count(*) FROM belgeler WHERE tur = 'banka'").fetchone()[0] == 3
            icerik = bag.execute("SELECT icerik FROM belgeler WHERE tur = 'banka' AND tarih = '2026-10-07'").fetchone()[0]
            assert icerik["hareketler"][0]["aciklama"] == "HAVALE YILDIZ YEM SAN A.S.", "onaylı günün içeriğine dokunulmaz (K-20)"


def test_oneri_motoru_transfer_ve_carisiz_hareket_ust_hesaba_nedeniyle():
    gun = {"hesap": "102.01.001", "hesap_adi": "ZİRAAT", "tarih": "2026-10-07", "hareketler": [
        {"hareket_id": "h1", "tur": "transfer", "tutar": "-500.00", "aciklama": "KENDI HESABIMA VIRMAN", "karsi": None},
        {"hareket_id": "h2", "tur": "cari", "tutar": "300.00", "aciklama": "GELEN HAVALE", "karsi": None}]}
    o = banka_oneri_uret(gun, None, date(2026, 11, 21))
    s = [(x.hesap_kodu, str(x.borc), str(x.alacak), x.yeni_hesap) for x in o.satirlar]
    assert s == [("102", "500.00", "0.00", True), ("102.01.001", "0.00", "500.00", False), ("102.01.001", "300.00", "0.00", False), ("120", "0.00", "300.00", True)]
    assert {"banka_transfer", "banka_cari_yok"} <= {n.kod for n in o.nedenler} and o.guven < Decimal("0.80")
    assert next(k for k in o.kontroller if k.kod == "borc_alacak").sonuc == "gecti"


def test_luca_aciklamasi():
    assert fis_aciklamasi({"belge_turu": "banka", "numara": "102.01.001", "karsi_taraf_unvan": "Ziraat Bankası", "tur": "olagan", "yon": "giden"}) == \
        "Banka 102.01.001 · Ziraat Bankası"
