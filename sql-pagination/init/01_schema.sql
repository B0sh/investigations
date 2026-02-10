-- Schema + seed data for pagination benchmarking
USE pagination;

DROP TABLE IF EXISTS example;
DROP TABLE IF EXISTS digits;

CREATE TABLE digits (
  d TINYINT UNSIGNED NOT NULL PRIMARY KEY
) ENGINE=InnoDB;

INSERT INTO digits (d) VALUES
  (0),(1),(2),(3),(4),(5),(6),(7),(8),(9);

CREATE TABLE example (
  id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  rand_int INT UNSIGNED NOT NULL,
  rand_str CHAR(12) NOT NULL,
  rand_float DOUBLE NOT NULL,
  rand_date DATE NOT NULL,
  padding CHAR(64) NOT NULL,
  PRIMARY KEY (id),
  KEY rand_date_id (rand_date, id),
  KEY rand_int (rand_int)
) ENGINE=InnoDB;

-- 1,000,000 rows via 10^6 cross join; RAND() is evaluated per row.
INSERT INTO example (rand_int, rand_str, rand_float, rand_date, padding)
SELECT
  FLOOR(RAND() * 1000000) AS rand_int,
  SUBSTRING(MD5(RAND()), 1, 12) AS rand_str,
  RAND() AS rand_float,
  DATE_ADD('2000-01-01', INTERVAL FLOOR(RAND() * 9000) DAY) AS rand_date,
  REPEAT(CHAR(65 + FLOOR(RAND() * 26)), 64) AS padding
FROM digits d1
CROSS JOIN digits d2
CROSS JOIN digits d3
CROSS JOIN digits d4
CROSS JOIN digits d5
CROSS JOIN digits d6;

ANALYZE TABLE example;
