# Chapter 3 Storage Demo: B-Tree vs LSM in MariaDB

This demo compares:

- `InnoDB` (B-tree indexes)
- `MyRocks` / `ROCKSDB` (LSM-tree storage engine)

It runs a set of workloads, writes benchmark artifacts, and exits automatically.

Stack choices in this repo:

- `mariadb:12` for both DB containers
- `uv` for Python dependency/runtime management in the benchmark container

## What Runs

`docker compose up --build` starts:

- `mariadb-innodb`
- `mariadb-myrocks` (built from `mariadb:12` + `mariadb-plugin-rocksdb`)
- `benchmark` (Python runner)

The benchmark service executes four workloads against both engines:

- `write_heavy_single_insert`
- `read_heavy_point_lookup`
- `range_scan_secondary_index`
- `mixed_70r_30u`

When finished, the benchmark writes outputs to `./results` and sends `SHUTDOWN`
to both databases so the entire compose run exits.

## Run

```bash
cd /Users/b0sh/Code/ddia/ch3-storage
docker compose up --build
```

## Results

After the run:

- `results/results.json` (full structured output)
- `results/results.csv` (flat table)
- `results/summary.md` (quick comparison table)

## HTML Viewer

An interactive parser/view is included at:

- `results-viewer.html`

Usage:

```bash
cd /Users/b0sh/Code/ddia/ch3-storage
python3 -m http.server 8000
```

Then open:

- `http://localhost:8000/results-viewer.html`

Click `Load ./results/results.json`, or upload a JSON file manually.

## Tuning Workload Size

You can tune workload sizes in [`docker-compose.yml`](/Users/b0sh/Code/ddia/ch3-storage/docker-compose.yml) under the
`benchmark.environment` section:

- `WRITE_OPS`
- `SEED_ROWS`
- `POINT_READ_OPS`
- `RANGE_SCAN_OPS`
- `MIXED_OPS`
- `PROGRESS_EVERY`
- `SEED_PROGRESS_EVERY`

Increase these values for more pronounced differences (with longer runtime).

## Troubleshooting

If `mariadb-myrocks` fails to start, your platform/image may not include the
`ha_rocksdb` plugin. In that case:

1. Check whether `mariadb-plugin-rocksdb` exists for your architecture.
2. If unavailable, switch this demo to another LSM backend (for example RocksDB).
