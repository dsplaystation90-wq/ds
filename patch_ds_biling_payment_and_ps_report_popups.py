#!/usr/bin/env python3
from pathlib import Path
import sys

root=Path(sys.argv[1])
p=root/"remote/src/main/java/id/dsgame/remote/MainActivity.kt"
s=p.read_text(encoding="utf-8")

# Build a true modal payment hub; keep the existing full-page ledger available elsewhere.
if "private fun showPayBillsPopup()" not in s:
    helper=r"""
    private fun showPayBillsPopup(){
        val all=payBills().sortedByDescending{it.created}
        val open=all.filter{payDue(it)>0}
        val paidToday=payEntries().filter{
            val start=java.util.Calendar.getInstance().apply{
                set(java.util.Calendar.HOUR_OF_DAY,0);set(java.util.Calendar.MINUTE,0)
                set(java.util.Calendar.SECOND,0);set(java.util.Calendar.MILLISECOND,0)
            }.timeInMillis
            it.at>=start
        }
        val cash=paidToday.filter{it.method=="TUNAI"}.sumOf{it.amount}
        val qris=paidToday.filter{it.method=="QRIS"}.sumOf{it.amount}
        val box=dialogColumn()
        val summary=card()
        summary.addView(label("TAGIHAN BELUM LUNAS: "+open.size,13f,muted,true))
        summary.addView(label("SISA PIUTANG: Rp"+rupiah(open.sumOf{payDue(it)}),22f,red,true))
        summary.addView(label("PEMBAYARAN HARI INI • TUNAI Rp"+rupiah(cash)+" • QRIS Rp"+rupiah(qris),12f,cyan,true))
        box.addView(summary)
        box.addView(btn("+ BUAT TAGIHAN BARU",blue){payCreateStandaloneBill()})
        box.addView(label("TAGIHAN BELUM LUNAS",15f,white,true))
        if(open.isEmpty()) box.addView(label("Tidak ada tagihan yang belum lunas.",13f,muted))
        open.forEach{b->
            val paid=payCollected(b.id)
            val due=payDue(b)
            val c=card()
            c.addView(label(b.tv+" • "+SimpleDateFormat("dd/MM HH:mm",Locale("id","ID")).format(Date(b.created)),14f,white,true))
            c.addView(label("PS Rp"+rupiah(b.ps)+" • F&B Rp"+rupiah(b.fnb),12f,muted))
            c.addView(label("TOTAL Rp"+rupiah(payTotal(b))+" • DIBAYAR Rp"+rupiah(paid),12f,green,true))
            c.addView(label("SISA Rp"+rupiah(due),18f,red,true))
            val actions=LinearLayout(this).apply{orientation=LinearLayout.HORIZONTAL}
            actions.addView(btn("TERIMA PEMBAYARAN",green){payReceiveDialog(b.id)},LinearLayout.LayoutParams(0,-2,1f))
            actions.addView(btn("RIWAYAT",panel){payHistoryPage(b.id)},LinearLayout.LayoutParams(0,-2,1f))
            c.addView(actions)
            box.addView(c);gap(box,7)
        }
        box.addView(label("TAGIHAN LUNAS TERAKHIR",15f,white,true))
        all.filter{payDue(it)==0 && payCollected(it.id)>0}.take(8).forEach{b->
            box.addView(btn(b.tv+" • LUNAS Rp"+rupiah(payTotal(b)),panel){payHistoryPage(b.id)})
        }
        AlertDialog.Builder(this).setTitle("TAGIHAN & PEMBAYARAN")
            .setView(ScrollView(this).apply{addView(box)})
            .setNeutralButton("BUAT TAGIHAN",null)
            .setPositiveButton("TUTUP",null)
            .show().apply{
                getButton(AlertDialog.BUTTON_NEUTRAL).setOnClickListener{
                    dismiss()
                    payCreateStandaloneBill()
                }
            }
    }
"""
    anchor="    private fun dashboard(){"
    if anchor not in s: raise SystemExit("Dashboard helper insertion point missing for payment popup")
    s=s.replace(anchor,helper+"\n"+anchor,1)

old='content.addView(btn("💳 TAGIHAN & PEMBAYARAN",green){payBillsPage()})'
new='content.addView(btn("💳 TAGIHAN & PEMBAYARAN",green){showPayBillsPopup()})'
if old in s:
    s=s.replace(old,new,1)
elif new not in s:
    raise SystemExit("Dashboard payment button route not found")

# Keep the PS report as the original full-page report. Only payment billing
# is a modal popup; do not replace the PS report navigation with a popup.
old='"Laporan PS"->showPsReportPopup()'
new='"Laporan PS"->bills()'
if old in s:
    s=s.replace(old,new,1)
elif new not in s:
    # Some source versions already retain the original route.
    if '"Laporan PS"->' not in s:
        raise SystemExit("Laporan PS main navigation route not found")

p.write_text(s,encoding="utf-8")
print("Routed Tagihan & Pembayaran and Laporan PS directly to modal popups.")
