"""Gelir tablosu (T-58) — canlı mizanın 6xx satırlarından Tekdüzen gelir tablosu türetir. 6xx dönem-akış hesabı olduğu için
açılış bakiyesi gerekmez; bilanço hesapları (1-5xx) dışarıda kalır. toplam_6xx == donem_net_kari olmalı (bütün 6xx sınıflandı);
tutmazsa uç _tutmali ile 500 verir."""

from uygulama.rapor.gelir_tablosu import hesapla


def _s(kod, borc, alacak):
    return {"kod": kod, "kademe": kod.count("."), "borc": borc, "alacak": alacak}


def test_gelir_tablosu_temel_kar():
    # Satış 10.000 (600 alacak); maliyet 6.000 (621 borç); faaliyet gideri 1.000 (631 borç). Bilanço hesapları (120, 391) dahil DEĞİL.
    satirlar = [
        _s("600", "0.00", "10000.00"),
        _s("621", "6000.00", "0.00"),
        _s("631", "1000.00", "0.00"),
        _s("120", "11800.00", "0.00"),  # bilanço: gelir tablosunda olmamalı
        _s("391", "0.00", "1800.00"),   # bilanço: olmamalı
    ]
    sonuc = hesapla(satirlar)
    s = {r["anahtar"]: r for r in sonuc["satirlar"]}
    assert s["brut_satislar"]["tutar"] == "10000.00"
    assert s["net_satislar"]["tutar"] == "10000.00"
    assert s["satis_maliyeti"]["tutar"] == "6000.00"   # gider büyüklüğü pozitif (etikette "(−)")
    assert s["brut_satis_kari"]["tutar"] == "4000.00"
    assert s["faaliyet_giderleri"]["tutar"] == "1000.00"
    assert s["faaliyet_kari"]["tutar"] == "3000.00"
    assert sonuc["donem_net_kari"] == "3000.00"
    assert sonuc["toplam_6xx"] == "3000.00"            # 10000 − 6000 − 1000
    assert sonuc["kar"] is True


def test_gelir_tablosu_zarar():
    sonuc = hesapla([_s("600", "0.00", "1000.00"), _s("631", "4000.00", "0.00")])
    assert sonuc["donem_net_kari"] == "-3000.00"
    assert sonuc["kar"] is False


def test_siniflanmamis_6xx_butunluk_bozar():
    # 605 Tekdüzen'de yok → hiçbir bölüme girmez; sınıflanan toplam (donem_net_kari) bütün 6xx toplamından (toplam_6xx) ayrışır,
    # uç _tutmali bunu yakalayıp rapor vermez. (Gerçekte standart dışı 6xx kök nadir; yanlış tablo göstermektense fail-closed.)
    sonuc = hesapla([_s("605", "0.00", "500.00")])
    assert sonuc["donem_net_kari"] == "0.00"
    assert sonuc["toplam_6xx"] == "500.00"
    assert sonuc["donem_net_kari"] != sonuc["toplam_6xx"]
