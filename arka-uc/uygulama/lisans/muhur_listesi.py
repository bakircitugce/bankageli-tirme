"""
Paketin mühürü (T-43, K-74) — mühürlenen klasörlerdeki her dosyanın özeti (muhur.py). Teslim paketinde yapımda yeniden yazılır
(kutu/arka-uc.Dockerfile, mühür aşaması: `muhur.py yaz`) ve derlenmiş koda gömülür. Geliştirmede boş: denetlenmez.
"""

KLASORLER: dict[str, dict[str, str]] = {}
