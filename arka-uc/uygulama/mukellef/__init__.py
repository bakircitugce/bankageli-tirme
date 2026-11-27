"""
Mükellef kartı (T-3) — büronun mükellefleri: kimlik (unvan, VKN/TCKN), NACE etiketi, defter tipi, program; mizandan okunan
düzen ve hesap planı (T-2 ile), araç kartları (binek/ticari; plaka sınıfı söylemez, bir kez sorulur ve hatırlanır).

depo.py (SQL), api.py (kart uçları), mizan_kaydi.py (mizan yükle → çözümle → kaydet). Bütün uçlar yalıtımlı bağlantıyla
çalışır (yalitim.py) ve her yazma denetim kaydına gider (denetim.py).
"""
