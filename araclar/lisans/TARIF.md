# Lisans anahtarı tarifi (yalnız Geliştirici için)

Bu dosya Geliştirici'nin kendi bilgisayarında yapacağı işleri adım adım anlatır. Gizli anahtar ve parolası yalnız Geliştirici'de
durur; depoya, sohbete ve hiçbir pakete girmez. Komutlar **depo kökünden** (`Desktop\constat`) ve Windows'un kendi PowerShell
penceresinde çalıştırılır (Başlat → "PowerShell"). Parola yazılırken ekranda görünmez.

## Bir kez: gerçek gizli anahtar ve deneme paketinin izi

1. Depo köküne geç:

   ```powershell
   cd $HOME\Desktop\constat
   ```

2. Gizli anahtarı üret. Parolayı iki kez sorar (en az 12 harf). Parolayı kâğıda yaz, kimseyle paylaşma:

   ```powershell
   .\arka-uc\.venv\Scripts\python.exe araclar\lisans\lisans_araci.py anahtar-olustur "$HOME\constat-lisans\gizli.pem"
   ```

   Ekrana **AÇIK ANAHTAR** satırı çıkar (43 harf). Açık anahtar gizli değildir: paketin yapımına verilir.

3. Müşteri denemelerinin paket izini al (parola sormaz):

   ```powershell
   .\arka-uc\.venv\Scripts\python.exe araclar\lisans\lisans_araci.py paket-izi "$HOME\constat-lisans\gizli.pem" --buro "Tuğçe müşteri denemeleri" --dagitim
   ```

   Ekrana **Paket izi** çıkar (5 harf). İz `constat-lisans` klasöründeki `paket-izleri.json` defterine yazılır. Müşteriye söylenmez.

4. `constat-lisans` klasörünü (içinde `gizli.pem` ve `paket-izleri.json`) bir USB belleğe kopyala. `E:` yerine USB'nin harfini yaz:

   ```powershell
   Copy-Item "$HOME\constat-lisans" "E:\" -Recurse
   ```

   USB'yi ve parolanın yazılı olduğu kâğıdı ayrı yerlerde sakla. Gizli anahtar ya da parola kaybolursa yeni lisans anahtarı
   üretilemez; bütün müşterilere yeni paket gerekir.

5. Açık anahtarı ve paket izini paketi yapacak kişiye ver: paket bu ikisiyle yapılır (`teslim/paketle.py --acik-anahtar … --iz …`).
   Gizli anahtar ve parola verilmez; paketin yapımı onları istemez.

## Her müşteri için: 7 günlük deneme anahtarı (K-77)

Tuğçe müşterinin **kurulum numarasını** ve **büro adını** gönderir. Numarayı ve adı yazıp çalıştır; parolayı sorar:

```powershell
.\arka-uc\.venv\Scripts\python.exe araclar\lisans\lisans_araci.py uret "$HOME\constat-lisans\gizli.pem" --kurulum XXXX-XXXX-XXXX-XXXX-XXXX --buro "Müşterinin büro adı" --gun 7
```

- Önce numaranın hangi paketten geldiğini yazar ("deneme dağıtımı" görünmeli), sonra tarih aralığını ve **tek satırlık anahtarı**.
  Anahtar bugünden 7 gün sonraki günün sonuna kadar geçerlidir; bitişe 3 gün kala müşterinin ekranında uyarı çıkar.
- Anahtarı Tuğçe'ye gönder; müşterinin yöneticisi Lisans ekranına yapıştırır.
- Araç "başka büronun paketi" ya da "defterde yok" derse durur: numarayı yeniden iste. Bilerek üretmek için `--yine-de` (ayrıntı:
  `lisans_araci.py`'nin başındaki açıklama).

Müşteri denemeden sonra devam ederse yeni anahtar: eski anahtarla `yenile` (numara ve büro adı eski anahtardan alınır):

```powershell
.\arka-uc\.venv\Scripts\python.exe araclar\lisans\lisans_araci.py yenile "$HOME\constat-lisans\gizli.pem" "<eski anahtar>" --gun 30
```
