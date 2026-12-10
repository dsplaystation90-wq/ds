#!/usr/bin/env python3
from pathlib import Path
import sys
p=Path(sys.argv[1])/"remote/src/main/java/id/dsgame/remote/MainActivity.kt"
s=p.read_text(encoding="utf-8")

# Replace Owner settings landing page with structured panels based on Prototype Revisi 32.
a=s.find("    private fun settings(){")
b=s.find("    private fun chooseTvForControl(){
        val tvs=names()
        if(tvs.isEmpty()){Toast.makeText(this,"Belum ada TV terdaftar",Toast.LENGTH_LONG).show();return}
        AlertDialog.Builder(this).setTitle("Pilih TV untuk dikontrol")
            .setItems(tvs.toTypedArray()){_,which->tvControl(which)}
            .setNegativeButton("Batal",null).show()
    }

    private fun passwordSettings(){",a)
if a<0 or b<0: raise SystemExit("settings() not found")
new=r'''    private fun settings(){
        title("Pengaturan","Pengaturan sistem DS BILING — hak akses Owner")
        fun panel(titleText:String,description:String,actions:List<Pair<String,()->Unit>>){
            val box=LinearLayout(this).apply{
                orientation=LinearLayout.VERTICAL
                setPadding(dp(14),dp(13),dp(14),dp(13))
                background=android.graphics.drawable.GradientDrawable().apply{
                    setColor(Color.WHITE);cornerRadius=dp(12).toFloat();setStroke(dp(1),Color.rgb(225,228,232))
                }
                elevation=dp(2).toFloat()
            }
            box.addView(label(titleText,15f,Color.rgb(32,37,43),true))
            if(description.isNotBlank())box.addView(label(description,11f,Color.rgb(105,113,122)))
            actions.forEach{(caption,action)->
                val b=btn(caption,Color.rgb(217,119,40),action)
                box.addView(b);gap(box,5)
            }
            content.addView(box);gap(content,10)
        }
        panel("Kelola Unit PS & Harga","Atur tarif PER JAM dan LOS untuk PS 3, PS 4, dan PS 5 berdasarkan Reguler, VIP, VVIP AC, dan VVIP Non-AC.",listOf("BUKA KELOLA UNIT PS & HARGA" to {psUnitSettings()}))
        panel("Aturan Harga Rental","Harga mengikuti kombinasi jenis ruangan dan unit PlayStation yang dipilih pada kartu TV.",listOf("ATUR HARGA RUANGAN" to {psUnitSettings()}))
        panel("Akun & Hak Akses","Pengaturan akun Owner dan karyawan. Lisensi aplikasi tetap nonaktif sementara.",listOf("UBAH PASSWORD OWNER" to {passwordSettings()},"KELOLA AKUN KARYAWAN" to {employeeAccountsPage()}))
        panel("Kontrol Tampilan TV","Atur pesan saat rental dimulai, layar Sleep, serta pengiriman pesan atau gambar ke TV.",listOf("PENGATURAN PESAN SAMBUTAN / TAMPILAN AWAL" to {welcomeSettings()},"KIRIM PESAN KE SEMUA TV" to {broadcastMessage()},"KIRIM GAMBAR KE TV TERTENTU" to {sendImageSettings()},"KONTROL TV (Timer, Kunci, Sleep, Hapus Pesan)" to {chooseTvForControl()},"KELOLA NAMA, IP & UNIT TV" to {addTv()}))
        panel("Struk Printer 58 mm","Pilih printer Bluetooth VSC TM-58UB, logo DS GAME, nama usaha, dan ucapan terima kasih.",listOf("PENGATURAN PRINTER & DESAIN STRUK" to {printSettings()}))
        panel("F&B dan Stok","Kelola menu, harga jual, bahan, dan persediaan F&B.",listOf("KELOLA PRODUK F&B" to {productEditor()}))
        panel("Laporan & Riwayat","Lihat transaksi dan rekap pemasukan rental PS serta F&B.",listOf("BUKA LAPORAN & RIWAYAT" to {reportsPage()}))
        panel("Backup Data","Simpan atau pulihkan data DS BILING.",listOf("BACKUP / PULIHKAN DATA" to {backupInfo()}))
        content.addView(label("Mode Owner • Data disimpan lokal di HP kasir",11f,muted))
    }

    private fun sendImageSettings(){
        if(role!="Owner")return
        val tvs=names()
        if(tvs.isEmpty()){Toast.makeText(this,"Belum ada TV yang terdaftar",Toast.LENGTH_LONG).show();return}
        val labels=tvs.mapIndexed{i,n->n+"  •  "+ips().getOrElse(i){""}}.toTypedArray()
        AlertDialog.Builder(this).setTitle("Pilih TV tujuan gambar")
            .setItems(labels){_,which->
                pendingImageTvIndex=which
                val pick=Intent(Intent.ACTION_OPEN_DOCUMENT).apply{
                    addCategory(Intent.CATEGORY_OPENABLE);type="image/*"
                    addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION or Intent.FLAG_GRANT_PERSISTABLE_URI_PERMISSION)
                }
                startActivityForResult(pick,581)
            }
            .setNegativeButton("Batal",null).show()
    }

'''
s=s[:a]+new+s[b:]

# Match the prototype's light card / orange-accent treatment on the TV dashboard,
# without changing the rest of the app's existing operational screens.
a=s.find("    private fun dashboard(){")
b=s.find("    private fun addTv(){",a)
if a<0 or b<0: raise SystemExit("dashboard() not found")
d=s[a:b]
d=d.replace("intArrayOf(Color.rgb(10,28,66),Color.rgb(3,10,29))","intArrayOf(Color.WHITE,Color.rgb(248,249,250))")
d=d.replace("setStroke(dp(2),Color.rgb(0,145,255))","setStroke(dp(2),Color.rgb(217,119,40))")
d=d.replace("Color.rgb(2,17,42)","Color.rgb(246,247,248)")
d=d.replace("setStroke(dp(1),cyan)","setStroke(dp(1),Color.rgb(217,119,40))")
d=d.replace("label(\"SISA WAKTU\",10f,cyan,true)","label(\"SISA WAKTU\",10f,Color.rgb(217,119,40),true)")
d=d.replace("label(timerDisplay(i),23f,white,true)","label(timerDisplay(i),23f,Color.rgb(32,37,43),true)")
d=d.replace("label(n.uppercase(Locale.getDefault()),19f,white,true)","label(n.uppercase(Locale.getDefault()),19f,Color.rgb(32,37,43),true)")
d=d.replace("label(\"UNIT TV • %02d\".format(i+1),10f,cyan,true)","label(\"UNIT TV • %02d\".format(i+1),10f,Color.rgb(217,119,40),true)")
d=d.replace("label(\"IP  $ip\",10f,muted)","label(\"IP  $ip\",10f,Color.rgb(105,113,122))")
d=d.replace("label(\"JENIS RUANGAN\",10f,cyan,true)","label(\"JENIS RUANGAN\",10f,Color.rgb(217,119,40),true)")
d=d.replace("label(\"PILIH UNIT PLAYSTATION\",10f,cyan,true)","label(\"PILIH UNIT PLAYSTATION\",10f,Color.rgb(217,119,40),true)")
d=d.replace("label(\"JENIS PAKET\",10f,cyan,true)","label(\"JENIS PAKET\",10f,Color.rgb(217,119,40),true)")
d=d.replace("val price=label(\"\",12f,yellow,true)","val price=label(\"\",12f,Color.rgb(217,119,40),true)")
d=d.replace("label(\"TOTAL PS       Rp\"+rupiah(bill?.ps?:0),12f,white,true)","label(\"TOTAL PS       Rp\"+rupiah(bill?.ps?:0),12f,Color.rgb(32,37,43),true)")
d=d.replace("label(\"TOTAL F&B      Rp\"+rupiah(bill?.fnb?:0),12f,white,true)","label(\"TOTAL F&B      Rp\"+rupiah(bill?.fnb?:0),12f,Color.rgb(32,37,43),true)")
d=d.replace("label(\"TOTAL SEMUA    Rp\"+rupiah(if(bill==null)0 else payTotal(bill)),16f,green,true)","label(\"TOTAL SEMUA    Rp\"+rupiah(if(bill==null)0 else payTotal(bill)),16f,Color.rgb(35,131,77),true)")
s=s[:a]+d+s[b:]
p.write_text(s,encoding="utf-8")
print("Prototype Revisi 32: dashboard card dan halaman Pengaturan diterapkan.")
