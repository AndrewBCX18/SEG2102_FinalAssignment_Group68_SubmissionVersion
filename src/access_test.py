"""Checks a write-only user and a read-only user. Needs mongod started with --auth on port 27100."""
import csv, sys
from pymongo import MongoClient
from pymongo.errors import OperationFailure
from methods import START, make_collection
HOST = "127.0.0.1:27100"
if len(sys.argv) > 1:                                       # python access_test.py setup
    MongoClient(HOST).admin.command("createUser", "admin", pwd="lab-admin", roles=["root"]); sys.exit()
db = MongoClient(f"mongodb://admin:lab-admin@{HOST}").meters
make_collection(db, 60).insert_one({"ts": START, "m": 1, "v": 1.0})
for name, action in (("writer", "insert"), ("reader", "find")):
    for command in ("dropUser", "dropRole"):
        try: db.command(command, name)
        except OperationFailure: pass
    db.command("createRole", name, roles=[], privileges=[{"resource": {"db": "meters", "collection": "readings"}, "actions": [action]}])
    db.command("createUser", name, pwd="lab-" + name, roles=[name])
tests = {"insert": lambda d: d.readings.insert_one({"ts": START, "m": 2, "v": 1.0}), "read": lambda d: d.readings.find_one(),
         "delete": lambda d: d.readings.delete_many({"m": 1}), "drop": lambda d: d.readings.drop()}
allowed = {"writer": "insert", "reader": "read", "no login": None}
rows = []
for user in allowed:
    login = "" if user == "no login" else f"{user}:lab-{user}@"
    d = MongoClient(f"mongodb://{login}{HOST}/" + ("" if user == "no login" else "meters")).meters
    for name, test in tests.items():
        try: test(d); result = "allowed"
        except OperationFailure: result = "denied"
        rows.append(dict(user=user, operation=name, expected="allowed" if allowed[user] == name else "denied", result=result))
with open("../results/access.csv", "w", newline="") as f:
    w = csv.DictWriter(f, rows[0]); w.writeheader(); w.writerows(rows)
print(sum(r["expected"] == r["result"] for r in rows), "of", len(rows), "as expected")
