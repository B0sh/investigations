Looking up how to demonstrate a difference between B-Trees and LSM-Trees

First thing I found out, postgres/mariadb don't do an LSM tree out of the box. You need a plugin

I decided on MariaDB for the test, since I'm most familiar with it

- InnoDB for B-Tree implementaiton
- RocksDB for LSM implementaiton

---

results:


| workload | InnoDB ops/s | MyRocks ops/s | faster |
|---|---:|---:|---|
| mixed_70r_30u | 4654.4 | 5044.7 | MyRocks (1.08x) |
| range_scan_secondary_index | 15778.9 | 13298.4 | InnoDB (1.19x) |
| read_heavy_point_lookup | 37672.7 | 35200.6 | InnoDB (1.07x) |
| write_heavy_single_insert | 1639.5 | 1567.7 | InnoDB (1.05x) |


I thought I was supposed to see better write performance for LSM? Maybe because the writes are sequential its fine for B-Tree? Or the workload is not large enough to overcome the overhead.

the random reads/writes (mixed_70r_30u) is better for LSM which I expected. The updates are able to be added to the Log and then compacted later

lookup/range better for B-Tree is also expected.


ideas:

maybe I need to run this on a server instead of my mac, and overflow the memory so it has to actually write to disk/load from disk
