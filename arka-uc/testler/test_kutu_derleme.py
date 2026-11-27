"""
Derlenmiş kod (T-40, K-71): pakette uygulama makine koduna derlenmiş tek modüldür; derlenmiş modül `python -m` ile çalışmaz. Kurallar:
(1) kutu betikleri uygulamanın komutlarını kutu/calistir.py ile çağırır; o da `python -m` gibi aynı modülü (paketse __main__'ini) aynı
argümanlarla çalıştırır ve çıkış kodunu aynen döndürür; (2) derleme denetimi eksik ya da kaynaktan gelen modülü, çıktıdaki kaynak kodu ve
yanlış gömülmüş lisansı yakalar; (3) DERLENMIS_KOD verilmişse kaynak kodla test koşusu başlamaz. Kırılırsa: derlenmiş pakette kurulum,
yedek ya da otomatik yedek hiç çalışmaz (kurulum durur, Constat açılmaz), başarısız komut başarılı görünür, modülü eksik ya da lisansı
zorunlu olmayan ya da mühürsüz (T-43) paket yapımdan çıkar, ya da kutudaki testler paketi değil kaynak kodu sınar. Kutuda (derlenmiş kodla) koşunca çalıştırıcı
derlenmiş modülle sınanır.
"""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

import uygulama
from kutu_yardimci import kutu_modulu


def test_calistirici_python_m_gibi_modulu_argumanlarla_calistirir_cikis_kodunu_dondurur(tmp_path: Path, capsys, monkeypatch):  # type: ignore[no-untyped-def]
    calistir = kutu_modulu("calistir")
    monkeypatch.setattr("sys.argv", ["kutu"])
    assert calistir.calistir("uygulama.yedek", ["liste", "--klasor", str(tmp_path)]) == 0, "paket adı verilince içindeki __main__ çalışır"
    assert f"{tmp_path} klasöründe yedek yok" in capsys.readouterr().out
    # adres ortamdan (kutuda .env yok, geliştirmede var); dosya denetimi bağlantıdan önce: sunucuya gidilmez
    monkeypatch.setenv("VERITABANI_GOC_URL", "postgresql://deneme@127.0.0.1:9/yok")
    assert calistir.calistir("uygulama.yedek", ["dogrula", "olmayan.zip", "--klasor", str(tmp_path)]) == 1, "başarısız komutun kodu aynen döner"
    assert "yedek dosyası bulunamadı" in capsys.readouterr().err
    with pytest.raises(SystemExit) as cikis:  # paket olmayan modül; argparse kendi adını sys.argv'den alır (-m'deki gibi modülün adı)
        calistir.calistir("uygulama.nace.yukleyici", ["--help"])
    assert cikis.value.code == 0 and capsys.readouterr().out.startswith("usage: uygulama.nace.yukleyici")


def test_yedek_ve_otomatik_yedek_calistiricidan_baslar(monkeypatch):  # type: ignore[no-untyped-def]
    for ad, argumanlar, beklenen in (("yedek", ["al", "--provasiz"], ["al", "--provasiz"]),
                                     ("yedekci", [], ["otomatik", "--ikinci-yer", ""])):
        betik = kutu_modulu(ad)
        monkeypatch.setattr(os, "environ", {})
        monkeypatch.setattr(betik.adresler, "goc_adresi", lambda: "postgresql://constat:SuperSifre@db:5432/constat")
        monkeypatch.setattr(betik.adresler, "uygulama_adresi", lambda: "postgresql://constat_uygulama:UygulamaSifresi@db:5432/constat")
        monkeypatch.setattr("sys.argv", [f"/kutu/{ad}.py", *argumanlar])
        komutlar: list[list[str]] = []
        monkeypatch.setattr(os, "execv", lambda program, komut: komutlar.append(komut))
        betik.main()
        assert [k[1:] for k in komutlar] == [["/kutu/calistir.py", "uygulama.yedek", *beklenen]], f"{ad}: `python -m` derlenmiş kodda çalışmaz"


def test_derleme_denetimi_eksik_ya_da_kaynaktan_gelen_modulu_ve_yanlis_lisansi_yakalar(tmp_path: Path, monkeypatch):  # type: ignore[no-untyped-def]
    denetim = kutu_modulu("derleme_denetimi")
    kaynak, derlenmis = tmp_path / "kaynak", tmp_path / "derlenmis"
    (kaynak / "uygulama" / "lisans").mkdir(parents=True)
    for ad in ("__init__.py", "goc.py", "lisans/__init__.py", "lisans/paket.py"):
        (kaynak / "uygulama" / ad).write_text("", encoding="utf-8")
    assert denetim.kaynak_modulleri(kaynak) == ["uygulama", "uygulama.goc", "uygulama.lisans", "uygulama.lisans.paket"]
    derlenmis.mkdir()
    (derlenmis / "uygulama.cpython-312-x86_64-linux-gnu.so").write_bytes(b"")

    derlenmis_mi = dict.fromkeys(denetim.kaynak_modulleri(kaynak), True)
    paket = SimpleNamespace(__compiled__=1, PAKET=False, ACIK_ANAHTAR="", IZ="")
    muhur = SimpleNamespace(__compiled__=1, KLASORLER=("/kutu", "/usr/local/bin"))
    muhur_listesi = SimpleNamespace(__compiled__=1, KLASORLER={})

    def sahte_ice_aktar(ad: str):  # type: ignore[no-untyped-def]
        if ad in ("uygulama.lisans.muhur", "uygulama.lisans.muhur_listesi"):  # T-43: kaynak ağacı örneğinde yok, derlenmişte var
            return muhur if ad.endswith(".muhur") else muhur_listesi
        if ad not in derlenmis_mi:
            raise ImportError(f"No module named '{ad}'")
        if ad == "uygulama.lisans.paket":
            return paket
        return SimpleNamespace(__compiled__=1) if derlenmis_mi[ad] else SimpleNamespace(__file__=f"/kaynak/{ad}.py")

    monkeypatch.setattr(denetim.importlib, "import_module", sahte_ice_aktar)
    monkeypatch.setattr(sys, "path", list(sys.path))  # denetle derlenmiş klasörü yola ekler
    assert denetim.denetle(kaynak, derlenmis, "") == [], "geliştirme paketi: hepsi derlenmiş, lisans zorunlu değil"
    assert any("lisans" in s for s in denetim.denetle(kaynak, derlenmis, "ACIKANAHTAR", "K7Q2M")), "anahtar verildi ama lisans gömülmemiş"
    paket.PAKET, paket.ACIK_ANAHTAR, paket.IZ = True, "ACIKANAHTAR", "K7Q2M"
    assert any("mühür eksik" in s for s in denetim.denetle(kaynak, derlenmis, "ACIKANAHTAR", "K7Q2M")), "T-43: mühürsüz teslim paketi"
    for eksik in ({"/kutu": {"baslat.py": "sha256:1"}}, {"/kutu": {"baslat.py": "sha256:1"}, "/usr/local/bin": {}}):
        muhur_listesi.KLASORLER = eksik
        assert any("mühür eksik" in s for s in denetim.denetle(kaynak, derlenmis, "ACIKANAHTAR", "K7Q2M")), f"eksik mühür: {eksik}"
    muhur_listesi.KLASORLER = {"/kutu": {"baslat.py": "sha256:1"}, "/usr/local/bin": {"python": "bag:python3"}}
    assert denetim.denetle(kaynak, derlenmis, "ACIKANAHTAR", " k7q2m ") == [], "teslim paketi: lisans zorunlu, anahtar ve iz aynı, mühür dolu"
    assert any("lisans" in s for s in denetim.denetle(kaynak, derlenmis, "BASKAANAHTAR", "K7Q2M")), "başka anahtar gömülmüş"
    for iz in ("M2Q7K", ""):  # T-41: başka iz gömülmüş ya da iz verilmeden yapılmış teslim paketi
        assert any("gizli iz farklı" in s for s in denetim.denetle(kaynak, derlenmis, "ACIKANAHTAR", iz)), f"iz {iz!r} yakalanmalı"
    paket.PAKET, paket.ACIK_ANAHTAR, paket.IZ = False, "", ""
    assert any("geliştirme paketinde mühür olmamalı" in s for s in denetim.denetle(kaynak, derlenmis, "")), "mühür yalnız teslim paketinde"
    muhur_listesi.KLASORLER = {}
    derlenmis_mi["uygulama.goc"] = False
    assert any(s.startswith("uygulama.goc derlenmiş değil") for s in denetim.denetle(kaynak, derlenmis, "")), "kaynaktan gelen modül"
    del derlenmis_mi["uygulama.goc"]
    assert any(s.startswith("uygulama.goc derlenmiş modülde yok") for s in denetim.denetle(kaynak, derlenmis, "")), "eksik modül"
    derlenmis_mi["uygulama.goc"] = True
    (derlenmis / "goc.py").write_text("", encoding="utf-8")
    assert denetim.denetle(kaynak, derlenmis, "")[0].startswith("derleme çıktısı tek derlenmiş modül değil"), "çıktıda kaynak kod var"


def test_derlenmis_kod_istenince_kaynak_kodla_kosu_baslamaz():
    """Geliştirmede (kaynak kod) DERLENMIS_KOD'lu koşu başlamamalı; kutuda (derlenmiş modül) başlamalı (testler/conftest.py)."""
    komut = [sys.executable, "-m", "pytest", "testler/test_kutu.py::test_paket_adi_gelistirme_veritabaniyla_cakismaz", "-p", "no:cacheprovider"]
    ortam = {**os.environ, "DERLENMIS_KOD": "1", "PYTHONIOENCODING": "utf-8"}
    sonuc = subprocess.run(komut, cwd=Path(__file__).resolve().parents[1], env=ortam, capture_output=True, encoding="utf-8")
    if hasattr(uygulama, "__compiled__"):
        assert sonuc.returncode == 0 and "1 passed" in sonuc.stdout, sonuc.stdout + sonuc.stderr
    else:
        assert sonuc.returncode == 1 and "derlenmiş değil" in sonuc.stdout + sonuc.stderr, sonuc.stdout + sonuc.stderr
