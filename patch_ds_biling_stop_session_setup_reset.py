#!/usr/bin/env python3
from pathlib import Path
import sys,re

root=Path(sys.argv[1])
remote=root/"remote/src/main/java/id/dsgame/remote/MainActivity.kt"
tv=root/"tvserver/src/main/java/id/dsgame/tvserver/TvServerService.kt"
r=remote.read_text(encoding="utf-8")
t=tv.read_text(encoding="utf-8")

# TV server: retain the existing stop route for compatibility; add a separate
# end-of-rental state and a 10-minute normal-picture setup window.
if "setupUntil" not in t:
    if "showRemaining = false" not in t: raise SystemExit("TV state anchor missing")
    t=t.replace("showRemaining = false","showRemaining = false\n    @Volatile private var setupUntil = 0L\n    @Volatile private var sessionEnded = false",1)

if 'path == "/endsession"' not in t:
    route=re.search(r'(?m)^\s*path == "/stop"\s*->\s*\{[^\n]*\}',t)
    if not route: raise SystemExit("TV /stop route anchor missing (source differs)")
    add='''                                    path == "/endsession" -> {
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
    t=t[:route.start()]+add+t[route.start():]

if 'setupUntil > 0L && System.currentTimeMillis() >= setupUntil' not in t:
    marker="        val remaining = endAt - System.currentTimeMillis()"
    if marker not in t: raise SystemExit("TV overlay timer anchor missing")
    t=t.replace(marker,'''        if (setupUntil > 0L && System.currentTimeMillis() >= setupUntil) {
            setupUntil = 0L
            black = true
            message = "RENTAL SELESAI\\nSILAKAN BERSIHKAN AREA\\nMATIKAN PS SECARA MANUAL"
        }
'''+marker,1)

# A fresh rental clears the old end-of-session/setup state.
start=re.search(r'(?m)^\s*path\.startsWith\("/start\?"\)\s*->\s*\{',t)
if start and "sessionEnded = false" not in t:
    t=t[:start.end()]+"\n                                        setupUntil = 0L; sessionEnded = false"+t[start.end():]
tv.write_text(t,encoding="utf-8")

# HP: use existing networking and receipt helpers only; do not alter payment ledger.
helpers=r"""
    private fun sendSessionCommand(i:Int,path:String,done:(Boolean)->Unit){
        val host=ips().getOrElse(i){""}
        val port=ports().getOrElse(i){"8765"}
        if(host.isBlank()){Toast.makeText(this,"IP TV belum diisi",Toast.LENGTH_LONG).show();done(false);return}
        thread{
            var ok=false
            try{
                val c=(URL("http://$host:$port$path").openConnection() as HttpURLConnection).apply{connectTimeout=3500;readTimeout=3500}
                ok=c.responseCode in 200..299;c.disconnect()
            }catch(_:Exception){}
            val result=ok
            runOnUiThread{
                if(!result)Toast.makeText(this,"Perintah gagal dikirim. Periksa koneksi TV.",Toast.LENGTH_LONG).show()
                done(result)
            }
        }
    }
    private fun stopRentalSession(i:Int){
        val tvName=names().getOrElse(i){"TV "+(i+1)}
        AlertDialog.Builder(this).setTitle("STOP SESI • "+tvName)
            .setMessage("Akhiri sesi rental? Timer TV akan berhenti dan layar menampilkan RENTAL SELESAI. Tagihan dan riwayat transaksi tetap tersimpan; pembayaran harus diselesaikan melalui menu tagihan.")
            .setNegativeButton("BATAL",null)
            .setPositiveButton("AKHIRI SESI"){_,_->
                sendSessionCommand(i,"/endsession"){ok->
                    if(ok){
                        val totals=tvBillTotals(tvName)
                        val detail="Rental PS: Rp"+rupiah(totals.first)+"\nF&B: Rp"+rupiah(totals.second)+"\nTOTAL: Rp"+rupiah(totals.third)
                        AlertDialog.Builder(this).setTitle("TAGIHAN • "+tvName)
                            .setMessage(detail+"\n\nSilakan lanjutkan pembayaran sampai LUNAS melalui menu Laporan/Tagihan. Riwayat tidak dihapus.")
                            .setPositiveButton("CETAK RINCIAN"){_,_->showReceiptEditor(buildCombinedReceipt(tvName))}
                            .setNegativeButton("SELESAI",null).show()
                    }
                }
            }.show()
    }
    private fun resetTvSetup10(i:Int){
        val tvName=names().getOrElse(i){"TV "+(i+1)}
        AlertDialog.Builder(this).setTitle("RESET TV 10 MENIT")
            .setMessage("TV akan menampilkan gambar normal selama 10 menit untuk pengaturan PS. Timer rental dan tagihan tidak berubah. Setelah 10 menit layar kembali ke RENTAL SELESAI.")
            .setNegativeButton("BATAL",null)
            .setPositiveButton("MULAI 10 MENIT"){_,_->
                sendSessionCommand(i,"/setup10"){ok->
                    if(ok)Toast.makeText(this,tvName+" siap diatur selama 10 menit",Toast.LENGTH_LONG).show()
                }
            }.show()
    }
"""
if "private fun stopRentalSession(i:Int)" not in r:
    anchor="    private fun dashboard(){"
    if anchor not in r: raise SystemExit("HP dashboard function anchor missing")
    r=r.replace(anchor,helpers+"\n"+anchor,1)

if 'btn("STOP SESI"' not in r:
    old='''            row.addView(info);row.addView(btn("Menu",green){tvControl(i)});c.addView(row);content.addView(c);gap(content,7)'''
    new='''            row.addView(info);row.addView(btn("Menu",green){tvControl(i)});c.addView(row)
            val sessionActions=LinearLayout(this).apply{orientation=LinearLayout.HORIZONTAL}
            sessionActions.addView(btn("STOP SESI",red){stopRentalSession(i)},LinearLayout.LayoutParams(0,-2,1f))
            sessionActions.addView(btn("RESET TV 10 MENIT",blue){resetTvSetup10(i)},LinearLayout.LayoutParams(0,-2,1f))
            c.addView(sessionActions);content.addView(c);gap(content,7)'''
    if old not in r: raise SystemExit("HP TV card insertion anchor missing")
    r=r.replace(old,new,1)
remote.write_text(r,encoding="utf-8")
print("Added STOP SESI, end-of-rental TV message, and automatic 10-minute setup reset. Existing billing/payment records are preserved.")
