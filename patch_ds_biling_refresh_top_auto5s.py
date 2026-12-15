from pathlib import Path
import sys

root = Path(sys.argv[1])
p = root / "remote/src/main/java/id/dsgame/remote/MainActivity.kt"
s = p.read_text()

old = '''    private fun dashboard(){
        title("DS BILING  •  DASHBOARD","DS GAME  |  Pusat kontrol rental PlayStation")
        val top=LinearLayout(this).apply{orientation=LinearLayout.HORIZONTAL;gravity=Gravity.CENTER_VERTICAL}
'''
new = '''    private fun dashboard(){
        title("DS BILING  •  DASHBOARD","DS GAME  |  Pusat kontrol rental PlayStation")
        val refreshTargets = mutableListOf<Pair<String, TextView>>()
        val top=LinearLayout(this).apply{orientation=LinearLayout.HORIZONTAL;gravity=Gravity.CENTER_VERTICAL}
'''
assert old in s, "dashboard header anchor not found"
s = s.replace(old, new, 1)

old = '''        top.addView(brand);top.addView(btn("TAGIHAN & PEMBAYARAN",green){showPayBillsPopup()})
'''
new = '''        top.addView(brand)
        top.addView(btn("↻ REFRESH",purple){ refreshTargets.forEach { (host, view) -> checkTvConnection(host, "8765", view) } })
        top.addView(btn("TAGIHAN",green){showPayBillsPopup()})
'''
assert old in s, "top action anchor not found"
s = s.replace(old, new, 1)

old = '''            val ip=ips().getOrElse(i){""};checkTvConnection(ip,ports().getOrElse(i){"8765"},status)
'''
new = '''            val ip=ips().getOrElse(i){""}
            val port=ports().getOrElse(i){"8765"}
            refreshTargets.add(ip to status)
            checkTvConnection(ip,port,status)
            thread {
                while (!status.isAttachedToWindow) Thread.sleep(100)
                while (status.isAttachedToWindow && !isFinishing) {
                    Thread.sleep(5000)
                    if (status.isAttachedToWindow && !isFinishing) checkTvConnection(ip,port,status)
                }
            }
'''
assert old in s, "connection status anchor not found"
s = s.replace(old, new, 1)

old = '''        val bottom=LinearLayout(this).apply{orientation=LinearLayout.HORIZONTAL}
        bottom.addView(btn("↻ REFRESH",purple){render()},LinearLayout.LayoutParams(0,-2,1f))
        bottom.addView(btn("+ TAMBAH TV",blue){addTv()},LinearLayout.LayoutParams(0,-2,1f));content.addView(bottom)
'''
new = '''        val bottom=LinearLayout(this).apply{orientation=LinearLayout.HORIZONTAL}
        bottom.addView(btn("+ TAMBAH TV",blue){addTv()},LinearLayout.LayoutParams(0,-2,1f))
        content.addView(bottom)
'''
assert old in s, "bottom refresh anchor not found"
s = s.replace(old, new, 1)

p.write_text(s)
print("OK: tombol Refresh dipindahkan ke bagian atas Beranda; status koneksi diperbarui otomatis tiap 5 detik tanpa render ulang.")
