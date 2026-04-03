import os
from redis import Redis
from rq import Worker, Queue

redis_url = os.environ.get("REDIS_URL", "redis://localhost:6379/0")
listen = ["default"]

conn = Redis.from_url(redis_url)

if __name__ == "__main__":
    worker = Worker([Queue(name, connection=conn) for name in listen], connection=conn)
    worker.work()
