"""Sahte Sektör–Meslek–NACE listesi: gerçek dosyanın düzeni (sol tablo A–F, sağ tablo G–H "GÜNCEL"), uydurma ama gerçekçi satırlar."""

from __future__ import annotations

from pathlib import Path

import openpyxl

SOL = [
    ("D", "GIDA, TARIM", "D.23", "Tavukçuluk", "46.32.01", "Kümes hayvanları ve av hayvanları etlerinin toptan ticareti"),
    ("D", "GIDA, TARIM", "D.17", "Lokantacılık", "56.10.01", "Lokantalar ve restoranlar"),
    ("G", "KUAFÖR, BERBER, TEMİZLİK, SPOR, KOZMETİK, SAĞLIK", "G.09", "Kadın kuaförlüğü", "96.02.01", "Kuaför ve berberlerin faaliyetleri"),
]
GUNCEL = [
    ("46.32.01", "Kümes hayvanları ve av hayvanları etlerinin toptan ticareti"),
    ("56.10.01", "Lokantalar ve restoranlar"),
    ("96.02.01", "Kuaför ve berberlerin faaliyetleri"),
    ("62.01.01", "Bilgisayar programlama faaliyetleri"),
    ("69.20.02", "Muhasebe ve defter tutma faaliyetleri"),
]


def nace_dosyasi(dizin: Path) -> Path:
    kitap = openpyxl.Workbook()
    sayfa = kitap.active
    sayfa.title = "Sheet0"
    for j, b in enumerate(["SEKTOR KODU", "SEKTOR TANIM", "MESLEK KODU", "MESLEK TANIM", "NACE REV. 2.1 KODU ", "NACE REV.2.1 TANIM", None, "GÜNCEL"], start=1):
        if b:
            sayfa.cell(1, j, b)
    for i in range(max(len(SOL), len(GUNCEL))):
        if i < len(SOL):
            for j, v in enumerate(SOL[i], start=1):
                sayfa.cell(i + 2, j, v)
        if i < len(GUNCEL):
            sayfa.cell(i + 2, 7, GUNCEL[i][0])
            sayfa.cell(i + 2, 8, GUNCEL[i][1])
    yol = dizin / "Sektör Meslek Nace Kodları_2026.03.xlsx"
    kitap.save(yol)
    return yol
