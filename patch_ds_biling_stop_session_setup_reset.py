#!/usr/bin/env python3
from pathlib import Path
import re,sys

root=Path(sys.argv[1])
remote=root/"remote/src/main/java/id/dsgame/remote/MainActivity.kt"
tv=root/"tvserver/src/main/java/id/dsgame/tvserver/TvServerService.kt"
r=remote.read_text(encoding="utf-8")
t=tv.read_text(encoding="utf-8")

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

if 'sessionEnded -> "RENTAL SELESAI' not in t:
    lines=t.splitlines()
    for idx,line in enumerate(lines):
        if 'black -> "WAKTU HABIS' in line:
            indent=line[:len(line)-len(line.lstrip())]
            lines.insert(idx, indent + r'sessionEnded -> "RENTAL SELESAI\\nSILAKAN BERSIHKAN AREA\\nMATIKAN PS SECARA MANUAL"')
            break
    else:
        candidates=[x for x in lines if "WAKTU HABIS" in x]
        raise SystemExit("TV overlay black-state text anchor missing; candidates="+repr(candidates[:3]))
    t="\\n".join(lines)+"\\n"
tv.write_text(t,encoding="utf-8")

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
    private fun stopRentalSession(i:Int){
        val tvName=names().getOrElse(i){"TV "+(i+1)}
        AlertDialog.Builder(this).setTitle("STOP SESI • "+tvName)
            .setMessage("Akhiri sesi rental? Timer berhenti dan TV menampilkan RENTAL SELESAI. Tagihan serta riwayat tetap disimpan. Pembayaran harus LUNAS sebelum transaksi ditutup.")
            .setNegativeButton("BATAL",null)
            .setPositiveButton("AKHIRI SESI"){_,_->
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
if 'btn("STOP SESI"' not in r:
    pattern=r'(?m)^(\s*)row\.addView\(info\);row\.addView\(btn\("Menu",green\)\{tvControl\(i\)\}\);c\.addView\(row\);content\.addView\(c\);gap\(content,7\)'
    m=re.search(pattern,r)
    if not m: raise SystemExit("HP TV card row anchor missing (no matching dashboard card line)")
    indent=m.group(1)
    replacement=indent+'''row.addView(info);row.addView(btn("Menu",green){tvControl(i)});c.addView(row)
'''+indent+'''val sessionActions=LinearLayout(this).apply{orientation=LinearLayout.HORIZONTAL}
'''+indent+'''sessionActions.addView(btn("STOP SESI",red){stopRentalSession(i)},LinearLayout.LayoutParams(0,-2,1f))
'''+indent+'''sessionActions.addView(btn("RESET TV 10 MENIT",blue){resetTvSetup10(i)},LinearLayout.LayoutParams(0,-2,1f))
'''+indent+'''c.addView(sessionActions);content.addView(c);gap(content,7)'''
    r=r[:m.start()]+replacement+r[m.end():]

remote.write_text(r,encoding="utf-8")
print("Added STOP SESI, a full-payment-only closeout popup, and 10-minute TV setup reset. Existing payment history is preserved.")
