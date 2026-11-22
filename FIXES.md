# Genshin 7.0.0 + LunaGC-Renewed on Linux/Wine — the fixes

A complete record of every change needed to get the **Genshin Impact 7.0.0 global client** to run
under **Wine** against a self-hosted **LunaGC-Renewed** (branch `7.0`) server on Linux, from "no window
ever appears" to "logged into the world with quests." Five fixes across the server, the client patch,
and the game's launch environment — presented in the order of the failure each one clears.

Environment it was verified on: Arch Linux (Wayland/Hyprland), AMD GPU (RADV/Vulkan via DXVK), a
dawn-winery dwproton Wine build, Java 25, MongoDB, Python 3.

---

## 1. Server log blowup — `Server.sh`

**Symptom:** `logs/server.log` ballooned to ~8 GB within minutes.

**Cause:** LunaGC's console reads from stdin. Launched under `nohup`, stdin is immediately at EOF, so
the console's read loop spins and logs `EOF detected` endlessly.

**Fix:** feed the server a stdin that never closes:

```bash
tail -f /dev/null | nohup java -jar LunaGC-7.0.jar >> "$LOG" 2>&1 &
```

Not strictly required to *play*, but without it the disk fills and the machine chokes.

---

## 2. Anticheat wall / no window — local security-file stand-in

**Symptom:** the client exits ~5 s after launch, no window; `game/driverError.log` says
`initDriver Failed: Error [4,643,0]`, Wine log shows `ZwLoadDriver … c0000355`.

**Cause:** Genshin 7.x fetches a "security file" from dispatch at startup:
`https://dispatchosglobal.yuanshen.com/query_security_file?file_key=OSRELWin<version>`.
That payload tells the kernel anticheat whether to run **relaxed** (tolerating Wine's inability to load
the `HoYoKProtect.sys` driver) or **strict** (hard-exit). As of late 2026, HoYo returns an **empty
body** for `OSRELWin7.0.0`. No payload → strict mode → the expected-and-normally-tolerated driver-load
failure becomes fatal.

**Fix:** serve the still-available **7.1.0** security payload locally, and point only the game at it:

- `bin/secsrv.py` — a tiny TLS server on `127.0.0.1:443`. For `query_security_file` it returns the
  7.1.0 payload; everything else it proxies to the LunaGC dispatch server on `127.0.0.1:8088`.
- `Game.sh` points only the game at it with an **LD_PRELOAD shim**, `bin/hostredirect.c`, which
  overrides `getaddrinfo`/`gethostbyname` so `dispatchosglobal.yuanshen.com` resolves to `127.0.0.1`
  (every other hostname is untouched). `Game.sh` compiles it to `bin/hostredirect.so` with `gcc` if the
  `.so` is missing. No system files are modified.
- Fallback: `GC_SANDBOX=bwrap ./Game.sh` uses the original approach, running the client in `bwrap`
  with a private `/etc/hosts` + `nsswitch.conf` overlay. It is no longer the default because bwrap
  drops the process's `input` group.
- The 7.1.0 payload is HoYo's file — fetch it yourself (`bin/fetch-security-file.sh`), it is not
  redistributed.

Also required for the anticheat to stay relaxed: launch through the `steam.exe` chain (a dawn-winery
runner stub) and leave `mhypbase.dll` in place (do **not** delete it).

---

## 3. The patch DLL deadlocks the game — one instruction (the core fix)

**Symptom:** with the private-server patch (`Astrolabe.dll`) in `GenshinImpact_Data/Plugins/`, the game
reaches `GCGMAH active` in its Unity log and then hangs forever — no crash, no window. Works fine on
Windows; hangs under every Wine build and every runner.

**Cause:** xeondev's encryption patch inline-hooks `ntdll!NtProtectVirtualMemory`, overwriting its
first bytes with a **direct-syscall stub** (reading the syscall number from `NtPulseEvent`) — an
anti-detection technique. Wine does **not** execute a raw `syscall` instruction as a real NT system
call, so the rebuilt function is dead. The patch's very next `VirtualProtect` call — which internally
routes through the now-clobbered `NtProtectVirtualMemory` — fails, the patch's Rust `.unwrap()`
**panics while the thread holds the loader lock**, and the main thread then deadlocks waiting on that
lock. That's the permanent hang.

Diagnosed by relay-tracing the DLL's Win32 calls:

```
GetProcAddress(ntdll,"NtProtectVirtualMemory")  -> 0x…f3f420
VirtualProtect(0x…f3f420, 1, RWX)               -> 1    (OK: makes it writable)
   mov [NtProtectVirtualMemory], <stub bytes>          (clobber)
VirtualProtect(0x…f3f420, 1, EXEC_READ)         -> 0    (FAILS) -> unwrap() -> panic -> deadlock
```

**Fix:** NOP the single instruction that writes the stub, so `NtProtectVirtualMemory` is never
clobbered — then the restore `VirtualProtect` runs on the intact function, succeeds, init completes,
and the patch's real jobs (redirect dispatch to localhost, swap the RSA key) work normally. The
anti-detection stub isn't needed here anyway, because fix #2 already relaxed the anticheat.

- Instruction: `mov QWORD PTR [r14], rdx` = bytes `49 89 16`, at image offset **`0x4708`**
  (VA `0x180004708`; the DLL's ImageBase is `0x180000000`).
- Patched to: `90 90 90` (three `nop`s).
- `bin/make-wine-patch.py` does exactly this, with sanity checks (PE64, correct ImageBase, expected
  bytes at the offset) so it refuses to touch a different build. It writes `Astrolabe.wine.dll`, which
  `Game.sh` deploys into `GenshinImpact_Data/Plugins/Astrolabe.dll` (keeping the original as
  `Astrolabe.dll.orig`).
  The result is also shipped in this repo as `patch/linux/Astrolabe.wine.dll` (made from
  `patch/windows/Astrolabe.dll`; both sha256-pinned in `patcher.cfg`).

This is the one change that actually makes the Windows patch run under Wine.

---

## 4. NullPointerException entering the world — `os_usa` (server config)

**Symptom:** login and character selection work (you get a UID), but clicking **Begin** freezes the
client; shortly after, the client POSTs to `/crash/dataUpload`. The server console shows:

```
ERROR: Error while handling packet opcode 26573 (PlayerLoginReq)
java.lang.NullPointerException: Cannot invoke "RegionHandler$RegionData.getRegionQuery()"
    because the return value of "…getRegion…" is null
        at RegionHandler.getCurrentRegion(RegionHandler.java:371)
        at PacketPlayerLoginRsp.<init>(PacketPlayerLoginRsp.java:50)
        at HandlerPlayerLoginReq.handle(HandlerPlayerLoginReq.java:34)
```

**Cause:** `RegionHandler.getCurrentRegion()` hardcodes `regions.get("os_usa")`. The regions map is
keyed by the region **Name** from `config.json`. The stock config named the region `LunaGC`, so
`regions.get("os_usa")` is `null` → NPE → the login response is never sent → the client hangs.

**Fix:** in `server/config.json`, set the dispatch region name to `os_usa` (the real Genshin America
region name the code expects), then restart the server. No rebuild:

```json
"server": { "dispatch": { "regions": [ { "Name": "os_usa", "Title": "LunaGC",
                                         "Ip": "127.0.0.1", "Port": 22101 } ] } }
```

---

## 5. Quests — `server/config.json`

Off by default. Enable:

```json
"server": { "game": { "gameOptions": { "questing": { "enabled": true } } } }
```

Restart the server. (Also left at defaults and confirmed correct: `useEncryption=false`,
`useInRouting=false`.)

---

## Controller lag (not one of the five fixes)

**Symptom:** buttons respond instantly, but moving a stick makes input back up and lag by seconds,
then catch up.

**Cause:** Genshin reads gamepads through Windows Raw Input (one `WM_INPUT` message per HID report).
Under Wine it drains only ~500 reports/s, so a pad that reports at **1000 Hz** (typical for USB and
2.4 GHz dongles) floods the queue whenever an analog axis changes. (Measured: the bwrap sandbox was not
the cause.)

**Fix that worked:** connect the pad over **Bluetooth**, which reports at a lower rate.

**Optional tool:** `bin/padproxy.py` (needs `python-evdev`; uses `/dev/uinput`, no root) grabs the real
pad and re-emits a virtual Xbox 360 pad, forwarding buttons/d-pad at once and capping analog reports.
Off by default; enable with `GC_PAD_RATE=125 ./Game.sh`, and optionally pin a pad with
`GC_PAD_MATCH=vvvv:pppp` (vendor:product, hex). Rumble is not forwarded.

---

## Summary

| # | Layer | Change |
|---|-------|--------|
| 1 | Server launcher | Keep stdin open so the console stops spamming `EOF detected` |
| 2 | Launch env | Serve the 7.1.0 security payload from a local TLS stand-in; redirect the dispatch host via an LD_PRELOAD shim |
| 3 | Client patch | NOP one instruction (`49 89 16` → `90 90 90` @ `0x4708`) so the ntdll hook doesn't deadlock under Wine |
| 4 | Server config | Region `Name` must be `os_usa`, not `LunaGC` |
| 5 | Server config | `questing.enabled = true` |

Fixes #1–#3 and the tooling live in this repo; #4 and #5 are edits to your own `server/config.json`.
Controller lag (section above) is separate from the five fixes.
[GI-PS-Launcher](https://git.wyrd.games/oroborius/GI-PS-Launcher) automates all of this from this
repo's `patcher.cfg` (#4 and #5 via `config_set`), and also applies the server patch series in
`server-patches/` — see the README.
For personal, self-hosted use with your own server.
