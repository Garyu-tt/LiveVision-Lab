"""R20: metadata-only RBO grouping audit; no sensor values or images read.
Usage: python r20_rbo_groups.py index.csv
Source: Zenodo 1036660, CC BY 4.0, Martin-Martin et al.
"""
import csv, hashlib, json, sys
from pathlib import Path
from collections import Counter, defaultdict
from datetime import date

SPENT = {"laptop07", "laptop13", "laptop04"}
DATE = "recording date(marker set id)"
EXPECTED_MD5 = "dbfe883bf2e1ee9ade51dbd736ac5713"

def main(path):
    raw = Path(path).read_bytes()
    if hashlib.md5(raw).hexdigest() != EXPECTED_MD5:
        raise ValueError("unexpected source index")
    rows = list(csv.DictReader(raw.decode("utf-8-sig").splitlines()))
    ids = [r["Name"].strip() for r in rows]
    if len(set(ids)) != len(ids) or not SPENT.issubset(ids):
        raise ValueError("duplicate or missing recording ID")
    def group(r):
        value = r[DATE].strip()
        try:
            return date.fromisoformat(value).isoformat()
        except ValueError:
            return None
    used = {group(r) for r in rows if r["Name"].strip() in SPENT}
    if None in used:
        raise ValueError("spent date unknown")
    by_object = defaultdict(list)
    for r in rows:
        by_object[r["Object"].strip()].append(r)
    groups = {}
    for obj, rr in sorted(by_object.items()):
        dates = Counter(group(r) or "UNKNOWN" for r in rr)
        candidates = defaultdict(list)
        for r in rr:
            d = group(r)
            if d is not None and d not in used:
                candidates[d].append(r["Name"].strip())
        # Fixed outcome-independent ranking, one candidate per date per object.
        selected = {d:min(names,key=lambda n:hashlib.sha256(("LV-R20/"+n).encode()).hexdigest())
                    for d,names in sorted(candidates.items())}
        groups[obj] = {"n":len(rr), "date_counts":dict(sorted(dates.items())),
                       "outside_spent_dates":sum(map(len,candidates.values())),
                       "one_candidate_per_date":selected}
    return {"scope":"catalog metadata only; dates are grouping proxies, not verified independent sessions",
            "source_sha256":hashlib.sha256(raw).hexdigest(),"source_md5":EXPECTED_MD5,
            "n":len(rows),"spent_recording_dates":{r["Name"].strip():group(r) for r in rows if r["Name"].strip() in SPENT},
            "n_known_dates":len({group(r) for r in rows}-{None}),
            "unknown_date_rows":sum(group(r) is None for r in rows),
            "objects":groups}

if __name__=="__main__":
    print(json.dumps(main(sys.argv[1]),indent=2,sort_keys=True))
