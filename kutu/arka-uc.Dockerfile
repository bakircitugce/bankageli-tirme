# Constat arka ucu (T-12 a) — Python 3.12 + FastAPI; bağımlılıklar requirements.txt'te sabit. Yapım bağlamı depo kökü (compose.yaml).
# Aynı imajdan hizmetler (compose.yaml): sirlar (/kutu/sirlar.py) · kurulum (/kutu/kurulum.py: göçler, büro, ilk yönetici, sınırlı
# uygulama hesabı, NACE listesi) · arka uç (/kutu/baslat.py: giriş bilgisi + sunucu, sınırlı hesapla) · yedek · yedekci. Kök olmayan
# kullanıcıyla çalışır.
# Beş aşama (T-18, T-40, T-43): sistem (sistem programları + Python bağımlılıkları; kaynak kod yok) · muhur (teslim paketinde paketin
# dosyalarının özetleri) · derleme (uygulama makine koduna, mühür içinde; derleyici yalnız burada) · deneme (sistem + derlenmiş uygulama
# + testler: kutuda test, --target deneme) · calisma (paket; compose bunu yapar).
# 🔴 T-40 (K-71): pakete ve deneme kutusuna uygulamanın okunur kaynak kodu (.py) GİRMEZ. Kaynak yalnız derleme aşamasında durur; oradan
# yalnız derlenmiş tek modül (uygulama.cpython-312-…so) alınır. Testler de bu derlenmiş modülle koşar: paket neyse o sınanır.
FROM python:3.12.8-slim-bookworm AS sistem

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

# Görüntüden okuma motoru (T-18): Tesseract + Türkçe, İngilizce (rakam hücresi) ve yön (osd) modelleri; bilgisayarın içinde, internetsiz.
# Müşteriye ayrıca program kurdurulmaz (K-22). Sürümler sabit (Debian bookworm): Debian sürümü değiştirirse yapım AÇIK hata verir
# ("Version … was not found") — sessizce başka sürüm gelmez; yükseltme ayrı iş, kutuda testle (AGENTS.md §4).
RUN apt-get update \
    && apt-get install -y --no-install-recommends tesseract-ocr=5.3.0-2 tesseract-ocr-tur=1:4.1.0-2 tesseract-ocr-eng=1:4.1.0-2 \
       tesseract-ocr-osd=1:4.1.0-2 \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /uygulama
COPY arka-uc/requirements.txt ./requirements.txt
RUN pip install -r requirements.txt

# /sirlar ve /uygulama-sirri: rastgele üretilen şifrelerin birimleri (sirlar.py yazar; T-12 b: süper şifre ayrı birimde, arka uca
# bağlanmaz); sahibi uygulama kullanıcısı ki birimler ilk bağlandığında ona geçsin
RUN useradd --system --uid 10001 --home-dir /uygulama constat \
    && mkdir -p /sirlar /uygulama-sirri && chown constat:constat /sirlar /uygulama-sirri

# Mühür (T-43, K-74): teslim paketinde (LISANS_ACIK_ANAHTAR verildiyse) calisma aşamasındaki dosyalarla AYNI dosyalar AYNI yerlerde
# özetlenir — sistem aşamasının Python'u ve kitaplıkları (calisma da bunun üstüne kurulur, başka bir şey kurmaz), kutu betikleri, göçler,
# referans listesi; liste derlemeden önce koda gömülür (uygulama/lisans/muhur_listesi.py) ve program açılırken, kurulum adımında
# denetlenir. Geliştirme paketinde liste boş kalır (denetlenmez): boş liste değişmediği için betik değişince derleme önbelleği bozulmaz.
# 🔴 calisma aşamasına mühürlenen yerlere dosya ekleyen ya da değiştiren bir adım konursa teslim paketi açılmaz: listeyi burada da ekle.
FROM sistem AS muhur
COPY arka-uc/gocler /uygulama/gocler
COPY veri/referans /veri/referans
COPY kutu/adresler.py kutu/baslat.py kutu/calistir.py kutu/kurulum.py kutu/sirlar.py kutu/giris_bilgisi.py kutu/yedek.py kutu/yedekci.py /kutu/
COPY arka-uc/uygulama/lisans/muhur.py /muhur-araci/muhur.py
COPY arka-uc/uygulama/lisans/muhur_listesi.py /muhur-araci/bos_liste.py
ARG LISANS_ACIK_ANAHTAR=""
RUN mkdir /muhur-cikti && if [ -n "$LISANS_ACIK_ANAHTAR" ]; then \
      python /muhur-araci/muhur.py yaz /muhur-cikti/muhur_listesi.py /kutu /uygulama/gocler /veri/referans /usr/local/lib/python3.12 \
        /usr/local/bin; \
    else cp /muhur-araci/bos_liste.py /muhur-cikti/muhur_listesi.py; fi

# Derleme (T-40, K-71): uygulama paketi Nuitka ile tek makine kodu modülüne derlenir (--mode=package: bütün alt modüller içinde).
# Belge metinleri (docstring) derlenmiş modüle girmez (no_docstrings: uygulama onları kullanmıyor — API belgesi kapalı); assert'ler kalır
# (kontroldür). Derleyici (gcc) ve Nuitka yalnız bu aşamada; sürümler sabit.
# T-31 2. parça lisans: teslim paketi Geliştirici'nin açık anahtarıyla ve büroya özel gizli paket iziyle yapılır (--build-arg
# LISANS_ACIK_ANAHTAR=… --build-arg PAKET_IZI=…; iz lisans aracından: `paket-izi`, aynı büronun güncellemesi aynı izle — T-41) — o
# pakette lisans HER ZAMAN zorunludur, ortamla kapatılamaz, kurulum numarası izi örtülü taşır (uygulama/lisans/paket.py yeniden
# yazılır; anahtar bozuksa ya da iz yoksa / geçersizse yapım AÇIK hata verir). 🔴 paket.py derlemeden ÖNCE yazılır; derleme denetimi
# lisansın ve izin derlenmiş modülde gerçekten gömülü olduğunu ayrıca sınar. İkisi de verilmezse geliştirme paketidir: lisans yalnız
# LISANS_ZORUNLU ile denenir. Açık anahtar gizli değil; gizli anahtar imaja girmez. Yapım argümanları yalnız bu aşamanın geçmişinde
# kalır: pakete (calisma) bu aşamadan yalnız derlenmiş modül geçer.
FROM sistem AS derleme
RUN apt-get update \
    && apt-get install -y --no-install-recommends gcc=4:12.2.0-3 libc6-dev=2.36-9+deb12u14 \
    && rm -rf /var/lib/apt/lists/*
COPY arka-uc/requirements-derleme.txt ./requirements-derleme.txt
RUN pip install -r requirements-derleme.txt
COPY arka-uc/uygulama ./uygulama
ARG LISANS_ACIK_ANAHTAR=""
ARG PAKET_IZI=""
RUN if [ -n "$LISANS_ACIK_ANAHTAR" ] || [ -n "$PAKET_IZI" ]; then python -m uygulama.lisans.paket_yaz "$LISANS_ACIK_ANAHTAR" "$PAKET_IZI"; fi
COPY --from=muhur /muhur-cikti/muhur_listesi.py ./uygulama/lisans/muhur_listesi.py
RUN python -m nuitka --mode=package uygulama --output-dir=/derleme --remove-output --no-pyi-file --lto=no --python-flag=no_docstrings \
    && mkdir /derlenmis && mv /derleme/uygulama.*.so /derlenmis/
COPY kutu/derleme_denetimi.py /derleme/derleme_denetimi.py
RUN python /derleme/derleme_denetimi.py /uygulama /derlenmis "$LISANS_ACIK_ANAHTAR" "$PAKET_IZI"

# Kutuda test (T-18; T-40): bütün testler paketin derlenmiş modülüyle, paketle aynı sistemde koşar. Düzen deponunkiyle aynı (/depo):
# kutu ve compose dosyalarını sınayan testler de koşar. DERLENMIS_KOD: içe aktarılan uygulama derlenmiş değilse koşu hiç başlamaz
# (testler/conftest.py). GORUNTU_MOTORU_ZORUNLU: motor yoksa görüntü testleri atlanmaz, AÇIK hata verir. Test görüntüsü DejaVu Sans Mono
# ile çizilir: yazı tipi motorun bağımlılığıyla pakette de var (fontconfig), testler ona dayandığı için burada sürümüyle açıkça adı konur.
# Kendiliğinden yalnız görüntü testleri koşar (veritabanısız); bütün testler için AGENTS.md §4 (TEST_VERITABANI_URL ile).
FROM sistem AS deneme
RUN apt-get update \
    && apt-get install -y --no-install-recommends fonts-dejavu-core=2.37-6 \
    && rm -rf /var/lib/apt/lists/*
COPY arka-uc/requirements-gelistirme.txt ./requirements-gelistirme.txt
RUN pip install -r requirements-gelistirme.txt
WORKDIR /depo/arka-uc
COPY --from=derleme /derlenmis/ ./
COPY arka-uc/gocler ./gocler
COPY arka-uc/pytest.ini ./pytest.ini
COPY arka-uc/testler ./testler
COPY kutu /depo/kutu
COPY compose.yaml .dockerignore .gitignore /depo/
COPY veri/referans /depo/veri/referans
ENV GORUNTU_MOTORU_ZORUNLU=1 \
    DERLENMIS_KOD=1
USER constat
CMD ["python", "-m", "pytest", "-m", "goruntu_motoru", "-p", "no:cacheprovider"]

# Paket (T-40): uygulama yalnız derlenmiş modül olarak (/uygulama/uygulama.cpython-…so). Kutu betikleri uygulamanın komutlarını
# /kutu/calistir.py ile çağırır (derlenmiş modül `python -m` ile çalışmaz).
FROM sistem AS calisma
COPY --from=derleme /derlenmis/ ./
COPY arka-uc/gocler ./gocler
COPY veri/referans /veri/referans
COPY kutu/adresler.py kutu/baslat.py kutu/calistir.py kutu/kurulum.py kutu/sirlar.py kutu/giris_bilgisi.py kutu/yedek.py kutu/yedekci.py /kutu/
USER constat
EXPOSE 8190
CMD ["python", "/kutu/baslat.py"]
