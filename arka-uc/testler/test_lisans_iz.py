"""
Gizli paket izi (T-41, K-72): kurulum numarası teslim paketinin izini örtülü taşır — iz numaradan geri okunur (lisans aracı), numaranın
ilk 13 harfi kurulumun kimliğinden gelir, iz ve sağlama son 7 harfte; aynı izi taşıyan kurulumların numaraları ortak bir parça göstermez;
izsiz (geliştirme) numara T-31'deki gibidir; tek harfi yanlış yazılmış numaradan iz okunmaz. Programda: izli kurulumda numara izi taşır,
anahtar yalnız o pakette geçer (aynı veritabanı başka izli pakette açılınca numara değişir, kayıtlı anahtar "başka kurulum" olur); teslim
paketinde iz ortamla değiştirilemez; pakette iz yoksa ya da geçersizse, geliştirmede ayardaki iz geçersizse program açılmaz.
Kırılırsa: lisans aracı numaradan paketin kime verildiğini okuyamaz ya da yanlış büroyu gösterir, kopyalanan paket başka paketin
anahtarıyla açılır, izsiz teslim paketi kimse fark etmeden dolaşır ya da iz numarada açıkça (her kurulumda aynı harflerle) görünür.
"""

from __future__ import annotations

import uuid
from pathlib import Path

import psycopg
import pytest
from fastapi.testclient import TestClient

from test_lisans import NUMARA_DESENI
from test_lisans_api import ACIK, ZORUNLU, _anahtar, _kaydet, gecerli_muhur
from uygulama.ana import AcilisHatasi, uygulama_olustur
from uygulama.ayarlar import Ayarlar
from uygulama.lisans import iz, kontrol, paket
from yardimci import calisan_uygulama

SABIT = uuid.UUID("12345678-1234-4234-8234-123456789abc")


def test_iz_numaradan_geri_okunur_numara_kimlikle_baslar():
    for _ in range(300):
        kimlik, paket_izi = uuid.uuid4(), iz.yeni()
        numara = iz.kurulum_numarasi(kimlik, paket_izi)
        assert NUMARA_DESENI.fullmatch(numara) and iz.numaradaki_iz(numara) == paket_izi, (numara, paket_izi)
        assert numara.replace("-", "")[:13] == kontrol.kurulum_numarasi(kimlik).replace("-", "")[:13], "ilk 13 harf kurulumun kimliğinden"
        assert iz.kurulum_numarasi(kimlik, paket_izi) == numara, "aynı kurulum, aynı paket: numara değişmez"
    assert iz.numaradaki_iz(numara.lower().replace("-", " ")) == paket_izi, "elle (küçük harf, boşlukla) yazılmış numara da okunur"


def test_ayni_izli_kurulumlarin_numarasi_ortak_parca_gostermez():
    sonlar = [iz.kurulum_numarasi(uuid.uuid4(), "K7Q2M").replace("-", "")[13:] for _ in range(200)]
    assert len(set(sonlar)) == 200, "iz her kurulumda başka harflerle örtülür"
    for konum in range(7):
        assert len({son[konum] for son in sonlar}) > 20, f"izin {konum}. gizli harfi kurulumdan kuruluma değişmeli"


def test_izsiz_ve_yanlis_yazilmis_numara_iz_tasimaz():
    izsiz = kontrol.kurulum_numarasi(SABIT)
    assert iz.kurulum_numarasi(SABIT) == izsiz and iz.numaradaki_iz(izsiz) is None, "izsiz kurulumda T-31'deki numara"
    yanlis = sum(iz.numaradaki_iz(kontrol.kurulum_numarasi(uuid.uuid4())) is not None for _ in range(4000))
    assert yanlis <= 20, f"rastgele numaranın iz taşıyor görünmesi ~1/1024 olmalı: {yanlis} / 4000"
    duz = iz.kurulum_numarasi(SABIT, "K7Q2M").replace("-", "")
    for konum in (0, 5, 12, 13, 16, 19):
        harf = kontrol.ALFABE[(kontrol.ALFABE.index(duz[konum]) + 1) % 32]
        assert iz.numaradaki_iz(duz[:konum] + harf + duz[konum + 1:]) is None, f"{konum}. harfi yanlış yazılmış numaradan iz okunmaz"
    assert iz.numaradaki_iz("ABCD-EFGH") is None


def test_iz_gecerliligi():
    assert iz.gecerli("K7Q2M")
    assert not any(iz.gecerli(bozuk) for bozuk in ("", "K7Q2", "K7Q2MM", "k7q2m", "K7Q2O", "K7Q2U", 'K7"2M'))
    uretilen = [iz.yeni() for _ in range(200)]
    assert all(iz.gecerli(u) for u in uretilen) and len(set(uretilen)) > 190
    with pytest.raises(ValueError):
        iz.kurulum_numarasi(SABIT, "K7Q2O")


def test_izli_kurulumda_anahtar_yalniz_o_pakette_gecer(bos_veritabani: str):
    with calisan_uygulama(bos_veritabani, **ZORUNLU, lisans_paket_izi="K7Q2M") as istemci:
        kurulum = istemci.get("/api/lisans").json()["kurulum"]
        assert NUMARA_DESENI.fullmatch(kurulum) and iz.numaradaki_iz(kurulum) == "K7Q2M", "numara paketin izini taşır"
        assert _kaydet(istemci, _anahtar(kurulum)).status_code == 200
        assert istemci.get("/api/mukellefler").status_code == 200
    with calisan_uygulama(bos_veritabani, **ZORUNLU, lisans_paket_izi="K7Q2M") as istemci:
        assert istemci.get("/api/lisans").json()["kurulum"] == kurulum and istemci.get("/api/mukellefler").status_code == 200, \
            "aynı paket yeniden açılınca numara ve anahtar yerinde (güncelleme paketi aynı izle)"
    with calisan_uygulama(bos_veritabani, **ZORUNLU, lisans_paket_izi="M2Q7K") as istemci:
        baska = istemci.get("/api/lisans").json()
        assert baska["kurulum"] != kurulum and iz.numaradaki_iz(baska["kurulum"]) == "M2Q7K", "başka izli pakette numara başka"
        assert (baska["gecerli"], baska["neden"]) == (False, "baska_kurulum"), "aynı veritabanının anahtarı başka pakette geçmez"
        kapali = istemci.get("/api/mukellefler")
        assert (kapali.status_code, kapali.json()["neden"]) == (403, "baska_kurulum")
    with calisan_uygulama(bos_veritabani, **ZORUNLU) as istemci:
        izsiz = istemci.get("/api/lisans").json()["kurulum"]
    with psycopg.connect(bos_veritabani) as bag:
        kimlik = bag.execute("SELECT kurulum_kimligi FROM lisans_durumu").fetchone()[0]
    assert izsiz == kontrol.kurulum_numarasi(kimlik) and izsiz.replace("-", "")[:13] == kurulum.replace("-", "")[:13], \
        "izsiz (geliştirme) kurulumda numara T-31'deki gibi; ilk 13 harf aynı kimlikten"


def test_teslim_paketinde_iz_ortamla_degismez_izsiz_paket_acilmaz(bos_veritabani: str, monkeypatch: pytest.MonkeyPatch, tmp_path: Path):
    monkeypatch.setattr(paket, "PAKET", True)
    gecerli_muhur(monkeypatch, tmp_path / "muhur")  # T-43: mühür tutsun ki izin denetimi görünsün
    monkeypatch.setattr(paket, "ACIK_ANAHTAR", ACIK)
    monkeypatch.setattr(paket, "IZ", "K7Q2M")
    with calisan_uygulama(bos_veritabani, lisans_paket_izi="M2Q7K") as istemci:
        assert iz.numaradaki_iz(istemci.get("/api/lisans").json()["kurulum"]) == "K7Q2M", "pakette ortamdaki iz işlemez"
    for bozuk in ("", "K7Q2O", "K7Q2"):
        monkeypatch.setattr(paket, "IZ", bozuk)
        uyg = uygulama_olustur(Ayarlar(veritabani_url="postgresql://kimse@127.0.0.1:1/yok"))
        with pytest.raises(AcilisHatasi, match="gizli paket izi"):
            with TestClient(uyg):
                pass


def test_gelistirmede_gecersiz_iz_acilisi_durdurur():
    uyg = uygulama_olustur(Ayarlar(veritabani_url="postgresql://kimse@127.0.0.1:1/yok", **ZORUNLU, lisans_paket_izi="K7Q2O"))
    with pytest.raises(AcilisHatasi, match="LISANS_PAKET_IZI"):
        with TestClient(uyg):
            pass
