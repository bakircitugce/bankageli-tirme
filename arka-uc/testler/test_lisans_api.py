"""
Lisans uçları ve kapısı (T-31 2. parça, K-52): lisans zorunlu değilken kapı yok, uç 404, gövdede alan yok. Zorunluyken anahtarsız hiçbir veri
ucu açılmaz (403 lisans_gecersiz, nedenle); oturum ve lisans uçları açık (kurulum numarası görünür); başka kurulumun, süresi dolmuş,
başlamamış ya da bozuk anahtar kaydedilmez (400 lisans_reddedildi, nedenle) ve eski durum kalır; geçerli anahtar kaydedilince program
hemen açılır; kayıt ve durum değişimleri denetim kaydında; personel anahtar giremez. Saat bir günden fazla geri alınırsa program
kapanır, yeni anahtar kaydı saati sıfırlar; saat sayacı (K-57) program açıkken azar azar geri almayı da yakalar. Bitiş uyarısı
anahtarın süresine göre: yıllıkta 30, aylıkta 7 gün kala (K-54). Teslim paketinde (PAKET) ortam ayarı lisansı kapatamaz, başka açık
anahtara çeviremez. Kurulum numarası açılıştan açılışa aynı kalır.
Kırılırsa: lisanssız ya da süresi dolmuş kurulumda program çalışır, saat geri alınarak süre uzar, büro geçerli anahtarı giremez ya da
pakette lisans bir ortam satırıyla kapatılır.
"""

from __future__ import annotations

from datetime import date, datetime, timedelta
from pathlib import Path

import psycopg
import pytest
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from fastapi.testclient import TestClient

from test_lisans import NUMARA_DESENI, _harf_degistir
from uygulama import kullanicilar
from uygulama.donem.servis import TURKIYE
from uygulama.lisans import imza, kapi, muhur, muhur_listesi, paket
from yardimci import BASLIK, calisan_uygulama, giris

GIZLI = Ed25519PrivateKey.generate()
ACIK = imza.acik_anahtar_yazisi(GIZLI)
ZORUNLU = {"lisans_zorunlu": True, "lisans_acik_anahtar": ACIK}


def _bugun() -> date:
    return datetime.now(TURKIYE).date()


def _anahtar(kurulum: str, gun: int = 40, baslangic: date | None = None, gizli: Ed25519PrivateKey = GIZLI, no: str = "L-TEST-1") -> str:
    return imza.imzala(imza.Lisans(no, "Deneme Bürosu", kurulum, baslangic or _bugun() - timedelta(days=1), _bugun() + timedelta(days=gun)), gizli)


def gecerli_muhur(monkeypatch: pytest.MonkeyPatch, klasor: Path) -> None:
    """T-43: teslim paketi mühürsüz açılmaz — paket kipindeki testlere tutan küçük bir mühür."""
    klasor.mkdir(parents=True, exist_ok=True)
    (klasor / "baslat.py").write_text("print()\n", encoding="utf-8")
    monkeypatch.setattr(muhur_listesi, "KLASORLER", {str(klasor): muhur.ozetler(str(klasor))})


def _kaydet(istemci: TestClient, anahtar: str):  # type: ignore[no-untyped-def]
    return istemci.post("/api/lisans", json={"anahtar": anahtar}, headers=BASLIK)


def test_zorunlu_degilken_kapi_yok(bos_veritabani: str):
    with calisan_uygulama(bos_veritabani) as istemci:
        assert "lisans" not in istemci.get("/api/oturum").json()
        assert istemci.get("/api/mukellefler").status_code == 200
        assert istemci.get("/api/lisans").status_code == 404
        assert _kaydet(istemci, "x").status_code == 404
    with psycopg.connect(bos_veritabani) as bag:
        assert bag.execute("SELECT count(*) FROM lisans_durumu").fetchone()[0] == 0, "kapı hiç çalışmadı"


def test_anahtarsiz_program_acilmaz_gecerli_anahtarla_acilir(bos_veritabani: str):
    with calisan_uygulama(bos_veritabani, **ZORUNLU) as istemci:
        assert istemci.get("/api/oturum").json()["lisans"] == {"gecerli": False, "neden": "lisans_yok", "kalan_gun": None, "uyari": False}
        kapali = istemci.get("/api/mukellefler")
        assert (kapali.status_code, kapali.json()["kod"], kapali.json()["neden"]) == (403, "lisans_gecersiz", "lisans_yok")
        assert istemci.post("/api/mukellefler", json={"unvan": "A Ltd", "vkn": "1234567890"}, headers=BASLIK).status_code == 403
        durum = istemci.get("/api/lisans").json()
        kurulum = durum["kurulum"]
        assert NUMARA_DESENI.fullmatch(kurulum) and (durum["gecerli"], durum["lisans"], durum["uyari_gunu"]) == (False, None, 30)
        reddedilenler = {
            "baska_kurulum": _anahtar("ABCD-EFGH-JKMN-PQRS-TVWX"),
            "suresi_doldu": _anahtar(kurulum, gun=-1, baslangic=_bugun() - timedelta(days=30)),
            "henuz_baslamadi": _anahtar(kurulum, baslangic=_bugun() + timedelta(days=2)),
            "gecersiz": _harf_degistir(_anahtar(kurulum), 1),
        }
        for neden, anahtar in reddedilenler.items():
            cevap = _kaydet(istemci, anahtar)
            assert (cevap.status_code, cevap.json()["kod"], cevap.json()["neden"]) == (400, "lisans_reddedildi", neden), neden
        assert _kaydet(istemci, imza.imzala(imza.Lisans("L-X", "B", kurulum, _bugun(), _bugun()), Ed25519PrivateKey.generate())).json()["neden"] == "gecersiz"
        assert istemci.get("/api/mukellefler").status_code == 403, "reddedilen anahtar kapıyı açmaz"
        anahtar = _anahtar(kurulum)
        cevap = _kaydet(istemci, anahtar[:120] + "\n" + anahtar[120:])
        assert cevap.status_code == 200, cevap.text
        assert (cevap.json()["gecerli"], cevap.json()["kalan_gun"], cevap.json()["lisans"]["no"]) == (True, 40, "L-TEST-1")
        assert istemci.get("/api/mukellefler").status_code == 200, "kaydedilince hemen açılır (saklanan sonuç silindi)"
        assert istemci.get("/api/oturum").json()["lisans"] == {"gecerli": True, "neden": None, "kalan_gun": 40, "uyari": False}
    with psycopg.connect(bos_veritabani) as bag:
        assert bag.execute("SELECT lisans FROM lisans_durumu").fetchone()[0] == anahtar, "boşluk ve satır sonu atılarak kaydedildi"
        assert bag.execute("SELECT hedef, kim, ayrinti->>'bitis' FROM denetim_kaydi WHERE islem = 'lisans_kaydet'").fetchall() == [
            ("L-TEST-1", "yonetici", (_bugun() + timedelta(days=40)).isoformat())]
        assert bag.execute("SELECT ayrinti->>'onceki', ayrinti->>'simdi' FROM denetim_kaydi WHERE islem = 'lisans_durumu' ORDER BY zaman, id").fetchall() == [
            (None, "lisans_yok"), ("lisans_yok", "gecerli")], "kilidin ne zaman devreye girip kalktığı sayılabilir"


def test_personel_anahtar_giremez(bos_veritabani: str):
    with calisan_uygulama(bos_veritabani, **ZORUNLU) as yonetici:
        with psycopg.connect(bos_veritabani) as bag:
            buro = bag.execute("SELECT id FROM burolar LIMIT 1").fetchone()[0]
            kullanicilar.kullanici_ekle(bag, buro, "ayse.y", "Ayşe Yılmaz", "Ayse-2026-gizli", "personel", 4)
        personel = TestClient(yonetici.app)  # (`with` olmadan: kapanışı uygulamayı da kapatırdı)
        assert giris(personel, "ayse.y", "Ayse-2026-gizli").status_code == 200
        kurulum = personel.get("/api/lisans").json()["kurulum"]
        cevap = _kaydet(personel, _anahtar(kurulum))
        assert (cevap.status_code, cevap.json()["kod"]) == (403, "yetki_yok")
        assert personel.get("/api/mukellefler").status_code == 403


def test_saat_geri_alinirsa_kapanir_yeni_kayit_saati_sifirlar(bos_veritabani: str):
    with calisan_uygulama(bos_veritabani, **ZORUNLU) as istemci:
        anahtar = _anahtar(istemci.get("/api/lisans").json()["kurulum"])
        assert _kaydet(istemci, anahtar).status_code == 200
        for ileri, acik in (("23 hours", True), ("2 days", False)):
            with psycopg.connect(bos_veritabani) as bag:  # program bu zamanı daha önce görmüş gibi: saat ondan geride
                bag.execute(f"UPDATE lisans_durumu SET son_gorulen = now() + interval '{ileri}'")
            istemci.app.state.lisans = None  # saklanan sonucu beklemeden
            cevap = istemci.get("/api/mukellefler")
            assert (cevap.status_code == 200) is acik, (ileri, cevap.text)
        assert cevap.json()["neden"] == "saat_geri_alinmis"
        istemci.app.state.lisans = None
        assert istemci.get("/api/oturum").json()["lisans"]["neden"] == "saat_geri_alinmis", "görülen en ileri zaman geri gitmez: kilit sürer"
        assert _kaydet(istemci, anahtar).status_code == 200, "anahtar yeniden kaydedilince saklanan zaman sıfırlanır"
        assert istemci.get("/api/mukellefler").status_code == 200


def test_saat_sayaci_program_acikken_geri_almayi_yakalar(bos_veritabani: str, monkeypatch: pytest.MonkeyPatch):
    """K-57: program açıkken geçen gerçek süre ayarlanamayan saatle sayılır. Burada sayaç ilerletilir, veritabanının (bilgisayarın)
    saati ilerlemez: saat geri alınmış gibi. Bir günden az fark açık kalır; bir günü geçince kapanır. Kapanınca ileri zaman saklanır:
    program yeniden açılınca (sayaç yok) kilit sürer. Anahtar yeniden kaydedilince sayaç ve saklanan zaman sıfırlanır.
    Kırılırsa: saat her gün bir günden az geri alınarak aylık anahtar aylarca kullanılır."""
    sayac = [1000.0]
    monkeypatch.setattr(kapi, "monoton", lambda: sayac[0])
    with calisan_uygulama(bos_veritabani, **ZORUNLU) as istemci:
        anahtar = _anahtar(istemci.get("/api/lisans").json()["kurulum"])
        assert _kaydet(istemci, anahtar).status_code == 200
        assert istemci.get("/api/mukellefler").status_code == 200  # sayaç bu denetimde başlar
        sayac[0] += 23 * 3600  # program açıkken 23 saat geçti, bilgisayarın saati yerinde: 23 saat geri alınmış gibi
        assert istemci.get("/api/mukellefler").status_code == 200, "bir günden az fark: pay içinde"
        sayac[0] += 2 * 3600  # toplam 25 saat
        kapali = istemci.get("/api/mukellefler")
        assert (kapali.status_code, kapali.json()["neden"]) == (403, "saat_geri_alinmis")
        istemci.app.state.lisans = istemci.app.state.lisans_saati = None  # program yeniden açılmış gibi: sayaç yok
        assert istemci.get("/api/oturum").json()["lisans"]["neden"] == "saat_geri_alinmis", "ileri zaman saklandı: kilit sürer"
        assert _kaydet(istemci, anahtar).status_code == 200, "anahtar yeniden kaydedilince sayaç ve saklanan zaman sıfırlanır"
        assert istemci.get("/api/mukellefler").status_code == 200


def test_bitis_uyarisi_anahtarin_suresine_gore(bos_veritabani: str):
    """K-54: yıllık anahtarda bitişe 30 gün kala, aylık anahtarda son 7 günde uyarı (sabit 30 gün aylık anahtarda hep uyarırdı);
    lisans ucu bu anahtarın eşiğini verir (Lisans sayfası kalan günü onunla renklendirir)."""
    with calisan_uygulama(bos_veritabani, **ZORUNLU) as istemci:
        kurulum = istemci.get("/api/lisans").json()["kurulum"]
        yil_once = _bugun() - timedelta(days=365)
        durumlar = (  # (başlangıç, bitişe kalan gün, beklenen eşik, uyarı)
            (yil_once, 31, 30, False), (yil_once, 30, 30, True), (yil_once, 0, 30, True),
            (_bugun(), 30, 7, False), (_bugun() - timedelta(days=22), 8, 7, False), (_bugun() - timedelta(days=23), 7, 7, True))
        for baslangic, gun, esik, uyari in durumlar:
            assert _kaydet(istemci, _anahtar(kurulum, gun=gun, baslangic=baslangic)).status_code == 200
            assert istemci.get("/api/oturum").json()["lisans"] == {"gecerli": True, "neden": None, "kalan_gun": gun, "uyari": uyari}, (gun, esik)
            assert istemci.get("/api/lisans").json()["uyari_gunu"] == esik, (gun, esik)


def test_pakette_ortam_ayari_lisansi_kapatamaz(bos_veritabani: str, monkeypatch: pytest.MonkeyPatch, tmp_path: Path):
    monkeypatch.setattr(paket, "PAKET", True)
    gecerli_muhur(monkeypatch, tmp_path / "muhur")
    monkeypatch.setattr(paket, "ACIK_ANAHTAR", ACIK)
    monkeypatch.setattr(paket, "IZ", "K7Q2M")  # T-41: teslim paketi izsiz açılmaz
    baska = Ed25519PrivateKey.generate()
    with calisan_uygulama(bos_veritabani, lisans_zorunlu=False, lisans_acik_anahtar=imza.acik_anahtar_yazisi(baska)) as istemci:
        assert istemci.get("/api/mukellefler").json()["kod"] == "lisans_gecersiz", "LISANS_ZORUNLU=false pakette işlemez"
        kurulum = istemci.get("/api/lisans").json()["kurulum"]
        assert _kaydet(istemci, _anahtar(kurulum, gizli=baska)).json()["neden"] == "gecersiz", "ortamdaki açık anahtar pakette işlemez"
        assert _kaydet(istemci, _anahtar(kurulum)).status_code == 200
        assert istemci.get("/api/mukellefler").status_code == 200


def test_kurulum_numarasi_acilistan_acilisa_ayni(bos_veritabani: str):
    with calisan_uygulama(bos_veritabani, **ZORUNLU) as istemci:
        ilk = istemci.get("/api/lisans").json()["kurulum"]
    with calisan_uygulama(bos_veritabani, **ZORUNLU) as istemci:
        assert istemci.get("/api/lisans").json()["kurulum"] == ilk
