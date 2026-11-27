"""
Lisans ve yedek (T-31 2. parça): lisans satırı yedeğe girmez. Aynı kurulumda geri yükleme lisansı düşürmez (canlı satır aktarılır: program
yeni anahtarsız açılır). Yedek başka bir kuruluma (yeni bilgisayar) yüklenince eski lisans gelmez: orada anahtar yok, eski anahtar da
"başka kurulum" diye reddedilir.
Kırılırsa: yedek alıp başka bilgisayara yükleyerek lisans kopyalanır ya da aynı bilgisayarda geri yükleme programı kilitler.
"""

from __future__ import annotations

from pathlib import Path

import psycopg

from test_lisans_api import ZORUNLU, _anahtar, _kaydet
from uygulama.yedek.al import yedek_al
from uygulama.yedek.degistir import geri_yukle
from uygulama.yedek.yukle import veritabani_sil
from yardimci import calisan_uygulama, uygulama_adresi


def test_lisans_yedege_girmez_ayni_kurulumda_kalir_baska_kurulumda_gelmez(bos_veritabani: str, tmp_path: Path):
    with calisan_uygulama(bos_veritabani, **ZORUNLU) as istemci:
        kurulum = istemci.get("/api/lisans").json()["kurulum"]
        anahtar = _anahtar(kurulum)
        assert _kaydet(istemci, anahtar).status_code == 200
    dosya, bilgi = yedek_al(bos_veritabani, tmp_path)
    assert "lisans_durumu" not in bilgi.tablolar and "kullanicilar" in bilgi.tablolar, "lisans yedeğe girmez, veri girer"
    eskiler = []
    try:
        _, eski = geri_yukle(bos_veritabani, dosya, uygulama_adresi(bos_veritabani))
        eskiler.append(eski)
        with calisan_uygulama(bos_veritabani, **ZORUNLU) as istemci:
            assert istemci.get("/api/lisans").json()["kurulum"] == kurulum
            assert istemci.get("/api/mukellefler").status_code == 200, "aynı kurulumda geri yükleme lisansı düşürmez"
        with psycopg.connect(bos_veritabani) as bag:  # yeni bilgisayar: yeni kurulum, anahtarsız
            bag.execute("UPDATE lisans_durumu SET kurulum_kimligi = gen_random_uuid(), lisans = '', son_neden = NULL")
        _, eski = geri_yukle(bos_veritabani, dosya, uygulama_adresi(bos_veritabani))
        eskiler.append(eski)
        with calisan_uygulama(bos_veritabani, **ZORUNLU) as istemci:
            yeni = istemci.get("/api/lisans").json()
            assert (yeni["kurulum"] != kurulum, yeni["neden"]) == (True, "lisans_yok"), "yedek başka kuruluma lisans getirmez"
            assert istemci.get("/api/mukellefler").json()["kod"] == "lisans_gecersiz"
            assert _kaydet(istemci, anahtar).json()["neden"] == "baska_kurulum", "eski bilgisayarın anahtarı burada geçmez"
            with psycopg.connect(bos_veritabani) as bag:
                assert bag.execute("SELECT count(*) FROM kullanicilar").fetchone()[0] == 1, "veri yedekten geldi"
    finally:
        for eski in eskiler:
            veritabani_sil(bos_veritabani, eski)
