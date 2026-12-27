"""Simulated meter readings and the four insertion methods compared in the paper."""
import datetime as dt
import numpy as np
from pymongo import MongoClient

START = dt.datetime(2026, 1, 1)
BATCH = 1000          # readings sent to MongoDB in one insert
HOLD = 3600           # readings are held for 60 minutes (in seconds)


def connect():
    return MongoClient("mongodb://127.0.0.1:27099").meters


def make_readings(meters=300, hours=24, late=0.2, mean_delay=60, seed=1):
    """One reading per meter per minute. A share `late` arrives after a random delay (minutes).
    Returns a list of (arrival second, taken second, meter, value) in ARRIVAL order."""
    rng = np.random.default_rng(seed)
    n = hours * 60
    taken = np.floor(np.tile(np.arange(n) * 60.0, meters) + np.repeat(rng.uniform(0, 60, meters), n))
    meter = np.repeat(np.arange(meters), n)
    hour = (taken / 3600) % 24
    value = np.round(0.4 + 0.5 * np.exp(-((hour - 20) ** 2) / 8) + rng.normal(0, 0.08, len(taken)), 3)
    is_late = rng.random(len(taken)) < late
    delay = np.where(is_late, rng.exponential(mean_delay * 60, len(taken)), rng.uniform(0, 2, len(taken)))
    arrival = taken + delay
    order = np.lexsort((taken, arrival))
    return [(float(arrival[i]), float(taken[i]), int(meter[i]), float(value[i])) for i in order]


def make_collection(db, bucket_minutes=None):
    """bucket_minutes=None keeps MongoDB's default. A number gives buckets that start on fixed times."""
    db.drop_collection("readings")
    options = {"timeField": "ts", "metaField": "m"}
    if bucket_minutes is None:
        options["granularity"] = "seconds"
    else:
        options["bucketMaxSpanSeconds"] = bucket_minutes * 60
        options["bucketRoundingSeconds"] = bucket_minutes * 60
    db.create_collection("readings", timeseries=options)
    return db.readings


def insert(col, rows):
    """Insert rows in the order given, 1,000 at a time."""
    for i in range(0, len(rows), BATCH):
        col.insert_many([{"ts": START + dt.timedelta(seconds=t), "m": m, "v": v}
                         for _, t, m, v in rows[i:i + BATCH]], ordered=False)


class Default:
    """Insert readings as they arrive."""
    def __init__(self, db, bucket_minutes=60):
        self.col = make_collection(db)

    def add(self, batch):
        insert(self.col, batch)

    def finish(self):
        pass


class HoldAll(Default):
    """Hold every reading for 60 minutes, then insert in time order."""
    def __init__(self, db, bucket_minutes=60):
        super().__init__(db)
        self.held = []

    def add(self, batch):
        self.held += batch
        now = batch[-1][0]
        ready = [r for r in self.held if r[1] + HOLD <= now]
        if len(ready) >= BATCH:
            self.held = [r for r in self.held if r[1] + HOLD > now]
            insert(self.col, sorted(ready, key=lambda r: r[1]))

    def finish(self):
        insert(self.col, sorted(self.held, key=lambda r: r[1]))
        self.held = []


class OldestFirst:
    """Insert on-time readings at once. Hold late readings and insert them every 60 minutes,
    one bucket period at a time, from the OLDEST period to the newest."""
    newest_first = False

    def __init__(self, db, bucket_minutes=60):
        self.col = make_collection(db, bucket_minutes)
        self.span = bucket_minutes * 60
        self.newest = {}            # newest bucket period seen for each meter
        self.late = []
        self.next_merge = HOLD

    def add(self, batch):
        on_time = []
        for row in batch:
            period, meter = int(row[1] // self.span), row[2]
            if period < self.newest.get(meter, -1):
                self.late.append(row)               # belongs to an older bucket
            else:
                self.newest[meter] = period
                on_time.append(row)
        if on_time:
            insert(self.col, on_time)
        if batch[-1][0] >= self.next_merge:
            self.finish()
            self.next_merge = batch[-1][0] + HOLD

    def finish(self):
        groups = {}
        for row in self.late:
            groups.setdefault(int(row[1] // self.span), []).append(row)
        for period in sorted(groups, reverse=self.newest_first):
            insert(self.col, sorted(groups[period], key=lambda r: (r[2], r[1])))
        self.late = []


class BAM(OldestFirst):
    """Proposed: the same, but from the NEWEST period to the oldest."""
    newest_first = True


METHODS = {"Default": Default, "Hold-all": HoldAll, "Oldest-first": OldestFirst, "BAM": BAM}
