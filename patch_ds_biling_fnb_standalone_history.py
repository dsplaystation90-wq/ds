#!/usr/bin/env python3
"""Add searchable, date-filtered standalone F&B history and reprint without reselling."""
from pathlib import Path
import sys

root=Path(sys.argv[1])
p=root/"remote/src/main/java/id/dsgame/remote/MainActivity.kt"
s=p.read_text(encoding="utf-8")

helpers=r'''
    private fun fnbStandaloneBounds():Pair<Long,Long>{
        val startDefault=java.util.Calendar.getInstance().apply{set(java.util.Calendar.HOUR_OF_DAY,0);set(java.util.Calendar.MINUTE,0);set(java.util.Calendar.SECOND,0);set(java.util.Calendar.MILLISECOND,0)}.timeInMillis
        val endDefault=java.util.Calendar.getInstance().apply{set(java.util.Calendar.HOUR_OF_DAY,23);set(java.util.Calendar.MINUTE,59);set(java.util.Calendar.SECOND,59);set(java.util.Calendar.MILLISECOND,999)}.timeInMillis
        return prefs.getLong("fnb_standalone_from",startDefault) to prefs.getLong("fnb_standalone_to",endDefault)
    }
    private fun fnbStandalonePickDate(start:Boolean){
        val bounds=fnbStandaloneBounds()
        val cal=java.util.Calendar.getInstance().apply{timeInMillis=if(start)bounds.first else bounds.second}
        DatePickerDialog(this,{_,year,month,day->
            val value=java.util.Calendar.getInstance().apply{
                set(year,month,day,if(start)0 else 23,if(start)0 else 59,if(start)0 else 59)
                set(java.util.Calendar.MILLISECOND,if(start)0 else 999)
            }.timeInMillis
            prefs.edit().putLong(if(start)"fnb_standalone_from" else "fnb_standalone_to",value).apply()
            fnbStandaloneHistoryPage()
        },cal.get(java.util.Calendar.YEAR),cal.get(java.util.Calendar.MONTH),cal.get(java.util.Calendar.DAY_OF_MONTH)).show()
    }
    private fun fnbStandaloneHistoryPage(){
        val bounds=fnbStandaloneBounds();val from=bounds.first;val to=bounds.second
        val query=(prefs.getString("fnb_standalone_query","")?:"").trim().lowercase(Locale.ROOT)
        title("RIWAYAT PENJUALAN F&B MANDIRI","Transaksi tanpa sewa PS • cari nota lama • cetak ulang tanpa menjual ulang")
        val dates=LinearLayout(this).apply{orientation=LinearLayout.HORIZONTAL}
        dates.addView(btn("DARI "+rptDate(from),blue){fnbStandalonePickDate(true)},LinearLayout.LayoutParams(0,-2,1f))
        dates.addView(btn("SAMPAI "+rptDate(to),blue){fnbStandalonePickDate(false)},LinearLayout.LayoutParams(0,-2,1f))
        content.addView(dates)
        val search=field("Cari nomor nota, produk, atau nama karyawan",prefs.getString("fnb_standalone_query","")?:"")
        content.addView(search)
        val actions=LinearLayout(this).apply{orientation=LinearLayout.HORIZONTAL}
        actions.addView(btn("CARI",green){prefs.edit().putString("fnb_standalone_query",search.text.toString().trim()).apply();fnbStandaloneHistoryPage()},LinearLayout.LayoutParams(0,-2,1f))
        actions.addView(btn("HARI INI",panel){
            val now=java.util.Calendar.getInstance()
            val a=java.util.Calendar.getInstance().apply{timeInMillis=now.timeInMillis;set(java.util.Calendar.HOUR_OF_DAY,0);set(java.util.Calendar.MINUTE,0);set(java.util.Calendar.SECOND,0);set(java.util.Calendar.MILLISECOND,0)}.timeInMillis
            val b=java.util.Calendar.getInstance().apply{timeInMillis=now.timeInMillis;set(java.util.Calendar.HOUR_OF_DAY,23);set(java.util.Calendar.MINUTE,59);set(java.util.Calendar.SECOND,59);set(java.util.Calendar.MILLISECOND,999)}.timeInMillis
            prefs.edit().putLong("fnb_standalone_from",a).putLong("fnb_standalone_to",b).putString("fnb_standalone_query","").apply();fnbStandaloneHistoryPage()
        },LinearLayout.LayoutParams(0,-2,1f))
        content.addView(actions)

        val groups=fnbSales().filter{it.tv.equals("Kasir",true)&&it.orderId in from..to}
            .groupBy{it.orderId}.toList().sortedByDescending{it.first}
            .filter{(_,rows)->query.isBlank()||rows.any{it.product.lowercase(Locale.ROOT).contains(query)||it.employee.lowercase(Locale.ROOT).contains(query)}||("fnb-"+rows.first().orderId).lowercase(Locale.ROOT).contains(query)}
        val totalAll=groups.sumOf{it.second.sumOf{sale->sale.qty*sale.unitPrice}}
        val summary=card()
        summary.addView(label("JUMLAH NOTA: "+groups.size,13f,cyan,true))
        summary.addView(label("TOTAL PENJUALAN: Rp"+rupiah(totalAll),20f,green,true))
        content.addView(summary);gap(content,7)
        if(groups.isEmpty())content.addView(label("Tidak ada transaksi F&B mandiri pada tanggal atau kata kunci ini. Periksa rentang tanggal pencarian.",13f,muted))
        groups.forEach{entry->
            val orderId=entry.first;val rows=entry.second;val first=rows.first()
            val total=rows.sumOf{it.qty*it.unitPrice}
            val billId=prefs.getLong("pay_fnb_order_"+orderId,0L)
            val bill=if(billId>0L)payBill(billId) else null
            val due=if(bill!=null)payDue(bill) else -1
            val paid=if(bill!=null)payCollected(bill.id) else 0
            val stamp=SimpleDateFormat("dd/MM/yyyy HH:mm",Locale("id","ID")).format(Date(orderId))
            val c=card()
            c.addView(label("NOTA FNB-"+orderId,14f,white,true))
            c.addView(label(stamp+" • Kasir: "+first.employee,11f,muted))
            rows.forEach{sale->c.addView(label(sale.product+" × "+sale.qty+" • Rp"+rupiah(sale.qty*sale.unitPrice),12f,white))}
            c.addView(label("TOTAL Rp"+rupiah(total),16f,green,true))
            c.addView(label(if(bill==null)"STATUS PEMBAYARAN: DATA LAMA / TIDAK TERSEDIA" else if(due==0)"STATUS: LUNAS • Dibayar Rp"+rupiah(paid) else if(paid>0)"STATUS: BAYAR SEBAGIAN • Sisa Rp"+rupiah(due) else "STATUS: BELUM LUNAS • Sisa Rp"+rupiah(due),11f,if(bill!=null&&due==0)green else yellow,true))
            c.addView(btn("LIHAT NOTA / CETAK ULANG",green){showReceiptEditor(buildFnbReceipt(rows))})
            content.addView(c);gap(content,6)
        }
        content.addView(btn("KEMBALI KE KELOLA F&B",panel){tab="F&B";foodTvContext=null;render()})
    }
'''
if "private fun fnbStandaloneHistoryPage()" not in s:
    marker="    private fun foodPage(){"
    if s.count(marker)!=1: raise SystemExit("foodPage insertion marker missing or ambiguous")
    s=s.replace(marker,helpers+"\n"+marker,1)

anchor='''        content.addView(btn("RIWAYAT PESANAN & KOREKSI F&B",blue){showFnbHistoryDialog()})'''
replacement='''        content.addView(btn("RIWAYAT PENJUALAN F&B MANDIRI",green){fnbStandaloneHistoryPage()})
        content.addView(btn("RIWAYAT PESANAN & KOREKSI F&B",blue){showFnbHistoryDialog()})'''
if s.count(anchor)!=1:
    if replacement not in s: raise SystemExit("F&B history menu anchor missing or ambiguous")
else:
    s=s.replace(anchor,replacement,1)

checkout=s.find("    private fun checkoutFnbCart()")
end=s.find("\n    private fun ",checkout+10)
if checkout<0 or end<0: raise SystemExit("checkoutFnbCart function not found")
body=s[checkout:end]
required=['saveFnbSales(rows)','putLong("pay_fnb_order_"+fnbOrderId,bill.id)','showReceiptEditor(buildFnbReceipt(added))']
if any(token not in body for token in required):
    raise SystemExit("Standalone checkout persistence / receipt sequence is not as expected; refusing unsafe patch")

p.write_text(s,encoding="utf-8")
print("PASS: searchable/date-filtered standalone F&B history added; receipts can be re-opened and printed without repeating sale or stock deduction.")
