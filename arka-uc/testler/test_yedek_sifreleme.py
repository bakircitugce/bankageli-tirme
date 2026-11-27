"""
Yedek şifrelemesi (T-12 c; K-24): şifreli dosya parola YA DA kurtarma koduyla açılır (kod elle yazılırken küçük harf, boşluk, O / I
karışıklığı düzeltilir); yanlış parola, değiştirilmiş bayt, kesilmiş dosya (parça sınırında da), sona eklenmiş veri ve değiştirilmiş başlık
açılmaz; parola değişince eski yedek kurtarma koduyla her yerde, yeni parolayla bu bilgisayarın kaydıyla açılır; şifreli dosya gizli
anahtar olmadan, şifrelemedeki veri anahtarıyla doğrulanır. Yedek aracı: anahtar kaydı varsa yedek prova tuttuktan sonra şifrelenir ve
açık arşiv kalmaz; liste şifreli dosyayı gösterir; dogrula parolayla (ortamdan) ya da kurtarma koduyla açar, yanlış parolada 1 döner ve
geçici açık dosya bırakmaz; parola yokken yedek eskisi gibi açık kalır ve araç söyler.
Kırılırsa: bilgisayarın dışına kopyalanan yedek açık okunur (KVKK) ya da müşavirin şifreli yedeği hiç açılamaz.
"""

from __future__ import annotations

import json
import os
import struct
from pathlib import Path

import psycopg
import pytest

from uygulama.yedek import __main__ as komut
from uygulama.yedek import anahtar, sifreleme, sifreli
from uygulama.yedek.arsiv import YedekHatasi
from uygulama.yedek.sifreleme import IMZA, PARCA, SifreHatasi
from yardimci import kur, uygulama_adresi
from yedek_fikstur import prova_artigi

PAROLA = "uzun-bir-yedek-parolasi-1"


@pytest.fixture(scope="module")
def anahtar_ve_kod() -> tuple[sifreleme.AnahtarKaydi, str]:
    return sifreleme.anahtar_olustur(PAROLA)


def _sifreli(tmp_path: Path, kayit: sifreleme.AnahtarKaydi, bayt: int = 2 * PARCA + 1234) -> tuple[Path, bytes, sifreleme.Sifreleme]:
    acik = tmp_path / "a.zip"
    icerik = os.urandom(bayt)
    acik.write_bytes(icerik)
    hedef = tmp_path / "a.sifreli"
    return hedef, icerik, sifreleme.sifrele(acik, hedef, kayit)


def _acilmaz(dosya: Path, tmp_path: Path, **gizli: str) -> str:
    with pytest.raises(SifreHatasi) as hata:
        sifreleme.coz(dosya, tmp_path / "x.zip", **gizli)
    return str(hata.value)


def test_parola_ya_da_kurtarma_koduyla_acilir(tmp_path: Path, anahtar_ve_kod):
    kayit, kod = anahtar_ve_kod
    dosya, icerik, s = _sifreli(tmp_path, kayit)
    assert sifreleme.sifreli_mi(dosya) and icerik[:64] not in dosya.read_bytes(), "açık metin dosyada görünmez"
    assert sifreleme.coz(dosya, tmp_path / "p.zip", parola=PAROLA) == s.ozet and (tmp_path / "p.zip").read_bytes() == icerik
    elle = kod.lower().replace("-", " ").replace("0", "o").replace("1", "l")
    assert sifreleme.coz(dosya, tmp_path / "k.zip", kurtarma=elle) == s.ozet, "kâğıttan okunan kod: küçük harf, boşluk, O / L karışıklığı"
    assert _acilmaz(dosya, tmp_path, parola="yanlış-parola") == "parola ya da kurtarma kodu yanlış"
    assert "25 karakter" in _acilmaz(dosya, tmp_path, kurtarma="ABCDE-12345")
    assert len(kod) == 29 and kod.count("-") == 4 and kod != sifreleme.anahtar_olustur(PAROLA)[1], "her kurulumda yeni, uzun kod"


def test_bozuk_kesik_eklenmis_ve_baslik_degismis_dosya_acilmaz(tmp_path: Path, anahtar_ve_kod):
    kayit, kod = anahtar_ve_kod
    dosya, _, s = _sifreli(tmp_path, kayit)
    ham = dosya.read_bytes()
    (uzunluk,) = struct.unpack(">I", ham[len(IMZA):len(IMZA) + 4])
    govde_basi = len(IMZA) + 4 + uzunluk
    parca_boyu = 4 + PARCA + 16
    ornekler = {
        "bayt": ham[:-100] + bytes([ham[-100] ^ 1]) + ham[-99:],
        "kesik_sinirda": ham[:govde_basi + 2 * parca_boyu],  # son parça hiç yok: her parça geçerli ama dosya eksik
        "eklenmis": ham + ham[govde_basi:govde_basi + parca_boyu],
    }
    baslik = json.loads(ham[len(IMZA) + 4:govde_basi])
    baslik["anahtar"]["parola"] = sifreleme.anahtar_olustur("saldirganin-parolasi-1")[0].parola.__dict__  # başlıktaki parola kopyası değişti
    yeni = json.dumps(baslik, sort_keys=True).encode()
    ornekler["baslik"] = IMZA + struct.pack(">I", len(yeni)) + yeni + ham[govde_basi:]
    sonuc = {}
    for ad, veri in ornekler.items():
        (tmp_path / f"{ad}.sifreli").write_bytes(veri)
        sonuc[ad] = _acilmaz(tmp_path / f"{ad}.sifreli", tmp_path, **({"kurtarma": kod} if ad == "baslik" else {"parola": PAROLA}))
    assert sonuc["kesik_sinirda"] == "şifreli yedek eksik: dosya kesilmiş"
    assert sonuc["eklenmis"] == "şifreli yedek bozuk: son parçadan sonra veri var"
    assert "değiştirilmiş" in sonuc["bayt"] and "değiştirilmiş" in sonuc["baslik"], "başlık parçalara bağlı: doğru kodla da açılmaz"
    sifreleme.dogrula(dosya, s)
    (tmp_path / "bayt.sifreli").replace(dosya)
    with pytest.raises(SifreHatasi):
        sifreleme.dogrula(dosya, s)  # gizli anahtar olmadan, veri anahtarıyla: yazılan dosya bozulmuşsa yakalanır


def test_yazilan_sifreli_dosya_dogrulanmazsa_acik_arsiv_kalir(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, anahtar_ve_kod):
    kayit, _ = anahtar_ve_kod
    acik = tmp_path / "constat-yedek-20261121-030000.zip"
    acik.write_bytes(os.urandom(5000))
    gercek = sifreleme.sifrele

    def bozan(kaynak: Path, hedef: Path, k: sifreleme.AnahtarKaydi) -> sifreleme.Sifreleme:  # disk yazarken bozuldu
        s = gercek(kaynak, hedef, k)
        ham = bytearray(hedef.read_bytes())
        ham[-5] ^= 1
        hedef.write_bytes(bytes(ham))
        return s

    monkeypatch.setattr(sifreleme, "sifrele", bozan)
    with pytest.raises(YedekHatasi, match="açık yedek yerinde kaldı"):
        sifreli.sifrele_ve_dogrula(acik, kayit)
    assert acik.exists() and not list(tmp_path.glob("*.sifreli*")), "doğrulanmayan şifreli dosya kalmaz, yedek kaybolmaz"


def test_parola_degisince_eski_yedek_acilir(tmp_path: Path, anahtar_ve_kod):
    kayit, kod = anahtar_ve_kod
    dosya, icerik, _ = _sifreli(tmp_path, kayit, 1000)
    yeni = sifreleme.parolayi_degistir(kayit, "yepyeni-parola-2", kurtarma=kod)
    assert yeni.acik == kayit.acik and yeni.kurtarma == kayit.kurtarma, "gizli anahtar ve kurtarma kodu aynı kalır"
    assert _acilmaz(dosya, tmp_path, parola="yepyeni-parola-2") == "parola ya da kurtarma kodu yanlış", "başka bilgisayarda yeni parola eskiyi açmaz"
    sifreleme.coz(dosya, tmp_path / "y.zip", parola="yepyeni-parola-2", kayit=yeni)
    assert (tmp_path / "y.zip").read_bytes() == icerik, "bu bilgisayarda yeni parola eski yedeği açar"
    sifreleme.coz(dosya, tmp_path / "k.zip", kurtarma=kod)
    sifreleme.coz(dosya, tmp_path / "e.zip", parola=PAROLA)  # eski parola da eski yedeği açar: başlıkta o günün kopyası var
    baska = sifreleme.anahtar_olustur("başka-kurulumun-parolasi")[0]
    assert _acilmaz(dosya, tmp_path, parola="başka-kurulumun-parolasi", kayit=baska) == "parola ya da kurtarma kodu yanlış", "başka kurulumun kaydı açmaz"
    with pytest.raises(SifreHatasi):
        sifreleme.parolayi_degistir(kayit, "x", parola="yanlış")


def test_yedek_araci_sifreli_yedek(bos_veritabani: str, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str],
                                   anahtar_ve_kod):
    kayit, kod = anahtar_ve_kod
    kur(bos_veritabani)
    monkeypatch.setenv("VERITABANI_GOC_URL", bos_veritabani)
    monkeypatch.setenv("VERITABANI_URL", uygulama_adresi(bos_veritabani))
    assert komut.main(["al", "--klasor", str(tmp_path), "--etiket", "acik"]) == 0
    assert "şifreli DEĞİLDİR" in capsys.readouterr().out, "parola yokken yedek açık kalır ve araç söyler"
    with psycopg.connect(bos_veritabani) as bag:
        anahtar.yaz(bag, kayit)
    assert komut.main(["al", "--klasor", str(tmp_path), "--etiket", "sifreli"]) == 0
    assert "Şifreli" in capsys.readouterr().out and not list(tmp_path.glob("*-sifreli.zip")), "açık arşiv kalmaz"
    (dosya,) = tmp_path.glob("constat-yedek-*-sifreli.sifreli")
    assert sifreleme.sifreli_mi(dosya) and prova_artigi(bos_veritabani) == 0
    with psycopg.connect(bos_veritabani) as bag:
        assert bag.execute("SELECT ayrinti->>'sifreli' FROM denetim_kaydi WHERE islem = 'yedek_alindi' ORDER BY id").fetchall() == [("false",), ("true",)]
    assert komut.main(["liste", "--klasor", str(tmp_path)]) == 0 and f"{dosya.name}  ·  şifreli" in capsys.readouterr().out
    monkeypatch.setenv("YEDEK_PAROLASI", "yanlış")
    assert komut.main(["dogrula", str(dosya)]) == 1 and "parola ya da kurtarma kodu yanlış" in capsys.readouterr().err
    assert not list(tmp_path.glob("*.acik.zip")), "geçici açık dosya kalmaz"
    monkeypatch.setenv("YEDEK_PAROLASI", PAROLA)
    assert komut.main(["dogrula", str(dosya)]) == 0 and "geri yüklenerek doğrulandı" in capsys.readouterr().out
    monkeypatch.delenv("YEDEK_PAROLASI")
    monkeypatch.setenv("YEDEK_KURTARMA_KODU", kod)
    assert komut.main(["dogrula", dosya.name, "--klasor", str(tmp_path)]) == 0
    assert not list(tmp_path.glob("*.acik.zip")) and prova_artigi(bos_veritabani) == 0
