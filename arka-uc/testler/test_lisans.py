"""
Lisans (T-31 2. parça, K-52) — saf çekirdek: imza gidiş-dönüş; içerikte, imzada tek harf değişse ya da başka anahtarla imzalansa reddedilir;
biçim bozuksa reddedilir; satır sonu ve boşluk zarar vermez. Kontrolün nedenleri sırasıyla: lisans_yok, gecersiz, baska_kurulum,
saat_geri_alinmis (bir günlük pay), henuz_baslamadi, suresi_doldu; bitiş günü dahil; gün Türkiye günü. Kurulum numarası 20 harf, aynı
kimlikten hep aynı; elle yazım düzeltilir. Paket yazıcı yalnız geçerli açık anahtarı gömer (şablona kod giremez); lisans zorunluyken
açık anahtar yoksa uygulama açılmaz. Bitiş uyarısının eşiği anahtarın süresine göre (K-54): aylıkta 7, yıllıkta 30 gün. Saat sayacı
(K-57) program açıkken geçen gerçek süreyi ekler, geri gitmez.
Kırılırsa: süre ya da kurulum değiştirilmiş anahtar kabul edilir, saat geri alınarak süre uzar, bozuk açık anahtarla paket kimseyi içeri
almaz, kurulum numarası her açılışta değişip anahtar boşa çıkar ya da aylık anahtarda bitiş uyarısı her gün görünür (anlamını yitirir).
"""

from __future__ import annotations

import importlib.util
import re
import uuid
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import pytest
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from fastapi.testclient import TestClient

from uygulama.ana import AcilisHatasi, uygulama_olustur
from uygulama.ayarlar import Ayarlar
from uygulama.lisans import imza, kontrol, paket_yaz

GIZLI = Ed25519PrivateKey.generate()
ACIK = imza.acik_anahtar_yazisi(GIZLI)
NUMARA = kontrol.kurulum_numarasi(uuid.UUID("12345678-1234-4234-8234-123456789abc"))
SIMDI = datetime(2026, 11, 21, 9, 0, tzinfo=timezone.utc)
NUMARA_DESENI = re.compile(r"[0-9A-HJKMNP-TV-Z]{4}(-[0-9A-HJKMNP-TV-Z]{4}){4}")


def _lisans(kurulum: str = NUMARA, baslangic: date = date(2026, 11, 1), bitis: date = date(2026, 12, 31)) -> imza.Lisans:
    return imza.Lisans("L-TEST-1", "Deneme Bürosu", kurulum, baslangic, bitis)


def _harf_degistir(metin: str, parca: int) -> str:
    parcalar = metin.split(".")
    orta = len(parcalar[parca]) // 2
    yeni = "A" if parcalar[parca][orta] != "A" else "B"
    parcalar[parca] = parcalar[parca][:orta] + yeni + parcalar[parca][orta + 1:]
    return ".".join(parcalar)


def test_imza_gidis_donus_ve_bozulma():
    metin = imza.imzala(_lisans(), GIZLI)
    assert imza.coz(metin, ACIK) == _lisans()
    assert imza.coz(f"  {metin[:100]}\n{metin[100:200]}\r\n {metin[200:]}  ", ACIK) == _lisans(), "kopyalarken bölünen satırlar zarar vermez"
    for bozuk in (_harf_degistir(metin, 1), _harf_degistir(metin, 2), imza.imzala(_lisans(), Ed25519PrivateKey.generate())):
        with pytest.raises(imza.LisansHatasi) as hata:
            imza.coz(bozuk, ACIK)
        assert hata.value.neden == "imza", "içeriği (süre, kurulum) ya da imzası değişen, başka anahtarla imzalanan anahtar reddedilir"
    for bozuk in ("", "abc", "CONSTAT-LISANS-1.abc", metin.replace("CONSTAT-LISANS-1", "CONSTAT-LISANS-2"), metin[:150] + "!" + metin[150:]):
        with pytest.raises(imza.LisansHatasi) as hata:
            imza.coz(bozuk, ACIK)
        assert hata.value.neden == "bicim", bozuk[:40]
    assert imza.acik_anahtar_gecerli(ACIK) and not imza.acik_anahtar_gecerli("") and not imza.acik_anahtar_gecerli(ACIK[:-1])
    assert not imza.acik_anahtar_gecerli(ACIK[:-1] + '"'), "tırnak gibi alfabe dışı harf geçmez"


def test_kontrol_nedenleri_ve_sirasi():
    gecerli = imza.imzala(_lisans(), GIZLI)
    assert kontrol.degerlendir("", ACIK, NUMARA, SIMDI, SIMDI).neden == "lisans_yok"
    assert kontrol.degerlendir("  ", ACIK, NUMARA, SIMDI, SIMDI).neden == "lisans_yok"
    assert kontrol.degerlendir(_harf_degistir(gecerli, 1), ACIK, NUMARA, SIMDI, SIMDI).neden == "gecersiz"
    baska = kontrol.degerlendir(imza.imzala(_lisans(kurulum="ABCD-EFGH-JKMN-PQRS-TVWX"), GIZLI), ACIK, NUMARA, SIMDI, SIMDI)
    assert (baska.neden, baska.lisans is not None) == ("baska_kurulum", True)
    sonuc = kontrol.degerlendir(gecerli, ACIK, NUMARA, SIMDI, SIMDI + timedelta(hours=23))
    assert (sonuc.neden, sonuc.kalan_gun, sonuc.gecerli) == (None, 40, True), "bir günden az geri: pay içinde"
    assert kontrol.degerlendir(gecerli, ACIK, NUMARA, SIMDI, SIMDI + timedelta(days=1, minutes=1)).neden == "saat_geri_alinmis"
    assert kontrol.degerlendir(imza.imzala(_lisans(baslangic=date(2026, 11, 22)), GIZLI), ACIK, NUMARA, SIMDI, SIMDI).neden == "henuz_baslamadi"
    doldu = kontrol.degerlendir(imza.imzala(_lisans(bitis=date(2026, 11, 20)), GIZLI), ACIK, NUMARA, SIMDI, SIMDI)
    assert (doldu.neden, doldu.kalan_gun) == ("suresi_doldu", -1)
    son_gun = kontrol.degerlendir(imza.imzala(_lisans(bitis=date(2026, 11, 21)), GIZLI), ACIK, NUMARA, SIMDI, SIMDI)
    assert (son_gun.neden, son_gun.kalan_gun) == (None, 0), "bitiş günü dahil"
    yilbasi = imza.imzala(_lisans(bitis=date(2026, 12, 31)), GIZLI)
    aksam = datetime(2026, 12, 31, 20, 30, tzinfo=timezone.utc)  # Türkiye'de 23:30
    gece = datetime(2026, 12, 31, 21, 30, tzinfo=timezone.utc)  # Türkiye'de 1 Ocak 00:30
    assert kontrol.degerlendir(yilbasi, ACIK, NUMARA, aksam, aksam).gecerli
    assert kontrol.degerlendir(yilbasi, ACIK, NUMARA, gece, gece).neden == "suresi_doldu", "gün Türkiye günüdür"


def test_uyari_esigi_anahtarin_suresine_gore():
    """K-54 kısa süreli anahtar: eşik sürenin (iki uç dahil) dörtte biri, en az 3, en çok 30 gün. Sabit 30 gün aylık anahtarda uyarıyı
    ilk günden gösterirdi."""
    def esik(baslangic: date, bitis: date) -> int:
        return kontrol.uyari_gunu(_lisans(baslangic=baslangic, bitis=bitis))

    assert esik(date(2026, 12, 1), date(2026, 12, 31)) == 7, "aylık anahtar: son 7 gün"
    assert esik(date(2026, 2, 1), date(2026, 2, 28)) == 7, "28 günlük ay da 7 (iki uç dahil)"
    assert esik(date(2026, 1, 1), date(2026, 12, 31)) == 30, "yıllık anahtar: son 30 gün (en çok)"
    assert esik(date(2026, 12, 1), date(2027, 3, 10)) == 25, "100 günlük: dörtte biri"
    assert esik(date(2026, 12, 1), date(2026, 12, 1)) == 3, "tek günlük: en az 3"

    def sonuc(baslangic: date, bitis: date) -> kontrol.Sonuc:  # SIMDI: 21.11.2026
        return kontrol.degerlendir(imza.imzala(_lisans(baslangic=baslangic, bitis=bitis), GIZLI), ACIK, NUMARA, SIMDI, SIMDI)

    aylik = sonuc(date(2026, 11, 1), date(2026, 11, 30))
    assert (aylik.kalan_gun, aylik.uyari_gunu, aylik.uyari) == (9, 7, False), "aylık anahtarda 9 gün kala uyarı yok"
    sinirda = sonuc(date(2026, 11, 1), date(2026, 11, 28))
    assert (sinirda.kalan_gun, sinirda.uyari_gunu, sinirda.uyari) == (7, 7, True), "7 gün kala uyarı (eşik dahil)"
    uzun = sonuc(date(2026, 1, 1), date(2026, 12, 21))
    assert (uzun.kalan_gun, uzun.uyari_gunu, uzun.uyari) == (30, 30, True), "uzun anahtarda 30 gün kala uyarı"
    doldu = sonuc(date(2026, 11, 1), date(2026, 11, 20))
    assert (doldu.neden, doldu.uyari) == ("suresi_doldu", False), "geçersiz lisansta uyarı değil kapı çizilir"
    assert kontrol.degerlendir("", ACIK, NUMARA, SIMDI, SIMDI).uyari_gunu == kontrol.UYARI_GUNU, "anahtar yokken eşik 30"


def test_saat_sayaci_zamani():
    """K-57: program açıkken geçen gerçek süre (ayarlanamayan saatin iki okuması arası) program zamanına eklenir; sayaç yoksa None;
    okuma referanstan gerideyse (olmamalı) süre sıfır sayılır — sayaç zamanı geri götürmez."""
    assert kontrol.sayac_zamani(None, 5.0) is None, "program yeni açıldı: sayaç yok"
    assert kontrol.sayac_zamani((100.0, SIMDI), 100.0 + 25 * 3600) == SIMDI + timedelta(hours=25)
    assert kontrol.sayac_zamani((100.0, SIMDI), 100.5) == SIMDI + timedelta(seconds=0.5)
    assert kontrol.sayac_zamani((100.0, SIMDI), 40.0) == SIMDI, "sayaç geri gitmez"


def test_kurulum_numarasi():
    kimlik = uuid.uuid4()
    numara = kontrol.kurulum_numarasi(kimlik)
    assert NUMARA_DESENI.fullmatch(numara), numara
    assert kontrol.kurulum_numarasi(kimlik) == numara and kontrol.kurulum_numarasi(uuid.uuid4()) != numara
    assert kontrol.numara_duzelt(numara.lower().replace("-", " ")) == numara
    assert kontrol.numara_duzelt("0OIL-1111-2222-3333-4444") == "0011-1111-2222-3333-4444", "O → 0, I / L → 1"
    assert kontrol.numara_duzelt("ABCD-EFGH") is None and kontrol.numara_duzelt("UUUU-EFGH-JKMN-PQRS-TVWX") is None


def test_paket_yazici_yalniz_gecerli_acik_anahtari_ve_izi_gomer(tmp_path: Path):
    """T-41: teslim paketi gizli paket izi olmadan yapılmaz; iz yalnız numara alfabesinden (şablona tırnak ya da kod giremez)."""
    dosya = tmp_path / "paket.py"
    paket_yaz.yaz(f" {ACIK}\n", " k7q2m ", dosya)
    tanim = importlib.util.spec_from_file_location("deneme_paket", dosya)
    assert tanim is not None and tanim.loader is not None
    modul = importlib.util.module_from_spec(tanim)
    tanim.loader.exec_module(modul)
    assert (modul.PAKET, modul.ACIK_ANAHTAR, modul.IZ) == (True, ACIK, "K7Q2M")
    for bozuk in ("", "abc", ACIK[:-1] + '"', 'x" ; import os ; "' + ACIK[:20]):
        hedef = tmp_path / f"bozuk{len(bozuk)}.py"
        with pytest.raises(ValueError):
            paket_yaz.yaz(bozuk, "K7Q2M", hedef)
        assert not hedef.exists(), "bozuk anahtarla dosya yazılmaz"
    for bozuk in ("", "K7Q2", "K7Q2O", 'K7"2M', "K7Q2M\nimport os"):
        hedef = tmp_path / f"izsiz{len(bozuk)}.py"
        with pytest.raises(ValueError, match="gizli paket izi"):
            paket_yaz.yaz(ACIK, bozuk, hedef)
        assert not hedef.exists(), "izsiz ya da bozuk izle dosya yazılmaz"


def test_lisans_zorunluyken_acik_anahtar_yoksa_uygulama_acilmaz():
    for anahtar in ("", ACIK[:-2]):
        uyg = uygulama_olustur(Ayarlar(veritabani_url="postgresql://kimse@127.0.0.1:1/yok", lisans_zorunlu=True, lisans_acik_anahtar=anahtar))
        with pytest.raises(AcilisHatasi, match="lisans açık anahtarı"):
            with TestClient(uyg):
                pass
