#!/usr/bin/env python3
from pathlib import Path
import sys
root=Path(sys.argv[1]); p=root/"remote/src/main/java/id/dsgame/remote/MainActivity.kt"
s=p.read_text(encoding="utf-8")
s=s.replace('private data class RelaySale(val at:Long,val relay:Int,val mode:String,val start:Long,val end:Long,val minutes:Int,val amount:Int,val employee:String)','private data class RelaySale(val at:Long,val relay:Int,val mode:String,val start:Long,val end:Long,val minutes:Int,val amount:Int,val employee:String,val unit:String="")')
s=s.replace('if(x.size>=8)RelaySale(x[0].toLongOrNull()?:0L,x[1].toIntOrNull()?:0,x[2],x[3].toLongOrNull()?:0L,x[4].toLongOrNull()?:0L,x[5].toIntOrNull()?:0,x[6].toIntOrNull()?:0,x[7])else null','if(x.size>=8)RelaySale(x[0].toLongOrNull()?:0L,x[1].toIntOrNull()?:0,x[2],x[3].toLongOrNull()?:0L,x[4].toLongOrNull()?:0L,x[5].toIntOrNull()?:0,x[6].toIntOrNull()?:0,x[7],if(x.size>=9)x[8] else "")else null')
s=s.replace('listOf(it.at,it.relay,it.mode,it.start,it.end,it.minutes,it.amount,it.employee.replace("|","/")).joinToString("|")','listOf(it.at,it.relay,it.mode,it.start,it.end,it.minutes,it.amount,it.employee.replace("|","/"),it.unit.replace("|","/")).joinToString("|")')
s=s.replace('val sale=RelaySale(end,id,mode,start,end,relayMinutes(start,end),amount,user)','val sale=RelaySale(end,id,mode,start,end,relayMinutes(start,end),amount,user,prefs.getString(relayKey(id,"unit_name"),"")?:"")')
s=s.replace('appendLine("TV "+s.relay+" • "+s.mode)','appendLine("TV "+s.relay+" • "+s.unit.ifBlank{"Belum dipilih"}+" • "+s.mode)')
s=s.replace('appendLine("TV REGULER "+it.relay+" • "+it.mode+" • "+it.minutes+" menit • Rp"+rupiah(it.amount)+" • "+it.employee)','appendLine("TV REGULER "+it.relay+" • "+it.unit+" • "+it.mode+" • "+it.minutes+" menit • Rp"+rupiah(it.amount)+" • "+it.employee)')
marker='    private fun relaySettings(){if(role!="Owner")return'
code=r'''
    private data class RelayUnit(val id:String,val name:String,val relay:Int,val hourly:Int,val los:Int)
    private fun relayUnits():MutableList<RelayUnit>{
        val raw=prefs.getString("relay_tv_units","")?:""
        if(raw.isBlank()){val relayByTv=mapOf(1 to 4,2 to 3,3 to 2,4 to 1,5 to 5,6 to 6,7 to 7,8 to 8);return (1..8).map{tv->val relay=relayByTv[tv]?:tv;RelayUnit("unit_"+tv,"TV REGULER "+tv,relay,prefs.getInt("relay_hourly_rate",0),prefs.getInt("relay_los_rate",0))}.toMutableList()}
        val rows=try{val a=org.json.JSONArray(raw);(0 until a.length()).mapNotNull{i->val o=a.optJSONObject(i)?:return@mapNotNull null;RelayUnit(o.optString("id"),o.optString("name"),o.optInt("relay"),o.optInt("hourly"),o.optInt("los"))}.toMutableList()}catch(_:Exception){mutableListOf()}
        val legacyDefaults=rows.size==8&&rows.all{u->val n=u.id.removePrefix("unit_").toIntOrNull();n!=null&&u.id=="unit_"+n&&u.name=="PS "+n&&u.relay==n}
        if(legacyDefaults){val relayByTv=mapOf(1 to 4,2 to 3,3 to 2,4 to 1,5 to 5,6 to 6,7 to 7,8 to 8);for(i in rows.indices){val tv=i+1;rows[i]=rows[i].copy(name="TV REGULER "+tv,relay=relayByTv[tv]?:tv)};saveRelayUnits(rows)}
        return rows
    }
    private fun saveRelayUnits(rows:List<RelayUnit>){val a=org.json.JSONArray();rows.forEach{a.put(org.json.JSONObject().put("id",it.id).put("name",it.name).put("relay",it.relay).put("hourly",it.hourly).put("los",it.los))};prefs.edit().putString("relay_tv_units",a.toString()).apply()}
    private fun relayUnitFor(id:Int)=relayUnits().firstOrNull{it.relay==id}
    private fun relayEditUnit(old:RelayUnit?=null){
        if(role!="Owner")return
        val name=field("Nama unit PS",old?.name?:"PS Baru");val relay=field("Nomor relay ESP32 (1-8)",(old?.relay?:1).toString(),true)
        val hourly=field("Harga paket per jam (Rp)",(old?.hourly?:0).toString(),true);val los=field("Harga LOS per menit (Rp)",(old?.los?:0).toString(),true)
        val box=dialogColumn();box.addView(name);box.addView(relay);box.addView(hourly);box.addView(los)
        AlertDialog.Builder(this).setTitle(if(old==null)"TAMBAH UNIT PS" else "EDIT "+old.name).setView(box).setPositiveButton("SIMPAN"){_,_->
            val nm=name.text.toString().trim();val rn=relay.text.toString().toIntOrNull()?:0;val hr=hourly.text.toString().toIntOrNull()?:-1;val lr=los.text.toString().toIntOrNull()?:-1;val rows=relayUnits()
            if(nm.isBlank()||rn !in 1..8||hr<0||lr<0||rows.any{it.relay==rn&&it.id!=old?.id}){Toast.makeText(this,"Periksa nama, relay 1-8 (tidak boleh ganda), dan harga.",Toast.LENGTH_LONG).show();return@setPositiveButton}
            val item=RelayUnit(old?.id?:("unit_"+System.currentTimeMillis()),nm,rn,hr,lr)
            if(old==null)rows.add(item)else{val ix=rows.indexOfFirst{it.id==old.id};if(ix>=0)rows[ix]=item else rows.add(item)}
            saveRelayUnits(rows);Toast.makeText(this,"Unit dan harga berhasil disimpan",Toast.LENGTH_SHORT).show();bilingTvRegulerPage()
        }.setNegativeButton("BATAL",null).show()
    }
    private fun relayUnitManager(){
        if(role!="Owner")return
        val rows=relayUnits();val labels=rows.map{it.name+" • Relay "+it.relay+" • Jam Rp"+rupiah(it.hourly)+" • LOS/menit Rp"+rupiah(it.los)}.toMutableList();labels.add("＋ TAMBAH UNIT PS")
        AlertDialog.Builder(this).setTitle("EDIT UNIT PS & HARGA").setItems(labels.toTypedArray()){_,which->
            if(which==rows.size)relayEditUnit() else {val u=rows[which];AlertDialog.Builder(this).setTitle(u.name).setItems(arrayOf("EDIT NAMA & HARGA","HAPUS UNIT")){_,act->
                if(act==0)relayEditUnit(u)else AlertDialog.Builder(this).setTitle("Hapus "+u.name+"?").setMessage("Riwayat transaksi lama tetap tersimpan.").setPositiveButton("HAPUS"){_,_->saveRelayUnits(relayUnits().filterNot{it.id==u.id});bilingTvRegulerPage()}.setNegativeButton("BATAL",null).show()
            }.setNegativeButton("KEMBALI",null).show()}
        }.setPositiveButton("SELESAI",null).show()
    }
'''
if 'private data class RelayUnit(' not in s:s=s.replace(marker,code+'\n'+marker,1)
needle='top.addView(btn("PENGATURAN",panel){relaySettings()},LinearLayout.LayoutParams(0,-2,1f))'
if needle in s:
    s=s.replace(needle,'top.addView(btn("EDIT UNIT & HARGA",purple){relayUnitManager()},LinearLayout.LayoutParams(0,-2,1f));top.addView(btn("ESP32",panel){relaySettings()},LinearLayout.LayoutParams(0,-2,1f))',1)
else:
    print("Owner settings button anchor not found; leaving page controls unchanged.")

s=s.replace('val rate=prefs.getInt("relay_hourly_rate",0);if(rate<=0){Toast.makeText(this,"Owner belum mengatur harga per jam",Toast.LENGTH_LONG).show();return@setItems}','val unit=relayUnitFor(id);if(unit==null){Toast.makeText(this,"Owner belum menempatkan unit PS pada relay ini",Toast.LENGTH_LONG).show();return@setItems};val rate=unit.hourly;if(rate<=0){Toast.makeText(this,"Owner belum mengatur harga per jam untuk "+unit.name,Toast.LENGTH_LONG).show();return@setItems}')
s=s.replace('putInt(relayKey(id,"rate"),rate).putInt(relayKey(id,"fixed"),rate*hours)','putInt(relayKey(id,"rate"),rate).putInt(relayKey(id,"fixed"),rate*hours).putString(relayKey(id,"unit_id"),unit.id).putString(relayKey(id,"unit_name"),unit.name)')
s=s.replace('val rate=prefs.getInt("relay_los_rate",0);if(rate<=0){Toast.makeText(this,"Owner belum mengatur harga LOS per menit",Toast.LENGTH_LONG).show();return@setItems}','val unit=relayUnitFor(id);if(unit==null){Toast.makeText(this,"Owner belum menempatkan unit PS pada relay ini",Toast.LENGTH_LONG).show();return@setItems};val rate=unit.los;if(rate<=0){Toast.makeText(this,"Owner belum mengatur harga LOS per menit untuk "+unit.name,Toast.LENGTH_LONG).show();return@setItems}')
s=s.replace('putInt(relayKey(id,"fixed"),0).apply();relayLoadStatus()','putInt(relayKey(id,"fixed"),0).putString(relayKey(id,"unit_id"),unit.id).putString(relayKey(id,"unit_name"),unit.name).apply();relayLoadStatus()')
s=s.replace('h.addView(label("TV REGULER "+id,16f,white,true)', 'val cardUnit=relayUnitFor(id);h.addView(label(cardUnit?.name?: ("TV REGULER "+id),16f,white,true)')
s=s.replace('c.addView(label("Mode: "+mode.ifBlank{"Belum mulai"}+" • "+r.optString("name","Relay "+id),12f,muted))','val detailUnit=relayUnitFor(id);c.addView(label("Unit PS: "+(prefs.getString(relayKey(id,"unit_name"),"")?.takeIf{st>0}?:detailUnit?.name?:"Belum diatur")+" • Mode: "+mode.ifBlank{"Belum mulai"}+" • "+r.optString("name","Relay "+id),12f,muted))')

# Replace any anonymous 5-second refresh with the single shared callback.
import re
s=re.sub(
    r'android\.os\.Handler\(android\.os\.Looper\.getMainLooper\(\)\)\.postDelayed\(\{\s*if\s*\(tab\s*==\s*"Biling TV Reguler"\)\s*relayLoadStatus\(\)\s*\},\s*5000L\)',
    'relayRefreshHandler.removeCallbacks(relayRefreshRunnable);relayRefreshHandler.postDelayed(relayRefreshRunnable,5000L)',
    s,
    count=1
)

if "private val relayRefreshHandler" not in s:
    refresh_fields = """    private val relayRefreshHandler = android.os.Handler(android.os.Looper.getMainLooper())
    private val relayRefreshRunnable = object : Runnable {
        override fun run() {
            if (tab == "Biling TV Reguler") relayLoadStatus()
        }
    }
"""
    s=s.replace("    private fun bilingTvRegulerPage(){", refresh_fields+"    private fun bilingTvRegulerPage(){", 1)
s=s.replace(
    "private fun bilingTvRegulerPage(){\n        title(",
    "private fun bilingTvRegulerPage(){\n        content.removeAllViews()\n        relayRefreshHandler.removeCallbacks(relayRefreshRunnable)\n        title(",
    1
)
s=s.replace(
    'android.os.Handler(android.os.Looper.getMainLooper()).postDelayed({if(tab=="Biling TV Reguler")relayLoadStatus()},5000L)',
    'relayRefreshHandler.removeCallbacks(relayRefreshRunnable);relayRefreshHandler.postDelayed(relayRefreshRunnable,5000L)',
    1
)

p.write_text(s,encoding="utf-8")
print("Owner-only BILING TV Reguler unit editor and per-unit tariffs patched.")

# Owner unit list labels use Kotlin interpolation.
