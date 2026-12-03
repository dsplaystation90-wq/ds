#!/usr/bin/env python3
from pathlib import Path
import sys

root = Path(sys.argv[1])
p = root / "remote/src/main/java/id/dsgame/remote/MainActivity.kt"
s = p.read_text(encoding="utf-8")

old_tabs = 'val tabs=if(role=="Owner") listOf("Beranda","Laporan PS","F&B","Pengaturan") else listOf("Beranda","F&B","Tutup Shift")'
new_tabs = 'val tabs=if(role=="Owner") listOf("Beranda","Laporan PS","F&B","Biling TV Reguler","Pengaturan") else listOf("Beranda","F&B","Tutup Shift")'
if new_tabs not in s:
    if old_tabs not in s:
        raise SystemExit("Navigation tabs target not found; source unchanged")
    s = s.replace(old_tabs, new_tabs, 1)

old_route = '"Pengaturan"->settings();"Tutup Shift"->closeShift()'
new_route = '"Pengaturan"->settings();"Biling TV Reguler"->bilingTvRegulerPage();"Tutup Shift"->closeShift()'
if new_route not in s:
    if old_route not in s:
        raise SystemExit("Navigation route target not found; source unchanged")
    s = s.replace(old_route, new_route, 1)

page = r'''
    private fun bilingTvRegulerPage(){
        title("BILING TV REGULER","Panel kontrol mikrokontroler ESP32-C3 8 Channel Relay")
        content.addView(label("Alamat perangkat: http://192.168.1.200",13f,cyan,true))
        content.addView(label("Pilih TV untuk membuka halaman kontrol relay. Pengaturan ON/OFF tetap dilakukan di halaman mikrokontroler, bukan dari aplikasi DS BILING.",12f,muted))
        (1..4).forEach { number ->
            val c=card()
            c.addView(label("TV $number",16f,white,true))
            c.addView(label("Kontrol melalui panel ESP32-C3 • 192.168.1.200",12f,muted))
            c.addView(btn("BUKA HALAMAN RELAY TV $number",green){
                try {
                    val link=android.net.Uri.parse("http://192.168.1.200")
                    startActivity(android.content.Intent(android.content.Intent.ACTION_VIEW,link))
                } catch(e:Exception) {
                    Toast.makeText(this,"Tidak dapat membuka halaman relay. Pastikan HP tersambung ke Wi-Fi yang sama.",Toast.LENGTH_LONG).show()
                }
            })
            content.addView(c);gap(content,8)
        }
        content.addView(label("Catatan: keempat pilihan membuka panel ESP32 yang sama. Pilih channel TV di halaman mikrokontroler.",11f,muted))
    }
'''
if "private fun bilingTvRegulerPage()" not in s:
    marker = "    private fun title(t:String,sub:String){"
    if marker not in s:
        raise SystemExit("Page insertion point not found; source unchanged")
    s = s.replace(marker, page + "\n" + marker, 1)

p.write_text(s, encoding="utf-8")
print("Added Owner menu Biling TV Reguler with per-TV links to the ESP32-C3 web panel")
