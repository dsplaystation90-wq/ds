from pathlib import Path
import re
import sys

root = Path(sys.argv[1])
remote = root / "remote/src/main/java/id/dsgame/remote/MainActivity.kt"
tvserver = root / "tvserver/src/main/java/id/dsgame/tvserver/TvServerService.kt"
s = remote.read_text(encoding="utf-8")

def replace_once(old, new, required=True):
    global s
    if old not in s:
        if required:
            raise SystemExit("Feature patch target not found: " + old[:120].replace("\n", " "))
        return False
    s = s.replace(old, new, 1)
    return True

# The previous unit editor stored literal backslash-n characters. Normalize them
# so .lines() can correctly load and save multiple PS units, TV assignments and sales.
s = s.replace(r'\\n', r'\n')

# Store separate prices for per-minute rental, hourly packages and LOS.
s = s.replace(
    'private data class PsUnit(val id:String,val name:String,val rate:Int)',
    'private data class PsUnit(val id:String,val name:String,val rate:Int,val hourlyRate:Int=rate*60,val losRate:Int=rate)',
    1
)
pattern = r'    private fun psUnits\(\):MutableList<PsUnit> = .*?\n    private fun savePsUnits\(rows:List<PsUnit>\)\{.*?\}\n'
replacement = '''    private fun psUnits():MutableList<PsUnit> = (prefs.getString("ps_units","") ?: "").lines().filter{it.isNotBlank()}.mapNotNull{line->
        val a=line.split("|"); if(a.size>=3) {
            val minute=a[2].toIntOrNull()?:0
            PsUnit(a[0],a[1],minute,a.getOrNull(3)?.toIntOrNull()?:minute*60,a.getOrNull(4)?.toIntOrNull()?:minute)
        } else null
    }.toMutableList()
    private fun savePsUnits(rows:List<PsUnit>){
        prefs.edit().putString("ps_units",rows.joinToString("\\n"){listOf(it.id,it.name.replace("|","/"),it.rate,it.hourlyRate,it.losRate).joinToString("|")}).apply()
    }
'''
s, count = re.subn(pattern, lambda _match: replacement, s, count=1, flags=re.S)
if count != 1:
    raise SystemExit("Could not upgrade PS unit storage format")

# Replace the editor with clear, separate price inputs. Old 3-column records migrate automatically.
pattern = r'    private fun editPsUnit\(old:PsUnit\?\)\{.*?\n    \}\n'
replacement = '''    private fun editPsUnit(old:PsUnit?){
        val name=field("Nama unit, contoh PS5 Unit 1",old?.name?:"")
        val minute=field("Tarif rental biasa per MENIT (Rp)",old?.rate?.toString()?:"100",true)
        val hourly=field("Harga paket 1 JAM (Rp)",old?.hourlyRate?.toString()?:"6000",true)
        val los=field("Tarif paket LOS per MENIT (Rp)",old?.losRate?.toString()?:"100",true)
        val box=dialogColumn()
        box.addView(label("Atur harga khusus untuk unit ini. Harga ini tidak mengubah unit PS lainnya.",12f,muted))
        listOf(name,minute,hourly,los).forEach{box.addView(it);gap(box,7)}
        AlertDialog.Builder(this).setTitle(if(old==null)"Tambah Unit PS" else "Edit Unit PS").setView(ScrollView(this).apply{addView(box)}).setPositiveButton("Simpan"){_,_->
            val n=name.text.toString().trim()
            val m=minute.text.toString().toIntOrNull()?:0
            val h=hourly.text.toString().toIntOrNull()?:0
            val l=los.text.toString().toIntOrNull()?:0
            if(n.isBlank()||m<=0||h<=0||l<=0){
                Toast.makeText(this,"Nama unit dan ketiga tarif harus diisi dengan angka lebih dari nol",Toast.LENGTH_LONG).show()
                return@setPositiveButton
            }
            val rows=psUnits()
            if(old==null) rows.add(PsUnit(System.currentTimeMillis().toString(),n,m,h,l))
            else { val idx=rows.indexOfFirst{it.id==old.id}; if(idx>=0) rows[idx]=old.copy(name=n,rate=m,hourlyRate=h,losRate=l) }
            savePsUnits(rows)
            Toast.makeText(this,"Tarif unit berhasil disimpan",Toast.LENGTH_SHORT).show()
            psUnitSettings()
        }.setNegativeButton("Batal",null).show()
    }
'''
s, count = re.subn(pattern, lambda _match: replacement, s, count=1, flags=re.S)
if count != 1:
    raise SystemExit("Could not upgrade PS unit editor")

# Record package sales at the exact package price rather than multiplying minutes by the minute rate.
s = s.replace(
    'private fun recordPsSession(tv:String, minutes:Int, unit:PsUnit?=null) {',
    'private fun recordPsSession(tv:String, minutes:Int, unit:PsUnit?=null, fixedPrice:Int?=null, packageLabel:String="") {',
    1
)
s = s.replace('val amount=minutes*rate', 'val amount=fixedPrice ?: (minutes*rate)', 1)
s = s.replace(
    '(unit?.name?:"PS umum").replace("|","/"),rate.toString()',
    '((unit?.name?:"PS umum")+if(packageLabel.isBlank()) "" else " - "+packageLabel).replace("|","/"),rate.toString()',
    1
)
s = s.replace(
    '(unit?.name?:"PS umum").replace("|","/"),minutes.toString(),rate.toString(),amount.toString()',
    '((unit?.name?:"PS umum")+if(packageLabel.isBlank()) "" else " - "+packageLabel).replace("|","/"),minutes.toString(),rate.toString(),amount.toString()',
    1
)

# The earlier patch reverted the split timer fields. Restore separate hours and minutes.
replace_once(
    'val min=field("Durasi manual (menit)","60",true);val msg=field("Pesan bawah layar")',
    'val hours=field("Durasi JAM","1",true);val minutePart=field("Durasi MENIT","0",true);val msg=field("Pesan bawah layar")'
)
replace_once('min.setText((hour*60).toString())','hours.setText(hour.toString());minutePart.setText("0")')
replace_once(
    'box.addView(label("Atau isi sendiri jumlah menit:",12f,muted));box.addView(min);box.addView(msg)',
    'box.addView(label("Atur waktu rental dengan JAM dan MENIT:",12f,muted));box.addView(hours);box.addView(minutePart);box.addView(msg)'
)
s = s.replace('val duration=min.text.toString().toIntOrNull()?:0', 'val duration=(hours.text.toString().toIntOrNull()?:0)*60+(minutePart.text.toString().toIntOrNull()?:0)')

# Send the selected console name to the TV, so the TV screen identifies PS3/PS4/PS5.
s = s.replace(
    'val chosen=availableUnits[which];val tvName=names().getOrElse(i){"TV"};prefs.edit().putLong("bill_started_"+tvName,System.currentTimeMillis()).apply();recordPsSession(tvName,duration,chosen);send("/start?minutes=$duration")',
    'val chosen=availableUnits[which];val tvName=names().getOrElse(i){"TV"};prefs.edit().putLong("bill_started_"+tvName,System.currentTimeMillis()).apply();recordPsSession(tvName,duration,chosen);send("/start?minutes=$duration&ps="+URLEncoder.encode(chosen.name,"UTF-8"))',
    1
)
s = s.replace(
    'recordPsSession(tvName,duration,selectedUnit);send("/start?minutes=$duration")',
    'recordPsSession(tvName,duration,selectedUnit);send("/start?minutes=$duration&ps="+URLEncoder.encode(selectedUnit?.name?:"PS umum","UTF-8"))',
    1
)

# Add clearly priced 1-hour and 2-hour packages for each unit assigned to this TV.
anchor = 'actions.forEach{(s,a)->box.addView(btn(s,blue,a))}'
package_buttons = '''actions.forEach{(s,a)->box.addView(btn(s,blue,a))}
        if(availableUnits.isNotEmpty()){
            box.addView(label("PAKET HARGA PER UNIT PS",13f,cyan,true))
            availableUnits.forEach{unit->
                box.addView(btn("PAKET 1 JAM • "+unit.name+" • Rp"+rupiah(unit.hourlyRate),green){
                    val tvName=names().getOrElse(i){"TV"}
                    prefs.edit().putLong("bill_started_"+tvName,System.currentTimeMillis()).apply()
                    recordPsSession(tvName,60,unit,unit.hourlyRate,"Paket 1 Jam")
                    send("/start?minutes=60&ps="+URLEncoder.encode(unit.name,"UTF-8"))
                })
                box.addView(btn("PAKET 2 JAM • "+unit.name+" • Rp"+rupiah(unit.hourlyRate*2),purple){
                    val tvName=names().getOrElse(i){"TV"}
                    prefs.edit().putLong("bill_started_"+tvName,System.currentTimeMillis()).apply()
                    recordPsSession(tvName,120,unit,unit.hourlyRate*2,"Paket 2 Jam")
                    send("/start?minutes=120&ps="+URLEncoder.encode(unit.name,"UTF-8"))
                })
            }
        }'''
replace_once(anchor, package_buttons)

# LOS uses its own configured rate, independent from the normal minute tariff.
s = s.replace(
    'recordPsSession(names().getOrElse(i){"TV"},elapsed,unit);prefs.edit().remove(key).apply();',
    'recordPsSession(names().getOrElse(i){"TV"},elapsed,unit,elapsed*unit.losRate,"Paket LOS");prefs.edit().remove(key).apply();',
    1
)
s = s.replace(
    'Toast.makeText(this,"LOS "+elapsed+" menit • Rp"+rupiah(elapsed*unit.rate),Toast.LENGTH_LONG).show()',
    'Toast.makeText(this,"LOS "+elapsed+" menit • Rp"+rupiah(elapsed*unit.losRate),Toast.LENGTH_LONG).show()',
    1
)

# Dashboard shows the PS model assigned to each TV, not just the TV number.
old = 'info.addView(label(n,16f,white,true));val connection=label('
new = 'info.addView(label(n,16f,white,true));val assignedLabel=assignedUnits(i).joinToString(", "){it.name};info.addView(label(if(assignedLabel.isBlank())"UNIT PS BELUM DIATUR" else "UNIT PS: "+assignedLabel,12f,cyan,true));val connection=label('
if old in s:
    s = s.replace(old,new,1)

# Record which staff member is on duty and show it prominently on dashboard and reports.
s = s.replace(
    'if(hash(pin.text.toString())==prefs.getString("staff_pin_hash","")){role="Karyawan";user=prefs.getString("staff_name","Karyawan")!!;tab="Beranda";render()}',
    'if(hash(pin.text.toString())==prefs.getString("staff_pin_hash","")){role="Karyawan";user=prefs.getString("staff_name","Karyawan")!!;prefs.edit().putString("active_shift_employee",user).putLong("active_shift_started_at",System.currentTimeMillis()).apply();tab="Beranda";render()}',
    1
)
shift_helper = '''    private fun activeShiftSummary():String {
        val employee=prefs.getString("active_shift_employee","") ?: ""
        val started=prefs.getLong("active_shift_started_at",0L)
        if(employee.isBlank()||started<=0L)return "PETUGAS SHIFT: BELUM ADA KARYAWAN LOGIN"
        val time=SimpleDateFormat("dd/MM/yyyy HH:mm",Locale("id","ID")).format(Date(started))
        return "PETUGAS SHIFT: "+employee+" • MULAI "+time
    }
    private fun employeeSalesSummary():String {
        val ps=psSessions().groupBy{it.employee}.mapValues{it.value.sumOf{row->row.amount}}
        val fnb=fnbSales().groupBy{it.employee}.mapValues{it.value.sumOf{row->row.qty*row.unitPrice}}
        val names=(ps.keys+fnb.keys).distinct().sorted()
        if(names.isEmpty())return "Belum ada transaksi karyawan."
        return names.joinToString("\\n"){name->name+" • PS Rp"+rupiah(ps[name]?:0)+" • F&B Rp"+rupiah(fnb[name]?:0)}
    }

'''
if 'private fun activeShiftSummary()' not in s:
    marker='    private fun dashboard(){'
    if marker not in s: raise SystemExit("Dashboard insertion point not found for employee shift")
    s=s.replace(marker,shift_helper+marker,1)
s = s.replace(
    'title("Dashboard TV","Status perangkat dan kontrol rental")',
    'title("Dashboard TV","Status perangkat dan kontrol rental")\n        content.addView(label(activeShiftSummary(),13f,cyan,true))',
    1
)
# Also show the active cashier and employee sales inside the Owner report page.
if 'private fun bills(){' in s:
    s=s.replace('private fun bills(){','private fun bills(){\n        content.addView(label(activeShiftSummary(),13f,cyan,true))\n        content.addView(label("RINGKASAN PENJUALAN PER KARYAWAN",14f,white,true))\n        content.addView(label(employeeSalesSummary(),12f,muted))',1)
    s=s.replace('content.addView(label(employeeSalesSummary(),12f,muted)) renderReportScreen("Hari ini")', 'content.addView(label(employeeSalesSummary(),12f,muted));renderReportScreen("Hari ini")', 1)

# Fix hourly preset labels that were escaped as literal text (e.g. "$ {hour} Jam").
# Keep the Kotlin interpolation active so each button shows its actual hour count.
s = s.replace('"$ {hour} Jam"', '"${hour} Jam"')
s = s.replace('"$ {hours} Jam"', '"${hours} Jam"')
s = s.replace('"$ {h} Jam"', '"${h} Jam"')

remote.write_text(s,encoding="utf-8")

# Make LOS state show the selected PS console on the TV overlay.
t = tvserver.read_text(encoding="utf-8")
old_loss = 'path == "/loss" -> { lossMode = true; lossStart = System.currentTimeMillis(); endAt = 0L; pausedRemaining = 0L; black = false; message = "" }'
new_loss = 'path.startsWith("/loss") -> { lossMode = true; lossStart = System.currentTimeMillis(); endAt = 0L; pausedRemaining = 0L; black = false; message = ""; activeConsole = java.net.URLDecoder.decode(path.substringAfter("ps=", "").substringBefore("&"), "UTF-8") }'
if old_loss in t:
    t=t.replace(old_loss,new_loss,1)
# The active console is already included in timed-session overlay by the prior patch.
tvserver.write_text(t,encoding="utf-8")

print("DS BILING unit pricing, timer, TV console label and employee shift improvements applied")
