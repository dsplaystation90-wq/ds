#!/usr/bin/env python3
from pathlib import Path
import sys

root = Path(sys.argv[1])
p = root / "remote/src/main/java/id/dsgame/remote/MainActivity.kt"
s = p.read_text(encoding="utf-8")

old_tabs = 'val tabs=if(role=="Owner") listOf("Beranda","Laporan PS","F&B","Pengaturan") else listOf("Beranda","F&B","Tutup Shift")'
new_tabs = 'val tabs=if(role=="Owner") listOf("Beranda","Laporan PS","F&B","Biling TV Reguler","Pengaturan") else listOf("Beranda","F&B","Biling TV Reguler","Tutup Shift")'
if new_tabs not in s:
    if old_tabs not in s:
        raise SystemExit("Navigation tabs target not found; source unchanged")
    s = s.replace(old_tabs, new_tabs, 1)

old_route = '"Pengaturan"->settings();"Tutup Shift"->closeShift()'
new_route = '"Pengaturan"->settings();"Biling TV Reguler"->bilingTvRegulerPage();"Tutup Shift"->closeShift()'
if new_route not in s:
    if old_route not in s:
        raise SystemExit("Navigation route target not found; source unchanged")
    s = s.replace(old_route, new_route, 1)

page = r'''
    private fun bilingTvRegulerPage(){
        content.setPadding(0,0,0,0)
        val web=android.webkit.WebView(this)
        web.setBackgroundColor(android.graphics.Color.WHITE)
        web.settings.javaScriptEnabled=true
        web.settings.domStorageEnabled=true
        web.settings.loadsImagesAutomatically=true
        web.settings.useWideViewPort=true
        web.settings.loadWithOverviewMode=true
        web.webChromeClient=android.webkit.WebChromeClient()
        web.webViewClient=object:android.webkit.WebViewClient(){
            override fun onReceivedError(view:android.webkit.WebView,request:android.webkit.WebResourceRequest,error:android.webkit.WebResourceError){
                if(request.isForMainFrame){
                    view.loadDataWithBaseURL(null,"<html><body style='font-family:sans-serif;padding:24px;background:#fff;color:#222'><h3>Halaman relay tidak dapat dibuka</h3><p>Pastikan HP terhubung ke Wi-Fi yang sama dengan ESP32 dan alamat perangkat adalah 192.168.1.200.</p></body></html>","text/html","UTF-8",null)
                }
            }
        }
        content.addView(web,android.widget.LinearLayout.LayoutParams(android.widget.LinearLayout.LayoutParams.MATCH_PARENT,0,1f))
        web.loadUrl("http://192.168.1.200")
    }
'''
if "private fun bilingTvRegulerPage()" not in s:
    marker = "    private fun title(t:String,sub:String){"
    if marker not in s:
        raise SystemExit("Page insertion point not found; source unchanged")
    s = s.replace(marker, page + "\n" + marker, 1)

# Let the WebView occupy the full available content area without the extra heading or margins.
old_scroll = 'root.addView(ScrollView(this).apply{addView(content)},LinearLayout.LayoutParams(-1,0,1f))'
new_scroll = 'root.addView(ScrollView(this).apply{isFillViewport=true;addView(content)},LinearLayout.LayoutParams(-1,0,1f))'
if new_scroll not in s:
    if old_scroll not in s:
        raise SystemExit("ScrollView layout target not found; source unchanged")
    s = s.replace(old_scroll, new_scroll, 1)

manifest = root / "remote/src/main/AndroidManifest.xml"
if manifest.exists():
    m = manifest.read_text(encoding="utf-8")
    if "android.permission.INTERNET" not in m:
        m = m.replace("<manifest", '<manifest\n    <uses-permission android:name="android.permission.INTERNET" />', 1)
    if 'android:usesCleartextTraffic="true"' not in m:
        m = m.replace("<application", '<application android:usesCleartextTraffic="true"', 1)
    manifest.write_text(m, encoding="utf-8")
p.write_text(s, encoding="utf-8")
print("Added Biling TV Reguler menu for Owner and Karyawan with embedded WebView to ESP32-C3")
