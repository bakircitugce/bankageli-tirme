"""
Lisans aracı (T-31 2. parça; araclar/lisans/, yalnız Geliştirici'de): gizli anahtar parolayla şifreli yazılır, var olan dosyanın üstüne
yazılmaz, kısa parola kabul edilmez, yanlış parolayla açılmaz; üretilen lisans programın açık anahtarıyla doğrulanır ve kurulum numarası
elle yazıldığı gibi düzeltilir; tanınmayan numara, boş büro, bitişi başlangıçtan önce olan lisans üretilmez; komut satırı parolayı
ortamdan alır, hatada sıfırdan farklı döner. Aylık yenileme (K-54): yeni anahtar eski anahtarın kurulum, büro ve iziyle; elle
değiştirilmiş ya da başka gizli anahtarla imzalanmış metinden yenisi üretilmez. T-41: buradaki numaralar izsiz (geliştirme);
komut satırında izsiz numaraya anahtar yalnız --izsiz ile (gizli paket izi testleri: test_lisans_araci_iz.py).
Kırılırsa: gizli anahtar açıkta ya da üstüne yazılarak kaybolur, yanlış kuruluma ya da bozuk lisans büroya gider, yenilemede büro adı
ya da kurulum numarası sessizce değişir.
"""

from __future__ import annotations

import importlib.util
from datetime import date
from pathlib import Path

import pytest
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from test_lisans import _harf_degistir
from uygulama.lisans import imza

_YOL = Path(__file__).resolve().parents[2] / "araclar" / "lisans" / "lisans_araci.py"
if not _YOL.exists() and not (Path(__file__).resolve().parents[2] / ".git").exists():
    # 🔴 Kutuda (kutu/arka-uc.Dockerfile, deneme aşaması) araç bilerek yok: araclar/ hiçbir imaja girmez (.dockerignore). Depoda araç
    # yoksa test atlanmaz, açık hata verir (aşağıdaki yükleme).
    pytest.skip("lisans aracı kutuda yok (bilerek: araclar/ hiçbir imaja girmez)", allow_module_level=True)
_TANIM = importlib.util.spec_from_file_location("lisans_araci", _YOL)
assert _TANIM is not None and _TANIM.loader is not None
arac = importlib.util.module_from_spec(_TANIM)
_TANIM.loader.exec_module(arac)
PAROLA = "deneme-parolasi-2026"


def test_gizli_anahtar_sifreli_ve_korunur(tmp_path: Path):
    dosya = tmp_path / "anahtar" / "gizli.pem"
    with pytest.raises(arac.AracHatasi, match="en az 12"):
        arac.anahtar_olustur(dosya, "kisa-parola")
    acik = arac.anahtar_olustur(dosya, PAROLA)
    assert imza.acik_anahtar_gecerli(acik)
    assert b"ENCRYPTED PRIVATE KEY" in dosya.read_bytes(), "gizli anahtar diskte açık durmaz"
    eski = dosya.read_bytes()
    with pytest.raises(arac.AracHatasi, match="üzerine yazılmaz"):
        arac.anahtar_olustur(dosya, PAROLA)
    assert dosya.read_bytes() == eski
    with pytest.raises(arac.AracHatasi, match="parola yanlış"):
        arac.gizli_anahtar(dosya, "yanlis-parola-2026")
    assert imza.acik_anahtar_yazisi(arac.gizli_anahtar(dosya, PAROLA)) == acik


def test_lisans_uretimi(tmp_path: Path):
    dosya = tmp_path / "gizli.pem"
    acik = arac.anahtar_olustur(dosya, PAROLA)
    gizli = arac.gizli_anahtar(dosya, PAROLA)
    metin, lisans = arac.uret(gizli, "bpsv 19mt ed4v q7f4 weyo", " Deneme Bürosu ", date(2027, 1, 31), date(2026, 12, 1), "L-1")
    assert imza.coz(metin, acik) == lisans
    assert (lisans.kurulum, lisans.buro, lisans.no) == ("BPSV-19MT-ED4V-Q7F4-WEY0", "Deneme Bürosu", "L-1"), "numara düzeltildi (O → 0)"
    assert arac.incele(metin, acik)["imza"] == "tutuyor" and arac.incele(metin)["kurulum"] == lisans.kurulum
    with pytest.raises(arac.AracHatasi, match="imzası tutmuyor"):
        arac.incele(metin, imza.acik_anahtar_yazisi(Ed25519PrivateKey.generate()))
    for kurulum, buro, bitis, eslesme in (("ABCD-EFGH", "B", date(2027, 1, 1), "kurulum numarası"), ("BPSV-19MT-ED4V-Q7F4-WEY0", " ", date(2027, 1, 1), "büro"),
                                          ("BPSV-19MT-ED4V-Q7F4-WEY0", "B", date(2026, 11, 30), "önce olamaz")):
        with pytest.raises(arac.AracHatasi, match=eslesme):
            arac.uret(gizli, kurulum, buro, bitis, date(2026, 12, 1))


def test_komut_satiri(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]):
    monkeypatch.setenv("LISANS_PAROLASI", PAROLA)
    dosya = tmp_path / "gizli.pem"
    assert arac.ana(["anahtar-olustur", str(dosya)]) == 0
    acik = capsys.readouterr().out.strip().splitlines()[-1]
    assert arac.ana(["uret", str(dosya), "--kurulum", "BPSV-19MT-ED4V-Q7F4-WEY0", "--buro", "Deneme", "--gun", "30", "--baslangic", "01.12.2026",
                     "--izsiz"]) == 0
    satirlar = capsys.readouterr().out.strip().splitlines()
    lisans = imza.coz(satirlar[-1], acik)
    assert (lisans.baslangic, lisans.bitis) == (date(2026, 12, 1), date(2026, 12, 31))
    assert arac.ana(["uret", str(dosya), "--kurulum", "yanlis", "--buro", "Deneme", "--bitis", "2027-01-01"]) == 1
    assert "HATA:" in capsys.readouterr().err
    monkeypatch.setenv("LISANS_PAROLASI", "yanlis-parola-2026")
    assert arac.ana(["acik", str(dosya)]) == 1


def test_aylik_yenileme(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]):
    dosya = tmp_path / "gizli.pem"
    acik = arac.anahtar_olustur(dosya, PAROLA)
    gizli = arac.gizli_anahtar(dosya, PAROLA)
    eski, onceki = arac.uret(gizli, "BPSV-19MT-ED4V-Q7F4-WEY0", "Deneme Bürosu", date(2026, 11, 30), date(2026, 11, 1), "L-1", iz="buro-7")
    metin, lisans = arac.yenile(gizli, eski, date(2026, 12, 31), date(2026, 12, 1))
    assert imza.coz(metin, acik) == lisans
    assert (lisans.kurulum, lisans.buro, lisans.iz) == (onceki.kurulum, "Deneme Bürosu", "buro-7"), "kurulum, büro ve iz eski anahtardan"
    assert (lisans.baslangic, lisans.bitis, lisans.no != onceki.no) == (date(2026, 12, 1), date(2026, 12, 31), True)
    baska = Ed25519PrivateKey.generate()
    for bozuk in (_harf_degistir(eski, 1), imza.imzala(onceki, baska), "CONSTAT-LISANS-1.abc"):
        with pytest.raises(arac.AracHatasi, match="eski anahtar"):
            arac.yenile(gizli, bozuk, date(2026, 12, 31), date(2026, 12, 1))
    monkeypatch.setenv("LISANS_PAROLASI", PAROLA)
    assert arac.ana(["yenile", str(dosya), f" {eski[:90]}\n{eski[90:]} ", "--gun", "30", "--baslangic", "01.12.2026", "--izsiz"]) == 0
    yeni = imza.coz(capsys.readouterr().out.strip().splitlines()[-1], acik)
    assert (yeni.kurulum, yeni.buro, yeni.baslangic, yeni.bitis) == (onceki.kurulum, onceki.buro, date(2026, 12, 1), date(2026, 12, 31))
    assert arac.ana(["yenile", str(dosya), "bozuk", "--bitis", "31.12.2026"]) == 1
    assert "eski anahtar" in capsys.readouterr().err
