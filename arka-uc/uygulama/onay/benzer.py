"""
Benzer faturalar (T-56; K-86 g; bayrak PANO, ONAY_KUYRUGU da açık olmalı — yoksa 404): onay ekranının "Benzer faturalar" düğmesi.
  GET /api/onay/{oneri_id}/benzer → {"karsi_taraf": unvan, "faturalar": [{belge_id, numara, tarih, odenecek, para_birimi, durum, hesap?}]}
Aynı mükellefin aynı karşı taraftan (VKN / TCKN) aynı yöndeki öteki e-fatura / e-arşiv belgeleri, yeniden eskiye, en çok SINIR. Durum:
"kayitli" (geçerli olağan kayıt var; hesap = kaydın ana satırı, öğrenmeyle aynı tanım: karar.ana_hesap — cari, KDV, tevkifat, iskonto
dışındaki en büyük satır), "bekliyor" (önerisi onay bekliyor), "yok" (ne geçerli kayıt ne bekleyen öneri: uygulanamaz, ters çevrilmiş
ya da önerisi üretilmemiş). Karşı tarafı olmayan belgede (Z raporu, banka fişi) liste boş. Yalnız okur; yalıtımlı bağlantı + her
sorguda açık buro_id (K-13).
"""

from __future__ import annotations

from decimal import Decimal
from uuid import UUID

import psycopg
from fastapi import APIRouter, Request
from psycopg.rows import dict_row

from ..hatalar import UygulamaHatasi
from ..yalitim import YALITIMLI_BAGLANTI
from . import karar

SINIR = 5
yonlendirici = APIRouter()


@yonlendirici.get("/api/onay/{oneri_id}/benzer")
def benzer(oneri_id: UUID, istek: Request, bag: psycopg.Connection = YALITIMLI_BAGLANTI) -> dict[str, object]:
    ayar = istek.app.state.ayarlar
    if not (ayar.pano and ayar.onay_kuyrugu):
        raise UygulamaHatasi(404, "bulunamadi", "")
    buro_id: UUID = istek.state.buro_id
    with bag.cursor(row_factory=dict_row) as imlec:
        belge = imlec.execute(
            "SELECT b.id, b.mukellef_id, b.karsi_taraf_kimlik, b.karsi_taraf_unvan, b.yon, b.tur FROM kayit_onerileri o "
            "JOIN belgeler b ON b.id = o.belge_id WHERE o.buro_id = %s AND o.id = %s", (str(buro_id), str(oneri_id))).fetchone()
        if belge is None:
            raise UygulamaHatasi(404, "bulunamadi", "Öneri bulunamadı")
        if belge["tur"] not in ("efatura", "earsiv") or not belge["karsi_taraf_kimlik"]:
            return {"karsi_taraf": belge["karsi_taraf_unvan"], "faturalar": []}
        satirlar = imlec.execute(
            "SELECT b.id AS belge_id, b.numara, b.tarih, b.odenecek, b.para_birimi, k.satirlar AS kayit_satirlari, o.durum AS oneri_durumu "
            "FROM belgeler b LEFT JOIN kayitlar k ON k.belge_id = b.id AND k.tur = 'olagan' AND k.durum = 'gecerli' "
            "LEFT JOIN kayit_onerileri o ON o.belge_id = b.id "
            "WHERE b.buro_id = %s AND b.mukellef_id = %s AND b.karsi_taraf_kimlik = %s AND b.yon = %s AND b.tur IN ('efatura', 'earsiv') "
            "AND b.id <> %s ORDER BY b.tarih DESC, b.numara DESC LIMIT %s",
            (str(buro_id), str(belge["mukellef_id"]), belge["karsi_taraf_kimlik"], belge["yon"], str(belge["id"]), SINIR)).fetchall()
    return {"karsi_taraf": belge["karsi_taraf_unvan"], "faturalar": [_govde(s) for s in satirlar]}


def _govde(s: dict[str, object]) -> dict[str, object]:
    govde: dict[str, object] = {"belge_id": str(s["belge_id"]), "numara": s["numara"], "tarih": s["tarih"].isoformat(),  # type: ignore[attr-defined]
                                "odenecek": str(s["odenecek"]), "para_birimi": s["para_birimi"]}
    if s["kayit_satirlari"]:
        ana = karar.ana_hesap([karar.Satir(str(x["hesap_kodu"]), str(x.get("hesap_adi") or ""), Decimal(str(x.get("borc") or "0")),
                                           Decimal(str(x.get("alacak") or "0"))) for x in s["kayit_satirlari"]])  # type: ignore[union-attr]
        govde["durum"] = "kayitli"
        govde["hesap"] = {"kod": ana.hesap_kodu, "ad": ana.hesap_adi} if ana else None
    else:
        govde["durum"] = "bekliyor" if s["oneri_durumu"] == "bekliyor" else "yok"
    return govde
