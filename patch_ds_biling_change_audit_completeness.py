#!/usr/bin/env python3
from pathlib import Path
import sys

p = Path(sys.argv[1]) / "remote/src/main/java/id/dsgame/remote/MainActivity.kt"
s = p.read_text(encoding="utf-8")

old = 'psChangeAuditAdd(tv,"EDIT SISA WAKTU",oldMinutes,minutes,bill.ps,newBillPs,bill.id)'
new = 'psChangeAuditAdd(tv,if(minutes<oldMinutes) "KURANGI WAKTU" else "WAKTU DIEDIT",oldMinutes,minutes,bill.ps,newBillPs,bill.id)'
if s.count(old) != 1:
    raise SystemExit(f"Expected one manual-edit audit call, found {s.count(old)}")
s = s.replace(old, new, 1)

old = '''                        val updated=current.toMutableList().also{it.removeAt(index)}.filter{it.isNotBlank()}
                        prefs.edit().putString("ps_sessions",updated.joinToString("\\n")).apply()'''
new = '''                        val updated=current.toMutableList().also{it.removeAt(index)}.filter{it.isNotBlank()}
                        psChangeAuditAdd(sale.tv,"TRANSAKSI DIHAPUS",sale.minutes,0,sale.amount,0,0L)
                        prefs.edit().putString("ps_sessions",updated.joinToString("\\n")).apply()'''
if s.count(old) != 1:
    raise SystemExit(f"Delete audit insertion anchor mismatch: {s.count(old)}")
s = s.replace(old, new, 1)

needle = '''            appendLine("TOTAL RENTAL PS: Rp"+rupiah(pt));appendLine("--------------------------------");appendLine("PENDAPATAN BILING TV REGULER")'''
replacement = '''            appendLine("TOTAL RENTAL PS: Rp"+rupiah(pt))
            appendLine("--------------------------------");appendLine("TANDA PERUBAHAN / AUDIT PS")
            psChangeAuditRaw().forEach { line ->
                val x=line.split("|")
                if(x.size>=9) {
                    val at=x[0].toLongOrNull()?:0L
                    if(at in a..b && (k.isBlank() || x[2].equals(k,true))) {
                        appendLine(x[3]+" • "+x[1]+" • "+SimpleDateFormat("dd/MM/yyyy HH:mm",Locale("id","ID")).format(Date(at)))
                        appendLine("Oleh: "+x[2]+" • Sisa waktu "+x[4]+" → "+x[5]+" menit • Tagihan Rp"+(x[6].toIntOrNull()?:0)+" → Rp"+(x[7].toIntOrNull()?:0))
                    }
                }
            }
            appendLine("--------------------------------");appendLine("PENDAPATAN BILING TV REGULER")'''
if s.count(needle) != 1:
    raise SystemExit(f"Printable report anchor mismatch: {s.count(needle)}")
s = s.replace(needle, replacement, 1)

p.write_text(s, encoding="utf-8")
print("PASS: distinguish KURANGI WAKTU/WAKTU DIEDIT, record Owner deletions, and include audit markers in printable/archived final reports.")
