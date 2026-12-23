"""R16 engineering-only clock alignment qualification. No physical data.
Only independently identified timing anchors, never motion outcomes, may fit mapping.
"""
import argparse, hashlib, json, math, random, statistics
from pathlib import Path

TOL_S = 0.015
MAX_DRIFT = 0.01
MIN_SPAN_S = 4.0
def digest(obj):
    return hashlib.sha256(json.dumps(obj,sort_keys=True,separators=(",",":"),allow_nan=False).encode()).hexdigest()

def map_clock(fit, check, query):
    def reject(reason): return {"accepted":False,"reason":reason}
    if len(fit)<2 or len(check)<2: return reject("insufficient_independent_anchors")
    pairs=fit+check
    if not all(len(p)==2 and all(math.isfinite(x) for x in p) for p in pairs) or not all(math.isfinite(x) for x in query):
        return reject("nonfinite")
    ordered=sorted(pairs)
    if any(v2<=v1 or s2<=s1 for (v1,s1),(v2,s2) in zip(ordered,ordered[1:])):
        return reject("nonmonotone_or_duplicate")
    x=[p[0] for p in fit]; y=[p[1] for p in fit]
    lo,hi=min(x),max(x)
    if hi-lo<MIN_SPAN_S: return reject("short_anchor_span")
    if any(not lo<=v<=hi for v in query) or any(not lo<v<hi for v,_ in check):
        return reject("extrapolation_or_unbracketed_check")
    xm,ym=statistics.mean(x),statistics.mean(y)
    slope=sum((v-xm)*(s-ym) for v,s in fit)/sum((v-xm)**2 for v in x)
    offset=ym-slope*xm
    if abs(slope-1)>MAX_DRIFT: return reject("clock_rate_out_of_bounds")
    residual_fit=max(abs(s-(offset+slope*v)) for v,s in fit)
    residual_check=max(abs(s-(offset+slope*v)) for v,s in check)
    if max(residual_fit,residual_check)>TOL_S: return reject("anchor_residual")
    return {"accepted":True,"offset_s":offset,"rate":slope,
            "fit_max_residual_s":residual_fit,"check_max_residual_s":residual_check,
            "times_s":[offset+slope*v for v in query]}

def save(path,obj):
    with path.open("x",encoding="utf-8") as f:
        json.dump(obj,f,indent=2,allow_nan=False); f.write("\n")

def fixture(out):
    rng=random.Random(1616)
    observations=[]; truth=[]
    for condition in ("affine","missing","one_anchor","wrong_check","nonlinear","bad_rate","extrapolate","duplicate"):
        for i in range(40):
            ident=f"{rng.getrandbits(128):032x}"
            offset=rng.uniform(-.35,.35)
            rate=1+rng.uniform(-.003,.003)
            if condition=="bad_rate": rate=1.025
            def true(v):
                return offset+rate*v+(0.075*math.sin(math.pi*v/10) if condition=="nonlinear" else 0)
            def anchor(v): return [v,true(v)+rng.uniform(-.003,.003)]
            fit=[anchor(v) for v in (0,5,10)]
            check=[anchor(v) for v in (2.5,7.5)]
            query=[j/20 for j in range(201)]
            if condition=="missing": fit=[]; check=[]
            if condition=="one_anchor": fit=fit[:1]
            if condition=="wrong_check": check[0][1]+=.15
            if condition=="extrapolate": query.append(12.)
            if condition=="duplicate": check[0]=fit[0][:]
            observations.append(dict(id=ident,fit=fit,check=check,query=query))
            truth.append(dict(id=ident,condition=condition,eligible=condition=="affine",times=[true(v) for v in query]))
    rng.shuffle(observations)
    save(out/"observations.json",observations)
    save(out/"truth.json",truth)

def predict(out):
    obs=json.loads((out/"observations.json").read_text())
    rows=[]
    for r in obs:
        z=map_clock(r["fit"],r["check"],r["query"])
        # Naive references: shared clock and first-anchor offset, no fitted rate.
        z["identity_times_s"]=r["query"]
        if r["fit"]:
            v,s=r["fit"][0]
            z["offset_only_times_s"]=[q+s-v for q in r["query"]]
        rows.append(dict(id=r["id"],**z))
    save(out/"predictions.json",dict(observations_sha256=digest(obs),predictions_sha256=digest(rows),records=rows))

def score(out):
    p=json.loads((out/"predictions.json").read_text())
    obs=json.loads((out/"observations.json").read_text())
    assert digest(obs)==p["observations_sha256"] and digest(p["records"])==p["predictions_sha256"]
    truth={r["id"]:r for r in json.loads((out/"truth.json").read_text())}
    assert len(truth)==len(p["records"]) and set(truth)=={r["id"] for r in p["records"]}
    conditions={}
    for r in p["records"]:
        t=truth[r["id"]]; group=conditions.setdefault(t["condition"],{"n":0,"accepted":0,"max_errors_ms":[],"identity_max_errors_ms":[],"offset_only_max_errors_ms":[],"reasons":{}})
        group["n"]+=1; group["accepted"]+=int(r["accepted"])
        if r["accepted"]: group["max_errors_ms"].append(1000*max(abs(a-b) for a,b in zip(r["times_s"],t["times"])))
        else: group["reasons"][r["reason"]]=group["reasons"].get(r["reason"],0)+1
        for key in ("identity","offset_only"):
            if key+"_times_s" in r: group[key+"_max_errors_ms"].append(1000*max(abs(a-b) for a,b in zip(r[key+"_times_s"],t["times"])))
    for group in conditions.values():
        for key in ("max_errors_ms","identity_max_errors_ms","offset_only_max_errors_ms"):
            a=group.pop(key)
            if a: group[key]=dict(median=statistics.median(a),worst=max(a))
    obj=dict(scope="synthetic timing only",predictions_sha256=p["predictions_sha256"],conditions=conditions)
    save(out/"score.json",obj); print(json.dumps(obj,indent=2))

if __name__=="__main__":
    a=argparse.ArgumentParser(); a.add_argument("mode",choices=["fixture","predict","score"]); a.add_argument("out",type=Path); x=a.parse_args()
    x.out.mkdir(parents=True,exist_ok=True)
    {"fixture":fixture,"predict":predict,"score":score}[x.mode](x.out)
