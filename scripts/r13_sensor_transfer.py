"""R13 frozen R02 on independent instrument-derived traces (not video).
Source: Xu et al., Damped_Pendulum_Dataset, Apache-2.0, pinned cbf82673641ecd65e902ad5c38a048387649a2a0.
Hypothesis: R02 transfers to rotary sensor traces across damping regimes.
Exclude len1_cond1_1 (parser inspection), include every other declared combination.
Six seconds from first sample, time and angle only; no peak/velocity/length inputs.
No changes to R02. Report all-trial, balanced, majority, per-damping and length error;
no IID inference, no claim of independent blinding or human comparison.
"""
import argparse, csv, hashlib, json, secrets, shutil
from pathlib import Path
import numpy as np
from scripts.pendulum_preflight import estimate, CONFIG, digest

REV = "cbf82673641ecd65e902ad5c38a048387649a2a0"
LENGTHS = [0.236, 0.330, 0.426, 0.518, 0.607]
def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()
def save(p, data):
    with p.open("x", encoding="utf-8") as f:
        json.dump(data, f, indent=2, allow_nan=False)
        f.write("\n")
def prepare(source, root):
    root.mkdir()
    specs = [(l,c,r) for l in range(1,6) for c in range(1,4) for r in range(1,4) if (l,c,r)!=(1,1,1)]
    secrets.SystemRandom().shuffle(specs)
    obs, truth = [], []
    for l,c,r in specs:
        name = f"len{l}_cond{c}_{r}.csv"
        src = source/"cleaned_data"/name
        tid = secrets.token_hex(16)
        target = root/(tid+".csv")
        shutil.copyfile(src,target)
        h = sha(src)
        if sha(target)!=h: raise ValueError("copy integrity")
        obs.append(dict(trial_id=tid,sha256=h))
        truth.append(dict(trial_id=tid,sha256=h,length_m=LENGTHS[l-1],damping=c,repeat=r,source_name=name))
    save(root/"observations.json",obs)
    save(root/"truth.json",truth)
def predict(root, output):
    rows = []
    for item in json.loads((root/"observations.json").read_text()):
        p = root/(item["trial_id"]+".csv")
        row = dict(item)
        try:
            if sha(p)!=item["sha256"]: raise ValueError("integrity")
            with p.open(newline="",encoding="utf-8-sig") as f:
                reader=csv.DictReader(f)
                if reader.fieldnames != ["time","angle","angular_velocity","is_peak"]: raise ValueError("header")
                a=np.array([(float(r["time"]),float(r["angle"])) for r in reader])
            if a.ndim!=2 or a.shape[1]!=2 or not np.isfinite(a).all() or np.any(np.diff(a[:,0])<=0): raise ValueError("invalid input")
            t,x=a.T
            keep=t-t[0]<=6.0
            row.update(n_samples=int(keep.sum()),**estimate(t[keep],x[keep]))
        except (OSError,ValueError,IndexError) as e:
            row.update(decision=None,reason="parse_or_integrity_failure")
        rows.append(row)
    result=dict(source_revision=REV,config=CONFIG,estimator_sha256=sha(Path(__file__).with_name("pendulum_preflight.py")),adapter_sha256=sha(Path(__file__)),manifest_sha256=sha(root/"observations.json"),predictions_sha256=digest(rows),predictions=rows)
    save(output,result)
    print("predictions",len(rows),result["predictions_sha256"])
def score(root, prediction, output):
    p=json.loads(prediction.read_text())
    rows=p["predictions"]
    if digest(rows)!=p["predictions_sha256"]: raise ValueError("prediction commitment")
    truths=json.loads((root/"truth.json").read_text())
    by_id={r["trial_id"]:r for r in truths}
    if len(by_id)!=len(truths) or len({r["trial_id"] for r in rows})!=len(rows) or set(by_id)!={r["trial_id"] for r in rows}: raise ValueError("id mismatch")
    scored=[]
    for r in rows:
        t=by_id[r["trial_id"]]
        if t["sha256"]!=r["sha256"]: raise ValueError("hash mismatch")
        label=int(t["length_m"]>CONFIG["length_boundary_m"])
        decision=r["decision"]
        scored.append({**r,**t,"label":label,"outcome":"abstain" if decision is None else "correct" if decision==label else "wrong","absolute_error_m":abs(r["length_estimate_m"]-t["length_m"]) if "length_estimate_m" in r else None})
    def summarize(rs):
        n=len(rs); c=sum(r["outcome"]=="correct" for r in rs); w=sum(r["outcome"]=="wrong" for r in rs)
        es=[r["absolute_error_m"] for r in rs if r["decision"] is not None and r["absolute_error_m"] is not None]
        return dict(n=n,correct=c,wrong=w,abstained=n-c-w,accuracy=c/n,coverage=(c+w)/n,median_accepted_abs_error_m=float(np.median(es)) if es else None)
    short,long=[summarize([r for r in scored if r["label"]==y]) for y in (0,1)]
    summary={**summarize(scored),"short":short,"long":long,"balanced_accuracy":(short["accuracy"]+long["accuracy"])/2,"majority_accuracy":max(short["n"],long["n"])/len(scored),"uniform_expected_accuracy":0.5,"by_damping":{str(c):summarize([r for r in scored if r["damping"]==c]) for c in (1,2,3)},"by_length":{str(l):summarize([r for r in scored if r["length_m"]==l]) for l in LENGTHS}}
    save(output,dict(scope="exploratory sensor-trace transfer; no raw pixels or human result",prediction_digest=p["predictions_sha256"],summary=summary,records=scored))
    print(json.dumps(summary))
if __name__=="__main__":
    a=argparse.ArgumentParser()
    a.add_argument("mode",choices=["prepare","predict","score"])
    a.add_argument("root",type=Path)
    a.add_argument("other",type=Path)
    a.add_argument("--prediction",type=Path)
    x=a.parse_args()
    if x.mode=="prepare": prepare(x.other,x.root)
    elif x.mode=="predict": predict(x.root,x.other)
    else: score(x.root,x.prediction,x.other)
