"""Build reproducible point-in-time training data from versioned invoice signals."""
import argparse
from collections import Counter, defaultdict
import csv
from dataclasses import dataclass, fields
import hashlib
import json
import math
from pathlib import Path
import random
import sqlite3
import time

@dataclass(frozen=True)
class Event:
    event_id: str
    vendor: str
    effective: int
    available: int
    revision: int
    value: int | None  # NULL is an explicit tombstone.

@dataclass(frozen=True)
class Observation:
    observation_id: str
    vendor: str
    cutoff: int
    label_available: int
    label: int

class Replay:
    def __init__(self, db):
        self.db = sqlite3.connect(db)
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS events (
          event_id TEXT PRIMARY KEY NOT NULL, vendor TEXT NOT NULL,
          effective INTEGER NOT NULL, available INTEGER NOT NULL,
          revision INTEGER NOT NULL, value INTEGER CHECK(value IN (0,1)),
          UNIQUE(vendor,effective,available,revision));
        CREATE INDEX IF NOT EXISTS replay_index ON events
          (vendor, effective DESC, available DESC, revision DESC);
        """)

    def ingest(self, events):
        with self.db:
            for e in events:
                row = tuple(vars(e).values())
                if not e.event_id or not e.vendor or e.revision < 1:
                    raise ValueError("Nonempty identities and positive revision required")
                old = self.db.execute("SELECT * FROM events WHERE event_id=?", (e.event_id,)).fetchone()
                if old is not None:
                    if old != row:
                        raise ValueError("Event ID reused with different payload")
                else:
                    self.db.execute("INSERT INTO events VALUES (?,?,?,?,?,?)", row)

    def build(self, observations, ttl, naive=False):
        if ttl < 0:
            raise ValueError("TTL must be nonnegative")
        gate = "" if naive else " AND available<=?"
        sql = ("SELECT * FROM events WHERE vendor=? AND effective BETWEEN ? AND ?" + gate +
               " ORDER BY effective DESC, available DESC, revision DESC LIMIT 1")
        with self.db:
            self.db.execute("BEGIN")
            for o in observations:
                values = (o.vendor, o.cutoff - ttl, o.cutoff)
                yield o, self.db.execute(sql, values if naive else values + (o.cutoff,)).fetchone()

    def close(self):
        self.db.close()

def read_csv(path, cls):
    cols = {f.name for f in fields(cls)}
    with path.open(newline="") as f:
        reader = csv.DictReader(f)
        if len(reader.fieldnames or []) != len(cols) or set(reader.fieldnames or []) != cols:
            raise ValueError(f"Unexpected columns in {path.name}")
        rows = []
        for r in reader:
            for k in cols - {"event_id", "observation_id", "vendor"}:
                r[k] = None if k == "value" and r[k] == "" else int(r[k])
            rows.append(cls(**r))
    if cls is Observation:
        if any(not o.observation_id or not o.vendor or o.label not in (0,1)
               or o.label_available <= o.cutoff for o in rows):
            raise ValueError("Observation IDs, binary labels and later label times required")
        if len({o.observation_id for o in rows}) != len(rows):
            raise ValueError("Duplicate observation ID")
    return rows

def write_csv(path, columns, rows):
    with path.open("w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(columns)
        w.writerows(rows)

def generator(vendors, days, seed):
    if vendors < 1 or days < 1:
        raise ValueError("vendors and days must be positive")
    rng = random.Random(seed)
    events, obs = [], []
    for v in range(vendors):
        for d in range(days):
            vendor, cutoff = str(v), d * 10 + 5
            y = int(rng.random() < 0.30)
            early = y if rng.random() < 0.87 else 1 - y
            a = cutoff - 2 + rng.randrange(7)
            eid = f"{v}:{d}"
            events.append(Event(eid + ":1", vendor, cutoff - 2, a, 1, early))
            if rng.random() < .80:
                events.append(Event(eid + ":2", vendor, cutoff - 2, cutoff + 8, 2,
                                    None if rng.random() < 0.02 else y))
            obs.append(Observation(eid, vendor, cutoff, cutoff + 10, y))
    return events, sorted(obs, key=lambda o: (o.cutoff, o.observation_id))

def demo_csv(dst, vendors, days, seed):
    dst.mkdir(parents=True, exist_ok=True)
    ev, ob = generator(vendors, days, seed)
    for filename, cls, rows in (("events.csv", Event, ev),("observations.csv", Observation, ob)):
        write_csv(dst / filename, [f.name for f in fields(cls)], (vars(r).values() for r in rows))

def oracle(events, observations, ttl):
    grouped = defaultdict(list)
    for e in events:
        grouped[e.vendor].append(e)
    return [max((e for e in grouped[o.vendor]
                 if o.cutoff - ttl <= e.effective <= o.cutoff and e.available <= o.cutoff),
                key=lambda e:(e.effective,e.available,e.revision), default=None) for o in observations]

def token(e):
    return "missing" if e is None else "deleted" if e[-1] is None else str(e[-1])

def evaluate(pairs, split):
    # Laplace-smoothed categorical classifier, frozen at the holdout boundary.
    train = [(o,e) for o,e in pairs if o.cutoff < split and o.label_available <= split]
    test = [(o,e) for o,e in pairs if o.cutoff >= split]
    if not train or not test:
        raise ValueError("Both mature training rows and holdout rows required")
    count = Counter((token(e),o.label) for o,e in train)
    prior = (1 + sum(o.label for o,e in train)) / (2 + len(train))
    labels, probs = [], []
    for o,e in test:
        x = token(e); zeros, ones = count[x,0], count[x,1]
        probs.append((ones+1)/(ones+zeros+2) if ones+zeros else prior)
        labels.append(o.label)
    preds = [int(p>=.5) for p in probs]
    return {"train":len(train),"holdout":len(test),
            "accuracy":sum(a==b for a,b in zip(labels,preds))/len(test),
            "log_loss":-sum(math.log(p if y else 1-p) for y,p in zip(labels,probs))/len(test),
            "majority_accuracy":sum(y==int(prior>=.5) for y in labels)/len(test),
            "prior_log_loss":-sum(math.log(prior if y else 1-prior) for y in labels)/len(test)}

def benchmark(vendors,days,seed,ttl):
    events, obs = generator(vendors,days,seed)
    db = Replay(":memory:")
    try:
        db.ingest(events)
        t = time.perf_counter(); safe = list(db.build(obs,ttl)); safe_s = time.perf_counter()-t
        t = time.perf_counter(); naive = list(db.build(obs,ttl,True)); naive_s = time.perf_counter()-t
        oracle_rows = oracle(events,obs,ttl)
        assert [r[0] if r else None for _,r in safe] == [r.event_id if r else None for r in oracle_rows]
        split = obs[int(len(obs)*0.7)].cutoff
        return {"seed":seed,"observations":len(obs),"versions":len(events),
                "python_sqlite":sqlite3.sqlite_version,"oracle_matches":len(obs),
                "changed_selections":sum(a!=b for (_,a),(_,b) in zip(safe,naive)),
                "safe_unavailable":sum(r is not None and r[3]>o.cutoff for o,r in safe),
                "naive_unavailable":sum(r is not None and r[3]>o.cutoff for o,r in naive),
                "safe_seconds":safe_s,"naive_seconds":naive_s,"holdout_cutoff":split,
                "safe":evaluate(safe,split),"retrospective_invalid":evaluate(naive,split)}
    finally:
        db.close()

def build_files(inputs, out, ttl):
    if inputs.resolve() == out.resolve():
        raise ValueError("Input and output directories must be distinct")
    out.mkdir(parents=True, exist_ok=True)
    events, obs = [read_csv(inputs/n,c) for n,c in
                   (("events.csv",Event),("observations.csv",Observation))]
    obs.sort(key=lambda row: (row.cutoff,row.observation_id))
    db = Replay(":memory:")
    target = out/"features.csv"
    try:
        db.ingest(events)
        write_csv(target, ["observation_id","vendor","cutoff","state","feature",
                           "source_event_id","effective","available","revision"],
                  ((o.observation_id,o.vendor,o.cutoff,
                    "missing" if e is None else "deleted" if e[-1] is None else "present",
                    e[-1] if e else None, e[0] if e else None,
                    *(e[2:5] if e else (None,None,None))) for o,e in db.build(obs,ttl)))
        sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
        (out/"manifest.json").write_text(json.dumps({
            "ttl":ttl,"rows":len(obs),"sha256":{"events":sha(inputs/"events.csv"),
            "observations":sha(inputs/"observations.csv"),"features":sha(target)}},indent=2)+"\n")
    finally:
        db.close()

def main():
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest="run",required=True)
    for name in ("generate","benchmark"):
        q=sub.add_parser(name); q.add_argument("--vendors",type=int,default=500)
        q.add_argument("--days",type=int,default=40); q.add_argument("--seed",type=int,default=41)
        if name=="generate":q.add_argument("out",type=Path)
        else:q.add_argument("--config",type=Path,default=Path(__file__).with_name("config.json"))
    q=sub.add_parser("build")
    for k in ("inputs","out"):q.add_argument(k,type=Path)
    q.add_argument("--config",type=Path,default=Path(__file__).with_name("config.json"))
    a=p.parse_args()
    if a.run == "generate": demo_csv(a.out,a.vendors,a.days,a.seed); return
    ttl=json.loads(a.config.read_text())["ttl_ticks"]
    if a.run=="build": build_files(a.inputs,a.out,ttl)
    else: print(json.dumps(benchmark(a.vendors,a.days,a.seed,ttl),indent=2))

if __name__=="__main__": main()
