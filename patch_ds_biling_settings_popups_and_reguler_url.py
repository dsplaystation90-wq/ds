#!/usr/bin/env python3
from pathlib import Path
import re,sys

p=Path(sys.argv[1])/"remote/src/main/java/id/dsgame/remote/MainActivity.kt"
s=p.read_text(encoding="utf-8")

def once(old,new,label):
    global s
    if old not in s:
        if new in s:return
        raise SystemExit("Settings popup patch target missing: "+label)
    s=s.replace(old,new,1)

# The relay page URL is editable and persisted locally on the HP.
helper=r'''
    private fun bilingTvRegulerUrlSettings(){
        if(role!="Owner"){Toast.makeText(this,"Hanya Owner yang boleh mengubah alamat web",Toast.LENGTH_LONG).show();return}
        val current=prefs.getString("biling_tv_reguler_url","http://192.168.1.200") ?: "http://192.168.1.200"
        val address=field("Alamat web lengkap, contoh http://192.168.1.200",current)
        address.inputType=android.text.InputType.TYPE_CLASS_TEXT or android.text.InputType.TYPE_TEXT_VARIATION_URI
        val box=dialogColumn()
        box.addView(label("Alamat ini dipakai oleh menu Biling TV Reguler. Jika IP ESP32 atau alamat halaman berubah, cukup ganti di sini; tidak perlu mengubah kode APK.",12f,muted))
        gap(box,8);box.addView(address)
        AlertDialog.Builder(this).setTitle("Alamat Web Biling TV Reguler")
            .setView(box)
            .setPositiveButton("SIMPAN ALAMAT"){_,_->
                val value=address.text.toString().trim()
                val normalized=if(value.startsWith("http://",true)||value.startsWith("https://",true))value else "http://"+value
                val uri=try{android.net.Uri.parse(normalized)}catch(_:Exception){null}
                if(uri==null || uri.host.isNullOrBlank() || (uri.scheme!="http" && uri.scheme!="https")){
                    Toast.makeText(this,"Alamat tidak valid. Gunakan http:// atau https://",Toast.LENGTH_LONG).show()
                    return@setPositiveButton
                }
                prefs.edit().putString("biling_tv_reguler_url",normalized.trimEnd('/')).apply()
                Toast.makeText(this,"Alamat web Biling TV Reguler berhasil disimpan",Toast.LENGTH_LONG).show()
            }
            .setNeutralButton("RESET IP LOKAL"){_,_->
                prefs.edit().putString("biling_tv_reguler_url","http://192.168.1.200").apply()
                Toast.makeText(this,"Alamat dikembalikan ke http://192.168.1.200",Toast.LENGTH_LONG).show()
            }
            .setNegativeButton("BATAL",null).show()
    }

    private fun showEmployeeAccountsPopup(){
        if(role!="Owner"){Toast.makeText(this,"Hanya Owner yang boleh mengelola akun",Toast.LENGTH_LONG).show();return}
        val box=dialogColumn()
        val rows=employeeAccounts()
        if(rows.isEmpty())box.addView(label("Belum ada akun karyawan. Tambahkan akun terlebih dahulu.",13f,muted))
        rows.forEach{account->
            val c=card()
            c.addView(label(account.name,15f,white,true))
            c.addView(label(if(account.active)"AKUN AKTIF" else "AKUN NONAKTIF",11f,if(account.active)green else red,true))
            val actions=LinearLayout(this).apply{orientation=LinearLayout.HORIZONTAL}
            actions.addView(btn("EDIT NAMA / PIN",blue){editEmployeeAccount(account)})
            actions.addView(btn(if(account.active)"NONAKTIFKAN" else "AKTIFKAN",if(account.active)red else green){
                val current=employeeAccounts()
                val index=current.indexOfFirst{it.name.equals(account.name,true)}
                if(index>=0){current[index]=current[index].copy(active=!current[index].active);saveEmployeeAccounts(current);showEmployeeAccountsPopup()}
            })
            c.addView(actions);box.addView(c);gap(box,7)
        }
        box.addView(btn("+ TAMBAH KARYAWAN",green){editEmployeeAccount(null)})
        AlertDialog.Builder(this).setTitle("Kelola Akun Karyawan")
            .setView(ScrollView(this).apply{addView(box)})
            .setPositiveButton("SELESAI",null).show()
    }

    private fun showPrintSettingsPopup(){
        if(role!="Owner"){Toast.makeText(this,"Hanya Owner yang boleh mengubah pengaturan printer",Toast.LENGTH_LONG).show();return}
        val box=dialogColumn()
        val mac=prefs.getString("receipt_printer_mac","") ?: ""
        box.addView(label(if(mac.isBlank())"Printer belum dipilih" else "Printer tersimpan: "+mac,12f,muted))
        box.addView(btn("PILIH PRINTER BLUETOOTH",blue){choosePrinter()})
        box.addView(btn("CETAK TES PRINTER",green){showReceiptEditor("DS GAME\nTES CETAK PRINTER\nBluetooth 58 mm\n\nTerima kasih")})
        box.addView(btn("PILIH / GANTI LOGO STRUK",purple){
            val intent=Intent(Intent.ACTION_OPEN_DOCUMENT).apply{addCategory(Intent.CATEGORY_OPENABLE);type="image/*";addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION or Intent.FLAG_GRANT_PERSISTABLE_URI_PERMISSION)}
            startActivityForResult(intent,580)
        })
        box.addView(label(if((prefs.getString("receipt_logo_uri","")?:"").isBlank())"Logo default: DS GAME" else "Logo gambar sudah dipilih",11f,muted))
        box.addView(btn("EDIT NAMA, HEADER & UCAPAN",panel){editReceiptBranding()})
        box.addView(label("Pasangkan printer PPOB VSC TM-58UB melalui Bluetooth Android sebelum memilihnya di sini.",11f,muted))
        AlertDialog.Builder(this).setTitle("Printer & Desain Struk")
            .setView(ScrollView(this).apply{addView(box)})
            .setPositiveButton("SELESAI",null).show()
    }
'''
if "private fun bilingTvRegulerUrlSettings()" not in s:
    marker="    private fun bilingTvRegulerPage(){"
    if marker not in s: raise SystemExit("Biling TV Reguler page anchor missing")
    s=s.replace(marker,helper+"\n"+marker,1)

# Load the saved URL instead of hard-coding the ESP32 address.
once('''        web.loadUrl("http://192.168.1.200")''',
     '''        val savedUrl=prefs.getString("biling_tv_reguler_url","http://192.168.1.200") ?: "http://192.168.1.200"
        web.loadUrl(savedUrl)''',"WebView URL")

# Add the new URL editor into Owner settings and route it to a popup.
old='''val sections=listOf("Keamanan & Password","Kelola Akun Karyawan","Kelola Produk F&B","Edit Paket LOS","Kelola TV","Pesan Sambutan TV","Printer & Desain Struk","Laporan & Riwayat","Backup Data")'''
new='''val sections=listOf("Keamanan & Password","Kelola Akun Karyawan","Kelola Produk F&B","Edit Paket LOS","Kelola TV","Alamat Web Biling TV Reguler","Pesan Sambutan TV","Printer & Desain Struk","Laporan & Riwayat","Backup Data")'''
once(old,new,"Owner settings menu list")
once('''"Kelola Akun Karyawan"->employeeAccountsPage();''',
     '''"Kelola Akun Karyawan"->showEmployeeAccountsPopup();''',"employee popup route")
once('''"Printer & Desain Struk"->printSettings();''',
     '''"Printer & Desain Struk"->showPrintSettingsPopup();''',"printer popup route")
once('''"Kelola TV"->addTv();''',
     '''"Kelola TV"->addTv();"Alamat Web Biling TV Reguler"->bilingTvRegulerUrlSettings();''',"web URL settings route")

# After saving an employee account, refresh the popup rather than navigating to a long page.
s=s.replace('''                employeeAccountsPage()
            }.setNegativeButton("Batal",null).show()''',
            '''                showEmployeeAccountsPopup()
            }.setNegativeButton("Batal",null).show()''',1)

p.write_text(s,encoding="utf-8")
print("Settings audit fixes: editable Biling TV Reguler URL; employee and printer settings open as popups")
