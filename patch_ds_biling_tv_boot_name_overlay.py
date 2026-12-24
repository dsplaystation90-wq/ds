#!/usr/bin/env python3
from pathlib import Path
import sys

root = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("project/DS_GAME_RENTAL_SYSTEM_V1")
base = root / "tvserver/src/main/java/id/dsgame/tvserver"
activity = base / "MainActivity.kt"
receiver = base / "TvBootReceiver.kt"
service = base / "TvServerService.kt"
manifest = root / "tvserver/src/main/AndroidManifest.xml"

a = activity.read_text(encoding="utf-8")
if "private var overlayPermissionButton" not in a:
    anchor = "class MainActivity : Activity() {\n"
    if anchor not in a: raise SystemExit("TV MainActivity class anchor missing")
    a = a.replace(anchor, anchor + "    private var overlayPermissionButton: Button? = null\n", 1)

old = 'val name = EditText(this).apply { hint = "Nama TV, contoh: TV 01"; setText("TV 01") }'
new = """val tvPrefs = getSharedPreferences("ds_tv_config", MODE_PRIVATE)
        val name = EditText(this).apply {
            hint = "Nama TV, contoh: TV 01"
            setText(tvPrefs.getString("tv_name", "TV 01") ?: "TV 01")
            addTextChangedListener(object : android.text.TextWatcher {
                override fun beforeTextChanged(s: CharSequence?, start: Int, count: Int, after: Int) {}
                override fun onTextChanged(s: CharSequence?, start: Int, before: Int, count: Int) {
                    tvPrefs.edit().putString("tv_name", s?.toString()?.trim().orEmpty().ifBlank { "TV 01" }).apply()
                }
                override fun afterTextChanged(s: android.text.Editable?) {}
            })
        }"""
if old in a:
    a = a.replace(old, new, 1)
elif 'getSharedPreferences("ds_tv_config"' not in a:
    raise SystemExit("TV name EditText anchor missing")

old = """        val permission = Button(this).apply {
            text = "Izinkan tampil di atas aplikasi"
            setOnClickListener { startActivity(Intent(Settings.ACTION_MANAGE_OVERLAY_PERMISSION)) }
        }"""
new = """        val permission = Button(this).apply {
            text = if (Settings.canDrawOverlays(this@MainActivity)) "Izin overlay: AKTIF" else "Aktifkan izin tampil di atas aplikasi"
            setOnClickListener {
                val intent = Intent(Settings.ACTION_MANAGE_OVERLAY_PERMISSION,
                    android.net.Uri.parse("package:$packageName"))
                startActivity(intent)
            }
        }
        overlayPermissionButton = permission"""
if old in a:
    a = a.replace(old, new, 1)
elif 'overlayPermissionButton = permission' not in a:
    raise SystemExit("TV overlay permission button anchor missing")

old = '''                val i = Intent(this@MainActivity, TvServerService::class.java)
                i.putExtra("tv_name", name.text.toString().ifBlank { "TV" })
                startService(i)
                status.text = "Status: server dimulai di port 8765"'''
new = '''                val savedName = name.text.toString().trim().ifBlank { "TV 01" }
                tvPrefs.edit().putString("tv_name", savedName).commit()
                val i = Intent(this@MainActivity, TvServerService::class.java)
                i.putExtra("tv_name", savedName)
                if (android.os.Build.VERSION.SDK_INT >= android.os.Build.VERSION_CODES.O) startForegroundService(i)
                else startService(i)
                status.text = "Status: server aktif di port 8765; nama tersimpan: $savedName"'''
if old in a:
    a = a.replace(old, new, 1)
elif 'val savedName = name.text.toString().trim()' not in a:
    raise SystemExit("TV start button anchor missing")

if "override fun onResume()" not in a:
    anchor = "    private fun getIpAddress(): String {"
    if anchor not in a: raise SystemExit("TV getIpAddress anchor missing")
    a = a.replace(anchor, """    override fun onResume() {
        super.onResume()
        overlayPermissionButton?.text = if (Settings.canDrawOverlays(this))
            "Izin overlay: AKTIF" else "Aktifkan izin tampil di atas aplikasi"
    }

""" + anchor, 1)
activity.write_text(a, encoding="utf-8")

r = receiver.read_text(encoding="utf-8")
old = """        if (action != Intent.ACTION_BOOT_COMPLETED &&
            action != Intent.ACTION_MY_PACKAGE_REPLACED) return
        val service = Intent(context, TvServerService::class.java)"""
new = """        if (action != Intent.ACTION_BOOT_COMPLETED &&
            action != Intent.ACTION_MY_PACKAGE_REPLACED &&
            action != "android.intent.action.QUICKBOOT_POWERON") return
        val savedName = context.getSharedPreferences("ds_tv_config", Context.MODE_PRIVATE)
            .getString("tv_name", "TV 01") ?: "TV 01"
        val service = Intent(context, TvServerService::class.java).putExtra("tv_name", savedName)"""
if old in r:
    r = r.replace(old, new, 1)
elif "QUICKBOOT_POWERON" not in r:
    raise SystemExit("TV boot receiver action anchor missing")
receiver.write_text(r, encoding="utf-8")

s = service.read_text(encoding="utf-8")
old = "    override fun onStartCommand(intent: Intent?, flags: Int, startId: Int): Int = START_STICKY"
new = """    override fun onStartCommand(intent: Intent?, flags: Int, startId: Int): Int {
        val requestedName = intent?.getStringExtra("tv_name")?.trim().orEmpty()
        if (requestedName.isNotBlank()) {
            getSharedPreferences("ds_tv_config", MODE_PRIVATE).edit()
                .putString("tv_name", requestedName).apply()
        }
        return START_STICKY
    }"""
if old in s:
    s = s.replace(old, new, 1)
elif 'val requestedName = intent?.getStringExtra("tv_name")' not in s:
    raise SystemExit("TV service onStartCommand anchor missing")
service.write_text(s, encoding="utf-8")

m = manifest.read_text(encoding="utf-8")
needle = '<action android:name="android.intent.action.BOOT_COMPLETED" />'
receiver_start = m.find('android:name=".TvBootReceiver"')
if needle not in m or receiver_start < 0: raise SystemExit("TV manifest boot receiver/action missing")
receiver_end = m.find("</receiver>", receiver_start)
if receiver_end < 0: raise SystemExit("TV boot receiver closing tag missing")
receiver_block = m[receiver_start:receiver_end]
if "android.intent.action.QUICKBOOT_POWERON" not in receiver_block:
    receiver_block = receiver_block.replace(needle, needle + '\\n                <action android:name="android.intent.action.QUICKBOOT_POWERON" />', 1)
    m = m[:receiver_start] + receiver_block + m[receiver_end:]
manifest.write_text(m, encoding="utf-8")

checks = [
    ("TV name persistence", 'putString("tv_name"' in a),
    ("boot reads saved name", 'getSharedPreferences("ds_tv_config"' in r and "QUICKBOOT_POWERON" in r),
    ("service accepts saved name", 'getStringExtra("tv_name")' in s),
    ("overlay permission status", "Settings.canDrawOverlays(this)" in a),
    ("quick-boot action in TvBootReceiver", "android:name=\".TvBootReceiver\"" in m and m[m.find("android:name=\".TvBootReceiver\""):m.find("</receiver>", m.find("android:name=\".TvBootReceiver\""))].count("android.intent.action.QUICKBOOT_POWERON") == 1),
]
for label, ok in checks:
    if not ok: raise SystemExit("FAIL: " + label)
print("PASS: TV name is saved; boot/quick-boot starts server with saved name; overlay permission status is shown and checked.")
