#!/usr/bin/env bash

set -e
# Osiguraj gašenje pozadinskih procesa pri prekidu skripte
trap 'kill $(jobs -p) 2>/dev/null || true' EXIT SIGINT SIGTERM
ulimit -n 65535

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
RESULTS_DIR="$SCRIPT_DIR/../results"
mkdir -p "$RESULTS_DIR"

DURATION=60          # Trajanje pojedinačnog testa u sekundama
THREADS=4            # Radne niti
CLIENTS_LIST=(50 100 250 500 1000 1500)

COOLDOWN_STEP=20     # Pauza između nivoa klijenata (sekunde)
COOLDOWN_SCENARIO=30 # Pauza između scenarija (sekunde)

declare -A SCENARIOS=(
    ["direct"]="5432 benchmark_db"
    ["session"]="6432 benchmark_session"
    ["transaction"]="6432 benchmark_tx"
)

echo "=== ZAPOČINJEM EKSPERIMENT SA COOLDOWN PAUZAMA ==="

for SCENARIO in "direct" "session" "transaction"; do
    read -r PORT DBNAME <<< "${SCENARIOS[$SCENARIO]}"
    CSV_FILE="$RESULTS_DIR/${SCENARIO}_benchmark.csv"
    STATS_FILE="$RESULTS_DIR/${SCENARIO}_stats.csv"

    echo "=========================================================="
    echo "POKREĆEM SCENARIO: $SCENARIO (Port: $PORT, DB: $DBNAME)"
    echo "=========================================================="

    echo "clients,threads,duration_sec,tps,latency_avg_ms" > "$CSV_FILE"
    echo "scenario,clients,timestamp,cpu_perc,mem_usage" > "$STATS_FILE"

    for CLIENTS in "${CLIENTS_LIST[@]}"; do
        echo "--> Testiranje: $CLIENTS konkurentnih klijenata ($DURATION s)..."

        # 1. Pokretanje snimanja resursa (CPU i RAM kontejnera)
        (
            while true; do
                STATS=$(docker stats --no-stream --format "{{.CPUPerc}},{{.MemUsage}}" benchmark_postgres 2>/dev/null || echo "0%,0B")
                TIMESTAMP=$(date +%T)
                echo "$SCENARIO,$CLIENTS,$TIMESTAMP,$STATS" >> "$STATS_FILE"
                sleep 1
            done
        ) &
        STATS_PID=$!

        # 2. Pokretanje pgbencha
        OUTPUT=$(pgbench -h 127.0.0.1 -p "$PORT" -U postgres -c "$CLIENTS" -j "$THREADS" -T "$DURATION" "$DBNAME" 2>&1 || true)

        # 3. Zaustavljanje snimanja resursa
        kill $STATS_PID 2>/dev/null || true
        wait $STATS_PID 2>/dev/null || true

        # 4. Obrada rezultata
        TPS=$(echo "$OUTPUT" | grep -E "tps = [0-9.]+" | head -n1 | awk '{print $3}')
        LATENCY=$(echo "$OUTPUT" | grep -E "latency average = [0-9.]+" | head -n1 | awk '{print $4}')

        if [ -z "$TPS" ]; then TPS="0"; fi
        if [ -z "$LATENCY" ]; then LATENCY="ERR"; fi

        echo "$CLIENTS,$THREADS,$DURATION,$TPS,$LATENCY" >> "$CSV_FILE"
        echo "    Rezultat: TPS = $TPS | Latencija = $LATENCY ms"

        # 5. Flush bafera i cooldown
        echo "    [Cooldown] Ispiranje bafera na disk i hlađenje sistema (${COOLDOWN_STEP}s)..."
        psql -h 127.0.0.1 -p 5432 -U postgres -d benchmark_db -c "CHECKPOINT;" >/dev/null 2>&1 || true
        sleep "$COOLDOWN_STEP"
    done

    echo "Završen scenario: $SCENARIO. Pauza prije narednog scenarija (${COOLDOWN_SCENARIO}s)..."
    sleep "$COOLDOWN_SCENARIO"
    echo ""
done

echo "=========================================================="
echo "SVI TESTOVI SU ZAVRŠENI! Podaci su u: $RESULTS_DIR"
echo "=========================================================="
