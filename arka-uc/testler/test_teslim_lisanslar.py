"""
Üçüncü taraf lisans dosyası (T-42; teslim/lisans_toplama.py, lisans_metinleri.py, imaj_icinden.py). Kurallar: dosyanın başında iki dilde
"Constat'ın telif notu bu bileşenlere uygulanmaz"; LGPL-3.0 bölümü psycopg'nin sürümünü, telif satırını, değiştirme hakkını (mühürde
değil), tersine mühendisliğin kısıtlanmadığını ve kaynak kodun yerini söyler; her bileşen listede, her lisans metni bir kez (aynısı ilkine
gönderir); Debian paketinde kaynak paket adı farklıysa yazılır; kaynak kodları için iki dilde yazılı teklif (K-76 e). Fail-closed: lisans metni olmayan kitaplık, GPL'li (LGPL olmayan) Python ya
da ekran kitaplığı, LGPL varken GPL-3 metni yok, boş metin → açık hata. apk listesi satır satır okunur (bağımlılık grubu atlanır,
tanınmayan satır açık hata); ekran kitaplıkları kilit dosyasından, yalnız ürüne girenler, node_modules sürümü kilitle aynı olmalı.
T-52 (K-85): lisans METNİNDE kopyleft izi olan her kitaplık adı ve sürümüyle incelenmiş olmalı (lisans_incelemesi.py); LGPL'li Python
kitaplığı mühür dışında olmalı (ifadesi LGPL ya da içine LGPL gömülü); gömülü LGPL bileşen (lxml'in GNU libiconv'u) 1. bölümde sürümü,
telif satırı, değiştirme hakkı ve kaynağıyla, LGPL-2.1 metni 6. bölümde; mühür dışı liste ile mühürün desenleri aynı.
Kırılırsa: paket LGPL'in istediği notlar ya da GPL'in istediği yazılı teklif olmadan dağıtılır, bir bileşenin lisansı listeden sessizce düşer, kapalı ürüne GPL'li kitaplık
fark edilmeden girer, başka sürümün lisans metni yazılır ya da bir kitaplığın içine gömülü LGPL kodu (lisans ifadesinde görünmeyen)
fark edilmeden mühürlü kalır.
"""

from __future__ import annotations

import fnmatch
import json
from pathlib import Path

import pytest

from teslim_yardimci import teslim_modulu
from uygulama.lisans import muhur

toplama = teslim_modulu("lisans_toplama")
metinler = teslim_modulu("lisans_metinleri")
imaj_icinden = teslim_modulu("imaj_icinden")
inceleme = teslim_modulu("lisans_incelemesi")
LXML_METNI = ("lxml is copyright Infrae and distributed under the BSD license. The officiall distributed binary wheels include bundled "
              "versions of the libraries zlib, iconv, libxml2, libxslt and libexslt. **iconv**: LGPL 2.1")


def _metin(ad: str) -> list[dict]:
    return [{"dosya": "LICENSE", "metin": f"{ad} lisans metni"}]


def _veri() -> dict:
    lgpl = [{"dosya": "licenses/LICENSE.txt", "metin": "LGPL3 METNI"}]
    return {
        "arka_uc": {
            "python": {"surum": "3.12.8", "metin": "PSF METNI"},
            "kitapliklar": [{"ad": "fastapi", "surum": "1.0", "lisans": "MIT", "metinler": _metin("fastapi")},
                            {"ad": "psycopg", "surum": "3.3.6", "lisans": "LGPL-3.0-only", "metinler": lgpl},
                            {"ad": "psycopg-pool", "surum": "3.3.3", "lisans": "LGPL-3.0-only", "metinler": lgpl}],
            "debian": [{"ad": "bash", "surum": "5.2", "kaynak": "bash", "kaynak_surum": "5.2"},
                       {"ad": "libtesseract5", "surum": "5.3.0-2", "kaynak": "tesseract", "kaynak_surum": "5.3.0-2"}],
            "standart": {"Apache-2.0": "APACHE METNI", "GPL-3": "GNU GPL UC METNI", "LGPL-3": "LGPL3 METNI"},
            "tesseract": {"tesseract-ocr": "TESSERACT METNI"},
            "psycopg_telif": ["Copyright (C) 2020 The Psycopg Team"],
            "psycopg_kitapliklari": ["libpq-e9b5c9ac.so.5.18"],
        },
        "nuitka": {"surum": "4.3.5", "notice": "NUITKA NOTICE", "istisna": "NUITKA ISTISNA"},
        "kapi": {"imaj": "constat-kapi:1", "nginx": [{"ad": "nginx", "metin": "NGINX METNI"}],
                 "alpine": [{"ad": "busybox", "surum": "1.37.0-r13", "kaynak": "busybox", "lisans": "GPL-2.0-only"}],
                 "npm": [{"ad": "react", "surum": "19.3.0", "lisans": "MIT", "metinler": _metin("react")}]},
        "veritabani": {"imaj": "postgres:16-alpine", "surum": "postgres (PostgreSQL) 16.14", "telif": "PG METNI",
                       "alpine": [{"ad": "musl", "surum": "1.2.5-r9", "kaynak": "musl", "lisans": "MIT"}]},
    }


def test_dosya_kisitlamanin_uygulanmadigini_ve_lgpl_haklarini_soyler():
    yazi = metinler.metin(_veri(), "0.1.0-deneme")
    bas = yazi.split("İÇİNDEKİLER")[0]
    assert "Constat 0.1.0-deneme" in bas and "bileşenlere UYGULANMAZ" in bas and "do NOT apply to the components" in bas
    lgpl = yazi.split("1. LGPL BİLEŞENLER")[1].split("2. ARKA UÇ İMAJI")[0]  # içindekiler satırı değil, bölümün kendisi
    for parca in ("psycopg 3.3.6", "psycopg-pool 3.3.3", "Copyright (C) 2020 The Psycopg Team", "değişiklik kilidinin (mühür)",
                  "tersine mühendislik Constat'ın telif notuyla kısıtlanmaz", "not restricted by", "https://github.com/psycopg/psycopg",
                  "libpq-e9b5c9ac.so.5.18"):
        assert parca in lgpl, parca
    for parca in ("fastapi==1.0", "react@19.3.0", "Nuitka 4.3.5", "busybox 1.37.0-r13 (busybox) GPL-2.0-only", "musl 1.2.5-r9",
                  "postgres (PostgreSQL) 16.14", "bash 5.2\n", "libtesseract5 5.3.0-2  (kaynak: tesseract 5.3.0-2)"):
        assert parca in yazi, parca
    for metin in ("PSF METNI", "fastapi lisans metni", "NUITKA ISTISNA", "TESSERACT METNI", "NGINX METNI", "react lisans metni", "PG METNI",
                  "GNU GPL UC METNI", "APACHE METNI"):
        assert yazi.count(metin) == 1, metin
    assert yazi.count("LGPL3 METNI") == 1, "aynı metin bir kez (psycopg, psycopg-pool ve standart LGPL-3 aynı)"
    assert 'psycopg-pool 3.3.3 — licenses/LICENSE.txt: metni "psycopg 3.3.6 — licenses/LICENSE.txt" ile aynı' in yazi


def test_kaynak_kodu_icin_yazili_teklif_iki_dilde():
    """K-76 e: GPL-2.0'lı bileşenler (BusyBox, apk-tools) yalnız adresle dağıtılamaz — GPLv2 md. 3(b) en az üç yıl geçerli, isteyen herkese
    yazılı teklif ister. Kırılırsa paket GPL'e aykırı dağıtılır ya da teklif Constat'ın kendi kodunu da kapsar gibi okunur."""
    yazi = metinler.metin(_veri(), "0.1.0-deneme")
    bas = yazi.split("İÇİNDEKİLER")[0]
    assert "5. bölümdeki yazılı teklif" in bas and "written offer in section 5" in bas
    kaynak = yazi.split("5. KAYNAK KODLARI")[1].split("6. LİSANS METİNLERİ")[0]  # içindekiler satırı değil, bölümün kendisi
    duz = " ".join(kaynak.split())  # satır kırılımı cümleyi bölmesin
    for parca in ("YAZILI TEKLİF", "en az üç yıl", "isteyen herkese ücretsiz", "bu pakette kullanılan sürümlerinin",
                  "derleme ve kurulum betikleriyle", "Constat'ın kendi kodu bu teklifin kapsamında değildir",
                  "WRITTEN OFFER", "at least three years", "anyone who asks, free of charge", "exact versions used in this package",
                  "scripts used to build and install", "Constat's own code is not covered by this offer",
                  "https://sources.debian.org", "https://gitlab.alpinelinux.org/alpine/aports"):
        assert parca in duz, parca
    teklif = kaynak.split("- Python kitaplıkları")[0]
    assert max(len(s) for s in teklif.splitlines()) <= 134, "teklif her yerde okunsun (134 harf)"


@pytest.mark.parametrize(("boz", "beklenen"), [
    (lambda v: v["arka_uc"]["kitapliklar"][0].update(metinler=[]), "lisans metni yok: fastapi"),
    (lambda v: v["kapi"]["npm"][0].update(metinler=[]), "lisans metni yok: react"),
    (lambda v: v["arka_uc"]["kitapliklar"][0].update(lisans="GPL-3.0-or-later"), "GPL lisanslı kitaplık kapalı üründe: fastapi"),
    (lambda v: v["kapi"]["npm"][0].update(lisans="AGPL-3.0"), "GPL lisanslı kitaplık kapalı üründe: react"),
    (lambda v: v["arka_uc"]["standart"].pop("GPL-3"), "GPL-3 / LGPL-3 metni yok"),
    (lambda v: v["kapi"].update(nginx=[]), "nginx"),
    (lambda v: v["arka_uc"]["tesseract"].update({"tesseract-ocr": "  "}), "lisans metni boş: tesseract-ocr"),
])
def test_eksik_ya_da_kapali_urune_uymayan_lisans_acik_hata(boz, beklenen: str):
    veri = _veri()
    boz(veri)
    with pytest.raises(toplama.LisansHatasi, match=beklenen):
        metinler.metin(veri, "0.1.0-deneme")


def test_lgpl_kitaplik_muhur_disindaysa_kabul_edilir_degilse_paket_yok(monkeypatch: pytest.MonkeyPatch):
    """K-76 b, K-85 (T-52'de sıkılaştı; eskiden LGPL kitaplık koşulsuz kabul ediliyordu): LGPL kitaplık kapalı ürüne girebilir ama
    kullanıcı onu değiştirebilmeli — mühürün dışında olmalı. Kırılırsa: mühürlü LGPL kitaplıkla paket LGPL'e aykırı dağıtılır."""
    veri = _veri()
    veri["arka_uc"]["kitapliklar"][0]["lisans"] = "LGPL-2.1-or-later"
    with pytest.raises(toplama.LisansHatasi, match=r"LGPL ama mühür dışı değil: fastapi==1\.0"):
        metinler.metin(veri, "0.1.0-deneme")
    monkeypatch.setattr(inceleme, "MUHUR_DISI", inceleme.MUHUR_DISI | {"fastapi"})
    assert "fastapi==1.0" in metinler.metin(veri, "0.1.0-deneme")


@pytest.mark.parametrize("iz", ["This program is free software under the GNU General Public License", "dual licensed: MIT or GPLv2",
                                "**iconv**: LGPL 2.1", "Mozilla Public License, v. 2.0", "SPDX: AGPL-3.0-only"])
def test_lisans_metninde_kopyleft_izi_olan_incelenmemis_kitaplik_paketi_durdurur(iz: str, monkeypatch: pytest.MonkeyPatch):
    """K-85: lisans ifadesi her şeyi söylemez (lxml "BSD-3-Clause" ama içinde LGPL'li libiconv) — metninde iz olan kitaplık adı ve
    sürümüyle incelenmeden paket yapılmaz; ekran kitaplığı da. Kırılırsa: içine kopyleft kod gömülü bir kitaplık fark edilmeden pakete
    girer (T-51'de lxml böyle girdi; elle bulundu)."""
    veri = _veri()
    veri["arka_uc"]["kitapliklar"][0]["metinler"] = [{"dosya": "LICENSE", "metin": f"MIT License. {iz}"}]
    with pytest.raises(toplama.LisansHatasi, match=r"incelenmemiş: fastapi==1\.0"):
        metinler.metin(veri, "0.1.0-deneme")
    monkeypatch.setitem(inceleme.INCELENDI, "fastapi==1.0", "deneme: incelendi, gömülü kopyleft kod yok")
    assert "fastapi==1.0" in metinler.metin(veri, "0.1.0-deneme")
    veri["kapi"]["npm"][0]["metinler"] = [{"dosya": "LICENSE", "metin": iz}]
    with pytest.raises(toplama.LisansHatasi, match=r"incelenmemiş: react==19\.3\.0"):
        metinler.metin(veri, "0.1.0-deneme")


def test_iz_kelime_sinirina_bakar():
    """"IMPLIED", "SIMPLE", "EXAMPLE" iz değil (eskiden elle taranırken her kitaplıkta "MPL" bulunuyordu); satır kırılımlı ad bulunur."""
    def iz(metin: str) -> list[str]:
        return inceleme.izler({"metinler": [{"dosya": "LICENSE", "metin": metin}]})
    assert iz("PROVIDED AS IS, WITHOUT WARRANTY, EXPRESS OR IMPLIED. A SIMPLE EXAMPLE. Copyright (c) Example Ltd.") == []
    assert iz("most Python releases are GPL-compatible") == ["GPL"]
    assert iz("GNU Lesser\n   General Public License version 3") == ["GNU LESSER GENERAL PUBLIC LICENSE"]


def _lxml_verisi(surum: str = "6.1.3") -> dict:
    veri = _veri()
    veri["arka_uc"]["kitapliklar"].append({"ad": "lxml", "surum": surum, "lisans": "BSD-3-Clause",
                                           "metinler": [{"dosya": "licenses/LICENSES.txt", "metin": LXML_METNI}]})
    veri["arka_uc"]["standart"]["LGPL-2.1"] = "LGPL IKI BIR METNI"
    return veri


def test_lxml_icindeki_gnu_libiconv_birinci_bolumde_ve_teklifte():
    """K-85 (LGPL-2.1 md. 6): kitaplığın içine gömülü LGPL bileşen ifadede görünmese de 1. bölümde sürümü, telif satırı, değiştirme
    hakkı (mühür dışı) ve kaynağıyla; LGPL-2.1'in tam metni 6. bölümde, bir kez; yazılı teklifin örneklerinde. Kırılırsa: paket
    libiconv'un LGPL-2.1'in istediği notu ve teklifi olmadan dağıtılır."""
    yazi = metinler.metin(_lxml_verisi(), "0.1.0-deneme")
    lgpl = " ".join(yazi.split("1. LGPL BİLEŞENLER")[1].split("2. ARKA UÇ İMAJI")[0].split())
    assert "1.1 psycopg (LGPL-3.0)" in lgpl.split("1.2 ")[0], "psycopg önce, kendi başlığıyla"
    iconv = lgpl.split("1.2 GNU libiconv 1.18 — lxml 6.1.3 içinde (LGPL-2.1-or-later)")[1]  # yalnız iconv'un bölümü (psycopg'ninki değil)
    for parca in ("Copyright (C) 1999-2024 Free Software Foundation, Inc.", "değişiklik kilidinin (mühür) dışındadır",
                  "tersine mühendislik Constat'ın telif notuyla kısıtlanmaz", "are not restricted by Constat's copyright notice",
                  "https://ftp.gnu.org/pub/gnu/libiconv/libiconv-1.18.tar.gz", "https://github.com/lxml/lxml", "Standart lisans metni: LGPL-2.1"):
        assert parca in iconv, parca
    duz = " ".join(yazi.split())
    assert "psycopg ve lxml'in içindeki GNU libiconv) bu pakette" in duz and "psycopg and the GNU libiconv embedded in lxml" in duz
    assert yazi.count("LGPL IKI BIR METNI") == 1 and "https://ftp.gnu.org/pub/gnu/libiconv/" in yazi.split("5. KAYNAK KODLARI")[1]


@pytest.mark.parametrize(("boz", "beklenen"), [
    (lambda v, m: v["arka_uc"]["standart"].pop("LGPL-2.1"), "GNU libiconv 1.18 .*LGPL-2.1 metni yok"),
    (lambda v, m: m.setattr(metinler, "GOMULU_METINLERI", {}), "1. bölüm metni yok"),
    (lambda v, m: v["arka_uc"]["kitapliklar"][-1].update(surum="6.1.4"), r"incelenmemiş: lxml==6\.1\.4.*bu sürümün LGPL bilgisi yok"),
])
def test_gomulu_lgpl_eksiginde_paket_yok(boz, beklenen: str, monkeypatch: pytest.MonkeyPatch):
    """Gömülü LGPL bileşenin lisans metni, 1. bölüm metni ya da (lxml'in sürümü değişince) incelemesi yoksa paket yapılmaz: yeni sürüm
    başka bir bileşen ya da sürüm gömmüş olabilir. Kırılırsa: not eksik ya da eski sürümün bilgisiyle dağıtılır."""
    veri = _lxml_verisi()
    boz(veri, monkeypatch)
    with pytest.raises(toplama.LisansHatasi, match=beklenen):
        metinler.metin(veri, "0.1.0-deneme")


def test_muhur_disi_liste_ile_muhurun_desenleri_ayni():
    """K-85: incelemede mühür dışı denen her kitaplığın klasörü mühürün dışında; mühürün dışarıda tuttuğu her desen incelenmiş bir LGPL
    kitaplığın; gömülü LGPL bileşeni olan her kitaplık mühür dışı listesinde. Kırılırsa: LGPL kitaplık mühürlü kalır (kullanıcı
    değiştirince paket açılmaz) ya da mühürde kimsenin incelemediği bir delik açılır."""
    desenler = muhur.HARIC["/usr/local/lib/python3.12"]
    klasorler = {ad: f"site-packages/{ad.replace('-', '_')}" for ad in inceleme.MUHUR_DISI}
    for ad, klasor in klasorler.items():
        assert any(fnmatch.fnmatchcase(klasor, d) for d in desenler), f"{ad} mühürde kalmış"
    for desen in desenler:
        assert any(fnmatch.fnmatchcase(k, desen) for k in klasorler.values()), f"{desen}: incelenmiş LGPL kitaplığı yok"
    assert {a.split("==")[0] for a in inceleme.GOMULU_LGPL} <= inceleme.MUHUR_DISI
    assert set(inceleme.GOMULU_LGPL) <= set(inceleme.INCELENDI)


def test_gercek_lxml_ifadesi_bsd_ama_metninde_lgpl_izi_var():
    """Geliştirme ortamındaki lxml (paketle aynı sürüm, requirements.txt): ifade BSD-3-Clause, lisans metninde iconv'un LGPL 2.1'i;
    inceleme ve gömülü bileşen bilgisi bu sürüm için var. Kırılırsa: lxml güncellenmiş ve incelenmemiş ya da iz artık bulunmuyor."""
    lxml = next(k for k in imaj_icinden.kitapliklar() if k["ad"] == "lxml")
    assert lxml["lisans"] == "BSD-3-Clause" and "LGPL 2.1" in inceleme.izler(lxml)
    assert inceleme.anahtar(lxml) in inceleme.INCELENDI and inceleme.anahtar(lxml) in inceleme.GOMULU_LGPL


def test_apk_listesi_satir_satir_okunur():
    cikti = ("alpine-baselayout-data-3.6.8-r1 x86_64 {alpine-baselayout} (GPL-2.0-only) [installed]\n"
             "ncurses-terminfo-base-6.5_p20241006-r3 x86_64 {ncurses} (X11) [installed]\n"
             "libidn2-2.3.7-r0 x86_64 {libidn2} (GPL-2.0-or-later OR (LGPL-3.0-or-later)) [installed]\n"
             ".postgresql-rundeps-20260514.190346 noarch {.postgresql-rundeps} () [installed]\n\n")
    assert toplama.apk_listesi(cikti) == [
        {"ad": "alpine-baselayout-data", "surum": "3.6.8-r1", "kaynak": "alpine-baselayout", "lisans": "GPL-2.0-only"},
        {"ad": "ncurses-terminfo-base", "surum": "6.5_p20241006-r3", "kaynak": "ncurses", "lisans": "X11"},
        {"ad": "libidn2", "surum": "2.3.7-r0", "kaynak": "libidn2", "lisans": "GPL-2.0-or-later OR (LGPL-3.0-or-later)"}]
    with pytest.raises(toplama.LisansHatasi, match="apk satırı okunamadı"):
        toplama.apk_listesi(cikti + "bozuk satır\n")
    with pytest.raises(toplama.LisansHatasi, match="boş"):
        toplama.apk_listesi("\n")


def _arayuz(kok: Path, paketler: dict[str, dict], kurulu: dict[str, str]) -> Path:
    (kok / "node_modules").mkdir(parents=True)
    kilit = {"lockfileVersion": 3, "packages": {"": {"name": "arayuz"}, **{f"node_modules/{ad}": b for ad, b in paketler.items()}}}
    (kok / "package-lock.json").write_text(json.dumps(kilit), encoding="utf-8")
    for ad, surum in kurulu.items():
        klasor = kok / "node_modules" / ad
        klasor.mkdir(parents=True)
        (klasor / "package.json").write_text(json.dumps({"name": ad, "version": surum}), encoding="utf-8")
        (klasor / "LICENSE").write_text(f"{ad} lisansı", encoding="utf-8")
    return kok


def test_ekran_kitapliklari_yalniz_urune_girenler_ve_kilitteki_surum(tmp_path: Path):
    paketler = {"react": {"version": "19.3.0", "license": "MIT"}, "@fontsource/x": {"version": "5.3.0", "license": "OFL-1.1"},
                "vite": {"version": "8.0.0", "dev": True}, "fsevents": {"version": "2.3.3", "devOptional": True}}
    arayuz = _arayuz(tmp_path / "a", paketler, {"react": "19.3.0", "@fontsource/x": "5.3.0"})
    assert [(k["ad"], k["surum"], k["metinler"][0]["metin"]) for k in toplama.npm_kitapliklari(arayuz)] == [
        ("@fontsource/x", "5.3.0", "@fontsource/x lisansı"), ("react", "19.3.0", "react lisansı")], "geliştirme paketleri listede yok"
    with pytest.raises(toplama.LisansHatasi, match="lisans dosyası yok: node_modules/react"):
        toplama.npm_kitapliklari(_arayuz(tmp_path / "b", paketler, {"@fontsource/x": "5.3.0"}))
    with pytest.raises(toplama.LisansHatasi, match="node_modules'ta 19.2.0, kilit dosyasında 19.3.0"):
        toplama.npm_kitapliklari(_arayuz(tmp_path / "c", paketler, {"react": "19.2.0", "@fontsource/x": "5.3.0"}))


def test_imajin_icindeki_okuyucu_kitapligin_lisans_metnini_bulur():
    """imaj_icinden.kitapliklar() burada (geliştirme ortamının kitaplıklarıyla) da çalışır: psycopg LGPL ve metni dağıtımın içinden."""
    psycopg = next(k for k in imaj_icinden.kitapliklar() if k["ad"] == "psycopg")
    assert "LGPL" in psycopg["lisans"] and any("GNU LESSER GENERAL PUBLIC LICENSE" in m["metin"] for m in psycopg["metinler"])
