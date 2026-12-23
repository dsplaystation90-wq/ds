#!/usr/bin/env python3
from pathlib import Path
import sys
p=Path(sys.argv[1])/"remote/src/main/java/id/dsgame/remote/MainActivity.kt"
s=p.read_text(encoding="utf-8")
def once(old,new,label):
    global s
    if new in s: print(label+": already applied"); return
    if old not in s: raise SystemExit("STOP: missing source anchor: "+label)
    s=s.replace(old,new,1); print(label+": applied")
once('''            if(account!=null){
                role="Karyawan";user=account.name
                prefs.edit().putString("last_employee_name",account.name).putString("active_shift_employee",account.name).putLong("active_shift_started_at",System.currentTimeMillis()).apply()
                tab="Beranda";render()
            }else Toast.makeText(this,"Nama karyawan atau PIN salah, atau akun nonaktif",Toast.LENGTH_LONG).show()''',
'''            if(account!=null){
                val activeStart=prefs.getLong("active_shift_started_at",0L)
                val activeEmployee=prefs.getString("active_shift_employee","")?:""
                if(activeStart>0L && activeEmployee.isNotBlank() && !activeEmployee.equals(account.name,true)){
                    Toast.makeText(this,"Shift masih aktif atas nama "+activeEmployee+". Tutup shift tersebut terlebih dahulu.",Toast.LENGTH_LONG).show()
                    return@btn
                }
                val shiftStart=if(activeStart>0L && activeEmployee.equals(account.name,true))activeStart else System.currentTimeMillis()
                role="Karyawan";user=account.name
                prefs.edit().putString("last_employee_name",account.name).putString("active_shift_employee",account.name).putLong("active_shift_started_at",shiftStart).apply()
                tab="Beranda";render()
            }else Toast.makeText(this,"Nama karyawan atau PIN salah, atau akun nonaktif",Toast.LENGTH_LONG).show()''',"shift continuity and cashier separation")
once('''            prefs.edit().putLong("shift_started_at",System.currentTimeMillis()).apply()
            AlertDialog.Builder(this).setTitle("Shift tersimpan").setMessage("Produk terjual tercatat: $count item\\nPenjualan F&B: Rp\${rupiah(total)}\\nSelisih stok fisik: $variance item\\nStok fisik akhir sudah diperbarui.").setPositiveButton("OK"){_,_->tab="Beranda";render()}.show()''',
'''            val nextShift=System.currentTimeMillis()
            prefs.edit().putLong("shift_started_at",nextShift).putLong("active_shift_started_at",0L).putString("active_shift_employee","").apply()
            AlertDialog.Builder(this).setTitle("Shift tersimpan").setMessage("Produk terjual tercatat: $count item\\nPenjualan F&B: Rp\${rupiah(total)}\\nSelisih stok fisik: $variance item\\nStok fisik akhir sudah diperbarui.\\n\\nSilakan login kembali untuk memulai shift berikutnya.").setPositiveButton("OK"){_,_->role="";user="";showLogin()}.show()''',"shift close reset and relogin")
if "private fun rptWeek()" not in s:
    anchor='''    private fun rptPick(start:Boolean){'''
    helper='''    private fun rptWeek(){
        val start=Calendar.getInstance().apply{
            firstDayOfWeek=Calendar.MONDAY
            set(Calendar.DAY_OF_WEEK,Calendar.MONDAY)
            set(Calendar.HOUR_OF_DAY,0);set(Calendar.MINUTE,0);set(Calendar.SECOND,0);set(Calendar.MILLISECOND,0)
        }
        val end=(start.clone() as Calendar).apply{
            add(Calendar.DAY_OF_MONTH,6)
            set(Calendar.HOUR_OF_DAY,23);set(Calendar.MINUTE,59);set(Calendar.SECOND,59);set(Calendar.MILLISECOND,999)
        }
        prefs.edit().putString("rpt_mode","WEEK").putLong("rpt_from",start.timeInMillis).putLong("rpt_to",end.timeInMillis).apply()
        render()
    }

'''
    if anchor not in s: raise SystemExit("STOP: rptPick anchor missing")
    s=s.replace(anchor,helper+anchor,1); print("weekly range helper: applied")
else: print("weekly range helper: already applied")
once('''        modes.addView(btn("HARIAN",if(mode=="DAY")green else panel){rptPeriod(false)},LinearLayout.LayoutParams(0,-2,1f))
        modes.addView(btn("BULANAN",if(mode=="MONTH")green else panel){rptPeriod(true)},LinearLayout.LayoutParams(0,-2,1f));content.addView(modes)''',
'''        modes.addView(btn("HARIAN",if(mode=="DAY")green else panel){rptPeriod(false)},LinearLayout.LayoutParams(0,-2,1f))
        modes.addView(btn("MINGGUAN",if(mode=="WEEK")green else panel){rptWeek()},LinearLayout.LayoutParams(0,-2,1f))
        modes.addView(btn("BULANAN",if(mode=="MONTH")green else panel){rptPeriod(true)},LinearLayout.LayoutParams(0,-2,1f));content.addView(modes)''',"weekly selector")
once('''        content.addView(btn("SIMPAN LAPORAN PERIODE",purple){rptArchive(if(mode=="MONTH")"BULANAN" else "HARIAN",a,z,k,prepared);Toast.makeText(this,"Laporan disimpan ke arsip",Toast.LENGTH_SHORT).show()})''',
'''        content.addView(btn("SIMPAN LAPORAN PERIODE",purple){rptArchive(when(mode){"MONTH"->"BULANAN";"WEEK"->"MINGGUAN";else->"HARIAN"},a,z,k,prepared);Toast.makeText(this,"Laporan disimpan ke arsip",Toast.LENGTH_SHORT).show()})''',"weekly archive label")
once('''    private fun cashierSuggestionNames():List<String> = (listOf(user,prefs.getString("active_shift_employee","")?:"") + psSessions().map{it.employee} + fnbSales().map{it.employee}).filter{it.isNotBlank()}.distinct()''',
'''    private fun cashierSuggestionNames():List<String> = (employeeAccounts().map{it.name} + listOf(user,prefs.getString("active_shift_employee","")?:"") + psSessions().map{it.employee} + fnbSales().map{it.employee} + relaySales().map{it.employee}).filter{it.isNotBlank()}.distinct().sorted()''',"cashier suggestions")
once('''            val line=raw.firstOrNull{it.substringBefore("|").toLongOrNull()==sale.timestamp}''',
'''            val line=raw.firstOrNull{candidate->
                val f=candidate.split("|")
                f.size>=7 && (f[0].toLongOrNull()?:-1L)==sale.timestamp &&
                    f[3]==sale.tv && (f[4].toIntOrNull()?:-1)==sale.minutes &&
                    (f[5].toIntOrNull()?:-1)==sale.amount &&
                    f[6].equals(sale.employee,true) && f.getOrElse(7){"PS umum"}==sale.psUnit
            }''',"exact PS row matching")
once('''            c.addView(label("Unit PS tidak tercatat • "+sale.minutes+" menit",13f,cyan,true))''',
'''            c.addView(label(sale.psUnit+" • "+sale.minutes+" menit",13f,cyan,true))''',"show actual PS unit")
once('''        period.addView(btn("HARIAN",if(mode=="DAY")green else panel){
            rptPeriod(false);showPsReportPopup()
        },LinearLayout.LayoutParams(0,-2,1f))
        period.addView(btn("BULANAN",if(mode=="MONTH")green else panel){
            rptPeriod(true);showPsReportPopup()
        },LinearLayout.LayoutParams(0,-2,1f))''',
'''        period.addView(btn("HARIAN",if(mode=="DAY")green else panel){
            rptPeriod(false);showPsReportPopup()
        },LinearLayout.LayoutParams(0,-2,1f))
        period.addView(btn("MINGGUAN",if(mode=="WEEK")green else panel){
            val start=Calendar.getInstance().apply{firstDayOfWeek=Calendar.MONDAY;set(Calendar.DAY_OF_WEEK,Calendar.MONDAY);set(Calendar.HOUR_OF_DAY,0);set(Calendar.MINUTE,0);set(Calendar.SECOND,0);set(Calendar.MILLISECOND,0)}
            val end=(start.clone() as Calendar).apply{add(Calendar.DAY_OF_MONTH,6);set(Calendar.HOUR_OF_DAY,23);set(Calendar.MINUTE,59);set(Calendar.SECOND,59);set(Calendar.MILLISECOND,999)}
            prefs.edit().putString("rpt_mode","WEEK").putLong("rpt_from",start.timeInMillis).putLong("rpt_to",end.timeInMillis).apply();showPsReportPopup()
        },LinearLayout.LayoutParams(0,-2,1f))
        period.addView(btn("BULANAN",if(mode=="MONTH")green else panel){
            rptPeriod(true);showPsReportPopup()
        },LinearLayout.LayoutParams(0,-2,1f))''',"weekly PS popup selector")
p.write_text(s,encoding="utf-8")
print("PS report audit patch completed")
