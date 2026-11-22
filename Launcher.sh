#!/bin/bash
# Launcher.sh — friendly menu wrapper for Server.sh / Game.sh.
ROOT="$(cd "$(dirname "$0")" && pwd)"
while true; do
    echo
    echo "===== Genshin 7.0.0 — LunaGC (Linux) ====="
    echo " 1) Start server"
    echo " 2) Stop server"
    echo " 3) Server status"
    echo " 4) Launch game (LunaGC)"
    echo " 5) Launch game --vanilla (diagnostics)"
    echo " 7) Quit"
    read -rp "> " pick
    case "$pick" in
        1) "$ROOT/Server.sh" start ;;
        2) "$ROOT/Server.sh" stop ;;
        3) "$ROOT/Server.sh" status ;;
        4) "$ROOT/Game.sh" ;;
        5) "$ROOT/Game.sh" --vanilla ;;
        7) exit 0 ;;
    esac
done
