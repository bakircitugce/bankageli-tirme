"""
Görüntüden okuma katmanı (T-18) — motor (Tesseract) GEREKTİRMEYEN sınamalar: motor çıktısının (TSV) satırlara dizilişi, yön düzeltmesinin
kararları (sahte okuma ve sahte yön tespitiyle), harfe benzeyen rakamlar, sağa hizalı sütun, motor yokken ve hata verirken açık hata,
PDF ile fotoğrafın gri görüntüye çevrilişi (sınırlar, EXIF yönü, bozuk dosya), PDF çiziminin tek kilitten geçişi ve katmanın motora
verdiği istek. Gerçek motorla okuma test_goruntu_motoru.py'de (kutuda koşar). Değerler uydurmadır.

Kırılırsa: satırlar karışık sırayla gelir ya da sözcükler satırına düşmez; ters sayfa ters okunur, düz sayfa boş yere döndürülür ya da
yan sayfa yanlış yöne çevrilir; yön tespiti çalışmadığında iz kalmaz; motor yokken okuma sessizce boş döner; motorun İngilizce hata çıktısı
kullanıcıya gider; devleşen dosya sunucuyu kilitler; iki istek aynı anda PDF çizip sunucuyu çökertir.
"""

from __future__ import annotations

import io
import logging
import os
import subprocess
import sys
import threading
from pathlib import Path

import pytest
from PIL import Image

from goruntu_fikstur import jpeg_yaz, kayipsiz_pdf_yaz
from pdf_yazici import pdf_yaz, sifrele
from uygulama.goruntu import hucre, motor, satirlar, sayfa, yon
from uygulama.goruntu.motor import GoruntuHatasi
from uygulama.goruntu.satirlar import Satir, Sozcuk

BASLIK = "level\tpage_num\tblock_num\tpar_num\tline_num\tword_num\tleft\ttop\twidth\theight\tconf\ttext"


def _tsv(*sozcukler: tuple[int, int, int, int, int, str, float]) -> str:
    """(blok, paragraf, satır, sol, üst, metin, güven) → motorun TSV'si; metinsiz sayfa kaydı da eklenir."""
    govde = [BASLIK, "1\t1\t0\t0\t0\t0\t0\t0\t2480\t3508\t-1\t"]
    govde += [f"5\t1\t{b}\t{p}\t{s}\t{i}\t{sol}\t{ust}\t{20 * len(m)}\t30\t{g}\t{m}" for i, (b, p, s, sol, ust, m, g) in enumerate(sozcukler, 1)]
    return "\n".join(govde) + "\n"


def _satirlar(guven: float, sozcuk: int = 8) -> list[Satir]:
    return [Satir(1, 1, tuple(Sozcuk("kelime", 100 * i, 10, 80, 20, guven) for i in range(sozcuk)))]


def _hata(kod: str, islev, *args) -> GoruntuHatasi:  # type: ignore[no-untyped-def]
    with pytest.raises(GoruntuHatasi) as hata:
        islev(*args)
    assert hata.value.kod == kod, hata.value.kod
    return hata.value


def test_tsv_satirlari_ustten_alta_sozcukleri_soldan_saga_dizer():
    tsv = _tsv((2, 1, 1, 100, 500, "TOPLAM", 91.0), (2, 1, 1, 900, 502, "*1.234,56", 88.5), (1, 1, 2, 300, 150, "NO:", 90.0),
               (1, 1, 2, 100, 151, "FİŞ", 93.0), (1, 1, 1, 100, 100, "Z", 95.0), (1, 1, 1, 160, 100, "RAPORU", 94.0), (1, 1, 1, 400, 100, " ", 0.0))
    okunan = satirlar.tsv_coz(tsv, 2)
    assert [(s.sayfa, s.no, s.metin) for s in okunan] == [(2, 1, "Z RAPORU"), (2, 2, "FİŞ NO:"), (2, 3, "TOPLAM *1.234,56")]
    son = okunan[2].sozcukler[1]
    assert (son.sol, son.sag, son.ust, son.alt, son.guven) == (900, 900 + 20 * 9, 502, 532, 88.5)


def test_tsv_bozuk_satir_atlanir_ama_gunluge_yazilir(caplog: pytest.LogCaptureFixture):
    tsv = _tsv((1, 1, 1, 100, 100, "ŞEKER", 90.0)) + "5\t1\t1\t1\t1\t2\tx\t100\t20\t30\t90\tÇAY\n"
    with caplog.at_level(logging.WARNING, logger="constat.goruntu"):
        assert [s.metin for s in satirlar.tsv_coz(tsv, 1)] == ["ŞEKER"]
    assert "çözülemeyen motor satırı" in caplog.text


def test_dik_sayfada_yon_tespiti_calismaz_az_sozcukte_de():
    def osd(_):  # type: ignore[no-untyped-def]
        raise AssertionError("dik sayfada yön tespiti çağrılmaz")

    resim = Image.new("L", (40, 20), 255)
    for okunan in (_satirlar(90.0), _satirlar(10.0, sozcuk=7)):
        sonuc = yon.yonu_duzelt(resim, okunan, 1, lambda *_: [], osd)
        assert (sonuc.resim, sonuc.satirlar, sonuc.aci, sonuc.uyarilar) == (resim, okunan, 0, ())


@pytest.mark.parametrize(("aci", "beklenen_boyut", "siyah", "beyaz"), [(180, (300, 100), (290, 50), (10, 50)), (90, (100, 300), (50, 10), (50, 290)),
                                                                     (270, (100, 300), (50, 290), (50, 10))])
def test_ters_ve_yan_sayfa_saat_yonunde_dondurulup_yeniden_okunur(aci: int, beklenen_boyut, siyah, beyaz):  # type: ignore[no-untyped-def]
    resim = Image.new("L", (300, 100), 255)
    resim.paste(0, (0, 0, 40, 100))  # solda kara şerit: saat yönünde 90° dönünce üste, 180°'de sağa, 270°'de alta gider
    okunanlar: list[tuple[int, int]] = []

    def oku(goruntu, _no):  # type: ignore[no-untyped-def]
        okunanlar.append(goruntu.size)
        return _satirlar(92.0)

    sonuc = yon.yonu_duzelt(resim, _satirlar(20.0), 1, oku, lambda _: f"Page number: 0\nOrientation in degrees: {aci}\nRotate: {aci}\n")
    assert (sonuc.aci, sonuc.uyarilar, okunanlar, sonuc.resim.size) == (aci, (), [beklenen_boyut], beklenen_boyut)
    assert sonuc.resim.getpixel(siyah) == 0 and sonuc.resim.getpixel(beyaz) == 255, "motorun açısı saat yönü: PIL'e eksiyle verilir"
    assert sonuc.satirlar == _satirlar(92.0)


def test_yon_tespiti_calismazsa_ya_da_donme_duzeltmezse_duz_okuma_kalir_uyari_duser(caplog: pytest.LogCaptureFixture):
    resim, duz = Image.new("L", (30, 10), 255), _satirlar(20.0)

    def bozuk_osd(_):  # type: ignore[no-untyped-def]
        raise GoruntuHatasi("motor_hata_verdi", "x")

    with caplog.at_level(logging.WARNING, logger="constat.goruntu"):
        calismadi = yon.yonu_duzelt(resim, duz, 3, lambda *_: _satirlar(99.0), bozuk_osd)
        duzelmedi = yon.yonu_duzelt(resim, duz, 4, lambda *_: _satirlar(15.0), lambda _: "Rotate: 180")
    assert (calismadi.resim, calismadi.satirlar, calismadi.aci, calismadi.uyarilar) == (resim, duz, 0, ("yon_tespiti_calismadi",))
    assert (duzelmedi.resim, duzelmedi.satirlar, duzelmedi.aci, duzelmedi.uyarilar) == (resim, duz, 0, ("yon_duzelmedi",))
    assert "sayfa 3" in caplog.text and "sayfa 4" in caplog.text


def test_yon_acisi_ciktidan():
    assert [yon.yon_acisi(c) for c in ("Rotate: 270\n", "Rotate:90", "Rotate: 360", "Orientation in degrees: 180", "")] == [270, 90, 0, 0, 0]


def test_rakamlastir_harfe_benzeyen_rakamlari_geri_cevirir():
    assert hucre.rakamlastir("O.OOO,OO") == "0.000,00" and hucre.rakamlastir("-1.S27,8Z") == "-1.527,82"
    assert hucre.rakamlastir("l8/1l/2O26") == "18/11/2026" and hucre.rakamlastir("1 456,78") == "1456,78"
    assert hucre.rakamlastir("TR46 9999") == "TR469999", "öteki harflere (T, R) dokunulmaz"


def _s(metin: str, sol: int, sag: int) -> Sozcuk:
    return Sozcuk(metin, sol, 100, sag - sol, 20, 90.0)


def test_sutun_hucresi_sag_kenardan_bolunmus_sayi_birlesir_leke_karismaz():
    satir = Satir(1, 1, (_s("18.11.2026", 100, 220), _s("-1,", 400, 430), _s("250.50", 432, 502), _s("9,749.50", 600, 690)))
    assert hucre.sutun_metni(satir, 505)[0] == "-1,250.50" and hucre.sutun_metni(satir, 690)[0] == "9,749.50"
    assert hucre.sutun_metni(satir, 900) == ("", [])
    leke = Satir(1, 2, (_s("oo", 1263, 1297), _s("1,234,567,890.12", 1309, 1562)))
    assert hucre.sutun_metni(leke, 1550)[0] == "1,234,567,890.12", "sütunlar arasındaki leke hücreye karışmaz"
    turkce = Satir(1, 3, (_s("-5.000", 969, 1055), _s(".000.000,00", 1067, 1236), _s("123.456,78", 1401, 1562)))
    assert hucre.sutun_metni(turkce, 1237)[0] == "-5.000.000.000,00", "Türkçe yazımda da binlik gruplu sol parça yapışır"
    uzak = Satir(1, 4, (_s("-5.000", 969, 1040), _s(".000.000,00", 1067, 1236)))
    assert hucre.sutun_metni(uzak, 1237)[0] == ".000.000,00", "12 pikselden uzak parça ayrı hücre sayılır"


def test_motor_yoksa_acik_hata_verilmis_yol_bulunamazsa_baska_motora_gecilmez(monkeypatch: pytest.MonkeyPatch, tmp_path: Path):
    monkeypatch.setenv("GORUNTU_MOTORU", str(tmp_path / "olmayan-motor.exe"))
    assert motor.motor_komutu() is None and not motor.kullanilabilir()
    hata = _hata("motor_yok", satirlar.oku, jpeg_yaz(Image.new("L", (64, 32), 255)))
    assert "Tesseract" in hata.mesaj, "okuma sessizce boş dönmez"


def test_motor_pathte_bulunur_verilen_yol_yanlissa_pathe_dusulmez(monkeypatch: pytest.MonkeyPatch, tmp_path: Path):
    sahte = tmp_path / ("tesseract.exe" if sys.platform == "win32" else "tesseract")
    sahte.write_bytes(b"")
    sahte.chmod(0o755)
    monkeypatch.setenv("PATH", str(tmp_path))
    monkeypatch.delenv("GORUNTU_MOTORU", raising=False)
    assert Path(motor.motor_komutu() or "").resolve() == sahte.resolve()
    monkeypatch.setenv("GORUNTU_MOTORU", str(tmp_path / "baska" / "tesseract"))
    assert motor.motor_komutu() is None, "ayarda verilen motor yoksa başka motora sessizce geçilmez"


def test_motor_isteyen_test_motor_yokken_atlanir_kutuda_kirmizi_olur(tmp_path: Path):
    """Kırılırsa: paket motorsuz yapılsa bile kutudaki testler 'atlandı' der ve yeşil görünür (conftest.py pytest_runtest_setup)."""
    ortam = {**os.environ, "GORUNTU_MOTORU": str(tmp_path / "olmayan-motor")}
    komut = [sys.executable, "-m", "pytest", "testler/test_goruntu_motoru.py::test_paketin_motoru_ve_modelleri", "-rs", "-p", "no:cacheprovider"]
    kok = Path(__file__).resolve().parents[1]
    gelistirme = subprocess.run(komut, cwd=kok, env={k: v for k, v in ortam.items() if k != "GORUNTU_MOTORU_ZORUNLU"}, capture_output=True, text=True)
    assert gelistirme.returncode == 0 and "1 skipped" in gelistirme.stdout and "AGENTS.md" in gelistirme.stdout, gelistirme.stdout
    kutu = subprocess.run(komut, cwd=kok, env={**ortam, "GORUNTU_MOTORU_ZORUNLU": "1"}, capture_output=True, text=True)
    assert kutu.returncode == 1 and "1 error" in kutu.stdout and "GORUNTU_MOTORU_ZORUNLU" in kutu.stdout, kutu.stdout


def test_motor_hata_verirse_ingilizce_ciktisi_yalniz_gunlukte(monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture):
    monkeypatch.setenv("GORUNTU_MOTORU", sys.executable)  # "python stdin stdout …": dosya bulunamaz, sıfırdan farklı çıkar
    with caplog.at_level(logging.WARNING, logger="constat.goruntu"):
        hata = _hata("motor_hata_verdi", motor.oku, b"\x89PNG", ["-l", "tur"])
    assert "stdin" not in hata.mesaj and "stdin" in caplog.text


def test_motor_suresi_asilir_ya_da_baslatilamazsa_acik_hata(monkeypatch: pytest.MonkeyPatch, tmp_path: Path):
    monkeypatch.setenv("GORUNTU_MOTORU", sys.executable)
    _hata("motor_calismadi", motor._calistir, ["-c", "import time; time.sleep(30)"], None, 1)
    calismayan = tmp_path / "motor.txt"
    calismayan.write_text("çalıştırılabilir değil", encoding="utf-8")
    monkeypatch.setenv("GORUNTU_MOTORU", str(calismayan))
    _hata("motor_calismadi", motor.oku, b"", [])


def test_pdf_sayfalari_300_dpi_gri_goruntu():
    resimler = sayfa.goruntuler(pdf_yaz([[(72, 700, "BIRINCI SAYFA")], [(72, 700, "IKINCI SAYFA")]], boyut=24))
    assert len(resimler) == 2 and all(r.mode == "L" and r.info["dpi"] == (300, 300) for r in resimler)
    assert all(abs(r.width - 2480) <= 1 and abs(r.height - 3508) <= 1 for r in resimler), "A4 = 595 × 842 nokta, 300 dpi"
    assert all(r.getextrema() == (0, 255) for r in resimler), "yazı çizildi (kara piksel var)"


def test_pdf_sinirlari_bozuk_ve_sifreli_pdf(monkeypatch: pytest.MonkeyPatch):
    iki_sayfa = pdf_yaz([[(72, 700, "A")], [(72, 700, "B")]])
    _hata("dosya", sayfa.goruntuler, b"%PDF-1.4 bozuk")
    _hata("dosya", sayfa.goruntuler, sifrele(iki_sayfa, "gizli"))
    monkeypatch.setattr(sayfa, "SAYFA_SINIRI", 1)
    _hata("cok_buyuk", sayfa.goruntuler, iki_sayfa)
    monkeypatch.setattr(sayfa, "SAYFA_SINIRI", 40)
    monkeypatch.setattr(sayfa, "PIKSEL_SINIRI", 1_000_000)
    _hata("cok_buyuk", sayfa.goruntuler, iki_sayfa)


def test_fotograf_exif_yonu_uygulanir_gri_olur_dpi_atilir():
    dik = Image.new("L", (300, 100), 255)
    dik.paste(0, (0, 0, 40, 100))
    yatik = dik.rotate(90, expand=True)  # telefon yan tutuldu: görüntü yan saklanır, EXIF 6 "göstermek için 90° saat yönünde döndür" der
    for icerik in (jpeg_yaz(yatik, exif_yonu=6), jpeg_yaz(dik)):
        resim = sayfa.goruntuler(icerik)[0]
        assert (resim.mode, resim.size, "dpi" in resim.info) == ("L", (300, 100), False)
        assert resim.getpixel((10, 50)) < 60 and resim.getpixel((290, 50)) > 200
    png = io.BytesIO()
    dik.convert("RGB").save(png, format="PNG")
    assert sayfa.goruntuler(png.getvalue())[0].mode == "L"


def test_fotograf_bozuk_buyuk_ya_da_desteklenmeyen(monkeypatch: pytest.MonkeyPatch):
    tam = jpeg_yaz(Image.new("L", (400, 300), 128))
    _hata("dosya", sayfa.goruntuler, tam[: len(tam) // 2])
    _hata("dosya", sayfa.goruntuler, b"\xff\xd8\xff bozuk")
    assert "PDF, JPEG ve PNG" in _hata("bicim", sayfa.goruntuler, b"GIF89a....").mesaj
    monkeypatch.setattr(sayfa, "PIKSEL_SINIRI", 400 * 300 - 1)
    _hata("cok_buyuk", sayfa.goruntuler, tam)


def test_pdf_cizimi_tek_kilitten_gecer():
    """🔴 PDFium iş parçacığına güvenli değil: kilit tutulurken başka iş parçacığının çizimi bekler, kilit bırakılınca biter."""
    icerik, sonuc = pdf_yaz([[(72, 700, "KILIT")]]), []
    is_parcacigi = threading.Thread(target=lambda: sonuc.extend(sayfa.pdf_sayfalari(icerik)))
    with sayfa.PDFIUM_KILIDI:
        is_parcacigi.start()
        is_parcacigi.join(0.5)
        assert is_parcacigi.is_alive() and sonuc == [], "kilit tutulurken PDF çizilmez"
    is_parcacigi.join(30)
    assert len(sonuc) == 1


def test_katman_motora_png_verir_pdf_sayfasinda_cozunurlukle(monkeypatch: pytest.MonkeyPatch):
    istekler: list[tuple[dict, list[str]]] = []

    def sahte_motor(png: bytes, argumanlar: list[str], sure: int = 0) -> str:
        istekler.append((Image.open(io.BytesIO(png)).info, argumanlar))
        return _tsv(*((1, 1, 1, 100 * i, 100, "TOPLAM", 91.0) for i in range(8)))

    monkeypatch.setattr(motor, "oku", sahte_motor)
    okuma = satirlar.oku(kayipsiz_pdf_yaz([Image.new("L", (600, 300), 255)]))
    assert [(o.no, len(o.satirlar), o.aci, o.guven, o.uyarilar) for o in okuma] == [(1, 1, 0, 91.0, ())]
    bilgi, argumanlar = istekler[0]
    assert argumanlar == ["-l", "tur", "--psm", "6", "tsv"] and round(bilgi["dpi"][0]) == 300
    istekler.clear()
    assert satirlar.oku(jpeg_yaz(Image.new("L", (600, 300), 255)))[0].aci == 0 and "dpi" not in istekler[0][0], "fotoğrafın dpi'si motora gitmez"


def test_hucre_beyaz_listeyle_tek_satir_buyutulmus_kirpintidan_okunur(monkeypatch: pytest.MonkeyPatch):
    istekler: list[tuple[tuple[int, int], list[str]]] = []

    def sahte_motor(png: bytes, argumanlar: list[str], sure: int = 0) -> str:
        istekler.append((Image.open(io.BytesIO(png)).size, argumanlar))
        return " -1 234,56\n"

    monkeypatch.setattr(motor, "oku", sahte_motor)
    resim = Image.new("L", (200, 100), 255)
    assert hucre.hucre_oku(resim, 10, 10, 60, 30) == "-1234,56", "boşluk atılır"
    assert hucre.hucre_yeniden_oku(resim, [Sozcuk("-1.234,56", 20, 40, 50, 20, 60.0)], "0123456789") == "-1234,56"
    beyaz_liste = ["-l", "eng", "--psm", "7", "-c"]
    assert istekler == [((100, 64), [*beyaz_liste, "tessedit_char_whitelist=0123456789.,-"]),  # (10..60) × (10−6..30+6), iki kat
                        ((124, 64), [*beyaz_liste, "tessedit_char_whitelist=0123456789"])]  # sözcüğün kutusu ± 6 piksel
