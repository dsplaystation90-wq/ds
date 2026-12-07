#!/usr/bin/env python3
from pathlib import Path
import sys

p=Path(sys.argv[1])/"remote/src/main/java/id/dsgame/remote/MainActivity.kt"
s=p.read_text(encoding="utf-8")

helper=r'''
    private fun bilingTvRegulerUrlSettings(){
        if(role!="Owner"){Toast.makeText(this,"Hanya Owner yang boleh mengubah alamat web",Toast.LENGTH_LONG).show();return}
        val current=prefs.getString("biling_tv_reguler_url","http://192.168.1.200") ?: "http://192.168.1.200"
        val address=field("Alamat web lengkap, contoh http://192.168.1.200",current)
        address.inputType=android.text.InputType.TYPE_CLASS_TEXT or android.text.InputType.TYPE_TEXT_VARIATION_URI
        val box=dialogColumn()
        box.addView(label("Alamat ini dipakai oleh menu Biling TV Reguler. Jika IP ESP32 atau alamat halaman berubah, cukup ganti di sini.",12f,muted))
        gap(box,8);box.addView(address)
        AlertDialog.Builder(this).setTitle("Alamat Web Biling TV Reguler").setView(box)
            .setPositiveButton("SIMPAN ALAMAT"){_,_->
                val value=address.text.toString().trim()
                val normalized=if(value.startsWith("http://",true)||value.startsWith("https://",true))value else "http://"+value
                val uri=try{android.net.Uri.parse(normalized)}catch(_:Exception){null}
                if(uri==null || uri.host.isNullOrBlank() || (uri.scheme!="http" && uri.scheme!="https")){
                    Toast.makeText(this,"Alamat tidak valid. Gunakan http:// atau https://",Toast.LENGTH_LONG).show()
                    return@setPositiveButton
                }
                prefs.edit().putString("biling_tv_reguler_url",normalized.trimEnd('/')).apply()
                Toast.makeText(this,"Alamat web berhasil disimpan",Toast.LENGTH_LONG).show()
            }
            .setNeutralButton("RESET IP LOKAL"){_,_->prefs.edit().putString("biling_tv_reguler_url","http://192.168.1.200").apply()}
            .setNegativeButton("BATAL",null).show()
    }
    private fun showEmployeeAccountsPopup(){
        if(role!="Owner"){Toast.makeText(this,"Hanya Owner yang boleh mengelola akun",Toast.LENGTH_LONG).show();return}
        val box=dialogColumn()
        employeeAccounts().forEach{account->
            val c=card()
            c.addView(label(account.name,15f,white,true))
            c.addView(label(if(account.active)"AKUN AKTIF" else "AKUN NONAKTIF",11f,if(account.active)green else red,true))
            c.addView(btn("EDIT NAMA / PIN",blue){editEmployeeAccount(account)})
            box.addView(c);gap(box,7)
        }
        box.addView(btn("+ TAMBAH KARYAWAN",green){editEmployeeAccount(null)})
        AlertDialog.Builder(this).setTitle("Kelola Akun Karyawan").setView(ScrollView(this).apply{addView(box)}).setPositiveButton("SELESAI",null).show()
    }
    private fun showPrintSettingsPopup(){
        if(role!="Owner"){Toast.makeText(this,"Hanya Owner yang boleh mengubah printer",Toast.LENGTH_LONG).show();return}
        val box=dialogColumn()
        box.addView(btn("PILIH PRINTER BLUETOOTH",blue){choosePrinter()})
        box.addView(btn("CETAK TES PRINTER",green){showReceiptEditor("DS GAME\\nTES CETAK PRINTER\\nBluetooth 58 mm\\n\\nTerima kasih")})
        box.addView(btn("EDIT NAMA, HEADER & UCAPAN",panel){editReceiptBranding()})
        AlertDialog.Builder(this).setTitle("Printer & Desain Struk").setView(box).setPositiveButton("SELESAI",null).show()
    }
'''
if "private fun bilingTvRegulerUrlSettings()" not in s:
    marker="    private fun bilingTvRegulerPage(){"
    if marker not in s: raise SystemExit("Biling TV Reguler page anchor missing")
    s=s.replace(marker,helper+"\\n"+marker,1)

old='''        web.loadUrl("http://192.168.1.200")'''
new='''        val savedUrl=prefs.getString("biling_tv_reguler_url","http://192.168.1.200") ?: "http://192.168.1.200"
        web.loadUrl(savedUrl)'''
if old in s:s=s.replace(old,new,1)
elif 'web.loadUrl(savedUrl)' not in s: raise SystemExit("WebView URL target missing")

# Put URL editing directly on the Biling TV Reguler page because settings-menu
# entries differ between the original APK revisions.
anchor='''        val web=android.webkit.WebView(this)'''
button='''        if(role=="Owner")content.addView(btn("UBAH ALAMAT WEB",blue){bilingTvRegulerUrlSettings()})
        val web=android.webkit.WebView(this)'''
if button not in s:
    if anchor not in s: raise SystemExit("Biling TV WebView insertion point missing")
    s=s.replace(anchor,button,1)

p.write_text(s,encoding="utf-8")
print("Fixed settings patch: editable relay URL is accessible from the Biling TV Reguler page; legacy settings routes are preserved.")
