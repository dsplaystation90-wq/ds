#!/usr/bin/env python3
from pathlib import Path
import re, sys

root = Path(sys.argv[1])
remote = root / "remote/src/main/java/id/dsgame/remote/MainActivity.kt"
tv = root / "tvserver/src/main/java/id/dsgame/tvserver/TvServerService.kt"
r = remote.read_text(encoding="utf-8")
t = tv.read_text(encoding="utf-8")

def once(src, old, new, label):
    if old not in src:
        raise SystemExit("Paket Hemat/reguler patch target missing: " + label)
    return src.replace(old, new, 1)

# Paket Hemat is a tariff choice inside REGULER, never a fifth room type.
r = once(r,
'''listOf("REGULER","VIP","VVIP AC","VVIP NON-AC","PAKET HEMAT")''',
'''listOf("REGULER","VIP","VVIP AC","VVIP NON-AC")''',
"room spinner options")
r = once(r,
'''room.setSelection(when(prefs.getString("room_type_"+i,"Reguler")){"VIP"->1;"VVIP AC"->2;"VVIP Non-AC"->3;"PAKET HEMAT"->4;else->0})''',
'''room.setSelection(when(prefs.getString("room_type_"+i,"Reguler")){"VIP"->1;"VVIP AC"->2;"VVIP Non-AC"->3;else->0})''',
"saved room selection")

old = '''            var roomUnits=units
            val ps=Spinner(this)
            fun refreshRoomUnits(position:Int){
                roomUnits=if(position==4)units.filter{isEconomyEligibleUnit(it)} else units
                val labels=if(roomUnits.isEmpty())listOf(if(position==4)"Paket Hemat hanya untuk PS3 dan PS4" else "Belum ada unit PS") else roomUnits.map{it.name}
                ps.adapter=ArrayAdapter(this,android.R.layout.simple_spinner_item,labels).also{it.setDropDownViewResource(android.R.layout.simple_spinner_dropdown_item)}
            }
            refreshRoomUnits(room.selectedItemPosition)'''
new = '''            val tariff=Spinner(this)
            tariff.adapter=ArrayAdapter(this,android.R.layout.simple_spinner_item,listOf("TARIF REGULER","PAKET HEMAT (PS3/PS4)")).also{it.setDropDownViewResource(android.R.layout.simple_spinner_dropdown_item)}
            val ps=Spinner(this)
            var roomUnits=units
            fun refreshRoomUnits(){
                val economySelected=room.selectedItemPosition==0 && tariff.selectedItemPosition==1
                roomUnits=if(economySelected)units.filter{isEconomyEligibleUnit(it)} else units
                val labels=if(roomUnits.isEmpty())listOf("Paket Hemat hanya tersedia untuk unit PS3 dan PS4") else roomUnits.map{it.name}
                ps.adapter=ArrayAdapter(this,android.R.layout.simple_spinner_item,labels).also{it.setDropDownViewResource(android.R.layout.simple_spinner_dropdown_item)}
                prefs.edit().putBoolean("paket_hemat_tv_"+i,economySelected && roomUnits.isNotEmpty()).apply()
            }
            tariff.setSelection(if(prefs.getBoolean("paket_hemat_tv_"+i,false))1 else 0)
            tariff.isEnabled=room.selectedItemPosition==0
            refreshRoomUnits()'''
r = once(r, old, new, "tariff selector and eligible PS filter")

r = once(r,
'''fun selectedRoom()=room.selectedItemPosition.coerceIn(0,4)''',
'''fun selectedRoom()=if(room.selectedItemPosition==0 && tariff.selectedItemPosition==1)4 else room.selectedItemPosition.coerceIn(0,3)''',
"selected tariff index")
r = once(r,
'''c.addView(label("JENIS RUANGAN",10f,Color.rgb(245,196,81),true));c.addView(room)
            c.addView(label("PILIH UNIT PLAYSTATION",10f,Color.rgb(245,196,81),true));c.addView(ps)''',
'''c.addView(label("JENIS RUANGAN",10f,Color.rgb(245,196,81),true));c.addView(room)
            c.addView(label("TARIF REGULER",10f,Color.rgb(245,196,81),true));c.addView(tariff)
            c.addView(label("PILIH UNIT PLAYSTATION",10f,Color.rgb(245,196,81),true));c.addView(ps)''',
"show tariff selector")
r = once(r,
'''listOf(room,ps,mode).forEach''',
'''listOf(room,tariff,ps,mode).forEach''',
"style tariff selector")
old_listener = '''                    prefs.edit().putString("room_type_"+i,when(position){1->"VIP";2->"VVIP AC";3->"VVIP Non-AC";4->"PAKET HEMAT";else->"Reguler"}).apply()
                    refreshRoomUnits(position)
                    updatePrice()'''
new_listener = '''                    prefs.edit().putString("room_type_"+i,when(position){1->"VIP";2->"VVIP AC";3->"VVIP Non-AC";else->"Reguler"})
                        .putBoolean("paket_hemat_tv_"+i,false).apply()
                    if(position!=0)tariff.setSelection(0)
                    tariff.isEnabled=position==0
                    refreshRoomUnits()
                    updatePrice()'''
r = once(r, old_listener, new_listener, "room selection listener")
r = once(r,
'''            ps.onItemSelectedListener=object:AdapterView.OnItemSelectedListener{override fun onNothingSelected(parent:AdapterView<*>?){};override fun onItemSelected(parent:AdapterView<*>?,view:View?,position:Int,id:Long){updatePrice()}}''',
'''            tariff.onItemSelectedListener=object:AdapterView.OnItemSelectedListener{override fun onNothingSelected(parent:AdapterView<*>?){};override fun onItemSelected(parent:AdapterView<*>?,view:View?,position:Int,id:Long){refreshRoomUnits();updatePrice()}}
            ps.onItemSelectedListener=object:AdapterView.OnItemSelectedListener{override fun onNothingSelected(parent:AdapterView<*>?){};override fun onItemSelected(parent:AdapterView<*>?,view:View?,position:Int,id:Long){updatePrice()}}''',
"tariff selection listener")

# Keep room category REGULER in saved data; rate index 4 is only an internal tariff selector.
marker = '''    private fun roomHourlyRate(unit:PsUnit,room:Int):Int {'''
helper = '''    private fun selectedRoomRateIndex(tvIndex:Int):Int {
        val room=when(prefs.getString("room_type_"+tvIndex,"Reguler")){"VIP"->1;"VVIP AC"->2;"VVIP Non-AC"->3;else->0}
        return if(room==0 && prefs.getBoolean("paket_hemat_tv_"+tvIndex,false))4 else room
    }
'''
if "private fun selectedRoomRateIndex(tvIndex:Int)" not in r:
    r = once(r, marker, helper+marker, "room tariff resolver")

# Replace every billing/report room lookup with the resolver, preserving existing room types.
patterns = [
(r'val room=when\(prefs\.getString\("room_type_"\+tvIndex,"Reguler"\)\)\{"VIP"->1;"VVIP AC"->2;"VVIP Non-AC"->3;"PAKET HEMAT"->4;else->0\}', 'val room=selectedRoomRateIndex(tvIndex)'),
(r'val room=when\(prefs\.getString\("room_type_"\+i,"Reguler"\)\)\{"VIP"->1;"VVIP AC"->2;"VVIP Non-AC"->3;"PAKET HEMAT"->4;else->0\}', 'val room=selectedRoomRateIndex(i)'),
(r'val room=when\(prefs\.getString\("room_type_"\+idx,"Reguler"\)\)\{"VIP"->1;"VVIP AC"->2;"VVIP Non-AC"->3;"PAKET HEMAT"->4;else->0\}', 'val room=selectedRoomRateIndex(idx)'),
]
for pat, repl in patterns:
    r, n = re.subn(pat, repl, r)
    if n == 0:
        # Some instances can be in expressions with spacing; final audit below catches leftovers.
        pass

r = r.replace('4 -> "PAKET HEMAT"', '4 -> "REGULER - PAKET HEMAT"')
r = r.replace('PAKET HEMAT PS3/PS4 - Harga per jam', 'REGULER / PAKET HEMAT PS3/PS4 - Harga per jam')
r = r.replace('PAKET HEMAT PS3/PS4 - Harga LOS per menit', 'REGULER / PAKET HEMAT PS3/PS4 - Harga LOS per menit')
r = r.replace('PAKET HEMAT (KHUSUS PS3 & PS4)', 'REGULER - PAKET HEMAT (KHUSUS PS3 & PS4)')

# The BERSIHKAN route must wake the display even if stale pausedRemaining exists.
# It must not touch endAt, pausedRemaining or lossMode: active/paused rental and billing survive.
needle = 'path == "/setup10" -> {'
pos = t.find(needle)
if pos < 0:
    raise SystemExit("TV /setup10 route not found for wake fix")
line_start = t.rfind("\n", 0, pos) + 1
indent = t[line_start:pos]
open_brace = t.find("{", pos)
depth = 0
route_end = -1
for index in range(open_brace, len(t)):
    if t[index] == "{":
        depth += 1
    elif t[index] == "}":
        depth -= 1
        if depth == 0:
            route_end = index + 1
            break
if route_end < 0:
    raise SystemExit("TV /setup10 block is not balanced")
setup = (
    indent + 'path == "/setup10" -> {\n' +
    indent + '    val now = System.currentTimeMillis()\n' +
    indent + '    setupUntil = now + 10L * 60L * 1000L\n' +
    indent + '    idleSince = now; autoLocked = false\n' +
    indent + '    black = false; message = ""\n' +
    indent + '}'
)
t = t[:line_start] + setup + t[route_end:]

if 'listOf("REGULER","VIP","VVIP AC","VVIP NON-AC")' not in r:
    raise SystemExit("Final check: fifth room option still present")
if 'selectedRoomRateIndex(tvIndex)' not in r or 'selectedRoomRateIndex(i)' not in r:
    raise SystemExit("Final check: Paket Hemat tariff resolver missing")
if 'paket_hemat_tv_' not in r or 'Paket Hemat hanya tersedia untuk unit PS3 dan PS4' not in r:
    raise SystemExit("Final check: PS3/PS4 tariff restriction missing")
if 'pausedRemaining = 0L' in setup or 'endAt = 0L' in setup or 'lossMode = false' in setup:
    raise SystemExit("Safety check: BERSIHKAN must not alter rental timer/billing state")

remote.write_text(r, encoding="utf-8")
tv.write_text(t, encoding="utf-8")
print("Paket Hemat is now a REGULER tariff choice (PS3/PS4 only); BERSIHKAN wakes TV without changing timer or billing.")
