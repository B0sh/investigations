# B-Tree (InnoDB) vs LSM (MyRocks) Benchmark

Generated (UTC): `2026-03-05T03:30:56.245446+00:00`

| workload | InnoDB ops/s | MyRocks ops/s | faster |
|---|---:|---:|---|
| mixed_70r_30u | 4654.4 | 5044.7 | MyRocks (1.08x) |
| range_scan_secondary_index | 15778.9 | 13298.4 | InnoDB (1.19x) |
| read_heavy_point_lookup | 37672.7 | 35200.6 | InnoDB (1.07x) |
| write_heavy_single_insert | 1639.5 | 1567.7 | InnoDB (1.05x) |

## Notes
- `write_heavy_single_insert` runs 100000 single-row inserts.
- Read/range/mixed workloads run on a 1000000-row preloaded table.
- This benchmark is for demonstration and intentionally favors visible differences over strict scientific rigor.
