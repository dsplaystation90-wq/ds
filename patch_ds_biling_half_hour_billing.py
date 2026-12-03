#!/usr/bin/env python3
from pathlib import Path
import sys
root=Path(sys.argv[1]) if len(sys.argv)>1 else Path("project/DS_GAME_RENTAL_SYSTEM_V1")
remote=root/"remote/src/main/java/id/dsgame/remote/MainActivity.kt"
s=remote.read_text(encoding="utf-8")
helpers='''
    private fun dsBilledMinutes(minutes:Int):Int {
        if(minutes<=0)return 0
        return ((minutes+29)/30)*30
    }
    private fun dsHalfHourPrice(hourlyRate:Int,minutes:Int):Int {
        val blocks=dsBilledMinutes(minutes)/30
        return (hourlyRate*blocks+1)/2
    }
'''
if "private fun dsBilledMinutes(minutes:Int)" not in s:
    marker="    private fun tvControl(i:Int){"
    if marker not in s: raise SystemExit("TV control insertion point not found")
    s=s.replace(marker,helpers+"\n"+marker,1)
old='''            val duration=(hours.text.toString().toIntOrNull()?:0)*60+(minutePart.text.toString().toIntOrNull()?:0)
            if(unit==null||duration<=0)Toast.makeText(this,"Pilih paket per jam dan isi durasi yang benar",Toast.LENGTH_LONG).show()
            else{
                val billedHours=((duration+59)/60).coerceAtLeast(1)
                val price=unit.hourlyRate*billedHours
                val tvName=names().getOrElse(i){"TV"}
                prefs.edit().putLong("bill_started_"+tvName,System.currentTimeMillis()).apply()
                recordPsSession(tvName,duration,unit,price,"Paket Per Jam")
                send("/start?minutes=$duration&ps="+URLEncoder.encode(unit.name,"UTF-8"))
                render()
            }'''
new='''            val entered=(hours.text.toString().toIntOrNull()?:0)*60+(minutePart.text.toString().toIntOrNull()?:0)
            val duration=dsBilledMinutes(entered)
            if(unit==null||duration<=0)Toast.makeText(this,"Pilih paket per jam dan isi durasi yang benar",Toast.LENGTH_LONG).show()
            else{
                val price=dsHalfHourPrice(unit.hourlyRate,duration)
                val tvName=names().getOrElse(i){"TV"}
                prefs.edit().putLong("bill_started_"+tvName,System.currentTimeMillis()).apply()
                recordPsSession(tvName,duration,unit,price,"Paket Per Jam")
                send("/start?minutes=$duration&ps="+URLEncoder.encode(unit.name,"UTF-8"))
                Toast.makeText(this,"Durasi ditagihkan: "+(duration/60)+" jam "+(duration%60)+" menit • Rp"+rupiah(price),Toast.LENGTH_LONG).show()
                render()
            }'''
if old not in s: raise SystemExit("Hourly package start calculation not found")
s=s.replace(old,new,1)
old='''        box.addView(btn("Tambah 30 menit",blue){send("/add?minutes=30")})'''
new='''        fun addPricedTime(minutes:Int){
            val unit=availableUnits.getOrNull(hourlySpinner.selectedItemPosition)
            if(unit==null){Toast.makeText(this,"Pilih unit PS pada Paket Per Jam dahulu",Toast.LENGTH_LONG).show();return}
            val tvName=names().getOrElse(i){"TV"}
            val price=dsHalfHourPrice(unit.hourlyRate,minutes)
            recordPsSession(tvName,minutes,unit,price,"Paket Per Jam")
            send("/add?minutes=$minutes")
            Toast.makeText(this,"Tambahan "+minutes+" menit • Rp"+rupiah(price),Toast.LENGTH_LONG).show()
            render()
        }
        box.addView(btn("+ TAMBAH 30 MENIT • Rp"+rupiah(availableUnits.getOrNull(hourlySpinner.selectedItemPosition)?.hourlyRate?.let{dsHalfHourPrice(it,30)}?:0),blue){addPricedTime(30)})
        box.addView(btn("+ TAMBAH 1 JAM • Rp"+rupiah(availableUnits.getOrNull(hourlySpinner.selectedItemPosition)?.hourlyRate?:0),purple){addPricedTime(60)})'''
if old not in s: raise SystemExit("Existing add 30 minute button not found")
s=s.replace(old,new,1)
old='''box.addView(label("Durasi lebih dari satu jam dibulatkan ke atas untuk harga paket per jam.",11f,muted))'''
new='''box.addView(label("Pembulatan otomatis per 30 menit: 1–30 menit = 30 menit, 31–60 menit = 1 jam, 61–90 menit = 1 jam 30 menit, dan seterusnya.",11f,muted))'''
if old not in s: raise SystemExit("Hourly duration help text not found")
s=s.replace(old,new,1)
old='''                    appendLine("Durasi: "+((minutes+59)/60)+" jam")
                    appendLine("Harga paket per jam: Rp"+rupiah(price));appendLine("Subtotal: Rp"+rupiah(amount))'''
new='''                    appendLine("Durasi: "+(minutes/60)+" jam "+(minutes%60)+" menit")
                    appendLine("Tarif per jam: Rp"+rupiah(price));appendLine("Subtotal: Rp"+rupiah(amount))'''
if old not in s: raise SystemExit("Hourly receipt duration text not found")
s=s.replace(old,new,1)
remote.write_text(s,encoding="utf-8")
print("Hourly manual durations, add-time billing, and receipts now use 30-minute blocks")
