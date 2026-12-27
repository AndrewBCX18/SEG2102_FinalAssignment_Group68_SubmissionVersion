"""Runs the four experiments and writes one row per run to results/runs.csv."""
import csv, os, time
import numpy as np
import psutil
from methods import METHODS, BATCH, START, connect, make_readings

OUT = os.path.join("..", "results", "runs.csv")


def run(experiment, method, seed, meters=300, late=0.2, bucket_minutes=60):
    db = connect()
    rows = make_readings(meters=meters, late=late, seed=seed)
    m = METHODS[method](db, bucket_minutes)
    server = psutil.Process(db.command("serverStatus")["pid"])

    cpu = sum(server.cpu_times()[:2]); latency = []; start = time.perf_counter()
    for i in range(0, len(rows), BATCH):
        t = time.perf_counter(); m.add(rows[i:i + BATCH]); latency.append((time.perf_counter() - t) * 1000)
    t = time.perf_counter(); m.finish(); latency.append((time.perf_counter() - t) * 1000)
    seconds = time.perf_counter() - start; cpu = sum(server.cpu_times()[:2]) - cpu

    # integrity: every reading stored exactly once with the right value
    stored = {(d["m"], d["ts"]): d["v"] for d in db.readings.find({}, {"_id": 0})}
    total = db.readings.count_documents({})
    lost = sum(1 for _, ts, mt, v in rows if stored.get((mt, START + np.timedelta64(int(ts), "s").item())) != v)
    duplicated = total - len(stored)

    # query: average of all readings for each meter, repeated 7 times
    scan = []
    for _ in range(8):
        t = time.perf_counter(); list(db.readings.aggregate([{"$group": {"_id": "$m", "avg": {"$avg": "$v"}}}]))
        scan.append((time.perf_counter() - t) * 1000)
    db.client.admin.command("fsync"); stats = db.command("collStats", "readings")
    row = dict(experiment=experiment, method=method, seed=seed, meters=meters, readings=len(rows), late=late,
               bucket_minutes=bucket_minutes, seconds=round(seconds, 2), per_second=round(len(rows) / seconds),
               p50_ms=round(np.percentile(latency, 50), 2), p95_ms=round(np.percentile(latency, 95), 2),
               p99_ms=round(np.percentile(latency, 99), 2), cpu_s_per_million=round(cpu / len(rows) * 1e6, 2),
               buckets=stats["timeseries"]["bucketCount"], data_mb=round(stats["size"] / 1e6, 3),
               scan_ms=round(float(np.median(scan[1:])), 2), reopened=stats["timeseries"].get("numBucketsReopened", 0),
               lost=lost, duplicated=duplicated)
    new = not os.path.exists(OUT)
    with open(OUT, "a", newline="") as f:
        w = csv.DictWriter(f, row)
        if new: w.writeheader()
        w.writerow(row)
    print(experiment, method, "seed", seed, "|", row["per_second"], "readings/s |", row["buckets"], "buckets |",
          row["scan_ms"], "ms scan | lost", lost, flush=True)


def repeat(experiment, methods, times, **settings):
    for s in range(times):
        for i in range(len(methods)):                       # change the order every time to be fair
            run(experiment, methods[(i + s) % len(methods)], seed=s + 1, **settings)


if __name__ == "__main__":
    if os.path.exists(OUT): os.remove(OUT)
    every = list(METHODS)
    run("warm-up", "Default", 99)
    repeat("no-late", ["Default"], 5, late=0)
    repeat("main", every, 5)
    for m in (150, 600, 1200): repeat("size", every, 3, meters=m)
    for l in (0.05, 0.10, 0.40): repeat("late", every, 3, late=l)
    for b in (30, 120): repeat("bucket", ["Oldest-first", "BAM"], 3, bucket_minutes=b)
    print("FINISHED")
