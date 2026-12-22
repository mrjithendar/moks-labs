# Runs in the client pod: one commit every 0.1 s, each acknowledged row logged with the client's clock.
while [ ! -e /tmp/stop ]; do echo "insert into ticks default values returning seq, extract(epoch from committed_at);"; sleep 0.1; done \
 | psql -h "$1-rw" -qAt -F' ' > /tmp/acked.log 2>/tmp/writer.err
