"""
Çözümleme — okunan mizanı tek bir JSON'a toplar: kimlik, kademeler, toplamlar, düzen, bankalar, POS, giderler, bulgular.

Tutarlar JSON'da metin olarak gider ("1234.56"); float yok (kural 5). Tarihler ISO. Bu gövde T-3'te mükellef kartına
yazılır, ekranda "mükellefin düzeni" olarak gösterilir. T-24 (K-34 b): plan geçmiş defterle tamamlanınca düzen alanları ve düzen
bulguları birleşik plandan yeniden çıkarılır (`birlesik_duzen`); kimlik, toplamlar ve yapı bulguları dosyanın kendisine aittir, kalır.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal

from . import bankalar, bulgular, duzen
from .excel_okuyucu import MizanBelgesi
from .hesap_plani import HesapPlani, kur

# Dosyanın kendisine ait (yapı) bulgular: plan defterle tamamlansa da değişmez (bulgular.plan_bulgulari); ötekiler düzen bulgusudur
YAPI_BULGULARI = frozenset({"mizan_tutmuyor", "toplamlar_tutarsiz", "yalniz_bakiyeli_mizan", "alt_hesaplar_tutmuyor", "bos_hesap", "kisa_ad",
                            "okuma_uyarisi"})


def duzen_cikar(plan: HesapPlani) -> tuple[dict[str, object], list[bulgular.Bulgu]]:
    """Plandan mükellefin düzeni (numaralandırma, cariler, KDV, satış, maliyet, giderler, bankalar, POS) ve düzen bulguları."""
    numaralandirma, b1 = duzen.numaralandirma(plan)
    kdv, b2 = duzen.kdv_duzeni(plan)
    satis, b3 = duzen.satis_duzeni(plan)
    banka_listesi, b4 = bankalar.banka_hesaplari(plan)
    pos, b5 = bankalar.pos_hesaplari(plan)
    alanlar = {"numaralandirma": numaralandirma, "cari_gruplama": duzen.cari_gruplama(plan), "kdv": kdv, "satis": satis,
               "maliyet_secenegi": duzen.maliyet_secenegi(plan), "giderler": duzen.gider_hesaplari(plan), "bankalar": banka_listesi, "pos": pos}
    return alanlar, b1 + b2 + b3 + b4 + b5


def birlesik_duzen(cozum: dict[str, object], plan: HesapPlani, defterden: dict[str, object]) -> dict[str, object]:
    """Mizanın çözümü + birleşik plan (mizan ∪ geçmiş defterden eklenen hesaplar, K-34 b) → yeni çözüm. Her çağrıda baştan
    (tekrarlanabilir): yapı bulguları eski çözümden, düzen alanları ve düzen bulguları birleşik plandan; `defterden` eklenenlerin özeti."""
    alanlar, duzen_bulgulari = duzen_cikar(plan)
    eski = cozum.get("bulgular", [])
    assert isinstance(eski, list)
    yapi = [bulgular.Bulgu(str(b["kod"]), str(b["seviye"]), b.get("hesap"), str(b.get("aciklama", "")), dict(b.get("ayrinti") or {}))
            for b in eski if b.get("kod") in YAPI_BULGULARI]
    hepsi = bulgular.sirala(yapi + duzen_bulgulari)
    yeni = {**cozum, **alanlar, "bulgular": [b.sozluk() for b in hepsi], "bulgu_sayilari": bulgulari_say(hepsi), "defterden": defterden}
    return json_uyumlu(yeni)  # type: ignore[return-value]


def cozumle(belge: MizanBelgesi) -> dict[str, object]:
    plan = kur(belge)
    toplamlar = plan.toplamlar()
    alanlar, duzen_bulgulari = duzen_cikar(plan)
    b0 = bulgular.plan_bulgulari(plan, toplamlar, belge.uyarilar)
    hepsi = bulgular.sirala(b0 + duzen_bulgulari)
    yapraklar = [h for h in plan.hesaplar.values() if h.yaprak]
    govde = {
        "isletme": belge.isletme, "donem": belge.donem, "baslangic": belge.baslangic, "bitis": belge.bitis,
        "sayfa": belge.sayfa, "baslik_satiri": belge.baslik_satiri,
        "kayit_sayisi": len(plan.hesaplar), "yaprak_sayisi": len(yapraklar),
        "para_birimleri": sorted({h.para_birimi for h in yapraklar if h.para_birimi}),
        "kademeler": plan.kademe_sayilari(),
        "toplamlar": toplamlar,
        "siniflar": [{"kod": h.kod, "ad": h.ad, "borc": h.borc, "alacak": h.alacak, "borc_bakiyesi": h.borc_bakiyesi,
                      "alacak_bakiyesi": h.alacak_bakiyesi} for h in plan.siniflar()],
        "hesaplar": [{"kod": h.kod, "ad": h.ad, "yaprak_sayisi": len(plan.yapraklar_altinda(h.kod)) if not h.yaprak else 0,
                      "borc": h.borc, "alacak": h.alacak} for h in plan.hesaplar.values() if h.kademe == "hesap"],
        **alanlar,
        "bulgular": [b.sozluk() for b in hepsi],
        "bulgu_sayilari": bulgulari_say(hepsi),
    }
    return json_uyumlu(govde)


def bulgulari_say(hepsi: list[bulgular.Bulgu]) -> dict[str, int]:
    return bulgular.sayilar(hepsi)


def json_uyumlu(deger: object) -> object:
    """Decimal → metin, tarih → ISO, iç içe yapılar özyinelemeli."""
    if isinstance(deger, Decimal):
        return str(deger)
    if isinstance(deger, date):
        return deger.isoformat()
    if isinstance(deger, dict):
        return {str(k): json_uyumlu(v) for k, v in deger.items()}
    if isinstance(deger, (list, tuple)):
        return [json_uyumlu(v) for v in deger]
    if isinstance(deger, set):
        return sorted(json_uyumlu(v) for v in deger)  # type: ignore[type-var]
    return deger
