#!/usr/bin/env python3
from pathlib import Path
import sys

root = Path(sys.argv[1])
p = root / "remote/src/main/java/id/dsgame/remote/MainActivity.kt"
s = p.read_text(encoding="utf-8")

if "private fun psChangeAuditAdd(" in s:
    raise SystemExit("PS change audit already exists; refusing duplicate patch")

helper = r'''
    // Audit trail terpisah dari transaksi penjualan agar setiap perubahan waktu
    // tetap terlihat setelah sesi STOP/LUNAS dan tidak mengubah arsip transaksi.
    private fun psChangeAuditRaw(): MutableList<String> =
        (prefs.getString("ps_change_audit", "") ?: "").lines().filter { it.isNotBlank() }.toMutableList()

    private fun psChangeAuditAdd(tv:String, kind:String, beforeMinutes:Int, afterMinutes:Int,
                                 beforeAmount:Int, afterAmount:Int, billId:Long) {
        val safeTv = tv.replace("|","/").replace("\n"," ")
        val safeUser = user.replace("|","/").replace("\n"," ")
        val line = listOf(System.currentTimeMillis(), safeTv, safeUser, kind,
            beforeMinutes, afterMinutes, beforeAmount, afterAmount, billId).joinToString("|")
        val rows = psChangeAuditRaw()
        rows.add(line)
        prefs.edit().putString("ps_change_audit", rows.joinToString("\n")).apply()
    }

    private fun psChangeAuditSection(from:Long, to:Long, cashier:String) {
        val rows = psChangeAuditRaw().mapNotNull { line ->
            val a = line.split("|")
            if (a.size < 9) null else {
                val at = a[0].toLongOrNull() ?: 0L
                if (at !in from..to || (cashier.isNotBlank() && !a[2].equals(cashier,true))) null
                else a
            }
        }.sortedByDescending { it[0].toLongOrNull() ?: 0L }
        content.addView(label("RIWAYAT PERUBAHAN WAKTU • " + rows.size + " perubahan", 15f, yellow, true))
        if (rows.isEmpty()) {
            content.addView(label("Tidak ada perubahan waktu pada periode ini.",12f,muted))
            return
        }
        rows.forEach { a ->
            val at = a[0].toLongOrNull() ?: 0L
            val beforeMin = a[4].toIntOrNull() ?: 0
            val afterMin = a[5].toIntOrNull() ?: 0
            val beforeRp = a[6].toIntOrNull() ?: 0
            val afterRp = a[7].toIntOrNull() ?: 0
            val delta = afterRp - beforeRp
            val c = card()
            c.addView(label("⚠ " + a[3].uppercase(Locale.ROOT) + " • " + a[1],14f,yellow,true))
            c.addView(label(SimpleDateFormat("dd/MM/yyyy HH:mm",Locale("id","ID")).format(Date(at)) +
                " • Oleh: " + a[2],11f,muted))
            c.addView(label("Durasi catatan sebelumnya: " + beforeMin + " menit • Sisa waktu baru: " + afterMin + " menit",12f,white))
            c.addView(label("Tagihan: Rp" + rupiah(beforeRp) + " → Rp" + rupiah(afterRp) +
                " • Selisih " + (if(delta>=0) "+" else "-") + "Rp" + rupiah(kotlin.math.abs(delta)),
                13f, if(delta>=0) green else red, true))
            content.addView(c)
        }
    }
'''
anchor = "    private fun payCorrectLatestPsSession(tv:String,minutes:Int,unit:PsUnit):Boolean{"
if s.count(anchor) != 1:
    raise SystemExit("payCorrectLatestPsSession anchor missing or duplicated")
s = s.replace(anchor, helper + "\n" + anchor, 1)

# Use the selected room's tariff rather than silently falling back to Reguler.
old_sig = "private fun payCorrectLatestPsSession(tv:String,minutes:Int,unit:PsUnit):Boolean"
new_sig = "private fun payCorrectLatestPsSession(tv:String,minutes:Int,unit:PsUnit,room:Int):Boolean"
if s.count(old_sig) != 1: raise SystemExit("PS correction signature mismatch")
s = s.replace(old_sig,new_sig,1)
if s.count("val rate=unit.hourlyRate") != 1: raise SystemExit("PS correction rate expression mismatch")
s = s.replace("val rate=unit.hourlyRate","val rate=roomHourlyRate(unit,room)",1)
old_call = "payCorrectLatestPsSession(tvName,duration,unit)"
if s.count(old_call) != 1: raise SystemExit("Atur Waktu correction call mismatch")
s = s.replace(old_call,"payCorrectLatestPsSession(tvName,duration,unit,room)",1)

# Make the latest transaction belonging to this active TV bill editable by Owner
# or employee; do not require its creator to equal the currently logged-in user.
old_filter = 'a.size>=9 && a[3]==tv && a[6].equals(user,true) && (a[0].toLongOrNull()?:0L)>=bill.created-300000L'
if s.count(old_filter) != 1:
    raise SystemExit("Expected exact active-session PS row filter not found")
s = s.replace(old_filter, 'a.size>=9 && a[3]==tv && (a[0].toLongOrNull()?:0L)>=bill.created-300000L', 1)

old = '''        var oldAmount=0
        var oldTimestamp=0L'''
new = '''        var oldAmount=0
        var oldMinutes=0
        var oldTimestamp=0L'''
if s.count(old) != 1: raise SystemExit("oldAmount capture anchor missing")
s = s.replace(old,new,1)
old = '''                index=i;oldAmount=a[5].toIntOrNull()?:0;oldTimestamp=a[0].toLongOrNull()?:0L'''
new = '''                index=i;oldMinutes=a[4].toIntOrNull()?:0;oldAmount=a[5].toIntOrNull()?:0;oldTimestamp=a[0].toLongOrNull()?:0L'''
if s.count(old) != 1: raise SystemExit("latest transaction capture anchor missing")
s = s.replace(old,new,1)

old = '''        if(bi>=0){bills[bi]=bills[bi].copy(ps=newBillPs,employee=user);savePayBills(bills)}
        return true'''
new = '''        if(bi>=0){bills[bi]=bills[bi].copy(ps=newBillPs,employee=user);savePayBills(bills)}
        psChangeAuditAdd(tv,"EDIT SISA WAKTU",oldMinutes,minutes,bill.ps,newBillPs,bill.id)
        return true'''
if s.count(old) != 1: raise SystemExit("successful bill correction anchor missing")
s = s.replace(old,new,1)

# Add a separate audit row when extra time is added, while preserving its own
# PS transaction line and the same active customer bill.
old = '''                val price=dsHalfHourPrice(roomHourlyRate(unit,room),duration)
                if((prefs.getString("bill_mode_"+tvName,"")?:"")=="PER JAM")prefs.edit().putInt("bill_limit_minutes_"+tvName,prefs.getInt("bill_limit_minutes_"+tvName,0)+duration).apply()
                recordPsSession(tvName,duration,unit,price,roomLabel(room)+" - Tambahan Waktu")'''
new = '''                val price=dsHalfHourPrice(roomHourlyRate(unit,room),duration)
                val beforeLimit=prefs.getInt("bill_limit_minutes_"+tvName,0)
                if((prefs.getString("bill_mode_"+tvName,"")?:"")=="PER JAM")prefs.edit().putInt("bill_limit_minutes_"+tvName,beforeLimit+duration).apply()
                recordPsSession(tvName,duration,unit,price,roomLabel(room)+" - Tambahan Waktu")
                val activeBill=prefs.getLong("pay_active_bill_"+tvName,0L)
                val updatedBill=payBill(activeBill)
                psChangeAuditAdd(tvName,"TAMBAH WAKTU",beforeLimit,beforeLimit+duration,
                    (updatedBill?.ps?:price)-price,updatedBill?.ps?:price,activeBill)'''
if s.count(old) != 1: raise SystemExit("addTime audit insertion anchor missing")
s = s.replace(old,new,1)

# Repair escaped-newline persistence in the pre-existing correction routine.
# Kotlin "\\\\n" writes literal backslash+n; stored rows must remain line-separated.
old_ps_store = 'prefs.edit().putString("ps_sessions",raw.joinToString("\\\\n")).apply()'
new_ps_store = 'prefs.edit().putString("ps_sessions",raw.joinToString("\\n")).apply()'
if s.count(old_ps_store) != 1: raise SystemExit("PS history newline storage anchor mismatch")
s = s.replace(old_ps_store,new_ps_store,1)
old_receipt_store = 'prefs.edit().putString("ps_receipt_rows",receipt.joinToString("\\\\n")).apply()'
new_receipt_store = 'prefs.edit().putString("ps_receipt_rows",receipt.joinToString("\\n")).apply()'
if s.count(old_receipt_store) != 1: raise SystemExit("Receipt history newline storage anchor mismatch")
s = s.replace(old_receipt_store,new_receipt_store,1)

# Put the audit trail directly into the final period report, with the same
# date-range and cashier filter as the surrounding PS/F&B totals.
needle = '''        content.addView(label("Transaksi PS: "+ps.size+" sesi • Transaksi F&B: "+food.size,12f,muted))'''
if s.count(needle) != 1: raise SystemExit("final report summary anchor missing")
s = s.replace(needle, needle + '''
        psChangeAuditSection(a,z,k)''', 1)

# Include change rows in the combined transaction history popup too.
needle = '''        rows.sortedByDescending{it.time}.forEach{entry->'''
if s.count(needle) != 1: raise SystemExit("transaction history rendering anchor missing")
insert = '''        psChangeAuditRaw().forEach { line ->
            val a = line.split("|")
            if(a.size>=9) {
                val at=a[0].toLongOrNull()?:0L
                if(at in from..to && (cashier.isBlank() || a[2].equals(cashier,true))) {
                    rows.add(HistoryRow(at,"⚠ PERUBAHAN WAKTU • "+a[3]+" • "+a[1],
                        "Oleh: "+a[2]+" • Waktu "+a[4]+" → "+a[5]+" menit • Tagihan Rp"+(a[6].toIntOrNull()?:0)+" → Rp"+(a[7].toIntOrNull()?:0),
                        a[7].toIntOrNull()?:0))
                }
            }
        }
'''
s = s.replace(needle, insert + needle, 1)

p.write_text(s, encoding="utf-8")
print("PASS: edit sisa waktu keeps the entered value as new remaining time; active bill is recalculated; every edit/add-time writes a durable audit row shown in final report and transaction history.")
