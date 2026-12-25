"""R24: retrospective R23 candidate geometry audit; uses spent annotations.
Oracle distances are lower bounds, never predictions. No sensor/July data.
"""
import argparse, hashlib, json, math, statistics
from pathlib import Path

H=(412,258)
TOL=10
ANGLES=range(-180,-59)
LENGTHS=range(45,151)
GRID=[(a,l,round(H[0]+l*math.cos(math.radians(a))),
             round(H[1]+l*math.sin(math.radians(a))))
      for a in ANGLES for l in LENGTHS]

def nearest(grid, target):
    return min(math.hypot(x-target[0],y-target[1]) for a,l,x,y in grid)

def analyze(candidate,target):
    # Quantized endpoint may correspond to multiple original grid cells.
    matches=[(a,l) for a,l,x,y in GRID if (x,y)==tuple(candidate)]
    if not matches:
        raise ValueError(f"off-grid candidate: {candidate}")
    aa={a for a,l in matches}
    ll={l for a,l in matches}
    return {
        "candidate_error":math.dist(candidate,target),
        "radius_oracle_error":nearest((g for g in GRID if g[0] in aa),target),
        "angle_oracle_error":nearest((g for g in GRID if g[1] in ll),target),
        "full_grid_oracle_error":nearest(GRID,target),
        "compatible_angles":sorted(aa),"compatible_radii":sorted(ll),
    }

def check():
    a=analyze((412,213),(412,158))
    assert a["candidate_error"]==55 and a["radius_oracle_error"]==0
    assert a["angle_oracle_error"]>=54 and a["full_grid_oracle_error"]==0
    b=analyze((367,258),(412,213))
    assert b["angle_oracle_error"]==0 and b["radius_oracle_error"]>=63
    assert analyze((412,213),(500,300))["full_grid_oracle_error"]>TOL
    try: analyze((0,0),(412,213))
    except ValueError: pass
    else: raise AssertionError("off grid")

def main(pred,ref):
    check()
    pp=json.loads(pred.read_text())
    rr=json.loads(ref.read_text())
    if rr["tolerance_px"]!=TOL: raise ValueError("unexpected tolerance")
    rows={r["frame"]:r for r in pp["rows"]}
    assert len(rows)==len(pp["rows"])==124
    result=[]
    for r in rr["rows"][1:]:
        c=rows[r["frame"]]["edge"]["candidate"]
        d=analyze(c,(r["x"],r["y"]))
        result.append({"frame":r["frame"],**d})
    metrics={}
    for k in ("candidate_error","radius_oracle_error","angle_oracle_error","full_grid_oracle_error"):
        v=[r[k] for r in result]
        metrics[k]={"within_10px":sum(x<=TOL for x in v),"median_px":round(statistics.median(v),3),"max_px":round(max(v),3)}
    return {"scope":"retrospective oracle audit, not model predictions",
            "checks_passed":4,
            "input_sha256":{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in (pred,ref)},
            "n":len(result),"metrics":metrics,"rows":result}

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("pred",type=Path);p.add_argument("ref",type=Path);p.add_argument("out",type=Path)
    a=p.parse_args()
    with a.out.open("x",encoding="utf-8") as f:
        json.dump(main(a.pred,a.ref),f,indent=2,allow_nan=False);f.write("\n")
