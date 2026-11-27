"""
Bugün sayfasının yapılacaklar listesi (T-34 deneme), saf kurallar: en çok işi olan mükellef önce, eşitlikte liste sırası; işi olmayan
listeye girmez, sayılır; özelliği kapalı iş türü satırda hiç yer almaz; mizan yok / eski (yüklendiğinden bu yana 35 günden fazla) /
güncel — Türkiye günüyle.
Kırılırsa: Bugün sayfası işi olan mükellefi gizler ya da sırayı karıştırır, kapalı özellik ekrana sızar, eski mizan "güncel" görünür.
"""

from __future__ import annotations

import uuid
from datetime import date, datetime, timedelta, timezone

from uygulama.bugun.yapilacaklar import Acik, liste, mizan_durumu

BUGUN = date(2026, 11, 22)
HEPSI = Acik(onay=True, banka=True, aktarim=True, mizan=True)
GUNCEL = datetime(2026, 11, 20, 9, 0, tzinfo=timezone.utc)


def _m(unvan: str, yuklendi: datetime | None = GUNCEL) -> dict[str, object]:
    return {"id": uuid.uuid4(), "unvan": unvan, "duzen_yuklendi": yuklendi}


def test_en_cok_isi_olan_once_isi_olmayan_sayilir():
    a, b, c, d = _m("A Ltd"), _m("B Ltd"), _m("C Ltd"), _m("D Ltd", None)
    sonuc = liste([a, b, c, d], onay={a["id"]: 1, b["id"]: 2}, banka={b["id"]: 3}, aktarim={a["id"]: 1}, acik=HEPSI, bugun=BUGUN)  # type: ignore[dict-item]
    assert [s["unvan"] for s in sonuc["mukellefler"]] == ["B Ltd", "A Ltd", "D Ltd"]  # type: ignore[index]
    assert sonuc["mukellefler"][0] == {"id": str(b["id"]), "unvan": "B Ltd", "onay": 2, "banka": 3, "aktarim": 0, "mizan": "guncel"}  # type: ignore[index]
    assert sonuc["mukellefler"][2]["mizan"] == "yok", "mizanı olmayan mükellefin yapılacağı: mizan"  # type: ignore[index]
    assert sonuc["isi_olmayan"] == 1


def test_esitlikte_liste_sirasi_korunur():
    a, b, c = _m("Ahmet"), _m("Banu"), _m("Cem")
    sonuc = liste([a, b, c], onay={a["id"]: 1, b["id"]: 1, c["id"]: 1}, banka={}, aktarim={}, acik=HEPSI, bugun=BUGUN)  # type: ignore[dict-item]
    assert [s["unvan"] for s in sonuc["mukellefler"]] == ["Ahmet", "Banu", "Cem"]  # type: ignore[index]


def test_kapali_tur_satirda_yer_almaz():
    a = _m("A Ltd", None)
    yalniz_onay = liste([a], onay={a["id"]: 2}, banka={a["id"]: 9}, aktarim={a["id"]: 9}, acik=Acik(onay=True), bugun=BUGUN)  # type: ignore[dict-item]
    assert yalniz_onay["mukellefler"] == [{"id": str(a["id"]), "unvan": "A Ltd", "onay": 2}], "banka, Luca ve mizan kapalı: alan yok, sayılmaz"
    hicbiri = liste([a], onay={a["id"]: 2}, banka={}, aktarim={}, acik=Acik(), bugun=BUGUN)  # type: ignore[dict-item]
    assert (hicbiri["mukellefler"], hicbiri["isi_olmayan"]) == ([], 1)


def test_mizan_yok_eski_guncel_turkiye_gunuyle():
    assert mizan_durumu(None, BUGUN) == "yok"
    otuz_bes = datetime(2026, 10, 18, 12, 0, tzinfo=timezone.utc)  # Türkiye'de 18.10 → 35 gün: güncel
    assert mizan_durumu(otuz_bes, BUGUN) == "guncel"
    assert mizan_durumu(otuz_bes - timedelta(days=1), BUGUN) == "eski", "36 gün: eski"
    gece = datetime(2026, 10, 17, 21, 30, tzinfo=timezone.utc)  # UTC'de 17.10 ama Türkiye'de 18.10 00:30 → 35 gün
    assert mizan_durumu(gece, BUGUN) == "guncel", "gün Türkiye saatiyle sayılır"
