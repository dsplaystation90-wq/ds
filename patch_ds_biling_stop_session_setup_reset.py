#!/usr/bin/env python3
from pathlib import Path
import sys

root=Path(sys.argv[1])
remote=root/"remote/src/main/java/id/dsgame/remote/MainActivity.kt"
tv=root/"tvserver/src/main/java/id/dsgame/tvserver/TvServerService.kt"
r=remote.read_text(encoding="utf-8")
t=tv.read_text(encoding="utf-8")

# TV-side state: end-session shows a clear message; setup mode temporarily restores
# the normal picture and automatically returns to the end-session screen after 10 min.
if "setupUntil" not in t:
    t=t.replace('''    @Volatile private var showRemaining = false''','''    @Volatile private var showRemaining = false
    @Volatile private var setupUntil = 0L
    @Volatile private var sessionEnded = false''',1)
if 'path == "/endsession"' not in t:
    marker='''                                    path == "/stop" -> { endAt = 0L; pausedRemaining = 0L; lossMode = false; lossStart = 0L; black = false; message = "" }'''
    if marker not in t: raise SystemExit("TV /stop route anchor missing")
    t=t.replace(marker,'''                                    path == "/endsession" -> {
                                        endAt = 0L; pausedRemaining = 0L; lossMode = false; lossStart = 0L
                                        setupUntil = 0L; sessionEnded = true; black = true
                                        message = "RENTAL SELESAI\\nSILAKAN BERSIHKAN AREA\\nMATIKAN PS SECARA MANUAL"
                                    }
                                    path == "/setup10" -> {
                                        if (sessionEnded) {
                                            setupUntil = System.currentTimeMillis() + 10L * 60L * 1000L
                                            black = false; message = ""; endAt = 0L
                                        }
                                    }
                                    path == "/stop" -> { endAt = 0L; pausedRemaining = 0L; lossMode = false; lossStart = 0L; black = false; message = "" }''',1)
# Expire setup mode in the existing one-second overlay loop.
needle='''        val remaining = endAt - System.currentTimeMillis()'''
if 'setupUntil > 0L && System.currentTimeMillis() >= setupUntil' not in t:
    t=t.replace(needle,'''        if (setupUntil > 0L && System.currentTimeMillis() >= setupUntil) {
            setupUntil = 0L
            black = true
            message = "RENTAL SELESAI\\nSILAKAN BERSIHKAN AREA\\nMATIKAN PS SECARA MANUAL"
        }
        val remaining = endAt - System.currentTimeMillis()''',1)
# Do not allow the normal /start route to inherit a completed-session setup timer.
if 'setupUntil = 0L; sessionEnded = false' not in t:
    marker='''                                    path.startsWith("/start?") -> {'''
    if marker not in t: raise SystemExit("TV /start route anchor missing")
    t=t.replace(marker,marker+'''
                                        setupUntil = 0L; sessionEnded = false''',1)
tv.write_text(t,encoding="utf-8")

# HP: dashboard controls appear on each TV card, independently of the Menu dialog.
helpers=r"""
    private fun sendTvCommand(i:Int,path:String,done:(Boolean)->Unit={}){
        val host=ips().getOrElse(i){""}
        val port=ports().getOrElse(i){"8765"}
        if(host.isBlank()){Toast.makeText(this,"IP TV belum diisi",Toast.LENGTH_LONG).show();done(false);return}
        thread{
            var ok=false
            try{
                val c=(URL("http://$host:$port$path").openConnection() as HttpURLConnection).apply{
                    connectTimeout=3500;readTimeout=3500;requestMethod="GET"
                }
                ok=c.responseCode in 200..299
                c.disconnect()
            }catch(_:Exception){}
            val result=ok
            runOnUiThread{
                if(!result)Toast.makeText(this,"Perintah gagal dikirim. Periksa koneksi TV.",Toast.LENGTH_LONG).show()
                done(result)
            }
        }
    }

    private fun endRentalSession(i:Int){
        val tvName=names().getOrElse(i){"TV "+(i+1)}
        AlertDialog.Builder(this).setTitle("STOP SESI • "+tvName)
            .setMessage("Akhiri permainan sekarang? Timer berhenti, TV menampilkan RENTAL SELESAI, lalu tagihan wajib dibayar lunas. Tindakan ini tidak menghapus riwayat.")
            .setNegativeButton("BATAL",null)
            .setPositiveButton("AKHIRI SESI"){_,_->
                sendTvCommand(i,"/endsession"){ok->
                    if(ok){
                        val key="bill_started_"+tvName
                        prefs.edit().putString("bill_mode_"+tvName,"STOPPED")
                            .remove(key).apply()
                        showTvBillDialog(i)
                    }
                }
            }.show()
    }

    private fun resetTvForSetup(i:Int){
        val tvName=names().getOrElse(i){"TV "+(i+1)}
        if(role!="Owner" && role!="Karyawan"){
            Toast.makeText(this,"Hanya karyawan atau Owner yang boleh reset TV",Toast.LENGTH_LONG).show();return
        }
        AlertDialog.Builder(this).setTitle("RESET TV 10 MENIT")
            .setMessage("Tampilan TV akan normal selama 10 menit untuk pengaturan PS. Timer rental dan tagihan tidak dimulai ulang atau dihapus. Setelah 10 menit layar kembali menampilkan RENTAL SELESAI.")
            .setNegativeButton("BATAL",null)
            .setPositiveButton("MULAI 10 MENIT"){_,_->
                sendTvCommand(i,"/setup10"){ok->
                    if(ok)Toast.makeText(this,tvName+" masuk mode pengaturan selama 10 menit",Toast.LENGTH_LONG).show()
                }
            }.show()
    }

    private fun receiveFullSettlement(billId:Long){
        val bill=payBill(billId)?:return
        val due=payDue(bill)
        if(due<=0){Toast.makeText(this,"Tagihan sudah lunas",Toast.LENGTH_SHORT).show();return}
        val payer=field("Nama pembayar")
        val amount=field("Nominal diterima (wajib Rp"+rupiah(due)+")",due.toString(),true)
        val method=Spinner(this).apply{
            adapter=ArrayAdapter(this@MainActivity,android.R.layout.simple_spinner_dropdown_item,listOf("TUNAI","QRIS"))
        }
        val box=dialogColumn()
        box.addView(label("TOTAL TAGIHAN: Rp"+rupiah(payTotal(bill)),18f,white,true))
        box.addView(label("SISA WAJIB DIBAYAR: Rp"+rupiah(due),22f,green,true))
        box.addView(payer);box.addView(method);box.addView(amount)
        AlertDialog.Builder(this).setTitle("PEMBAYARAN WAJIB LUNAS")
            .setView(box)
            .setNegativeButton("BATAL",null)
            .setPositiveButton("KONFIRMASI LUNAS"){_,_->
                val who=payer.text.toString().trim()
                val paid=amount.text.toString().toIntOrNull()?:0
                if(who.isBlank() || paid!=due){
                    Toast.makeText(this,"Pembayaran harus tepat Rp"+rupiah(due)+". Tidak boleh kurang atau lebih.",Toast.LENGTH_LONG).show()
                    return@setPositiveButton
                }
                val chosen=method.selectedItem.toString()
                if(chosen=="QRIS"){
                    AlertDialog.Builder(this).setTitle("Verifikasi QRIS")
                        .setMessage("Pastikan dana QRIS sudah benar-benar masuk. Setelah dikonfirmasi, tagihan akan ditandai LUNAS.")
                        .setNegativeButton("BELUM MASUK",null)
                        .setPositiveButton("DANA SUDAH MASUK"){_,_->
                            paySaveEntry(bill,who,paid,chosen,"GABUNGAN PS + F&B","Pelunasan sesi")
                            closePaidBillForNextSession(bill)
                        }.show()
                }else{
                    paySaveEntry(bill,who,paid,chosen,"GABUNGAN PS + F&B","Pelunasan sesi")
                    closePaidBillForNextSession(bill)
                }
            }.show()
    }

    private fun closePaidBillForNextSession(bill:PayBill){
        if(payDue(bill)>0){
            Toast.makeText(this,"Tagihan belum lunas; sesi belum dapat ditutup",Toast.LENGTH_LONG).show();return
        }
        prefs.edit().remove("pay_active_bill_"+bill.tv)
            .remove("bill_started_"+bill.tv)
            .putString("bill_mode_"+bill.tv,"CLOSED")
            .apply()
        Toast.makeText(this,"Pembayaran lunas. Tagihan aktif TV menjadi Rp0; riwayat tetap tersimpan.",Toast.LENGTH_LONG).show()
        render()
    }
"""
if "private fun endRentalSession(i:Int)" not in r:
    anchor='''    private fun dashboard(){'''
    if anchor not in r: raise SystemExit("Dashboard anchor missing")
    r=r.replace(anchor,helpers+"\n"+anchor,1)

# Replace the per-TV dashboard card construction with additional session buttons.
old='''            row.addView(info);row.addView(btn("Menu",green){tvControl(i)});c.addView(row);content.addView(c);gap(content,7)'''
new='''            row.addView(info);row.addView(btn("Menu",green){tvControl(i)});c.addView(row)
            val controls=LinearLayout(this).apply{orientation=LinearLayout.HORIZONTAL}
            controls.addView(btn("STOP SESI",red){endRentalSession(i)},LinearLayout.LayoutParams(0,-2,1f))
            controls.addView(btn("RESET TV 10 MENIT",blue){resetTvForSetup(i)},LinearLayout.LayoutParams(0,-2,1f))
            c.addView(controls);content.addView(c);gap(content,7)'''
if old in r:r=r.replace(old,new,1)
elif 'btn("STOP SESI",red){endRentalSession(i)}' not in r:
    raise SystemExit("Per-TV dashboard card anchor missing")

# Strict full settlement in the per-TV bill popup: replace partial-payment action.
old='''        if(due>0)builder.setPositiveButton("TERIMA PEMBAYARAN"){_,_->payReceiveDialog(bill.id)}'''
new='''        if(due>0)builder.setPositiveButton("LUNASI TAGIHAN"){_,_->receiveFullSettlement(bill.id)}'''
if old in r:r=r.replace(old,new,1)
elif 'receiveFullSettlement(bill.id)' not in r:
    raise SystemExit("Per-TV bill payment button anchor missing")

remote.write_text(r,encoding="utf-8")
print("Added dashboard STOP SESI, TV end-session message, 10-minute setup mode, and mandatory full settlement.")
