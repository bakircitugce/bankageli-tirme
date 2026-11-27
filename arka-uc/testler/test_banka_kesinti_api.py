"""
Banka kesintisinin hesabı uçtan uca (T-49; K-82; bayrak BANKA_KESINTI_HESABI): "Eşleştir" kesintiye türüne göre hesap önerir (eşleşmede
cari_kodu / cari_adi), cevapta kaynağa göre sayı (kural 22); müşavir elle banka giderine hesap seçer (yalnız 6 / 7 ile başlayan yaprak),
seçim aynı türdeki sonraki kesintilere önerilir (BSMV de izler); geçmiş defterin aynı türdeki hesabı tablonun önüne geçer; banka fişi
eşleşmenin hesabını yazar, kart borcu 309'a. Bayrak kapalıyken eskisi gibi: hesapsız banka gideri, elle banka giderine hesap verilmez.
Kırılırsa: kesinti hesabı ekranda görünmez ya da müşavirin seçimi unutulur (Tuğçe 23.11), fiş eski 780'e yazar, gider olmayan hesap banka
gideri diye kaydedilir ya da kapalı özellik sessizce çalışır.
"""

from __future__ import annotations

from defter_fikstur import Fis, defter_xlsx
from efatura_fikstur import MUKELLEF_VKN
from ekstre_fikstur import ziraat_gibi_xlsx
from mizan_fikstur import mizan_calisma_kitabi, varsayilan_yapraklar
from yardimci import BASLIK, calisan_uygulama

HAM = {**BASLIK, "Content-Type": "application/octet-stream"}
BAYRAKLAR = {"efatura_okuma": True, "ekstre_okuma": True, "banka_eslestirme": True, "mizan_ice_aktarma": True, "kayit_onerisi": True,
             "onay_kuyrugu": True, "banka_fisi": True, "banka_kesinti_hesabi": True}
EK_HESAPLAR = [("653.01.001", "KOMİSYON GİDERLERİ", "10,00", "0,00"), ("770.05.001", "BANKA MASRAFLARI", "50,00", "0,00"),
               ("780.01.001", "FİNANSMAN GİDERLERİ", "100,00", "0,00"), ("309.01.001", "KREDİ KARTLARI", "0,00", "1.000,00")]
HAREKETLER = [("07.10.2026", "F1", "-5,00", "19.995,00", "EFT UCRETI"), ("07.10.2026", "F2", "-0,25", "19.994,75", "BSMV"),
              ("08.10.2026", "F3", "-1.000,00", "18.994,75", "KREDI KARTI ODEMESI"), ("09.10.2026", "F4", "-2,00", "18.992,75", "HESAP ISLETIM UCRETI"),
              ("09.10.2026", "F5", "-5,00", "18.987,75", "EFT UCRETI 2")]


def _kur(istemci, hareketler=HAREKETLER, devir: str = "20.000,00") -> str:
    m = istemci.post("/api/mukellefler", json={"unvan": "Örnek Gıda Ltd.", "vkn": MUKELLEF_VKN}, headers=BASLIK).json()["id"]
    mizan = mizan_calisma_kitabi([*varsayilan_yapraklar(), *EK_HESAPLAR])
    assert istemci.post(f"/api/mukellefler/{m}/mizan", content=mizan, headers={**HAM, "X-Dosya-Adi": "mizan.xlsx"}).status_code == 200
    ekstre = ziraat_gibi_xlsx(devir=devir, hareketler=hareketler)
    assert istemci.post(f"/api/mukellefler/{m}/ekstreler", content=ekstre, headers={**HAM, "X-Dosya-Adi": "e.xlsx"}).status_code == 200
    return m


def _eslesmeler(istemci, m: str) -> dict[str, dict]:
    return {e["aciklama"]: e for e in istemci.get(f"/api/mukellefler/{m}/eslesmeler").json()["eslesmeler"]}


def test_hesap_onerilir_secim_ogrenilir_bsmv_izler_fis_yazar(bos_veritabani: str):
    with calisan_uygulama(bos_veritabani, **BAYRAKLAR) as istemci:
        m = _kur(istemci)
        ilk = istemci.post(f"/api/mukellefler/{m}/eslestir", headers=BASLIK).json()
        assert ilk["kesinti"] == {"tablodan": 4, "bsmv": 1}, "kural 22: kaynak başına sayı (cevapta ve denetimde)"
        e = _eslesmeler(istemci, m)
        assert {a: (x["tur"], x["cari_kodu"], x["cari_adi"]) for a, x in e.items()} == {
            "EFT UCRETI": ("banka_gideri", "770.05.001", "BANKA MASRAFLARI"), "BSMV": ("banka_gideri", "770.05.001", "BANKA MASRAFLARI"),
            "KREDI KARTI ODEMESI": ("hesap", "309.01.001", "KREDİ KARTLARI"), "HESAP ISLETIM UCRETI": ("banka_gideri", "770.05.001", "BANKA MASRAFLARI"),
            "EFT UCRETI 2": ("banka_gideri", "770.05.001", "BANKA MASRAFLARI")}, \
            "geçmiş yokken Tuğçe'nin tablosu; BSMV masrafının hesabını alır; kart borcu gider değil (309)"
        elle = istemci.post(f"/api/mukellefler/{m}/hareketler/{e['EFT UCRETI']['hareket_id']}/esle",
                            json={"tur": "banka_gideri", "hesap_kodu": "653.01.001"}, headers=BASLIK)
        assert elle.status_code == 200
        assert (elle.json()["cari_kodu"], elle.json()["nedenler"]) == ("653.01.001", [{"kod": "elle", "ayrinti": {"hesap": "653.01.001", "ad": "KOMİSYON GİDERLERİ"}}])
        # 653: eski kuralın (780) seçmeyeceği hesap — fiş eşleşmenin hesabını yazmazsa aşağıdaki fiş denetimi kırmızı olur
        ikinci = istemci.post(f"/api/mukellefler/{m}/eslestir", headers=BASLIK).json()
        assert ikinci["kesinti"] == {"ogrenildi": 1, "onaydan": 2, "tablodan": 1}, "müşavirin seçimi aynı türdeki kesintilere (BSMV de) önerilir"
        e = _eslesmeler(istemci, m)
        assert (e["HESAP ISLETIM UCRETI"]["cari_kodu"], e["BSMV"]["cari_kodu"]) == ("653.01.001", "653.01.001")
        neden = e["HESAP ISLETIM UCRETI"]["nedenler"][1]
        assert (neden["kod"], neden["ayrinti"]["kesinti"]) == ("kesinti_onaydan", "hizmet")
        ayni = e["EFT UCRETI 2"]
        assert (ayni["cari_kodu"], ayni["nedenler"][1]["kod"]) == ("653.01.001", "kesinti_ogrenildi"), \
            "aynı açıklama kalıbı (rakam atılır): banka giderinin kararı açıklama öğrenmesine girer, tür belleğinden önce gelir"
        for aciklama in ("BSMV", "KREDI KARTI ODEMESI", "HESAP ISLETIM UCRETI", "EFT UCRETI 2"):
            assert istemci.post(f"/api/mukellefler/{m}/eslesmeler/{e[aciklama]['id']}/onayla", headers=BASLIK).status_code == 200
        assert istemci.post(f"/api/mukellefler/{m}/banka-fisleri", headers=BASLIK).json()["oneri"] == 3
        fisler = {o["tarih"]: o for o in istemci.get("/api/onay/kuyruk").json()["oneriler"] if o["tur"] == "banka"}
        borclar = {t: sorted((s["hesap_kodu"], s["borc"]) for s in o["satirlar"] if s["borc"] != "0.00") for t, o in fisler.items()}
        assert borclar == {"2026-10-07": [("653.01.001", "0.25"), ("653.01.001", "5.00")], "2026-10-08": [("309.01.001", "1000.00")],
                           "2026-10-09": [("653.01.001", "2.00"), ("653.01.001", "5.00")]}, "banka fişi eşleşmenin hesabını yazar (eski 780 kuralı değil)"


def test_gecmis_defterin_turu_tablonun_onune_gecer(bos_veritabani: str):
    pos = Fis("15/09/2026", [("760.01.005", "POS GİDERLERİ", "B", "12.00", "POS KOMISYON KESINTISI"), ("102.01.001", "ZİRAAT BANKASI", "A", "12.00", "")],
              aciklama="POS KOMISYON KESINTISI")
    with calisan_uygulama(bos_veritabani, **BAYRAKLAR, defter_ice_aktarma=True) as istemci:
        m = _kur(istemci, [("07.10.2026", "F1", "-12,00", "19.988,00", "UYE ISYERI POS KOMISYONU")])
        assert istemci.post(f"/api/mukellefler/{m}/defter", content=defter_xlsx([pos]), headers={**HAM, "X-Dosya-Adi": "d.xlsx"}).status_code == 200
        assert istemci.post(f"/api/mukellefler/{m}/eslestir", headers=BASLIK).json()["kesinti"] == {"defterden": 1}
        e = _eslesmeler(istemci, m)["UYE ISYERI POS KOMISYONU"]
        assert (e["cari_kodu"], e["nedenler"][1]["kod"]) == ("760.01.005", "kesinti_defterden"), \
            "büro POS kesintisini 760'a yazmış (gerçek defterdeki gibi): tablonun 653'ü değil; açıklamalar farklı, tür aynı"


def test_elle_banka_gideri_gider_disi_hesap_reddedilir_hesapsiz_baglanir(bos_veritabani: str):
    with calisan_uygulama(bos_veritabani, **BAYRAKLAR) as istemci:
        m = _kur(istemci)
        istemci.post(f"/api/mukellefler/{m}/eslestir", headers=BASLIK)
        hareket = _eslesmeler(istemci, m)["EFT UCRETI"]["hareket_id"]
        kasa = istemci.post(f"/api/mukellefler/{m}/hareketler/{hareket}/esle", json={"tur": "banka_gideri", "hesap_kodu": "100.01.001"}, headers=BASLIK)
        assert (kasa.status_code, kasa.json()["alan"]) == (400, "hesap_kodu"), "kasa banka gideri değil: Hesap türüyle seçilir"
        satis = istemci.post(f"/api/mukellefler/{m}/hareketler/{hareket}/esle", json={"tur": "banka_gideri", "hesap_kodu": "600.01.001"}, headers=BASLIK)
        assert (satis.status_code, satis.json()["alan"]) == (400, "hesap_kodu"), "satış hesabı 6 ile başlasa da gider değil"
        hesapsiz = istemci.post(f"/api/mukellefler/{m}/hareketler/{hareket}/esle", json={"tur": "banka_gideri"}, headers=BASLIK)
        assert (hesapsiz.status_code, hesapsiz.json()["cari_kodu"]) == (200, ""), "hesap seçmek zorunlu değil (fiş eski kuralla yazar)"


def test_bayrak_kapaliyken_eskisi_gibi(bos_veritabani: str):
    with calisan_uygulama(bos_veritabani, **{**BAYRAKLAR, "banka_kesinti_hesabi": False}) as istemci:
        m = _kur(istemci)
        cevap = istemci.post(f"/api/mukellefler/{m}/eslestir", headers=BASLIK).json()
        assert "kesinti" not in cevap
        e = _eslesmeler(istemci, m)
        assert (e["EFT UCRETI"]["tur"], e["EFT UCRETI"]["cari_kodu"], e["KREDI KARTI ODEMESI"]["tur"]) == ("banka_gideri", "", "yok")
        elle = istemci.post(f"/api/mukellefler/{m}/hareketler/{e['EFT UCRETI']['hareket_id']}/esle",
                            json={"tur": "banka_gideri", "hesap_kodu": "780.01.001"}, headers=BASLIK)
        assert (elle.status_code, elle.json()["alan"]) == (400, "hesap_kodu")
        assert istemci.get("/api/oturum").json()["ozellikler"]["banka_kesinti_hesabi"] is False
