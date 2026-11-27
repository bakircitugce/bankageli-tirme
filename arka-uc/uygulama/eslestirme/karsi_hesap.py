"""
Elle karşı hesap seçimi (T-9 c ikinci kısım (3); K-43 d; bayrak BANKA_KARSI_HESAP) — faturası ve carisi olmayan banka hareketinin
(maaş, ortaklar, kasa, kredi kartı borcu, banka kredisi …) karşı hesabını müşavir planın hesaplarından seçer; seçim öğrenilir
(ogrenme.py). Doğrulama fail-closed: hesap mükellefin planında bir YAPRAK olmalı (mizan; T-24 açıksa defterle tamamlanmış plan); banka
(102) ve cari (120 / 320 — onlar "cari" türüyle, cari listesinden seçilir) olamaz; ad sunucudan. Yeni hesap açılmaz: cari dışındaki
hesap planı müşavirin işidir (hesap programda açılır, mizan yenilenir).
"""

from __future__ import annotations

from ..hatalar import UygulamaHatasi
from ..oneri.plan_secici import Plan
from .ogrenme import CARI_KOKLERI, kok

DISARIDA = ("102", *CARI_KOKLERI)


def dogrula(plan: Plan | None, kod: str) -> tuple[str, str]:
    """Seçilen karşı hesap → (kod, plandaki ad). Mizan yoksa 409 duzen_yok; planda yaprak değilse ya da banka / cariyse 400."""
    if plan is None:
        raise UygulamaHatasi(409, "duzen_yok", "Bu mükellef için henüz mizan yüklenmedi")
    hesap = plan.hesaplar.get(kod.strip())
    if hesap is None or not hesap.yaprak or kok(hesap.kod) in DISARIDA:
        raise UygulamaHatasi(400, "gecersiz_istek", "Karşı hesap planın yaprak hesabı olmalı (banka ve cari dışında)", alan="hesap_kodu")
    return hesap.kod, hesap.ad
