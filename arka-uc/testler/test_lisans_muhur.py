"""
Değişiklik kilidi: mühür (T-43, K-74). Kurallar: mühür her dosyanın SHA-256 özetini göreli yoluyla tutar (bağlantının hedefini, içine
girmeden); mühürden sonra değişen, eklenen ve silinen dosya ve olmayan klasör ayrı ayrı bulunur; teslim paketinde mühür yoksa ya da
tutmuyorsa program açılmaz ve hata hangi dosyaların değiştiğini söyler (çoksa ilk 10'u ve toplam sayı), kurulum adımı da hiçbir şeye
dokunmadan durur; geliştirme paketinde denetlenmez; mühür yazıcı listeyi derlenecek bir Python dosyası olarak yazar, boş ya da olmayan
klasörde yapımı durdurur.
Kırılırsa: teslim paketinde betik, göç ya da kitaplık değiştirilir (ör. kitaplık klasörüne .pth konup her açılışta kod çalıştırılır) ve
program sessizce çalışır; ya da geliştirme paketi mühür yüzünden açılmaz; ya da hata hangi dosyanın değiştiğini söylemez.
"""

from __future__ import annotations

import hashlib
import importlib.util
import os
import subprocess
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from test_lisans_api import ACIK
from uygulama import kurulum
from uygulama.ana import AcilisHatasi, uygulama_olustur
from uygulama.ayarlar import Ayarlar
from uygulama.lisans import muhur, muhur_listesi, paket
from yardimci import calisan_uygulama


def _agac(kok: Path) -> Path:
    (kok / "alt" / "derin").mkdir(parents=True)
    (kok / "baslat.py").write_text("print('açılış')\n", encoding="utf-8")
    (kok / "alt" / "a.sql").write_text("CREATE TABLE a ();\n", encoding="utf-8")
    (kok / "alt" / "derin" / "b.bin").write_bytes(bytes(range(256)))
    return kok


def _teslim(monkeypatch: pytest.MonkeyPatch, klasorler: dict[str, dict[str, str]]) -> None:
    monkeypatch.setattr(paket, "PAKET", True)
    monkeypatch.setattr(paket, "ACIK_ANAHTAR", ACIK)
    monkeypatch.setattr(paket, "IZ", "K7Q2M")
    monkeypatch.setattr(muhur_listesi, "KLASORLER", klasorler)


def test_ozetler_her_dosyanin_ozetini_goreli_yoluyla_tutar(tmp_path: Path):
    kok = _agac(tmp_path / "kok")
    ozet = muhur.ozetler(str(kok))
    assert set(ozet) == {"baslat.py", "alt/a.sql", "alt/derin/b.bin"}, "klasörler değil dosyalar; yol ayracı her sistemde /"
    assert ozet["alt/derin/b.bin"] == "sha256:" + hashlib.sha256(bytes(range(256))).hexdigest()


@pytest.mark.skipif(os.name == "nt", reason="bağlantı açmak Windows'ta yönetici ister; kutuda (Linux) koşar")
def test_baglantinin_hedefi_muhurde_icine_girilmez(tmp_path: Path):
    kok = _agac(tmp_path / "kok")
    (kok / "python3").symlink_to("baslat.py")
    (kok / "dis").symlink_to(tmp_path)  # klasöre bağlantı: içi (kok'un kendisi dahil) özetlenmez
    ozet = muhur.ozetler(str(kok))
    assert (ozet["python3"], ozet["dis"]) == ("bag:baslat.py", f"bag:{tmp_path}")
    (kok / "python3").unlink()
    (kok / "python3").symlink_to("alt/a.sql")
    assert muhur.farklar({str(kok): ozet}) == [f"{kok}/python3 değişmiş"], "bağlantının hedefi değişirse yakalanır"


def test_lgpl_kitapligin_klasorleri_muhurde_degil_ama_yanina_konan_dosya_yakalanir(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    """K-74 g: LGPL-3.0 kullanıcının kitaplığı değiştirebilmesini ister — psycopg klasörlerinin içi özetlenmez; ama kitaplık klasörüne
    konan dosya (her açılışta çalışan .pth, adı psycopg ile başlasa bile) yine yakalanır. Kırılırsa: ya LGPL'e aykırı olarak değiştirilmiş
    kitaplıkla program açılmaz ya da istisna kitaplık klasörüne kod sokmanın yolu olur."""
    kok = tmp_path / "python3.12"
    for klasor in ("site-packages/psycopg", "site-packages/psycopg_binary.libs", "site-packages/psycopg-3.3.6.dist-info", "site-packages/fastapi"):
        (kok / klasor).mkdir(parents=True)
        (kok / klasor / "x.py").write_text("x = 1\n", encoding="utf-8")
    monkeypatch.setitem(muhur.HARIC, str(kok), ("site-packages/psycopg*",))
    beklenen = {str(kok): muhur.ozetler(str(kok), muhur.HARIC[str(kok)])}
    assert set(beklenen[str(kok)]) == {"site-packages/fastapi/x.py"}, "psycopg klasörlerinin içi mühürde yok"
    (kok / "site-packages" / "psycopg" / "x.py").write_text("x = 2  # kullanıcı değiştirdi\n", encoding="utf-8")
    (kok / "site-packages" / "psycopg_binary.libs" / "yeni.so").write_bytes(b"\x7fELF")
    assert muhur.farklar(beklenen) == [], "LGPL kitaplığı değiştirilebilir"
    (kok / "site-packages" / "psycopg_kotu.pth").write_text("import os\n", encoding="utf-8")
    (kok / "site-packages" / "fastapi" / "x.py").write_text("x = 3\n", encoding="utf-8")
    assert muhur.farklar(beklenen) == [f"{kok}/site-packages/fastapi/x.py değişmiş", f"{kok}/site-packages/psycopg_kotu.pth eklenmiş"]


def test_paketin_desenleri_psycopg_ve_lxml_klasorlerini_disarida_tutar_gerisi_muhurde(tmp_path: Path):
    """K-76 b, K-85: paketin GERÇEK desenleri (derlenmiş mühür bunlarla yazılır ve denetlenir) psycopg'nin (LGPL-3.0) ve lxml'in
    klasörlerini dışarıda tutar — lxml'in ikili paketi GNU libiconv'u (LGPL-2.1) gömülü taşır; öteki kitaplıklar ve kitaplık klasörüne
    konan dosyalar (adı lxml ile başlayan .pth dahil) mühürde kalır. Kırılırsa: teslim paketinde kullanıcı LGPL hakkıyla lxml'i ya da
    psycopg'yi değiştirince program açılmaz (LGPL'e aykırı); ya da istisna başka bir kitaplığı değiştirmenin yolu olur."""
    kok = tmp_path / "python3.12"
    lgpl = ("site-packages/psycopg", "site-packages/psycopg_binary", "site-packages/psycopg_binary.libs", "site-packages/psycopg_pool",
            "site-packages/psycopg-3.3.6.dist-info", "site-packages/lxml", "site-packages/lxml-6.1.3.dist-info")
    for klasor in (*lgpl, "site-packages/fastapi", "site-packages/pydantic_core", "encodings"):
        (kok / klasor).mkdir(parents=True)
        (kok / klasor / "x.py").write_text("x = 1\n", encoding="utf-8")
    (kok / "site-packages" / "lxml_kotu.pth").write_text("import os\n", encoding="utf-8")
    ozet = muhur.ozetler(str(kok), muhur.HARIC["/usr/local/lib/python3.12"])
    assert set(ozet) == {"site-packages/fastapi/x.py", "site-packages/pydantic_core/x.py", "encodings/x.py", "site-packages/lxml_kotu.pth"}


def test_farklar_degisen_eklenen_silinen_ve_olmayan_klasor(tmp_path: Path):
    kok = _agac(tmp_path / "kok")
    beklenen = {str(kok): muhur.ozetler(str(kok))}
    assert muhur.farklar(beklenen) == []
    (kok / "baslat.py").write_text("print('değişti')\n", encoding="utf-8")
    (kok / "alt" / "derin" / "b.bin").unlink()
    (kok / "alt" / "sizinti.pth").write_text("import os\n", encoding="utf-8")
    assert muhur.farklar(beklenen) == [f"{kok}/alt/derin/b.bin silinmiş", f"{kok}/alt/sizinti.pth eklenmiş", f"{kok}/baslat.py değişmiş"]
    assert muhur.farklar({str(tmp_path / "olmayan"): {"x": "sha256:0"}}) == [f"{tmp_path / 'olmayan'} yok"]


def test_teslim_paketinde_muhur_tutmazsa_program_acilmaz(bos_veritabani: str, tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    kok = _agac(tmp_path / "kok")
    _teslim(monkeypatch, {str(kok): muhur.ozetler(str(kok))})
    with calisan_uygulama(bos_veritabani) as istemci:
        assert istemci.get("/api/lisans").status_code == 200, "mühür tutuyor: program açılır"
    (kok / "baslat.py").write_text("print('değişti')\n", encoding="utf-8")
    uyg = uygulama_olustur(Ayarlar(veritabani_url="postgresql://kimse@127.0.0.1:1/yok"))
    with pytest.raises(AcilisHatasi, match=r"mühür tutmuyor \(1 fark\): .*baslat\.py değişmiş"):
        with TestClient(uyg):
            pass
    for ek in range(12):
        (kok / f"ek{ek:02d}.py").write_text("x = 1\n", encoding="utf-8")
    with pytest.raises(muhur.MuhurHatasi, match=r"\(13 fark\): .* …$"):
        muhur.acilis_denetimi()
    monkeypatch.setattr(muhur_listesi, "KLASORLER", {})
    with pytest.raises(muhur.MuhurHatasi, match="mühür yok"):
        muhur.acilis_denetimi()


def test_gelistirme_paketinde_muhur_denetlenmez(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(paket, "PAKET", False)
    monkeypatch.setattr(muhur_listesi, "KLASORLER", {str(tmp_path / "olmayan"): {"x": "sha256:0"}})
    muhur.acilis_denetimi()


def test_muhur_tutmazsa_kurulum_hicbir_seye_dokunmadan_durur(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]):
    kok = _agac(tmp_path / "kok")
    beklenen = {str(kok): muhur.ozetler(str(kok))}
    (kok / "alt" / "a.sql").write_text("DROP POLICY yalitim ON mukellefler;\n", encoding="utf-8")
    _teslim(monkeypatch, beklenen)
    monkeypatch.setenv("VERITABANI_GOC_URL", "postgresql://kimse@127.0.0.1:1/yok")  # mühürden önce dokunulsaydı bağlantı hatası çıkardı
    assert kurulum.main() == 1
    hata = capsys.readouterr().err
    assert "MuhurHatasi" in hata and "a.sql değişmiş" in hata, hata


def test_muhur_yazici_listeyi_derlenecek_dosya_olarak_yazar(tmp_path: Path):
    kok = _agac(tmp_path / "kok")
    cikis = tmp_path / "muhur_listesi.py"
    assert muhur.yaz(cikis, [str(kok)]) == 3
    tanim = importlib.util.spec_from_file_location("deneme_muhur_listesi", cikis)
    assert tanim is not None and tanim.loader is not None
    yazilan = importlib.util.module_from_spec(tanim)
    tanim.loader.exec_module(yazilan)
    assert yazilan.KLASORLER == {str(kok): muhur.ozetler(str(kok))}
    (tmp_path / "bos").mkdir()
    for eksik in (tmp_path / "bos", tmp_path / "olmayan"):
        with pytest.raises(muhur.MuhurHatasi, match="boş ya da olmayan klasör"):
            muhur.yaz(tmp_path / "x.py", [str(kok), str(eksik)])
    kaynak = Path(muhur.__file__)
    if not kaynak.exists() or kaynak.suffix != ".py":
        return  # kutuda (derlenmiş kod) betik olarak çalıştırılacak kaynak yok; yapımda mühür aşaması onu koşar
    cikti = subprocess.run([sys.executable, str(kaynak), "yaz", str(tmp_path / "betik.py"), str(kok)], capture_output=True,
                           encoding="utf-8", env={**os.environ, "PYTHONIOENCODING": "utf-8"})
    assert cikti.returncode == 0 and "1 klasörde 3 dosya" in cikti.stdout, cikti.stdout + cikti.stderr
    bozuk = subprocess.run([sys.executable, str(kaynak), "yaz", str(tmp_path / "y.py"), str(tmp_path / "olmayan")], capture_output=True,
                           encoding="utf-8", env={**os.environ, "PYTHONIOENCODING": "utf-8"})
    assert bozuk.returncode == 1 and "PAKET YAPILAMADI" in bozuk.stderr, "boş klasörde yapım durur"
