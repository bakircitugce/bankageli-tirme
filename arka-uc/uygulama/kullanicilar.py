"""
Kullanıcılar — büronun kişileri: kullanıcı adı, ad soyad, rol (yonetici · personel), etkinlik; şifre özeti ayrı okunur.

İlk yönetici kurulum adımında ortamdan açılır (ILK_YONETICI_KULLANICI / ILK_YONETICI_SIFRE); tablo doluysa dokunulmaz.
Listeler büroya göre süzülür (kimlik tabloları yalıtım dışında, K-13). Şifre özeti Kullanici nesnesine girmez.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from uuid import UUID

import psycopg

from . import sifre as sifre_modulu

ROLLER = ("yonetici", "personel")
KULLANICI_ADI = re.compile(r"^[a-z0-9._-]{3,40}$")


@dataclass(frozen=True)
class Kullanici:
    id: UUID
    buro_id: UUID
    kullanici_adi: str
    ad_soyad: str
    rol: str
    etkin: bool

    def sozluk(self) -> dict[str, object]:
        return {"id": str(self.id), "kullanici_adi": self.kullanici_adi, "ad_soyad": self.ad_soyad, "rol": self.rol, "etkin": self.etkin}


_ALANLAR = "id, buro_id, kullanici_adi, ad_soyad, rol, etkin"


def _kullanici(satir: tuple) -> Kullanici:  # type: ignore[type-arg]
    return Kullanici(satir[0], satir[1], satir[2], satir[3], satir[4], satir[5])


def kullanici_adi_gecerli(ad: str) -> bool:
    return bool(KULLANICI_ADI.match(ad))


def kullanici_ekle(bag: psycopg.Connection, buro_id: UUID, kullanici_adi: str, ad_soyad: str, sifre: str, rol: str, maliyet: int) -> Kullanici:
    satir = bag.execute(
        f"INSERT INTO kullanicilar (buro_id, kullanici_adi, ad_soyad, sifre_ozeti, rol) VALUES (%s, %s, %s, %s, %s) RETURNING {_ALANLAR}",
        (str(buro_id), kullanici_adi, ad_soyad, sifre_modulu.ozetle(sifre, maliyet), rol),
    ).fetchone()
    return _kullanici(satir)  # type: ignore[arg-type]


def kullanici_var_mi(bag: psycopg.Connection, kullanici_adi: str) -> bool:
    return bag.execute("SELECT 1 FROM kullanicilar WHERE kullanici_adi = %s", (kullanici_adi,)).fetchone() is not None


def kullanici_ve_ozet(bag: psycopg.Connection, kullanici_adi: str) -> tuple[Kullanici, str] | None:
    """Giriş için: kullanıcı ve şifre özeti (yalnız oturum.py çağırır)."""
    satir = bag.execute(f"SELECT {_ALANLAR}, sifre_ozeti FROM kullanicilar WHERE kullanici_adi = %s", (kullanici_adi,)).fetchone()
    return (_kullanici(satir[:6]), satir[6]) if satir else None


def kullanici_getir(bag: psycopg.Connection, kullanici_id: UUID) -> Kullanici | None:
    satir = bag.execute(f"SELECT {_ALANLAR} FROM kullanicilar WHERE id = %s", (str(kullanici_id),)).fetchone()
    return _kullanici(satir) if satir else None


def kullanicilar(bag: psycopg.Connection, buro_id: UUID) -> list[Kullanici]:
    return [_kullanici(s) for s in bag.execute(f"SELECT {_ALANLAR} FROM kullanicilar WHERE buro_id = %s ORDER BY kullanici_adi", (str(buro_id),)).fetchall()]


def pasiflestir(bag: psycopg.Connection, buro_id: UUID, kullanici_id: UUID) -> bool:
    """Kullanıcıyı kapatır ve açık oturumlarını bitirir; başka büronun kullanıcısına dokunmaz."""
    satir = bag.execute("UPDATE kullanicilar SET etkin = false WHERE id = %s AND buro_id = %s RETURNING id", (str(kullanici_id), str(buro_id))).fetchone()
    if satir is None:
        return False
    bag.execute("UPDATE oturumlar SET cikis = now() WHERE kullanici_id = %s AND cikis IS NULL", (str(kullanici_id),))
    return True


def son_girisi_yaz(bag: psycopg.Connection, kullanici_id: UUID) -> None:
    bag.execute("UPDATE kullanicilar SET son_giris = now() WHERE id = %s", (str(kullanici_id),))


def ilk_yonetici_olustur(bag: psycopg.Connection, buro_id: UUID, kullanici_adi: str, sifre: str, maliyet: int) -> bool:
    """Tablo boşsa ilk yöneticiyi açar; doluysa dokunmaz (tekrar çalışması güvenli)."""
    if bag.execute("SELECT 1 FROM kullanicilar LIMIT 1").fetchone() is not None:
        return False
    if not kullanici_adi_gecerli(kullanici_adi):
        raise ValueError("ILK_YONETICI_KULLANICI geçersiz: küçük harf, rakam, nokta, alt çizgi, tire; 3–40 karakter")
    neden = sifre_modulu.zayiflik(sifre, kullanici_adi)
    if neden:
        raise ValueError(f"ILK_YONETICI_SIFRE zayıf ({neden}): en az 8 karakter, harf ve rakam karışık, kullanıcı adından farklı")
    kullanici_ekle(bag, buro_id, kullanici_adi, "Yönetici", sifre, "yonetici", maliyet)
    return True


def sifre_ozeti(bag: psycopg.Connection, kullanici_id: UUID) -> str | None:
    """Mevcut şifre doğrulaması için özet (yalnız hesap.py çağırır)."""
    satir = bag.execute("SELECT sifre_ozeti FROM kullanicilar WHERE id = %s", (str(kullanici_id),)).fetchone()
    return satir[0] if satir else None


def sifre_degistir(bag: psycopg.Connection, kullanici_id: UUID, yeni_sifre: str, maliyet: int) -> bool:
    satir = bag.execute("UPDATE kullanicilar SET sifre_ozeti = %s WHERE id = %s RETURNING id",
                        (sifre_modulu.ozetle(yeni_sifre, maliyet), str(kullanici_id))).fetchone()
    return satir is not None


def oturumlari_kapat(bag: psycopg.Connection, kullanici_id: UUID, haric_belirtec_ozeti: str | None = None) -> int:
    """Kullanıcının açık oturumlarını bitirir; `haric` verilirse o oturum (şifreyi değiştiren) açık kalır. Kapatılan sayısını döner."""
    satirlar = bag.execute(
        "UPDATE oturumlar SET cikis = now() WHERE kullanici_id = %s AND cikis IS NULL AND belirtec_ozeti IS DISTINCT FROM %s RETURNING belirtec_ozeti",
        (str(kullanici_id), haric_belirtec_ozeti),
    ).fetchall()
    return len(satirlar)
