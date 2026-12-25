#!/usr/bin/env python3
from pathlib import Path
import sys

root=Path(sys.argv[1])
remote=root/"remote/src/main/java/id/dsgame/remote/MainActivity.kt"
s=remote.read_text(encoding="utf-8")

imports="""import java.net.ServerSocket
import java.net.InetAddress
import java.net.Socket
import org.json.JSONArray
import org.json.JSONObject
import java.security.SecureRandom
import kotlin.concurrent.thread
"""
if "import java.net.ServerSocket" not in s:
    anchor="import java.net.HttpURLConnection\n"
    if anchor not in s: raise SystemExit("HTTP import anchor missing")
    s=s.replace(anchor,anchor+imports,1)
if "private val cleanerAuthFailures" not in s:
    s=s.replace('    private val tvProbeFailures = java.util.concurrent.ConcurrentHashMap<String, Int>()',
                '    private val tvProbeFailures = java.util.concurrent.ConcurrentHashMap<String, Int>()\n    private val cleanerAuthFailures = java.util.concurrent.ConcurrentHashMap<String, Pair<Int,Long>>()')

code=r'''
    private fun cleanerPairCode():String {
        var value=prefs.getString("cleaner_pair_code","")?:""
        if(value.length!=8 || !value.all{it.isDigit()}){
            value=SecureRandom().nextInt(100000000).toString().padStart(8,'0')
            prefs.edit().putString("cleaner_pair_code",value).apply()
        }
        return value
    }
    private fun cleanerAccessSettings(){
        if(role!="Owner")return
        val code=cleanerPairCode()
        AlertDialog.Builder(this).setTitle("PASANGKAN DS BILING CLEANER")
            .setMessage("Alamat IP HP kasir dapat dilihat di Pengaturan Wi-Fi Android.\n\nKode pasangan: "+code+"\nPort lokal: 8766\n\nCleaner hanya dapat melihat daftar TV, menambah/mengedit nama dan IP TV, serta menjalankan BERSIHKAN 10 MENIT.")
            .setPositiveButton("BUAT KODE BARU"){_,_->prefs.edit().putString("cleaner_pair_code","").apply();cleanerAccessSettings()}
            .setNegativeButton("TUTUP",null).show()
    }
    private fun startCleanerLocalServer(){
        thread(name="DSCleanerLAN"){
            try{
                ServerSocket(8766,16,InetAddress.getByName("0.0.0.0")).use{server->
                    while(!server.isClosed){
                        val client=server.accept()
                        thread(name="DSCleanerRequest"){handleCleanerRequest(client)}
                    }
                }
            }catch(_:Exception){}
        }
    }
    private fun handleCleanerRequest(client:Socket){
        client.use{socket->
            try{
                socket.soTimeout=5000
                val input=socket.getInputStream()
                val header=java.io.ByteArrayOutputStream()
                var state=0
                while(header.size()<16384 && state<4){
                    val b=input.read();if(b<0)return
                    header.write(b)
                    state=when{
                        state==0&&b==13->1
                        state==1&&b==10->2
                        state==2&&b==13->3
                        state==3&&b==10->4
                        b==13->1
                        else->0
                    }
                }
                if(state!=4){cleanerReply(socket.getOutputStream(),400,JSONObject().put("ok",false));return}
                val lines=header.toString("UTF-8").split("\r\n")
                val req=lines.firstOrNull()?.split(" ")?:emptyList()
                val method=req.getOrNull(0)?:""
                val path=req.getOrNull(1)?.substringBefore("?")?: "/"
                val headers=lines.drop(1).mapNotNull{line->
                    val i=line.indexOf(':')
                    if(i>0)line.substring(0,i).trim().lowercase() to line.substring(i+1).trim() else null
                }.toMap()
                val length=(headers["content-length"]?:"0").toIntOrNull()?:0
                if(length !in 0..8192){cleanerReply(socket.getOutputStream(),413,JSONObject().put("ok",false));return}
                val bytes=ByteArray(length);var got=0
                while(got<length){val n=input.read(bytes,got,length-got);if(n<0)break;got+=n}
                if(got!=length){cleanerReply(socket.getOutputStream(),400,JSONObject().put("ok",false));return}
                val remoteIp=socket.inetAddress.hostAddress?:"unknown"
                val now=System.currentTimeMillis()
                val previous=cleanerAuthFailures[remoteIp]
                if(previous!=null&&previous.first>=5&&now-previous.second<60000L){
                    cleanerReply(socket.getOutputStream(),429,JSONObject().put("ok",false).put("error","rate_limited"));return
                }
                if((headers["x-ds-cleaner-token"]?:"")!=cleanerPairCode()){
                    val next=if(previous!=null&&now-previous.second<60000L)Pair(previous.first+1,previous.second)else Pair(1,now)
                    cleanerAuthFailures[remoteIp]=next
                    cleanerReply(socket.getOutputStream(),401,JSONObject().put("ok",false));return
                }
                cleanerAuthFailures.remove(remoteIp)
                val result=when{
                    method=="GET"&&path=="/cleaner/tvs"->{
                        val ns=names();val isx=ips();val ps=ports();val arr=JSONArray()
                        ns.indices.forEach{i->arr.put(JSONObject().put("index",i).put("name",ns[i]).put("ip",isx.getOrElse(i){""}).put("port",ps.getOrElse(i){"8765"}))}
                        JSONObject().put("ok",true).put("tvs",arr)
                    }
                    method=="POST"&&path=="/cleaner/tv"->{
                        val d=JSONObject(String(bytes,Charsets.UTF_8))
                        val index=d.optInt("index",-1);val name=d.optString("name","").trim()
                        val ip=d.optString("ip","").trim();val port=d.optString("port","8765").trim()
                        if(name.isBlank()||name.length>40||ip.isBlank()||ip.length>64||port.toIntOrNull()?.let{it in 1..65535}!=true)
                            JSONObject().put("ok",false).put("error","invalid_tv")
                        else{
                            val ns=names();val isx=ips();val ps=ports();val ms=mins()
                            while(isx.size<ns.size)isx.add("")
                            while(ps.size<ns.size)ps.add("8765")
                            while(ms.size<ns.size)ms.add("60")
                            if(index==-1&&ns.size<64){ns.add(name);isx.add(ip);ps.add(port);ms.add("60");saveTvs(ns,isx,ps,ms);JSONObject().put("ok",true)}
                            else if(index in ns.indices){ns[index]=name;isx[index]=ip;while(ps.size<=index)ps.add("8765");ps[index]=port;while(ms.size<=index)ms.add("60");saveTvs(ns,isx,ps,ms);JSONObject().put("ok",true)}
                            else JSONObject().put("ok",false).put("error","tv_not_found")
                        }
                    }
                    method=="POST"&&path=="/cleaner/clean"->{
                        val index=JSONObject(String(bytes,Charsets.UTF_8)).optInt("index",-1)
                        val ns=names();val host=ips().getOrElse(index){""};val port=ports().getOrElse(index){"8765"}
                        val mode=if(index in ns.indices)timerState(index) else "INVALID"
                        val active=mode=="LOS"||mode=="PAUSED"||(mode=="RUNNING"&&prefs.getLong(timerKey(index,"end"),0L)>System.currentTimeMillis())
                        if(index !in ns.indices||host.isBlank()||port.toIntOrNull()?.let{it in 1..65535}!=true)
                            JSONObject().put("ok",false).put("error","tv_not_configured")
                        else if(active)JSONObject().put("ok",false).put("error","rental_active")
                        else{
                            val wake=cleanerSendTv(host,port,"/wake")
                            val clean=if(wake)cleanerSendTv(host,port,"/setup10") else false
                            JSONObject().put("ok",wake&&clean).put("wake",wake).put("clean",clean).put("tv",ns[index])
                        }
                    }
                    else->JSONObject().put("ok",false).put("error","not_allowed")
                }
                cleanerReply(socket.getOutputStream(),if(result.optBoolean("ok"))200 else 400,result)
            }catch(_:Exception){try{cleanerReply(socket.getOutputStream(),400,JSONObject().put("ok",false))}catch(_:Exception){}}
        }
    }
    private fun cleanerSendTv(host:String,port:String,command:String):Boolean{
        if(command!="/wake"&&command!="/setup10")return false
        return try{
            val c=(URL("http://"+host+":"+port+command).openConnection() as HttpURLConnection).apply{connectTimeout=3500;readTimeout=3500}
            val ok=c.responseCode in 200..299;c.disconnect();ok
        }catch(_:Exception){false}
    }
    private fun cleanerReply(out:OutputStream,status:Int,json:JSONObject){
        val body=json.toString().toByteArray(Charsets.UTF_8)
        val label=if(status==200)"OK" else if(status==401)"Unauthorized" else "Bad Request"
        out.write(("HTTP/1.1 "+status+" "+label+"\r\nContent-Type: application/json\r\nContent-Length: "+body.size+"\r\nConnection: close\r\nCache-Control: no-store\r\n\r\n").toByteArray(Charsets.UTF_8))
        out.write(body);out.flush()
    }
'''
if "private fun startCleanerLocalServer()" not in s:
    anchor="    override fun onCreate(savedInstanceState:Bundle?){super.onCreate(savedInstanceState);ensureDefaults();importDsGameMenu();showLogin()}"
    if anchor not in s: raise SystemExit("onCreate anchor missing")
    s=s.replace(anchor,code+"\n"+anchor.replace("showLogin()}","showLogin();startCleanerLocalServer()}"),1)

panel='panel("Akun & Hak Akses","Pengaturan akun Owner dan karyawan. Lisensi aplikasi tetap nonaktif sementara.",listOf("UBAH PASSWORD OWNER" to {passwordSettings()},"KELOLA AKUN KARYAWAN" to {openReportPagePopup("KELOLA AKUN KARYAWAN"){employeeAccountsPage()}}))'
if panel in s:
    s=s.replace(panel,'panel("Akun & Hak Akses","Pengaturan akun Owner dan karyawan.",listOf("UBAH PASSWORD OWNER" to {passwordSettings()},"KELOLA AKUN KARYAWAN" to {openReportPagePopup("KELOLA AKUN KARYAWAN"){employeeAccountsPage()}},"PASANGKAN DS BILING CLEANER" to {cleanerAccessSettings()}))',1)
elif "PASANGKAN DS BILING CLEANER" not in s:
    raise SystemExit("Owner settings anchor missing")

remote.write_text(s,encoding="utf-8")
settings=root/"settings.gradle"
st=settings.read_text(encoding="utf-8")
if 'include(":cleaner")' not in st:
    st=st.replace('include(":tvserver", ":remote")','include(":tvserver", ":remote", ":cleaner")')
    settings.write_text(st,encoding="utf-8")

module=root/"cleaner"
(module/"src/main/java/id/dsgame/cleaner").mkdir(parents=True,exist_ok=True)
(module/"build.gradle").write_text((Path("cleaner_module/build.gradle")).read_text(encoding="utf-8"),encoding="utf-8")
(module/"src/main/AndroidManifest.xml").write_text((Path("cleaner_module/AndroidManifest.xml")).read_text(encoding="utf-8"),encoding="utf-8")
(module/"src/main/java/id/dsgame/cleaner/MainActivity.kt").write_text((Path("cleaner_module/MainActivity.kt")).read_text(encoding="utf-8"),encoding="utf-8")
print("PASS: isolated Cleaner module and authenticated cashier-only routes created.")
