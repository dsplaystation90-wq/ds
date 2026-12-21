#!/usr/bin/env python3
from pathlib import Path
import sys
root=Path(sys.argv[1])
p=root/'remote/src/main/java/id/dsgame/remote/MainActivity.kt'
s=p.read_text(encoding='utf-8')

def replace_once(old,new,label):
    global s
    n=s.count(old)
    if n != 1:
        raise SystemExit(f'{label}: expected one anchor, found {n}; refusing partial patch')
    s=s.replace(old,new,1)

replace_once(
"""private data class RelayUnit(val id:String,val name:String,val relay:Int,val psType:String,val hourlyPS3:Int,val losPS3:Int,val hourlyPS4:Int,val losPS4:Int,val gpio:Int=-1)""",
"""private data class RelayUnit(val id:String,val name:String,val relay:Int,val psType:String,val hourlyPS3:Int,val losPS3:Int,val hourlyPS4:Int,val losPS4:Int,val gpio:Int=-1,val configured:Boolean=true)""",
"add configured flag")

replace_once(
"""if(raw.isBlank()){val relayByTv=mapOf(1 to 4,2 to 3,3 to 2,4 to 1,5 to 5,6 to 6,7 to 7,8 to 8);return (1..8).map{tv->val relay=relayByTv[tv]?:tv;RelayUnit("unit_"+tv,"TV REGULER "+tv,relay,"PS4",0,0,prefs.getInt("relay_hourly_rate",0),prefs.getInt("relay_los_rate",0))}.toMutableList()}""",
"""if(raw.isBlank()){val relayByTv=mapOf(1 to 4,2 to 3,3 to 2,4 to 1,5 to 5,6 to 6,7 to 7,8 to 8);return (1..8).map{tv->val relay=relayByTv[tv]?:tv;RelayUnit("unit_"+tv,"TV REGULER "+tv,relay,"PS4",0,0,prefs.getInt("relay_hourly_rate",0),prefs.getInt("relay_los_rate",0),-1,tv<=4)}.toMutableList()}""",
"mark default TV5-8 as unconfigured")

replace_once(
"""val rows=try{val a=org.json.JSONArray(raw);(0 until a.length()).mapNotNull{i->val o=a.optJSONObject(i)?:return@mapNotNull null;RelayUnit(o.optString("id"),o.optString("name"),o.optInt("relay"),o.optString("psType","PS4"),o.optInt("hourlyPS3",0),o.optInt("losPS3",0),o.optInt("hourlyPS4",o.optInt("hourly",0)),o.optInt("losPS4",o.optInt("los",0)),o.optInt("gpio",-1))}.toMutableList()}catch(_:Exception){mutableListOf()}""",
"""val rows=try{val a=org.json.JSONArray(raw);(0 until a.length()).mapNotNull{i->val o=a.optJSONObject(i)?:return@mapNotNull null;val id=o.optString("id");val nm=o.optString("name");val slot=id.removePrefix("unit_").toIntOrNull();val placeholder=slot in 5..8&&id=="unit_"+slot&&nm=="TV REGULER "+slot;RelayUnit(id,nm,o.optInt("relay"),o.optString("psType","PS4"),o.optInt("hourlyPS3",0),o.optInt("losPS3",0),o.optInt("hourlyPS4",o.optInt("hourly",0)),o.optInt("losPS4",o.optInt("los",0)),o.optInt("gpio",-1),o.optBoolean("configured",!placeholder))}.toMutableList()}catch(_:Exception){mutableListOf()}""",
"migrate existing default slots")

replace_once(
"""if(legacyDefaults){val relayByTv=mapOf(1 to 4,2 to 3,3 to 2,4 to 1,5 to 5,6 to 6,7 to 7,8 to 8);for(i in rows.indices){val tv=i+1;rows[i]=rows[i].copy(name="TV REGULER "+tv,relay=relayByTv[tv]?:tv)};saveRelayUnits(rows)}""",
"""if(legacyDefaults){val relayByTv=mapOf(1 to 4,2 to 3,3 to 2,4 to 1,5 to 5,6 to 6,7 to 7,8 to 8);for(i in rows.indices){val tv=i+1;rows[i]=rows[i].copy(name="TV REGULER "+tv,relay=relayByTv[tv]?:tv,configured=tv<=4)};saveRelayUnits(rows)}""",
"migrate legacy configured slots")

replace_once(
"""private fun saveRelayUnits(rows:List<RelayUnit>){val a=org.json.JSONArray();rows.forEach{a.put(org.json.JSONObject().put("id",it.id).put("name",it.name).put("relay",it.relay).put("psType",it.psType).put("hourlyPS3",it.hourlyPS3).put("losPS3",it.losPS3).put("hourlyPS4",it.hourlyPS4).put("losPS4",it.losPS4).put("gpio",it.gpio))};prefs.edit().putString("relay_tv_units",a.toString()).apply()}""",
"""private fun saveRelayUnits(rows:List<RelayUnit>){val a=org.json.JSONArray();rows.forEach{a.put(org.json.JSONObject().put("id",it.id).put("name",it.name).put("relay",it.relay).put("psType",it.psType).put("hourlyPS3",it.hourlyPS3).put("losPS3",it.losPS3).put("hourlyPS4",it.hourlyPS4).put("losPS4",it.losPS4).put("gpio",it.gpio).put("configured",it.configured))};prefs.edit().putString("relay_tv_units",a.toString()).apply()}""",
"persist configured flag")

replace_once(
"""private fun relayUnitFor(id:Int)=relayUnits().firstOrNull{it.relay==id}""",
"""private fun relayUnitFor(id:Int)=relayUnits().firstOrNull{it.relay==id&&it.configured}""",
"hide unconfigured placeholders from rental actions")

replace_once(
"""if(rows.any{it.relay==channel&&it.id!=old?.id})return@mapNotNull null""",
"""val occupant=rows.firstOrNull{it.relay==channel};if(occupant!=null&&occupant.id!=old?.id&&occupant.configured)return@mapNotNull null""",
"allow replacing unused default slots")

replace_once(
"""if(gpio<0||gpio>21||gpio in setOf(8,9,12,13))return@mapNotNull null""",
"""if(!ch.optBoolean("enabled",true)||gpio<0||gpio>21||gpio in setOf(8,9,12,13))return@mapNotNull null""",
"exclude disabled channels")

replace_once(
"""val item=RelayUnit(old?.id?:"unit_"+System.currentTimeMillis(),nm,selectedRelay,type,a,b,c,d,selectedGpio)
            if(old==null)rows.add(item)else{val ix=rows.indexOfFirst{it.id==old.id};if(ix>=0)rows[ix]=item else rows.add(item)}""",
"""val item=RelayUnit(old?.id?:"unit_"+System.currentTimeMillis(),nm,selectedRelay,type,a,b,c,d,selectedGpio,true)
            if(old==null){val slot=rows.indexOfFirst{it.relay==selectedRelay&&!it.configured};if(slot>=0)rows[slot]=item else rows.add(item)}else{rows.removeAll{it.relay==selectedRelay&&it.id!=old.id&&!it.configured};val ix=rows.indexOfFirst{it.id==old.id};if(ix>=0)rows[ix]=item else rows.add(item)}""",
"replace placeholder when adding or moving unit")

replace_once(
"""val labels=rows.map{it.name+" • GPIO "+it.gpio+" / CH"+it.relay+" • "+it.psType+" • PS3: Rp"+rupiah(it.hourlyPS3)+"/jam, Rp"+rupiah(it.losPS3)+"/mnt • PS4: Rp"+rupiah(it.hourlyPS4)+"/jam, Rp"+rupiah(it.losPS4)+"/mnt"}.toMutableList()""",
"""val labels=rows.map{it.name+" • "+(if(it.configured)"TERPASANG" else "BELUM DIPASANG")+" • GPIO "+it.gpio+" / CH"+it.relay+" • "+it.psType+" • PS3: Rp"+rupiah(it.hourlyPS3)+"/jam, Rp"+rupiah(it.losPS3)+"/mnt • PS4: Rp"+rupiah(it.hourlyPS4)+"/jam, Rp"+rupiah(it.losPS4)+"/mnt"}.toMutableList()""",
"show configured state in unit manager")

replace_once(
"""+" • GPIO "+(detailUnit?.gpio?:-1)+" / CH"+id+" • "+(detailUnit?.psType?: "PS?")""",
"""+" • GPIO "+r.optInt("gpio",detailUnit?.gpio?:-1)+" / CH"+id+" • "+(detailUnit?.psType?: "PS?")""",
"show live GPIO for unused channel cards")

p.write_text(s,encoding='utf-8')
print("PASS: GPIO unit-slot audit fixes applied")
