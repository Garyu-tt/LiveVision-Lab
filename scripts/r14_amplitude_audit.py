"""R14 exploratory mechanism audit on spent R13 traces, not confirmation.
Use rising zero crossings and local peak-to-peak amplitude; compare identical
period estimates with/without exact conservative simple-pendulum correction.
No fit to nominal lengths; no runtime promotion or new physical claim.
"""
import argparse, csv, hashlib, json, math
from pathlib import Path
import numpy as np
from scripts.pendulum_preflight import digest

def factor(a):
    # T/T_small = 2K(sin(a/2))/pi = reciprocal AGM(1,cos(a/2)).
    if not 0 <= a < math.pi:
        raise ValueError("amplitude")
    x,y=1.,math.cos(a/2)
    for _ in range(30):
        x,y=(x+y)/2,math.sqrt(x*y)
    return 1/x

def analyze(t,x):
    t,x=np.asarray(t),np.asarray(x)
    if len(t)<20 or not np.isfinite(t).all() or not np.isfinite(x).all() or np.any(np.diff(t)<=0):
        raise ValueError("invalid input")
    t=t-t[0]; x=x[t<=6]; t=t[t<=6]
    i=np.flatnonzero((x[:-1]<0)&(x[1:]>=0))
    crossings=t[i]-x[i]*(t[i+1]-t[i])/(x[i+1]-x[i])
    cycles=[]
    for j in range(len(i)-1):
        p=float(crossings[j+1]-crossings[j])
        segment=x[i[j]+1:i[j+1]+1]
        if not len(segment): continue
        a=float((segment.max()-segment.min())/2)
        if not (0.5<=p<=2 and 0.05<=a<math.pi/2): continue
        f=factor(a)
        l=9.799*(p/(2*math.pi))**2
        cycles.append(dict(period_s=p,amplitude_rad=a,factor=f,linear_m=l,corrected_m=l/f**2))
    if len(cycles)<2: return dict(cycles=cycles,reason="fewer_than_two_valid_cycles")
    return dict(cycles=cycles,linear_m=float(np.median([r["linear_m"] for r in cycles])),corrected_m=float(np.median([r["corrected_m"] for r in cycles])),reason="accepted")

def save(p,obj):
    with p.open("x",encoding="utf-8") as f: json.dump(obj,f,indent=2,allow_nan=False); f.write("\n")

def predict(root,out):
    assert factor(0)==1
    assert 1.07<factor(math.pi/3)<1.08
    assert factor(0.5)<factor(1)
    t=np.arange(601)/100; x=np.sin(2*np.pi*t)
    a=analyze(t,x)
    assert abs(a["linear_m"]-9.799/(2*math.pi)**2)<1e-10
    assert a["corrected_m"]<a["linear_m"]
    rows=[]
    for item in json.loads((root/"observations.json").read_text()):
        p=root/(item["trial_id"]+".csv")
        if hashlib.sha256(p.read_bytes()).hexdigest()!=item["sha256"]: raise ValueError("hash")
        with p.open(newline="",encoding="utf-8-sig") as f:
            a=np.array([(float(r["time"]),float(r["angle"])) for r in csv.DictReader(f)])
        rows.append(dict(**item,**analyze(*a.T)))
    save(out,dict(scope="spent R13 mechanism audit",code_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),predictions_sha256=digest(rows),records=rows))

def score(root,pred,out):
    p=json.loads(pred.read_text()); rows=p["records"]
    if digest(rows)!=p["predictions_sha256"]: raise ValueError("commitment")
    truth={r["trial_id"]:r for r in json.loads((root/"truth.json").read_text())}
    if set(truth)!={r["trial_id"] for r in rows} or len(rows)!=len(truth): raise ValueError("id")
    scored=[]
    for r in rows:
        t=truth[r["trial_id"]]
        if r["sha256"]!=t["sha256"]: raise ValueError("hash")
        s=dict(trial_id=r["trial_id"],length_m=t["length_m"],damping=t["damping"],reason=r["reason"])
        if r["reason"]=="accepted":
            s.update(linear_error_m=r["linear_m"]-t["length_m"],corrected_error_m=r["corrected_m"]-t["length_m"])
        scored.append(s)
    def summary(rs):
        a=[r for r in rs if r["reason"]=="accepted"]
        z={"n":len(rs),"accepted":len(a)}
        if not a: return z
        for k in ("linear","corrected"):
            e=np.array([r[k+"_error_m"] for r in a])
            z[k]=dict(median_signed_mm=float(np.median(e)*1000),median_absolute_mm=float(np.median(abs(e))*1000),positive=int((e>0).sum()))
        z["improved"]=sum(abs(r["corrected_error_m"])<abs(r["linear_error_m"]) for r in a)
        return z
    obj=dict(predictions_sha256=p["predictions_sha256"],summary=summary(scored),by_damping={str(c):summary([r for r in scored if r["damping"]==c]) for c in (1,2,3)},records=scored)
    save(out,obj); print(json.dumps({k:v for k,v in obj.items() if k!="records"}))

if __name__=="__main__":
    a=argparse.ArgumentParser(); a.add_argument("mode",choices=["predict","score"]); a.add_argument("root",type=Path); a.add_argument("out",type=Path); a.add_argument("--prediction",type=Path); x=a.parse_args()
    if x.mode=="predict": predict(x.root,x.out)
    else: score(x.root,x.prediction,x.out)
