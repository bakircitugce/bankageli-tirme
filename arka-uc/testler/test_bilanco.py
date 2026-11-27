"""Bilanço (T-59) — yüklü mizanın yaprak bakiyelerinden özet bilanço. 1-2 aktif, 3-5 pasif, 6 dönem sonucu özkaynağa. Mizan
1-6'da dengeliyse Aktif == Pasif (+dönem); 7/9 bakiyesi kalmışsa fark görünür (dürüst, uydurulmaz)."""

from uygulama.rapor.bilanco import hesapla


def _h(kod, borc_bak, alacak_bak):
    return {"kod": kod, "borc_bakiyesi": borc_bak, "alacak_bakiyesi": alacak_bak}


def test_bilanco_dengeli():
    # Aktif: 100 Kasa 5.000, 120 Alıcılar 3.000 (borç bak). Pasif: 320 Satıcılar 2.000, 500 Sermaye 3.000 (alacak bak).
    # Dönem: 600 satış 3.000 (alacak) → kâr 3.000. Aktif 8.000 = Pasif (2.000 + 3.000) + dönem 3.000 = 8.000.
    y = [
        _h("100.01", "5000.00", "0.00"),
        _h("120.01.001", "3000.00", "0.00"),
        _h("320.01.001", "0.00", "2000.00"),
        _h("500.01", "0.00", "3000.00"),
        _h("600.01", "0.00", "3000.00"),
    ]
    b = hesapla(y)
    a = {r["anahtar"]: r["tutar"] for r in b["aktif"]}
    p = {r["anahtar"]: r["tutar"] for r in b["pasif"]}
    assert a["donen_varliklar"] == "8000.00"   # 100 + 120
    assert a["duran_varliklar"] == "0.00"
    assert p["kisa_vadeli_yk"] == "2000.00"    # 320
    assert p["ozkaynaklar"] == "3000.00"       # 500
    assert p["donem_sonucu"] == "3000.00"      # 600 kâr özkaynağa
    assert b["toplam_aktif"] == "8000.00"
    assert b["toplam_pasif"] == "8000.00"
    assert b["dengeli"] is True
    assert b["fark"] == "0.00"


def test_bilanco_7xx_kalinti_dengesiz():
    # 770 (maliyet, 7xx) bakiyesi aktif/pasif kovasına girmez → denge farkı görünür (fail-closed dürüstlük)
    b = hesapla([_h("100.01", "1000.00", "0.00"), _h("770.01", "500.00", "0.00")])
    assert b["dengeli"] is False
    assert b["fark"] == "1000.00"
