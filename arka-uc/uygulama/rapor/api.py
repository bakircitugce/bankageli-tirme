"""
Defter görünümleri uçları (T-19, K-23) — GET /api/mukellefler/{id}/raporlar/yevmiye · …/mizan · …/muavin?hesap=…; hepsi ?bas=YYYY-AA-GG
&bit=YYYY-AA-GG (verilmezse bütün kayıtlar). Bayrak DEFTER_RAPORLARI kapalıyken yok (404). Yalnız okur (denetim kaydı yazmalar içindir).

🔴 İki yoldan toplam (kural 5): görünümün kendi toplamı, veritabanının aynı dönemi ayrıca toplamasıyla (kaynak.sql_toplamlari) kuruşu
kuruşuna tutmazsa 500 rapor_dogrulanamadi — yanlış rakam ekrana çıkmaz, ayrıntı günlüğe. Mizanın genel toplamı yevmiyeninkiyle, muavinin
dönem toplamı mizanın aynı hesap satırıyla da karşılaştırılır.
"""

from __future__ import annotations

import logging
import re
from datetime import date, timedelta
from decimal import Decimal
from uuid import UUID

import psycopg
from fastapi import APIRouter, Request

from ..hatalar import UygulamaHatasi
from ..mukellef.api import _mukellef
from ..yalitim import YALITIMLI_BAGLANTI
from . import bilanco as bilanco_mod
from . import gelir_tablosu as gelir_tablosu_mod
from . import kaynak, mizan, muavin, yevmiye

gunluk = logging.getLogger("constat.rapor")
yonlendirici = APIRouter()
_YOL = "/api/mukellefler/{mukellef_id}/raporlar"
_HESAP = re.compile(r"^\d{3}(\.[0-9A-Za-z]{1,10}){0,6}$")


def _bayrak(istek: Request) -> None:
    if not istek.app.state.ayarlar.defter_raporlari:
        raise UygulamaHatasi(404, "bulunamadi", "")


def _tarih(metin: str | None, alan: str) -> date | None:
    if not metin:
        return None
    try:
        return date.fromisoformat(metin)
    except ValueError:
        raise UygulamaHatasi(400, "gecersiz_istek", "Tarih YYYY-AA-GG olmalı", alan=alan) from None


def _donem(bas: str | None, bit: str | None) -> tuple[date | None, date | None]:
    b, s = _tarih(bas, "bas"), _tarih(bit, "bit")
    if b and s and b > s:
        raise UygulamaHatasi(400, "gecersiz_istek", "Dönem başı sonundan sonra olamaz", alan="bas")
    return b, s


def _tutmali(ad: str, *ciftler: tuple[object, object]) -> None:
    for birinci, ikinci in ciftler:
        if Decimal(str(birinci)) != Decimal(str(ikinci)):
            gunluk.error("defter görünümü iki yoldan tutmadı (%s): %s ≠ %s", ad, birinci, ikinci)
            raise UygulamaHatasi(500, "rapor_dogrulanamadi", "Toplamlar iki yoldan tutmadı; rapor gösterilmedi")


def _hazirla(bag: psycopg.Connection, istek: Request, mukellef_id: UUID, bas: str | None, bit: str | None):  # type: ignore[no-untyped-def]
    _bayrak(istek)
    buro_id: UUID = istek.state.buro_id
    _mukellef(bag, buro_id, mukellef_id)
    b, s = _donem(bas, bit)
    fisler = kaynak.fisler(bag, buro_id, mukellef_id, b, s)
    sql_borc, sql_alacak = kaynak.sql_toplamlari(bag, buro_id, mukellef_id, b, s)
    ortak = {"bas": b.isoformat() if b else None, "bit": s.isoformat() if s else None, "tarihsiz": kaynak.tarihsiz_sayisi(bag, buro_id, mukellef_id)}
    return buro_id, b, s, fisler, (sql_borc, sql_alacak), ortak


@yonlendirici.get(_YOL + "/yevmiye")
def yevmiye_ucu(mukellef_id: UUID, istek: Request, bas: str | None = None, bit: str | None = None,
                bag: psycopg.Connection = YALITIMLI_BAGLANTI) -> dict[str, object]:
    _, _, _, fisler, (sql_borc, sql_alacak), ortak = _hazirla(bag, istek, mukellef_id, bas, bit)
    sonuc = yevmiye.yevmiye(fisler)
    _tutmali("yevmiye", (sonuc["toplam_borc"], sql_borc), (sonuc["toplam_alacak"], sql_alacak))
    return {**ortak, **sonuc}


@yonlendirici.get(_YOL + "/mizan")
def mizan_ucu(mukellef_id: UUID, istek: Request, bas: str | None = None, bit: str | None = None,
              bag: psycopg.Connection = YALITIMLI_BAGLANTI) -> dict[str, object]:
    buro_id, _, _, fisler, (sql_borc, sql_alacak), ortak = _hazirla(bag, istek, mukellef_id, bas, bit)
    sonuc = mizan.mizan(fisler, kaynak.hesap_adlari(bag, buro_id, mukellef_id))
    defter = yevmiye.yevmiye(fisler)
    _tutmali("mizan", (sonuc["toplam_borc"], sql_borc), (sonuc["toplam_alacak"], sql_alacak), (sonuc["toplam_borc"], defter["toplam_borc"]),
             (sonuc["toplam_alacak"], defter["toplam_alacak"]))
    return {**ortak, **sonuc}


@yonlendirici.get(_YOL + "/muavin")
def muavin_ucu(mukellef_id: UUID, istek: Request, hesap: str, bas: str | None = None, bit: str | None = None,
               bag: psycopg.Connection = YALITIMLI_BAGLANTI) -> dict[str, object]:
    if not _HESAP.match(hesap.strip()):
        raise UygulamaHatasi(400, "gecersiz_istek", "Hesap kodu 120 ya da 120.01.005 gibi olmalı", alan="hesap")
    hesap = hesap.strip()
    buro_id, b, s, fisler, _, ortak = _hazirla(bag, istek, mukellef_id, bas, bit)
    devir_borc, devir_alacak = kaynak.sql_toplamlari(bag, buro_id, mukellef_id, None, b - timedelta(days=1), hesap) if b else (kaynak.SIFIR, kaynak.SIFIR)
    sonuc = muavin.muavin(fisler, hesap, devir_borc, devir_alacak, yevmiye.madde_numaralari(fisler))
    sql_borc, sql_alacak = kaynak.sql_toplamlari(bag, buro_id, mukellef_id, b, s, hesap)
    satir = next((m for m in mizan.mizan(fisler, {})["satirlar"] if m["kod"] == hesap), None)  # type: ignore[union-attr]
    _tutmali("muavin", (sonuc["toplam_borc"], sql_borc), (sonuc["toplam_alacak"], sql_alacak),
             *(((sonuc["toplam_borc"], satir["borc"]), (sonuc["toplam_alacak"], satir["alacak"])) if satir else ()))
    adlar = kaynak.hesap_adlari(bag, buro_id, mukellef_id)
    return {**ortak, **sonuc, "ad": adlar.get(hesap) or (satir or {}).get("ad", "")}


@yonlendirici.get(_YOL + "/gelir-tablosu")
def gelir_tablosu_ucu(mukellef_id: UUID, istek: Request, bas: str | None = None, bit: str | None = None,
                      bag: psycopg.Connection = YALITIMLI_BAGLANTI) -> dict[str, object]:
    """Tekdüzen gelir tablosu (T-58; bayrak GELIR_TABLOSU). Canlı mizanın 6xx satırlarından türetilir; 6xx dönem-akış hesabı
    olduğu için açılış bakiyesi GEREKMEZ (bilançonun aksine). İki yoldan doğrulama: (1) mizan genel toplamı SQL ile, (2) bütün
    6xx kökleri sınıflandırıldı mı (dönem net kârı == toplam_6xx) — tutmazsa 500 rapor_dogrulanamadi, yanlış tablo çıkmaz."""
    if not istek.app.state.ayarlar.gelir_tablosu:
        raise UygulamaHatasi(404, "bulunamadi", "")
    buro_id, _, _, fisler, (sql_borc, sql_alacak), ortak = _hazirla(bag, istek, mukellef_id, bas, bit)
    miz = mizan.mizan(fisler, kaynak.hesap_adlari(bag, buro_id, mukellef_id))
    _tutmali("gelir_tablosu (mizan)", (miz["toplam_borc"], sql_borc), (miz["toplam_alacak"], sql_alacak))
    sonuc = gelir_tablosu_mod.hesapla(miz["satirlar"])  # type: ignore[arg-type]
    _tutmali("gelir_tablosu (sınıflandırma)", (sonuc["donem_net_kari"], sonuc["toplam_6xx"]))
    return {**ortak, **sonuc}


@yonlendirici.get(_YOL + "/bilanco")
def bilanco_ucu(mukellef_id: UUID, istek: Request, bag: psycopg.Connection = YALITIMLI_BAGLANTI) -> dict[str, object]:
    """Özet bilanço (T-59; bayrak BILANCO). Mükellefin YÜKLÜ mizanının yaprak bakiyelerinden (açılış dahil) — canlı DEĞİL,
    snapshot (dönem süzgeci uygulanmaz). Mizan yoksa {mizan_yok: true} (sahte bilanço gösterilmez)."""
    if not istek.app.state.ayarlar.bilanco:
        raise UygulamaHatasi(404, "bulunamadi", "")
    _bayrak(istek)
    buro_id: UUID = istek.state.buro_id
    _mukellef(bag, buro_id, mukellef_id)
    rows = bag.execute("SELECT kod, borc_bakiyesi, alacak_bakiyesi FROM mukellef_hesaplari WHERE buro_id = %s AND mukellef_id = %s AND yaprak = true",
                       (str(buro_id), str(mukellef_id))).fetchall()
    if not rows:
        return {"mizan_yok": True}
    yapraklar = [{"kod": r[0], "borc_bakiyesi": r[1], "alacak_bakiyesi": r[2]} for r in rows]
    return {"mizan_yok": False, **bilanco_mod.hesapla(yapraklar)}
