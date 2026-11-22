#!/bin/bash
# Creates the FRESH win64 prefix and installs Wine Mono + DXVK into it.
# Paths below (wine build dirnames, the mono .msi, dxvk dir) are examples from a working setup —
# adjust them to the runners you actually have under wine/.
set -e
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
AAG="${GC_PREFIX_BASE:-$HOME/.local/share/anime-game-launcher}"
PREFIX="$AAG/game_prefix"
SPRITZ="$ROOT/wine/spritz-wine-tkg-staging-wow64-11.19-2"
DWPROTON="$ROOT/wine/dwproton-wow64-11.0-11"

export WINEPREFIX="$PREFIX"
export WINEARCH=win64
export WINEDEBUG=-all
PATH_NEW="$SPRITZ/bin:$PATH"

# 0. make sure no stale wineserver from a previous life is holding registry state
wineserver -k 2>/dev/null || true
pkill -9 wineserver 2>/dev/null || true
sleep 2

# 1. fresh prefix
if [ ! -f "$PREFIX/system.reg" ]; then
    rm -rf "$PREFIX"
    mkdir -p "$AAG"
    echo "[prefix] creating fresh win64 prefix at $PREFIX"
    env PATH="$PATH_NEW" "$SPRITZ/bin/wine" wineboot -u 2>&1 | tail -1
    sleep 3
fi
echo "[prefix] exists: $(grep -m1 '#arch' "$PREFIX/system.reg" 2>/dev/null || echo 'arch?')"

# 2. Wine Mono (prevents the installer modal that blocks game startup)
if ! env PATH="$PATH_NEW" "$SPRITZ/bin/wine" uninstaller --list 2>/dev/null | grep -qi mono; then
    echo "[prefix] installing Wine Mono"
    env PATH="$PATH_NEW" "$SPRITZ/bin/wine" msiexec /i "$ROOT/Downloads/wine-mono-11.3.0-x86.msi" /qn /norestart 2>&1 | tail -1
    sleep 2
fi

# 3. DXVK into the prefix (manual: copy DLLs + native overrides)
if ! grep -q '"dxgi"="native"' "$PREFIX/user.reg" 2>/dev/null; then
    echo "[prefix] installing DXVK (manual)"
    cp -f "$ROOT/wine/dxvk-2.7.1/x64/"*.dll "$PREFIX/drive_c/windows/system32/"
    cp -f "$ROOT/wine/dxvk-2.7.1/x32/"*.dll "$PREFIX/drive_c/windows/syswow64/"
    for dll in d3d9 d3d10core d3d11 dxgi; do
        env PATH="$PATH_NEW" "$SPRITZ/bin/wine" reg add \
            "HKCU\\Software\\Wine\\DllOverrides" /v "$dll" /d native /f >/dev/null 2>&1
    done
    grep -q '"dxgi"="native"' "$PREFIX/user.reg" && echo "[prefix] DXVK overrides set"
fi

echo "[prefix] DONE — mono+dxvk installed, prefix ready at $PREFIX"
