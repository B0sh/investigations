# sql pagination benchmarks

This folder spins up MariaDB with a 1,000,000-row table of random data and provides a simple benchmark script for common pagination patterns.

## Start the database

```bash
docker compose up -d
```

The initial load inserts 1,000,000 rows and may take a bit.

## Run the benchmark

```bash
./scripts/bench.sh
```
