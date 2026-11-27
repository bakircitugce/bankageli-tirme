"""
Sınırlı uygulama hesabı (T-12 b, K-13) — uygulama veritabanına süper kullanıcı olmayan, tablo sahibi olmayan, yalıtımı atlayamayan
(NOBYPASSRLS) bir hesapla bağlanır. 🔴 Süper kullanıcı satır bazlı yalıtım politikalarını her zaman atlar (FORCE yalnız tablo sahibini
bağlar); T-12 a paketinde uygulama süper kullanıcıyla bağlanıyordu, yani yalıtım yalnız koddaki açık buro_id süzgecine kalıyordu.

Kurulum adımı (göç hesabıyla) hesabı açar ya da şifresini günceller ve yetkileri HER KURULUMDA baştan yazar (önce hepsi alınır, sonra
verilir: yeni göçün tabloları kapsanır, elle verilmiş fazla yetki kalmaz; tek işlemde, çalışan uygulama yetkisiz anı görmez):
tablolarda okuma / ekleme / güncelleme / silme (boşaltma yok: TRUNCATE yalıtımı atlar); şema göçleri tablosunda yalnız okuma;
denetim kaydında yalnız okuma ve ekleme (değiştirme ve silme yetkisi yok — tetikleyiciyle çift emniyet). Hesap adı ve şifresi
VERITABANI_URL'den okunur. Uygulama adresi göç adresiyle aynı hesapsa (geliştirmede tek hesap) bir şey yapılmaz.
"""

from __future__ import annotations

import psycopg
from psycopg import sql
from psycopg.conninfo import conninfo_to_dict

YALNIZ_OKUNUR = ("sema_gocleri", "yedek_kayitlari", "yedek_calisma")  # T-12 c: yedek durumunu yalnız yedekci yazar
YALNIZ_EKLENIR = ("denetim_kaydi", "yedek_istekleri")  # T-12 c: "Şimdi yedek al" isteği bırakılır, değiştirilmez
NITELIKLER = "LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOBYPASSRLS NOREPLICATION"


def hesap_adi(url: str) -> str:
    return str(conninfo_to_dict(url).get("user") or "")


def kur(goc_url: str, uygulama_url: str) -> str | None:
    """Uygulama hesabını açar ya da günceller, yetkilerini verir; hesabın adını döner. Uygulama göç hesabıyla bağlanıyorsa None.
    Şifresiz ayrı hesap açık hatadır (ValueError): kurulum durur, uygulama açılmaz."""
    bilgi = conninfo_to_dict(uygulama_url)
    ad, sifre = str(bilgi.get("user") or ""), str(bilgi.get("password") or "")
    if not ad or ad == hesap_adi(goc_url):
        return None
    if not sifre:
        raise ValueError(f"uygulama hesabının ({ad}) şifresi yok: VERITABANI_URL şifre içermeli")
    hesap = sql.Identifier(ad)
    with psycopg.connect(goc_url) as bag, bag.transaction():
        if bag.execute("SELECT 1 FROM pg_roles WHERE rolname = %s", (ad,)).fetchone() is None:
            bag.execute(sql.SQL("CREATE ROLE {} " + NITELIKLER).format(hesap))
        bag.execute(sql.SQL("ALTER ROLE {} WITH " + NITELIKLER + " PASSWORD {}").format(hesap, sql.Literal(sifre)))
        bag.execute(sql.SQL("GRANT CONNECT ON DATABASE {} TO {}").format(sql.Identifier(bag.info.dbname), hesap))
        bag.execute(sql.SQL("GRANT USAGE ON SCHEMA public TO {}").format(hesap))
        bag.execute(sql.SQL("REVOKE ALL ON ALL TABLES IN SCHEMA public FROM {}").format(hesap))
        bag.execute(sql.SQL("GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public TO {}").format(hesap))
        bag.execute(sql.SQL("GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO {}").format(hesap))
        for tablo in YALNIZ_OKUNUR:
            bag.execute(sql.SQL("REVOKE INSERT, UPDATE, DELETE, TRUNCATE ON {} FROM {}").format(sql.Identifier(tablo), hesap))
        for tablo in YALNIZ_EKLENIR:
            bag.execute(sql.SQL("REVOKE UPDATE, DELETE, TRUNCATE ON {} FROM {}").format(sql.Identifier(tablo), hesap))
    return ad


def sinirsiz_nedeni(bag: psycopg.Connection) -> str | None:
    """Bağlantının hesabı sınırlı değilse nedeni (süper kullanıcı, yalıtımı atlama yetkisi, tablo sahibi: politikayı kapatabilir), sınırlıysa None."""
    satir = bag.execute("SELECT rolsuper, rolbypassrls FROM pg_roles WHERE rolname = current_user").fetchone()
    if satir is None:
        return "hesap bulunamadı"
    if satir[0]:
        return "süper kullanıcı"
    if satir[1]:
        return "yalıtımı atlama yetkisi"
    sahip = bag.execute("SELECT 1 FROM pg_tables WHERE schemaname = 'public' AND tableowner = current_user LIMIT 1").fetchone()
    return "tablo sahibi" if sahip is not None else None
