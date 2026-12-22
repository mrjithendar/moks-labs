\pset tuples_only on
\pset format unaligned
select 'payload_rows='||count(*)||' payload_hash='||coalesce(sum(hashtextextended(id||body,0)::numeric),0) from payload;
