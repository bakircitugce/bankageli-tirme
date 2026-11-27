"""
Lisans aracında gizli paket izi (T-41, K-72; araclar/lisans/, yalnız Geliştirici'de): her büroya bir iz, aynı büroya hep aynı iz (Türkçe
büyük / küçük harf ve boşluk farkı sayılmaz), defter gizli anahtarın yanında, bozuk defter açık hata verir ve üstüne yazılmaz;
numaradan iz ve büro okunur. Anahtar üretmeden önce: numaranın izi defterdeki büroyla tutmuyorsa, iz defterde yoksa ya da numara izsizse
anahtar üretilmez (yine-de / izsiz ile bilerek üretilir, uyarı satırıyla); komut satırında bu denetim parola sorulmadan, anahtar
üretilmeden önce yapılır; yenilemede de. incele anahtarın numarasındaki izi gösterir. Deneme dağıtımı (T-44, K-75): dağıtım diye
işaretlenen izin paketinden gelen numaraya anahtar her müşterinin adıyla üretilir (durmaz, hangi paket olduğunu söyler); işaret
yalnız iz açılırken konur, var olan izde sessizce değişmez; eski defterdeki işaretsiz izler büroya özel sayılır.
Kırılırsa: kopyalanmış paketten gelen numaraya sessizce anahtar verilir, güncelleme paketi başka izle yapılıp büronun anahtarı geçmez
olur, defter elle bozulunca iz kaybolur ya da yanlış büroya uyarısız anahtar gider.
"""

from __future__ import annotations

import uuid
from datetime import date
from pathlib import Path

import pytest

from test_lisans_araci import PAROLA, arac
from uygulama.lisans import imza, iz, kontrol

IZSIZ = kontrol.kurulum_numarasi(uuid.UUID("12345678-1234-4234-8234-123456789abc"))  # bu numara iz taşımıyor (test_lisans_iz.py)


def test_her_buroya_bir_iz_ayni_buroya_hep_ayni_iz(tmp_path: Path):
    defter = arac.paket_izleri.defter_yolu(tmp_path / "gizli.pem")
    assert defter == tmp_path / "paket-izleri.json", "defter gizli anahtarın yanında"
    a, yeni = arac.paket_izleri.iz_al(defter, "İstanbul Örnek Müşavirlik", date(2026, 11, 22))
    assert yeni and iz.gecerli(a.iz) and (a.buro, a.tarih) == ("İstanbul Örnek Müşavirlik", "2026-11-22")
    assert arac.paket_izleri.iz_al(defter, "  istanbul ÖRNEK  müşavirlik ", date(2026, 12, 1)) == (a, False), "güncelleme paketi aynı izle"
    b, yeni_b = arac.paket_izleri.iz_al(defter, "Ankara Örnek Büro", date(2026, 11, 22))
    assert yeni_b and b.iz != a.iz
    assert (arac.paket_izleri.bul(defter, a.iz), arac.paket_izleri.bul(defter, b.iz)) == (a, b)
    with pytest.raises(arac.paket_izleri.DefterHatasi, match="boş"):
        arac.paket_izleri.iz_al(defter, "  ", date(2026, 11, 22))
    defter.write_text("{bozuk", encoding="utf-8")
    with pytest.raises(arac.paket_izleri.DefterHatasi, match="okunamadı"):
        arac.paket_izleri.iz_al(defter, "İzmir Örnek Büro", date(2026, 11, 22))
    assert defter.read_text(encoding="utf-8") == "{bozuk", "bozuk defterin üstüne yazılmaz (eski izler kaybolurdu)"


def test_numaradan_buro_okunur_tutmayan_numaraya_anahtar_uretilmez(tmp_path: Path):
    defter = tmp_path / "paket-izleri.json"
    a, _ = arac.paket_izleri.iz_al(defter, "Örnek Büro A", date(2026, 11, 22))
    numara = iz.kurulum_numarasi(uuid.uuid4(), a.iz)
    assert f"paket izi {a.iz} · Örnek Büro A" in arac.numara_kaynagi(defter, numara)
    assert "Örnek Büro A" in arac.kaynak_denetimi(defter, numara, "örnek büro a")
    with pytest.raises(arac.AracHatasi, match="'Örnek Büro A' için yapılan paketten geliyor"):
        arac.kaynak_denetimi(defter, numara, "Örnek Büro B")
    assert arac.kaynak_denetimi(defter, numara, "Örnek Büro B", yine_de=True).startswith("DİKKAT"), "bilerek üretilir, uyarıyla"
    bilinmeyen = iz.kurulum_numarasi(uuid.uuid4(), "ZZZZZ" if a.iz != "ZZZZZ" else "YYYYY")
    for islem in (lambda: arac.kaynak_denetimi(defter, bilinmeyen, "Örnek Büro A"), lambda: arac.numara_kaynagi(defter, bilinmeyen)):
        with pytest.raises(arac.AracHatasi, match="defterde yok"):
            islem()
    assert arac.kaynak_denetimi(defter, bilinmeyen, "Örnek Büro A", yine_de=True).startswith("DİKKAT")
    for islem in (lambda: arac.kaynak_denetimi(defter, IZSIZ, "Örnek Büro A", yine_de=True), lambda: arac.numara_kaynagi(defter, IZSIZ)):
        with pytest.raises(arac.AracHatasi, match="gizli iz taşımıyor"):
            islem()
    assert "--izsiz" in arac.kaynak_denetimi(defter, IZSIZ, "Deneme", izsiz=True), "izsiz numaraya anahtar yalnız bilerek"


def test_komut_satirinda_denetim_parola_ve_anahtardan_once(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]):
    monkeypatch.setenv("LISANS_PAROLASI", PAROLA)
    gizli = tmp_path / "gizli.pem"
    assert arac.ana(["anahtar-olustur", str(gizli)]) == 0
    acik = capsys.readouterr().out.strip().splitlines()[-1]
    assert arac.ana(["paket-izi", str(gizli), "--buro", "Örnek Büro A"]) == 0
    cikti = capsys.readouterr().out
    paket_izi = cikti.split("Paket izi: ")[1].split(" ")[0]
    assert iz.gecerli(paket_izi) and f"PAKET_IZI={paket_izi}" in cikti, "paketin yapım argümanı yazılır"
    numara = iz.kurulum_numarasi(uuid.uuid4(), paket_izi)
    assert arac.ana(["numara", str(gizli), numara]) == 0 and "Örnek Büro A" in capsys.readouterr().out
    assert arac.ana(["uret", str(gizli), "--kurulum", numara, "--buro", "Örnek Büro A", "--gun", "30"]) == 0
    satirlar = capsys.readouterr().out.strip().splitlines()
    assert "Örnek Büro A" in satirlar[0] and imza.coz(satirlar[-1], acik).kurulum == numara
    assert arac.ana(["incele", satirlar[-1]]) == 0 and f"paket_izi: {paket_izi}" in capsys.readouterr().out
    assert arac.ana(["yenile", str(gizli), satirlar[-1], "--gun", "30"]) == 0, "yenileme kendi büronun izinden geçer"
    capsys.readouterr()
    assert arac.ana(["uret", str(gizli), "--kurulum", numara, "--buro", "Örnek Büro B", "--gun", "30", "--yine-de"]) == 0
    baskasinin = capsys.readouterr().out.strip().splitlines()
    assert baskasinin[0].startswith("DİKKAT")
    monkeypatch.setattr(arac, "gizli_anahtar", lambda *_: pytest.fail("denetim tutmazken gizli anahtar açılmamalı"))
    for argumanlar in (["uret", str(gizli), "--kurulum", numara, "--buro", "Örnek Büro B", "--gun", "30"],
                       ["yenile", str(gizli), baskasinin[-1], "--gun", "30"],
                       ["uret", str(gizli), "--kurulum", IZSIZ, "--buro", "Deneme", "--gun", "30"]):
        assert arac.ana(argumanlar) == 1, argumanlar
        assert "HATA:" in capsys.readouterr().err
    assert arac.ana(["numara", str(gizli), IZSIZ]) == 1


def test_deneme_dagitimi_izinde_anahtar_musterinin_adiyla_uretilir(tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
                                                                    capsys: pytest.CaptureFixture[str]):
    defter = tmp_path / "paket-izleri.json"
    dagitim, yeni = arac.paket_izleri.iz_al(defter, "Tuğçe — müşteri denemeleri", date(2026, 11, 23), dagitim=True)
    ozel, _ = arac.paket_izleri.iz_al(defter, "Örnek Büro A", date(2026, 11, 23))
    assert yeni and (dagitim.dagitim, ozel.dagitim) == (True, False)
    assert arac.paket_izleri.bul(defter, dagitim.iz) == dagitim, "işaret deftere yazılır ve geri okunur"
    numara = iz.kurulum_numarasi(uuid.uuid4(), dagitim.iz)
    for musteri in ("Deneme Müşterisi 1", "Başka Müşteri Ltd."):
        bilgi = arac.kaynak_denetimi(defter, numara, musteri)
        assert "deneme dağıtımı 'Tuğçe — müşteri denemeleri'" in bilgi and f"anahtar '{musteri}' adına" in bilgi, bilgi
    assert "deneme dağıtımı" in arac.numara_kaynagi(defter, numara)
    with pytest.raises(arac.AracHatasi, match="'Örnek Büro A' için yapılan paketten"):  # büroya özel izde uyarı sürer
        arac.kaynak_denetimi(defter, iz.kurulum_numarasi(uuid.uuid4(), ozel.iz), "Deneme Müşterisi 1")
    for buro, isaret in (("Tuğçe — müşteri denemeleri", False), ("Örnek Büro A", True)):
        with pytest.raises(arac.paket_izleri.DefterHatasi, match="işaret değiştirilmez"):
            arac.paket_izleri.iz_al(defter, buro, date(2026, 11, 24), dagitim=isaret)
    eski = tmp_path / "eski.json"
    eski.write_text('{"izler": [{"iz": "K7Q2M", "buro": "Eski Büro", "tarih": "2026-11-22"}]}', encoding="utf-8")
    assert arac.paket_izleri.bul(eski, "K7Q2M").dagitim is False, "T-41 defterindeki işaretsiz iz büroya özel"
    monkeypatch.setenv("LISANS_PAROLASI", PAROLA)
    gizli = tmp_path / "gizli.pem"
    assert arac.ana(["anahtar-olustur", str(gizli)]) == 0
    acik = capsys.readouterr().out.strip().splitlines()[-1]
    assert arac.ana(["paket-izi", str(gizli), "--buro", "Tuğçe — müşteri denemeleri", "--dagitim"]) == 0
    paket_izi = capsys.readouterr().out.split("Paket izi: ")[1].split(" ")[0]
    numara = iz.kurulum_numarasi(uuid.uuid4(), paket_izi)
    assert arac.ana(["uret", str(gizli), "--kurulum", numara, "--buro", "Deneme Müşterisi 1", "--gun", "30"]) == 0
    satirlar = capsys.readouterr().out.strip().splitlines()
    assert "deneme dağıtımı" in satirlar[0] and imza.coz(satirlar[-1], acik).buro == "Deneme Müşterisi 1", "anahtar müşterinin adıyla"
