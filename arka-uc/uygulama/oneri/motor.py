"""
Motor — bir belgeden (T-4 Fatura JSON) kayıt önerisi üretir: borç/alacak satırları, güven, nedenler, kontroller.

Katmanlar (K-7): 1) değişmez kontroller (borç = alacak, belge doğrulaması, mükerrer, dönem, tarih); 2) öğrenen kural (etkin olan
uygulanır, gölgedeki kaydedilir); kural yoksa satıcının geçmiş defterdeki baskın alış hesabı (T-22, hesap_gecmisi.py); o da yoksa
kalem kelimesi → kategori → mükellefin planından hesap; kelime de yoksa NACE'ye göre varsayılan (ticaret: ticari mal; değilse
gider). T-28 (sektor verilirse; bayrak SEKTOR_SINIFLANDIRMA): kalem mükellefin faaliyet konusundaysa kelimeden önce mal, tanınmayan
kalemde imalat 150, hizmet 740 (sektor.py). T-29 (sabit kıymet sınırları verilirse; bayrak SABIT_KIYMET): demirbaş / taşıt / makine
kalemi sabit_kiymet.py ile değerlendirilir, sabit kıymet önerisi en çok orta güven. Nedenler kodludur (ekran sözlükten yazar); her nedenin güvene etkisi görünür. İade türleri ve dövizli faturalar v1'de öneri
almaz (uygulanamaz: insana düşer). Tutarlar Decimal; satırlar kuruşa tam dağıtılır; tutarlar belge toplamlarından gelir (vergiler
hariç, vergi alt toplamları, tevkifat, yuvarlama, ödenecek).
"""

from __future__ import annotations

from collections.abc import Mapping
from datetime import date
from decimal import Decimal

from . import cari_bulucu, doviz, iade, plan_secici, sabit_kiymet, tevkifat, tevkifat_oneri, vergiler
from .cari_kodu import kod_belirsizligi
from .etki import ETKI
from .kontroller import kontroller as _kontroller_uret
from .hesap_gecmisi import HesapGecmisi
from .kurallar import Kural, kural_sec
from .metin import KATEGORILER, kategori
from .model import Neden, Oneri, Satir, dagit, seviye
from .plan_secici import Plan, Secim
from .sektor import Sektor

TABAN_GUVEN = Decimal("0.95")
TICARET_NACE = ("45", "46", "47")
IADE_TURLERI = ("IADE", "TEVKIFATIADE")


def _hesap_nedeni(secim: Secim, kaynak_turu: str, nedenler: list[Neden], **ek: object) -> None:
    ayrinti: dict[str, object] = {"hesap": secim.kod, "ad": secim.ad, **ek}
    kod = {"kural": "hesap_kural", "kelime": "hesap_kelime", "sektor": "hesap_sektor", "sektor_varsayilan": "hesap_sektor_varsayilan"}.get(kaynak_turu,
                                                                                                                                       "hesap_varsayilan")
    nedenler.append(Neden(kod, ETKI[kod], ayrinti))
    if secim.durum in ("ust", "standart"):
        nedenler.append(Neden("hesap_ust", ETKI["hesap_ust"], {"hesap": secim.kod}))


def _ekle(satirlar: list[Satir], secim: Secim, borc: Decimal, alacak: Decimal, aciklama: str) -> None:
    """Aynı hesaba giden tutarlar tek satırda birikir. Sıfır tutarlı satır eklenmez (sıfır tutarlı kalem kayda boş satır açmasın)."""
    if borc == 0 and alacak == 0:
        return
    for s in satirlar:
        if s.hesap_kodu == secim.kod and (s.borc > 0) == (borc > 0) and (s.alacak > 0) == (alacak > 0):
            s.borc += borc
            s.alacak += alacak
            return
    satirlar.append(Satir(secim.kod, secim.ad, borc, alacak, aciklama, secim.yeni))


def _sektor_mali(sektor: Sektor, kalem_adi: str, kat: str | None) -> bool:
    """Kalem mükellefin faaliyet konusunda mı (K-48 b). Demirbaş / taşıt / makine yalnız ticarette: o malı satan firmanın alışı maldır;
    üreten ya da hizmet veren firmanın makinesi sabit kıymet adayıdır (K-49 b)."""
    if kat is None:
        return sektor.kendi_faaliyeti(kalem_adi)
    if kat in plan_secici.DEMIRBAS_KOKLERI and sektor.tip != "ticaret":
        return False
    return sektor.kendi_faaliyeti(kalem_adi, KATEGORILER[kat])


def _kalem_hesabi(plan: Plan | None, kalem_adi: str, nace_kodu: str | None, maliyet: str | None,
                  sektor: Sektor | None = None) -> tuple[Secim, str, str | None]:
    """Kalem için (hesap, kaynak, kategori): [T-28: kalem mükellefin faaliyet konusundaysa mal] → kelime → kategori → plan; kelime yoksa
    NACE'ye göre varsayılan (T-28: imalat 150, hizmet 740)."""
    kat = kategori(kalem_adi)
    if sektor is not None and _sektor_mali(sektor, kalem_adi, kat):  # K-48 b: kendi faaliyet konusu → mal (gider / demirbaş kelimesinden önce)
        return sektor.mal_hesabi(plan), "sektor", kat
    if kat in plan_secici.DEMIRBAS_KOKLERI:
        return plan_secici.yaprak_sec(plan, plan_secici.DEMIRBAS_KOKLERI[kat]), "kelime", kat
    if kat is not None:
        return plan_secici.gider_hesabi(plan, kat, maliyet), "kelime", kat
    ticaret = bool(nace_kodu) and str(nace_kodu).startswith(TICARET_NACE)
    if not ticaret and sektor is not None and sektor.tip in ("imalat", "hizmet"):  # K-48 c: sektörün varsayılanı (ticaret bugünkü gibi 153)
        return sektor.mal_hesabi(plan), "sektor_varsayilan", None
    return (plan_secici.yaprak_sec(plan, "153") if ticaret else plan_secici.gider_hesabi(plan, None, maliyet)), "varsayilan", None


def _gelen(f: dict, plan: Plan | None, kurallar: list[Kural], nace_kodu: str | None, maliyet: str | None,
           satirlar: list[Satir], nedenler: list[Neden], cari: cari_bulucu.CariBilgisi,
           gecmis: HesapGecmisi | None, tablo: tevkifat.TevkifatTablosu | None, sektor: Sektor | None = None,
           sinirlar: Mapping[int, Decimal] | None = None, vergi_ogrenilen: Mapping[str, tevkifat.Ogrenilen] | None = None,
           ) -> tuple[str, Kural | None, Kural | None]:
    t = f["toplamlar"]
    tk = tevkifat_oneri.alis(f, tablo) if tablo is not None else None  # T-26: tevkifatlı alışın tablodan kararı
    kalemler = f["kalemler"]
    vergiler_haric = Decimal(t["vergiler_haric"])
    paylar = dagit(vergiler_haric, [Decimal(k["tutar"]) for k in kalemler]) if kalemler else []
    etkin, golge = kural_sec(kurallar, f["satici"]["kimlik"], "gelen", [k["ad"] for k in kalemler])
    # T-22: cari önce bulunur (satıcının geçmiş alış hesabı cariye bağlı); satırı ve nedeni yine en sona yazılır. Yeni açılacak cari
    # kodunun geçmişi olamaz: plan eskiyse aynı kod defterde başka satıcıya ait olabilir.
    cari_secimi, cari_nedeni, cari_ayrinti = cari_bulucu.bul(plan, "320", f["satici"], cari)
    baskin = gecmis.baskin(cari_secimi.kod) if gecmis is not None and etkin is None and cari_nedeni != "cari_yeni" else None
    kaynak = "yok"
    if etkin is None and tk is not None and tk.matrah is not None:  # T-26: tevkifat koduna özel hesap (kuraldan sonra, geçmişten önce)
        for i, (kalem, pay) in enumerate(zip(kalemler, paylar) if kalemler else [({"ad": f["numara"]}, vergiler_haric)]):
            if tk.kalemler is None or i in tk.kalemler:
                _ekle(satirlar, tk.matrah, pay, Decimal("0.00"), kalem["ad"])
            elif baskin is not None:
                _ekle(satirlar, Secim(baskin.hesap_kodu, baskin.hesap_adi, "eslesti"), pay, Decimal("0.00"), kalem["ad"])
            else:
                _ekle(satirlar, _kalem_hesabi(plan, kalem["ad"], nace_kodu, maliyet, sektor)[0], pay, Decimal("0.00"), kalem["ad"])
        kaynak = "tevkifat"
    elif etkin is not None:
        secim = Secim(etkin.hesap_kodu, etkin.hesap_adi, "eslesti" if plan is not None and plan.var(etkin.hesap_kodu) else "ust")
        _ekle(satirlar, Secim(secim.kod, secim.ad, "eslesti"), vergiler_haric, Decimal("0.00"), f["numara"])
        _hesap_nedeni(Secim(secim.kod, secim.ad, "eslesti"), "kural", nedenler, dogru=etkin.dogru, kelime=etkin.kelime)
        kaynak = "kural"
    elif baskin is not None:  # T-22: satıcının alışları geçmiş defterde çoğunlukla bu hesapta (kalem kelimesinden önce)
        ad = plan.hesaplar[baskin.hesap_kodu].ad if plan is not None and plan.var(baskin.hesap_kodu) else baskin.hesap_adi
        _ekle(satirlar, Secim(baskin.hesap_kodu, ad, "eslesti"), vergiler_haric, Decimal("0.00"), f["numara"])
        kod = "hesap_gecmis" if baskin.guclu else "hesap_gecmis_zayif"
        nedenler.append(Neden(kod, ETKI[kod], {"hesap": baskin.hesap_kodu, "ad": ad, "fis": baskin.fis, "toplam": baskin.toplam}))
        kaynak = "gecmis"
    else:
        kaynaklar: set[str] = set()
        for kalem, pay in zip(kalemler, paylar):
            if pay == 0:  # sıfır tutarlı kalem: satır da neden de üretmez
                continue
            secim, kalem_kaynagi, kat = _kalem_hesabi(plan, kalem["ad"], nace_kodu, maliyet, sektor)
            if sinirlar is not None and kalem_kaynagi == "kelime" and kat in plan_secici.DEMIRBAS_KOKLERI:  # T-29 (K-49)
                d = sabit_kiymet.degerlendir(plan, kalem["ad"], pay, Decimal(str(kalem.get("miktar") or "1")), kat, int(str(f["tarih"])[:4]),
                                             sinirlar, maliyet)
                secim = d.secim
                nedenler.append(Neden(d.neden, ETKI[d.neden], d.ayrinti))
            _ekle(satirlar, secim, pay, Decimal("0.00"), kalem["ad"])
            if (secim.kod, kalem_kaynagi) not in {(n.ayrinti.get("hesap"), n.ayrinti.get("secim_kaynagi")) for n in nedenler}:
                _hesap_nedeni(secim, kalem_kaynagi, nedenler, secim_kaynagi=kalem_kaynagi, kategori=kat or "", kalem=kalem["ad"])
            kaynaklar.add(kalem_kaynagi)
        kaynak = next((k for k in ("sektor", "kelime", "sektor_varsayilan") if k in kaynaklar), "varsayilan")
    diger_vergi = Decimal(t["vergi"]) - Decimal(t["kdv"])
    for secim, tutar, aciklama, kod, ayrinti in vergiler.ayri_satirlar(f, plan, vergi_ogrenilen):  # T-27 ÖİV; T-27 b tür başına öğrenilen
        _ekle(satirlar, secim, tutar, Decimal("0.00"), aciklama)
        nedenler.append(Neden(kod, ETKI[kod], ayrinti))
        diger_vergi -= tutar
    if diger_vergi > 0 and satirlar:
        satirlar[0].borc += diger_vergi
        nedenler.append(Neden("diger_vergi_maliyete", ETKI["diger_vergi_maliyete"], {"tutar": str(diger_vergi), "hesap": satirlar[0].hesap_kodu}))
    yuvarlama = Decimal(t.get("yuvarlama") or "0")
    if yuvarlama != 0 and satirlar:  # ödenecek tutar yuvarlanmış: fark ilk maliyet satırına (eksi de olabilir)
        satirlar[0].borc += yuvarlama
        nedenler.append(Neden("yuvarlama_farki", ETKI["yuvarlama_farki"], {"tutar": str(yuvarlama), "hesap": satirlar[0].hesap_kodu}))
    sorumlu = tk.tevkif_edilen if tk is not None and tk.sorumlu is not None else Decimal("0.00")  # T-26: KDV iki satır
    for v in f["vergiler"]:
        if v["tur_kodu"] == "0015" and Decimal(v["tutar"]) != 0:
            oran = Decimal(v["oran"]) if v.get("oran") is not None else Decimal("0")
            secim = plan_secici.kdv_hesabi(plan, "191", oran)
            ayrilan = sorumlu if tk is not None and tk.sorumlu is not None and tk.kdv_orani == oran and sorumlu <= Decimal(v["tutar"]) else Decimal("0.00")
            _ekle(satirlar, secim, Decimal(v["tutar"]) - ayrilan, Decimal("0.00"), f"KDV %{oran}")
            if ayrilan and tk is not None and tk.sorumlu is not None:
                _ekle(satirlar, tk.sorumlu, ayrilan, Decimal("0.00"), f"KDV %{oran} sorumlu sıfatıyla")
                sorumlu = Decimal("0.00")
            if secim.durum in ("ust", "standart"):
                nedenler.append(Neden("kdv_ust", ETKI["kdv_ust"], {"hesap": secim.kod, "oran": str(oran)}))
    tevkifat_tutari = Decimal(t["tevkifat"])
    if tk is not None and tk.kesintiler:
        for secim, tutar in tk.kesintiler:
            _ekle(satirlar, secim, Decimal("0.00"), tutar, "KDV tevkifatı")
    elif tevkifat_tutari > 0:
        secim = plan_secici.tevkifat_hesabi(plan)
        _ekle(satirlar, secim, Decimal("0.00"), tevkifat_tutari, "KDV tevkifatı")
        nedenler.append(Neden("tevkifat", ETKI["tevkifat"], {"tutar": str(tevkifat_tutari), "hesap": secim.kod}))
    nedenler.extend(Neden(kod, ETKI[kod], ayrinti) for kod, ayrinti in (tk.nedenler if tk is not None else []))
    nedenler.append(Neden(cari_nedeni, ETKI[cari_nedeni], cari_ayrinti))
    _ekle(satirlar, cari_secimi, Decimal("0.00"), Decimal(t["odenecek"]), f["satici"]["unvan"])
    return kaynak, etkin, golge


def _cari(plan: Plan | None, kok: str, taraf: dict, cari: cari_bulucu.CariBilgisi, nedenler: list[Neden]) -> Secim:
    """Karşı tarafın carisi (cari_bulucu.py): onaydan öğrenilen eşleme → geçmiş defter → plandaki ad → yeni."""
    secim, kod, ayrinti = cari_bulucu.bul(plan, kok, taraf, cari)
    nedenler.append(Neden(kod, ETKI[kod], ayrinti))
    return secim


def _giden(f: dict, plan: Plan | None, kurallar: list[Kural], satirlar: list[Satir], nedenler: list[Neden],
           cari: cari_bulucu.CariBilgisi, tablo: tevkifat.TevkifatTablosu | None) -> tuple[str, Kural | None, Kural | None]:
    t = f["toplamlar"]
    tk = tevkifat_oneri.satis(f, tablo) if tablo is not None else None  # T-26: tevkifatlı satışın tablodan kararı
    etkin, golge = kural_sec(kurallar, f["alici"]["kimlik"], "giden", [k["ad"] for k in f["kalemler"]])
    _ekle(satirlar, _cari(plan, "120", f["alici"], cari, nedenler), Decimal(t["odenecek"]), Decimal("0.00"), f["alici"]["unvan"])
    iskonto = Decimal(t["iskonto"])
    if iskonto > 0:
        secim = plan_secici.yaprak_sec(plan, "611")
        _ekle(satirlar, secim, iskonto, Decimal("0.00"), "Satış iskontosu")
        nedenler.append(Neden("satis_iskontosu", ETKI["satis_iskontosu"], {"tutar": str(iskonto), "hesap": secim.kod}))
    kaynak = "varsayilan"
    # 🔴 Satış tutarı belgenin vergiler hariç toplamından (+ ayrıca 611'e yazılan belge iskontosu) gelir ve KDV alt toplamlarının
    # matrahına oranla kuruşa tam dağıtılır; alt toplam matrahı doğrudan yazılmaz. Gerçek satış faturalarında alt toplamın
    # matrahı belge toplamından 1 kuruş şaşabiliyor (15.11.2026 örnek paketi: 119 satış faturasının 7'si bu yüzden dengesizdi).
    kdv_alt_toplamlari = [v for v in f["vergiler"] if v["tur_kodu"] == "0015"]
    satis_paylari = dagit(Decimal(t["vergiler_haric"]) + iskonto, [Decimal(v["matrah"]) for v in kdv_alt_toplamlari])
    for v, satis_tutari in zip(kdv_alt_toplamlari, satis_paylari):
        oran = Decimal(v["oran"]) if v.get("oran") is not None else Decimal("0")
        if etkin is not None:
            satis = Secim(etkin.hesap_kodu, etkin.hesap_adi, "eslesti")
            kaynak = "kural"
        else:
            satis = plan_secici.satis_hesabi(plan, oran)
        tevkifatli = tk is not None and tk.kdv_orani == oran
        if tevkifatli and tk is not None and tk.satis is not None and etkin is None:  # T-26: tevkifatlı kalemler oranın satış kırılımına
            pay_tev, satis_tutari = tevkifat_oneri.kalem_paylari(f, satis_tutari, tk.kalemler, oran)
            _ekle(satirlar, tk.satis, Decimal("0.00"), pay_tev, f"Tevkifatlı satış %{oran}")
        _ekle(satirlar, satis, Decimal("0.00"), satis_tutari, f"Satış %{oran}")
        if satis_tutari and (satis_kodu := plan_secici.satis_nedeni(satis)):  # T-36: üst hesap / oransız yaprak / ikili düzen
            nedenler.append(Neden(satis_kodu, ETKI[satis_kodu], {"hesap": satis.kod, "oran": str(oran)}))
        if Decimal(v["tutar"]) != 0:
            kdv = plan_secici.kdv_hesabi(plan, "391", oran)
            kdv_tutari = Decimal(v["tutar"])
            if tevkifatli and tk is not None and tk.hesaplanan is not None and tk.tevkifata_konu_kdv <= kdv_tutari:
                _ekle(satirlar, tk.hesaplanan, Decimal("0.00"), tk.tevkifata_konu_kdv - tk.tevkif_edilen, f"Hesaplanan KDV %{oran} (tevkifatlı)")
                kdv_tutari -= tk.tevkifata_konu_kdv
            _ekle(satirlar, kdv, Decimal("0.00"), kdv_tutari, f"Hesaplanan KDV %{oran}")
            if kdv.durum in ("ust", "standart"):
                nedenler.append(Neden("kdv_ust", ETKI["kdv_ust"], {"hesap": kdv.kod, "oran": str(oran)}))
    if etkin is not None:
        _hesap_nedeni(Secim(etkin.hesap_kodu, etkin.hesap_adi, "eslesti"), "kural", nedenler, dogru=etkin.dogru, kelime=etkin.kelime)
    yuvarlama = Decimal(t.get("yuvarlama") or "0")
    satis_satirlari = [s for s in satirlar if s.alacak > 0 and not s.hesap_kodu.startswith("391")]
    if yuvarlama != 0 and satis_satirlari:  # ödenecek tutar yuvarlanmış: fark en büyük satış satırına (eksi de olabilir)
        en_buyuk_satis = max(satis_satirlari, key=lambda s: s.alacak)
        en_buyuk_satis.alacak += yuvarlama
        nedenler.append(Neden("yuvarlama_farki", ETKI["yuvarlama_farki"], {"tutar": str(yuvarlama), "hesap": en_buyuk_satis.hesap_kodu}))
    tevkifat_tutari = Decimal(t["tevkifat"])
    if tevkifat_tutari > 0 and not (tk is not None and tk.hesaplanan is not None and any(s.hesap_kodu == tk.hesaplanan.kod for s in satirlar)):
        kdv_satirlari = [s for s in satirlar if s.hesap_kodu.startswith("391") and s.alacak > 0]
        if kdv_satirlari:
            en_buyuk = max(kdv_satirlari, key=lambda s: s.alacak)
            en_buyuk.alacak -= tevkifat_tutari
            nedenler.append(Neden("tevkifat", ETKI["tevkifat"], {"tutar": str(tevkifat_tutari), "hesap": en_buyuk.hesap_kodu}))
    if tk is not None and tk.izleme is not None:  # T-26 (K-46): tevkif edilen KDV'nin izleme çifti
        _ekle(satirlar, tk.izleme[0], tevkifat_tutari, Decimal("0.00"), "Tevkifatlı KDV alacağı")
        _ekle(satirlar, tk.izleme[1], Decimal("0.00"), tevkifat_tutari, "Tevkifattan doğan KDV")
    nedenler.extend(Neden(kod, ETKI[kod], ayrinti) for kod, ayrinti in (tk.nedenler if tk is not None else []))
    return kaynak, etkin, golge


def oneri_uret(f: dict, yon: str, plan: Plan | None, kurallar: list[Kural], nace_kodu: str | None, maliyet: str | None,
               numara_tekrar: bool, bugun: date, cari_eslesmeleri: Mapping[tuple[str, str], tuple[str, str]] | None = None,
               cari_gecmisi: cari_bulucu.CariGecmisi | None = None, hesap_gecmisi: HesapGecmisi | None = None,
               doviz_acik: bool = False, cari_bekleyen: Mapping[tuple[str, str], tuple[str, str]] | None = None,
               tevkifat_acik: bool = False, sektor: Sektor | None = None, sabit_kiymet_sinirlari: Mapping[int, Decimal] | None = None,
               iade_acik: bool = False, cari_banka: Mapping[str, tuple[str, bool]] | None = None,
               tevkifat_ogrenilen: Mapping[tuple[str, str], tevkifat.Ogrenilen] | None = None,
               vergi_ogrenilen: Mapping[str, tevkifat.Ogrenilen] | None = None) -> Oneri:
    """Belge JSON'u (T-4 Fatura.sozluk) + yön + mükellef bilgisi (+ onaylardan öğrenilen cari eşlemeleri T-7, geçmiş defterden
    öğrenilen cariler T-20 ve alış hesapları T-22; doviz_acik ise dövizli belge faturadaki kurla TL'ye çevrilir, T-16; cari_bekleyen:
    onay bekleyen önerilerdeki yeni cariler, T-25; tevkifat_acik ise tevkifatlı belge planın tevkifat tablosuyla, T-26 — öğrenilen kayıtlar
    adların üstüne, T-26 b; vergi_ogrenilen: tür başına öğrenilen KDV dışı vergi hesabı, T-27 b; cari_banka: banka kararlarındaki cariler,
    T-9 c) → öneri. Hiç fırlatmaz; uygulanamayan belge uygulanabilir=False."""
    nedenler: list[Neden] = []
    satirlar: list[Satir] = []
    if yon not in ("gelen", "giden") or (f.get("tur") in IADE_TURLERI and not (iade_acik and f.get("tur") == "IADE")):  # T-23: IADE iade.py'de
        nedenler.append(Neden("iade_v1_yok", ETKI["iade_v1_yok"], {"tur": f.get("tur", "")}))
        return Oneri(False, [], Decimal("0"), "dusuk", "yok", nedenler, [])
    if (f.get("para_birimi") or "TRY") != "TRY":  # T-16 / T-16 b: faturanın (ya da müşavirin girdiği) kuruyla TL'ye (doviz.py)
        sonuc = doviz.oneri_icin(f, doviz_acik)
        nedenler.extend(Neden(kod, ETKI[kod], ayrinti) for kod, ayrinti in sonuc.nedenler)
        if sonuc.fatura is None:
            return Oneri(False, [], Decimal("0"), "dusuk", "yok", nedenler, [])
        f = sonuc.fatura
    if plan is None:
        nedenler.append(Neden("plan_yok", ETKI["plan_yok"]))
    cari = cari_bulucu.CariBilgisi(cari_eslesmeleri or {}, cari_gecmisi, cari_bekleyen or {}, cari_banka or {})
    tablo = tevkifat.tablo_kur(plan, tevkifat_acik, tevkifat_ogrenilen)
    plan = tevkifat.ayrilmis_plan(plan, tablo)  # T-26 b: öğrenilen sorumlu hesap olağan KDV seçiminde dışarıda
    if f.get("tur") == "IADE":
        kaynak, etkin, golge = iade.iade_oneri(f, yon, plan, cari, satirlar, nedenler, ETKI, _ekle), None, None
    elif yon == "gelen":
        kaynak, etkin, golge = _gelen(f, plan, kurallar, nace_kodu, maliyet, satirlar, nedenler, cari, hesap_gecmisi, tablo, sektor,
                                      sabit_kiymet_sinirlari, vergi_ogrenilen)
    else:
        kaynak, etkin, golge = _giden(f, plan, kurallar, satirlar, nedenler, cari, tablo)
    yeni_cari = next((n for n in nedenler if n.kod == "cari_yeni"), None)
    belirsiz = kod_belirsizligi(plan, bugun) if yeni_cari is not None else None
    if yeni_cari is not None and belirsiz is not None:  # T-25: mizan eksik ya da eski — önerilen yeni kod programda dolu olabilir
        nedenler.append(Neden("cari_kodu_belirsiz", ETKI["cari_kodu_belirsiz"], {**belirsiz, "hesap": yeni_cari.ayrinti.get("hesap")}))
    golge_hesap = ""
    if golge is not None and (etkin is None or golge.hesap_kodu != etkin.hesap_kodu):
        golge_hesap = golge.hesap_kodu
        nedenler.append(Neden("kural_golge", ETKI["kural_golge"], {"hesap": golge.hesap_kodu, "dogru": golge.dogru, "yanlis": golge.yanlis}))
    kontroller = _kontroller_uret(ETKI, f, satirlar, plan, numara_tekrar, bugun, nedenler)
    guven = max(Decimal("0.05"), min(Decimal("0.98"), TABAN_GUVEN + sum((n.etki for n in nedenler), Decimal("0")))).quantize(Decimal("0.001"))
    if any(k.sonuc == "hata" for k in kontroller):
        guven = min(guven, Decimal("0.50"))
    if any(n.kod in sabit_kiymet.SABIT_NEDENLERI for n in nedenler):  # K-49 e: sabit kıymet önerisi hiçbir zaman yüksek güvenle gelmez
        guven = min(guven, sabit_kiymet.GUVEN_TAVANI)
    if kaynak == "iade":  # K-30 a: iade kaydı güven orta başlar, onay şart
        guven = min(guven, iade.GUVEN_TAVANI)
    return Oneri(True, satirlar, guven, seviye(guven), kaynak, nedenler, kontroller,
                 kural_id=str(etkin.id) if etkin else None, golge_kural_id=str(golge.id) if golge_hesap else None, golge_hesap=golge_hesap)
