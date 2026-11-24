# ProLinux Toolkit

The **Linux/Wine toolkit** for a self-hosted Genshin Impact **7.0.0 (global PC client)** private server,
consumed by [GI-PS-Launcher](https://git.wyrd.games/oroborius/GI-PS-Launcher). This repo provides the client
patches, launch/host scripts and the security-file stand-in; the server itself lives in a separate fork. In full:

- **the server** it runs = our fork [oroborius/LunaGC-Renewed](https://git.wyrd.games/oroborius/LunaGC-Renewed)
  (a fork of upstream [LunaGC-Renewed](https://github.com/Merprose2/LunaGC-Renewed) `136c3f1`, with our 7.0
  fixes as ordinary commits) + [LunaGCR-Resources](https://github.com/Merprose2/LunaGCR-Resources) pinned to `a64cf90`;
- **the paired client patches** for that server, one per platform, shipped in [`patch/`](patch/)
  and pinned by sha256:
  - Windows: `patch/windows/Astrolabe.dll` (xeondev's encryption patch) —
    sha256 `e34d634385642a1d1a66fd24d46e16a151937214bb422c99cd27e18792d604e7`
  - Linux/Wine: `patch/linux/Astrolabe.wine.dll` (the same DLL with the one-instruction Wine fix) —
    sha256 `105a72412fc9aa6c95ec60e86290a229e35323663d4b56eb4f7b3803e3f23449`
- **[`patcher.cfg`](patcher.cfg) for client 7.0.0**, which ties server and client patches together
  and is what GI-PS-Launcher reads, plus the Linux/Wine tooling (`Game.sh`, `Server.sh`, `bin/`).

It ships no game files and no HoYo payloads. The only binaries are the two client patch DLLs; the
server itself is built from the pinned upstream commit + our patch at install time.

`patch/linux/Astrolabe.wine.dll` was made from `patch/windows/Astrolabe.dll` with
[`bin/make-wine-patch.py`](bin/make-wine-patch.py) (see fix #2 below); to reproduce it:

```bash
python3 bin/make-wine-patch.py patch/windows/Astrolabe.dll /tmp/Astrolabe.wine.dll
sha256sum /tmp/Astrolabe.wine.dll   # 105a7241…3449
```

## Install: use GI-PS-Launcher

Downloading the client, patching it and running everything is done by
**[GI-PS-Launcher](https://git.wyrd.games/oroborius/GI-PS-Launcher)** (Windows `.exe` / Linux
AppImage on its [Releases](https://git.wyrd.games/oroborius/GI-PS-Launcher/releases) page). It reads
this repo's `patcher.cfg`, installs the client patch for your platform (Linux: also the Wine runner
and prefix), and can build and host the server described here.

First time:

1. **Game library** tab: download `7.0.0` (official, or *Add mirror URL…* for a mirror), or
   *Add existing…* if you already have the game.
2. **Patches** tab: paste `https://git.wyrd.games/oroborius/ProLinux-Toolkit` into
   *Git repo URL* and click **Validate + add**. Select it, pick your game version, click **Install patch** and confirm.
3. Only if you want to host the server yourself: click **Build local server** (Patches tab) and
   wait for *ready*.
4. **Play** tab: pick the version, this patch and the server address (`127.0.0.1:8088` for your
   own server, or your friend's address), then **Launch**.

The HoYo security payload is never shipped: on Linux the cfg runs `bin/fetch-security-file.sh`,
which fetches it from live dispatch.

## Updating to the newest fixes

When this repo gets new commits:

1. Close the game.
2. **Local server** tab → select the server → **Stop** (only if you host one; it saves first).
3. **Patches** tab → select this patch source → pick your game version → **Update** → confirm.
4. **Patches** tab → **Build local server** → wait for *ready* (only if you host one).
5. **Local server** tab → **Start** → wait for `Done!` in the log → play.

Your save (the server's database) and its `config.json` are kept. If you only play on someone
else's server, steps 1 and 3 are all you need. More detail:
[GI-PS-Launcher → Updating, step by step](https://git.wyrd.games/oroborius/GI-PS-Launcher#updating-step-by-step).

### What `patcher.cfg` does

| Section | What the launcher does with it |
|---|---|
| `[server]` | fetches our fork [oroborius/LunaGC-Renewed](https://git.wyrd.games/oroborius/LunaGC-Renewed) and the resources @ `a64cf90` into `<install>/server`, then runs `build` there: `bin/remove-openstates.py … 6101` (Miliastra fix), `bin/fix-resources.py`, `./gradlew jar` → `LunaGC-7.0.jar`. `config_set` (region `os_usa`, questing on, no encryption) is applied to `config.json` by `run-server`. |
| `[patch:windows]` | `repo:patch/windows/Astrolabe.dll` → `GenshinImpact_Data/Plugins/Astrolabe.dll`, sha256-pinned |
| `[patch:linux]` | `repo:patch/linux/Astrolabe.wine.dll` → `GenshinImpact_Data/Plugins/Astrolabe.dll`, sha256-pinned, plus the tools (`Game.sh`, `bin/secsrv.py`, `bin/hostredirect.c`, …) |
| `[linux]` | dwproton runner, Wine Mono, DXVK (sha256-pinned) and the security-file fetch step |

### Server fork ([oroborius/LunaGC-Renewed](https://git.wyrd.games/oroborius/LunaGC-Renewed))

A fork of upstream `136c3f1` carrying our 7.0 server fixes as ordinary, readable commits (no patch blob). Highlights:
- `/banner` command, banner frames and timed banner rotation/pinning (`BannerCommand`, `BannerFrames`,
  `BannerRotationState`, `GachaSystem`, `GachaBanner`, en-US strings, a unit test);
- every `GadgetInteractReq` gets a reply (item/orb pickups, gather points, gatherable animals, missing
  entities), so the client's interact lock no longer stalls;
- 7.0 opcode rebinds for `GetShopBatchReq` and `GetBeyondPlayerSocialInfoReq` (were placeholder ids);
- `build.gradle`: `-PjarFilename` produced a bad file name (`archiveExtension.get()`).

Resource fix: `bin/remove-openstates.py <OpenStateConfigData.json> <ids…>` removes open states by id
(idempotent); the cfg uses it to drop open state `6101`.

To build by hand: clone the fork, drop the resources into `resources/`, and `./gradlew jar` (see `patcher.cfg [server]`).

The manual setup below (`Server.sh` / `Game.sh`) still works on its own.

See **[FIXES.md](FIXES.md)** for the full write-up of the Wine/server fixes (server stdin, security-file
stand-in, Astrolabe DLL NOP, region `os_usa`, `questing.enabled`) plus controller notes.
Tested on Arch Linux (Wayland/Hyprland), AMD GPU (RADV), dwproton Wine.

## What was broken, and the fixes

The three that block the client outright:

### 1. The anticheat wall — empty 7.0.0 security file (client start)
Genshin 7.x fetches `https://dispatchosglobal.yuanshen.com/query_security_file?file_key=OSRELWin<ver>`
at startup. The payload decides whether the kernel anticheat runs **relaxed** (tolerating Wine's
inability to load the `HoYoKProtect.sys` driver) or **strict** (hard-exit). As of late 2026 HoYo
returns an **empty body** for `OSRELWin7.0.0`, so a 7.0.0 client gets no relaxed settings → strict →
`initDriver Failed: Error [4,643,0]` / `ZwLoadDriver c0000355` and no window ever appears.

**Fix:** a local TLS stand-in (`bin/secsrv.py`, `127.0.0.1:443`) serves the still-available **7.1.0**
security payload (which the 7.0.0 client accepts and which relaxes the anticheat) and proxies
everything else to the LunaGC dispatch server on `127.0.0.1:8088`. `Game.sh` points only the game at
it with an **LD_PRELOAD shim**, `bin/hostredirect.c`, which overrides `getaddrinfo`/`gethostbyname`
so `dispatchosglobal.yuanshen.com` resolves to `127.0.0.1` (Game.sh compiles it to
`bin/hostredirect.so` with `gcc` on first run). No system files are modified.
`GC_SANDBOX=bwrap ./Game.sh` keeps the older approach (a `bwrap` sandbox with a private `/etc/hosts`)
as a fallback; it is not the default because bwrap drops the process's `input` group.
The launch chain root must be `steam.exe` (a dawn-winery runner stub) and `mhypbase.dll` must stay
in place.

Run `bin/fetch-security-file.sh` once to generate the self-signed cert and download the 7.1.0 payload
from live dispatch into `secfile/`. (It is HoYo's file — fetch it yourself; it isn't redistributed here.)

### 2. The patch DLL deadlocked the game — one instruction (client init)
xeondev's encryption patch (shipped as `Astrolabe.dll`) inline-hooks `ntdll!NtProtectVirtualMemory`,
overwriting its prologue with a **direct-syscall stub** (an anti-detection technique). Wine does not
execute a raw `syscall` instruction as a real NT system call, so the rebuilt function is dead: the
very next `VirtualProtect` — which internally calls `NtProtectVirtualMemory` — fails, the patch's Rust
`unwrap()` panics **while holding the loader lock**, and the game deadlocks forever at `GCGMAH active`.
This is why the patch works on Windows but hangs under every Wine build.

**Fix:** `bin/make-wine-patch.py` NOPs the single instruction that writes the stub
(`mov [r14], rdx` → `49 89 16`, at image offset `0x4708`). `NtProtectVirtualMemory` then stays intact,
the restore `VirtualProtect` succeeds, the patch finishes initializing, and its dispatch-redirect +
RSA key-swap work normally. The anti-detection stub is unnecessary here anyway — the anticheat is
already relaxed by fix #1.

```
python3 bin/make-wine-patch.py /path/to/stock/Astrolabe.dll Astrolabe.wine.dll
```

The patcher verifies it's operating on the known build (PE64, ImageBase `0x180000000`, the expected
bytes at `0x4708`) and refuses otherwise.

### 3. NullPointerException entering the world — `os_usa` (server)
After login, clicking **Begin** froze the client and the server threw a `NullPointerException` in
`RegionHandler.getCurrentRegion()` handling `PlayerLoginReq`. That method hardcodes
`regions.get("os_usa")`, but the stock config names the region `LunaGC`, so the lookup returns null and
the login response is never sent.

**Fix:** in `server/config.json`, set the dispatch region name to `os_usa`:
`server.dispatch.regions[].Name = "os_usa"`, then restart the server. No rebuild needed.

## Controller lag

Genshin reads gamepads through Windows Raw Input. Under Wine it drains only ~500 reports/s, so a pad
reporting at 1000 Hz (typical USB / 2.4 GHz dongle) backs up by seconds whenever a stick moves, while
buttons stay instant.

- **What worked:** connect the pad over **Bluetooth** (lower report rate).
- **Optional:** `bin/padproxy.py` (python-evdev + `/dev/uinput`, no root) grabs the pad and re-emits a
  virtual Xbox 360 pad with analog reports capped. Off by default; enable with
  `GC_PAD_RATE=125 ./Game.sh`, optionally `GC_PAD_MATCH=vvvv:pppp` to pick one pad. Rumble is not
  forwarded.

## Layout expected on disk

```
<root>/
  Server.sh  Game.sh  Launcher.sh
  bin/        secsrv.py  hostredirect.c  make-wine-patch.py  padproxy.py
              mongodb.sh  prefix-setup.sh  fetch-security-file.sh
  secfile/    nsswitch.conf  hosts  cert.pem key.pem OSRELWin7.1.0.bin   (last 3 you generate/fetch)
  server/     <- our LunaGC-Renewed fork, built (LunaGC-7.0.jar, config.json, resources/,
              patch/Astrolabe.dll = this repo's patch/windows/Astrolabe.dll; Game.sh makes the .wine.dll from it)
  game/       <- your 7.0.0 client (GenshinImpact.exe, GenshinImpact_Data/, mhypbase.dll, ...)
  wine/       <- a dawn-winery runner, e.g. dwproton-11.0-17-x86_64/
```

## Usage

```bash
bin/fetch-security-file.sh   # once: self-signed cert + the 7.1.0 security payload
./Server.sh start            # MongoDB (27018) + LunaGC (dispatch 8088, game UDP 22101)
./Game.sh                    # patched launch -> connects to LunaGC
./Game.sh --vanilla          # original Astrolabe.dll (diagnostics)
```

Make sure `server/config.json` has the region named `os_usa` (fix #3), then create an account in the
LunaGC console, log in, and you're in.

### Config / environment
- `server/config.json`: `useEncryption=false`, `useInRouting=false`, region `Name="os_usa"`, `questing.enabled=true`.
- `GC_PREFIX` — Wine prefix (default `$HOME/.local/share/anime-game-launcher/game_prefix`)
- `GC_WINE_DIR` — runner dir (default `wine/dwproton-11.0-17-x86_64/files`)
- `GC_SANDBOX=bwrap` — use the bwrap `/etc/hosts` overlay instead of the LD_PRELOAD shim
- `GC_PAD_RATE` — analog rate cap for `bin/padproxy.py` (default `0` = off); `GC_PAD_MATCH=vvvv:pppp` picks the pad

## Requirements
- Java 25 (LunaGC), MongoDB, Node 20+ (handbook), `python3`, `gcc`, `curl`, `openssl`, a dawn-winery Wine build
- Optional: `bwrap` (only for `GC_SANDBOX=bwrap`), `python-evdev` (only for `GC_PAD_RATE`)
- Wayland or X11 with an X server reachable at `DISPLAY` (XWayland is fine)

## Notes
- `Server.sh` runs MongoDB on **27018** (not the default 27017) so it won't clash with a system mongod.
- It also keeps the LunaGC console's stdin open, so the server no longer spam-logs `EOF detected`.
- This is for personal, self-hosted, single-player use with your own server. Respect the games you play.

## Credits
- [LunaGC-Renewed](https://github.com/Merprose2/LunaGC-Renewed) — the server
- [GI-PS-Launcher](https://git.wyrd.games/oroborius/GI-PS-Launcher) — the launcher that consumes this repo
- The `Astrolabe.dll` encryption patch — by xeondev
