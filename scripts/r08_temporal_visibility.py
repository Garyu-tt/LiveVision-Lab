"""R08: synthetic temporal identity / explicit visibility fixture, stdlib only.

Generate observations and truth separately; predictor reads observations only.
Score reads already written predictions; no threshold fitting.
"""
import argparse, hashlib, itertools, json, math, random
from pathlib import Path

CONFIG = dict(seed=8212026, sessions=12, frames=32, L1=1., L2=.7,
              q=.64, kx=.17, ky=-.11, scale=200., cx=640., cy=360.,
              geom_tol=.075, geom_margin=.02, motion_gate=.20,
              null_cost=1.8, ambiguity=.35, max_gap=6,
              cue_sigma=.22, cue_gate=.60, pixel_tol=5.)
SCENARIOS = ("clean", "clutter", "occlusion", "impostor",
             "cue_shift", "motion_jump")
MODES = ("geometry", "temporal", "temporal_cue")
C = CONFIG

def dump(path, obj):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x", encoding="utf-8") as f:
        json.dump(obj, f, separators=(",", ":"), allow_nan=False)
        f.write("\n")

def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))

def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def dist(a,b): return math.hypot(a[0]-b[0], a[1]-b[1])
def add(a,l,t): return (a[0]+l*math.cos(t), a[1]+l*math.sin(t))
def proj(a):
    x,y=a; d=1+C["kx"]*x+C["ky"]*y
    return (C["cx"]+C["scale"]*x/d,C["cy"]+C["scale"]*C["q"]*y/d)
def inv(a):
    x=(a[0]-C["cx"])/C["scale"]; y=(a[1]-C["cy"])/(C["scale"]*C["q"])
    d=1-C["kx"]*x-C["ky"]*y
    if d<=.1: raise ValueError("outside projection domain")
    return (x/d,y/d)

def generate():
    rng=random.Random(C["seed"])
    sessions=[]; truth=[]
    for scenario in SCENARIOS:
      for k in range(C["sessions"]):
        sid=f"{scenario}-{k:02d}"
        phase1,phase2=[rng.uniform(-math.pi,math.pi) for _ in range(2)]
        base1,base2=[rng.uniform(-math.pi,math.pi) for _ in range(2)]
        speed1,speed2=[rng.uniform(.08,.19) for _ in range(2)]
        frames=[]; labels=[]
        for t in range(C["frames"]):
            a=add((0,0),C["L1"],base1+.8*math.sin(phase1+speed1*t))
            jump=1.5 if scenario=="motion_jump" and t>=14 else 0
            b=add(a,C["L2"],base2+1.1*math.sin(phase2+speed2*t)+jump)
            hidden=(k%2) if scenario in ("occlusion","impostor") and 10<=t<21 else None
            candidates=[]
            def candidate(tag,pt,appearance):
                xy=proj(pt)
                candidates.append((tag,{"xy":[round(v+rng.gauss(0,1.3),5) for v in xy],
                                        "cue":round(appearance+rng.gauss(0,.15),5)}))
            for j,pt in enumerate((a,b)):
                if j!=hidden:
                    cue=(-.7,.7)[j]
                    if scenario=="cue_shift" and t>=12: cue=-cue
                    candidate(j,pt,cue)
            if t and scenario!="clean":
                for _ in range(3):
                    candidate(-1,(rng.uniform(-1.6,1.6),rng.uniform(-1.6,1.6)),rng.uniform(-1,1))
            if scenario=="impostor" and hidden is not None:
                # A physically plausible alternative for the missing point, including
                # a cue-matched decoy on alternate sessions; not a perfect detector.
                theta=base1+.8*math.sin(phase1+speed1*t)
                phi=base2+1.1*math.sin(phase2+speed2*t)
                pt=add((0,0),C["L1"],theta+.09) if hidden==0 else add(a,C["L2"],phi+.12)
                candidate(-1,pt,(-.7,.7)[hidden] if k%2 else (.7,-.7)[hidden])
            rng.shuffle(candidates)
            obs=[x[1] for x in candidates]
            ids=[next((i for i,x in enumerate(candidates) if x[0]==j),None) for j in (0,1)]
            frames.append(obs)
            labels.append({"ids":ids,"ideal":[proj(a),proj(b)]})
        sessions.append({"id":sid,"seed_ids":labels[0]["ids"],"frames":frames})
        truth.append({"id":sid,"frames":labels})
    return {"config":C,"sessions":sessions}, {"sessions":truth}

def geometry(obs):
    p=[inv(o["xy"]) for o in obs]; choices=[]
    for i,j in itertools.permutations(range(len(p)),2):
        e1=abs(math.hypot(*p[i])-C["L1"]); e2=abs(dist(p[i],p[j])-C["L2"])
        if max(e1,e2)<=C["geom_tol"]: choices.append((math.hypot(e1,e2),i,j))
    choices.sort()
    if not choices or (len(choices)>1 and choices[1][0]-choices[0][0]<C["geom_margin"]):
        return [None,None]
    return list(choices[0][1:])

def temporal(obs, tracks, t, cue):
    p=[inv(o["xy"]) for o in obs]
    opts=[]
    for j,tr in enumerate(tracks):
        dt=t-tr["t"]
        pred=tuple(tr["p"][k]+tr["v"][k]*min(dt,3) for k in (0,1))
        gate=C["motion_gate"]+.045*min(dt-1,5)
        row=[(None,C["null_cost"])]
        for i,pt in enumerate(p):
            if j==0 and abs(math.hypot(*pt)-C["L1"])>C["geom_tol"]: continue
            if dt>C["max_gap"] and not cue: continue
            d=dist(pred,pt)
            if d>gate and dt<=C["max_gap"]: continue
            if dt>C["max_gap"] and d>.7: continue
            cost=(d/(gate if dt<=C["max_gap"] else .7))**2
            if cue:
                dc=abs(obs[i]["cue"]-tr["cue"])
                if dc>C["cue_gate"]: continue
                cost+=.25*(dc/C["cue_sigma"])**2
            row.append((i,cost))
        opts.append(row)
    choices=[]
    for (i,c1),(j,c2) in itertools.product(*opts):
        if i is not None and i==j: continue
        if i is not None and j is not None:
            e=abs(dist(p[i],p[j])-C["L2"])
            if e>C["geom_tol"]: continue
            penalty=(e/C["geom_tol"])**2*.3
        else: penalty=0.
        choices.append((c1+c2+penalty,(i,j)))
    choices.sort(key=lambda x:x[0])
    best=choices[0]
    out=list(best[1])
    for j in (0,1):
        alt=min((cost for cost,ids in choices if ids[j]!=out[j]),default=math.inf)
        if alt-best[0]<C["ambiguity"]: out[j]=None
    # Update only directly accepted observations, never a hidden-state extrapolation.
    for j,i in enumerate(out):
        if i is None: continue
        tr=tracks[j]; dt=t-tr["t"]
        velocity=tuple((p[i][k]-tr["p"][k])/dt for k in (0,1))
        tr.update(p=p[i],v=velocity,t=t)
    return out

def predict(data):
    if data["config"]!=C: raise ValueError("config mismatch")
    sessions=[]
    for s in data["sessions"]:
        first=s["frames"][0]; seed=s["seed_ids"]
        state=[{"p":inv(first[i]["xy"]),"v":(0,0),"t":0,"cue":first[i]["cue"]} for i in seed]
        states={m:[dict(tr) for tr in state] for m in MODES[1:]}
        rows=[]
        for t,obs in enumerate(s["frames"][1:],1):
            rows.append({"geometry":geometry(obs),
                         "temporal":temporal(obs,states["temporal"],t,False),
                         "temporal_cue":temporal(obs,states["temporal_cue"],t,True)})
        sessions.append({"id":s["id"],"frames":rows})
    return sessions

def score(data, truth, pred):
    summary={}
    if not len(data["sessions"])==len(truth["sessions"])==len(pred): raise ValueError("length mismatch")
    for s,g,p in zip(data["sessions"],truth["sessions"],pred):
        if not s["id"]==g["id"]==p["id"]: raise ValueError("session mismatch")
        if not len(s["frames"])==len(g["frames"])==len(p["frames"])+1: raise ValueError("frame mismatch")
        scenario=s["id"].rsplit("-",1)[0]
        for obs,labels,choices in zip(s["frames"][1:],g["frames"][1:],p["frames"]):
            for m,ids in choices.items():
                o=summary.setdefault(scenario,{}).setdefault(m,dict(visible=0,visible_correct=0,visible_wrong=0,visible_abstain=0,hidden=0,hidden_false_visible=0,hidden_abstain=0))
                for j,i in enumerate(ids):
                    target=labels["ids"][j]
                    if target is None:
                        o["hidden"]+=1
                        o["hidden_abstain" if i is None else "hidden_false_visible"]+=1
                    else:
                        o["visible"]+=1
                        key="visible_abstain" if i is None else ("visible_correct" if i==target and dist(obs[i]["xy"],labels["ideal"][j])<=C["pixel_tol"] else "visible_wrong")
                        o[key]+=1
    return summary

def guards():
    assert dist(inv(proj((.3,-.4))),(.3,-.4))<1e-10
    assert geometry([])==[None,None]
    assert geometry([{"xy":proj((1,0))},{"xy":proj((1.7,0))}])==[0,1]
    obs=[{"xy":proj((1,0)),"cue":-.7},{"xy":proj((1.7,0)),"cue":.7}]
    state=[{"p":inv(o["xy"]),"v":(0,0),"t":0,"cue":o["cue"]} for o in obs]
    assert temporal([],state,1,True)==[None,None] and all(x["t"]==0 for x in state)
    assert temporal(obs,state,1,True)==[0,1]
    # Two exactly identical candidate measurements: no identity tie-break by index.
    state=[{"p":inv(o["xy"]),"v":(0,0),"t":0,"cue":o["cue"]} for o in obs]
    assert temporal([obs[0],dict(obs[0]),obs[1]],state,1,True)==[None,2]
    return 6

def main():
    p=argparse.ArgumentParser()
    p.add_argument("mode",choices=("generate","predict","score"))
    p.add_argument("outdir",type=Path)
    a=p.parse_args(); d=a.outdir
    paths={k:d/(k+".json") for k in ("observations","truth","predictions","score")}
    if a.mode=="generate":
        obs,truth=generate(); dump(paths["observations"],obs); dump(paths["truth"],truth)
        print(json.dumps({"sessions":len(obs["sessions"]),"guards":guards(),"observation_sha256":digest(paths["observations"]),"truth_sha256":digest(paths["truth"])}))
    elif a.mode=="predict":
        rows=predict(load(paths["observations"]))
        dump(paths["predictions"],{"observations_sha256":digest(paths["observations"]),"sessions":rows})
        print(json.dumps({"prediction_sha256":digest(paths["predictions"]),"sessions":len(rows)}))
    else:
        pred=load(paths["predictions"])
        if pred["observations_sha256"]!=digest(paths["observations"]): raise ValueError("observation commitment mismatch")
        result={"scope":"synthetic development only","prediction_sha256":digest(paths["predictions"]),
                "truth_sha256":digest(paths["truth"]),"guards":guards(),
                "summary":score(load(paths["observations"]),load(paths["truth"]),pred["sessions"])}
        dump(paths["score"],result); print(json.dumps(result))
if __name__=="__main__": main()
