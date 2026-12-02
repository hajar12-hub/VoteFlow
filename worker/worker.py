import json
import logging
import os
import time
import redis
import psycopg
from psycopg.rows import dict_row

logging.basicConfig(level=os.getenv("LOG_LEVEL", "INFO"))
queue = redis.Redis.from_url(os.getenv("REDIS_URL", "redis://localhost:6379/0"), decode_responses=True)
database_url = os.environ["DATABASE_URL"]

def process_vote(raw):
    vote = json.loads(raw)
    option = vote.get("option")
    if option not in {"cats", "dogs"}:
        raise ValueError("invalid vote option")
    with psycopg.connect(database_url, row_factory=dict_row) as conn:
        conn.execute("INSERT INTO votes(option_id,count) VALUES (%s,1) ON CONFLICT(option_id) DO UPDATE SET count=votes.count+1, updated_at=now()", (option,))

def run():
    while True:
        try:
            item = queue.brpop("votes", timeout=5)
            if item:
                _, raw = item
                try:
                    process_vote(raw)
                except Exception:
                    logging.exception("Vote processing failed; returning message to queue")
                    queue.lpush("votes", raw)
                    time.sleep(1)
        except Exception:
            logging.exception("Worker dependency unavailable")
            time.sleep(2)

if __name__ == "__main__":
    run()
