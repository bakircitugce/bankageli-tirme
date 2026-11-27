"""
Lisans kapısı (T-31 2. parça, K-52) — teslim paketinde (paket.PAKET) HER ZAMAN, geliştirmede LISANS_ZORUNLU açıkken: lisans geçerli
değilse oturum.gecerli_kullanici 403 lisans_gecersiz verir (neden ile) ve bütün veri uçları kapanır. Kapısız olanlar: giriş, çıkış,
oturum bilgisi, lisans ve sözleşme uçları (yönetici anahtarı ancak böyle girer). Sonuç uygulama başına ONBELLEK_SANIYE saklanır (her
istekte veritabanına yazılmasın); anahtar kaydedilince saklanan sonuç silinir. Sonuç değiştiğinde (ör. geçerli → süresi doldu) denetim
kaydı yazılır: kilidin ne zaman, neden devreye girdiği sayılabilir (kural 22).
Saat sayacı (K-57): her denetimde ayarlanamayan saatin (monoton: bilgisayarın saati değişse de ileri akar) okuması ve o andaki
program zamanı saklanır (uyg.state.lisans_saati); sonraki denetimde aradaki gerçek süre program zamanına eklenir (kontrol.sayac_zamani)
ve görülen en ileri zamana katılır. Program yeniden açılınca sayaç yeniden başlar; anahtar kaydedilince (unut) sıfırlanır.
Yedekci ve yedek aracı bu kapıdan geçmez: lisans bitse de büronun verisinin yedeği alınmaya devam eder.
Gizli paket izi (T-41, K-72): teslim paketinde kurulum numarası paketin izini örtülü taşır (iz.py; pakette paket.IZ, geliştirmede
LISANS_PAKET_IZI). Anahtar numaraya bağlı: başka izli pakette aynı veritabanının numarası da değişir, anahtar geçmez.
"""

from __future__ import annotations

import logging
import time
from dataclasses import dataclass

from fastapi import FastAPI, Request

from .. import denetim
from ..ayarlar import Ayarlar
from ..hatalar import UygulamaHatasi
from . import durum as depo
from . import imza, iz, kontrol, muhur, paket

ONBELLEK_SANIYE = 60
GECERLI = "gecerli"
MESAJ = {
    "lisans_yok": "Bu kurulum için lisans anahtarı girilmemiş",
    "gecersiz": "Lisans anahtarı geçersiz",
    "baska_kurulum": "Lisans anahtarı başka bir kuruluma ait",
    "saat_geri_alinmis": "Bilgisayarın saati geri alınmış; saati düzeltin",
    "henuz_baslamadi": "Lisansın başlangıç tarihi henüz gelmedi; bilgisayarın tarihini kontrol edin",
    "suresi_doldu": "Lisans süresi doldu",
}
gunluk = logging.getLogger("constat.lisans")
monoton = time.monotonic  # ayarlanamayan saat (K-57): saklanan sonucun süresi ve saat sayacı bununla ölçülür; testler değiştirir


@dataclass(frozen=True)
class Durum:
    kurulum: str
    sonuc: kontrol.Sonuc


def zorunlu(ayar: Ayarlar) -> bool:
    return paket.PAKET or ayar.lisans_zorunlu


def acik_anahtar(ayar: Ayarlar) -> str:
    """Pakette yapımda gömülen açık anahtar (ortamla değiştirilemez); geliştirmede LISANS_ACIK_ANAHTAR."""
    return paket.ACIK_ANAHTAR if paket.PAKET else ayar.lisans_acik_anahtar


def paket_izi(ayar: Ayarlar) -> str:
    """Kurulum numarasına örtülen gizli iz (T-41): pakette yapımda gömülen (ortamla değiştirilemez); geliştirmede LISANS_PAKET_IZI."""
    return paket.IZ if paket.PAKET else ayar.lisans_paket_izi


def acilis_denetimi(ayar: Ayarlar) -> None:
    """Lisans zorunluyken açık anahtar yok ya da bozuksa uygulama açılmaz (fail-closed: her anahtar reddedilir, kimse giremezdi).
    🔴 T-41: teslim paketinde gizli iz yoksa ya da geçersizse de açılmaz (izsiz paket kime verildiği bilinmeden dolaşırdı).
    🔴 T-43: teslim paketinde mühür yoksa ya da paketin dosyaları değiştirilmişse açılmaz (muhur.py; hangi dosyalar, hatada)."""
    muhur.acilis_denetimi()
    if zorunlu(ayar) and not imza.acik_anahtar_gecerli(acik_anahtar(ayar)):
        raise RuntimeError("lisans zorunlu ama lisans açık anahtarı yok ya da geçersiz (LISANS_ACIK_ANAHTAR)")
    if paket.PAKET and not iz.gecerli(paket.IZ):
        raise RuntimeError("teslim paketinde gizli paket izi yok ya da geçersiz (paket yapımı: PAKET_IZI)")
    if zorunlu(ayar) and paket_izi(ayar) and not iz.gecerli(paket_izi(ayar)):
        raise RuntimeError("LISANS_PAKET_IZI geçersiz: 5 harf, kurulum numarasının alfabesinden (I / L / O / U yok)")


def durum(uyg: FastAPI, yenile: bool = False) -> Durum:
    """Kurulumun lisans durumu; ONBELLEK_SANIYE içinde saklanandan. Okurken görülen en ileri zaman ilerler (saat sayacıyla da)."""
    saklanan = getattr(uyg.state, "lisans", None)
    if saklanan is not None and not yenile and monoton() - saklanan[0] < ONBELLEK_SANIYE:
        return saklanan[1]
    havuz = uyg.state.havuz
    if havuz is None:
        raise UygulamaHatasi(503, "veritabani_yok", "Veritabanı hazır değil")
    with havuz.connection() as bag:
        okuma = monoton()
        sayac = kontrol.sayac_zamani(getattr(uyg.state, "lisans_saati", None), okuma)
        kimlik, ham, son_gorulen, onceki, simdi = depo.oku(bag, sayac)
        numara = iz.kurulum_numarasi(kimlik, paket_izi(uyg.state.ayarlar))
        sonuc = kontrol.degerlendir(ham, acik_anahtar(uyg.state.ayarlar), numara, simdi, son_gorulen)
        yeni = sonuc.neden or GECERLI
        if yeni != onceki:
            depo.sonucu_yaz(bag, yeni)
            ayrinti: dict[str, object] = {"onceki": onceki, "simdi": yeni}
            if sonuc.lisans is not None:
                ayrinti.update(no=sonuc.lisans.no, bitis=sonuc.lisans.bitis.isoformat())
            denetim.yaz(bag, "lisans_durumu", numara, ayrinti, kim="sistem")
            if yeni != GECERLI:
                gunluk.warning("lisans geçerli değil: %s (önceki: %s)", yeni, onceki)
    sonuc_durumu = Durum(numara, sonuc)
    uyg.state.lisans_saati = (okuma, max(son_gorulen, simdi))  # sayacın sonraki referansı: o anki program zamanı
    uyg.state.lisans = (monoton(), sonuc_durumu)
    return sonuc_durumu


def unut(uyg: FastAPI) -> None:
    """Saklanan sonucu ve saat sayacını siler (anahtar kaydedilince: kayıtlı zaman da şimdiye çekildi, sayaç yeniden başlar)."""
    uyg.state.lisans = None
    uyg.state.lisans_saati = None


def kapi(istek: Request) -> None:
    """🔴 Lisans zorunluyken geçerli değilse 403 lisans_gecersiz (neden ile); veri uçlarının hepsi buradan geçer."""
    if not zorunlu(istek.app.state.ayarlar):
        return
    sonuc = durum(istek.app).sonuc
    if sonuc.neden is not None:
        raise UygulamaHatasi(403, "lisans_gecersiz", MESAJ.get(sonuc.neden, MESAJ["gecersiz"]), neden=sonuc.neden)


def ozet(istek: Request) -> dict[str, object] | None:
    """Oturum gövdesinin lisans alanı (ekran kapıyı ve bitiş uyarısını buradan çizer); lisans zorunlu değilse None (alan yok)."""
    if not zorunlu(istek.app.state.ayarlar):
        return None
    sonuc = durum(istek.app).sonuc
    return {"gecerli": sonuc.gecerli, "neden": sonuc.neden, "kalan_gun": sonuc.kalan_gun, "uyari": sonuc.uyari}
