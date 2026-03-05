FROM mariadb:12

RUN set -eux; \
    apt-get update; \
    apt-get install -y --no-install-recommends mariadb-plugin-rocksdb; \
    rm -rf /var/lib/apt/lists/*
