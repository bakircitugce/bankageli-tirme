"""
Ekstre doğrulaması (T-5) — okunan belgenin kendi içinde tutarlı olup olmadığı. Her denetim kodlu uyarı yazar (ekran sözlükten);
"hata" seviyesi belgeyi "tutmuyor" yapar (saklanır, insana düşer; reddedilmez — kural 9). Denetimler:
- acilis_kapanis: açılış + hareketler = kapanış (ikisi de biliniyorsa); tutmazsa hata.
- bakiye_zinciri: okuyucu denetledi (hareket_tablosu); burada yalnız sayılır.
- tarih_sirasi: hareketler tarih sırasında olmalı (okuyucu ters dökümü çevirir; yine bozuksa uyarı).
- donem_disi: hareket dönemin dışındaysa uyarı.
- bakiye_yok: ne açılış ne kapanış biliniyorsa bilgi (süreklilik ölçülemez, T-9 yine eşleştirir).
"""

from __future__ import annotations

from decimal import Decimal

from .model import Ekstre


def dogrula(e: Ekstre) -> Ekstre:
    toplam = sum((h.tutar for h in e.hareketler), Decimal("0.00"))
    if e.acilis is not None and e.kapanis is not None:
        if e.acilis + toplam != e.kapanis:
            e.uyar("acilis_kapanis_tutmuyor", "hata", acilis=str(e.acilis), hareket_toplami=str(toplam), kapanis=str(e.kapanis), beklenen=str(e.acilis + toplam))
    elif e.acilis is None and e.kapanis is None:
        e.uyar("bakiye_yok", "bilgi")
    if any(a.islem_tarihi > b.islem_tarihi for a, b in zip(e.hareketler, e.hareketler[1:])):
        e.uyar("tarih_sirasi_bozuk", "uyari")
    disarida = [h.sira for h in e.hareketler if not (e.donem_basi <= h.islem_tarihi <= e.donem_sonu)]
    if disarida:
        e.uyar("donem_disi_hareket", "uyari", adet=len(disarida), ilk_sira=disarida[0])
    if e.donem_sonu < e.donem_basi:
        e.uyar("donem_ters", "hata", donem_basi=e.donem_basi.isoformat(), donem_sonu=e.donem_sonu.isoformat())
    return e
