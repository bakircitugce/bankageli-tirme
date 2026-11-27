"""
Mizan uçlarının yevmiye defterini reddetmesi (T-33). 🔴 Mizan okuyucusu (excel_okuyucu.oku) defterin sütun başlığını da kabul ediyor —
yevmiye defterinde de HESAP KODU · HESAP ADI · BORÇ · ALACAK var —; mizan diye kaydedilen defter mükellefin hesap planını bozar (T-32
denemesinde görüldü, 22.11: 200, 9 hesap, "tutuyor", kartta "Mizan yüklü"). Defter okuyucusu daha sıkıdır (fiş başlıkları, AÇIKLAMA,
DETAY — mizanda hiç yok): dosyayı o okuyorsa mizan ucu 400 mizan_yevmiye_defteri döner, hiçbir şey yazmaz.
Ret sayılır (kural 22): denetim kaydı AYRI bağlantıyla yazılır, çünkü reddedilen isteğin işlemi geri alınır; yazılamazsa ret yine
döner (kapı kapalı kalır), günlüğe düşer.
"""

from __future__ import annotations

import logging

import psycopg
from fastapi import Request

from .. import denetim
from ..defter import okuyucu as defter_okuyucu
from ..dosya_adi import yuklenen_dosya_adi
from ..ekstre.model import OkumaHatasi
from ..hatalar import UygulamaHatasi

gunluk = logging.getLogger("constat.mizan")


def yevmiye_defteri_mi(icerik: bytes) -> bool:
    """Dosya yevmiye defteri olarak okunuyorsa True (defter okuyucusunun yalnız kendi "okunamadı" hatası "değil" demektir)."""
    try:
        return bool(defter_okuyucu.oku(icerik).fisler)
    except OkumaHatasi:
        return False


def defterse_reddet(istek: Request, icerik: bytes, hedef: str) -> None:
    """Dosya yevmiye defteriyse ret denetim kaydına yazılır ve 400 mizan_yevmiye_defteri fırlatılır; değilse hiçbir şey yapmaz.
    `hedef`: mükellef kimliği (yükleme) ya da "cozumle" (yazmayan çözümleme ucu)."""
    if not yevmiye_defteri_mi(icerik):
        return
    kullanici = istek.state.kullanici
    try:
        with istek.app.state.havuz.connection(timeout=3) as ayri:
            denetim.yaz(ayri, "mizan_defter_reddi", hedef, {"dosya": yuklenen_dosya_adi(istek)},
                        kim=kullanici.kullanici_adi, buro_id=kullanici.buro_id)
    except psycopg.Error:
        gunluk.warning("mizan ucunun yevmiye defteri reddi denetim kaydına yazılamadı (%s)", hedef, exc_info=True)
    raise UygulamaHatasi(400, "mizan_yevmiye_defteri", "Bu dosya bir yevmiye defteri, mizan değil; mizan olarak yüklenmedi")
