#!/usr/bin/env python3
from pathlib import Path
import sys

root = Path(sys.argv[1])
p = root / "remote/src/main/java/id/dsgame/remote/MainActivity.kt"
s = p.read_text(encoding="utf-8")

old = '        if (!prefs.contains("names")) saveTvs(listOf("TV 01"),listOf(""),listOf("8765"),listOf("60"))'
new = """        // Seed DS GAME's nine known TVs once. Preserve any non-default TV list already entered by the owner.
        if (!prefs.getBoolean("ds_biling_tv_seed_v1", false)) {
            val existingNames = names()
            val existingIps = ips()
            val isOnlyBlankStarter = existingNames.isEmpty() ||
                (existingNames == listOf("TV 01") && existingIps.all { it.isBlank() })
            if (isOnlyBlankStarter) {
                saveTvs(
                    listOf("TV REG 1", "TV REG NO 5", "TV REG NO 6", "TV REG NO 7", "TV VVIP 1", "TV VIP 2", "TV VIP 3", "TV VIP 4", "TV VIP 5"),
                    listOf("192.168.1.184", "192.168.1.179", "192.168.1.155", "192.168.1.123", "192.168.1.183", "192.168.1.114", "192.168.1.131", "192.168.1.194", "192.168.1.138"),
                    List(9) { "8765" },
                    List(9) { "60" }
                )
            }
            prefs.edit().putBoolean("ds_biling_tv_seed_v1", true).apply()
        }"""
if "ds_biling_tv_seed_v1" in s:
    print("DS BILING TV list already seeded by this patch; no change needed.")
elif old in s:
    s = s.replace(old, new, 1)
else:
    raise SystemExit("TV initialization anchor not found; source was not changed.")

p.write_text(s, encoding="utf-8")
print("Seeded the nine DS GAME TV names and IPs on first setup; existing custom TV lists are preserved.")
