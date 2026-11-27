"""
Üçüncü taraf lisans dosyası (UCUNCU-TARAF-LISANSLARI.txt; T-42) — lisans_toplama.py'nin topladığı veriden. Bölümler: LGPL bileşenler
(psycopg ve kitaplıkların içine gömülü LGPL bileşenler — lxml'in GNU libiconv'u, K-85: sürüm, telif, değiştirme hakkı, kaynak kodun yeri),
arka uç / ekran / veritabanı imajlarındaki bileşenler, kaynak kodları için yazılı teklif (K-76 e) ve kaynak kodlarının yeri, lisans
metinleri (aynı metin bir kez yazılır, sonrakiler ona gönderir).
🔴 Constat'ın telif notunun (LICENSE) kısıtlamaları bu bileşenlere uygulanmaz — dosyanın başında iki dilde yazar (LGPL-3.0 md. 4, LGPL-2.1
md. 6: kitaplığı değiştirmeyi ve bunun için tersine mühendisliği kısıtlamayan koşullar).
🔴 Fail-closed: lisans metni olmayan kitaplık, GPL'li (LGPL olmayan) bir Python ya da ekran kitaplığı (kapalı üründe insan kararı ister),
lisans incelemesi tutmuyor (lisans_incelemesi.py: metninde kopyleft izi olan incelenmemiş kitaplık, mühür dışı olmayan LGPL), LGPL
kitaplık varken GPL-3 / LGPL-3 metni yok, gömülü LGPL bileşenin lisans metni ya da 1. bölüm metni yok → LisansHatasi, paket yapılmaz.
"""

from __future__ import annotations

import hashlib
import re
import textwrap

from lisans_incelemesi import denetle as inceleme_denetimi
from lisans_incelemesi import gomulu_lgpl
from lisans_toplama import LisansHatasi

CIZGI = "=" * 78
INCE = "-" * 78
UST = """CONSTAT — ÜÇÜNCÜ TARAF BİLEŞENLER VE LİSANSLARI
THIRD-PARTY COMPONENTS AND THEIR LICENSES
Constat {surum}

Bu dosya Constat paketindeki açık kaynak bileşenleri ve lisanslarını listeler; liste paketin kendisinden çıkarılmıştır. Constat'ın kendi
telif notu LICENSE dosyasındadır. O notun kısıtlamaları (kopyalama, değiştirme ve tersine mühendislik yasakları dahil) burada sayılan
bileşenlere UYGULANMAZ: her bileşen yalnız kendi lisansına tabidir ve o lisansın tanıdığı bütün haklar saklıdır. Kaynak kodları isteyene
verilir: 5. bölümdeki yazılı teklif.

This file lists the open-source components contained in the Constat package and their licenses; it is generated from the package
itself. Constat's own copyright notice is in LICENSE. The restrictions of that notice (including those on copying, modification and
reverse engineering) do NOT apply to the components listed here: each component is governed solely by its own license, and every right
granted by that license is preserved. Source code is available on request: see the written offer in section 5.

İÇİNDEKİLER / CONTENTS
  1. LGPL bileşenler                        4. Veritabanı imajı (PostgreSQL)
  2. Arka uç imajı (constat-arka-uc)        5. Kaynak kodları ve yazılı teklif / Source code and written offer
  3. Ekran imajı (constat-kapi)             6. Lisans metinleri / License texts
"""
LGPL = """psycopg kitaplıkları GNU Lesser General Public License 3.0 (LGPL-3.0-only) ile lisanslıdır; LGPL-3.0'ın ve dayandığı GNU GPL 3.0'ın
tam metni 6. bölümde.
- Constat bu kitaplıkları değiştirmeden, Python'un içe aktarma düzeniyle (paylaşılan kitaplık olarak) kullanır. Arka uç imajında:
  /usr/local/lib/python3.12/site-packages/ altındaki psycopg, psycopg_binary, psycopg_pool klasörleri.
- Bu kitaplıkları kendi değiştirdiğiniz ya da başka bir sürümle değiştirebilirsiniz: klasörleri Constat'ın değişiklik kilidinin (mühür)
  dışındadır. Örneğin arka uç imajından türetilen bir imajda kitaplığı yeniden kurup compose.yaml'da arka uç imajının adını değiştirmek
  yeterlidir. Bu değişiklikler ve onların hatalarını ayıklamak için gereken tersine mühendislik Constat'ın telif notuyla kısıtlanmaz.
- psycopg-binary derlenmiş kitaplıklar da taşır (psycopg_binary.libs; aşağıda); bunlar kendi projelerinin lisanslarına tabidir
  (libpq: PostgreSQL Lisansı, metni 6. bölümde; libssl ve libcrypto: OpenSSL, Apache-2.0):
  {kitapliklar}
- Kaynak kodları: https://github.com/psycopg/psycopg ve PyPI'daki sürüm sayfaları (5. bölüm); psycopg-binary aynı depodan derlenir.

The psycopg libraries are licensed under the GNU LGPL v3.0 (full texts of the LGPL-3.0 and the GNU GPL-3.0 in section 6). Constat uses
them unmodified, as shared libraries through Python's import system. You may replace them with a modified or different version: their
directories are excluded from Constat's tamper seal (e.g. reinstall the library in an image derived from the backend image and point
compose.yaml to that image). Such modifications, and reverse engineering for debugging such modifications, are not restricted by
Constat's copyright notice. Source code: https://github.com/psycopg/psycopg and the PyPI release pages listed in section 5.
"""
# K-85: lxml'in resmî ikili paketindeki GNU libiconv (statik bağlı; LGPL-2.1 md. 6 — değiştirme hakkı, kitaplığın kaynağı, telif notu).
LIBICONV = """{bilesen}, lxml {surum}'ün resmî ikili paketinin içinde statik bağlıdır (etree ve objectify modülleri). lxml'in kendisi
BSD-3-Clause; paketi ayrıca libxml2, libxslt, libexslt (MIT) ve zlib'i gömülü taşır — notları 6. bölümde, lxml'in lisans dosyalarında.
{bilesen} GNU Lesser General Public License 2.1 ya da sonraki sürümleriyle lisanslıdır; LGPL-2.1'in tam metni 6. bölümde ("Standart
lisans metni: {standart}").
- Arka uç imajında: /usr/local/lib/python3.12/site-packages/lxml.
- lxml'i kendi değiştirdiğiniz (ör. değiştirilmiş bir libiconv ile kaynaktan derlenmiş) ya da başka bir sürümle değiştirebilirsiniz:
  klasörleri Constat'ın değişiklik kilidinin (mühür) dışındadır; yol psycopg'deki gibi. Bu değişiklikler ve onların hatalarını ayıklamak
  için gereken tersine mühendislik Constat'ın telif notuyla kısıtlanmaz.
- Kaynak kodları: {kaynak} (GNU libiconv) · https://github.com/lxml/lxml ve PyPI'daki lxml {surum} kaynak dağıtımı (ikili paketi
  derleyen betiklerle); 5. bölümdeki yazılı teklif de geçerlidir.

{bilesen} is statically linked into the official binary package of lxml {surum} (etree and objectify modules). lxml itself is
BSD-3-Clause; its package also embeds libxml2, libxslt, libexslt (MIT) and zlib — their notices are in section 6, in lxml's license files.
{bilesen} is licensed under the GNU LGPL v2.1 or any later version; the full text of the LGPL-2.1 is in section 6. You may replace lxml
with a modified version (e.g. rebuilt from source against a modified libiconv) or a different version: its directories are excluded from
Constat's tamper seal, as with psycopg. Such modifications, and reverse engineering for debugging such modifications, are not restricted
by Constat's copyright notice. Source code: {kaynak} (GNU libiconv) · https://github.com/lxml/lxml and the lxml {surum} source
distribution on PyPI (with the scripts that build the binary package); the written offer in section 5 also applies.
"""
GOMULU_METINLERI = {"lxml": LIBICONV}  # içine LGPL bileşen gömülü kitaplık → 1. bölüm metni (lisans_incelemesi.GOMULU_LGPL)
NUITKA = """Constat'ın arka ucu Nuitka {surum} ile makine koduna derlenmiştir; derlenmiş modül Nuitka'nın çalışma zamanı kitaplığını içerir.
Nuitka'nın kendisi GNU AGPL 3.0 ile lisanslıdır; derlenmiş çıktı "Nuitka Runtime Library Exception 1.0" ile serbesttir (NOTICE ve
istisnanın metni 6. bölümde; AGPL-3.0: https://www.gnu.org/licenses/agpl-3.0.txt).
"""
# 🔴 K-76 e (Mehmet 23.11 "Evet, ekle"): GPL-2.0'lı bileşenler (ör. BusyBox, apk-tools) yalnız adresle dağıtılamaz — GPLv2 md. 3(b)
# yazılı teklif ister; GPL-3.0'lılarda adresler md. 6(d)'yi karşılar. Teklif isteyen HERKESE (yalnız paketi alana değil) ve en az üç yıl.
TEKLIF_TR = ("YAZILI TEKLİF — Bu sürümün dağıtıldığı tarihten başlayarak en az üç yıl boyunca, bu dosyada sayılan ve lisansı kaynak "
             "kodunun verilmesini şart koşan bütün bileşenlerin (ör. GNU GPL ve LGPL lisanslı bash, coreutils, BusyBox, psycopg ve lxml'in "
             "içindeki GNU libiconv) bu pakette "
             "kullanılan sürümlerinin tam ve makinece okunur kaynak kodunu, derleme ve kurulum betikleriyle birlikte, isteyen herkese "
             "ücretsiz veririz. İstek, paketi size veren kişi (Tuğçe) aracılığıyla Geliştirici'ye yapılır; istekte paketin sürümü "
             "(surum.txt) yazılır. Constat'ın kendi kodu bu teklifin kapsamında değildir. Aşağıdaki adresler kaynak kodlarının herkese "
             "açık yerleridir.")
TEKLIF_EN = ("WRITTEN OFFER — For at least three years from the date this version is distributed, we will give anyone who asks, free of "
             "charge, a complete machine-readable copy of the source code, including the scripts used to build and install it, of the "
             "exact versions used in this package of every component listed in this file whose license requires the source code to be "
             "provided (e.g. bash, coreutils, BusyBox, psycopg and the GNU libiconv embedded in lxml, licensed under the GNU GPL and "
             "LGPL). Send requests to the Developer "
             "through the person who provided you with this package (Tuğçe), stating the package version (surum.txt). Constat's own code "
             "is not covered by this offer. The addresses below are the public locations of the source code.")
KAYNAK = """- Python kitaplıkları: https://pypi.org/project/<ad>/<sürüm>/ (kaynak dağıtımı "Source Distribution" olarak)
- Ekran kitaplıkları: https://www.npmjs.com/package/<ad>/v/<sürüm>
- Debian paketleri: https://sources.debian.org/src/<kaynak paket>/<kaynak sürüm>/ (2.5'teki "kaynak" alanı) · https://snapshot.debian.org
- Alpine paketleri: https://gitlab.alpinelinux.org/alpine/aports (3.3 ve 4.2'deki "kaynak" adıyla) · https://dl-cdn.alpinelinux.org/alpine/
- Python: https://www.python.org/downloads/source/ · Nuitka: https://github.com/Nuitka/Nuitka · Tesseract: https://github.com/tesseract-ocr
- nginx: https://nginx.org/en/download.html · PostgreSQL: https://www.postgresql.org/ftp/source/
- GNU libiconv (lxml'in içinde; sürümü 1. bölümde): https://ftp.gnu.org/pub/gnu/libiconv/
"""


class _Metinler:
    """6. bölüm: aynı metin bir kez yazılır, sonrakiler ilkine gönderir."""

    def __init__(self) -> None:
        self.parcalar: list[str] = []
        self._gorulen: dict[str, str] = {}

    def ekle(self, baslik: str, metin: str) -> None:
        if not metin.strip():
            raise LisansHatasi(f"lisans metni boş: {baslik}")
        ozet = hashlib.sha256(metin.strip().encode("utf-8")).hexdigest()
        if ozet in self._gorulen:
            self.parcalar.append(f"==== {baslik}: metni \"{self._gorulen[ozet]}\" ile aynı ====\n")
            return
        self._gorulen[ozet] = baslik
        self.parcalar.append(f"==== {baslik} ====\n{metin.rstrip()}\n")


def _gpl_mi(lisans: str) -> bool:
    """LGPL olmayan GPL / AGPL (kapalı üründe kütüphane olarak insan kararı ister)."""
    return bool(re.search(r"(?<![L])(A?GPL)", lisans.upper().replace("LGPL", "")))


def _kitaplik_satirlari(kitapliklar: list[dict], ayrac: str) -> list[str]:
    return [f"    {k['ad'] + ayrac + k['surum']:<40} {k['lisans']}" for k in kitapliklar]


def _sar(metin: str, girinti: str = "") -> str:
    """Uzun satırı 134 harfte böler (dosya her yerde okunsun)."""
    return textwrap.fill(metin, width=134, subsequent_indent=girinti, break_long_words=False, break_on_hyphens=False)


def metin(veri: dict, surum: str) -> str:
    """UCUNCU-TARAF-LISANSLARI.txt'nin metni. Eksik ya da kapalı ürüne uymayan lisans → LisansHatasi."""
    arka, kapi, vt, nuitka = veri["arka_uc"], veri["kapi"], veri["veritabani"], veri["nuitka"]
    for k in arka["kitapliklar"] + kapi["npm"]:
        if not k["metinler"]:
            raise LisansHatasi(f"lisans metni yok: {k['ad']} {k['surum']}")
        if _gpl_mi(k["lisans"]):
            raise LisansHatasi(f"GPL lisanslı kitaplık kapalı üründe: {k['ad']} {k['surum']} ({k['lisans']}) — insan kararı gerekir")
    inceleme_denetimi(arka["kitapliklar"], kapi["npm"])  # T-52 (K-85): metninde kopyleft izi olan her kitaplık incelenmiş olmalı
    lgpl = [k for k in arka["kitapliklar"] if "LGPL" in k["lisans"].upper()]
    if lgpl and not {"GPL-3", "LGPL-3"} <= set(arka["standart"]):
        raise LisansHatasi("LGPL kitaplık var ama GPL-3 / LGPL-3 metni yok")
    gomulu = gomulu_lgpl(arka["kitapliklar"])
    for k, b in gomulu:
        if b["standart"] not in arka["standart"]:
            raise LisansHatasi(f"{k['ad']} {k['surum']} içinde {b['bilesen']} ({b['lisans']}) var ama {b['standart']} metni yok")
        if k["ad"] not in GOMULU_METINLERI:
            raise LisansHatasi(f"{k['ad']} {k['surum']} içindeki {b['bilesen']} için 1. bölüm metni yok (GOMULU_METINLERI)")
    if not (nuitka["istisna"].strip() and vt["telif"].strip() and kapi["nginx"] and arka["python"]["metin"].strip()):
        raise LisansHatasi("Nuitka istisnası, PostgreSQL, nginx ya da Python lisans metni eksik")

    p = [UST.format(surum=surum), CIZGI, "1. LGPL BİLEŞENLER / LGPL COMPONENTS", INCE, "1.1 psycopg (LGPL-3.0)"]
    p += [f"    {k['ad']} {k['surum']}" for k in lgpl]
    p += [f"    {satir}" for satir in arka.get("psycopg_telif", [])]
    p += ["", LGPL.format(kitapliklar=_sar(", ".join(arka.get("psycopg_kitapliklari", [])) or "—", "  "))]
    for sira, (k, b) in enumerate(gomulu, start=2):
        p += [f"1.{sira} {b['bilesen']} — {k['ad']} {k['surum']} içinde ({b['lisans']})", f"    {b['telif']}", "",
              GOMULU_METINLERI[k["ad"]].format(bilesen=b["bilesen"], surum=k["surum"], standart=b["standart"], kaynak=b["kaynak"])]
    p += [CIZGI]
    p += [f"2. ARKA UÇ İMAJI (constat-arka-uc:{surum})", INCE,
          f"2.1 Python {arka['python']['surum']} — Python Software Foundation License (metin 6. bölümde)", "",
          f"2.2 Python kitaplıkları ({len(arka['kitapliklar'])}; lisans metinleri 6. bölümde)", *_kitaplik_satirlari(arka["kitapliklar"], "=="), "",
          f"2.3 Nuitka {nuitka['surum']} çalışma zamanı kitaplığı", NUITKA.format(surum=nuitka["surum"]),
          "2.4 Görüntüden okuma motoru: Tesseract OCR ve dil modelleri (Debian paketleri; telif dosyaları 6. bölümde)",
          *[f"    {ad}" for ad in arka["tesseract"]], "",
          f"2.5 Debian sistem paketleri ({len(arka['debian'])}) — her paketin telif ve lisans dosyası imajın içinde:",
          "    /usr/share/doc/<paket>/copyright (standart lisans metinleri: /usr/share/common-licenses; ayrıca 6. bölümde)",
          *[f"    {d['ad']} {d['surum']}" + (f"  (kaynak: {d['kaynak']} {d['kaynak_surum']})" if d.get("kaynak") not in (None, "", d["ad"]) else "")
            for d in arka["debian"]], CIZGI]
    p += [f"3. EKRAN İMAJI ({kapi['imaj']})", INCE,
          _sar(f"3.1 nginx — 2 maddeli BSD lisansı (telif dosyaları 6. bölümde): {', '.join(n['ad'] for n in kapi['nginx'])}", "    "), "",
          f"3.2 Ekran kitaplıkları ({len(kapi['npm'])}; ekranın derlenmiş kodunda; lisans metinleri 6. bölümde)",
          *_kitaplik_satirlari(kapi["npm"], "@"), "",
          f"3.3 Alpine sistem paketleri ({len(kapi['alpine'])}) — ad sürüm (kaynak) lisans",
          *[f"    {a['ad']} {a['surum']} ({a['kaynak']}) {a['lisans']}" for a in kapi["alpine"]], CIZGI]
    p += [f"4. VERİTABANI İMAJI ({vt['imaj']}; PostgreSQL'in resmî imajı, değiştirilmeden)", INCE,
          f"4.1 {vt['surum']} — PostgreSQL Lisansı (metin 6. bölümde)", "",
          f"4.2 Alpine sistem paketleri ({len(vt['alpine'])}) — ad sürüm (kaynak) lisans",
          *[f"    {a['ad']} {a['surum']} ({a['kaynak']}) {a['lisans']}" for a in vt["alpine"]], CIZGI]
    p += ["5. KAYNAK KODLARI VE YAZILI TEKLİF / SOURCE CODE AND WRITTEN OFFER", INCE, _sar(TEKLIF_TR), "", _sar(TEKLIF_EN), "", KAYNAK,
          CIZGI, "6. LİSANS METİNLERİ / LICENSE TEXTS", INCE]

    metinler = _Metinler()
    metinler.ekle(f"Python {arka['python']['surum']} — LICENSE", arka["python"]["metin"])
    for k in arka["kitapliklar"]:
        for m in k["metinler"]:
            metinler.ekle(f"{k['ad']} {k['surum']} — {m['dosya']}", m["metin"])
    metinler.ekle(f"Nuitka {nuitka['surum']} — NOTICE", nuitka["notice"])
    metinler.ekle(f"Nuitka {nuitka['surum']} — Nuitka Runtime Library Exception", nuitka["istisna"])
    for ad, icerik in arka["tesseract"].items():
        metinler.ekle(f"{ad} — /usr/share/doc/{ad}/copyright", icerik)
    for n in kapi["nginx"]:
        metinler.ekle(f"{n['ad']} — COPYRIGHT", n["metin"])
    for k in kapi["npm"]:
        for m in k["metinler"]:
            metinler.ekle(f"{k['ad']} {k['surum']} — {m['dosya']}", m["metin"])
    metinler.ekle("PostgreSQL — COPYRIGHT (libpq dahil)", vt["telif"])
    for ad, icerik in arka["standart"].items():
        metinler.ekle(f"Standart lisans metni: {ad} (Debian /usr/share/common-licenses)", icerik)
    return "\n".join(p) + "\n" + "\n".join(metinler.parcalar)
