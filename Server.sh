#!/bin/bash
# Server.sh — one-click LunaGC server control.
#   ./Server.sh           start MongoDB (27018) + LunaGC (HTTP 8088 / UDP 22101)
#   ./Server.sh stop      stop both
#   ./Server.sh status    show what's running
#   ./Server.sh restart   stop + start
#   ./Server.sh log       tail the live server log
ROOT="$(cd "$(dirname "$0")" && pwd)"
LOG="$ROOT/logs/server.log"

is_http()  { ss -tln 2>/dev/null | grep -q ':8088 '; }
is_game()  { ss -uln 2>/dev/null | grep -q ':22101 '; }
is_mongo() { ss -tln 2>/dev/null | grep -q ':27018 '; }

start() {
    mkdir -p "$ROOT/logs"
    "$ROOT/bin/mongodb.sh" >/dev/null 2>&1
    if is_http && is_game; then
        echo "[OK] LunaGC server is already running (HTTP 8088, game 22101)."
        return 0
    fi
    echo "[*] starting LunaGC server..."
    # stdin must never hit EOF: the console reader otherwise spams "EOF detected"
    # (this filled logs/server.log to 8 GB). Feed it from a pipe that stays open.
    (cd "$ROOT/server" && { tail -f /dev/null | nohup java -jar LunaGC-7.0.jar >> "$LOG" 2>&1 & }
     sleep 1; pgrep -f 'LunaGC-7.0.ja[r]' | head -1 > "$ROOT/server/.server.pid")
    for i in $(seq 1 60); do
        sleep 1
        if is_http && is_game; then
            echo "[OK] LunaGC is up:  dispatch http://127.0.0.1:8088   game udp 22101   mongo 27018"
            echo "[OK] log: logs/server.log"
            return 0
        fi
    done
    echo "[!] server did not open ports within 60s — check logs/server.log"
    return 1
}

# Live LunaGC JVM pids, by command line (not the pid file alone: a stale pid could be reused).
server_pids() { pgrep -f 'LunaGC-7.0.ja[r]'; }

# SB-08: stop the Java server FIRST and wait until it has exited — its shutdown hook logs players
# out and flushes their saves to MongoDB — and only then shut MongoDB down. (It used to kill Java
# and stop mongod immediately, so the last saves could be lost.)
stop() {
    local pids i
    pids=$(server_pids)
    if [ -n "$pids" ]; then
        echo "[*] stopping LunaGC (saving players, up to 60 s)..."
        kill $pids 2>/dev/null   # SIGTERM runs the server's shutdown hook (same as console `stop`)
        for i in $(seq 1 120); do
            [ -z "$(server_pids)" ] && break
            sleep 0.5
        done
        if [ -n "$(server_pids)" ]; then
            echo "[!] LunaGC did not exit within 60 s - killing it (last changes may be lost)"
            kill -9 $(server_pids) 2>/dev/null; sleep 1
        fi
    fi
    rm -f "$ROOT/server/.server.pid"
    # Only now drop the stdin feeder: killing it earlier makes the console hit EOF mid-shutdown.
    pkill -f 'tail -f /dev/nul[l]' -P 1 2>/dev/null
    if [ -f "$ROOT/mongodb-data/mongod.pid" ]; then
        mongod --shutdown --dbpath "$ROOT/mongodb-data" --pidfilepath "$ROOT/mongodb-data/mongod.pid" >/dev/null 2>&1
    fi
    echo "[OK] stopped."
}

status() {
    is_mongo && echo "mongo :27018  UP" || echo "mongo :27018  down"
    is_http   && echo "http  :8088   UP" || echo "http  :8088   down"
    is_game   && echo "game  udp:22101 UP" || echo "game  udp:22101 down"
}

case "${1:-start}" in
    start)   start ;;
    stop)    stop ;;
    restart) stop; sleep 2; start ;;
    status)  status ;;
    log)     tail -f "$LOG" ;;
    *)       echo "usage: $0 [start|stop|restart|status|log]" ;;
esac
