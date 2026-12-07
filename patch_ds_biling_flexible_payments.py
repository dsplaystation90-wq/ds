from pathlib import Path
import sys,re
p=Path(sys.argv[1])/"remote/src/main/java/id/dsgame/remote/MainActivity.kt"
s=p.read_text(encoding="utf-8")
if "private data class PayBill" in s:
    print("Flexible payment module already present")
    raise SystemExit(0)
helpers=r'''
    private data class PayBill(val id:Long,val created:Long,val tv:String,val employee:String,val ps:Int,val fnb:Int)
    private data class PayEntry(val at:Long,val shift:Long,val employee:String,val billId:Long,val payer:String,val amount:Int,val method:String,val allocation:String,val note:String)
    private fun payBills():MutableList<PayBill> = (prefs.getString("pay_bills","")?: "").lines().filter{it.isNotBlank()}.mapNotNull{line->
        val a=line.split("|")
        if(a.size>=6)PayBill(a[0].toLongOrNull()?:0L,a[1].toLongOrNull()?:0L,a[2],a[3],a[4].toIntOrNull()?:0,a[5].toIntOrNull()?:0)else null
    }.toMutableList()
    private fun savePayBills(rows:List<PayBill>){prefs.edit().putString("pay_bills",rows.joinToString("\n"){listOf(it.id,it.created,it.tv.replace("|","/"),it.employee.replace("|","/"),it.ps,it.fnb).joinToString("|")}).apply()}
    private fun payEntries():MutableList<PayEntry> = (prefs.getString("pay_entries","")?: "").lines().filter{it.isNotBlank()}.mapNotNull{line->
        val a=line.split("|")
        if(a.size>=9)PayEntry(a[0].toLongOrNull()?:0L,a[1].toLongOrNull()?:0L,a[2],a[3].toLongOrNull()?:0L,
            try{String(android.util.Base64.decode(a[4],android.util.Base64.DEFAULT),Charsets.UTF_8)}catch(_:Exception){""},
            a[5].toIntOrNull()?:0,a[6],a[7],try{String(android.util.Base64.decode(a[8],android.util.Base64.DEFAULT),Charsets.UTF_8)}catch(_:Exception){""})else null
    }.toMutableList()
    private fun savePayEntries(rows:List<PayEntry>){prefs.edit().putString("pay_entries",rows.joinToString("\n"){r->
        listOf(r.at,r.shift,r.employee.replace("|","/"),r.billId,
            android.util.Base64.encodeToString(r.payer.toByteArray(Charsets.UTF_8),android.util.Base64.NO_WRAP),
            r.amount,r.method,r.allocation,
            android.util.Base64.encodeToString(r.note.toByteArray(Charsets.UTF_8),android.util.Base64.NO_WRAP)).joinToString("|")
    }).apply()}
    private fun payBill(id:Long)=payBills().firstOrNull{it.id==id}
    private fun payTotal(b:PayBill)=b.ps+b.fnb
    private fun payCollected(id:Long)=payEntries().filter{it.billId==id}.sumOf{it.amount}
    private fun payAllocated(id:Long):Pair<Int,Int>{
        var ps=0;var fnb=0
        payEntries().filter{it.billId==id}.sortedBy{it.at}.forEach{e->
            when(e.allocation){
                "PS"->ps+=e.amount
                "F&B"->fnb+=e.amount
                else->{val toPs=e.amount.coerceAtMost((payBill(id)?.ps?:0)-ps).coerceAtLeast(0);ps+=toPs;fnb+=(e.amount-toPs)}
            }
        }
        return ps to fnb
    }
    private fun payDuePs(b:PayBill):Int=(b.ps-payAllocated(b.id).first).coerceAtLeast(0)
    private fun payDueFnb(b:PayBill):Int=(b.fnb-payAllocated(b.id).second).coerceAtLeast(0)
    private fun payDue(b:PayBill)=(payTotal(b)-payCollected(b.id)).coerceAtLeast(0)
    private fun payEnsureBill(tv:String):PayBill{
        val key="pay_active_bill_"+tv
        val oldId=prefs.getLong(key,0L)
        val old=payBill(oldId)
        // Selama sesi TV masih menunjuk tagihan ini, F&B tetap masuk ke tagihan
        // yang sama walaupun biaya PS sudah dibayar lunas lebih dahulu.
        if(old!=null)return old
        val now=System.currentTimeMillis()
        val bill=PayBill(now,now,tv,user,0,0)
        val rows=payBills();rows.add(bill);savePayBills(rows);prefs.edit().putLong(key,now).apply()
        return bill
    }
    private fun payAddPs(tv:String,amount:Int){
        if(amount<=0)return
        val key="pay_active_bill_"+tv
        val activeId=prefs.getLong(key,0L)
        val active=payBill(activeId)
        val started=prefs.getLong("bill_started_"+tv,0L)
        val rows=payBills()
        // Panggilan recordPsSession saat tambah waktu menambah nilai pada tagihan
        // sesi berjalan. Waktu mulai yang lebih baru menandakan pelanggan/sesi baru.
        if(active!=null && started>0L && started<=active.created){
            val i=rows.indexOfFirst{it.id==active.id}
            if(i>=0){rows[i]=rows[i].copy(ps=rows[i].ps+amount,employee=user);savePayBills(rows);return}
        }
        val now=maxOf(System.currentTimeMillis(),(rows.maxOfOrNull{it.id}?:0L)+1L)
        val bill=PayBill(now,now,tv,user,amount,0)
        rows.add(bill);savePayBills(rows)
        prefs.edit().putLong(key,now).apply()
    }
    private fun payCorrectLatestPsSession(tv:String,minutes:Int,unit:PsUnit):Boolean{
        if(minutes<=0)return false
        val activeId=prefs.getLong("pay_active_bill_"+tv,0L)
        val bill=payBill(activeId)?:return false
        val raw=(prefs.getString("ps_sessions","")?: "").lines().filter{it.isNotBlank()}.toMutableList()
        var index=-1
        var oldAmount=0
        var oldTimestamp=0L
        for(i in raw.indices){
            val a=raw[i].split("|")
            if(a.size>=9 && a[3]==tv && a[6].equals(user,true) && (a[0].toLongOrNull()?:0L)>=bill.created-300000L){
                index=i;oldAmount=a[5].toIntOrNull()?:0;oldTimestamp=a[0].toLongOrNull()?:0L
            }
        }
        if(index<0)return false
        val rate=unit.hourlyRate
        val newAmount=dsHalfHourPrice(rate,minutes)
        val delta=newAmount-oldAmount
        val newBillPs=(bill.ps+delta).coerceAtLeast(0)
        if(payAllocated(bill.id).first>newBillPs){
            Toast.makeText(this,"Koreksi ditolak: pembayaran PS yang sudah diterima melebihi harga baru. Periksa pembayaran dahulu.",Toast.LENGTH_LONG).show()
            return false
        }
        val fields=raw[index].split("|").toMutableList()
        fields[4]=minutes.toString();fields[5]=newAmount.toString();fields[8]=rate.toString()
        raw[index]=fields.joinToString("|")
        prefs.edit().putString("ps_sessions",raw.joinToString("\\n")).apply()
        val receipt=(prefs.getString("ps_receipt_rows","")?: "").lines().filter{it.isNotBlank()}.toMutableList()
        val ri=receipt.indexOfFirst{(it.substringBefore("|").toLongOrNull()?:-1L)==oldTimestamp}
        if(ri>=0){
            val rr=receipt[ri].split("|").toMutableList()
            if(rr.size>=6){rr[3]=minutes.toString();rr[4]=rate.toString();rr[5]=newAmount.toString();receipt[ri]=rr.joinToString("|")}
            prefs.edit().putString("ps_receipt_rows",receipt.joinToString("\\n")).apply()
        }
        val bills=payBills();val bi=bills.indexOfFirst{it.id==bill.id}
        if(bi>=0){bills[bi]=bills[bi].copy(ps=newBillPs,employee=user);savePayBills(bills)}
        return true
    }
    private fun payAddFnb(tv:String,amount:Int){
        if(amount<=0)return
        val bill=payEnsureBill(tv)
        val rows=payBills();val i=rows.indexOfFirst{it.id==bill.id}
        if(i>=0){rows[i]=rows[i].copy(fnb=rows[i].fnb+amount,employee=user);savePayBills(rows)}
    }
    private fun payAdjustFnbOrder(orderId:Long,delta:Int):Boolean{
        val billId=prefs.getLong("pay_fnb_order_"+orderId,0L)
        if(billId<=0L)return true
        val bill=payBill(billId)?:return false
        val next=(bill.fnb+delta).coerceAtLeast(0)
        if(payAllocated(bill.id).second>next){
            Toast.makeText(this,"Perubahan ditolak: pembayaran F&B sudah melebihi total baru. Periksa tagihan dan pembayaran.",Toast.LENGTH_LONG).show()
            return false
        }
        val rows=payBills();val i=rows.indexOfFirst{it.id==billId}
        if(i>=0){rows[i]=rows[i].copy(fnb=next,employee=user);savePayBills(rows)}
        return true
    }
    private fun payBillReceipt(b:PayBill,entry:PayEntry):String{
        val total=payTotal(b);val paid=payCollected(b.id);val due=payDue(b)
        return buildString{
            appendLine("DS BILING • DS GAME");appendLine("BUKTI PEMBAYARAN")
            appendLine("No: "+b.id);appendLine("TV / Tagihan: "+b.tv)
            appendLine("Pembayar: "+entry.payer);appendLine("Kasir: "+entry.employee)
            appendLine("Waktu: "+SimpleDateFormat("dd/MM/yyyy HH:mm",Locale("id","ID")).format(Date(entry.at)))
            appendLine("--------------------------------")
            appendLine("Total PS: Rp"+rupiah(b.ps));appendLine("Total F&B: Rp"+rupiah(b.fnb))
            appendLine("TOTAL TAGIHAN: Rp"+rupiah(total))
            appendLine("Pembayaran ini: Rp"+rupiah(entry.amount))
            appendLine("Metode: "+entry.method+" • Alokasi: "+entry.allocation)
            appendLine("Total dibayar: Rp"+rupiah(paid))
            appendLine("SISA TAGIHAN: Rp"+rupiah(due))
            appendLine(if(due==0)"STATUS: LUNAS" else if(paid>0)"STATUS: BAYAR SEBAGIAN" else "STATUS: BELUM LUNAS")
            if(entry.note.isNotBlank())appendLine("Catatan: "+entry.note)
            appendLine("--------------------------------");appendLine("Terima kasih • DS GAME")
        }
    }
    private fun payBillsPage(){
        title("TAGIHAN & PEMBAYARAN","Bayar di awal, mencicil, atau lunas setelah bermain • Tunai / QRIS")
        val bills=payBills().sortedByDescending{it.created}
        val open=bills.filter{payDue(it)>0}
        val totalDue=open.sumOf{payDue(it)}
        val today=Calendar.getInstance().apply{set(Calendar.HOUR_OF_DAY,0);set(Calendar.MINUTE,0);set(Calendar.SECOND,0);set(Calendar.MILLISECOND,0)}.timeInMillis
        val received=payEntries().filter{it.at>=today}
        val cash=received.filter{it.method=="TUNAI"}.sumOf{it.amount}
        val qris=received.filter{it.method=="QRIS"}.sumOf{it.amount}
        val summary=card()
        summary.addView(label("TAGIHAN BELUM LUNAS: "+open.size,13f,muted,true))
        summary.addView(label("SISA PIUTANG: Rp"+rupiah(totalDue),22f,red,true))
        summary.addView(label("PEMBAYARAN HARI INI • TUNAI Rp"+rupiah(cash)+" • QRIS Rp"+rupiah(qris),12f,cyan,true))
        content.addView(summary)
        content.addView(btn("+ TAGIHAN F&B / KASIR BARU",blue){payCreateStandaloneBill()})
        content.addView(label("TAGIHAN BERJALAN / BELUM LUNAS",15f,white,true))
        open.forEach{b->
            val paid=payCollected(b.id);val due=payDue(b)
            val c=card()
            c.addView(label(b.tv+" • "+SimpleDateFormat("dd/MM HH:mm",Locale("id","ID")).format(Date(b.created)),15f,white,true))
            c.addView(label("PS Rp"+rupiah(b.ps)+" • F&B Rp"+rupiah(b.fnb),12f,muted))
            c.addView(label("Total Rp"+rupiah(payTotal(b))+" • Dibayar Rp"+rupiah(paid),13f,green,true))
            c.addView(label("SISA Rp"+rupiah(due),18f,red,true))
            c.addView(btn("TERIMA PEMBAYARAN",green){payReceiveDialog(b.id)})
            c.addView(btn("RIWAYAT PEMBAYARAN",panel){payHistoryPage(b.id)})
            content.addView(c);gap(content,7)
        }
        if(open.isEmpty())content.addView(label("Tidak ada tagihan yang belum lunas.",13f,muted))
        content.addView(label("TAGIHAN LUNAS TERAKHIR",15f,white,true))
        bills.filter{payDue(it)==0 && payCollected(it.id)>0}.take(8).forEach{b->
            content.addView(btn(b.tv+" • LUNAS Rp"+rupiah(payTotal(b)),panel){payHistoryPage(b.id)})
        }
        content.addView(btn("KEMBALI",panel){render()})
    }
    private fun payCreateStandaloneBill(){
        val amount=field("Total tagihan F&B / lainnya (Rp)","",true)
        val titleInput=field("Nama tagihan / TV / pelanggan","Kasir")
        val box=dialogColumn();box.addView(amount);box.addView(titleInput)
        AlertDialog.Builder(this).setTitle("Buat Tagihan Baru").setView(box).setPositiveButton("BUAT TAGIHAN"){_,_->
            val n=amount.text.toString().toIntOrNull()?:0;val name=titleInput.text.toString().trim().ifBlank{"Kasir"}
            if(n<=0){Toast.makeText(this,"Nominal tagihan harus lebih dari nol",Toast.LENGTH_SHORT).show();return@setPositiveButton}
            val now=System.currentTimeMillis();val b=PayBill(now,now,name,user,0,n)
            val rows=payBills();rows.add(b);savePayBills(rows);payReceiveDialog(b.id)
        }.setNegativeButton("BATAL",null).show()
    }
    private fun payReceiveDialog(id:Long){
        val b=payBill(id)?:return
        val due=payDue(b)
        if(due<=0){Toast.makeText(this,"Tagihan sudah lunas",Toast.LENGTH_SHORT).show();return}
        val payer=field("Nama pembayar (boleh nama salah satu teman)")
        val amount=field("Nominal yang dibayar (Rp)",due.toString(),true)
        val method=Spinner(this).apply{adapter=ArrayAdapter(this@MainActivity,android.R.layout.simple_spinner_dropdown_item,listOf("TUNAI","QRIS"))}
        val allocation=Spinner(this).apply{adapter=ArrayAdapter(this@MainActivity,android.R.layout.simple_spinner_dropdown_item,listOf("GABUNGAN PS + F&B","PS","F&B"))}
        val note=field("Catatan / nomor referensi QRIS (opsional)")
        val box=dialogColumn()
        box.addView(label("Tagihan "+b.tv+" • Total Rp"+rupiah(payTotal(b))+" • Sisa Rp"+rupiah(due),13f,cyan,true))
        listOf(android.widget.TextView(this).apply{text="Nama pembayar"},payer,
            android.widget.TextView(this).apply{text="Metode pembayaran"},method,
            android.widget.TextView(this).apply{text="Alokasi pembayaran"},allocation,
            android.widget.TextView(this).apply{text="Nominal diterima"},amount,note).forEach{box.addView(it);gap(box,5)}
        AlertDialog.Builder(this).setTitle("Terima Pembayaran").setView(ScrollView(this).apply{addView(box)})
            .setPositiveButton("SIMPAN PEMBAYARAN"){_,_->
                val n=amount.text.toString().toIntOrNull()?:0
                val who=payer.text.toString().trim()
                val chosen=method.selectedItem.toString()
                val allocationName=allocation.selectedItem.toString()
                val categoryDue=when(allocationName){"PS"->payDuePs(b);"F&B"->payDueFnb(b);else->due}
                if(n<=0||n>categoryDue||who.isBlank()){Toast.makeText(this,"Isi nama dan nominal. Pembayaran tidak boleh melebihi sisa kategori yang dipilih.",Toast.LENGTH_LONG).show();return@setPositiveButton}
                if(chosen=="QRIS"){
                    AlertDialog.Builder(this).setTitle("Konfirmasi QRIS").setMessage("Pastikan pembayaran QRIS benar-benar sudah masuk ke rekening/merchant DS GAME. Catatan atau nomor referensi tidak menggantikan konfirmasi ini.")
                        .setPositiveButton("SUDAH DITERIMA"){_,_->paySaveEntry(b,who,n,chosen,allocationName,note.text.toString())}
                        .setNegativeButton("BELUM DITERIMA",null).show()
                }else paySaveEntry(b,who,n,chosen,allocationName,note.text.toString())
            }.setNegativeButton("BATAL",null).show()
    }
    private fun paySaveEntry(b:PayBill,payer:String,amount:Int,method:String,allocation:String,note:String){
        val allowed=when(allocation){"PS"->payDuePs(b);"F&B"->payDueFnb(b);else->payDue(b)}
        if(amount<=0||amount>allowed){Toast.makeText(this,"Nominal pembayaran melebihi sisa kategori. Periksa tagihan kembali.",Toast.LENGTH_LONG).show();return}
        val now=System.currentTimeMillis()
        val shift=prefs.getLong("active_shift_started_at",prefs.getLong("shift_started_at",0L))
        val entry=PayEntry(now,shift,user,b.id,payer,amount,method,allocation,note.trim())
        val rows=payEntries();rows.add(entry);savePayEntries(rows)
        val receipt=payBillReceipt(b,entry)
        showReceiptEditor(receipt)
        render()
    }
    private fun payHistoryPage(id:Long){
        val b=payBill(id)?:return
        title("RIWAYAT PEMBAYARAN",b.tv+" • Tagihan "+b.id)
        val rows=payEntries().filter{it.billId==id}.sortedBy{it.at}
        content.addView(label("Total PS: Rp"+rupiah(b.ps)+" • Total F&B: Rp"+rupiah(b.fnb),13f,muted))
        content.addView(label("TOTAL TAGIHAN: Rp"+rupiah(payTotal(b)),18f,white,true))
        rows.forEachIndexed{i,e->
            val c=card()
            c.addView(label("PEMBAYARAN "+(i+1)+" • "+e.method,14f,cyan,true))
            c.addView(label("Rp"+rupiah(e.amount)+" • "+e.allocation,18f,green,true))
            c.addView(label("Pembayar: "+e.payer+" • Kasir: "+e.employee,12f,muted))
            c.addView(label(SimpleDateFormat("dd/MM/yyyy HH:mm",Locale("id","ID")).format(Date(e.at)),11f,muted))
            if(e.note.isNotBlank())c.addView(label("Catatan: "+e.note,11f,muted))
            c.addView(btn("CETAK BUKTI",panel){showReceiptEditor(payBillReceipt(b,e))})
            content.addView(c)
        }
        content.addView(label("Total dibayar: Rp"+rupiah(payCollected(id)),15f,green,true))
        content.addView(label("SISA: Rp"+rupiah(payDue(b)),20f,red,true))
        content.addView(btn("KEMBALI KE TAGIHAN",panel){payBillsPage()})
    }
    private fun payShiftTotals(start:Long,employee:String):Pair<Int,Int>{
        val rows=payEntries().filter{it.at>=start&&it.employee.equals(employee,true)}
        return rows.filter{it.method=="TUNAI"}.sumOf{it.amount} to rows.filter{it.method=="QRIS"}.sumOf{it.amount}
    }
'''
# Insert helper block before recordPsSession.
anchor="    private fun recordPsSession("
if anchor not in s: raise SystemExit("recordPsSession anchor missing")
s=s.replace(anchor,helpers+"\n"+anchor,1)
# Attach PS charges to a parent bill as they are recorded.
needle='''        prefs.edit().putString("ps_sessions",if(old.isBlank())line else "$old\\n$line").apply()
    }'''
replacement='''        prefs.edit().putString("ps_sessions",if(old.isBlank())line else "$old\\n$line").apply()
        payAddPs(tv,amount)
    }'''
if needle not in s: raise SystemExit("PS session persistence anchor missing")
s=s.replace(needle,replacement,1)
# Attach F&B to the same TV bill where possible; otherwise create a separate F&B bill.
needle='''            rows.addAll(added);saveFnbSales(rows)
            fnbCart.clear();fnbCartTv=null;render()'''
replacement='''            rows.addAll(added);saveFnbSales(rows)
            val fnbOrderId=added.firstOrNull()?.orderId?:System.currentTimeMillis()
            val bill=if(linkedToRental)payEnsureBill(tv) else {
                val billTime=System.currentTimeMillis()
                val created=PayBill(billTime,billTime,tv,employee,0,0)
                val billRows=payBills();billRows.add(created);savePayBills(billRows);created
            }
            val billRows=payBills();val billIndex=billRows.indexOfFirst{it.id==bill.id}
            if(billIndex>=0){billRows[billIndex]=billRows[billIndex].copy(fnb=billRows[billIndex].fnb+total,employee=employee);savePayBills(billRows)}
            prefs.edit().putLong("pay_fnb_order_"+fnbOrderId,bill.id).apply()
            fnbCart.clear();fnbCartTv=null;render()'''
if needle not in s: raise SystemExit("F&B checkout save anchor missing")
s=s.replace(needle,replacement,1)
# Put a clearly accessible payment button on the main dashboard.
dash='''    private fun dashboard(){
        title("Dashboard TV","Status perangkat dan kontrol rental")'''
if dash not in s: raise SystemExit("Dashboard anchor missing")
s=s.replace(dash,dash+'''
        content.addView(btn("💳 TAGIHAN & PEMBAYARAN",green){payBillsPage()})
''',1)
# Add cash payments only to cash drawer expected. Legacy sales remain in reports, not inferred as cash.
cash_pattern=r'''    private fun cashExpected\(\):Int\{.*?\n    \}'''
new_cash='''    private fun cashExpected():Int{
        val rows=cashShiftRows()
        val start=prefs.getLong("active_shift_started_at",0L)
        val cashReceived=payEntries().filter{it.at>=start && it.employee.equals(user,true) && it.method=="TUNAI"}.sumOf{it.amount}
        val out=rows.filter{it.type=="KELUAR"||it.type=="BELANJA"}.sumOf{it.amount}
        return cashOpening()+cashReceived-out
    }'''
s,n=re.subn(cash_pattern,new_cash,s,count=1,flags=re.S)
if n!=1: raise SystemExit("cashExpected function not found")
# Replace old cash review method with a split cash/QRIS and receivable reconciliation.
cash_review=r'''    private fun cashCloseReview\(\)(?:\:Unit)?\s*\{.*?\n    \}'''
review='''    private fun cashCloseReview(){
        val start=prefs.getLong("active_shift_started_at",0L)
        val (cashReceived,qrisReceived)=payShiftTotals(start,user)
        val expected=cashExpected()
        val actual=field("Uang fisik di laci saat tutup shift (Rp)",expected.toString(),true)
        val rows=cashShiftRows()
        val outgoing=rows.filter{it.type=="KELUAR"||it.type=="BELANJA"}.sumOf{it.amount}
        val outstanding=payBills().filter{it.created>=start}.sumOf{payDue(it)}
        val box=dialogColumn()
        box.addView(label("Saldo awal kas: Rp"+rupiah(cashOpening()),13f,muted))
        box.addView(label("Pembayaran TUNAI diterima: Rp"+rupiah(cashReceived),14f,green,true))
        box.addView(label("Pembayaran QRIS diterima (bukan uang laci): Rp"+rupiah(qrisReceived),14f,cyan,true))
        box.addView(label("Pengeluaran + belanja tunai: Rp"+rupiah(outgoing),13f,red,true))
        box.addView(label("Sisa tagihan / piutang: Rp"+rupiah(outstanding),13f,yellow,true))
        box.addView(label("UANG TUNAI SEHARUSNYA: Rp"+rupiah(expected),18f,white,true))
        box.addView(actual)
        AlertDialog.Builder(this).setTitle("Rekonsiliasi Kas Tutup Shift").setView(box).setPositiveButton("LANJUT HITUNG STOK"){_,_->
            val got=actual.text.toString().toIntOrNull()
            if(got==null||got<0){Toast.makeText(this,"Nominal kas fisik tidak valid",Toast.LENGTH_LONG).show();return@setPositiveButton}
            val difference=got-expected
            cashAdd("CHECK",got,"Tutup shift","Kas seharusnya Rp"+expected+" • fisik Rp"+got+" • selisih "+(if(difference>=0)"lebih " else "kurang ")+rupiah(kotlin.math.abs(difference)))
            prefs.edit().putInt("cash_last_expected",expected).putInt("cash_last_actual",got).putInt("cash_last_difference",difference).putInt("cash_last_qris",qrisReceived).putInt("cash_last_receivable",outstanding).apply()
            stockCountBeforeShiftClose()
        }.setNegativeButton("BATAL",null).show()
    }'''
s,n=re.subn(cash_review,review,s,count=1,flags=re.S)
if n!=1: raise SystemExit("cashCloseReview function not found")
p.write_text(s,encoding="utf-8")
print("Installed shared bills, split PS/F&B, partial and multiple payer payments, cash/QRIS ledger and receipt history")
