# B-Tree (InnoDB) vs LSM (MyRocks) Benchmark

Generated (UTC): `2026-03-05T03:04:21.338185+00:00`

| workload | InnoDB ops/s | MyRocks ops/s | faster |
|---|---:|---:|---|
| mixed_70r_30u | 3934.5 | 4690.1 | MyRocks (1.19x) |
| range_scan_secondary_index | 10216.6 | 9340.1 | InnoDB (1.09x) |
| read_heavy_point_lookup | 41338.4 | 39014.3 | InnoDB (1.06x) |
| write_heavy_single_insert | 1447.9 | 1708.1 | MyRocks (1.18x) |

## Notes
- `write_heavy_single_insert` runs 12000 single-row inserts.
- Read/range/mixed workloads run on a 60000-row preloaded table.
- This benchmark is for demonstration and intentionally favors visible differences over strict scientific rigor.
