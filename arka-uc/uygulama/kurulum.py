"""
Kurulum adımı — `python -m uygulama.kurulum`: bekleyen göçleri uygular, son şema sürümünü yazar.

Uygulamanın kendisi şema KURMAZ (ana.py yalnız denetler, eksikse açılmaz — fail-closed); şemayı yalnız bu adım
değiştirir. Adres: VERITABANI_GOC_URL (şema sahibi hesabı), yoksa VERITABANI_URL. Geliştirmede depo kökündeki .env
okunur. Çıkış kodu 0 = şema güncel; hata = açık mesaj (şifre ayıklanmış), çıkış kodu 1.
T-12 b: VERITABANI_URL göç hesabından başka bir hesapsa o hesap sınırlı uygulama hesabı olarak açılır ya da güncellenir ve yetkileri
her kurulumda yeniden verilir (uygulama_hesabi.py: tablo sahibi değil, yalıtımı atlayamaz, denetim kaydına yalnız ekler).
T-43: teslim paketinde önce mühür denetlenir (lisans/muhur.py): paketin dosyaları değiştirilmişse hiçbir adım çalışmaz (çıkış 1).
"""

from __future__ import annotations

import os
import sys
from collections.abc import Mapping

import psycopg

from . import goc, kullanicilar, ortam, uygulama_hesabi
from .ayarlar import AyarEksik
from .gizlilik import gizli_ayikla
from .lisans import muhur

VARSAYILAN_BURO_ADI = "Varsayılan Büro"


def calistir(kaynak: Mapping[str, str]) -> int:
    """Göçleri uygular, varsayılan büroyu açar; son şema sürümünü döner. Adres yoksa AyarEksik, göç bozuksa GocHatasi."""
    url = kaynak.get("VERITABANI_GOC_URL", "").strip() or kaynak.get("VERITABANI_URL", "").strip()
    if not url:
        raise AyarEksik("VERITABANI_GOC_URL ya da VERITABANI_URL tanımlı değil")
    surum = goc.uygula(url)
    varsayilan_buro_olustur(url, kaynak.get("BURO_ADI", "").strip() or VARSAYILAN_BURO_ADI)
    ilk_yonetici_olustur(url, kaynak)
    uygulama_hesabi.kur(url, kaynak.get("VERITABANI_URL", "").strip())
    return surum


def ilk_yonetici_olustur(url: str, kaynak: Mapping[str, str]) -> bool:
    """Kullanıcı tablosu boşsa ILK_YONETICI_KULLANICI / ILK_YONETICI_SIFRE ile ilk yöneticiyi açar; doluysa dokunmaz.
    Boş ama ortam verilmemişse açık uyarı basar (giriş yapılamaz); zayıf şifre kurulumu durdurur (ValueError)."""
    ad = kaynak.get("ILK_YONETICI_KULLANICI", "").strip().lower()
    sifre = kaynak.get("ILK_YONETICI_SIFRE", "")
    maliyet = int(kaynak.get("SIFRE_MALIYETI", "").strip() or 12)
    with psycopg.connect(url) as bag:
        with bag.transaction():
            if bag.execute("SELECT 1 FROM kullanicilar LIMIT 1").fetchone() is not None:
                return False
            if not ad or not sifre:
                print("UYARI: kullanıcı yok ve ILK_YONETICI_KULLANICI / ILK_YONETICI_SIFRE verilmedi; giriş yapılamaz", file=sys.stderr)
                return False
            buro_id = bag.execute("SELECT id FROM burolar ORDER BY olusturuldu LIMIT 1").fetchone()[0]
            return kullanicilar.ilk_yonetici_olustur(bag, buro_id, ad, sifre, maliyet)


def varsayilan_buro_olustur(url: str, ad: str) -> bool:
    """🔴 T-13 (oturum) gelene kadar büro tektir: tablo boşsa açılır, doluysa dokunulmaz. Açıldıysa True."""
    with psycopg.connect(url) as bag:
        with bag.transaction():
            if bag.execute("SELECT 1 FROM burolar LIMIT 1").fetchone() is not None:
                return False
            bag.execute("INSERT INTO burolar (ad) VALUES (%s)", (ad,))
            return True


def _adresler() -> tuple[str, str]:
    """(göç adresi, uygulama adresi) ortamdan; hata metninden ikisinin de şifresi ayıklanır."""
    uygulama = os.environ.get("VERITABANI_URL", "").strip()
    return os.environ.get("VERITABANI_GOC_URL", "").strip() or uygulama, uygulama


def main() -> int:
    ortam.env_dosyasini_yukle()
    try:
        muhur.acilis_denetimi()  # 🔴 T-43: teslim paketinde dosyalar değiştirilmişse göç uygulanmaz, hesap açılmaz
        surum = calistir(os.environ)
    except (muhur.MuhurHatasi, AyarEksik, goc.GocHatasi, ValueError, psycopg.Error) as hata:
        metin = str(hata)
        for adres in _adresler():
            metin = gizli_ayikla(metin, adres)
        print(f"kurulum başarısız: {type(hata).__name__}: {metin}", file=sys.stderr)
        return 1
    print(f"şema güncel: sürüm {surum}")
    uygulama, goc_hesabi = uygulama_hesabi.hesap_adi(os.environ.get("VERITABANI_URL", "")), uygulama_hesabi.hesap_adi(_adresler()[0])
    print(f"uygulama hesabı: {uygulama} (sınırlı)" if uygulama and uygulama != goc_hesabi
          else "uygulama hesabı: göç hesabıyla aynı (tek hesap; yalıtım politikaları bu hesapta atlanır — pakette ayrı sınırlı hesap)")
    print("NACE listesi için: python -m uygulama.nace.yukleyici <veri/referans/...xlsx> --surum 2026.03")
    return 0


if __name__ == "__main__":
    sys.exit(main())
