#!/usr/bin/env python3
from pathlib import Path
import re
import sys

root = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("project/DS_GAME_RENTAL_SYSTEM_V1")
remote = root / "remote/src/main/java/id/dsgame/remote/MainActivity.kt"
tv = root / "tvserver/src/main/java/id/dsgame/tvserver/TvServerService.kt"
if not remote.exists() or not tv.exists():
    raise SystemExit("Source MainActivity.kt or TvServerService.kt tidak ditemukan")

# Restore a prominent TV message field in the per-TV control menu.
r = remote.read_text(encoding="utf-8")
start = r.find("    private fun tvControl(i:Int){")
if start < 0:
    raise SystemExit("Fungsi tvControl tidak ditemukan")
end = r.find("    private fun foodPage()", start)
if end < 0:
    end = r.find("    private fun ", start + 30)
if end < 0:
    raise SystemExit("Batas fungsi tvControl tidak ditemukan")
part = r[start:end]

# Remove old message field declarations, then recreate it at the top of the menu.
part = re.sub(r'\s*val msg\s*=\s*field\("Pesan bawah layar"[^\n]*\)', "", part)
part = part.replace(
    '        val box=dialogColumn()',
    '        val box=dialogColumn()\n'
    '        val msg=field("Tulis pesan yang ingin ditampilkan di TV")\n'
    '        box.addView(label("PESAN UNTUK TV",14f,cyan,true))\n'
    '        box.addView(msg)\n',
    1
)
if 'val msg=field("Tulis pesan yang ingin ditampilkan di TV")' not in part:
    raise SystemExit("Gagal memasang kolom pesan di Menu TV")

send_button = 'box.addView(btn("Kirim pesan",blue){send("/text?text="+URLEncoder.encode(msg.text.toString(),"UTF-8"))})'
new_button = 'box.addView(btn("KIRIM PESAN KE TV",blue){val value=msg.text.toString().trim();if(value.isBlank())Toast.makeText(this,"Isi pesan terlebih dahulu",Toast.LENGTH_SHORT).show()else send("/text?text="+URLEncoder.encode(value,"UTF-8"))})'
if send_button in part:
    part = part.replace(send_button, new_button, 1)
elif 'KIRIM PESAN KE TV' not in part:
    marker = '        box.addView(btn("▶ MULAI PAKET PER JAM"'
    if marker not in part:
        marker = '        box.addView(btn("▶ MULAI PAKET LOS"'
    if marker not in part:
        raise SystemExit("Titik penempatan tombol kirim pesan tidak ditemukan")
    part = part.replace(marker, '        '+new_button+'\n'+marker, 1)
r = r[:start] + part + r[end:]
remote.write_text(r, encoding="utf-8")

# Make sure the TV server has the clear-image endpoint.
t = tv.read_text(encoding="utf-8")
if "import android.widget.ImageView" not in t:
    t = t.replace("import android.widget.TextView", "import android.widget.TextView\nimport android.widget.ImageView", 1)
if "import android.graphics.BitmapFactory" not in t:
    t = t.replace("import android.graphics.Color", "import android.graphics.Color\nimport android.graphics.BitmapFactory", 1)
if "@Volatile private var imageBytes: ByteArray? = null" not in t:
    t = t.replace('@Volatile private var message = ""',
                  '@Volatile private var message = ""\n    @Volatile private var imageBytes: ByteArray? = null', 1)

if 'path == "/clearimage" -> imageBytes = null' not in t:
    # Inject into the existing route dispatch, supporting the binary POST handler.
    if "} else when {" in t:
        t = t.replace("} else when {", '} else when {\n                                    path == "/clearimage" -> imageBytes = null', 1)
    elif "                                when {" in t:
        t = t.replace("                                when {", '                                when {\n                                    path == "/clearimage" -> imageBytes = null', 1)
    else:
        raise SystemExit("Dispatch HTTP TV tidak ditemukan untuk endpoint /clearimage")

# Replace the image-display branch so switching from image to text/timer always
# detaches the old overlay view from WindowManager.
image_pattern = re.compile(
    r'        val currentImage = imageBytes\n        if \(currentImage != null\) \{.*?\n            return\n        \}\n        val text = when \{',
    re.S
)
image_replacement = '''        val currentImage = imageBytes
        if (currentImage != null) {
            runOnMain {
                var iv = overlay as? ImageView
                if (iv == null) {
                    try { overlay?.let { wm?.removeView(it) } } catch (_: Exception) {}
                    overlay = null
                    iv = ImageView(this).apply { scaleType = ImageView.ScaleType.FIT_CENTER }
                    overlay = iv
                    try {
                        val type = if (Build.VERSION.SDK_INT >= 26) WindowManager.LayoutParams.TYPE_APPLICATION_OVERLAY else WindowManager.LayoutParams.TYPE_SYSTEM_ALERT
                        wm?.addView(iv, WindowManager.LayoutParams(WindowManager.LayoutParams.MATCH_PARENT, WindowManager.LayoutParams.MATCH_PARENT, type, WindowManager.LayoutParams.FLAG_NOT_FOCUSABLE or WindowManager.LayoutParams.FLAG_NOT_TOUCH_MODAL, PixelFormat.TRANSLUCENT).apply { gravity = Gravity.CENTER })
                    } catch (_: Exception) { overlay = null; return@runOnMain }
                }
                iv?.setBackgroundColor(Color.BLACK)
                iv?.setImageBitmap(BitmapFactory.decodeByteArray(currentImage, 0, currentImage.size))
            }
            return
        }
        val text = when {'''
t, n = image_pattern.subn(image_replacement, t, count=1)
if n == 0:
    # If the image branch has already been rewritten, verify that it is present.
    if "val currentImage = imageBytes" not in t or "as? ImageView" not in t:
        raise SystemExit("Blok tampilan gambar TV tidak ditemukan; tidak mengubah blok yang tidak dikenal")

# Before creating a TextView, remove any ImageView still attached to WindowManager.
needle = '            val v = overlay as? TextView ?: TextView(this).also {'
if needle in t and 'if (overlay != null && overlay !is TextView)' not in t:
    t = t.replace(needle,
        '            if (overlay != null && overlay !is TextView) {\n'
        '                try { overlay?.let { wm?.removeView(it) } } catch (_: Exception) {}\n'
        '                overlay = null\n'
        '            }\n' + needle, 1)

tv.write_text(t, encoding="utf-8")
print("Menu pesan TV dipulihkan; tombol hapus gambar sekarang melepas ImageView dari layar TV")
