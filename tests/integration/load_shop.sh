# Runs as postgres inside a fresh network-disabled container. Data and
# the local socket share a private tmpfs. No external server is reachable.
data=/var/lib/postgresql/data/shop
initdb -D "$data" --no-locale --encoding=UTF8 --no-sync \
    --auth-local=trust --auth-host=reject >/dev/null
pg_ctl -D "$data" -l "$data/server.log" -w start \
    -o "-c listen_addresses='' -k $data -c timezone=UTC -c statement_timeout=30000" >/dev/null
trap 'pg_ctl -D "$data" -m fast -w stop >/dev/null' EXIT
psql -X -qAt -v ON_ERROR_STOP=1 -h "$data" -d postgres
