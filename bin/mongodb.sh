#!/bin/bash
# Starts the LunaGC MongoDB instance (port 27018) if it isn't already running.
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
mkdir -p "$ROOT/mongodb-data" "$ROOT/logs"
if mongosh --quiet --port 27018 --eval 'db.runCommand({ping:1})' >/dev/null 2>&1 \
   || mongo --quiet --port 27018 --eval 'db.runCommand({ping:1})' >/dev/null 2>&1; then
    exit 0
fi
mongod --dbpath "$ROOT/mongodb-data" --port 27018 --bind_ip 127.0.0.1 \
       --fork --logpath "$ROOT/logs/mongod.log" --pidfilepath "$ROOT/mongodb-data/mongod.pid"
