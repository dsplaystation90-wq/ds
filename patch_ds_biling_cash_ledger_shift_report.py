from pathlib import Path
import sys
p=Path(sys.argv[1])/"remote/src/main/java/id/dsgame/remote/MainActivity.kt"
s=p.read_text(encoding="utf-8")

def once(old,new,required=True):
    global s
    if old not in s:
        if required: raise SystemExit("Cash report patch target missing: "+old[:120])
        return False
    s=s.replace(old,new,1)
    return True

# Belanja bahan is a cash outflow too. Internal consumption is deliberately not cash revenue.
once('val out=rows.filter{it.type=="KELUAR"}.sumOf{it.amount}',
     'val out=rows.filter{it.type=="KELUAR"||it.type=="BELANJA"}.sumOf{it.amount}',False)
# Give internal-use entries a value for reporting only; it is not included in cash or sales.
once('cashAdd("INTERNAL",0,"Pemakaian sendiri",why+" • "+product.name+" x"+n,product.name,n)',
     'cashAdd("INTERNAL",product.price*n,"Pemakaian sendiri",why+" • "+product.name+" x"+n,product.name,n)',False)
once('cashAdd("INTERNAL",0,"Pemakaian sendiri",why+" • "+name+" x"+n,name,n)',
     'cashAdd("INTERNAL",(known?.price?:0)*n,"Pemakaian sendiri",why+" • "+name+" x"+n,name,n)',False)
# Display internal use as a non-revenue consumption in the petty cash history.
once('else "Pemakaian internal • "+r.note,13f,if(r.type=="INTERNAL")cyan else red,true)',
     'else "Pemakaian internal • "+r.note+" • nilai menu Rp"+rupiah(r.amount)+" (bukan omzet)",13f,if(r.type=="INTERNAL")cyan else red,true)',False)

# Add ledger detail to the actual shift close report, not merely to the cash popup.
needle='''                            appendLine("TOTAL PENDAPATAN SHIFT: Rp"+rupiah(psRevenue+fnbRevenue))
                            appendLine("Jumlah sesi PS: "+psRows.size+" | Transaksi F&B: "+fnbRows.map{it.orderId}.distinct().size)'''
replacement='''                            appendLine("TOTAL PENDAPATAN SHIFT: Rp"+rupiah(psRevenue+fnbRevenue))
                            val ledger=cashRows().filter{it.shift==shiftStart && it.employee.equals(user,true) && it.at<=closedAt}
                            val opsOut=ledger.filter{it.type=="KELUAR"}.sumOf{it.amount}
                            val purchases=ledger.filter{it.type=="BELANJA"}.sumOf{it.amount}
                            val internal=ledger.filter{it.type=="INTERNAL"}
                            appendLine("PENGELUARAN OPERASIONAL: Rp"+rupiah(opsOut))
                            ledger.filter{it.type=="KELUAR"}.forEach{appendLine(" - "+it.category+": Rp"+rupiah(it.amount)+" ("+it.note+")")}
                            appendLine("BELANJA BAHAN / TAMBAH STOK: Rp"+rupiah(purchases))
                            ledger.filter{it.type=="BELANJA"}.forEach{appendLine(" - "+it.ingredient+" +"+it.qty+" unit: Rp"+rupiah(it.amount)+" ("+it.note+")")}
                            appendLine("PEMAKAIAN MAKAN / MINUM SENDIRI: "+internal.sumOf{it.qty}+" unit • nilai menu Rp"+rupiah(internal.sumOf{it.amount})+" (TIDAK masuk omzet)")
                            internal.forEach{appendLine(" - "+it.ingredient+" x"+it.qty+" • "+it.note+" • oleh "+it.employee)}
                            val cashOpeningValue=prefs.getInt("cash_opening_"+shiftStart,0)
                            val expectedCash=cashOpeningValue+psRevenue+fnbRevenue-opsOut-purchases
                            appendLine("SALDO KAS SEHARUSNYA: Rp"+rupiah(expectedCash))
                            appendLine("Jumlah sesi PS: "+psRows.size+" | Transaksi F&B: "+fnbRows.map{it.orderId}.distinct().size)'''
once(needle,replacement)

# Keep the shift close cash reconciliation consistent with the same ledger calculation.
once('val outgoing=rows.filter{it.type=="KELUAR"||it.type=="BELANJA"}.sumOf{it.amount}',
     'val outgoing=rows.filter{it.type=="KELUAR"||it.type=="BELANJA"}.sumOf{it.amount}',False)

p.write_text(s,encoding="utf-8")
print("Shift report now includes operational expenses, ingredient purchases/restocks, internal consumption and reconciled expected cash.")
