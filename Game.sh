#!/bin/bash
# Game.sh — Genshin 7.0.0 launcher for LunaGC on Linux/Wine.
#   ./Game.sh              patched launch (LunaGC Astrolabe.dll) against the local server
#   ./Game.sh --vanilla    original Astrolabe.dll (diagnostics; will show error 4201 at login)
#   ./Game.sh --fresh-prefix   wipe + recreate the wine prefix first
#
# How the anticheat wall is passed (see FIXES.md): an LD_PRELOAD shim (bin/hostredirect.so, built
# from bin/hostredirect.c on first run) resolves dispatchosglobal.yuanshen.com to the local stand-in
# (bin/secsrv.py, 127.0.0.1:443), which serves the 7.1.0 security payload HoYo no longer provides for
# 7.0.0. No system files change. GC_SANDBOX=bwrap uses the older bwrap /etc/hosts overlay instead.
# mhypbase.dll must stay in place; the launch chain root must be steam.exe.
ROOT="$(cd "$(dirname "$0")" && pwd)"
GAME="$ROOT/game"; PLUG="$GAME/GenshinImpact_Data/Plugins"
PREFIX="${GC_PREFIX:-$HOME/.local/share/anime-game-launcher/game_prefix}"
WD="${GC_WINE_DIR:-$ROOT/wine/dwproton-11.0-17-x86_64/files}"
LOG="$ROOT/logs/game.log"; MODE=patched
while [ $# -gt 0 ]; do
    case "$1" in
        --vanilla) MODE=vanilla ;;
        --fresh-prefix) "$ROOT/bin/prefix-setup.sh" ;;
        *) echo "unknown option: $1"; exit 2 ;;
    esac; shift
done
[ -x "$WD/bin/wine" ] || { echo "[!] wine not found: $WD/bin/wine"; exit 1; }
[ -f "$GAME/GenshinImpact.exe" ] || { echo "[!] game missing: $GAME/GenshinImpact.exe"; exit 1; }
export WINEPREFIX="$PREFIX" WINEARCH=win64 WINEDEBUG="${WINEDEBUG:-fixme-all}" \
       WINE_ENABLE_TIMEOUT_FIX=1 WINELOADERNOEXEC=1 DISPLAY="${DISPLAY:-:0}" DXVK_STATE_CACHE_PATH="$GAME"

# ---- prefix hygiene: remove the HoYoProtect service the previous run registered ----
"$WD/bin/wineserver" -k 2>/dev/null; sleep 2
rm -f "$PREFIX/drive_c/windows/system32/HoYoKProtect.sys" "$PREFIX/drive_c/windows/system32/drivers/HoYoKProtect.sys"
python3 -I - "$PREFIX/system.reg" <<'PYEOF'
import sys
p = sys.argv[1]; out = []; skip = False
for ln in open(p, encoding="utf-8", errors="replace").read().splitlines(keepends=True):
    if ln.startswith("["): skip = "HoYoProtect" in ln
    if not skip: out.append(ln)
open(p, "w", encoding="utf-8").writelines(out)
PYEOF

# ---- Astrolabe patch state (original kept as Astrolabe.dll.orig) ----
[ -f "$GAME/mhypbase.dll" ] || { [ -f "$GAME/mhypbase.dll.bak" ] && mv "$GAME/mhypbase.dll.bak" "$GAME/mhypbase.dll"; }
if [ "$MODE" = patched ]; then
    [ -f "$PLUG/Astrolabe.dll.orig" ] || cp -p "$PLUG/Astrolabe.dll" "$PLUG/Astrolabe.dll.orig"
    # Wine-compatible build of xeondev's patch: the stock DLL overwrites
    # ntdll!NtProtectVirtualMemory with a direct-syscall stub that is dead under Wine
    # (deadlocks the game). bin/make-wine-patch.py NOPs that one write. Regenerate if missing.
    [ -f "$ROOT/server/patch/Astrolabe.wine.dll" ] || \
        python3 -I "$ROOT/bin/make-wine-patch.py" "$ROOT/server/patch/Astrolabe.dll" "$ROOT/server/patch/Astrolabe.wine.dll"
    cp -f "$ROOT/server/patch/Astrolabe.wine.dll" "$PLUG/Astrolabe.dll"
    echo "[patch] Wine-compatible LunaGC Astrolabe.dll in place"
else
    [ -f "$PLUG/Astrolabe.dll.orig" ] && cp -pf "$PLUG/Astrolabe.dll.orig" "$PLUG/Astrolabe.dll"
    echo "[vanilla] original Astrolabe.dll in place"
fi

# ---- services ----
ss -tln | grep -q ':8088 ' || "$ROOT/Server.sh" start || exit 1
if ! ss -tln | grep -q '127.0.0.1:443 '; then
    nohup python3 -I "$ROOT/bin/secsrv.py" >> "$ROOT/logs/secsrv.out" 2>&1 &
    sleep 1
    ss -tln | grep -q '127.0.0.1:443 ' || { echo "[!] security-file stand-in failed to bind 127.0.0.1:443 — see logs/secsrv.out"; exit 1; }
fi

# ---- launch ----
# Dispatch redirect: by default via an LD_PRELOAD getaddrinfo/gethostbyname shim, no sandbox, so the
# game runs with the user's normal groups (bwrap dropped the "input" group). Set GC_SANDBOX=bwrap to
# use the old /etc/hosts overlay. (Controller lag is a separate Raw Input issue, see below.)
cd "$GAME" || exit 1; rm -f driverError.log
EXE="$(echo "Z:$GAME/GenshinImpact.exe" | tr / '\\')"
# Controller: Genshin reads pads via Raw Input and drains only ~500 reports/s under Wine, so a
# 1000 Hz pad lags by seconds whenever a stick moves. bin/padproxy.py grabs the real pad and
# re-emits it as a virtual pad with analog reports capped at GC_PAD_RATE Hz (buttons instant).
# OFF by default (a Bluetooth pad reports slowly enough not to need it); enable for a 1000 Hz
# USB/dongle pad with GC_PAD_RATE=125. GC_PAD_MATCH=vvvv:pppp pins it to one pad and hides the original.
GC_PAD_RATE="${GC_PAD_RATE:-0}"; PADPROXY=""
if [ "$GC_PAD_RATE" != 0 ] && python3 -I -c 'import evdev' 2>/dev/null; then
    python3 -I "$ROOT/bin/padproxy.py" --wait --rate "$GC_PAD_RATE" ${GC_PAD_MATCH:+--match "$GC_PAD_MATCH"} \
        >> "$ROOT/logs/padproxy.log" 2>&1 &
    PADPROXY=$!
    trap '[ -n "$PADPROXY" ] && kill "$PADPROXY" 2>/dev/null' EXIT
    [ -n "$GC_PAD_MATCH" ] && export SDL_GAMECONTROLLER_IGNORE_DEVICES="0x${GC_PAD_MATCH%:*}/0x${GC_PAD_MATCH#*:}"
    echo "[pad] analog rate limiter on (${GC_PAD_RATE} Hz) — log: logs/padproxy.log"
elif [ "$GC_PAD_RATE" != 0 ]; then
    echo "[pad] python-evdev not installed — controller sticks will lag (pacman -S python-evdev)"
fi
echo "[launch] mode: $MODE   log: logs/game.log   force-kill: WINEPREFIX=$PREFIX $WD/bin/wineserver -k"
if [ "${GC_SANDBOX:-preload}" = bwrap ]; then
    bwrap --dev-bind / / --ro-bind "$ROOT/secfile/hosts" /etc/hosts --ro-bind "$ROOT/secfile/nsswitch.conf" /etc/nsswitch.conf \
        "$WD/bin/wine" 'c:\windows\system32\steam.exe' "$EXE" > "$LOG" 2>&1
else
    [ -f "$ROOT/bin/hostredirect.so" ] || gcc -shared -fPIC -O2 -o "$ROOT/bin/hostredirect.so" "$ROOT/bin/hostredirect.c" -ldl
    LD_PRELOAD="$ROOT/bin/hostredirect.so${LD_PRELOAD:+:$LD_PRELOAD}" \
        "$WD/bin/wine" 'c:\windows\system32\steam.exe' "$EXE" > "$LOG" 2>&1
fi
RC=$?
echo "[launch] game exited (code $RC)"
[ -f driverError.log ] && { echo "[!] anticheat driver error:"; tail -1 driverError.log; }
