<#
Constat — korumalı paket: kurulum, güncelleme ve onarım (T-42). Paketin klasöründen çalışır: kur.cmd'ye çift tıklayın.
Sırayla: Docker'a bakar (kapalıysa açar) · paketi Docker'a yükler · dosyaları kurulum klasörüne koyar (varsayılan %USERPROFILE%\Constat;
.env ve yedekler klasörüne dokunmaz) · Constat'ı başlatır · hazır olunca ilk giriş bilgisini yazar ve tarayıcıyı açar · eski sürümlerin
imajlarını siler (bir önceki sürüm kalır).
Güncellemede aynı yol: veritabanı değişecekse kurulum adımı önce kendiliğinden yedek alır ve değişikliği verinin kopyasında dener; tutmazsa
veriye dokunulmaz, Constat açılmaz ve neden yazılır.
Bu dosya UTF-8 (BOM'lu) kaydedilir: Windows PowerShell 5.1 BOM'suz dosyada Türkçe harfleri bozar.
#>
param(
    [string]$Klasor = (Join-Path $env:USERPROFILE 'Constat'),
    [switch]$TarayiciyiAcma
)

# Docker'ın hata çıktısı Windows PowerShell 5.1'de "Stop" ile betiği keserdi: her komutun sonucu $LASTEXITCODE ile denetlenir.
$ErrorActionPreference = 'Continue'
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
$Proje = 'constat-paket'
$Adres = 'http://localhost:5290'
$Paket = $PSScriptRoot
$Dosyalar = 'compose.yaml', 'kur.cmd', 'kur.ps1', 'README.md', 'LICENSE', 'UCUNCU-TARAF-LISANSLARI.txt', 'surum.txt'

function Yaz([string]$Metin, [string]$Renk = 'Gray') { Write-Host $Metin -ForegroundColor $Renk }
function Dur([string]$Metin) {
    Write-Host ''
    Write-Host "KURULUM DURDU: $Metin" -ForegroundColor Red
    exit 1
}
function DockerHazir { docker info 2>$null | Out-Null; return ($LASTEXITCODE -eq 0) }

# 1. Paketin sürümü
$bilgi = Join-Path $Paket 'surum.txt'
if (-not (Test-Path -LiteralPath $bilgi)) { Dur "surum.txt yok. kur.cmd'yi zip'ten çıkan paket klasöründe çalıştırın." }
$satir = Get-Content -LiteralPath $bilgi -Encoding UTF8 | Where-Object { $_ -like 'SURUM=*' } | Select-Object -First 1
if (-not $satir) { Dur 'surum.txt bozuk: paketi zip''ten yeniden çıkarın.' }
$Surum = $satir.Substring(6).Trim()
Yaz "Constat $Surum" 'Cyan'

# 2. Docker
if (-not (Get-Command docker -ErrorAction SilentlyContinue)) { Dur 'Docker Desktop kurulu değil (README.md, "Gerekenler").' }
if (-not (DockerHazir)) {
    $uygulama = Join-Path $env:ProgramFiles 'Docker\Docker\Docker Desktop.exe'
    if (Test-Path -LiteralPath $uygulama) {
        Yaz 'Docker Desktop açılıyor (1-2 dakika sürebilir)...'
        Start-Process -FilePath $uygulama
    }
    $son = (Get-Date).AddMinutes(4)
    while (-not (DockerHazir)) {
        if ((Get-Date) -gt $son) { Dur 'Docker çalışmıyor. Docker Desktop''ı açın; saatin yanındaki balina simgesi sabitlenince kur.cmd''yi yeniden çalıştırın.' }
        Start-Sleep -Seconds 5
    }
}
docker compose version 2>$null | Out-Null
if ($LASTEXITCODE -ne 0) { Dur 'Docker Compose bulunamadı: Docker Desktop''ı güncelleyin.' }

# 3. Kapı: 5290 başka bir programdaysa (ör. Constat'ın açık sürümü) Constat açılamaz
$bizim = docker ps -q --filter "label=com.docker.compose.project=$Proje" --filter 'label=com.docker.compose.service=kapi'
$dolu = Get-NetTCPConnection -LocalPort 5290 -State Listen -ErrorAction SilentlyContinue
if ($dolu -and -not $bizim) {
    Dur '5290 kapısını başka bir program kullanıyor. Constat''ın açık sürümü çalışıyorsa önce onu durdurun: docker compose -p constat-uygulama stop'
}

# 4. Paketi Docker'a yükle (paket klasöründe tar yoksa ve imajlar zaten yüklüyse atlanır: kurulum klasöründen onarım)
$tar = Join-Path $Paket "constat-$Surum.tar"
if (Test-Path -LiteralPath $tar) {
    Yaz "Paket Docker'a yükleniyor (birkaç dakika)..."
    docker load -i $tar
    if ($LASTEXITCODE -ne 0) { Dur 'Paket Docker''a yüklenemedi (disk dolu olabilir).' }
} else {
    docker image inspect "constat-arka-uc:$Surum" "constat-kapi:$Surum" 2>$null | Out-Null
    if ($LASTEXITCODE -ne 0) { Dur "constat-$Surum.tar yok: zip'i eksiksiz çıkarıp kur.cmd'yi o klasörde çalıştırın." }
    Yaz 'Paket zaten yüklü.'
}

# 5. Kurulum klasörü: paketin dosyaları güncellenir; .env (ikinci yedek yeri) ve yedekler klasörü olduğu gibi kalır
New-Item -ItemType Directory -Force -Path $Klasor | Out-Null
$hedef = (Resolve-Path -LiteralPath $Klasor).Path.TrimEnd('\')
if ((Resolve-Path -LiteralPath $Paket).Path.TrimEnd('\') -ne $hedef) {
    foreach ($ad in $Dosyalar) {
        Copy-Item -LiteralPath (Join-Path $Paket $ad) -Destination $hedef -Force -ErrorAction Stop
    }
}
$compose = Join-Path $hedef 'compose.yaml'

# 6. Başlat: kurulum adımı (göçler, ilk kullanıcı, güncellemede önce yedek) bitmeden ve arka uç sağlıklı olmadan ekran açılmaz
Yaz 'Constat başlatılıyor (ilk açılış 1-2 dakika)...'
Push-Location -LiteralPath $hedef
try {
    docker compose -f $compose up -d --remove-orphans --pull never
    if ($LASTEXITCODE -ne 0) {
        Yaz 'Kurulum adımının son satırları:' 'Yellow'
        docker compose -f $compose logs --no-color --tail 40 kurulum
        Dur 'Constat başlatılamadı (veriler silinmedi). Yukarıdaki satırları Tuğçe''ye iletin.'
    }
    $hazir = $false
    $son = (Get-Date).AddMinutes(3)
    while (-not $hazir -and (Get-Date) -lt $son) {
        try { $hazir = (Invoke-WebRequest -Uri "$Adres/api/saglik" -UseBasicParsing -TimeoutSec 5).StatusCode -eq 200 } catch { Start-Sleep -Seconds 3 }
    }
    if (-not $hazir) {
        docker compose -f $compose logs --no-color --tail 40 arka-uc
        Dur "$Adres açılmadı. Yukarıdaki satırları Tuğçe'ye iletin."
    }

    # 7. İlk giriş bilgisi: arka ucun açılış kaydındaki son "Constat hazır" kutusu (ilk şifre yalnız hâlâ geçerliyse yazar)
    $kayit = @(docker compose -f $compose logs --no-color --no-log-prefix arka-uc)
    $yer = -1
    for ($n = $kayit.Count - 1; $n -ge 1; $n--) { if ($kayit[$n] -like '*Constat hazır*') { $yer = $n; break } }
    Write-Host ''
    if ($yer -ge 1) { $kayit[($yer - 1)..([Math]::Min($yer + 3, $kayit.Count - 1))] | ForEach-Object { Yaz $_ 'Green' } }
} finally {
    Pop-Location
}

# 8. Eski sürümlerin imajları: şimdiki ve bir önceki kalır. Yalnız sürüm adlı etiketler (açık sürümün "yerel" imajlarına dokunulmaz).
# Sıra sürüm adındaki yapım zamanından (YYYYMMDD.HHMM): imajın kendi tarihi değişmeyen katmanlarda sürümler arasında aynı kalabilir.
foreach ($depo in 'constat-arka-uc', 'constat-kapi') {
    $eskiler = @(docker image ls $depo --format '{{.Tag}}' |
        Where-Object { $_ -match '^\d+\.\d+\.\d+-\d{8}\.\d{4}' -and $_ -ne $Surum } |
        Sort-Object { [regex]::Match($_, '\d{8}\.\d{4}').Value } -Descending | Select-Object -Skip 1)
    foreach ($eski in $eskiler) { docker image rm "${depo}:$eski" 2>$null | Out-Null }
}

Write-Host ''
Yaz "Constat hazır: $Adres" 'Cyan'
Yaz "Kurulum klasörü: $hedef (yedekler: $hedef\yedekler)"
Yaz 'Sonraki adım: Lisans ekranındaki kurulum numarasını Tuğçe''ye gönderin; gelen anahtarı aynı ekrana yapıştırın.'
if (-not $TarayiciyiAcma) { Start-Process $Adres }
exit 0
