"""
Yedek arşivinin biçimi (T-12 b) — tek zip dosyası:
  tablolar/<tablo>.copy   tablonun PostgreSQL COPY metni (pg_dump'ın veri bölümünde yazdığı biçim), UTF-8
  bilgi.json              içindekiler: biçim sürümü, zaman, şema sürümü ve göç özetleri; tablo başına sütunlar, satır sayısı, içerik
                          özeti (sunucuda satırlardan hesaplanır), dosya özeti (arşivdeki baytlardan); dizi (sequence) değerleri
İki bağımsız özet: dosya özeti arşivin bozulmadığını, içerik özeti geri yüklenen tablonun kaynakla satır satır aynı olduğunu gösterir.
Şema arşivde yoktur: şemanın tek kaynağı göçlerdir (gocler/); arşiv hangi sürümde alındığını ve o göçlerin özetlerini taşır, geri
yükleme şemayı aynı göçlerden kurar. Göç kayıtları tablosu (sema_gocleri) veri olarak yüklenmez: göçler kendisi yazar.
🔴 Arşiv bütün mükellef verisini ve şifre özetlerini içerir; şifreli değildir. Saklandığı yer müşavirin sorumluluğundadır.
"""

from __future__ import annotations

import hashlib
import json
import zipfile
import zlib
from dataclasses import asdict, dataclass
from pathlib import Path

BICIM = 1
URUN = "constat"
BILGI_DOSYASI = "bilgi.json"
TABLO_KLASORU = "tablolar/"
SEMA_TABLOSU = "sema_gocleri"
PARCA = 1 << 16


class YedekHatasi(RuntimeError):
    """Yedek alınamadı, arşiv bozuk ya da geri yükleme doğrulanamadı. Metni şifre taşımaz; kullanıcıya olduğu gibi gösterilir."""


class IleriGocHatasi(YedekHatasi):
    """Yedek yüklendi ve doğrulandı (dosya sağlam), ama sonraki göç bu veride uygulanamadı: kusur yedekte değil göçte."""


@dataclass(frozen=True)
class TabloBilgisi:
    sutunlar: tuple[str, ...]
    satir: int
    ozet: str  # içerik özeti: sunucuda, satırlardan
    dosya_ozeti: str  # arşivdeki COPY metninin sha256'sı
    bayt: int


@dataclass(frozen=True)
class Bilgi:
    olusturuldu: str
    uygulama_surumu: str
    sema_surumu: int
    gocler: tuple[tuple[int, str, str], ...]  # (sürüm, ad, özet)
    tablolar: dict[str, TabloBilgisi]
    diziler: dict[str, int]

    @property
    def satir_toplami(self) -> int:
        return sum(t.satir for t in self.tablolar.values())


def tablo_dosyasi(tablo: str) -> str:
    return f"{TABLO_KLASORU}{tablo}.copy"


def bilgi_metni(bilgi: Bilgi) -> bytes:
    govde = {"urun": URUN, "bicim": BICIM, **asdict(bilgi)}
    return json.dumps(govde, ensure_ascii=False, indent=1, sort_keys=True).encode("utf-8")


def _bilgi_coz(ham: bytes) -> Bilgi:
    try:
        g = json.loads(ham.decode("utf-8"))
        if g.get("urun") != URUN or g.get("bicim") != BICIM:
            raise YedekHatasi(f"arşiv bu sürümün okuyabildiği biçimde değil (ürün {g.get('urun')!r}, biçim {g.get('bicim')!r})")
        tablolar = {ad: TabloBilgisi(tuple(t["sutunlar"]), int(t["satir"]), str(t["ozet"]), str(t["dosya_ozeti"]), int(t["bayt"]))
                    for ad, t in g["tablolar"].items()}
        return Bilgi(str(g["olusturuldu"]), str(g["uygulama_surumu"]), int(g["sema_surumu"]),
                     tuple((int(s), str(a), str(o)) for s, a, o in g["gocler"]), tablolar, {str(a): int(d) for a, d in g["diziler"].items()})
    except (ValueError, KeyError, TypeError, AttributeError) as hata:
        raise YedekHatasi(f"arşivin içindekiler dosyası okunamadı ({type(hata).__name__})") from None


def bilgi_oku(dosya: Path) -> Bilgi:
    """Arşivin içindekiler dosyasını okur (tablo dosyalarına bakmaz). Zip değilse ya da içindekiler yoksa YedekHatasi."""
    try:
        with zipfile.ZipFile(dosya) as zf:
            return _bilgi_coz(zf.read(BILGI_DOSYASI))
    except (zipfile.BadZipFile, KeyError, OSError) as hata:
        raise YedekHatasi(f"{dosya.name} bir Constat yedeği olarak açılamadı ({type(hata).__name__})") from None


def arsivi_denetle(dosya: Path) -> Bilgi:
    """Arşivin bütünlüğü: içindekiler okunur, her tablonun dosyası vardır ve baytları kayıtlı özetle aynıdır, fazladan dosya yoktur.
    Tutmayan ilk şeyde YedekHatasi (hangi tablo olduğu söylenir); veritabanına dokunulmaz."""
    bilgi = bilgi_oku(dosya)
    try:
        with zipfile.ZipFile(dosya) as zf:
            beklenen = {tablo_dosyasi(t) for t in bilgi.tablolar} | {BILGI_DOSYASI}
            adlar = set(zf.namelist())
            if adlar != beklenen:
                raise YedekHatasi(f"arşivin dosyaları içindekilerle tutmuyor (eksik: {sorted(beklenen - adlar)}, fazla: {sorted(adlar - beklenen)})")
            for tablo, t in bilgi.tablolar.items():
                ozet, bayt = hashlib.sha256(), 0
                with zf.open(tablo_dosyasi(tablo)) as akis:
                    while parca := akis.read(PARCA):
                        ozet.update(parca)
                        bayt += len(parca)
                if (ozet.hexdigest(), bayt) != (t.dosya_ozeti, t.bayt):
                    raise YedekHatasi(f"arşiv bozuk: {tablo} tablosunun dosyası kayıtlı özetle tutmuyor")
    except (zipfile.BadZipFile, OSError, EOFError, zlib.error) as hata:
        raise YedekHatasi(f"arşiv bozuk: {dosya.name} okunamadı ({type(hata).__name__})") from None
    return bilgi
