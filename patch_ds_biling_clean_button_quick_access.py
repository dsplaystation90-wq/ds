#!/usr/bin/env python3
from pathlib import Path
import sys

root=Path(sys.argv[1])
p=root/"remote/src/main/java/id/dsgame/remote/MainActivity.kt"
s=p.read_text(encoding="utf-8")

old='''        box.addView(btn("BERSIHKAN • 10 MENIT",green){
            AlertDialog.Builder(this).setTitle("BERSIHKAN • "+tvName)
                .setMessage("TV akan tampil normal selama 10 menit agar karyawan dapat menyalakan dan mengatur PS. Tidak memulai timer rental dan tidak mengubah tagihan. Setelah 10 menit, TV kembali terkunci jika Kunci TV Otomatis aktif.")
                .setNegativeButton("BATAL",null)
                .setPositiveButton("BERSIHKAN SEKARANG"){_,_->send("/setup10"){
                    Toast.makeText(this,tvName+" normal selama 10 menit",Toast.LENGTH_LONG).show()
                }}.show()
        })'''
if s.count(old)!=1:
    raise SystemExit(f"Expected exactly one existing BERSIHKAN button, found {s.count(old)}")

s=s.replace(old,"",1)
anchor='''        fun send(path:String, done:()->Unit={}){
            sendTvControlCommand(i,path,done)
        }'''
new=anchor+'''
        // Prominent quick action for staff; dedicated row keeps all other controls unchanged.
        val cleanButton=btn("BERSIHKAN • 10 MENIT",green){
            AlertDialog.Builder(this).setTitle("BERSIHKAN • "+tvName)
                .setMessage("TV dibangunkan dan kembali ke tampilan normal selama 10 menit. Tidak memulai rental dan tidak mengubah timer, tagihan, pembayaran, atau laporan PS.")
                .setNegativeButton("BATAL",null)
                .setPositiveButton("BERSIHKAN SEKARANG"){_,_->
                    prefs.edit().putBoolean("tv_manual_lock_"+i,false)
                        .putBoolean("tv_manual_sleep_"+i,false)
                        .putBoolean("tv_manual_wake_"+i,true).apply()
                    send("/wake"){
                        send("/setup10"){
                            Toast.makeText(this,tvName+" siap dibersihkan selama 10 menit",Toast.LENGTH_LONG).show()
                        }
                    }
                }.show()
        }.apply{
            minHeight=(58*resources.displayMetrics.density).toInt()
            textSize=16f
            setPadding(18,12,18,12)
        }
        box.addView(cleanButton)'''
if s.count(anchor)!=1:
    raise SystemExit(f"Expected exactly one tvControl send helper, found {s.count(anchor)}")
s=s.replace(anchor,new,1)

if s.count('btn("BERSIHKAN • 10 MENIT"')!=1:
    raise SystemExit("BERSIHKAN button count is not exactly one")
if s.index('box.addView(cleanButton)') > s.index('box.addView(label("PESAN UNTUK TV"'):
    raise SystemExit("Quick action was not moved to the top of TV control menu")

p.write_text(s,encoding="utf-8")
print("PASS: BERSIHKAN moved to top of TV control popup as a larger dedicated row; it clears manual sleep/lock, sends WAKE then SETUP10; other controls and billing code untouched.")

# Build trigger: quick-access UI patch is included as the final source transformation.
