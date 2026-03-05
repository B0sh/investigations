import csv
import json
import os
import random
import sys
import time
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any

import pymysql


@dataclass
class Target:
    name: str
    host: str
    engine: str


ROOT_PASSWORD = os.getenv("MARIADB_ROOT_PASSWORD", "ddia-root")
RESULT_DIR = os.getenv("RESULT_DIR", "/results")

WRITE_OPS = int(os.getenv("WRITE_OPS", "12000"))
SEED_ROWS = int(os.getenv("SEED_ROWS", "60000"))
POINT_READ_OPS = int(os.getenv("POINT_READ_OPS", "30000"))
RANGE_SCAN_OPS = int(os.getenv("RANGE_SCAN_OPS", "7000"))
MIXED_OPS = int(os.getenv("MIXED_OPS", "20000"))
RANGE_LIMIT = int(os.getenv("RANGE_LIMIT", "100"))
BATCH_SIZE = int(os.getenv("BATCH_SIZE", "1000"))
PROGRESS_EVERY = int(os.getenv("PROGRESS_EVERY", "10000"))
SEED_PROGRESS_EVERY = int(os.getenv("SEED_PROGRESS_EVERY", "50000"))

DB_NAME = "ddia_bench"

TARGETS = [
    Target(name="innodb", host="mariadb-innodb", engine="InnoDB"),
    Target(name="myrocks", host="mariadb-myrocks", engine="ROCKSDB"),
]


def log(message: str) -> None:
    print(message, flush=True)


def percentile(values: list[float], pct: float) -> float:
    if not values:
        return 0.0
    sorted_vals = sorted(values)
    idx = int((len(sorted_vals) - 1) * pct / 100.0)
    return sorted_vals[idx]


def payload_for(rng: random.Random, width: int = 80) -> str:
    base = f"{rng.getrandbits(128):032x}"
    repeats = (width // len(base)) + 1
    return (base * repeats)[:width]


def connect(target: Target, database: str | None = None, autocommit: bool = True):
    return pymysql.connect(
        host=target.host,
        port=3306,
        user="root",
        password=ROOT_PASSWORD,
        database=database,
        autocommit=autocommit,
        charset="utf8mb4",
    )


def wait_for_target(target: Target, timeout_sec: int = 180) -> None:
    deadline = time.time() + timeout_sec
    last_error: Exception | None = None
    while time.time() < deadline:
        try:
            with connect(target) as conn:
                with conn.cursor() as cur:
                    cur.execute("SELECT 1")
                    cur.fetchone()
            return
        except Exception as exc:  # pragma: no cover
            last_error = exc
            time.sleep(2)
    raise RuntimeError(f"Timed out waiting for {target.name}: {last_error}")


def validate_engine(target: Target) -> None:
    with connect(target) as conn:
        with conn.cursor() as cur:
            cur.execute("SHOW ENGINES")
            engines = {row[0].upper(): row[1].upper() for row in cur.fetchall()}
    wanted = target.engine.upper()
    if wanted not in engines:
        raise RuntimeError(
            f"{target.name} does not expose engine '{target.engine}'. Available: {sorted(engines.keys())}"
        )
    if engines[wanted] not in {"YES", "DEFAULT"}:
        raise RuntimeError(
            f"{target.name} engine '{target.engine}' is present but unavailable (status={engines[wanted]})."
        )


def recreate_database(target: Target) -> None:
    with connect(target, autocommit=True) as conn:
        with conn.cursor() as cur:
            cur.execute(f"DROP DATABASE IF EXISTS {DB_NAME}")
            cur.execute(f"CREATE DATABASE {DB_NAME}")


def recreate_table(target: Target) -> None:
    with connect(target, database=DB_NAME, autocommit=True) as conn:
        with conn.cursor() as cur:
            cur.execute("DROP TABLE IF EXISTS kv")
            cur.execute(
                f"""
                CREATE TABLE kv (
                  id BIGINT NOT NULL,
                  k BIGINT NOT NULL,
                  payload VARCHAR(128) NOT NULL,
                  PRIMARY KEY (id),
                  KEY idx_k (k)
                ) ENGINE={target.engine}
                """
            )


def seed_table(target: Target, rows: int, rng: random.Random) -> None:
    log(f"    seeding {rows} rows on {target.name}...")
    started = time.perf_counter()
    with connect(target, database=DB_NAME, autocommit=False) as conn:
        with conn.cursor() as cur:
            next_id = 1
            while next_id <= rows:
                batch_end = min(rows + 1, next_id + BATCH_SIZE)
                batch = []
                for row_id in range(next_id, batch_end):
                    batch.append((row_id, rng.randint(1, rows * 4), payload_for(rng)))
                cur.executemany(
                    "INSERT INTO kv (id, k, payload) VALUES (%s, %s, %s)",
                    batch,
                )
                conn.commit()
                inserted = batch_end - 1
                if inserted % SEED_PROGRESS_EVERY == 0 or inserted == rows:
                    elapsed = time.perf_counter() - started
                    ops = inserted / elapsed if elapsed else 0.0
                    log(f"      seed progress: {inserted}/{rows} rows ({ops:.1f} rows/s)")
                next_id = batch_end


def run_write_heavy(target: Target, rng: random.Random) -> dict[str, Any]:
    recreate_table(target)
    log(f"  workload write_heavy_single_insert: {WRITE_OPS} ops")
    latencies_ms: list[float] = []
    t0 = time.perf_counter()
    with connect(target, database=DB_NAME, autocommit=True) as conn:
        with conn.cursor() as cur:
            for row_id in range(1, WRITE_OPS + 1):
                op_t0 = time.perf_counter()
                cur.execute(
                    "INSERT INTO kv (id, k, payload) VALUES (%s, %s, %s)",
                    (row_id, rng.randint(1, WRITE_OPS * 4), payload_for(rng)),
                )
                latencies_ms.append((time.perf_counter() - op_t0) * 1000.0)
                if row_id % PROGRESS_EVERY == 0 or row_id == WRITE_OPS:
                    elapsed = time.perf_counter() - t0
                    ops = row_id / elapsed if elapsed else 0.0
                    log(f"    progress: {row_id}/{WRITE_OPS} ({ops:.1f} ops/s)")
    total_sec = time.perf_counter() - t0
    return {
        "workload": "write_heavy_single_insert",
        "ops": WRITE_OPS,
        "seconds": total_sec,
        "ops_per_sec": WRITE_OPS / total_sec if total_sec else 0.0,
        "latency_ms_p50": percentile(latencies_ms, 50),
        "latency_ms_p95": percentile(latencies_ms, 95),
    }


def run_point_reads(target: Target, rng: random.Random) -> dict[str, Any]:
    recreate_table(target)
    seed_table(target, SEED_ROWS, rng)
    log(f"  workload read_heavy_point_lookup: {POINT_READ_OPS} ops")
    latencies_ms: list[float] = []
    t0 = time.perf_counter()
    with connect(target, database=DB_NAME, autocommit=True) as conn:
        with conn.cursor() as cur:
            for idx in range(1, POINT_READ_OPS + 1):
                row_id = rng.randint(1, SEED_ROWS)
                op_t0 = time.perf_counter()
                cur.execute("SELECT payload FROM kv WHERE id = %s", (row_id,))
                cur.fetchone()
                latencies_ms.append((time.perf_counter() - op_t0) * 1000.0)
                if idx % PROGRESS_EVERY == 0 or idx == POINT_READ_OPS:
                    elapsed = time.perf_counter() - t0
                    ops = idx / elapsed if elapsed else 0.0
                    log(f"    progress: {idx}/{POINT_READ_OPS} ({ops:.1f} ops/s)")
    total_sec = time.perf_counter() - t0
    return {
        "workload": "read_heavy_point_lookup",
        "ops": POINT_READ_OPS,
        "seconds": total_sec,
        "ops_per_sec": POINT_READ_OPS / total_sec if total_sec else 0.0,
        "latency_ms_p50": percentile(latencies_ms, 50),
        "latency_ms_p95": percentile(latencies_ms, 95),
    }


def run_range_scans(target: Target, rng: random.Random) -> dict[str, Any]:
    recreate_table(target)
    seed_table(target, SEED_ROWS, rng)
    log(f"  workload range_scan_secondary_index: {RANGE_SCAN_OPS} ops")
    latencies_ms: list[float] = []
    matched_rows = 0
    t0 = time.perf_counter()
    with connect(target, database=DB_NAME, autocommit=True) as conn:
        with conn.cursor() as cur:
            for idx in range(1, RANGE_SCAN_OPS + 1):
                key_low = rng.randint(1, SEED_ROWS * 4)
                key_high = key_low + RANGE_LIMIT
                op_t0 = time.perf_counter()
                cur.execute(
                    """
                    SELECT id
                    FROM kv
                    WHERE k BETWEEN %s AND %s
                    ORDER BY k
                    LIMIT %s
                    """,
                    (key_low, key_high, RANGE_LIMIT),
                )
                rows = cur.fetchall()
                matched_rows += len(rows)
                latencies_ms.append((time.perf_counter() - op_t0) * 1000.0)
                if idx % PROGRESS_EVERY == 0 or idx == RANGE_SCAN_OPS:
                    elapsed = time.perf_counter() - t0
                    ops = idx / elapsed if elapsed else 0.0
                    log(f"    progress: {idx}/{RANGE_SCAN_OPS} ({ops:.1f} ops/s)")
    total_sec = time.perf_counter() - t0
    return {
        "workload": "range_scan_secondary_index",
        "ops": RANGE_SCAN_OPS,
        "seconds": total_sec,
        "ops_per_sec": RANGE_SCAN_OPS / total_sec if total_sec else 0.0,
        "latency_ms_p50": percentile(latencies_ms, 50),
        "latency_ms_p95": percentile(latencies_ms, 95),
        "rows_matched": matched_rows,
    }


def run_mixed_rw(target: Target, rng: random.Random) -> dict[str, Any]:
    recreate_table(target)
    seed_table(target, SEED_ROWS, rng)
    log(f"  workload mixed_70r_30u: {MIXED_OPS} ops")
    latencies_ms: list[float] = []
    read_ops = 0
    update_ops = 0
    t0 = time.perf_counter()
    with connect(target, database=DB_NAME, autocommit=True) as conn:
        with conn.cursor() as cur:
            for idx in range(1, MIXED_OPS + 1):
                row_id = rng.randint(1, SEED_ROWS)
                roll = rng.random()
                op_t0 = time.perf_counter()
                if roll < 0.70:
                    read_ops += 1
                    cur.execute("SELECT payload FROM kv WHERE id = %s", (row_id,))
                    cur.fetchone()
                else:
                    update_ops += 1
                    cur.execute(
                        "UPDATE kv SET payload = %s WHERE id = %s",
                        (payload_for(rng), row_id),
                    )
                latencies_ms.append((time.perf_counter() - op_t0) * 1000.0)
                if idx % PROGRESS_EVERY == 0 or idx == MIXED_OPS:
                    elapsed = time.perf_counter() - t0
                    ops = idx / elapsed if elapsed else 0.0
                    log(f"    progress: {idx}/{MIXED_OPS} ({ops:.1f} ops/s)")
    total_sec = time.perf_counter() - t0
    return {
        "workload": "mixed_70r_30u",
        "ops": MIXED_OPS,
        "seconds": total_sec,
        "ops_per_sec": MIXED_OPS / total_sec if total_sec else 0.0,
        "latency_ms_p50": percentile(latencies_ms, 50),
        "latency_ms_p95": percentile(latencies_ms, 95),
        "read_ops": read_ops,
        "update_ops": update_ops,
    }


def compare_line(workload: str, inno: dict[str, Any], rocks: dict[str, Any]) -> str:
    if inno["ops_per_sec"] == 0:
        winner = "MyRocks"
        ratio = 0.0
    elif rocks["ops_per_sec"] >= inno["ops_per_sec"]:
        winner = "MyRocks"
        ratio = rocks["ops_per_sec"] / inno["ops_per_sec"]
    else:
        winner = "InnoDB"
        ratio = inno["ops_per_sec"] / rocks["ops_per_sec"] if rocks["ops_per_sec"] else 0.0
    return (
        f"| {workload} | {inno['ops_per_sec']:.1f} | {rocks['ops_per_sec']:.1f} | "
        f"{winner} ({ratio:.2f}x) |"
    )


def write_outputs(records: list[dict[str, Any]]) -> None:
    os.makedirs(RESULT_DIR, exist_ok=True)
    timestamp = datetime.now(timezone.utc).isoformat()

    json_path = os.path.join(RESULT_DIR, "results.json")
    csv_path = os.path.join(RESULT_DIR, "results.csv")
    md_path = os.path.join(RESULT_DIR, "summary.md")

    payload = {
        "generated_at_utc": timestamp,
        "config": {
            "write_ops": WRITE_OPS,
            "seed_rows": SEED_ROWS,
            "point_read_ops": POINT_READ_OPS,
            "range_scan_ops": RANGE_SCAN_OPS,
            "mixed_ops": MIXED_OPS,
            "range_limit": RANGE_LIMIT,
            "batch_size": BATCH_SIZE,
        },
        "records": records,
    }
    with open(json_path, "w", encoding="utf-8") as fh:
        json.dump(payload, fh, indent=2)

    columns = sorted({key for rec in records for key in rec.keys()})
    with open(csv_path, "w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=columns)
        writer.writeheader()
        writer.writerows(records)

    grouped: dict[str, dict[str, dict[str, Any]]] = {}
    for rec in records:
        grouped.setdefault(rec["workload"], {})[rec["target"]] = rec

    summary_lines = [
        "# B-Tree (InnoDB) vs LSM (MyRocks) Benchmark",
        "",
        f"Generated (UTC): `{timestamp}`",
        "",
        "| workload | InnoDB ops/s | MyRocks ops/s | faster |",
        "|---|---:|---:|---|",
    ]

    for workload in sorted(grouped.keys()):
        pair = grouped[workload]
        if "innodb" in pair and "myrocks" in pair:
            summary_lines.append(compare_line(workload, pair["innodb"], pair["myrocks"]))

    summary_lines.extend(
        [
            "",
            "## Notes",
            f"- `write_heavy_single_insert` runs {WRITE_OPS} single-row inserts.",
            f"- Read/range/mixed workloads run on a {SEED_ROWS}-row preloaded table.",
            "- This benchmark is for demonstration and intentionally favors visible differences over strict scientific rigor.",
        ]
    )

    with open(md_path, "w", encoding="utf-8") as fh:
        fh.write("\n".join(summary_lines) + "\n")

    log("\n".join(summary_lines))
    log(f"\nWrote: {json_path}")
    log(f"Wrote: {csv_path}")
    log(f"Wrote: {md_path}")


def shutdown_target(target: Target) -> None:
    try:
        with connect(target, autocommit=True) as conn:
            with conn.cursor() as cur:
                cur.execute("SHUTDOWN")
    except Exception:
        # The connection typically drops immediately after SHUTDOWN.
        pass


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(line_buffering=True)

    for target in TARGETS:
        log(f"Waiting for {target.name}...")
        wait_for_target(target)
        validate_engine(target)
        recreate_database(target)

    records: list[dict[str, Any]] = []

    for idx, target in enumerate(TARGETS):
        log(f"Running workloads on {target.name} ({target.engine})")
        rng = random.Random(1337 + idx)

        for workload in (
            run_write_heavy,
            run_point_reads,
            run_range_scans,
            run_mixed_rw,
        ):
            rec = workload(target, rng)
            rec["target"] = target.name
            rec["engine"] = target.engine
            records.append(rec)
            log(
                f"  - {rec['workload']}: {rec['ops_per_sec']:.1f} ops/s "
                f"(p95={rec['latency_ms_p95']:.3f} ms)"
            )

    write_outputs(records)

    # Make `docker compose up` exit automatically.
    for target in TARGETS:
        shutdown_target(target)


if __name__ == "__main__":
    main()
