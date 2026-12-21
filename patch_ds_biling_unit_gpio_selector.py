#!/usr/bin/env python3
from pathlib import Path
import sys
root=Path(sys.argv[1]); p=root/'remote/src/main/java/id/dsgame/remote/MainActivity.kt'
s=p.read_text(encoding='utf-8')
def replace_once(old,new,label):
    global s
    n=s.count(old)
    if n!=1: raise SystemExit(f'{label}: expected one anchor, found {n}; refusing partial patch')
    s=s.replace(old,new,1)
replace_once('private data class RelayUnit(val id:String,val name:String,val relay:Int,val psType:String,val hourlyPS3:Int,val losPS3:Int,val hourlyPS4:Int,val losPS4:Int)','private data class RelayUnit(val id:String,val name:String,val relay:Int,val psType:String,val hourlyPS3:Int,val losPS3:Int,val hourlyPS4:Int,val losPS4:Int,val gpio:Int=-1,val configured:Boolean=true)','add GPIO and configured fields')
replace_once('''if(raw.isBlank()){val relayByTv=mapOf(1 to 4,2 to 3,3 to 2,4 to 1,5 to 5,6 to 6,7 to 7,8 to 8);return (1..8).map{tv->val relay=relayByTv[tv]?:tv;RelayUnit("unit_"+tv,"TV REGULER "+tv,relay,"PS4",0,0,prefs.getInt("relay_hourly_rate",0),prefs.getInt("relay_los_rate",0))}.toMutableList()}''','''if(raw.isBlank()){val relayByTv=mapOf(1 to 4,2 to 3,3 to 2,4 to 1,5 to 5,6 to 6,7 to 7,8 to 8);return (1..8).map{tv->val relay=relayByTv[tv]?:tv;RelayUnit("unit_"+tv,"TV REGULER "+tv,relay,"PS4",0,0,prefs.getInt("relay_hourly_rate",0),prefs.getInt("relay_los_rate",0),-1,tv<=4)}.toMutableList()}''','mark unused default slots')
replace_once('''val rows=try{val a=org.json.JSONArray(raw);(0 until a.length()).mapNotNull{i->val o=a.optJSONObject(i)?:return@mapNotNull null;RelayUnit(o.optString("id"),o.optString("name"),o.optInt("relay"),o.optString("psType","PS4"),o.optInt("hourlyPS3",0),o.optInt("losPS3",0),o.optInt("hourlyPS4",o.optInt("hourly",0)),o.optInt("losPS4",o.optInt("los",0)))}.toMutableList()}catch(_:Exception){mutableListOf()}''','''val rows=try{val a=org.json.JSONArray(raw);(0 until a.length()).mapNotNull{i->val o=a.optJSONObject(i)?:return@mapNotNull null;val id=o.optString("id");val nm=o.optString("name");val slot=id.removePrefix("unit_").toIntOrNull();val defaultRate=o.optInt("hourlyPS4",o.optInt("hourly",0))==prefs.getInt("relay_hourly_rate",0)&&o.optInt("losPS4",o.optInt("los",0))==prefs.getInt("relay_los_rate",0)&&o.optInt("hourlyPS3",0)==0&&o.optInt("losPS3",0)==0;val placeholder=slot!=null&&slot in 5..8&&id=="unit_"+slot&&nm=="TV REGULER "+slot&&defaultRate;RelayUnit(id,nm,o.optInt("relay"),o.optString("psType","PS4"),o.optInt("hourlyPS3",0),o.optInt("losPS3",0),o.optInt("hourlyPS4",o.optInt("hourly",0)),o.optInt("losPS4",o.optInt("los",0)),o.optInt("gpio",-1),o.optBoolean("configured",!placeholder))}.toMutableList()}catch(_:Exception){mutableListOf()}''','migrate old saved placeholders safely')
replace_once('''if(legacyDefaults){val relayByTv=mapOf(1 to 4,2 to 3,3 to 2,4 to 1,5 to 5,6 to 6,7 to 7,8 to 8);for(i in rows.indices){val tv=i+1;rows[i]=rows[i].copy(name="TV REGULER "+tv,relay=relayByTv[tv]?:tv)};saveRelayUnits(rows)}''','''if(legacyDefaults){val relayByTv=mapOf(1 to 4,2 to 3,3 to 2,4 to 1,5 to 5,6 to 6,7 to 7,8 to 8);for(i in rows.indices){val tv=i+1;rows[i]=rows[i].copy(name="TV REGULER "+tv,relay=relayByTv[tv]?:tv,configured=tv<=4)};saveRelayUnits(rows)}''','migrate legacy default units')
replace_once('''private fun saveRelayUnits(rows:List<RelayUnit>){val a=org.json.JSONArray();rows.forEach{a.put(org.json.JSONObject().put("id",it.id).put("name",it.name).put("relay",it.relay).put("psType",it.psType).put("hourlyPS3",it.hourlyPS3).put("losPS3",it.losPS3).put("hourlyPS4",it.hourlyPS4).put("losPS4",it.losPS4))};prefs.edit().putString("relay_tv_units",a.toString()).apply()}''','''private fun saveRelayUnits(rows:List<RelayUnit>){val a=org.json.JSONArray();rows.forEach{a.put(org.json.JSONObject().put("id",it.id).put("name",it.name).put("relay",it.relay).put("psType",it.psType).put("hourlyPS3",it.hourlyPS3).put("losPS3",it.losPS3).put("hourlyPS4",it.hourlyPS4).put("losPS4",it.losPS4).put("gpio",it.gpio).put("configured",it.configured))};prefs.edit().putString("relay_tv_units",a.toString()).apply()}''','persist GPIO and configured flag')
replace_once('private fun relayUnitFor(id:Int)=relayUnits().firstOrNull{it.relay==id}','private fun relayUnitFor(id:Int)=relayUnits().firstOrNull{it.relay==id&&it.configured}','ignore unconfigured placeholders for billing')
start=s.index('    private fun relayEditUnit(old:RelayUnit?=null){')
end=s.index('    private fun relayUnitManager(){',start)
new_func=r'''    private fun relayEditUnit(old:RelayUnit?=null){
        if(role!="Owner")return
        thread{try{
            val cfg=relayHttp("/api/config")
            val channels=cfg.optJSONArray("relays")?:throw Exception("ESP32 tidak mengirim daftar GPIO. Pastikan endpoint /api/config tersedia.")
            if(channels.length()!=8)throw Exception("Konfigurasi ESP32 harus berisi tepat 8 channel.")
            val live=relayHttp("/api/status").optJSONArray("relays")?:throw Exception("Status relay tidak lengkap")
            for(i in 0 until live.length()){val r=live.optJSONObject(i)?:continue;if(r.optBoolean("state")||r.optBoolean("timer"))throw Exception("Hentikan semua sesi dan timer sebelum mengubah pasangan unit TV dengan GPIO.")}
            val rows=relayUnits()
            val choices=(0 until channels.length()).mapNotNull{i->
                val ch=channels.optJSONObject(i)?:return@mapNotNull null
                val gpio=ch.optInt("gpio",-1);val channel=i+1
                if(!ch.optBoolean("enabled",true)||gpio<0||gpio>21||gpio in setOf(8,9,12,13))return@mapNotNull null
                val occupant=rows.firstOrNull{it.relay==channel}
                if(occupant!=null&&occupant.id!=old?.id&&occupant.configured)return@mapNotNull null
                Triple(gpio,channel,ch.optString("name","Relay $channel"))
            }.sortedBy{it.first}
            if(choices.isEmpty())throw Exception("Belum ada GPIO aktif yang tersedia. Atur GPIO CH yang belum dipakai di menu GPIO ESP32 terlebih dahulu.")
            runOnUiThread{
                val labels=choices.map{"GPIO \${it.first}  •  CH\${it.second}  •  \${it.third}"}.toTypedArray()
                AlertDialog.Builder(this).setTitle("PILIH GPIO UNTUK UNIT TV").setItems(labels){_,which->
                    val selected=choices[which]
                    relayEditUnitDetails(old,selected.second,selected.first)
                }.setNegativeButton("BATAL",null).show()
            }
        }catch(e:Exception){runOnUiThread{Toast.makeText(this,"Tidak bisa membaca pilihan GPIO: \${e.message}",Toast.LENGTH_LONG).show()}}}
    }
    private fun relayEditUnitDetails(old:RelayUnit?,selectedRelay:Int,selectedGpio:Int){
        val name=field("Nama kartu TV",old?.name?:"TV REGULER")
        val psType=field("Jenis PS (PS3 / PS4)",old?.psType?:"PS4")
        val h3=field("Harga PS3 paket per jam (Rp)",(old?.hourlyPS3?:0).toString(),true);val l3=field("Harga PS3 LOS per menit (Rp)",(old?.losPS3?:0).toString(),true)
        val h4=field("Harga PS4 paket per jam (Rp)",(old?.hourlyPS4?:0).toString(),true);val l4=field("Harga PS4 LOS per menit (Rp)",(old?.losPS4?:0).toString(),true)
        val box=dialogColumn();box.addView(label("GPIO $selectedGpio  →  ESP32 CH$selectedRelay",14f,cyan,true));box.addView(name);box.addView(psType);box.addView(h3);box.addView(l3);box.addView(h4);box.addView(l4)
        AlertDialog.Builder(this).setTitle(if(old==null)"TAMBAH UNIT PS" else "EDIT \${old.name}").setView(box).setPositiveButton("SIMPAN"){_,_->
            val nm=name.text.toString().trim();val type=psType.text.toString().trim().uppercase(Locale.US)
            val a=h3.text.toString().toIntOrNull()?:-1;val b=l3.text.toString().toIntOrNull()?:-1;val c=h4.text.toString().toIntOrNull()?:-1;val d=l4.text.toString().toIntOrNull()?:-1;val rows=relayUnits()
            if(nm.isBlank()||selectedRelay !in 1..8||selectedGpio !in 0..21||selectedGpio in setOf(8,9,12,13)||type !in setOf("PS3","PS4")||minOf(a,b,c,d)<0||rows.any{it.relay==selectedRelay&&it.id!=old?.id&&it.configured}){Toast.makeText(this,"GPIO/CH sudah dipakai atau data harga belum benar.",Toast.LENGTH_LONG).show();return@setPositiveButton}
            val item=RelayUnit(old?.id?:"unit_"+System.currentTimeMillis(),nm,selectedRelay,type,a,b,c,d,selectedGpio,true)
            if(old==null){val slot=rows.indexOfFirst{it.relay==selectedRelay&&!it.configured};if(slot>=0)rows[slot]=item else rows.add(item)}else{rows.removeAll{it.relay==selectedRelay&&it.id!=old.id&&!it.configured};val ix=rows.indexOfFirst{it.id==old.id};if(ix>=0)rows[ix]=item else rows.add(item)}
            saveRelayUnits(rows);Toast.makeText(this,"\${nm} tersambung ke GPIO $selectedGpio (CH$selectedRelay)",Toast.LENGTH_LONG).show();bilingTvRegulerPage()
        }.setNegativeButton("BATAL",null).show()
    }
'''
s=s[:start]+new_func+s[end:]
replace_once('''val labels=rows.map{it.name+" • "+it.psType+" • Relay "+it.relay+" • PS3: Rp"+rupiah(it.hourlyPS3)+"/jam, Rp"+rupiah(it.losPS3)+"/mnt • PS4: Rp"+rupiah(it.hourlyPS4)+"/jam, Rp"+rupiah(it.losPS4)+"/mnt"}.toMutableList()''','''val labels=rows.map{it.name+" • "+(if(it.configured)"TERPASANG" else "BELUM DIPASANG")+" • GPIO "+it.gpio+" / CH"+it.relay+" • "+it.psType+" • PS3: Rp"+rupiah(it.hourlyPS3)+"/jam, Rp"+rupiah(it.losPS3)+"/mnt • PS4: Rp"+rupiah(it.hourlyPS4)+"/jam, Rp"+rupiah(it.losPS4)+"/mnt"}.toMutableList()''','show unused slot state')
anchor='''                    val result=relayHttp("/api/config","POST",cfg)
                    if(!result.optBoolean("success",false))throw Exception(result.optString("error","ESP32 tidak mengonfirmasi penyimpanan"))
                    prefs.edit().remove("relay_status_cache").putBoolean("relay_status_loaded",false).apply()'''
replacement='''                    val result=relayHttp("/api/config","POST",cfg)
                    if(!result.optBoolean("success",false))throw Exception(result.optString("error","ESP32 tidak mengonfirmasi penyimpanan"))
                    val unitRows=relayUnits().map{u->if(u.relay==index+1)u.copy(gpio=pin)else u};saveRelayUnits(unitRows)
                    prefs.edit().remove("relay_status_cache").putBoolean("relay_status_loaded",false).apply()'''
replace_once(anchor,replacement,'sync GPIO editor with unit mapping')
replace_once('''+" • "+(detailUnit?.psType?: "PS?")+" • Mode: "+mode.ifBlank{"Belum mulai"}+" • "+r.optString("name","Relay "+id)''','''+" • GPIO "+r.optInt("gpio",detailUnit?.gpio?:-1)+" / CH"+id+" • "+(detailUnit?.psType?: "PS?")+" • Mode: "+mode.ifBlank{"Belum mulai"}+" • "+r.optString("name","Relay "+id)''','show physical GPIO on card')
p.write_text(s,encoding='utf-8')
print('PASS: GPIO-based unit selector and placeholder-slot fixes applied')
