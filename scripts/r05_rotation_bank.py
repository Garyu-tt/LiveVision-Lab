"""R05 exploratory rotation-bank tracker on the already revealed R04 apparatus.
No independent confirmation: frozen settings before this replay, but R04
aggregate outcomes were known. Reference only seeds prediction; score separately.
"""
import argparse, json, hashlib, subprocess
from pathlib import Path
import numpy as np
from scipy import fft, ndimage
import r04_seeded_template as old

ROOT = Path(__file__).resolve().parents[1]
PRED = ROOT / "results/r05_rotation_predictions.json"
SCORE = ROOT / "results/r05_rotation_score.json"
CFG = dict(width=640, height=360, radius=9, angles=list(range(0,360,30)),
           search_radius=40, recovery_radius=80, recovery_after_misses=2,
           min_ncc=.65, min_margin=.03, exclusion=5, min_std=5.,
           tolerance_native_px=10.)
def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()
def write(path, obj):
    with path.open("x", encoding="utf-8") as f:
        json.dump(obj,f,indent=2,allow_nan=False)
def bank(patch):
    r=CFG["radius"]
    y,x=np.mgrid[-r:r+1,-r:r+1]
    mask=(x*x+y*y <= (r-1)**2).astype(float)
    arr=[]
    for a in CFG["angles"]:
        p=ndimage.rotate(patch.astype(float),a,reshape=False,order=1,
                         mode="constant",cval=0.,prefilter=False)
        t=(p-(p*mask).sum()/mask.sum())*mask
        energy=np.sum(t*t)
        if energy >= mask.sum()*CFG["min_std"]**2:
            arr.append(t / np.sqrt(energy))
    return mask, np.array(arr)
def locate(frame, center, missed, templates):
    mask, ts=templates
    if not len(ts): return None,None,None,"no_template"
    h,w=frame.shape; r=CFG["radius"]
    s=CFG["recovery_radius"] if missed>=CFG["recovery_after_misses"] else CFG["search_radius"]
    cx,cy=center
    l,u=max(0,cx-s-r),min(w,cx+s+r+1)
    t,b=max(0,cy-s-r),min(h,cy+s+r+1)
    a=frame[t:b,l:u].astype(np.float32)
    k=2*r+1
    if min(a.shape)<k: return None,None,None,"no_search_area"
    shape=tuple(fft.next_fast_len(v+k-1) for v in a.shape)
    sl=(slice(k-1,a.shape[0]),slice(k-1,a.shape[1]))
    F=fft.rfft2(a,s=shape)
    M=fft.rfft2(mask[::-1,::-1].astype(np.float32),s=shape)
    sums=fft.irfft2(F*M,s=shape)[sl]
    sq=fft.irfft2(fft.rfft2(a*a,s=shape)*M,s=shape)[sl]
    energy=np.maximum(0,sq-sums*sums/mask.sum())
    bestmap=np.full(energy.shape,-2.,dtype=np.float32)
    # Stream across rotation hypotheses to bound memory.
    for tpl in ts:
        f=fft.rfft2(tpl[::-1,::-1].astype(np.float32),s=shape)
        cross=fft.irfft2(F*f,s=shape)[sl]
        ncc=np.full(energy.shape,-2.,dtype=np.float32)
        np.divide(cross,np.sqrt(energy),out=ncc,
                  where=energy>=mask.sum()*CFG["min_std"]**2)
        np.maximum(bestmap,ncc,out=bestmap)
    iy,ix=np.unravel_index(np.argmax(bestmap),bestmap.shape)
    best=float(np.clip(bestmap[iy,ix],-2,1))
    e=CFG["exclusion"]
    bestmap[max(0,iy-e):iy+e+1,max(0,ix-e):ix+e+1]=-2
    margin=best-float(np.clip(bestmap.max(),-2,1))
    if best<CFG["min_ncc"]: return None,best,margin,"low_ncc"
    if margin<CFG["min_margin"]: return None,best,margin,"ambiguous"
    return (int(ix+l+r),int(iy+t+r)),best,margin,"accepted"

def predict(data):
    old.DATA=data
    seeds=old.refs(True)
    p=data/"source.mp4"
    frozen=json.loads((ROOT/"results/r04_frozen_transfer.json").read_text(encoding="utf-8"))
    assert sha(p)==frozen["video_sha256"]
    w,h,r=CFG["width"],CFG["height"],CFG["radius"]
    cmd=["ffmpeg","-v","error","-i",str(p),"-map","0:v:0","-an","-vf",
         f"scale={w}:{h}","-fps_mode","passthrough","-f","rawvideo","-pix_fmt","gray","pipe:1"]
    proc=subprocess.Popen(cmd,stdout=subprocess.PIPE)
    tracks={name:[] for name in seeds}; state={}
    try:
        for i,rec in enumerate(frozen["records"]):
            raw=proc.stdout.read(w*h)
            assert len(raw)==w*h
            f=np.frombuffer(raw,np.uint8).reshape(h,w)
            for name in seeds:
                if i==0:
                    x,y=seeds[name][0]
                    cx,cy=round((x+.5)/2-.5),round((y+.5)/2-.5)
                    assert r<=cx<w-r and r<=cy<h-r
                    state[name]=[(cx,cy),0,bank(f[cy-r:cy+r+1,cx-r:cx+r+1])]
                    xy=(cx,cy); best=margin=None; reason="reference_seed_excluded"; search=None
                else:
                    last,missed,tpl=state[name]
                    search=CFG["recovery_radius"] if missed>=CFG["recovery_after_misses"] else CFG["search_radius"]
                    xy,best,margin,reason=locate(f,last,missed,tpl)
                    if xy is not None: state[name][:2]=[xy,0]
                    else: state[name][1]+=1
                tracks[name].append(dict(frame=i,t=rec["t"],x=None if xy is None else 2*xy[0]+.5,
                    y=None if xy is None else 2*xy[1]+.5,ncc=best,margin=margin,reason=reason,search_radius=search))
        assert not proc.stdout.read(1) and proc.wait()==0
    finally:
        if proc.poll() is None: proc.kill();proc.wait()
    out=dict(scope="R04 spent development video, exploratory rotation-bank replay",
             config=CFG,code_sha256=sha(Path(__file__)),video_sha256=sha(p),
             source_archive_sha256=old.ARCHIVE_HASH,predictions_sha256=old.digest(tracks),tracks=tracks)
    write(PRED,out)
    print(json.dumps({k:sum(r["reason"]=="accepted" for r in v) for k,v in tracks.items()}))
    print(out["predictions_sha256"])

def score(data):
    old.DATA=data
    pred=json.loads(PRED.read_text(encoding="utf-8"))
    assert pred["predictions_sha256"]==old.digest(pred["tracks"])
    assert pred["code_sha256"]==sha(Path(__file__))
    ref=old.refs(False); prior=json.loads((ROOT/"results/r04_reference_score.json").read_text(encoding="utf-8"))
    out={}
    for name,rows in pred["tracks"].items():
        assert [r["frame"] for r in rows]==list(range(1402))
        n=len(ref[name])-1
        errors=[]; abstain=0; extra=0; recovered=0; recovered_good=0
        for row in rows[1:]:
            i=row["frame"]
            if i not in ref[name]: extra+=row["x"] is not None; continue
            if row["x"] is None: abstain+=1; continue
            error=float(np.linalg.norm(np.array([row["x"],row["y"]])-ref[name][i]))
            errors.append(error)
            if row["search_radius"]==CFG["recovery_radius"]:
                recovered+=1; recovered_good+=error<=CFG["tolerance_native_px"]
        good=sum(e<=CFG["tolerance_native_px"] for e in errors)
        assert len(errors)+abstain==n
        out[name]=dict(n=n,within_tolerance=good,accepted_outside_tolerance=len(errors)-good,
              abstain=abstain,accepted_without_reference=extra,
              median_error=float(np.median(errors)) if errors else None,
              p95_error=float(np.percentile(errors,95)) if errors else None,
              accepted_in_expanded_search=recovered,within_tolerance_in_expanded_search=recovered_good,
              prior_within_tolerance=prior["tracks"][name]["within_10_native_px"])
    result=dict(scope="development replay only; no independent confirmation",
                prediction_digest=pred["predictions_sha256"],tracks=out,
                limitations=["R04 references and aggregate scores already revealed; one physical video.",
                  "Rotation, circular support and expanded search changed jointly: no causal attribution.",
                  "First-frame reference seeds; no automated initialization or hidden-state inference.",
                  "Reference image annotations are not instrumented truth; no human baseline."])
    write(SCORE,result); print(json.dumps(result))
if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("phase",choices=["predict","score"])
    p.add_argument("--data",type=Path,required=True)
    a=p.parse_args()
    {"predict":predict,"score":score}[a.phase](a.data)
