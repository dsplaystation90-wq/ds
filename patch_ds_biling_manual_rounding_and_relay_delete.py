#!/usr/bin/env python3
from pathlib import Path
import sys
root=Path(sys.argv[1]) if len(sys.argv)>1 else Path("project/DS_GAME_RENTAL_SYSTEM_V1")
p=root/"remote/src/main/java/id/dsgame/remote/MainActivity.kt"
s=p.read_text(encoding="utf-8")

# Apply the same 30-minute ceiling rule to ATUR WAKTU as MULAI.
old='''                val duration=(hours.text.toString().toIntOrNull()?:0)*60+(minutes.text.toString().toIntOrNull()?:0)
                val unit=rows.getOrNull(unitSpinner.selectedItemPosition)
                if(duration<=0||unit==null)Toast.makeText(this,"Pilih unit PS dan masukkan durasi yang benar",Toast.LENGTH_SHORT).show()
                else if(payCorrectLatestPsSession(tvName,duration,unit)){
                    if((prefs.getString("bill_mode_"+tvName,"")?:"")=="PER JAM")prefs.edit().putInt("bill_limit_minutes_"+tvName,duration).apply()
                    updateLocalTimer(i,"/edit?minutes=$duration")
                    sendSessionCommand(i,"/edit?minutes=$duration"){Toast.makeText(this,"Timer dan tagihan PS berhasil dikoreksi",Toast.LENGTH_LONG).show()}
                    render()
                }else Toast.makeText(this,"Tidak ditemukan transaksi rental aktif yang bisa dikoreksi",Toast.LENGTH_LONG).show()'''
new='''                val entered=(hours.text.toString().toIntOrNull()?:0)*60+(minutes.text.toString().toIntOrNull()?:0)
                val duration=dsBilledMinutes(entered)
                val unit=rows.getOrNull(unitSpinner.selectedItemPosition)
                if(duration<=0||unit==null)Toast.makeText(this,"Pilih unit PS dan masukkan durasi yang benar",Toast.LENGTH_SHORT).show()
                else if(payCorrectLatestPsSession(tvName,duration,unit)){
                    if((prefs.getString("bill_mode_"+tvName,"")?:"")=="PER JAM")prefs.edit().putInt("bill_limit_minutes_"+tvName,duration).apply()
                    updateLocalTimer(i,"/edit?minutes=$duration")
                    sendSessionCommand(i,"/edit?minutes=$duration"){Toast.makeText(this,"Durasi ditagihkan "+duration+" menit (pembulatan 30 menit) • tagihan diperbarui",Toast.LENGTH_LONG).show()}
                    render()
                }else Toast.makeText(this,"Tidak ditemukan transaksi rental aktif yang bisa dikoreksi",Toast.LENGTH_LONG).show()'''
if old in s:s=s.replace(old,new,1)
elif 'val duration=dsBilledMinutes(entered)' not in s:raise SystemExit("ATUR WAKTU source block not found; stop safely")

needle='''            c.addView(label("DURASI RENTAL",10f,cyan,true));c.addView(duration)'''
replacement='''            c.addView(label("DURASI RENTAL • PEMBULATAN TAGIHAN SETIAP 30 MENIT",10f,cyan,true));c.addView(duration)'''
if replacement not in s:
    if needle not in s:raise SystemExit("Manual duration UI anchor not found")
    s=s.replace(needle,replacement,1)

# Owner-only deletion of one BILING TV REGULER relay sale. This touches only
# relay_tv_sales; F&B sales, stock, PS sessions and other relay rows are preserved.
helper=r'''
    private fun relayTransactionDeletePage(from:Long,to:Long,cashier:String){
        if(role!="Owner"){Toast.makeText(this,"Menu ini khusus Owner",Toast.LENGTH_LONG).show();return}
        title("Rincian Tagihan TV Reguler","Hapus satu tagihan relay yang dipilih. Data F&B dan transaksi lain tetap.")
        val shown=relaySales().filter{it.at in from..to&&(cashier.isBlank()||it.employee.equals(cashier,true))}.sortedByDescending{it.at}
        if(shown.isEmpty())content.addView(label("Tidak ada tagihan TV Reguler pada periode dan filter kasir ini.",13f,muted))
        shown.forEach{sale->
            val c=card();val tvName=sale.unit.ifBlank{"TV REGULER "+sale.relay}
            c.addView(label(tvName+" • "+sale.mode,15f,cyan,true))
            c.addView(label(SimpleDateFormat("dd/MM/yyyy HH:mm",Locale("id","ID")).format(Date(sale.start))+" – "+SimpleDateFormat("dd/MM/yyyy HH:mm",Locale("id","ID")).format(Date(sale.end)),12f,muted))
            c.addView(label(sale.minutes.toString()+" menit • Kasir: "+sale.employee,12f,muted))
            c.addView(label("TAGIHAN TV: Rp"+rupiah(sale.amount),16f,green,true))
            c.addView(btn("HAPUS TAGIHAN INI",red){
                AlertDialog.Builder(this).setTitle("Hapus tagihan "+tvName+"?")
                    .setMessage("Tanggal: "+SimpleDateFormat("dd/MM/yyyy HH:mm",Locale("id","ID")).format(Date(sale.at))+"\nNominal TV: Rp"+rupiah(sale.amount)+"\n\nHanya catatan tagihan TV Reguler ini yang dihapus. Penjualan F&B, stok, pembayaran, dan tagihan TV lain tidak dihapus.")
                    .setNegativeButton("BATAL",null)
                    .setPositiveButton("YA, HAPUS"){_,_->
                        if(role!="Owner"){Toast.makeText(this,"Hanya Owner yang boleh menghapus",Toast.LENGTH_LONG).show();return@setPositiveButton}
                        val current=relaySales()
                        val index=current.indexOfFirst{it.at==sale.at&&it.relay==sale.relay&&it.start==sale.start&&it.end==sale.end&&it.amount==sale.amount&&it.employee==sale.employee}
                        if(index<0){Toast.makeText(this,"Tagihan sudah berubah. Buka ulang laporan.",Toast.LENGTH_LONG).show();return@setPositiveButton}
                        current.removeAt(index)
                        prefs.edit().putString("relay_tv_sales",current.joinToString("\n"){listOf(it.at,it.relay,it.mode,it.start,it.end,it.minutes,it.amount,it.employee.replace("|","/"),it.unit.replace("|","/")).joinToString("|")}).apply()
                        Toast.makeText(this,"Satu tagihan TV Reguler dihapus. Total laporan diperbarui.",Toast.LENGTH_LONG).show()
                        openReportPagePopup("RINCIAN TAGIHAN TV REGULER"){relayTransactionDeletePage(from,to,cashier)}
                    }.show()
            })
            content.addView(c);gap(content,6)
        }
        content.addView(btn("KEMBALI KE LAPORAN",panel){reportsPage()})
    }
'''
if 'private fun relayTransactionDeletePage(' not in s:
    marker='    private fun reportsPage(){'
    if marker not in s:raise SystemExit("reportsPage insertion point missing")
    s=s.replace(marker,helper+chr(10)+marker,1)

button='''        if(role=="Owner")content.addView(btn("RINCIAN & HAPUS TRANSAKSI PS",red){openReportPagePopup("RINCIAN & HAPUS TRANSAKSI PS"){psTransactionDetailsPage()}})'''
relay='''        if(role=="Owner")content.addView(btn("RINCIAN & HAPUS TAGIHAN TV REGULER",red){openReportPagePopup("RINCIAN TAGIHAN TV REGULER"){relayTransactionDeletePage(a,z,k)}})'''
if relay not in s:
    if button not in s:raise SystemExit("Owner PS delete button anchor missing")
    s=s.replace(button,button+chr(10)+relay,1)

p.write_text(s,encoding="utf-8")
print("ATUR WAKTU 30-minute rounding and Owner-only TV Reguler bill deletion patched")
