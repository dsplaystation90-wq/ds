#!/usr/bin/env python3
from pathlib import Path
import sys

p=Path(sys.argv[1])/"remote/src/main/java/id/dsgame/remote/MainActivity.kt"
s=p.read_text(encoding="utf-8")

if "private fun openReportPagePopup(" not in s:
    raise SystemExit("Popup helper openReportPagePopup() tidak ditemukan")

old='''"KELOLA AKUN KARYAWAN" to {employeeAccountsPage()}'''
new='''"KELOLA AKUN KARYAWAN" to {openReportPagePopup("KELOLA AKUN KARYAWAN"){employeeAccountsPage()}}'''
if old not in s: raise SystemExit("Tombol Kelola Akun Karyawan tidak ditemukan")
s=s.replace(old,new,1)

old='''"PENGATURAN PRINTER & DESAIN STRUK" to {printSettings()}'''
new='''"PENGATURAN PRINTER & DESAIN STRUK" to {openReportPagePopup("PENGATURAN PRINTER 58 MM"){printSettings()}}'''
if old not in s: raise SystemExit("Tombol Pengaturan Printer tidak ditemukan")
s=s.replace(old,new,1)

p.write_text(s,encoding="utf-8")
print("Kelola Akun Karyawan and Printer Settings now open as scrollable popup dialogs; existing actions preserved.")
