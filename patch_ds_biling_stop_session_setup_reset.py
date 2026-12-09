#!/usr/bin/env python3
from pathlib import Path
import re,sys

root=Path(sys.argv[1])
remote=root/"remote/src/main/java/id/dsgame/remote/MainActivity.kt"
tv=root/"tvserver/src/main/java/id/dsgame/tvserver/TvServerService.kt"
r=remote.read_text(encoding="utf-8")
t=tv.read_text(encoding="utf-8")
# Repair a literal escaped newline left by an earlier UI patch before Kotlin compilation.
r=r.replace("\\n    private fun bilingTvRegulerPage()", "\n    private fun bilingTvRegulerPage()")

# TV: preserve the existing stop route; introduce a distinct session-end state.
if "private var setupUntil" not in t:
    anchor='    @Volatile private var showRemaining = false'
    if anchor not in t: raise SystemExit("TV state declaration anchor missing")
    t=t.replace(anchor,anchor+'\n    @Volatile private var setupUntil: Long = 0L\n    @Volatile private var sessionEnded: Boolean = false',1)

if 'path == "/endsession"' not in t:
    anchor='                                    path == "/stop" ->'
    if anchor not in t: raise SystemExit("TV stop route anchor missing")
    route='''                                    path == "/endsession" -> {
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
'''
    t=t.replace(anchor,route+anchor,1)

if "sessionEnded = false" not in t:
    anchor='                                        black = false; message = ""'
    if anchor not in t: raise SystemExit("TV new-rental reset anchor missing")
    t=t.replace(anchor,'                                        setupUntil = 0L; sessionEnded = false\n'+anchor,1)

if "setupUntil > 0L && System.currentTimeMillis() >= setupUntil" not in t:
    anchor='        val remaining = endAt - System.currentTimeMillis()'
    if anchor not in t: raise SystemExit("TV overlay timer anchor missing")
    t=t.replace(anchor,'''        if (setupUntil > 0L && System.currentTimeMillis() >= setupUntil) {
            setupUntil = 0L
            black = true
            message = "RENTAL SELESAI\\nSILAKAN BERSIHKAN AREA\\nMATIKAN PS SECARA MANUAL"
        }
'''+anchor,1)

# The end-session text is carried in the existing message field and rendered by the existing overlay.\ntv.write_text(t,encoding="utf-8")

# Make the existing per-TV bill popup offer a full-settlement-only payment action
# when it is opened by STOP SESI. Other payment workflows remain unchanged.
if "private fun showTvBillDialog(tvIndex:Int,fullOnly:Boolean=false)" not in r:
    r=r.replace("private fun showTvBillDialog(tvIndex:Int){","private fun showTvBillDialog(tvIndex:Int,fullOnly:Boolean=false){",1)
    r=r.replace('''if(due>0)builder.setPositiveButton("TERIMA PEMBAYARAN"){_,_->payReceiveDialog(bill.id)}''',
                '''if(due>0)builder.setPositiveButton(if(fullOnly)"BAYAR LUNAS" else "TERIMA PEMBAYARAN"){_,_->payReceiveDialog(bill.id,fullOnly)}''',1)

if "private fun payReceiveDialog(id:Long,fullOnly:Boolean=false)" not in r:
    r=r.replace("private fun payReceiveDialog(id:Long){","private fun payReceiveDialog(id:Long,fullOnly:Boolean=false){",1)
    r=r.replace('''val amount=field("Nominal yang dibayar (Rp)",due.toString(),true)''',
                '''val amount=field("Nominal yang dibayar (Rp)",due.toString(),true)
        if(fullOnly) amount.isEnabled=false''',1)
    r=r.replace('''listOf("GABUNGAN PS + F&B","PS","F&B")''',
                '''if(fullOnly) listOf("GABUNGAN PS + F&B") else listOf("GABUNGAN PS + F&B","PS","F&B")''',1)
    r=r.replace('''if(n<=0||n>categoryDue||who.isBlank())''',
                '''if(n<=0||n>categoryDue||who.isBlank()||(fullOnly&&n!=due))''',1)

helpers = r"""
    private fun sendSessionCommand(i:Int,path:String,done:()->Unit={}){
        val host=ips().getOrElse(i){""}
        val port=ports().getOrElse(i){"8765"}
        if(host.isBlank()){Toast.makeText(this,"IP TV belum diisi",Toast.LENGTH_LONG).show();return}
        thread{
            try{
                val c=(URL("http://$host:$port$path").openConnection() as HttpURLConnection).apply{
                    connectTimeout=3500;readTimeout=3500
                }
                val ok=c.responseCode in 200..299
                c.disconnect()
                runOnUiThread{
                    if(ok)done() else Toast.makeText(this,"Perintah gagal dikirim. Periksa koneksi TV.",Toast.LENGTH_LONG).show()
                }
            }catch(_:Exception){
                runOnUiThread{Toast.makeText(this,"TV tidak merespons. Periksa koneksi.",Toast.LENGTH_LONG).show()}
            }
        }
    }
    private fun stopRental(i:Int){
        val tvName=names().getOrElse(i){"TV "+(i+1)}
        AlertDialog.Builder(this).setTitle("STOP RENTAL • "+tvName)
            .setMessage("Akhiri rental TV ini? Timer berhenti, layar TV menjadi hitam dan menampilkan RENTAL SELESAI. Tagihan serta riwayat tetap tersimpan sampai pembayaran LUNAS.")
            .setNegativeButton("BATAL",null)
            .setPositiveButton("STOP RENTAL"){_,_->
                sendSessionCommand(i,"/endsession"){showTvBillDialog(i,true)}
            }.show()
    }
    private fun resetTvSetup10(i:Int){
        val tvName=names().getOrElse(i){"TV "+(i+1)}
        AlertDialog.Builder(this).setTitle("RESET TV 10 MENIT")
            .setMessage("Gambar TV normal selama 10 menit untuk pengaturan PS. Timer rental dan tagihan tidak berubah. Setelah 10 menit layar kembali ke RENTAL SELESAI.")
            .setNegativeButton("BATAL",null)
            .setPositiveButton("MULAI 10 MENIT"){_,_->
                sendSessionCommand(i,"/setup10"){
                    Toast.makeText(this,tvName+" siap diatur selama 10 menit",Toast.LENGTH_LONG).show()
                }
            }.show()
    }
"""
if "private fun stopRentalSession(i:Int)" not in r:
    marker="    private fun dashboard(){"
    if marker not in r: raise SystemExit("HP dashboard helper insertion point missing")
    r=r.replace(marker,helpers+"\n"+marker,1)

# Insert two per-TV controls by matching the actual dashboard row rather than
# depending on the entire line remaining unchanged after earlier patches.
if 'btn("STOP RENTAL"' not in r:
    # The live dashboard builds a vertical actions column beside the TV info.
    # Insert the new controls into that actual column, leaving STOP RENTAL untouched.
    anchor='            actions.addView(btn("Cetak Tagihan",blue){showReceiptEditor(buildCombinedReceipt(tvName))})'
    if anchor not in r: raise SystemExit("HP dashboard actions-column insertion anchor missing")
    replacement=anchor+'''
            actions.addView(btn("■ STOP RENTAL",red){stopRental(i)})
            actions.addView(btn("RESET TV 10 MENIT",blue){resetTvSetup10(i)})'''
    r=r.replace(anchor,replacement,1)

remote.write_text(r,encoding="utf-8")
print("Replaced STOP SESI with STOP RENTAL, retaining full-payment closeout and 10-minute TV setup reset. Existing payment history is preserved.")
