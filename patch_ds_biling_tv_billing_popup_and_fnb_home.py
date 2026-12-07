from pathlib import Path
import re
import sys

root = Path(sys.argv[1])
remote = root / "remote/src/main/java/id/dsgame/remote/MainActivity.kt"
s = remote.read_text(encoding="utf-8")

def replace_once(old, new, label):
    global s
    if old not in s:
        raise SystemExit("Target not found: " + label)
    s = s.replace(old, new, 1)

# Persist the selected PS unit, billing mode and allowed timer duration for live billing.
replace_once(
'''                prefs.edit().putLong("bill_started_"+tvName,System.currentTimeMillis()).apply()
                recordPsSession(tvName,duration,unit,price,"Paket Per Jam")''',
'''                prefs.edit().putLong("bill_started_"+tvName,System.currentTimeMillis())
                    .putString("bill_unit_"+tvName,unit.id).putString("bill_mode_"+tvName,"HOURLY")
                    .putInt("bill_limit_minutes_"+tvName,duration).apply()
                recordPsSession(tvName,duration,unit,price,"Paket Per Jam")''',
"hourly session metadata"
)

# Older quick package buttons also carry their unit and fixed time limit.
replace_once(
'''                    prefs.edit().putLong("bill_started_"+tvName,System.currentTimeMillis()).apply()
                    recordPsSession(tvName,60,unit,unit.hourlyRate,"Paket 1 Jam")''',
'''                    prefs.edit().putLong("bill_started_"+tvName,System.currentTimeMillis())
                        .putString("bill_unit_"+tvName,unit.id).putString("bill_mode_"+tvName,"HOURLY")
                        .putInt("bill_limit_minutes_"+tvName,60).apply()
                    recordPsSession(tvName,60,unit,unit.hourlyRate,"Paket 1 Jam")''',
"one-hour quick package metadata"
)
replace_once(
'''                    prefs.edit().putLong("bill_started_"+tvName,System.currentTimeMillis()).apply()
                    recordPsSession(tvName,120,unit,unit.hourlyRate*2,"Paket 2 Jam")''',
'''                    prefs.edit().putLong("bill_started_"+tvName,System.currentTimeMillis())
                        .putString("bill_unit_"+tvName,unit.id).putString("bill_mode_"+tvName,"HOURLY")
                        .putInt("bill_limit_minutes_"+tvName,120).apply()
                    recordPsSession(tvName,120,unit,unit.hourlyRate*2,"Paket 2 Jam")''',
"two-hour quick package metadata"
)

# Reconcile the live LOS total into the same bill when LOS is stopped.
old_pay = """        if(active!=null && started>0L && started<=active.created){
            val i=rows.indexOfFirst{it.id==active.id}
            if(i>=0){rows[i]=rows[i].copy(ps=rows[i].ps+amount,employee=user);savePayBills(rows);return}
        }"""
new_pay = """        if(active!=null && prefs.getString("bill_mode_"+tv,"")=="LOS"){
            val i=rows.indexOfFirst{it.id==active.id}
            if(i>=0){rows[i]=rows[i].copy(ps=maxOf(rows[i].ps,amount),employee=user);savePayBills(rows);return}
        }
        if(active!=null && started>0L && started<=active.created){
            val i=rows.indexOfFirst{it.id==active.id}
            if(i>=0){rows[i]=rows[i].copy(ps=rows[i].ps+amount,employee=user);savePayBills(rows);return}
        }"""
if old_pay not in s: raise SystemExit("PS billing accumulator not found")
s=s.replace(old_pay,new_pay,1)

# Start LOS billing immediately, not only after the customer ends LOS.
replace_once(
'''                    if(prefs.getLong("bill_started_"+tvName,0L)<=0L) prefs.edit().putLong("bill_started_"+tvName,System.currentTimeMillis()).apply()
                    prefs.edit().putLong(key,System.currentTimeMillis()).apply()
                    send("/loss?ps="+URLEncoder.encode(unit.name,"UTF-8"))''',
'''                    if(prefs.getLong("bill_started_"+tvName,0L)<=0L) prefs.edit().putLong("bill_started_"+tvName,System.currentTimeMillis()).apply()
                    prefs.edit().putLong(key,System.currentTimeMillis()).putString("bill_unit_"+tvName,unit.id)
                        .putString("bill_mode_"+tvName,"LOS").apply()
                    payEnsureBill(tvName)
                    send("/loss?ps="+URLEncoder.encode(unit.name,"UTF-8"))''',
"LOS start metadata and bill creation"
)

# Stop LOS with its final calculated amount and freeze the running counter.
replace_once(
'''                    prefs.edit().remove(key).apply();send("/stop")''',
'''                    prefs.edit().remove(key).putString("bill_mode_"+tvName,"STOPPED")
                        .remove("bill_started_"+tvName).apply();send("/stop")''',
"LOS stop freeze"
)

# Ensure a stopped regular session is no longer recalculated as an active timer.
replace_once(
'''            prefs.edit().remove("bill_started_"+tvName).remove("pay_active_bill_"+tvName).apply()''',
'''            prefs.edit().remove("bill_started_"+tvName).remove("pay_active_bill_"+tvName)
                .putString("bill_mode_"+tvName,"STOPPED").apply()''',
"regular stop freeze"
)

helpers = r'''
    private fun liveBillForTv(tvIndex:Int):PayBill? {
        val tvName=names().getOrElse(tvIndex){"TV "+(tvIndex+1)}
        val started=prefs.getLong("bill_started_"+tvName,0L)
        val activeId=prefs.getLong("pay_active_bill_"+tvName,0L)
        var bill=payBill(activeId)
        if(bill==null) bill=payBills().filter{it.tv==tvName}.maxByOrNull{it.created}
        if(bill==null && started>0L) bill=payEnsureBill(tvName)
        val current=bill?:return null

        val units=assignedUnits(tvIndex)
        val unitId=prefs.getString("bill_unit_"+tvName,"") ?: ""
        val unit=units.firstOrNull{it.id==unitId} ?: units.firstOrNull()
        val now=System.currentTimeMillis()
        val losUnit=units.firstOrNull{prefs.getLong("los_started_"+tvIndex+"_"+it.id,0L)>0L}
        val losStarted=if(losUnit==null)0L else prefs.getLong("los_started_"+tvIndex+"_"+losUnit.id,0L)
        val mode=prefs.getString("bill_mode_"+tvName,"") ?: ""
        var livePs:Int?=null

        if(losUnit!=null && losStarted>0L){
            val elapsed=((now-losStarted)/60000L).toInt().coerceAtLeast(1)
            livePs=elapsed*losUnit.losRate
        }else if(started>0L && mode=="HOURLY" && unit!=null){
            val elapsed=((now-started)/60000L).toInt().coerceAtLeast(1)
            val limit=prefs.getInt("bill_limit_minutes_"+tvName,0)
            val billed=if(limit>0) minOf(elapsed,limit) else elapsed
            livePs=dsHalfHourPrice(unit.hourlyRate,billed)
        }

        if(livePs!=null){
            val alreadyPaidPs=payAllocated(current.id).first
            val corrected=livePs.coerceAtLeast(alreadyPaidPs)
            val rows=payBills()
            val idx=rows.indexOfFirst{it.id==current.id}
            if(idx>=0 && rows[idx].ps!=corrected){
                rows[idx]=rows[idx].copy(ps=corrected,employee=user)
                savePayBills(rows)
                return rows[idx]
            }
        }
        return current
    }

    private fun showTvBillDialog(tvIndex:Int){
        val tvName=names().getOrElse(tvIndex){"TV "+(tvIndex+1)}
        val bill=liveBillForTv(tvIndex)
        if(bill==null){
            Toast.makeText(this,"Belum ada tagihan untuk "+tvName,Toast.LENGTH_SHORT).show()
            return
        }
        val paid=payCollected(bill.id)
        val due=payDue(bill)
        val unitName=assignedUnits(tvIndex).firstOrNull{it.id==(prefs.getString("bill_unit_"+tvName,"")?:"")}?.name
            ?:assignedUnits(tvIndex).firstOrNull()?.name?: "Unit PS"
        val box=dialogColumn()
        box.addView(label(tvName+" • "+unitName,16f,cyan,true))
        box.addView(label("TOTAL PS: Rp"+rupiah(bill.ps),15f,white,true))
        box.addView(label("TOTAL F&B: Rp"+rupiah(bill.fnb),15f,white,true))
        box.addView(label("TOTAL SEMUA: Rp"+rupiah(payTotal(bill)),22f,green,true))
        box.addView(label("SUDAH DIBAYAR: Rp"+rupiah(paid),13f,muted))
        box.addView(label("SISA TAGIHAN: Rp"+rupiah(due),20f,if(due>0) red else green,true))
        box.addView(label(if(due==0)"STATUS: LUNAS" else if(paid>0)"STATUS: BAYAR SEBAGIAN" else "STATUS: BELUM LUNAS",13f,if(due==0)green else yellow,true))
        val builder=AlertDialog.Builder(this).setTitle("CEK TAGIHAN • "+tvName)
            .setView(ScrollView(this).apply{addView(box)})
            .setNeutralButton("RIWAYAT PEMBAYARAN"){_,_->payHistoryPage(bill.id)}
            .setNegativeButton("TUTUP",null)
        if(due>0)builder.setPositiveButton("TERIMA PEMBAYARAN"){_,_->payReceiveDialog(bill.id)}
        else builder.setPositiveButton("LUNAS",null)
        builder.show()
    }

    private fun showFnbHistoryDialog(){
        val sales=fnbSales().groupBy{it.orderId}.toList().sortedByDescending{it.first}
        val box=dialogColumn()
        if(sales.isEmpty()) box.addView(label("Belum ada transaksi F&B.",13f,muted))
        sales.take(40).forEach{entry->
            val rows=entry.second
            val total=rows.sumOf{it.qty*it.unitPrice}
            val first=rows.first()
            val c=card()
            c.addView(label("PESANAN • "+first.tv,14f,white,true))
            c.addView(label(SimpleDateFormat("dd/MM/yyyy HH:mm",Locale("id","ID")).format(Date(first.orderId))+
                " • "+first.employee,11f,muted))
            rows.forEach{sale->c.addView(label(sale.product+" × "+sale.qty+" • Rp"+rupiah(sale.qty*sale.unitPrice),12f,white))}
            c.addView(label("TOTAL Rp"+rupiah(total),15f,green,true))
            val actions=LinearLayout(this).apply{orientation=LinearLayout.HORIZONTAL}
            actions.addView(btn("CETAK",green){showReceiptEditor(buildFnbReceipt(rows))})
            actions.addView(btn("EDIT",blue){editFnbSale(first.id)})
            actions.addView(btn("BATAL",red){cancelFnbSale(first.id)})
            c.addView(actions)
            box.addView(c);gap(box,6)
        }
        AlertDialog.Builder(this).setTitle("RIWAYAT TRANSAKSI F&B")
            .setView(ScrollView(this).apply{addView(box)})
            .setPositiveButton("TUTUP",null).show()
    }
'''

if "private fun liveBillForTv(" not in s:
    marker="    private fun dashboard(){"
    if marker not in s: raise SystemExit("Dashboard helper insertion point missing")
    s=s.replace(marker,helpers+"\n"+marker,1)

# Place a CEK TAGIHAN button inside every TV card, beside its connection/status details.
replace_once(
'''val connection=label(''',
'''info.addView(btn("CEK TAGIHAN",green){showTvBillDialog(i)})
            val connection=label(''',
"per-TV billing button"
)

# The F&B RIWAYAT shortcut must open F&B sales history, not the general PS/F&B payment ledger.
replace_once(
'''summaryRow.addView(btn("RIWAYAT",panel){tab="Tagihan";render()})''',
'''summaryRow.addView(btn("RIWAYAT",panel){showFnbHistoryDialog()})''',
"F&B history shortcut"
)

# Keep the F&B home page shorter; transaction history is now a dedicated popup.
history_marker='''        content.addView(label("RIWAYAT TRANSAKSI F&B",15f,white,true))'''
if history_marker in s:
    start=s.index(history_marker)
    end=s.index("\n    }\n    private fun addToFnbCart(",start)
    s=s[:start]+'''        content.addView(btn("LIHAT RIWAYAT TRANSAKSI F&B",panel){showFnbHistoryDialog()})'''+s[end:]
elif 'content.addView(btn("LIHAT RIWAYAT TRANSAKSI F&B",panel){showFnbHistoryDialog()})' not in s:
    raise SystemExit("F&B history section marker missing")

remote.write_text(s,encoding="utf-8")
print("Added per-TV live billing popup and corrected F&B history navigation")
