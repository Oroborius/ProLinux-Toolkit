#!/bin/bash
# One-time setup for the security-file stand-in:
#   1. generate a self-signed TLS cert for secsrv.py (secfile/cert.pem + key.pem)
#   2. fetch the 7.1.0 security payload that query_security_file no longer serves for 7.0.0.
# HoYo returns an EMPTY body for file_key=OSRELWin7.0.0, which leaves the 7.x anticheat in
# strict mode under Wine; the 7.1.0 payload relaxes it and is accepted by the 7.0.0 client.
# Nothing is redistributed here — you fetch HoYo's file yourself.
set -e
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
SEC="$ROOT/secfile"; mkdir -p "$SEC"

if [ ! -f "$SEC/cert.pem" ]; then
    echo "[*] generating self-signed cert for dispatchosglobal.yuanshen.com..."
    openssl req -x509 -newkey rsa:2048 -nodes -keyout "$SEC/key.pem" -out "$SEC/cert.pem" \
        -days 3650 -subj "/CN=dispatchosglobal.yuanshen.com" \
        -addext "subjectAltName=DNS:dispatchosglobal.yuanshen.com,DNS:*.yuanshen.com" 2>/dev/null
    echo "[OK] wrote $SEC/cert.pem"
fi

OUT="$SEC/OSRELWin7.1.0.bin"
URL="https://dispatchosglobal.yuanshen.com/query_security_file?file_key=OSRELWin7.1.0"
echo "[*] fetching 7.1.0 security payload from live dispatch..."
curl -fsS "$URL" -o "$OUT"
sz=$(stat -c %s "$OUT")
if [ "$sz" -lt 1000 ]; then
    echo "[!] got only ${sz} bytes — dispatch may have changed. Check $OUT."; exit 1
fi
echo "[OK] saved $OUT (${sz} bytes)"
