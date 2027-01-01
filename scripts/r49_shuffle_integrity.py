#!/usr/bin/env python3
"""Deterministic label-blind frame derangement integrity qualification."""
import argparse, hashlib, json, random
from collections import Counter
def digest(value): return hashlib.sha256(value.encode("utf-8")).hexdigest()
def derangement(n, seed):
    if n < 2: raise ValueError("at least two frames are required")
    rng=random.Random(seed); indices=list(range(n))
    for attempt in range(100000):
        p=indices.copy(); rng.shuffle(p)
        if all(p[i]!=i for i in range(n)): return p,attempt+1
    raise RuntimeError("derangement rejection limit exceeded")
def qualify(frame_hashes,seed,fps_num=30,fps_den=1):
    n=len(frame_hashes); p,attempts=derangement(n,seed)
    before,after=Counter(frame_hashes),Counter(frame_hashes[i] for i in p)
    timestamps=[(i*fps_den,fps_num) for i in range(n)]
    assert before==after and all(p[i]!=i for i in range(n))
    assert len(timestamps)==n and all(timestamps[i][0]<timestamps[i+1][0] for i in range(n-1))
    return {"n":n,"seed":seed,"permutation":p,"attempts":attempts,
      "multiset_sha256":digest(json.dumps(sorted(before.items()),separators=(",",":"))),
      "input_frame_count":n,"output_frame_count":n,"fixed_positions":0,
      "timestamps_policy":"new monotonic slot timestamps; source PTS discarded",
      "fps_num":fps_num,"fps_den":fps_den,"status":"PASS"}
def self_test():
    cases=0
    for n in range(2,257):
        hs=[hashlib.sha256(("frame-%d"%(i%7)).encode()).hexdigest() for i in range(n)]
        for seed in (0,1,42,20270101):
            a=qualify(hs,seed); assert a==qualify(hs,seed) and a["fixed_positions"]==0; cases+=1
    try: qualify(["only"],1)
    except ValueError: pass
    else: raise AssertionError("single-frame input was not rejected")
    return {"cases":cases,"n_range":[2,256],"seeds_per_n":4,"single_frame_guard":"PASS","result":"PASS"}
def main():
    ap=argparse.ArgumentParser(); ap.add_argument("--self-test",action="store_true")
    ap.add_argument("--n",type=int,default=16); ap.add_argument("--seed",type=int,default=20270101); a=ap.parse_args()
    if a.self_test: print(json.dumps(self_test(),sort_keys=True))
    else:
        hs=[hashlib.sha256(("frame-%d"%i).encode()).hexdigest() for i in range(a.n)]
        print(json.dumps(qualify(hs,a.seed),sort_keys=True))
if __name__=="__main__": main()
