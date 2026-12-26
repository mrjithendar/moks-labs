-- LangGraph's checkpoints aren't used here, so a queue in PostgreSQL hands each investigation to one worker.
-- SKIP LOCKED lets several workers ask at the same time without waiting for each other.
UPDATE investigations SET status = 'running', worker_id = $1, started_at = now(), heartbeat_at = now()
WHERE id = (
  SELECT id FROM investigations
  WHERE status = 'queued' AND NOT cancel_requested
  ORDER BY created_at FOR UPDATE SKIP LOCKED LIMIT 1
) RETURNING id;
