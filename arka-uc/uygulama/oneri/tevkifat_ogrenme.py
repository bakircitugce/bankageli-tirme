"""
Öğrenilen tevkifat tablosu (T-26 b; K-36 a, d; K-46; K-61; bayrak TEVKIFAT_OGRENME, TEVKIFAT_TABLOSU ile) — mükellefin tevkifat tablosu
adların (tevkifat.py) üstüne iki kaynaktan: geçmiş defterin izleri (defter/tevkifat_ogrenme.py; rol + anahtar başına çoğunluk, eşitlikte
hiçbiri) ve müşavirin onayladığı kayıtlar (kayitlar: geçerli olağan kayıt, onay sırasıyla; aynı anahtarda SON karar kazanır — cari
eşlemesi gibi). Öncelik: onay → defter → ad. Onay için ayrı tablo yok: ters çevrilen kayıt geçerli olmadığından kendiliğinden düşer;
bayrak sonradan açılınca geçmiş onaylar da sayılır. Öğrenilen hesap hemen kullanılır (Mehmet, 22.11: "Evet, hemen"; K-61); öneri kaynağını
söyler (tevkifat_onaydan / tevkifat_defterden). Yalnız okur.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from uuid import UUID

import psycopg
from psycopg.rows import dict_row

from ..defter import depo as defter_depo
from . import doviz, tevkifat, tevkifat_izi
from .motor import IADE_TURLERI
from .plan_secici import Plan
from .tevkifat import Ogrenilen

_KAYITLAR = (
    "SELECT k.id, k.satirlar, k.fis_tarihi, b.yon, b.tarih, b.icerik, b.elle_kur FROM kayitlar k JOIN belgeler b ON b.id = k.belge_id "
    "WHERE k.buro_id = %s AND k.mukellef_id = %s AND k.tur = 'olagan' AND k.durum = 'gecerli' AND b.tur IN ('efatura', 'earsiv') "
    "AND b.yon IN ('gelen', 'giden') AND COALESCE((b.icerik->'toplamlar'->>'tevkifat')::numeric, 0) > 0 ORDER BY k.olusturuldu, k.id")
# Tevkifatsız alış kayıtlarında TEK 191 kodu olarak kullanılan hesaplar: olağan KDV'nin kanıtı (5/10'da sorumluyu ayırmak için; tevkifat_izi)
_KULLANIM = (
    "SELECT s->>'hesap_kodu' AS kod, count(DISTINCT k.id) AS sayi FROM kayitlar k JOIN belgeler b ON b.id = k.belge_id, "
    "jsonb_array_elements(k.satirlar) s WHERE k.buro_id = %s AND k.mukellef_id = %s AND k.tur = 'olagan' AND k.durum = 'gecerli' "
    "AND b.yon = 'gelen' AND COALESCE((b.icerik->'toplamlar'->>'tevkifat')::numeric, 0) = 0 AND left(s->>'hesap_kodu', 3) = '191' "
    "AND COALESCE((s->>'borc')::numeric, 0) > 0 AND (SELECT count(DISTINCT t->>'hesap_kodu') FROM jsonb_array_elements(k.satirlar) t "
    "WHERE left(t->>'hesap_kodu', 3) = '191' AND COALESCE((t->>'borc')::numeric, 0) > 0) = 1 GROUP BY 1")


@dataclass
class Bellek:
    tablo: dict[tuple[str, str], Ogrenilen] = field(default_factory=dict)  # (rol, anahtar) → hesap; onay defterin üstüne yazılmış
    kayit_izleri: dict[str, list[tevkifat_izi.Iz]] = field(default_factory=dict)  # kayıt kimliği → o kayıttan okunan izler

    def kodlar(self, rol: str) -> frozenset[str]:
        return frozenset(o.hesap_kodu for (r, _), o in self.tablo.items() if r == rol)


def defterden(satirlar: list[dict[str, object]]) -> dict[tuple[str, str], Ogrenilen]:
    """Defter izleri (rol, anahtar, hesap, fiş sayısı) → rol + anahtar başına en çok fişte görülen hesap; eşitlikte hiçbiri."""
    gruplar: dict[tuple[str, str], list[tuple[int, str, str]]] = {}
    for s in satirlar:
        gruplar.setdefault((str(s["rol"]), str(s["anahtar"])), []).append((int(str(s["fis"])), str(s["hesap_kodu"]), str(s["hesap_adi"] or "")))
    tablo: dict[tuple[str, str], Ogrenilen] = {}
    for anahtar, adaylar in gruplar.items():
        adaylar.sort(key=lambda a: a[0], reverse=True)
        if len(adaylar) == 1 or adaylar[0][0] > adaylar[1][0]:
            tablo[anahtar] = Ogrenilen(adaylar[0][1], adaylar[0][2], "defter")
    return tablo


def tl_fatura(icerik: dict, elle_kur: dict | None) -> dict | None:
    """Faturanın TL hâli (motorla aynı çeviri: faturanın kuru, yoksa müşavirin kuru); çevrilemiyorsa None."""
    icerik = doviz.elle_kurla(icerik, elle_kur)
    if (icerik.get("para_birimi") or "TRY") == "TRY":
        return icerik
    cevrim = doviz.tl_cevir(icerik)
    return cevrim.fatura if cevrim is not None else None  # type: ignore[return-value]


def yukle(bag: psycopg.Connection, buro_id: UUID, mukellef_id: UUID, plan: Plan | None) -> Bellek:
    """Mükellefin öğrenilen tevkifat tablosu (defter, üstüne onaylar) ve onaylı tevkifatlı kayıtlardan okunan izler."""
    bellek = Bellek(defterden(defter_depo.tevkifat_izleri(bag, buro_id, mukellef_id)))
    bilinen = set(tevkifat.tablo_cikar(plan).sorumlu_kodlari) | set(bellek.kodlar("sorumlu"))
    with bag.cursor(row_factory=dict_row) as imlec:
        kullanim = {str(s["kod"]): int(s["sayi"]) for s in imlec.execute(_KULLANIM, (str(buro_id), str(mukellef_id))).fetchall()}
        kayitlar = imlec.execute(_KAYITLAR, (str(buro_id), str(mukellef_id))).fetchall()
    for k in kayitlar:
        icerik, satirlar = k["icerik"], k["satirlar"]
        if not isinstance(icerik, dict) or not isinstance(satirlar, list) or icerik.get("tur") in IADE_TURLERI:
            continue
        f = tl_fatura(icerik, k["elle_kur"] if isinstance(k["elle_kur"], dict) else None)
        if f is None:
            continue
        fis, belge = k["fis_tarihi"], k["tarih"]
        gec = isinstance(fis, date) and isinstance(belge, date) and fis.year > belge.year  # T-17 b: geç gelen alışta matrah öğrenilmez
        izler = tevkifat_izi.kayit_izleri(f, str(k["yon"]), tevkifat_izi.kayit_satirlari(satirlar), gec, bilinen, kullanim)
        bellek.kayit_izleri[str(k["id"])] = izler
        for iz in izler:
            bellek.tablo[(iz.rol, iz.anahtar)] = Ogrenilen(iz.hesap_kodu, iz.hesap_adi, "onay")
            if iz.rol == "sorumlu":
                bilinen.add(iz.hesap_kodu)
    return bellek
