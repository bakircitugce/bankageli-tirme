"""
Z raporu uçları (iş listesi 6) — motor yerine sahte sayfa (zraporu_fikstur): bayrak kapalıyken 404; tutarlı Z raporu fotoğrafıyla
saklanır, belge olur, kayıt önerisi (100 nakit, 108 kart, 600 ve 391 oran oran; borç = alacak) onay kuyruğuna düşer; aynı fotoğraf ikinci
kez 409; okunamayan alan boş kalır, müşavir düzeltince belge olur, tutarsızlaşınca öneri kuyruktan çekilir; motor yoksa fotoğraf yine
saklanır; görüntü olmayan dosya 400; onaylanmış kaydı olan Z düzeltilmez (409); aynı cihazın aynı Z no'su ikinci belge olmaz; kümülatif
zincir; Luca dosyasında "ZR" ve "Z raporu 42"; denetim kayıtları.

Kırılırsa: tutmayan Z raporu kayda gider; aynı Z iki kez satış olarak yazılır; onaylı kayıt sessizce değişir; motor yokken fotoğraf kaybolur.
"""

from __future__ import annotations

import io
from decimal import Decimal

import openpyxl
import psycopg
import pytest
from PIL import Image

from efatura_fikstur import MUKELLEF_VKN
from goruntu_fikstur import jpeg_yaz
from mizan_fikstur import mizan_calisma_kitabi
from uygulama.goruntu import satirlar
from uygulama.goruntu.motor import GoruntuHatasi
from uygulama.zraporu import tutar
from yardimci import BASLIK, calisan_uygulama
from zraporu_fikstur import Z_SATIRLARI, sahte_sayfa

HAM = {**BASLIK, "Content-Type": "application/octet-stream", "X-Dosya-Adi": "z.jpg"}
BAYRAKLAR = {"mizan_ice_aktarma": True, "efatura_okuma": True, "kayit_onerisi": True, "onay_kuyrugu": True, "kayit_donemi": True, "luca_aktarim": True}


def _foto(renk: int = 255) -> bytes:
    return jpeg_yaz(Image.new("L", (40, 30), renk))


@pytest.fixture
def ortam(bos_veritabani: str, monkeypatch: pytest.MonkeyPatch):
    sayfalar = {"sayfa": sahte_sayfa()}
    monkeypatch.setattr(satirlar, "sayfa_okumasi", lambda resim, no: sayfalar["sayfa"])  # fotoğraf gerçekten açılır; yalnız motor sahte
    monkeypatch.setattr(tutar.hucre, "hucre_yeniden_oku", lambda *a, **k: "")
    with calisan_uygulama(bos_veritabani, z_raporu_okuma=True, **BAYRAKLAR) as istemci:
        m = istemci.post("/api/mukellefler", json={"unvan": "Örnek Gıda Ltd.", "vkn": MUKELLEF_VKN}, headers=BASLIK).json()["id"]
        assert istemci.post(f"/api/mukellefler/{m}/mizan", content=mizan_calisma_kitabi(),
                            headers={**BASLIK, "Content-Type": "application/octet-stream", "X-Dosya-Adi": "mizan.xlsx"}).status_code == 200
        yield istemci, m, sayfalar


def _yukle(istemci, m: str, foto: bytes):  # type: ignore[no-untyped-def]
    return istemci.post(f"/api/mukellefler/{m}/zraporlari", content=foto, headers=HAM)


def test_bayrak_kapaliyken(bos_veritabani: str):
    with calisan_uygulama(bos_veritabani, **BAYRAKLAR) as istemci:
        assert istemci.get("/api/oturum").json()["ozellikler"]["z_raporu_okuma"] is False
        m = istemci.post("/api/mukellefler", json={"unvan": "A Ltd", "vkn": MUKELLEF_VKN}, headers=BASLIK).json()["id"]
        assert istemci.get(f"/api/mukellefler/{m}/zraporlari").status_code == 404
        assert _yukle(istemci, m, _foto()).status_code == 404


def test_tutarli_z_belge_olur_oneri_kuyruga_duser(ortam, bos_veritabani: str):
    istemci, m, _ = ortam
    cevap = _yukle(istemci, m, _foto())
    assert cevap.status_code == 200, cevap.text
    z = cevap.json()
    assert (z["durum"], z["alanlar"]["toplam"], z["alanlar"]["z_no"], z["belge_id"] is not None, z["kayit_id"]) == ("tutarli", "1301.00", "42", True, None)
    gorsel = istemci.get(f"/api/mukellefler/{m}/zraporlari/{z['id']}/gorsel")
    assert gorsel.status_code == 200 and gorsel.headers["content-type"] == "image/jpeg" and gorsel.content == _foto()
    oneri = next(o for o in istemci.get("/api/onay/kuyruk").json()["oneriler"] if o["belge_id"] == z["belge_id"])
    assert (oneri["tur"], oneri["numara"], oneri["kaynak"]) == ("z_raporu", "42", "z_raporu")
    satirlar_ = {(s["hesap_kodu"][:3], s["borc"], s["alacak"]) for s in oneri["satirlar"]}
    assert {("100", "301.00", "0.00"), ("108", "1000.00", "0.00")} <= satirlar_
    assert sum(Decimal(s["alacak"]) for s in oneri["satirlar"] if s["hesap_kodu"].startswith("600")) == Decimal("1100.00"), "matrah = brüt − KDV"
    assert sum(Decimal(s["alacak"]) for s in oneri["satirlar"] if s["hesap_kodu"].startswith("391")) == Decimal("201.00")
    assert sum(Decimal(s["borc"]) for s in oneri["satirlar"]) == sum(Decimal(s["alacak"]) for s in oneri["satirlar"]) == Decimal("1301.00")
    assert istemci.get(f"/api/mukellefler/{m}/belgeler").json()["belgeler"] == [], "Z raporu fatura listesine karışmaz"
    tekrar = _yukle(istemci, m, _foto())
    assert (tekrar.status_code, tekrar.json()["kod"]) == (409, "z_mukerrer")
    # Onay → kayıt; onaylı Z düzeltilmez ve silinmez; Luca dosyasında ZR
    assert istemci.post(f"/api/onay/{oneri['id']}/onayla", headers=BASLIK).status_code == 200
    duzelt = istemci.post(f"/api/mukellefler/{m}/zraporlari/{z['id']}/duzelt", json={"alanlar": z["alanlar"]}, headers=BASLIK)
    assert (duzelt.status_code, duzelt.json()["kod"]) == (409, "kayit_var")
    assert istemci.post(f"/api/mukellefler/{m}/zraporlari/{z['id']}/sil", headers=BASLIK).json()["kod"] == "z_belgede"
    a = istemci.post(f"/api/mukellefler/{m}/aktarim", headers=BASLIK).json()["aktarimlar"][0]
    sayfa = openpyxl.load_workbook(io.BytesIO(istemci.get(f"/api/mukellefler/{m}/aktarim/{a['id']}/dosya").content)).worksheets[0]
    assert (sayfa.cell(row=2, column=3).value, sayfa.cell(row=2, column=11).value) == ("Z raporu 42", "ZR")
    with psycopg.connect(bos_veritabani) as bag:
        assert bag.execute("SELECT count(*) FROM denetim_kaydi WHERE islem = 'z_raporu_yukle'").fetchone()[0] == 1


def test_eksik_z_duzeltilince_belge_olur_tutarsizlasinca_oneri_cekilir(ortam):
    istemci, m, sayfalar = ortam
    sayfalar["sayfa"] = sahte_sayfa(degistir={"*200,00": "*209,00"})  # %20 KDV yanlış okunmuş: dağılım çözülmez
    z = _yukle(istemci, m, _foto()).json()
    assert (z["durum"], z["belge_id"], z["alanlar"]["kdv_dagilimi"]) == ("eksik", None, [])
    alanlar = {**z["alanlar"], "kdv_dagilimi": [{"oran": 1, "brut": "101.00", "kdv": "1.00"}, {"oran": 20, "brut": "1200.00", "kdv": "200.00"}]}
    duzelt = istemci.post(f"/api/mukellefler/{m}/zraporlari/{z['id']}/duzelt", json={"alanlar": alanlar}, headers=BASLIK).json()
    assert duzelt["durum"] == "tutarli" and duzelt["belge_id"]
    assert any(o["belge_id"] == duzelt["belge_id"] for o in istemci.get("/api/onay/kuyruk").json()["oneriler"])
    bozuk = {**alanlar, "odemeler": {"nakit": "300.00", "kredi_karti": "1000.00"}}
    sonra = istemci.post(f"/api/mukellefler/{m}/zraporlari/{z['id']}/duzelt", json={"alanlar": bozuk}, headers=BASLIK).json()
    assert sonra["durum"] == "tutmuyor" and next(k for k in sonra["kontroller"] if k["kod"] == "odeme_toplami")["sonuc"] == "hata"
    assert not any(o["belge_id"] == duzelt["belge_id"] for o in istemci.get("/api/onay/kuyruk").json()["oneriler"]), "tutmayan Z kuyrukta kalmaz"
    hatali = istemci.post(f"/api/mukellefler/{m}/zraporlari/{z['id']}/duzelt", json={"alanlar": {**alanlar, "toplam": "1.301,00"}}, headers=BASLIK)
    assert (hatali.status_code, hatali.json()["kod"], hatali.json()["alan"]) == (400, "z_alan_gecersiz", "toplam")


def test_motor_yoksa_fotograf_saklanir_goruntu_degilse_400(ortam, monkeypatch: pytest.MonkeyPatch):
    istemci, m, _ = ortam

    def motorsuz(resim: object, no: int):  # type: ignore[no-untyped-def]
        raise GoruntuHatasi("motor_yok", "yok")

    monkeypatch.setattr(satirlar, "sayfa_okumasi", motorsuz)
    z = _yukle(istemci, m, _foto()).json()
    assert (z["durum"], z["alanlar"]["toplam"], z["okuma"]["hata"]) == ("eksik", None, "motor_yok")
    assert istemci.get(f"/api/mukellefler/{m}/zraporlari/{z['id']}/gorsel").content == _foto(), "motor yokken de fotoğraf saklanır"
    assert istemci.post(f"/api/mukellefler/{m}/zraporlari/{z['id']}/sil", headers=BASLIK).json() == {"silindi": z["id"]}
    cevap = istemci.post(f"/api/mukellefler/{m}/zraporlari", content=b"GIF89a", headers=HAM)  # görüntü değil: gerçek açıcı reddeder
    assert (cevap.status_code, cevap.json()["kod"], cevap.json()["neden"]) == (400, "z_okunamadi", "bicim")


def test_ayni_z_ikinci_belge_olmaz_kumulatif_zincir(ortam):
    istemci, m, sayfalar = ortam
    sayfalar["sayfa"] = sahte_sayfa([(s, "*122.155,78" if s == "KÜM. TOPLAM" else "*12.144,67" if s == "KÜM. TOPKDV" else g)
                                     for s, g in Z_SATIRLARI if not s.startswith("Z NO")] + [("Z NO: 0041", "")])
    onceki = _yukle(istemci, m, _foto(250)).json()
    assert onceki["alanlar"]["z_no"] == "41" and onceki["durum"] == "tutarli"
    sayfalar["sayfa"] = sahte_sayfa()
    z = _yukle(istemci, m, _foto(240)).json()
    assert next(k for k in z["kontroller"] if k["kod"] == "kumulatif") == {"kod": "kumulatif", "sonuc": "gecti", "ayrinti": {"onceki_z": "41"}}
    ayni = _yukle(istemci, m, _foto(230)).json()  # başka fotoğraf, aynı cihaz ve Z no
    assert ayni["durum"] == "tutmuyor" and ayni["belge_id"] is None and any(k["kod"] == "mukerrer_z" for k in ayni["kontroller"])
