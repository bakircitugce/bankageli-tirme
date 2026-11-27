"""
Uç güvenliği taraması (T-12 b; fikir Tuğçe'nin deposundan): uygulamanın BÜTÜN uçları tek tek dolaşılır — elle liste yok, yeni yazılan
uç kendiliğinden kapsama girer. Her uç ya bilinen açık listededir (sağlık, giriş, çıkış) ya da oturum ister; iki yoldan bakılır:
(1) yapıda — ucun bağımlılık ağacında gecerli_kullanici var, (2) davranışta — çerezsiz gerçek istek 401 oturum_yok alır. Durum
değiştiren her uç (POST / PUT / PATCH / DELETE) oturum açıkken bile kaynak başlığı olmadan 403 kaynak_yok alır. Bütün uçlar /api/
altındadır (koruma ve kapı yalnız onu kapsar). Tanınmayan yol türü (ör. dosya klasörü bağlama) testi kırar: korunup korunmadığı
bilinmeyen yol bilerek eklenir. Açık liste büyürse de test kırılır. T-31: lisans ve sözleşme kapısından geçmeden
(gecerli_kullanici_kapisiz) oturum isteyen uçlar yalnız oturum bilgisi, sözleşmenin ve lisansın kendi uçları; başka her uç kapıdan geçer.
Kırılırsa: yeni yazılan bir uç oturumsuz çalışır (mükellef verisi dışarı açılır) ya da başka bir sitenin formuyla tetiklenir.
"""

from __future__ import annotations

import dataclasses
import re
from collections.abc import Iterator

from fastapi import FastAPI
from fastapi.dependencies.models import Dependant
from fastapi.routing import APIRoute

from uygulama.ayarlar import Ayarlar
from uygulama.oturum import gecerli_kullanici, gecerli_kullanici_kapisiz
from yardimci import BASLIK, calisan_uygulama, giris

ACIK_UCLAR = {("GET", "/api/saglik"), ("POST", "/api/oturum/giris"), ("POST", "/api/oturum/cikis")}
# T-31: oturum ister, lisans ve sözleşme kapısından geçmez (yönetici anahtarı ancak böyle girer, sözleşme ancak böyle okunur)
KAPISIZ_UCLAR = {("GET", "/api/oturum"), ("GET", "/api/sozlesme"), ("POST", "/api/sozlesme/kabul"), ("GET", "/api/lisans"), ("POST", "/api/lisans")}
YAZAN = {"POST", "PUT", "PATCH", "DELETE"}
BILINMEYEN_KIMLIK = "00000000-0000-0000-0000-000000000000"
# Bütün özellik bayrakları açık (uçlar bayraktan bağımsız kayıtlıdır; yine de hiçbiri kapalı kalmasın). Üçü özellik değil:
# çerezin yalnız https'te gitmesi, sınırlı hesap zorunluluğu (yardımcı kendisi açar) ve lisans zorunluluğu (açık anahtar ister; lisans
# uçları zorunluluktan bağımsız kayıtlıdır).
BAYRAKLAR = {a.name: True for a in dataclasses.fields(Ayarlar)
             if a.type == "bool" and a.name not in ("cerez_guvenli", "sinirli_hesap_zorunlu", "lisans_zorunlu")}


def uclar(uyg: FastAPI) -> list[tuple[str, str, Dependant]]:
    """Uygulamanın bütün uçları: (yöntem, yol, bağımlılık ağacı). Tanınmayan yol türünde açık hata (sessizce atlanmaz)."""
    sonuc: list[tuple[str, str, Dependant]] = []
    for yol in uyg.routes:
        if isinstance(yol, APIRoute):
            parcalar = [yol]
        elif hasattr(yol, "effective_route_contexts"):  # eklenen yönlendirici: etkin yollar (önek ve üst bağımlılıklar uygulanmış)
            parcalar = list(yol.effective_route_contexts() if callable(yol.effective_route_contexts) else yol.effective_route_contexts)
        else:
            raise AssertionError(f"tanınmayan yol türü: {type(yol).__name__} — korunup korunmadığı bilinmiyor")
        sonuc += [(yontem, p.path, p.dependant) for p in parcalar for yontem in sorted(p.methods or ())]
    return sorted(sonuc, key=lambda u: (u[1], u[0]))


def _cagrilar(agac: Dependant) -> Iterator[object]:
    yield agac.call
    for alt in agac.dependencies:
        yield from _cagrilar(alt)


def _adres(yol: str) -> str:
    return re.sub(r"\{[^}]+\}", BILINMEYEN_KIMLIK, yol)


def test_her_uc_oturum_ister_her_yazan_uc_kaynak_basligi_ister(bos_veritabani: str):
    with calisan_uygulama(bos_veritabani, giris_yap=False, **BAYRAKLAR) as istemci:
        hepsi = uclar(istemci.app)  # type: ignore[arg-type]
        assert len(hepsi) >= 60, f"tarama boşa dönmesin: {len(hepsi)} uç bulundu"
        assert [(y, yol) for y, yol, _ in hepsi if not yol.startswith("/api/")] == [], "her uç /api/ altında (koruma ve kapı yalnız onu kapsar)"
        assert len({(y, yol) for y, yol, _ in hepsi}) == len(hepsi), "aynı yöntem ve yol iki kez kayıtlı"
        cagrilar = {(y, yol): set(_cagrilar(agac)) for y, yol, agac in hepsi}
        yapida_acik = {u for u, c in cagrilar.items() if gecerli_kullanici not in c and gecerli_kullanici_kapisiz not in c}
        assert yapida_acik == ACIK_UCLAR, "oturum istemeyen uçlar yalnız bilinen açık liste olmalı"
        kapisiz = {u for u, c in cagrilar.items() if gecerli_kullanici not in c and gecerli_kullanici_kapisiz in c}
        assert kapisiz == KAPISIZ_UCLAR, "lisans ve sözleşme kapısından geçmeyen uçlar yalnız oturum bilgisi, sözleşme ve lisans"
        davranista_acik = set()
        for yontem, yol, _ in hepsi:
            cevap = istemci.request(yontem, _adres(yol), headers=BASLIK, json={} if yontem in YAZAN else None)
            if cevap.status_code == 401:
                assert cevap.json()["kod"] == "oturum_yok", (yontem, yol, cevap.text)
            else:
                davranista_acik.add((yontem, yol))
        assert davranista_acik == ACIK_UCLAR, "çerezsiz istekte 401 almayan uçlar yalnız bilinen açık liste olmalı"

        assert giris(istemci).status_code == 200
        yazanlar = [(y, yol) for y, yol, _ in hepsi if y in YAZAN]
        assert len(yazanlar) >= 25 and {y for y, _, _ in hepsi} <= YAZAN | {"GET"}, "bilinmeyen yöntem kaynak korumasının dışında kalır"
        for yontem, yol in yazanlar:
            cevap = istemci.request(yontem, _adres(yol), json={})
            assert (cevap.status_code, cevap.json()["kod"]) == (403, "kaynak_yok"), (yontem, yol, cevap.text)
        assert istemci.get("/api/oturum").status_code == 200, "reddedilen istekler oturumu düşürmedi"


def test_taninmayan_yol_turu_taramayi_kirar():
    """Tarayıcının kendisi sınanır: uç olmayan bir yol (dosya klasörü bağlama gibi) sessizce atlanmaz."""
    from starlette.routing import Mount  # noqa: PLC0415

    uyg = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
    uyg.router.routes.append(Mount("/dosyalar", app=FastAPI()))
    try:
        uclar(uyg)
    except AssertionError as hata:
        assert "tanınmayan yol türü: Mount" in str(hata)
    else:
        raise AssertionError("tanınmayan yol türü sessizce atlandı")
