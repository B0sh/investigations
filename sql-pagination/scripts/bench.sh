#!/usr/bin/env bash
set -euo pipefail

COMPOSE_CMD=${COMPOSE_CMD:-"docker compose"}
DB_SERVICE=${DB_SERVICE:-db}
DB_USER=${DB_USER:-root}
DB_PASS=${DB_PASS:-root}
DB_NAME=${DB_NAME:-pagination}
LIMIT_ROWS=${LIMIT_ROWS:-50}
OFFSETS=${OFFSETS:-"0 100000 500000 999000"}

mariadb_exec() {
  ${COMPOSE_CMD} exec -T "${DB_SERVICE}" mariadb \
    -u"${DB_USER}" -p"${DB_PASS}" -D"${DB_NAME}" \
    "$@"
}

time_sql() {
  local label="$1"
  local sql="$2"
  local elapsed
  local sql_escaped
  sql_escaped=${sql//\"/\\\"}
  elapsed=$(${COMPOSE_CMD} exec -T "${DB_SERVICE}" bash -lc \
    "TIMEFORMAT='%3R'; { time mariadb -u\"${DB_USER}\" -p\"${DB_PASS}\" -D\"${DB_NAME}\" -e \"${sql_escaped}\" >/dev/null; } 2>&1")
  printf '%s\t%s\t%s\n' "$current_offset" "$label" "$elapsed"s
}

# Warm cache
mariadb_exec -e "SELECT COUNT(*) FROM example" >/dev/null

printf 'offset\tmethod\tseconds\n'
for current_offset in ${OFFSETS}; do

  # Walden: OFFSET requires the database to retrieve all records upto the offset, then it starts to perform the limit. At high offsets this leads to a perfomrance penality
  time_sql "Limit Offset Method" "SELECT * FROM example ORDER BY id LIMIT ${LIMIT_ROWS} OFFSET ${current_offset}"


  # Walden: First select over the indexed id column to get the ids faster, and then retrieve full row data. Still worse performance then cursor pagination
  time_sql "Late Lookup Method" "SELECT e.* FROM example e JOIN (SELECT id FROM example ORDER BY id LIMIT ${LIMIT_ROWS} OFFSET ${current_offset}) t USING (id) ORDER BY e.id"

  # Walden: In a real application, the cursor would be known to the app already so it wouldn't have to be fetched like this
  cursor=$(mariadb_exec -N -s -e "SELECT id FROM example ORDER BY id LIMIT 1 OFFSET ${current_offset}")
  if [[ -n "${cursor}" ]]; then
    time_sql "Cursor Pagination" "SELECT * FROM example WHERE id > ${cursor} ORDER BY id LIMIT ${LIMIT_ROWS}"
  fi

  echo ''

done
