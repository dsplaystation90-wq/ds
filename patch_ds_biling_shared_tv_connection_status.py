#!/usr/bin/env python3
"""Keep every HP dashboard/monitor label for the same TV in sync with one probe."""
from pathlib import Path
import sys

root = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("project/DS_GAME_RENTAL_SYSTEM_V1")
p = root / "remote/src/main/java/id/dsgame/remote/MainActivity.kt"
s = p.read_text(encoding="utf-8")

anchor = "    private val tvProbeFailures = java.util.concurrent.ConcurrentHashMap<String, Int>()"
if "tvProbeTargets" not in s:
    if anchor not in s:
        raise SystemExit("FAIL: existing TV probe failure map not found")
    s = s.replace(anchor, anchor + """
    private val tvProbeTargets = java.util.concurrent.ConcurrentHashMap<String, java.util.concurrent.CopyOnWriteArraySet<java.lang.ref.WeakReference<TextView>>>()
    private val tvConnectionKnown = java.util.concurrent.ConcurrentHashMap<String, Boolean>()
""", 1)

start = s.find("    private fun checkTvConnection(host:String, port:String, target:TextView) {")
end = s.find("\n    private fun sendImageToTv", start)
if start < 0 or end < 0:
    raise SystemExit("FAIL: checkTvConnection boundaries not found")
new_func = '''    private fun checkTvConnection(host:String, port:String, target:TextView) {
        if (host.isBlank()) {
            target.text = "● IP BELUM DIISI"
            target.setTextColor(yellow)
            return
        }
        val key = "$host:$port"
        val targets = tvProbeTargets.computeIfAbsent(key) {
            java.util.concurrent.CopyOnWriteArraySet<java.lang.ref.WeakReference<TextView>>()
        }
        if (targets.none { it.get() === target }) {
            targets.add(java.lang.ref.WeakReference(target))
        }
        val known = tvConnectionKnown[key]
        if (known != null) {
            target.text = if (known) "● TERHUBUNG" else "● TIDAK TERHUBUNG"
            target.setTextColor(if (known) green else red)
        }
        // Dashboard and Monitor TV can both request the same TV. Register both labels,
        // but only run one network probe and broadcast its result to every live label.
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
            val online: Boolean? = if (connected) {
                tvProbeFailures.remove(key)
                tvConnectionKnown[key] = true
                true
            } else {
                val failures = (tvProbeFailures[key] ?: 0) + 1
                tvProbeFailures[key] = failures
                // Keep a previously healthy TV online through one transient missed probe.
                if (failures >= 2) {
                    tvConnectionKnown[key] = false
                    false
                } else {
                    tvConnectionKnown[key]
                }
            }
            if (online != null) {
                runOnUiThread {
                    if (isFinishing || isDestroyed) return@runOnUiThread
                    val stale = mutableListOf<java.lang.ref.WeakReference<TextView>>()
                    targets.forEach { ref ->
                        val view = ref.get()
                        if (view == null || !view.isAttachedToWindow) {
                            stale.add(ref)
                        } else {
                            view.text = if (online) "● TERHUBUNG" else "● TIDAK TERHUBUNG"
                            view.setTextColor(if (online) green else red)
                        }
                    }
                    stale.forEach { targets.remove(it) }
                }
            }
        }
    }
'''
s = s[:start] + new_func + s[end:]
if s.count("private val tvProbeTargets") != 1:
    raise SystemExit("FAIL: TV target registry duplicated")
if "targets.forEach" not in new_func or "tvConnectionKnown[key]" not in new_func:
    raise SystemExit("FAIL: broadcast/cache logic missing")
p.write_text(s, encoding="utf-8")
print("PASS: one probe per TV; dashboard and monitor labels share cached state; two-failure offline debounce retained.")
