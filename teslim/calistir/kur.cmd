@echo off
rem Constat korumali paket: kurulum, guncelleme ve onarim. Cift tiklayin (kur.ps1'i calistirir; ayrinti README.md).
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0kur.ps1" %*
echo.
pause
