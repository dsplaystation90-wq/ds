#!/usr/bin/env python3
from pathlib import Path
import sys

p=Path(sys.argv[1])/"remote/src/main/java/id/dsgame/remote/MainActivity.kt"
s=p.read_text(encoding="utf-8")

helper=r'''
    private fun employeePsTvReportPage(){
        if(role!="Karyawan"){Toast.makeText(this,"Menu ini khusus laporan karyawan",Toast.LENGTH_LONG).show();return}
        val started=prefs.getLong("active_shift_started_at",0L)
        val ended=System.currentTimeMillis()
        title("Riwayat PS per TV","Hanya transaksi milik Anda selama shift yang sedang berjalan • hanya lihat")
        if(started<=0L){
            content.addView(label("Waktu mulai shift tidak ditemukan. Silakan keluar lalu login kembali.",13f,muted))
            content.addView(btn("Kembali",panel){dashboard()})
            return
        }
        val rows=psSessions()
            .filter{it.timestamp>=started && it.timestamp<=ended && it.employee.equals(user,true)}
            .sortedByDescending{it.timestamp}
        content.addView(label("KARYAWAN: "+user,13f,cyan,true))
        content.addView(label("MULAI JAGA: "+SimpleDateFormat("dd/MM/yyyy HH:mm",Locale("id","ID")).format(Date(started)),12f,muted))
        content.addView(label("DILIHAT SAMPAI: "+SimpleDateFormat("dd/MM/yyyy HH:mm",Locale("id","ID")).format(Date(ended)),12f,muted))
        if(rows.isEmpty()){
            content.addView(label("Belum ada transaksi PS tercatat pada shift ini.",13f,muted))
        }else{
            rows.groupBy{it.tv}.toSortedMap().forEach{(tv,items)->
                val c=card()
                c.addView(label(tv,16f,white,true))
                c.addView(label(items.size.toString()+" sesi • "+items.sumOf{it.minutes}+" menit",12f,cyan,true))
                items.sortedByDescending{it.timestamp}.forEach{sale->
                    c.addView(label(sale.date+" • "+sale.time,12f,muted))
                    c.addView(label(sale.minutes.toString()+" menit • Rp"+rupiah(sale.amount),13f,white))
                }
                c.addView(label("Subtotal TV: Rp"+rupiah(items.sumOf{it.amount}),14f,green,true))
                content.addView(c);gap(content,7)
            }
            content.addView(label("TOTAL SHIFT: "+rows.size+" sesi • Rp"+rupiah(rows.sumOf{it.amount}),16f,green,true))
        }
        content.addView(btn("KEMBALI",panel){dashboard()})
    }
'''
if "private fun employeePsTvReportPage()" not in s:
    anchor="    private fun reportsPage(){"
    if anchor not in s: raise SystemExit("reportsPage insertion point missing")
    s=s.replace(anchor,helper+"\n"+anchor,1)

# Match the function signature with or without Kotlin whitespace between ')' and '{'.
import re
pattern=r'(?m)^(\\s*)private\\s+fun\\s+reportsPage\\s*\\(\\s*\\)\\s*\\{'
m=re.search(pattern,s)
if not m:
    signatures=[line for line in s.splitlines() if "reportsPage" in line]
    raise SystemExit("Could not find reportsPage() signature; found: "+repr(signatures[:8]))
indent=m.group(1)
guard='\\n'+indent+'    if(role=="Karyawan"){employeePsTvReportPage();return}'
if 'if(role=="Karyawan"){employeePsTvReportPage();return}' not in s:
    pos=m.end()
    s=s[:pos]+guard+s[pos:]
p.write_text(s,encoding="utf-8")
print("Employee read-only per-TV PS shift report installed")
