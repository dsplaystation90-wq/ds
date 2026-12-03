#!/usr/bin/env python3
from pathlib import Path
import re,sys
root=Path(sys.argv[1])
p=root/"remote/src/main/java/id/dsgame/remote/MainActivity.kt"
s=p.read_text(encoding="utf-8")
for line in ["import android.app.DatePickerDialog","import android.print.PrintAttributes","import android.print.PrintManager","import android.webkit.WebView","import android.webkit.WebViewClient","import android.util.Base64","import java.util.Calendar"]:
    if line not in s:
        if "import android.app.Activity" not in s: raise SystemExit("Import anchor missing")
        s=s.replace("import android.app.Activity","import android.app.Activity\n"+line,1)
helpers=r'''
    private fun rptDate(t:Long)=SimpleDateFormat("dd/MM/yyyy",Locale("id","ID")).format(Date(t))
    private fun rptBounds():Pair<Long,Long>{
        val a=Calendar.getInstance().apply{set(Calendar.HOUR_OF_DAY,0);set(Calendar.MINUTE,0);set(Calendar.SECOND,0);set(Calendar.MILLISECOND,0)}.timeInMillis
        val b=Calendar.getInstance().apply{set(Calendar.HOUR_OF_DAY,23);set(Calendar.MINUTE,59);set(Calendar.SECOND,59);set(Calendar.MILLISECOND,999)}.timeInMillis
        return prefs.getLong("rpt_from",a) to prefs.getLong("rpt_to",b)
    }
    private fun rptPeriod(month:Boolean){
        val a=Calendar.getInstance().apply{set(Calendar.HOUR_OF_DAY,0);set(Calendar.MINUTE,0);set(Calendar.SECOND,0);set(Calendar.MILLISECOND,0)}
        val b=Calendar.getInstance().apply{set(Calendar.HOUR_OF_DAY,23);set(Calendar.MINUTE,59);set(Calendar.SECOND,59);set(Calendar.MILLISECOND,999)}
        if(month){a.set(Calendar.DAY_OF_MONTH,1);b.set(Calendar.DAY_OF_MONTH,b.getActualMaximum(Calendar.DAY_OF_MONTH))}
        prefs.edit().putString("rpt_mode",if(month)"MONTH" else "DAY").putLong("rpt_from",a.timeInMillis).putLong("rpt_to",b.timeInMillis).apply();render()
    }
    private fun rptPick(start:Boolean){
        val b=rptBounds();val c=Calendar.getInstance().apply{timeInMillis=if(start)b.first else b.second}
        DatePickerDialog(this,{_,y,m,d->
            val v=Calendar.getInstance().apply{set(y,m,d,if(start)0 else 23,if(start)0 else 59,if(start)0 else 59);set(Calendar.MILLISECOND,if(start)0 else 999)}.timeInMillis
            val e=prefs.edit();if(start)e.putLong("rpt_from",v)else e.putLong("rpt_to",v);e.apply();render()
        },c.get(Calendar.YEAR),c.get(Calendar.MONTH),c.get(Calendar.DAY_OF_MONTH)).show()
    }
    private fun rptPs(a:Long,b:Long,k:String)=psSessions().filter{it.timestamp in a..b&&(k.isBlank()||it.employee.equals(k,true))}
    private fun rptFnb(a:Long,b:Long,k:String)=fnbSales().filter{it.orderId in a..b&&(k.isBlank()||it.employee.equals(k,true))}
    private fun rptText(a:Long,b:Long,k:String,prepared:String):String{
        val ps=rptPs(a,b,k);val food=rptFnb(a,b,k);val pt=ps.sumOf{it.amount};val ft=food.sumOf{it.qty*it.unitPrice}
        return buildString{
            appendLine("DS BILING / DS GAME");appendLine("LAPORAN PENDAPATAN RENTAL PS & F&B")
            appendLine("Periode: "+rptDate(a)+" - "+rptDate(b));appendLine("Kasir: "+k.ifBlank{"SEMUA KASIR"});appendLine("Dibuat oleh: "+prepared)
            appendLine("--------------------------------");appendLine("PENDAPATAN RENTAL PS")
            ps.forEach{appendLine(it.tv+" / "+it.psUnit+" • "+it.minutes+" menit • Rp"+rupiah(it.amount)+" • "+it.employee)}
            appendLine("TOTAL RENTAL PS: Rp"+rupiah(pt));appendLine("--------------------------------");appendLine("PENJUALAN F&B")
            food.groupBy{it.product}.forEach{(n,rows)->appendLine(n+" • "+rows.sumOf{it.qty}+" pcs • Rp"+rupiah(rows.sumOf{it.qty*it.unitPrice}))}
            appendLine("TOTAL F&B: Rp"+rupiah(ft));appendLine("--------------------------------");appendLine("TOTAL PENDAPATAN: Rp"+rupiah(pt+ft))
            appendLine("--------------------------------");appendLine("SISA STOK F&B SAAT CETAK")
            products().forEach{appendLine(it.name+": "+it.stock+" pcs")}
            appendLine("--------------------------------");appendLine("Tanda tangan kasir: ______________");appendLine("Pemeriksa: _______________________")
        }
    }
    private fun rptArchive(kind:String,a:Long,b:Long,k:String,prepared:String):String{
        val text=rptText(a,b,k,prepared);val ps=rptPs(a,b,k).sumOf{it.amount};val food=rptFnb(a,b,k).sumOf{it.qty*it.unitPrice}
        val encoded=Base64.encodeToString(text.toByteArray(Charsets.UTF_8),Base64.NO_WRAP)
        val line=listOf(System.currentTimeMillis(),kind,k.replace("|","/"),ps,food,encoded).joinToString("|")
        val old=prefs.getString("rpt_archive","")?:""
        prefs.edit().putString("rpt_archive",listOf(old,line).filter{it.isNotBlank()}.joinToString("\n")).apply()
        return text
    }
    private fun rptPrintA4(text:String){
        val w=WebView(this);val safe=text.replace("&","&amp;").replace("<","&lt;").replace(">","&gt;")
        val html="<html><head><meta charset='utf-8'><style>body{font-family:Arial;padding:24px}pre{white-space:pre-wrap;font:11pt Arial;line-height:1.4}</style></head><body><h2 align='center'>DS BILING</h2><pre>"+safe+"</pre></body></html>"
        w.webViewClient=object:WebViewClient(){override fun onPageFinished(view:WebView?,url:String?){
            try{(getSystemService(PRINT_SERVICE) as PrintManager).print("Laporan DS BILING",w.createPrintDocumentAdapter("DS-BILING-Laporan"),PrintAttributes.Builder().setMediaSize(PrintAttributes.MediaSize.ISO_A4).setColorMode(PrintAttributes.COLOR_MODE_MONOCHROME).build())}
            catch(e:Exception){Toast.makeText(this@MainActivity,"Cetak A4 gagal: "+e.message,Toast.LENGTH_LONG).show()}
        }}
        w.loadDataWithBaseURL(null,html,"text/html","UTF-8",null)
    }
    private fun rptArchivePage(){
        title("Arsip Laporan","Laporan shift dan harian yang tersimpan")
        val rows=(prefs.getString("rpt_archive","")?:"").lines().filter{it.isNotBlank()}.sortedByDescending{it.substringBefore("|").toLongOrNull()?:0L}
        if(rows.isEmpty())content.addView(label("Belum ada arsip laporan.",13f,muted))
        rows.forEach{line->
            val a=line.split("|",limit=6)
            if(a.size==6){
                val date=SimpleDateFormat("dd/MM/yyyy HH:mm",Locale("id","ID")).format(Date(a[0].toLongOrNull()?:0L))
                content.addView(btn(a[1]+" • "+a[2]+" • "+date+" • Total Rp"+rupiah((a[3].toIntOrNull()?:0)+(a[4].toIntOrNull()?:0)),blue){
                    try{val t=String(Base64.decode(a[5],Base64.DEFAULT),Charsets.UTF_8);AlertDialog.Builder(this).setTitle("Laporan "+a[1]).setMessage(t).setPositiveButton("Thermal"){_,_->printReceipt(t)}.setNeutralButton("A4"){_,_->rptPrintA4(t)}.setNegativeButton("Tutup",null).show()}catch(_:Exception){}
                })
            }
        }
        content.addView(btn("Kembali",panel){bills()})
    }
    private fun rptCloseShift(){
        // Semua jalur tutup shift wajib melewati hitung stok fisik yang sama.
        closeShift()
    }
    private fun transactionHistoryPage(){
        val bounds=rptBounds();val from=bounds.first;val to=bounds.second
        val cashier=prefs.getString("rpt_filter","")?:""
        title("Riwayat Transaksi","Semua transaksi rental PS dan F&B pada periode terpilih")
        content.addView(label("PERIODE "+rptDate(from)+" - "+rptDate(to),12f,cyan,true))
        content.addView(label("KASIR "+cashier.ifBlank{"SEMUA KASIR"},12f,muted))
        val ps=psSessions().filter{it.timestamp in from..to&&(cashier.isBlank()||it.employee.equals(cashier,true))}
        val food=fnbSales().filter{it.orderId in from..to&&(cashier.isBlank()||it.employee.equals(cashier,true))}
        data class HistoryRow(val time:Long,val heading:String,val detail:String,val amount:Int)
        val rows=mutableListOf<HistoryRow>()
        ps.forEach{sale->
            rows.add(HistoryRow(sale.timestamp,"RENTAL PS • "+sale.tv,
                sale.psUnit+" • "+sale.minutes+" menit • Kasir: "+sale.employee,sale.amount))
        }
        food.groupBy{it.orderId}.forEach{(order,items)->
            val first=items.first()
            rows.add(HistoryRow(order,"PENJUALAN F&B • "+first.tv,
                items.joinToString(", "){it.product+" x"+it.qty}+" • Kasir: "+first.employee,
                items.sumOf{it.qty*it.unitPrice}))
        }
        rows.sortedByDescending{it.time}.forEach{entry->
            val card=card()
            card.addView(label(SimpleDateFormat("dd/MM/yyyy HH:mm",Locale("id","ID")).format(Date(entry.time)),11f,muted,true))
            card.addView(label(entry.heading,13f,white,true))
            card.addView(label(entry.detail,12f,muted))
            card.addView(label("TOTAL Rp"+rupiah(entry.amount),14f,green,true))
            content.addView(card)
        }
        if(rows.isEmpty())content.addView(label("Belum ada transaksi pada periode dan filter kasir ini.",13f,muted))
        content.addView(btn("Kembali ke Laporan",panel){reportsPage()})
    }
    private fun reportsPage(){
        title("Laporan Pendapatan","Rental PS • F&B • total gabungan • sisa stok")
        val b=rptBounds();val a=b.first;val z=b.second
        val filterInput=field("Filter nama kasir (kosong = semua)",prefs.getString("rpt_filter","")?:"")
        val cashierInput=field("Nama kasir pada laporan",prefs.getString("rpt_cashier",prefs.getString("active_shift_employee",user))?:user)
        val mode=prefs.getString("rpt_mode","DAY")?:"DAY"
        val modes=LinearLayout(this).apply{orientation=LinearLayout.HORIZONTAL}
        modes.addView(btn("HARIAN",if(mode=="DAY")green else panel){rptPeriod(false)},LinearLayout.LayoutParams(0,-2,1f))
        modes.addView(btn("BULANAN",if(mode=="MONTH")green else panel){rptPeriod(true)},LinearLayout.LayoutParams(0,-2,1f));content.addView(modes)
        val dates=LinearLayout(this).apply{orientation=LinearLayout.HORIZONTAL}
        dates.addView(btn("DARI "+rptDate(a),blue){rptPick(true)},LinearLayout.LayoutParams(0,-2,1f))
        dates.addView(btn("SAMPAI "+rptDate(z),blue){rptPick(false)},LinearLayout.LayoutParams(0,-2,1f));content.addView(dates)
        content.addView(filterInput);content.addView(cashierInput)
        content.addView(btn("TERAPKAN FILTER",purple){prefs.edit().putString("rpt_filter",filterInput.text.toString().trim()).putString("rpt_cashier",cashierInput.text.toString().trim()).apply();render()})
        val k=prefs.getString("rpt_filter","")?:"";val prepared=prefs.getString("rpt_cashier",prefs.getString("active_shift_employee",user))?:user
        val ps=rptPs(a,z,k);val food=rptFnb(a,z,k);val pt=ps.sumOf{it.amount};val ft=food.sumOf{it.qty*it.unitPrice}
        content.addView(label("PERIODE "+rptDate(a)+" - "+rptDate(z),12f,muted,true))
        content.addView(label("KASIR "+k.ifBlank{"SEMUA KASIR"}+" • DICATAT OLEH "+prepared,12f,cyan,true))
        val sum=card();sum.addView(label("PENDAPATAN RENTAL PS",12f,muted,true));sum.addView(label("Rp"+rupiah(pt),22f,green,true))
        sum.addView(label("PENDAPATAN F&B",12f,muted,true));sum.addView(label("Rp"+rupiah(ft),22f,green,true))
        sum.addView(label("TOTAL PENDAPATAN",13f,white,true));sum.addView(label("Rp"+rupiah(pt+ft),26f,cyan,true));content.addView(sum)
        content.addView(label("RINCIAN F&B",15f,white,true))
        food.groupBy{it.product}.forEach{(n,items)->content.addView(label(n+" • "+items.sumOf{it.qty}+" pcs • Rp"+rupiah(items.sumOf{it.qty*it.unitPrice}),13f,muted))}
        if(food.isEmpty())content.addView(label("Belum ada penjualan F&B.",12f,muted))
        content.addView(label("SISA STOK F&B SAAT INI",15f,white,true))
        products().forEach{p->content.addView(label(p.name+" • "+p.stock+" pcs",13f,if(p.stock<=5)red else muted))}
        content.addView(label("Transaksi PS: "+ps.size+" sesi • Transaksi F&B: "+food.size,12f,muted))
        content.addView(btn("SIMPAN LAPORAN PERIODE",purple){rptArchive(if(mode=="MONTH")"BULANAN" else "HARIAN",a,z,k,prepared);Toast.makeText(this,"Laporan disimpan ke arsip",Toast.LENGTH_SHORT).show()})
        content.addView(btn("TUTUP SHIFT + SIMPAN LAPORAN KASIR",red){rptCloseShift()})
        content.addView(btn("ARSIP LAPORAN",panel){rptArchivePage()})
        content.addView(btn("RIWAYAT SEMUA TRANSAKSI PS + F&B",blue){transactionHistoryPage()})
        val report=rptText(a,z,k,prepared);val row=LinearLayout(this).apply{orientation=LinearLayout.HORIZONTAL}
        row.addView(btn("PRINT THERMAL",green){printReceipt(report)},LinearLayout.LayoutParams(0,-2,1f))
        row.addView(btn("PRINT A4",blue){rptPrintA4(report)},LinearLayout.LayoutParams(0,-2,1f));content.addView(row)
    }
'''

daily_helpers=r'''
    private fun archiveYesterdayAutomatically(){
        val today=Calendar.getInstance()
        val day=Calendar.getInstance().apply{add(Calendar.DAY_OF_MONTH,-1);set(Calendar.HOUR_OF_DAY,0);set(Calendar.MINUTE,0);set(Calendar.SECOND,0);set(Calendar.MILLISECOND,0)}
        val from=day.timeInMillis
        day.set(Calendar.HOUR_OF_DAY,23);day.set(Calendar.MINUTE,59);day.set(Calendar.SECOND,59);day.set(Calendar.MILLISECOND,999)
        val to=day.timeInMillis
        val key=SimpleDateFormat("yyyyMMdd",Locale.US).format(Date(from))
        if((prefs.getString("rpt_auto_day_key","")?: "")==key)return
        rptArchive("AKHIR HARI",from,to,"","SISTEM / OWNER")
        prefs.edit().putString("rpt_auto_day_key",key).apply()
    }
    private fun scheduleAutomaticDailyReport(){
        val handler=android.os.Handler(android.os.Looper.getMainLooper())
        val task=object:Runnable{
            override fun run(){
                try{archiveYesterdayAutomatically()}catch(e:Exception){android.util.Log.e("DSBILING_REPORT","Auto daily report failed",e)}
                handler.postDelayed(this,60000L)
            }
        }
        handler.post(task)
    }
'''
if "private fun archiveYesterdayAutomatically()" not in s:
    mark="    private fun dashboard(){"
    if mark not in s: raise SystemExit("Dashboard insertion marker missing for automatic daily report")
    s=s.replace(mark,daily_helpers+"\n"+mark,1)
# Start the daily archive checker when the app launches; it also catches up after a device/app restart.
oncreate='override fun onCreate(savedInstanceState:Bundle?){super.onCreate(savedInstanceState);ensureDefaults();showLogin()}'
if oncreate in s and "scheduleAutomaticDailyReport()" not in s:
    s=s.replace(oncreate,'override fun onCreate(savedInstanceState:Bundle?){super.onCreate(savedInstanceState);ensureDefaults();scheduleAutomaticDailyReport();showLogin()}',1)

if "private fun reportsPage()" not in s:
    marker="    private fun dashboard(){"
    if marker not in s: raise SystemExit("Dashboard insertion marker missing")
    s=s.replace(marker,helpers+"\n"+marker,1)
s,n=re.subn(r'    private fun bills\(\)\s*\{.*?\n    \}','    private fun bills(){\n        reportsPage()\n    }',s,count=1,flags=re.S)
if n!=1: raise SystemExit("Existing bills() report page not found")
if "private fun printReceipt(text:String)" not in s: raise SystemExit("Bluetooth thermal print method missing")
p.write_text(s,encoding="utf-8")
print("DS BILING reports installed")
