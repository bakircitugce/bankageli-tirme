"""
KDV dışı vergilerde öğrenme (T-27 b; K-38 c, K-62; bayrak VERGI_OGRENME) — müşavir bir vergi türünü (e-fatura vergi kodu: 4071, 8006 …)
bir hesaba taşırsa program o tür için bunu öğrenir: mükellef başına "vergi türü → hesap". TÜR BAŞINA (Mehmet, 22.11: "Tür başına"):
öğrenilen bir türün hesabı öteki türlere önerilmez — ÖTV gibi farklı işlenen bir vergi yanlış hesaba itilmesin. Kaynak onaylanan kayıtlar
(kayitlar: geçerli olağan kayıt, onay sırasıyla, son karar kazanır; ters çevrilen kendiliğinden düşer; ayrı tablo yok — T-26 b'deki yol).
Gerçek örnekte (22.11) büro elektrik tüketim vergisini ve yıllık kullanım ücretini ana gider satırına katmıyor, adında "vergi" yazmayan
ayrı bir 770 alt hesabına yazıyor: adlardan bulunamaz, ancak öğrenilir.

Kayıttan okuma (vergi_izi): (1) bir türün tutarı kadar borç yazılmış TEK hesap (KDV, cari, kasa-banka, 360 / 391 / 392 dışında) → o tür o
hesaba; (2) kalan türlerin toplamı tek hesaptaysa hepsi o hesaba; (3) matrah + kalan vergiler tek hesaptaysa vergi ana satıra katılmıştır
→ "ana" (ayrı satır yok; daha önce öğrenilmiş ayrı hesabı geri alır). Tutmayan, belirsiz kayıttan bir şey öğrenilmez (uydurulmaz).
🔴 Özel iletişim vergisi (4080 / 4081) için "ana" öğrenilmez: kanun gider yazılmasını yasaklar (K-38) — müşavir gidere katsa da program
ayrı satırı önermeyi sürdürür. Geç gelen faturadan (fiş yılı > belge yılı) öğrenilmez: orada 689 zamanlamadan gelir (T-17 b).
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal
from uuid import UUID

import psycopg
from psycopg.rows import dict_row

from .tevkifat import Ogrenilen
from .tevkifat_izi import KURUS, Iz, Satir, kayit_satirlari, kod_toplamlari
from .tevkifat_ogrenme import tl_fatura
from .motor import IADE_TURLERI
from .vergiler import OIV_KODLARI, vergi_turleri

ANA = ""  # öğrenilen hedef "ana satıra katılır": hesap kodu boş
_DISARIDA = {"100", "101", "102", "103", "108", "120", "136", "191", "320", "360", "391", "392"}
_KAYITLAR = (
    "SELECT k.id, k.satirlar, k.fis_tarihi, b.tarih, b.icerik, b.elle_kur FROM kayitlar k JOIN belgeler b ON b.id = k.belge_id "
    "WHERE k.buro_id = %s AND k.mukellef_id = %s AND k.tur = 'olagan' AND k.durum = 'gecerli' AND b.tur IN ('efatura', 'earsiv') "
    "AND b.yon = 'gelen' AND COALESCE((b.icerik->'toplamlar'->>'vergi')::numeric, 0) > COALESCE((b.icerik->'toplamlar'->>'kdv')::numeric, 0) "
    "ORDER BY k.olusturuldu, k.id")


def _tek(adaylar: dict[str, tuple[str, Decimal]], tutar: Decimal, haric: set[str]) -> str | None:
    tutan = [k for k, (_, t) in adaylar.items() if k not in haric and abs(t - tutar) <= KURUS]
    return tutan[0] if len(tutan) == 1 else None


def vergi_izi(f: dict, satirlar: Sequence[Satir]) -> list[Iz]:
    """Onaylanan alış kaydından KDV dışı vergi izleri (f: faturanın TL hâli): Iz("vergi", tür kodu, hesap ya da ANA, ad)."""
    turler = {kod: tutar for kod, (_, tutar) in vergi_turleri(f).items()}
    if not turler:
        return []
    adaylar = kod_toplamlari(satirlar, {s.kok for s in satirlar if s.kok not in _DISARIDA}, "B")
    izler: list[Iz] = []
    kalan = dict(turler)
    for kod, tutar in sorted(turler.items()):  # (1) türün tutarı tek hesapta
        if (hesap := _tek(adaylar, tutar, set())) is not None:
            izler.append(Iz("vergi", kod, hesap, adaylar[hesap][0]))
            kalan.pop(kod)
    kullanilan = {i.hesap_kodu for i in izler}
    if len(kalan) > 1 and (hesap := _tek(adaylar, sum(kalan.values(), Decimal("0")), kullanilan)) is not None:  # (2) toplamları tek hesapta
        izler += [Iz("vergi", kod, hesap, adaylar[hesap][0]) for kod in sorted(kalan)]
        kalan = {}
    matrah = Decimal(str(f["toplamlar"]["vergiler_haric"]))
    if kalan and _tek(adaylar, matrah + sum(kalan.values(), Decimal("0")), kullanilan) is not None:  # (3) ana satıra katılmış
        izler += [Iz("vergi", kod, ANA, "") for kod in sorted(kalan) if kod not in OIV_KODLARI]  # 🔴 ÖİV gider yazılmaz: "ana" öğrenilmez
    return izler


@dataclass
class Bellek:
    tablo: dict[str, Ogrenilen] = field(default_factory=dict)  # vergi türü kodu → hesap (hesap kodu ANA: ana satıra)
    kayit_izleri: dict[str, list[Iz]] = field(default_factory=dict)  # kayıt kimliği → o kayıttan okunan izler


def yukle(bag: psycopg.Connection, buro_id: UUID, mukellef_id: UUID) -> Bellek:
    """Mükellefin öğrenilen "vergi türü → hesap" tablosu (onaylı kayıtlardan, son karar kazanır) ve kayıt başına izler."""
    bellek = Bellek()
    with bag.cursor(row_factory=dict_row) as imlec:
        kayitlar = imlec.execute(_KAYITLAR, (str(buro_id), str(mukellef_id))).fetchall()
    for k in kayitlar:
        icerik, satirlar, fis, belge = k["icerik"], k["satirlar"], k["fis_tarihi"], k["tarih"]
        if not isinstance(icerik, dict) or not isinstance(satirlar, list) or icerik.get("tur") in IADE_TURLERI:
            continue
        if isinstance(fis, date) and isinstance(belge, date) and fis.year > belge.year:
            continue  # T-17 b: geç gelen faturada 689 zamanlamadan gelir
        f = tl_fatura(icerik, k["elle_kur"] if isinstance(k["elle_kur"], dict) else None)
        if f is None:
            continue
        izler = vergi_izi(f, kayit_satirlari(satirlar))
        bellek.kayit_izleri[str(k["id"])] = izler
        for iz in izler:
            bellek.tablo[iz.anahtar] = Ogrenilen(iz.hesap_kodu, iz.hesap_adi, "onay")
    return bellek
