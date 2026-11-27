"""
Z raporunda çok sayfalı PDF (T-21 c, K-40 a) — motor yerine sahte sayfalar (zraporu_fikstur), PDF gerçek (görüntü PDF'i gerçekten
sayfalara çizilir). PDF'in her sayfası ayrı Z raporu olarak okunur, ayrı doğrulanır ve kendi sayfa görüntüsüyle saklanır; yükleme
cevabında sayfa sayfa sonuç. Eskiden yalnız ilk sayfa okunuyor, ötekiler sessizce atlanıyordu.

Kırılırsa: 30 sayfalık taramadan tek Z raporu çıkar ve kimse fark etmez; bir sayfanın okunamaması bütün dosyayı düşürür; aynı PDF iki
kez yüklenince satışlar iki kez yazılır; sayfalar ters sıradaysa kümülatif zincir hiç denetlenmez; müşavir ayrıntıda yanlış sayfanın
görüntüsüne bakarak alan düzeltir.
"""

from __future__ import annotations

import dataclasses
import hashlib
import io

import psycopg
import pytest
from PIL import Image

from efatura_fikstur import MUKELLEF_VKN
from goruntu_fikstur import jpeg_yaz, kayipsiz_pdf_yaz
from mizan_fikstur import mizan_calisma_kitabi
from uygulama.goruntu import satirlar
from uygulama.goruntu import sayfa as goruntu_sayfa
from uygulama.goruntu.motor import GoruntuHatasi
from uygulama.zraporu import tutar
from yardimci import BASLIK, calisan_uygulama
from zraporu_fikstur import Z_SATIRLARI, sahte_sayfa

HAM = {**BASLIK, "Content-Type": "application/octet-stream", "X-Dosya-Adi": "kasim-z.pdf"}
BAYRAKLAR = {"mizan_ice_aktarma": True, "efatura_okuma": True, "kayit_onerisi": True, "onay_kuyrugu": True, "kayit_donemi": True}
# Z no → (kümülatif toplam, kümülatif KDV): her gün 1.301,00 satış, 201,00 KDV (fikstürün değerleri) — zincir tutar
KUMULATIF = {41: ("*122.155,78", "*12.144,67"), 42: ("*123.456,78", "*12.345,67"), 43: ("*124.757,78", "*12.546,67")}


def z_sayfasi(z_no: int, **secenekler: object):  # type: ignore[no-untyped-def]
    """Fikstürün Z raporu, verilen Z no ve ona uyan kümülatiflerle."""
    kum, kdv = KUMULATIF[z_no]
    return sahte_sayfa([(s, kum if s == "KÜM. TOPLAM" else kdv if s == "KÜM. TOPKDV" else g) for s, g in Z_SATIRLARI if not s.startswith("Z NO")]
                       + [(f"Z NO: {z_no:04d}", "")], **secenekler)  # type: ignore[arg-type]


def pdf(*renkler: int) -> bytes:
    """Her sayfası ayrı tonda boş görüntü olan gerçek PDF (sayfalar birbirinden ayırt edilsin)."""
    return kayipsiz_pdf_yaz([Image.new("L", (240, 320), renk) for renk in renkler])


@pytest.fixture
def ortam(bos_veritabani: str, monkeypatch: pytest.MonkeyPatch):
    sayfalar: dict[int, object] = {1: z_sayfasi(41), 2: z_sayfasi(42), 3: z_sayfasi(43)}

    def oku(resim: object, no: int):  # type: ignore[no-untyped-def]
        """Motor yerine: sayfanın sözcükleri sahte, görüntüsü gerçek (gerçek okuma da sayfanın kendi görüntüsünü döndürür)."""
        sonuc = sayfalar[no]
        if isinstance(sonuc, Exception):
            raise sonuc
        return dataclasses.replace(sonuc, resim=resim)  # type: ignore[type-var]

    monkeypatch.setattr(satirlar, "sayfa_okumasi", oku)
    monkeypatch.setattr(tutar.hucre, "hucre_yeniden_oku", lambda *a, **k: "")
    with calisan_uygulama(bos_veritabani, z_raporu_okuma=True, **BAYRAKLAR) as istemci:
        m = istemci.post("/api/mukellefler", json={"unvan": "Örnek Gıda Ltd.", "vkn": MUKELLEF_VKN}, headers=BASLIK).json()["id"]
        assert istemci.post(f"/api/mukellefler/{m}/mizan", content=mizan_calisma_kitabi(),
                            headers={**BASLIK, "Content-Type": "application/octet-stream", "X-Dosya-Adi": "mizan.xlsx"}).status_code == 200
        yield istemci, m, sayfalar


def _yukle(istemci, m: str, veri: bytes):  # type: ignore[no-untyped-def]
    return istemci.post(f"/api/mukellefler/{m}/zraporlari", content=veri, headers=HAM)


def _liste(istemci, m: str) -> list[dict]:
    return istemci.get(f"/api/mukellefler/{m}/zraporlari").json()["z_raporlari"]


def _zincir(z: dict) -> tuple[str, dict] | None:
    """Kümülatif zincir kontrolünün sonucu ve ayrıntısı; kontrol hiç çalışmadıysa (önceki Z yok) None."""
    k = next((k for k in z["kontroller"] if k["kod"] == "kumulatif"), None)
    return (k["sonuc"], k["ayrinti"]) if k else None


def test_her_sayfa_ayri_z_raporu(ortam, bos_veritabani: str):
    istemci, m, _ = ortam
    cevap = _yukle(istemci, m, pdf(250, 235, 220))
    assert cevap.status_code == 200, cevap.text
    govde = cevap.json()
    assert [(s["sayfa"], s["sonuc"], s["durum"]) for s in govde["sayfalar"]] == [(1, "eklendi", "tutarli"), (2, "eklendi", "tutarli"), (3, "eklendi", "tutarli")]
    assert (govde["id"], govde["alanlar"]["z_no"]) == (govde["sayfalar"][0]["id"], "41"), "gövde ilk eklenen Z raporunun ayrıntısıdır (tek dosya düzeni bozulmaz)"
    liste = _liste(istemci, m)
    assert sorted((z["sayfa"], z["sayfa_sayisi"], z["alanlar"]["z_no"], z["durum"], z["dosya_adi"]) for z in liste) == [
        (1, 3, "41", "tutarli", "kasim-z.pdf"), (2, 3, "42", "tutarli", "kasim-z.pdf"), (3, 3, "43", "tutarli", "kasim-z.pdf")]
    assert [z["sayfa"] for z in liste] == [1, 2, 3], "aynı yüklemenin sayfaları listede sayfa sırasıyla"
    # Her Z raporu KENDİ sayfasının görüntüsünü gösterir (PDF'in tamamını ya da ilk sayfayı değil)
    gorseller = [istemci.get(f"/api/mukellefler/{m}/zraporlari/{s['id']}/gorsel") for s in govde["sayfalar"]]
    assert all(g.status_code == 200 and g.headers["content-type"] == "image/jpeg" and g.content[:3] == b"\xff\xd8\xff" for g in gorseller)
    tonlar = [Image.open(io.BytesIO(g.content)).convert("L").getpixel((5, 5)) for g in gorseller]
    assert [abs(t - beklenen) <= 3 for t, beklenen in zip(tonlar, (250, 235, 220), strict=True)] == [True, True, True], tonlar
    # Her tutarlı sayfa belge olur ve önerisi onay kuyruğuna düşer; kümülatif zincir sayfalar arasında denetlenir
    kuyruk = istemci.get("/api/onay/kuyruk").json()["oneriler"]
    assert sorted(o["numara"] for o in kuyruk if o["tur"] == "z_raporu") == ["41", "42", "43"]
    zincir = {z["alanlar"]["z_no"]: _zincir(z) for z in (istemci.get(f"/api/mukellefler/{m}/zraporlari/{s['id']}").json() for s in govde["sayfalar"])}
    assert (zincir["42"], zincir["43"]) == (("gecti", {"onceki_z": "41"}), ("gecti", {"onceki_z": "42"}))
    with psycopg.connect(bos_veritabani) as bag:
        ayrinti = bag.execute("SELECT ayrinti FROM denetim_kaydi WHERE islem = 'z_raporu_yukle'").fetchall()
    assert len(ayrinti) == 1 and (ayrinti[0][0]["sayfa_sayisi"], ayrinti[0][0]["eklenen"], ayrinti[0][0]["mukerrer"]) == (3, 3, 0)


def test_ayni_pdf_ikinci_kez_yazilmaz_eski_yukleme_tamamlanir(ortam, bos_veritabani: str, monkeypatch: pytest.MonkeyPatch):
    istemci, m, _ = ortam
    veri = pdf(250, 235, 220)
    # Eski sürüm gibi: PDF'in yalnız ilk sayfası okunmuş
    asil = goruntu_sayfa.goruntuler
    monkeypatch.setattr(goruntu_sayfa, "goruntuler", lambda icerik: asil(icerik)[:1])
    ilk = _yukle(istemci, m, veri).json()
    assert ilk["alanlar"]["z_no"] == "41" and len(_liste(istemci, m)) == 1
    # Satırı eski sürümün yazdığı hâle getir: parmak izi bütün dosyanınki, görüntü PDF'in kendisi, okumada sayfa bilgisi yok
    with psycopg.connect(bos_veritabani) as bag:
        bag.execute("UPDATE z_raporlari SET parmak_izi = %s, gorsel = %s, gorsel_turu = 'application/pdf', "
                    "okuma = okuma - 'sayfa' - 'sayfa_sayisi' - 'surum'", (hashlib.sha256(veri).hexdigest(), veri))
    assert [(z["sayfa"], z["sayfa_sayisi"]) for z in _liste(istemci, m)] == [(1, 1)], "eski satır sayfa bilgisi olmadan da tek sayfa sayılır"
    monkeypatch.setattr(goruntu_sayfa, "goruntuler", asil)
    # Aynı PDF yeniden yüklenir: ilk sayfa zaten var, atlanan sayfalar eklenir
    tekrar = _yukle(istemci, m, veri)
    assert tekrar.status_code == 200, tekrar.text
    assert [(s["sayfa"], s["sonuc"]) for s in tekrar.json()["sayfalar"]] == [(1, "mukerrer"), (2, "eklendi"), (3, "eklendi")]
    assert tekrar.json()["alanlar"]["z_no"] == "42", "gövde ilk EKLENEN sayfanın ayrıntısı"
    assert sorted(z["alanlar"]["z_no"] for z in _liste(istemci, m)) == ["41", "42", "43"]
    # Üçüncü kez: eklenecek sayfa yok
    ucuncu = _yukle(istemci, m, veri)
    assert (ucuncu.status_code, ucuncu.json()["kod"]) == (409, "z_mukerrer")
    assert len(_liste(istemci, m)) == 3
    with psycopg.connect(bos_veritabani) as bag:  # reddedilen yükleme denetim kaydı yazmaz; kısmi yüklemede sayılar doğru
        kayitlar = [a for (a,) in bag.execute("SELECT ayrinti FROM denetim_kaydi WHERE islem = 'z_raporu_yukle' ORDER BY id").fetchall()]
    assert [(a["sayfa_sayisi"], a["eklenen"], a["mukerrer"], a["durumlar"]["tutarli"]) for a in kayitlar] == [(1, 1, 0, 1), (3, 2, 1, 2)]


def test_bir_sayfa_okunamazsa_otekiler_dusmez(ortam):
    istemci, m, sayfalar = ortam
    sayfalar[2] = GoruntuHatasi("motor_calismadi", "motor yanıt vermedi")
    sayfalar[3] = z_sayfasi(43, degistir={"*200,00": "*209,00"})  # %20 KDV yanlış okunmuş: dağılım çözülmez → eksik
    govde = _yukle(istemci, m, pdf(250, 235, 220)).json()
    assert [(s["sayfa"], s["sonuc"], s["durum"]) for s in govde["sayfalar"]] == [(1, "eklendi", "tutarli"), (2, "eklendi", "eksik"), (3, "eklendi", "eksik")]
    ikinci = istemci.get(f"/api/mukellefler/{m}/zraporlari/{govde['sayfalar'][1]['id']}").json()
    assert (ikinci["okuma"]["hata"], ikinci["alanlar"]["toplam"], ikinci["sayfa"]) == ("motor_calismadi", None, 2), "okunamayan sayfa görüntüsüyle saklanır"
    assert istemci.get(f"/api/mukellefler/{m}/zraporlari/{ikinci['id']}/gorsel").headers["content-type"] == "image/jpeg"
    ucuncu = istemci.get(f"/api/mukellefler/{m}/zraporlari/{govde['sayfalar'][2]['id']}").json()
    assert (ucuncu["okuma"]["hata"], ucuncu["alanlar"]["z_no"], ucuncu["belge_id"]) == (None, "43", None)


def test_ters_sirali_sayfalarda_zincir_ve_ayni_z_iki_sayfada(ortam):
    istemci, m, sayfalar = ortam
    sayfalar.update({1: z_sayfasi(43), 2: z_sayfasi(42), 3: z_sayfasi(41), 4: z_sayfasi(42)})  # ters sıra + Z 42 iki kez taranmış
    govde = _yukle(istemci, m, pdf(250, 235, 220, 205)).json()
    assert [(s["sayfa"], s["durum"]) for s in govde["sayfalar"]] == [(1, "tutarli"), (2, "tutarli"), (3, "tutarli"), (4, "tutmuyor")]
    ayrintilar = {s["sayfa"]: istemci.get(f"/api/mukellefler/{m}/zraporlari/{s['id']}").json() for s in govde["sayfalar"]}
    assert (_zincir(ayrintilar[1]), _zincir(ayrintilar[2])) == (("gecti", {"onceki_z": "42"}), ("gecti", {"onceki_z": "41"})), \
        "sayfalar Z no sırasıyla yerleştirilir: zincir ters taranmış PDF'te de denetlenir"
    assert any(k["kod"] == "mukerrer_z" for k in ayrintilar[4]["kontroller"]) and ayrintilar[4]["belge_id"] is None, "aynı Z ikinci kez belge olmaz"
    assert [z["sayfa"] for z in _liste(istemci, m)] == [1, 2, 3, 4], "liste sayfa sırasıyla (yerleştirme sırası Z no'ya göreydi: 3, 2, 4, 1)"


def test_yonu_duzeltilen_sayfa_dik_saklanir_bos_pdf_reddedilir(ortam, monkeypatch: pytest.MonkeyPatch):
    istemci, m, sayfalar = ortam

    def yan_okundu(resim: Image.Image, no: int):  # type: ignore[no-untyped-def]
        """Gerçek okuma yan taranmış sayfayı döndürüp okur ve döndürülmüş görüntüyü verir (yon.py)."""
        return dataclasses.replace(sayfalar[no], resim=resim.rotate(90, expand=True), aci=90)  # type: ignore[type-var]

    monkeypatch.setattr(satirlar, "sayfa_okumasi", yan_okundu)
    z = _yukle(istemci, m, pdf(250)).json()
    gorsel = Image.open(io.BytesIO(istemci.get(f"/api/mukellefler/{m}/zraporlari/{z['id']}/gorsel").content))
    en, boy = gorsel.size  # sayfa 240 × 320 çizilmişti (PDF çiziminde yükseklik bir piksel yuvarlanabilir)
    assert (boy, abs(en - 320) <= 1, z["okuma"]["aci"]) == (240, True, 90), f"saklanan görüntü okunan (döndürülmüş) görüntüdür: {gorsel.size}"
    bos = _yukle(istemci, m, kayipsiz_pdf_yaz([]))
    assert (bos.status_code, bos.json()["kod"], bos.json()["neden"]) == (400, "z_okunamadi", "dosya"), "sayfasız PDF: açık hata, boş başarı değil"
    # PDF açıcı sayfasız belgeyi kendisi reddediyor; açıcı yine de boş liste dönerse okuyucunun kendi kapısı açık hata verir
    monkeypatch.setattr(goruntu_sayfa, "goruntuler", lambda icerik: [])
    hic = _yukle(istemci, m, pdf(235))
    assert (hic.status_code, hic.json()["kod"], hic.json()["neden"]) == (400, "z_okunamadi", "dosya"), "sayfa çıkmayan dosya: açık hata"


def test_tek_sayfali_pdf_ve_fotograf(ortam):
    istemci, m, sayfalar = ortam
    tek = _yukle(istemci, m, pdf(250)).json()
    assert "sayfalar" not in tek and (tek["sayfa"], tek["sayfa_sayisi"], tek["alanlar"]["z_no"]) == (1, 1, "41")
    assert istemci.get(f"/api/mukellefler/{m}/zraporlari/{tek['id']}/gorsel").headers["content-type"] == "image/jpeg", "PDF sayfası görüntü olarak saklanır (ekranda <img>)"
    sayfalar[1] = z_sayfasi(42)
    foto = jpeg_yaz(Image.new("L", (40, 30), 200))
    f = _yukle(istemci, m, foto).json()
    assert "sayfalar" not in f and f["alanlar"]["z_no"] == "42"
    assert istemci.get(f"/api/mukellefler/{m}/zraporlari/{f['id']}/gorsel").content == foto, "fotoğraf olduğu gibi saklanır"
    assert (_yukle(istemci, m, foto).status_code, _yukle(istemci, m, pdf(250)).json()["kod"]) == (409, "z_mukerrer")
