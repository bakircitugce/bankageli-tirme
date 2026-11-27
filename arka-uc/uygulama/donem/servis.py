"""
Kaydın tarihleri (T-17) — onay / düzeltme anında fiş tarihi ve KDV dönemi: istenen değer ya da varsayılan (belge tarihi ve
ayı). Kapanmış ay paylaşımlı kilitle okunur (depo.kapanmis_ay kilitle=True). Belge kapanmış aya düşüyorsa varsayılan yoktur:
seçilmeden kayıt yazılmaz (409 donem_kapali, "secim_gerekli"). Kurallar kurallar.py'de.
"""

from __future__ import annotations

from datetime import date, datetime, timedelta, timezone
from uuid import UUID

import psycopg

from ..hatalar import UygulamaHatasi
from . import depo, kurallar

TURKIYE = timezone(timedelta(hours=3))  # 2016'dan beri sabit UTC+3; "bugün" Türkiye günüdür


def bugun() -> date:
    return datetime.now(TURKIYE).date()


def kayit_tarihleri(bag: psycopg.Connection, buro_id: UUID, mukellef_id: UUID, belge_tarihi: date, fis_metni: str | None,
                    kdv_metni: str | None) -> tuple[date, date, list[str]]:
    """(fiş tarihi, KDV dönemi, uyarılar). İhlalde UygulamaHatasi (400 / 409)."""
    kapanmis = depo.kapanmis_ay(bag, buro_id, mukellef_id, kilitle=True)
    varsayilan_fis, varsayilan_kdv = kurallar.varsayilanlar(belge_tarihi, kapanmis)
    fis = kurallar.gun_coz(fis_metni, "fis_tarihi") if fis_metni else varsayilan_fis
    kdv = kurallar.ay_coz(kdv_metni, "kdv_donemi") if kdv_metni else varsayilan_kdv
    if fis is None or kdv is None:
        raise UygulamaHatasi(409, "donem_kapali", "Belge kapanmış aya düşüyor; fiş tarihi ve KDV dönemi seçilmeli",
                             alan="fis_tarihi" if fis is None else "kdv_donemi", kapanmis_ay=kurallar.ay_metni(kapanmis), secim_gerekli=True)
    return fis, kdv, kurallar.dogrula(belge_tarihi, fis, kdv, kapanmis)
