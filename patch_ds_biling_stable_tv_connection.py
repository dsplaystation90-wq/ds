#!/usr/bin/env python3
from pathlib import Path
import sys

root = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("project/DS_GAME_RENTAL_SYSTEM_V1")
remote = root / "remote/src/main/java/id/dsgame/remote/MainActivity.kt"
tv = root / "tvserver/src/main/java/id/dsgame/tvserver/TvServerService.kt"
r = remote.read_text(encoding="utf-8")
t = tv.read_text(encoding="utf-8")

# HP: prevent overlapping probes for the same TV and tolerate one missed probe.
anchor = '    private val prefs by lazy { getSharedPreferences("dsgame_local", MODE_PRIVATE) }'
if "tvProbeInFlight" not in r:
    if anchor not in r: raise SystemExit("HP prefs anchor missing")
    r = r.replace(anchor, anchor + '''
    private val tvProbeInFlight = java.util.concurrent.ConcurrentHashMap.newKeySet<String>()
    private val tvProbeFailures = java.util.concurrent.ConcurrentHashMap<String, Int>()
''', 1)

start = r.find("    private fun checkTvConnection(host:String, port:String, target:TextView) {")
end = r.find("\n    private fun sendImageToTv", start)
if start < 0 or end < 0: raise SystemExit("checkTvConnection function boundaries missing")
new_func = '''    private fun checkTvConnection(host:String, port:String, target:TextView) {
        if (host.isBlank()) {
            target.text = "● IP BELUM DIISI"
            target.setTextColor(yellow)
            return
        }
        val key = "$host:$port"
        if (!tvProbeInFlight.add(key)) return
        thread(name = "DSBiling-Probe-$key") {
            var connected = false
            var connection: HttpURLConnection? = null
            try {
                connection = (URL("http://$host:$port/").openConnection() as HttpURLConnection).apply {
                    requestMethod = "GET"
                    connectTimeout = 3500
                    readTimeout = 3500
                    useCaches = false
                    setRequestProperty("Connection", "close")
                }
                val code = connection.responseCode
                val body = (if (code in 200..299) connection.inputStream else connection.errorStream)
                    ?.bufferedReader()?.use { it.readText() }?.trim().orEmpty()
                connected = code == 200 && body == "OK"
            } catch (_: Exception) {
                connected = false
            } finally {
                try { connection?.disconnect() } catch (_: Exception) {}
                tvProbeInFlight.remove(key)
            }
            runOnUiThread {
                if (isFinishing || isDestroyed || !target.isAttachedToWindow) return@runOnUiThread
                if (connected) {
                    tvProbeFailures.remove(key)
                    target.text = "● TERHUBUNG"
                    target.setTextColor(green)
                } else {
                    val failures = (tvProbeFailures[key] ?: 0) + 1
                    tvProbeFailures[key] = failures
                    // A single slow response must not flip a healthy TV to offline.
                    if (failures >= 2) {
                        target.text = "● TIDAK TERHUBUNG"
                        target.setTextColor(red)
                    }
                }
            }
        }
    }
'''
r = r[:start] + new_func + r[end:]

# TV: do not serialize every HTTP request behind one slow/stalled client.
old = "    private val executor = Executors.newSingleThreadExecutor()"
new = "    private val executor = Executors.newFixedThreadPool(8)"
if old in t:
    t = t.replace(old, new, 1)
elif new not in t:
    raise SystemExit("TV single-thread executor anchor missing")

# Bound idle keep-alive / slow client stalls, without starving the whole server.
t = t.replace("socket.soTimeout = 3000", "socket.soTimeout = 5000", 1)

remote.write_text(r, encoding="utf-8")
tv.write_text(t, encoding="utf-8")
print("OK: HP probe overlap guard + two-failure offline debounce; TV HTTP server now handles up to 8 requests concurrently.")
