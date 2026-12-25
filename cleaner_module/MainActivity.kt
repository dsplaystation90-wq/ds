package id.dsgame.cleaner

import android.app.Activity
import android.app.AlertDialog
import android.os.Bundle
import android.graphics.Color
import android.widget.*
import org.json.JSONObject
import org.json.JSONArray
import java.net.HttpURLConnection
import java.net.URL
import kotlin.concurrent.thread

class MainActivity : Activity() {
    private val prefs by lazy { getSharedPreferences("ds_cleaner", MODE_PRIVATE) }
    private lateinit var root: LinearLayout
    private var host = ""
    private var token = ""
    private data class Tv(val index:Int,val name:String,val ip:String,val port:String)
    private var tvs = mutableListOf<Tv>()
    private val blue = Color.rgb(30,92,180)
    private val green = Color.rgb(25,145,95)
    private val dark = Color.rgb(24,38,58)

    override fun onCreate(savedInstanceState:Bundle?) {
        super.onCreate(savedInstanceState)
        host=prefs.getString("host","")?: ""
        token=prefs.getString("token","")?: ""
        render()
        if(host.isNotBlank() && token.length==8) sync()
    }
    private fun dp(v:Int)=(v*resources.displayMetrics.density).toInt()
    private fun label(s:String,size:Float=15f,bold:Boolean=false)=TextView(this).apply {
        text=s;textSize=size;setTextColor(Color.rgb(30,42,58))
        if(bold)setTypeface(null,android.graphics.Typeface.BOLD)
        setPadding(0,dp(4),0,dp(4))
    }
    private fun button(s:String,color:Int,action:()->Unit)=Button(this).apply {
        text=s;isAllCaps=false;setTextColor(Color.WHITE)
        backgroundTintList=android.content.res.ColorStateList.valueOf(color)
        setOnClickListener{action()}
    }
    private fun field(hintText:String,value:String="")=EditText(this).apply {
        hint=hintText;setText(value);isSingleLine=true;setPadding(dp(12),dp(8),dp(12),dp(8))
    }
    private fun render() {
        root=LinearLayout(this).apply {
            orientation=LinearLayout.VERTICAL;setPadding(dp(18),dp(18),dp(18),dp(18))
            setBackgroundColor(Color.rgb(244,247,251))
        }
        val scroll=ScrollView(this);scroll.addView(root);setContentView(scroll)
        root.addView(label("DS BILING CLEANER",24f,true))
        root.addView(label("Pilih TV lalu tekan BERSIHKAN 10 MENIT. Aplikasi ini tidak memiliki menu kasir atau rental."))
        val ip=field("IP HP kasir, contoh 192.168.1.10",host)
        val code=field("Kode pasangan 8 angka",token).apply { inputType=android.text.InputType.TYPE_CLASS_NUMBER }
        root.addView(ip);root.addView(code)
        root.addView(button("SAMBUNGKAN / SINKRONKAN",blue) {
            host=ip.text.toString().trim().removePrefix("http://").substringBefore(':')
            token=code.text.toString().trim()
            if(host.isBlank()||token.length!=8){toast("Isi IP kasir dan kode pasangan 8 angka");return@button}
            prefs.edit().putString("host",host).putString("token",token).apply()
            sync()
        })
        root.addView(button("TAMBAH TV",dark){editTv(null)})
        if(tvs.isEmpty())root.addView(label("Belum ada daftar TV. Sambungkan ke HP kasir untuk sinkronisasi.",13f))
        tvs.forEach { tv ->
            val card=LinearLayout(this).apply {
                orientation=LinearLayout.VERTICAL;setPadding(dp(14),dp(12),dp(14),dp(12))
                setBackgroundColor(Color.WHITE);elevation=dp(2).toFloat()
            }
            card.addView(label(tv.name,18f,true))
            card.addView(label(tv.ip + ":" + tv.port,12f))
            card.addView(button("BERSIHKAN 10 MENIT",green){clean(tv)})
            card.addView(button("EDIT NAMA / IP",blue){editTv(tv)})
            root.addView(card);root.addView(Space(this),LinearLayout.LayoutParams(1,dp(10)))
        }
    }
    private fun sync() {
        request("GET","/cleaner/tvs",null) { result ->
            if(!result.optBoolean("ok")){toast("Gagal sinkronisasi daftar TV");return@request}
            val arr=result.optJSONArray("tvs")?:JSONArray()
            tvs.clear()
            for(i in 0 until arr.length()) {
                val x=arr.getJSONObject(i)
                tvs.add(Tv(x.optInt("index"),x.optString("name"),x.optString("ip"),x.optString("port","8765")))
            }
            runOnUiThread{render();toast("Daftar TV berhasil disinkronkan")}
        }
    }
    private fun editTv(old:Tv?) {
        val name=field("Nama TV",old?.name?:"")
        val ip=field("IP TV",old?.ip?:"")
        val port=field("Port TV",old?.port?:"8765")
        val box=LinearLayout(this).apply {
            orientation=LinearLayout.VERTICAL;setPadding(dp(18),dp(8),dp(18),0)
            addView(name);addView(ip);addView(port)
        }
        AlertDialog.Builder(this).setTitle(if(old==null)"Tambah TV" else "Edit TV").setView(box)
            .setPositiveButton("SIMPAN"){_,_->
                val n=name.text.toString().trim()
                val a=ip.text.toString().trim()
                val p=port.text.toString().trim()
                if(n.isBlank()||a.isBlank()||p.toIntOrNull()?.let{it in 1..65535}!=true) {
                    toast("Nama, IP, dan port harus benar");return@setPositiveButton
                }
                val body=JSONObject().put("index",old?.index?:-1).put("name",n).put("ip",a).put("port",p)
                request("POST","/cleaner/tv",body){res->if(res.optBoolean("ok"))sync() else toast("Gagal menyimpan TV")}
            }.setNegativeButton("BATAL",null).show()
    }
    private fun clean(tv:Tv) {
        AlertDialog.Builder(this).setTitle("BERSIHKAN " + tv.name + "?")
            .setMessage("HP kasir mencoba membangunkan TV, lalu mengaktifkan tampilan normal selama 10 menit. Tidak memulai rental atau mengubah tagihan.")
            .setNegativeButton("BATAL",null).setPositiveButton("BERSIHKAN SEKARANG"){_,_->
                request("POST","/cleaner/clean",JSONObject().put("index",tv.index)){res->
                    if(res.optBoolean("ok"))toast(tv.name + " siap dibersihkan selama 10 menit")
                    else if(res.optString("error")=="rental_active")toast("TV masih memiliki rental aktif. Pembersihan diblokir.")
                    else if(res.optBoolean("wake"))toast("TV terbangun, tetapi perintah bersihkan gagal")
                    else toast("Tidak dapat menghubungi TV. Periksa jaringan dan status TV.")
                }
            }.show()
    }
    private fun request(method:String,path:String,body:JSONObject?,done:(JSONObject)->Unit) {
        if(host.isBlank()||token.length!=8){toast("Hubungkan ke HP kasir terlebih dahulu");return}
        thread {
            try {
                val c=(URL("http://" + host + ":8766" + path).openConnection() as HttpURLConnection).apply {
                    connectTimeout=5000;readTimeout=7000;requestMethod=method
                    setRequestProperty("X-DS-Cleaner-Token",token)
                    if(body!=null) {
                        doOutput=true;setRequestProperty("Content-Type","application/json; charset=utf-8")
                        outputStream.use{it.write(body.toString().toByteArray(Charsets.UTF_8))}
                    }
                }
                val stream=if(c.responseCode in 200..299)c.inputStream else c.errorStream
                val raw=stream?.bufferedReader()?.use{it.readText()}?:"{}"
                c.disconnect()
                val result=JSONObject(raw)
                runOnUiThread{done(result)}
            } catch(e:Exception) {
                runOnUiThread{toast("Gagal terhubung ke HP kasir: " + (e.localizedMessage?:"periksa Wi-Fi"))}
            }
        }
    }
    private fun toast(s:String)=Toast.makeText(this,s,Toast.LENGTH_LONG).show()
}
