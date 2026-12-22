# Runs in the client pod: retries until the restored service answers a read and commits a write. Prints the times.
while :; do
  r=$(psql -h "$1-rw" -qAt -c "select count(*) from (select 1 from payload limit 10) x" 2>/dev/null) && [ "$r" = 10 ] && { [ -n "$rd" ] || rd=$(date +%s.%N)
    psql -h "$1-rw" -qAt -c "insert into usable default values" >/dev/null 2>&1 && { echo "$rd $(date +%s.%N)"; exit 0; }; }
  [ $(date +%s) -ge "$2" ] && { echo "timeout"; exit 3; }; sleep 0.25
done
