#!/usr/bin/env bash
# B1 driver (registered in PREREG.md): quiet-host replication on "Bigdata".
# Order: pass 1, blocks 1-2, pass 2, blocks 3-4, pass 3, blocks 5-6, pass 4, pass 5.
# Before each unit: no start after DEADLINE; 10 consecutive minutes of one-minute
# load below 8; the PostgreSQL 13.1 server restarted (empty shared buffers; the OS
# page cache is not dropped). Server on CPUs 2-27, client on CPUs 30-55.
# Resumable: a finished unit is skipped, an unfinished one continues (logged).
set -euo pipefail
ROOT=${ROOT:-$HOME/ceg_replica}
cd "$ROOT/Safe-CEG"
export PYTHONHASHSEED=0
PG=$ROOT/pgsql/13.1
export LD_LIBRARY_PATH=$PG/lib
OUT=${OUT:-$ROOT/b1_out}
PORT=55440
DSN="host=127.0.0.1 port=$PORT dbname=stats user=postgres password=postgres"
DEADLINE=${DEADLINE:-"2026-12-29 12:00 +0900"}
PY="taskset -c 30-55 $ROOT/venv/bin/python"
mkdir -p "$OUT"
log() { echo "[$(date '+%F %T %Z')] $*" | tee -a "$OUT/driver.log"; }
deadline_s=$(date -d "$DEADLINE" +%s)

wait_quiet() {
  local quiet=0 load
  while [ "$quiet" -lt 10 ]; do
    load=$(cut -d' ' -f1 /proc/loadavg)
    if awk -v l="$load" 'BEGIN{exit !(l < 8)}'; then quiet=$((quiet + 1)); else quiet=0; fi
    sleep 60
  done
}

restart_server() {
  "$PG/bin/pg_ctl" -D "$ROOT/pgdata" -m fast -w stop >/dev/null 2>&1 || true
  taskset -c 2-27 "$PG/bin/pg_ctl" -D "$ROOT/pgdata" -l "$ROOT/pg.log" -w -t 120 \
    -o "-p $PORT -c listen_addresses=127.0.0.1" start >/dev/null
  "$ROOT/venv/bin/python" -c "import psycopg2; psycopg2.connect('$DSN').close()"
  local pid
  pid=$(head -1 "$ROOT/pgdata/postmaster.pid")
  log "server restarted, pid $pid, affinity $(taskset -cp "$pid" | sed 's/.*: //')"
}

run_unit() { # name, command...
  local name=$1
  shift
  if [ -f "$OUT/$name.done" ]; then return 0; fi
  if [ ! -f "$OUT/$name.start" ]; then
    if [ "$(date +%s)" -gt "$deadline_s" ]; then
      log "deadline passed; $name not started"
      return 1
    fi
    wait_quiet
    restart_server
    date +%s >"$OUT/$name.start"
    log "$name started, load $(cut -d' ' -f1-3 /proc/loadavg)"
  else
    restart_server
    log "$name resumed"
  fi
  "$@" >>"$OUT/$name.log" 2>&1
  touch "$OUT/$name.done"
  log "$name done, load $(cut -d' ' -f1-3 /proc/loadavg)"
}

pass() {
  run_unit "pass_$1" $PY -m experiments.pg_injection.learned_run --dsn "$DSN" \
    --estimators native,bayescard,deepdb,flat,neurocard \
    --native-csv results/pg_injection/v2/native_incontext_estimations.csv \
    --tau 1 --always-reps --max-load 8 --output "$OUT/pass_$1.jsonl"
}

block() {
  run_unit "block_$1" $PY -m experiments.pg_injection.run_blocks_s3 --dsn "$DSN" \
    --block "$1" --max-load 8 --output "$OUT/block_$1.jsonl"
}

# Plain calls, so that errexit stops the driver at the first failed unit (a failed
# unit is never marked done) and at the deadline.
trap 'log "B1 driver exit (status $?)"' EXIT
for unit in "pass 1" "block 1" "block 2" "pass 2" "block 3" "block 4" "pass 3" \
  "block 5" "block 6" "pass 4" "pass 5"; do
  $unit
done
log "B1 driver finished"
