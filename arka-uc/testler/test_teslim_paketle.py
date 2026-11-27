"""
Teslim paketini yapan betik (T-42, K-73; teslim/paketle.py) — Docker istemeyen kuralları. Sürüm adı imaj etiketi olur, Türkiye saatiyle,
deneme paketinde "-deneme"; bozuk açık anahtar, bozuk iz ve taslak sözleşmeyle açık ekran yapımdan ÖNCE reddedilir; kaydedilmemiş
değişiklikli ağaçtan ve karar bekleyen müşteri rehberiyle teslim paketi yapılmaz (deneme paketi yapılır); imajın içinden gelen denetim
her eksikte sorun söyler; gizli paket izi zip'in metinlerinde aranır (tar'da aranmaz: iz derlenmiş modülde olmalı); tar'daki imaj adları
okunur. Kurulum betiği zip'teki metin dosyalarının hepsini kurulum klasörüne koyar; kur.ps1 BOM'lu, kur.cmd yalnız ASCII ve CRLF.
Kullanım sözleşmesi ekranı komut satırında varsayılan açık; kapatmak yalnız deneme paketinde (K-77).
Kırılırsa: kirli ağaçtan, kararı verilmemiş metinle ya da sözleşmesiz müşteriye paket gider, izsiz / lisanssız / mühürsüz imaj paketlenir, iz bir
metin dosyasında açıkta kalır, kurulum klasörüne lisans metni gitmez ya da Windows PowerShell betikteki Türkçe harfleri bozar.
"""

from __future__ import annotations

import io
import json
import re
import shutil
import tarfile
import zipfile
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from teslim_yardimci import KOK, teslim_modulu
from uygulama.lisans import imza, iz

paketle = teslim_modulu("paketle")
ACIK = imza.acik_anahtar_yazisi(Ed25519PrivateKey.generate())
IZ = iz.yeni()
TAMAM = {"derlenmis": True, "paket": True, "acik": ACIK, "iz": IZ, "muhur": "", "muhur_klasor": 5, "kaynak": []}


def test_surum_adi_imaj_etiketi_turkiye_saatiyle():
    an = datetime(2026, 11, 22, 23, 15, tzinfo=timezone.utc)  # Türkiye'de 23 Kasım 02:15
    assert paketle.surum_adi("0.1.0", an, deneme=False) == "0.1.0-20261123.0215"
    assert paketle.surum_adi("0.1.0", an.astimezone(timezone(timedelta(hours=-5))), deneme=True) == "0.1.0-20261123.0215-deneme"


def test_bozuk_girdi_yapimdan_once_reddedilir():
    paketle.girdi_denetimi(ACIK, IZ, sozlesme=False, sozlesme_surumu="taslak-3")
    paketle.girdi_denetimi(ACIK, IZ, sozlesme=True, sozlesme_surumu="1")
    for acik, paket_izi, sozlesme, beklenen in ((ACIK[:-1], IZ, False, "açık anahtarı geçersiz"), (ACIK, "IIIII", False, "paket izi geçersiz"),
                                                (ACIK, "", False, "paket izi geçersiz"), (ACIK, IZ, True, "sözleşme metni taslak")):
        with pytest.raises(paketle.PaketHatasi, match=beklenen):
            paketle.girdi_denetimi(acik, paket_izi, sozlesme, "taslak-3")


def _paketle(monkeypatch: pytest.MonkeyPatch, tmp_path: Path, durum: str, rehber: str, deneme: bool) -> None:
    calistir = tmp_path / "calistir"
    calistir.mkdir(exist_ok=True)
    (calistir / "README.md").write_text(rehber, encoding="utf-8")
    monkeypatch.setattr(paketle, "CALISTIR", calistir)
    monkeypatch.setattr(paketle, "CIKTI", tmp_path / "cikti")
    monkeypatch.setattr(paketle, "_git", lambda *a: durum if a[0] == "status" else "abc1234")
    monkeypatch.setattr(paketle, "_calistir", lambda *a, **k: pytest.fail("denetim tutmazken Docker'a gidilmemeli"))
    monkeypatch.setattr(paketle, "_temizle", lambda derleme, gecici: shutil.rmtree(gecici, ignore_errors=True))
    paketle.paketle(ACIK, IZ, sozlesme=False, deneme=deneme, an=datetime(2026, 11, 23, tzinfo=timezone.utc))


def test_kirli_agactan_ya_da_karar_bekleyen_rehberle_teslim_paketi_yapilmaz(monkeypatch: pytest.MonkeyPatch, tmp_path: Path):
    with pytest.raises(paketle.PaketHatasi, match="kaydedilmemiş değişiklik var"):
        _paketle(monkeypatch, tmp_path, " M arka-uc/uygulama/ana.py", "# Rehber\n", deneme=False)
    with pytest.raises(paketle.PaketHatasi, match="karar bekleyen yer var"):
        _paketle(monkeypatch, tmp_path, "", "# Rehber\n<!-- KARAR BEKLİYOR: süre -->\n", deneme=False)
    with pytest.raises(pytest.fail.Exception, match="Docker'a gidilmemeli"):  # deneme paketi bu iki kapıdan geçer (Docker'a varır)
        _paketle(monkeypatch, tmp_path, " M x", "<!-- KARAR BEKLİYOR -->", deneme=True)


@pytest.mark.parametrize(("alan", "deger", "beklenen"), [
    ("derlenmis", False, "derlenmiş değil"), ("paket", False, "teslim paketi değil"), ("acik", "", "açık anahtar verilenle aynı değil"),
    ("iz", "K7Q2M", "paket izi verilenle aynı değil"), ("muhur", "MuhurHatasi: mühür yok", "mühür tutmuyor"),
    ("muhur_klasor", 0, "mühürde 5 klasör olmalı"), ("kaynak", ["/uygulama/uygulama/ana.py"], "kaynak kodu var"),
])
def test_imaj_denetimi_her_eksikte_sorun_soyler(alan: str, deger, beklenen: str):
    assert paketle.denetim_sorunlari(TAMAM, ACIK, IZ) == []
    sorunlar = paketle.denetim_sorunlari({**TAMAM, alan: deger}, ACIK, IZ)
    assert len(sorunlar) == 1 and beklenen in sorunlar[0], sorunlar


def test_musteri_paketinde_sozlesme_ekrani_hep_acik(monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]):
    """K-77: komut satırında sözleşmeyi açan seçenek yok, varsayılan açık; kapatmak yalnız deneme paketinde. Kırılırsa unutulan bir
    seçenekle müşteriye sözleşmesiz paket gider."""
    cagrilar: list[tuple[bool, bool]] = []
    monkeypatch.setattr(paketle, "paketle", lambda acik, iz, sozlesme, deneme, an: cagrilar.append((sozlesme, deneme)))
    temel = ["--acik-anahtar", ACIK, "--iz", IZ]
    assert paketle.main(temel) == 0 and cagrilar == [(True, False)]
    assert paketle.main([*temel, "--deneme"]) == 0 and cagrilar[-1] == (True, True)
    assert paketle.main([*temel, "--deneme", "--sozlesmesiz"]) == 0 and cagrilar[-1] == (False, True)
    assert paketle.main([*temel, "--sozlesmesiz"]) == 1 and len(cagrilar) == 3, "teslim paketi sözleşmesiz yapılmamalı"
    assert "sözleşmesi ekranı açık olmalı" in capsys.readouterr().err


def test_gizli_iz_zipin_metinlerinde_aranir_tarda_aranmaz(tmp_path: Path):
    yol = tmp_path / "p.zip"
    with zipfile.ZipFile(yol, "w") as z:
        z.writestr("README.md", "rehber")
        z.writestr("constat-1.tar", f"derlenmiş modülde {IZ}")
    assert paketle.izi_tasiyan_metinler(yol, IZ) == []
    with zipfile.ZipFile(yol, "a") as z:
        z.writestr("surum.txt", f"SURUM=1\niz: {IZ}\n")
    assert paketle.izi_tasiyan_metinler(yol, IZ) == ["surum.txt"]


def test_tardaki_imaj_adlari_okunur(tmp_path: Path):
    yol = tmp_path / "p.tar"
    manifest = json.dumps([{"RepoTags": ["constat-arka-uc:1", "constat-kapi:1"]}, {"RepoTags": ["postgres:16-alpine"]}]).encode()
    with tarfile.open(yol, "w") as tar:
        bilgi = tarfile.TarInfo("manifest.json")
        bilgi.size = len(manifest)
        tar.addfile(bilgi, io.BytesIO(manifest))
    assert paketle.tar_imajlari(yol) == {"constat-arka-uc:1", "constat-kapi:1", "postgres:16-alpine"}


def test_kurulum_betigi_zipteki_metinlerin_hepsini_kurulum_klasorune_koyar():
    betik = (KOK / "teslim" / "calistir" / "kur.ps1").read_text(encoding="utf-8-sig")
    satir = next(s for s in betik.splitlines() if s.startswith("$Dosyalar = "))
    assert set(re.findall(r"'([^']+)'", satir)) == set(paketle.ZIP_METINLERI)
    for ad in ("kur.cmd", "kur.ps1", "README.md"):
        assert (KOK / "teslim" / "calistir" / ad).is_file(), ad


def test_kur_ps1_bomlu_kur_cmd_ascii_ve_crlf():
    """Windows PowerShell 5.1 BOM'suz betikte Türkçe harfleri bozar; cmd.exe Türkçe harfi ve yalnız LF'li satırı güvenle okumaz."""
    ps1 = (KOK / "teslim" / "calistir" / "kur.ps1").read_bytes()
    cmd = (KOK / "teslim" / "calistir" / "kur.cmd").read_bytes()
    assert ps1.startswith(b"\xef\xbb\xbf") and "Constat hazır".encode() in ps1
    assert all(b < 128 for b in cmd) and cmd.count(b"\r\n") == cmd.count(b"\n") > 0
