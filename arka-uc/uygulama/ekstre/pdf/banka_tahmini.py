"""
Tanınmayan PDF'in bankası (T-5 c, K-29) — yalnız SAYIM için: hangi bankanın PDF okuyucusunun önce yazılacağını rakam söylesin.
Okumaya hiçbir etkisi yok; tahmin yanlışsa yalnız sayım şaşar, hiçbir kayıt etkilenmez.

Sıra: ilk sayfadaki ilk bankası bilinen IBAN (hesabın kendi IBAN'ı dökümlerde üst bilgide, hareketlerden önce durur) → ilk sayfanın
üst satırlarında banka adı (mizan/bankalar.py anahtarları) → bilinmiyor (None). Ad yalnız üst satırlarda aranır: hareket
açıklamalarındaki karşı bankalar ("... BANKASI'NA EFT") sayımı başka bankaya yazmasın.
"""

from __future__ import annotations

from ...iban import metinden_ibanlar
from ...mizan.bankalar import bankayi_tahmin
from .metin import Belge

UST_SATIR = 15  # banka adının arandığı ilk sayfa satırı sayısı (üst bilgi)


def tahmin_et(belge: Belge) -> str | None:
    """Bankanın adı (iban.BANKA_KODLARI / bankalar.BANKA_ANAHTARLARI yazımıyla) ya da None."""
    ilk_sayfa = [s for s in belge.akis if s.sayfa == 1]
    for bulgu in metinden_ibanlar("\n".join(s.metin for s in ilk_sayfa)):
        if bulgu.banka:
            return bulgu.banka
    for satir in ilk_sayfa[:UST_SATIR]:
        banka = bankayi_tahmin(satir.metin)
        if banka:
            return banka
    return None
