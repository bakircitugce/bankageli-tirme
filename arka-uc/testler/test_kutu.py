"""
Tek komut paketi (T-12 a): üç kural. (1) Gerçek mükellef verisi (veri/gercek) ve gizli bilgi (.env) Docker yapım bağlamına girmez —
.dockerignore kurallarının bu yollara uygulanışıyla sınanır. (2) Paketin adı geliştirme veritabanı kutusunun adından farklıdır — aynı
ad `docker compose up` ile geliştirme veritabanının kutusunu değiştirirdi. (3) İlk açılışta üretilen yönetici şifresi Constat'ın şifre
kuralından geçer — geçmezse kurulum adımı ilk yöneticiyi açmaz, kimse giremez. Kırılırsa: gerçek veri imaja sızar, geliştirme
veritabanı bozulur ya da paket ilk açılışta kullanılamaz.
"""

from __future__ import annotations

import fnmatch
import importlib.util
import re
from pathlib import Path

from kutu_yardimci import KOK, kutu_modulu
from uygulama import sifre


def _disarida_mi(yol: str) -> bool:
    """Docker'ın .dockerignore kuralı (sadeleştirilmiş): satır yolu ya da üst klasörünü tutarsa dışarıda; '!' ile başlayan geri alır."""
    disarida = False
    for satir in (KOK / ".dockerignore").read_text(encoding="utf-8").splitlines():
        desen = satir.strip()
        if not desen or desen.startswith("#"):
            continue
        geri_al = desen.startswith("!")
        desen = desen.lstrip("!").rstrip("/")
        parcalar = yol.split("/")
        if any(fnmatch.fnmatch("/".join(parcalar[:i]), desen) for i in range(1, len(parcalar) + 1)):
            disarida = not geri_al
    return disarida


def test_gercek_veri_ve_gizli_bilgi_yapim_baglamina_girmez():
    for yol in ("veri/gercek/mizan.xlsx", "veri/gercek/tugce-ornek-paket/paket.zip", ".env", ".env.yerel", "arayuz/node_modules/x/index.js",
                "arka-uc/.venv/Scripts/python.exe"):
        assert _disarida_mi(yol), f"{yol} yapım bağlamına giriyor"
    for yol in ("arka-uc/uygulama/ana.py", "arka-uc/gocler/0001_kurulum.sql", "veri/referans/nace.xlsx", "kutu/baslat.py", ".env.example"):
        assert not _disarida_mi(yol), f"{yol} paket için gerekli ama dışarıda kalıyor"


def _ad(dosya: Path) -> str:
    eslesme = re.search(r"^name:\s*(\S+)", dosya.read_text(encoding="utf-8"), re.M)
    assert eslesme, f"{dosya} içinde kutu adı (name:) yok"
    return eslesme.group(1)


def test_paket_adi_gelistirme_veritabaniyla_cakismaz():
    assert _ad(KOK / "compose.yaml") != _ad(KOK / "kutu" / "compose.yaml")


def test_uretilen_ilk_sifre_sifre_kuralindan_gecer():
    tanim = importlib.util.spec_from_file_location("kutu_sirlar", KOK / "kutu" / "sirlar.py")
    assert tanim and tanim.loader
    sirlar = importlib.util.module_from_spec(tanim)
    tanim.loader.exec_module(sirlar)
    for _ in range(200):
        uretilen = sirlar.uret(14)
        assert len(uretilen) == 14 and sifre.zayiflik(uretilen, "yonetici") is None, "üretilen şifre kuraldan geçmedi"


# --- T-12 b: sınırlı hesap ve ayrı sır birimi ---------------------------------------------------------------------------------------
# Kurallar: (4) süper şifre ile uygulama sırları ayrı birimde üretilir, yeniden çalıştırma şifreyi değiştirmez, eski düzendeki ilk
# yönetici şifresi aynı değerle yeni birime taşınır (giriş bozulmaz); (5) arka uç kutusuna süper şifrenin birimi bağlanmaz ve kurulum
# hizmeti başarıyla bitmeden açılmaz; (6) arka uç açılışı sınırlı hesabı zorunlu kılar (ortamdan kapatılamaz), süper adresi ve ilk
# şifreyi sunucunun ortamına geçirmez; (7) kurulumun bir adımı başarısızsa çıkış kodu sıfır değildir. Kırılırsa: ele geçirilen uygulama
# yalıtımı atlayan hesaba ulaşır, paket sessizce süper hesapla çalışır ya da yarım kurulumla açılır.


def test_sirlar_iki_birimde_uretilir_degismez_eski_duzen_tasinir(tmp_path: Path):
    sirlar = kutu_modulu("sirlar")
    super_birim, uygulama_birim = tmp_path / "sirlar", tmp_path / "uygulama-sirri"
    super_birim.mkdir()
    uygulama_birim.mkdir()
    sirlar.hazirla(super_birim, uygulama_birim)
    assert sorted(p.name for p in super_birim.iterdir()) == ["db_sifresi"], "süper şifrenin biriminde başka sır yok"
    assert sorted(p.name for p in uygulama_birim.iterdir()) == ["uygulama_sifresi", "yonetici_sifresi"]
    ilk = {p.name: p.read_text(encoding="utf-8") for p in [*super_birim.iterdir(), *uygulama_birim.iterdir()]}
    assert (len(ilk["db_sifresi"]), len(ilk["uygulama_sifresi"]), len(ilk["yonetici_sifresi"])) == (32, 32, 14)
    assert ilk["db_sifresi"] != ilk["uygulama_sifresi"]
    sirlar.hazirla(super_birim, uygulama_birim)
    assert {p.name: p.read_text(encoding="utf-8") for p in [*super_birim.iterdir(), *uygulama_birim.iterdir()]} == ilk, "yeniden çalıştırma şifreyi değiştirmez"

    eski_super, eski_uygulama = tmp_path / "eski-sirlar", tmp_path / "eski-uygulama"
    eski_super.mkdir()
    eski_uygulama.mkdir()
    (eski_super / "db_sifresi").write_text("EskiVeritabaniSifresi1", encoding="utf-8")
    (eski_super / "yonetici_sifresi").write_text("EskiYonetici1\n", encoding="utf-8")  # T-12 a düzeni
    sirlar.hazirla(eski_super, eski_uygulama)
    assert (eski_uygulama / "yonetici_sifresi").read_text(encoding="utf-8") == "EskiYonetici1", "ilk şifre aynı değerle taşınır"
    assert sorted(p.name for p in eski_super.iterdir()) == ["db_sifresi"]
    assert (eski_super / "db_sifresi").read_text(encoding="utf-8") == "EskiVeritabaniSifresi1", "veritabanı şifresi değişmez (veri açılmaz olurdu)"


def _hizmet(ad: str) -> str:
    """compose.yaml'da hizmetin bloğu (girintiye göre; YAML kitaplığı gerekmez)."""
    satirlar = (KOK / "compose.yaml").read_text(encoding="utf-8").splitlines()
    bas = satirlar.index(f"  {ad}:")
    son = next((i for i in range(bas + 1, len(satirlar)) if satirlar[i].strip() and not satirlar[i].startswith("   ")), len(satirlar))
    return "\n".join(satirlar[bas:son])


def test_arka_uca_super_sifre_baglanmaz_kurulum_bitmeden_acilmaz():
    arka_uc, kurulum = _hizmet("arka-uc"), _hizmet("kurulum")
    assert "sirlar:/sirlar" not in arka_uc, "arka uç kutusu veritabanının süper şifresini görmemeli"
    assert "- uygulama-sirri:/uygulama-sirri:ro" in arka_uc
    assert re.search(r"kurulum:\s*\n\s*condition: service_completed_successfully", arka_uc), "kurulum başarısızsa arka uç açılmaz"
    assert "- sirlar:/sirlar:ro" in kurulum and "- uygulama-sirri:/uygulama-sirri:ro" in kurulum
    assert "SINIRLI_HESAP_ZORUNLU" not in arka_uc, "zorunluluk ortamdan değil açılış betiğinden gelir (kapatılamaz)"


def test_arka_uc_acilisi_sinirli_hesabi_zorunlu_kilar_sirlari_sunucuya_gecirmez(monkeypatch):  # type: ignore[no-untyped-def]
    import os  # noqa: PLC0415

    baslat = kutu_modulu("baslat")
    ortam = {"VERITABANI_GOC_URL": "postgresql://constat:SuperSifre@db:5432/constat", "SINIRLI_HESAP_ZORUNLU": "false", "ILK_YONETICI_SIFRE": ""}
    monkeypatch.setattr(os, "environ", ortam)
    monkeypatch.setattr(baslat.adresler, "uygulama_adresi", lambda: "postgresql://constat_uygulama:UygulamaSifresi@db:5432/constat")
    monkeypatch.setattr(baslat.adresler, "ilk_yonetici_sifresi", lambda: "IlkSifre2026")
    olaylar: list[tuple[str, dict[str, str]]] = []
    monkeypatch.setattr(baslat.subprocess, "run", lambda komut, env: olaylar.append(("giris_bilgisi", dict(env))))
    monkeypatch.setattr(os, "execv", lambda program, komut: olaylar.append(("sunucu", dict(os.environ))))
    baslat.main()
    (ad1, bilgi_ortami), (ad2, sunucu_ortami) = olaylar
    assert (ad1, ad2) == ("giris_bilgisi", "sunucu")
    assert bilgi_ortami["ILK_YONETICI_SIFRE"] == "IlkSifre2026"
    assert sunucu_ortami == {"VERITABANI_URL": "postgresql://constat_uygulama:UygulamaSifresi@db:5432/constat", "SINIRLI_HESAP_ZORUNLU": "true"}, \
        "sunucunun ortamında süper adres ve ilk şifre yok; zorunluluk ortamdan kapatılamaz"


def test_kurulum_adimi_basarisizsa_cikis_kodu_sifir_degil(monkeypatch):  # type: ignore[no-untyped-def]
    import os  # noqa: PLC0415
    from types import SimpleNamespace  # noqa: PLC0415

    import pytest  # noqa: PLC0415

    kurulum = kutu_modulu("kurulum")
    ortam: dict[str, str] = {}
    monkeypatch.setattr(os, "environ", ortam)
    monkeypatch.setattr(kurulum.adresler, "goc_adresi", lambda: "postgresql://constat:SuperSifre@db:5432/constat")
    monkeypatch.setattr(kurulum.adresler, "uygulama_adresi", lambda: "postgresql://constat_uygulama:UygulamaSifresi@db:5432/constat")
    monkeypatch.setattr(kurulum.adresler, "ilk_yonetici_sifresi", lambda: "IlkSifre2026")
    monkeypatch.setattr(kurulum, "bekleyen_gocler", lambda: None)  # ilk kurulum: yedek adımı yok
    monkeypatch.setattr(kurulum.subprocess, "run", lambda komut: SimpleNamespace(returncode=1))
    with pytest.raises(SystemExit) as cikis:
        kurulum.main()
    assert "başarısız" in str(cikis.value.code) and cikis.value.code != 0
    assert ortam["VERITABANI_GOC_URL"].startswith("postgresql://constat:") and ortam["VERITABANI_URL"].startswith("postgresql://constat_uygulama:")


# --- T-12 b: yedek -----------------------------------------------------------------------------------------------------------------
# Kurallar: (8) yedekler ne depoya ne Docker yapım bağlamına girer (bütün mükellef verisini taşırlar); (9) yedek aracı `docker compose
# up` ile kendiliğinden başlamaz, yedekler kutunun dışındaki klasöre yazılır (`down -v` silmesin) ve arka uç kutusu o klasörü görmez;
# (10) güncellemede bekleyen göç varsa ÖNCE yedek alınır; yedek ya da prova tutmazsa göç hiç çalıştırılmaz. Kırılırsa: yedek imaja ya da
# GitHub'a sızar; güncelleme veriyi yedeksiz değiştirir ya da bozuk göç canlı veriye uygulanır.


def test_kutular_salt_okunur_yazilan_yer_yalniz_birimler_ve_bellek():
    """T-43 (K-74): program çalışırken kutunun dosyaları değiştirilemez (teslim paketinde ayrıca mühür). Kırılırsa: çalışan pakette
    betik ya da kitaplık yerinde değiştirilebilir; yedek ya da OCR yazamayıp düşer (yazılan yerler birim ve /tmp olmalı)."""
    satirlar = (KOK / "compose.yaml").read_text(encoding="utf-8").splitlines()
    bas = satirlar.index("x-arka-uc-imaji: &arka-uc-imaji")
    son = next(i for i in range(bas + 1, len(satirlar)) if satirlar[i] and not satirlar[i].startswith(" "))
    imaj = "\n".join(satirlar[bas:son])
    assert "read_only: true" in imaj and re.search(r"tmpfs:\s*\n\s*- /tmp", imaj), "arka uç imajının bütün hizmetleri salt okunur"
    for ad in ("sirlar", "kurulum", "yedek", "yedekci", "arka-uc"):
        assert "<<: *arka-uc-imaji" in _hizmet(ad), f"{ad} salt okunur imaj ayarını almıyor"
    kapi = _hizmet("kapi")
    assert "read_only: true" in kapi and all(f"- {yol}" in kapi for yol in ("/var/cache/nginx", "/run", "/tmp")), "ekran kutusu"
    assert "read_only" not in _hizmet("db"), "veritabanı kendi verisini yazar (birim)"


def test_yedekler_depoya_ve_yapim_baglamina_girmez():
    assert _disarida_mi("yedekler/constat-yedek-20261119-010203.zip"), "yedek Docker yapım bağlamına giriyor"
    assert "yedekler/" in (KOK / ".gitignore").read_text(encoding="utf-8").splitlines(), "yedek depoya girebilir"


def test_yedek_araci_kendiliginden_baslamaz_yedekler_kutunun_disinda():
    yedek = _hizmet("yedek")
    assert 'profiles: ["araclar"]' in yedek, "docker compose up yedek aracını başlatmamalı"
    assert "- ./yedekler:/yedekler" in yedek and "- sirlar:/sirlar:ro" in yedek
    assert "- ./yedekler:/yedekler" in _hizmet("kurulum"), "güncelleme öncesi yedek bilgisayarın klasörüne yazılır"
    assert "yedekler" not in _hizmet("arka-uc"), "arka uç kutusu yedekleri görmez"


def test_guncellemede_once_yedek_alinir_tutmazsa_goc_calismaz(monkeypatch):  # type: ignore[no-untyped-def]
    import os  # noqa: PLC0415
    from types import SimpleNamespace  # noqa: PLC0415

    import pytest  # noqa: PLC0415

    kurulum = kutu_modulu("kurulum")
    monkeypatch.setattr(os, "environ", {})
    monkeypatch.setattr(kurulum.adresler, "goc_adresi", lambda: "postgresql://constat:SuperSifre@db:5432/constat")
    monkeypatch.setattr(kurulum.adresler, "uygulama_adresi", lambda: "postgresql://constat_uygulama:UygulamaSifresi@db:5432/constat")
    monkeypatch.setattr(kurulum.adresler, "ilk_yonetici_sifresi", lambda: "IlkSifre2026")
    monkeypatch.setattr(kurulum, "NACE_LISTESI", [Path("nace.xlsx")])
    komutlar: list[list[str]] = []
    sonuc = {"kod": 0}
    monkeypatch.setattr(kurulum.subprocess, "run", lambda komut: komutlar.append(komut) or SimpleNamespace(returncode=sonuc["kod"]))

    monkeypatch.setattr(kurulum, "bekleyen_gocler", lambda: ["0015_yeni.sql"])
    kurulum.main()
    assert [k[2] for k in komutlar] == ["uygulama.yedek", "uygulama.kurulum", "uygulama.nace.yukleyici"], "yedek göçten ÖNCE"
    assert komutlar[0][3:] == ["al", "--klasor", "/yedekler", "--etiket", "guncelleme-oncesi"]
    assert all(k[1] == "/kutu/calistir.py" for k in komutlar), "T-40: derlenmiş uygulama `python -m` ile çalışmaz; komutlar çalıştırıcıdan"

    komutlar.clear()
    sonuc["kod"] = 1
    with pytest.raises(SystemExit):
        kurulum.main()
    assert [k[2] for k in komutlar] == ["uygulama.yedek"], "yedek ya da prova tutmadıysa göç hiç çalıştırılmaz"

    sonuc["kod"] = 0
    for bekleyen in ([], None):  # şema güncel · ilk kurulum
        komutlar.clear()
        monkeypatch.setattr(kurulum, "bekleyen_gocler", lambda b=bekleyen: b)
        kurulum.main()
        assert [k[2] for k in komutlar] == ["uygulama.kurulum", "uygulama.nace.yukleyici"]

