"""
Teslim paketinin paket dosyası (T-42, K-73) — geliştirme paketinin compose.yaml'ından türetilir: hizmetler, birimler, bayraklar ve salt
okunur kutular AYNEN; yalnız yapım (build) blokları kaldırılır ve imajlar sürümlü adlarıyla verilir (müşteride kaynak kod yok; imajlar
paketteki tar dosyasından yüklenir). Ad "constat-paket": aynı bilgisayardaki geliştirme paketinin (constat-uygulama) birimlerine dokunmaz.
🔴 Elle yazılmış ikinci bir paket dosyası tutulmaz: yeni bir bayrak eklendiğinde ikisi sessizce ayrışırdı.
"""

from __future__ import annotations

import re

AD = "constat-paket"
ONSOZ = (
    "# Constat — korumalı paket (müşteri denemeleri; T-42). Kurulum ve güncelleme: kur.ps1 (README.md).\n"
    "# Elle: docker load -i constat-<sürüm>.tar · docker compose up -d · ilk giriş bilgisi: docker compose logs arka-uc (\"Constat hazır\").\n"
    "# Durdur: docker compose stop (veri kalır) · Yedekler bu klasördeki ./yedekler'de · Tarayıcı: http://localhost:5290\n"
    "# Bu dosya geliştirme paketinin compose.yaml'ından yapımda türetildi (teslim/paket_dosyasi.py): elle değiştirilmez.\n"
)


class PaketDosyasiHatasi(ValueError):
    """Geliştirme paketinin dosyası beklenen düzende değil: türetilen dosya güvenilmez, paket yapılmaz."""


def _girinti(satir: str) -> int:
    return len(satir) - len(satir.lstrip(" "))


def paket_dosyasi(gelistirme: str, surum: str, sozlesme: bool = False) -> str:
    """Geliştirme compose.yaml metninden teslim paketinin compose.yaml metni. sozlesme: kullanım sözleşmesi ekranı açık (SOZLESME)."""
    if not re.fullmatch(r"[0-9A-Za-z][0-9A-Za-z._-]{0,62}", surum):
        raise PaketDosyasiHatasi(f"sürüm imaj etiketi olamaz: {surum!r}")
    satirlar = gelistirme.splitlines()
    try:
        bas = next(i for i, satir in enumerate(satirlar) if satir.startswith("name:"))
    except StopIteration:
        raise PaketDosyasiHatasi("geliştirme paket dosyasında 'name:' yok") from None
    govde: list[str] = []
    yapim_girintisi: int | None = None
    for satir in satirlar[bas + 1:]:
        if yapim_girintisi is not None:
            if not satir.strip() or _girinti(satir) > yapim_girintisi:
                continue  # yapım bloğunun içi (açıklama satırları dahil)
            yapim_girintisi = None
        if re.fullmatch(r"\s+build:\s*", satir):
            yapim_girintisi = _girinti(satir)
            continue
        govde.append(satir)
    metin = "\n".join(govde)
    for imaj in ("constat-arka-uc", "constat-kapi"):
        if metin.count(f"image: {imaj}:yerel") != 1:
            raise PaketDosyasiHatasi(f"geliştirme paket dosyasında 'image: {imaj}:yerel' tek satır değil")
        metin = metin.replace(f"image: {imaj}:yerel", f"image: {imaj}:{surum}")
    if sozlesme:
        if metin.count('SOZLESME: "false"') != 1:
            raise PaketDosyasiHatasi("SOZLESME bayrağı bulunamadı")
        metin = metin.replace('SOZLESME: "false"', 'SOZLESME: "true"')
    if re.search(r"^\s+build:", metin, re.M) or ":yerel" in metin or "dockerfile:" in metin:
        raise PaketDosyasiHatasi("türetilen paket dosyasında yapım izi kaldı")
    return f"{ONSOZ}name: {AD}\n{metin}\n"


def imajlar(metin: str) -> list[str]:
    """Paket dosyasının kullandığı imajlar (tekrarsız, ilk görülüş sırasıyla): pakete hangi imajların gireceği buradan çıkar."""
    return list(dict.fromkeys(re.findall(r"^\s+image:\s*(\S+)\s*$", metin, re.M)))


def ortam_anahtarlari(metin: str, hizmet: str) -> set[str]:
    """Hizmetin environment bloğundaki anahtarlar (paket ile geliştirme dosyasının bayrakları aynı mı diye bakmak için)."""
    satirlar = metin.splitlines()
    bas = satirlar.index(f"  {hizmet}:")
    anahtarlar: set[str] = set()
    icinde = False
    for satir in satirlar[bas + 1:]:
        if satir.strip() and _girinti(satir) <= 2:
            break
        if re.fullmatch(r"\s{4}environment:\s*", satir):
            icinde = True
            continue
        if icinde:
            eslesme = re.match(r"^\s{6}([A-Z_][A-Z0-9_]*):", satir)
            if eslesme:
                anahtarlar.add(eslesme.group(1))
            elif satir.strip() and _girinti(satir) <= 4:
                icinde = False
    return anahtarlar
