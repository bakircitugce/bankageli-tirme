# Constat arka ucu

Python 3.12 + FastAPI + PostgreSQL. Bütün komutlar `arka-uc/` içinden.

```bash
python -m venv .venv
.venv/Scripts/python -m pip install -r requirements-gelistirme.txt   # Windows; Linux: .venv/bin/python
docker compose -f ../kutu/compose.yaml up -d                           # veritabanı (127.0.0.1:5490)
cp ../.env.example ../.env                                             # bir kez; gerçek değerler .env'de kalır
.venv/Scripts/python -m uygulama.kurulum                               # göçleri uygular (şema)
.venv/Scripts/python -m uvicorn uygulama.ana:uygulama_olustur --factory --port 8190
.venv/Scripts/python -m pytest                                         # testler; gerçek PostgreSQL ister (Docker ya da TEST_VERITABANI_URL)
```

Kurallar `../AGENTS.md`'de. Kısaca: göçler `gocler/NNNN_ad.sql`, uygulanmış göç değişmez; her hata `{kod, mesaj}`;
yeni özellik ayar bayrağının arkasında kapalı başlar; para `Decimal`, asla float; gerçek veri depoya girmez.
