"""
Alış hesabı geçmişi uçta (T-22): defter yüklemesi alış izlerini yazar — bayrak ALIS_HESAP_GECMISI kapalıyken de (sonra açılınca defteri
yeniden yüklemek gerekmesin) — ama gövdede ve özette "alis" yalnız bayrak açıkken; motor geçmişe yalnız bayrak açıkken bakar (yeni
faturanın önerisi satıcının geçmiş hesabına gider, öneri sayılarında "gecmis"); aynı defter ikinci kez yüklenince eksik alış izleri
tamamlanır (T-22 öncesi yüklenmiş defter) ve denetim kaydına yazılır, fazlası yazılmaz; örtüşen defterde aynı fiş bir kez sayılır.
Kırılırsa: kapalı özellik öneriyi değiştirir, T-22 öncesi yüklenmiş defterin alışları hiç öğrenilmez ya da aynı fiş iki kez sayılır.
"""

from __future__ import annotations

from dataclasses import replace
from decimal import Decimal

import psycopg
import pytest

from defter_fikstur import ALIS, defter_xlsx
from efatura_fikstur import MUKELLEF_VKN, fatura_xml
from mizan_fikstur import mizan_calisma_kitabi
from yardimci import BASLIK, calisan_uygulama

UC_ALIS = [ALIS, replace(ALIS, tarih="10/09/2026"), replace(ALIS, tarih="17/09/2026")]  # Yıldız Yem → 320.03.001, hep 153.01.001


def _baslik(ad: str) -> dict[str, str]:
    return {**BASLIK, "Content-Type": "application/octet-stream", "X-Dosya-Adi": ad}


def _iz_sayisi(url: str) -> int:
    with psycopg.connect(url) as bag:
        return int(bag.execute("SELECT count(*) FROM alis_izleri").fetchone()[0])  # type: ignore[index]


@pytest.mark.parametrize("acik", [True, False])
def test_bayrak_govde_ve_oneri(bos_veritabani: str, acik: bool):
    with calisan_uygulama(bos_veritabani, mizan_ice_aktarma=True, efatura_okuma=True, kayit_onerisi=True, defter_ice_aktarma=True,
                          alis_hesap_gecmisi=acik) as istemci:
        assert istemci.get("/api/oturum").json()["ozellikler"]["alis_hesap_gecmisi"] is acik
        m = istemci.post("/api/mukellefler", json={"unvan": "Örnek Gıda Ltd.", "vkn": MUKELLEF_VKN}, headers=BASLIK).json()["id"]
        assert istemci.post(f"/api/mukellefler/{m}/mizan", content=mizan_calisma_kitabi(), headers=_baslik("mizan.xlsx")).status_code == 200
        s = istemci.post(f"/api/mukellefler/{m}/defter", content=defter_xlsx(UC_ALIS), headers=_baslik("defter.xlsx")).json()
        ozet = istemci.get(f"/api/mukellefler/{m}/defter/ozet").json()
        assert _iz_sayisi(bos_veritabani) == 3, "izler bayraktan bağımsız yazılır"
        if acik:
            assert s["alis"] == {"fis": 3, "satici": 1, "yeni_fis": 3}
            assert s["ozet"]["alis"] == ozet["alis"] == {"fis": 3, "satici": 1, "hesabi_belli": 1}
        else:
            assert "alis" not in s and "alis" not in s["ozet"] and "alis" not in ozet, "kapalıyken gövdede alan yok"
        yukleme = istemci.post(f"/api/mukellefler/{m}/belgeler", content=fatura_xml(), headers=_baslik("fatura.xml")).json()
        oneri = istemci.get(f"/api/mukellefler/{m}/belgeler/{yukleme['belgeler'][0]['id']}/oneri").json()
        ana = [(x["hesap_kodu"], Decimal(x["borc"])) for x in oneri["satirlar"] if x["hesap_kodu"][:3] not in ("320", "191")]
        sayilar = istemci.get(f"/api/mukellefler/{m}/oneriler/ozet").json()
        if acik:
            assert oneri["kaynak"] == "gecmis" and [k for k, _ in ana] == ["153.01.001"], "satıcının alışları hep ticari mala yazılmış"
            assert "hesap_gecmis" in [n["kod"] for n in oneri["nedenler"]] and sayilar["gecmis"] == 1
        else:
            assert oneri["kaynak"] != "gecmis" and "153.01.001" not in dict(ana), "bayrak kapalıyken motor geçmişe bakmaz"
            assert sayilar["gecmis"] == 0


def test_mukerrer_yukleme_eksik_izleri_tamamlar_ortusen_defter(bos_veritabani: str):
    with calisan_uygulama(bos_veritabani, defter_ice_aktarma=True, alis_hesap_gecmisi=True) as istemci:
        m = istemci.post("/api/mukellefler", json={"unvan": "Örnek Gıda Ltd.", "vkn": MUKELLEF_VKN}, headers=BASLIK).json()["id"]
        assert istemci.post(f"/api/mukellefler/{m}/defter", content=defter_xlsx(UC_ALIS), headers=_baslik("defter.xlsx")).status_code == 200
        with psycopg.connect(bos_veritabani) as bag:  # T-22'den önce yüklenmiş gibi: yükleme var, alış izi yok
            bag.execute("DELETE FROM alis_izleri")
        tekrar = istemci.post(f"/api/mukellefler/{m}/defter", content=defter_xlsx(UC_ALIS), headers=_baslik("defter.xlsx")).json()
        assert (tekrar["mukerrer"], tekrar["yeni_metin"], tekrar["alis"]["yeni_fis"], tekrar["ozet"]["alis"]["fis"]) == (True, 0, 3, 3)
        ucuncu = istemci.post(f"/api/mukellefler/{m}/defter", content=defter_xlsx(UC_ALIS), headers=_baslik("defter.xlsx")).json()
        assert (ucuncu["mukerrer"], ucuncu["alis"]["yeni_fis"], _iz_sayisi(bos_veritabani)) == (True, 0, 3), "fazlası yazılmaz"
        ortusen = [replace(ALIS, tarih="17/09/2026"), replace(ALIS, tarih="24/09/2026")]
        s = istemci.post(f"/api/mukellefler/{m}/defter", content=defter_xlsx(ortusen), headers=_baslik("ekim.xlsx")).json()
        assert (s["mukerrer"], s["alis"], _iz_sayisi(bos_veritabani)) == (False, {"fis": 2, "satici": 1, "yeni_fis": 1}, 4), "aynı fiş bir kez"
        with psycopg.connect(bos_veritabani) as bag:
            islemler = dict(bag.execute("SELECT islem, count(*) FROM denetim_kaydi WHERE islem LIKE 'defter%%' GROUP BY islem").fetchall())
            ayrinti = bag.execute("SELECT ayrinti FROM denetim_kaydi WHERE islem = 'defter_alis_izleri'").fetchone()[0]  # type: ignore[index]
        assert islemler == {"defter_yukle": 2, "defter_alis_izleri": 1}, "yalnız bir şey yazan yükleme kayıt bırakır"
        assert ayrinti["alis"] == {"fis": 3, "satici": 1, "yeni_fis": 3}
