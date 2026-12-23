"""R17 development-only RGB motion proxy vs separately measured joint motion.
No raw images, people, joint labels or depth are supplied to predict.
Source: Martin-Martin, Eppner, Brock (2017), Zenodo 1036660, CC BY 4.0.
"""
import argparse, csv, hashlib, io, json, math, random, re, tarfile
from pathlib import Path
import numpy as np
from PIL import Image
from scipy.stats import rankdata

MD5 = "6648f02f97cc7694e72cbf7ab8aa0ef2"
SHA = "f8413a8744ae3e64b56f016839de9b6e6063e0560f6ed40768b833d51bee7030"
SIZE = 67457470
GROUP = 6
MAX_GAP = .05
def verified(p):
    assert p.stat().st_size == SIZE
    with p.open("rb") as f: assert hashlib.file_digest(f, "md5").hexdigest() == MD5
    with p.open("rb") as f: assert hashlib.file_digest(f, "sha256").hexdigest() == SHA
def digest(x):
    return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(",",":"),allow_nan=False).encode()).hexdigest()
def save(p,x):
    with p.open("x",encoding="utf-8") as f:
        json.dump(x,f,indent=2,allow_nan=False); f.write("\n")
def rgb_members(t):
    rows=[]
    for m in t.getmembers():
        match=re.fullmatch(r"laptop07_o/camera_rgb/(\d+)-(\d+\.\d+)\.png",m.name)
        if match and m.isfile(): rows.append((int(match[1]),float(match[2]),m))
    rows.sort()
    assert len(rows)>GROUP and [r[0] for r in rows]==list(range(len(rows)))
    assert all(0<b[1]-a[1]<=MAX_GAP for a,b in zip(rows,rows[1:]))
    return rows
def predict(archive,out):
    with tarfile.open(archive) as t:
        frames=rgb_members(t)
        start=frames[0][1]
        images=[]; hashes=[]
        for i,ts,m in frames:
            raw=t.extractfile(m).read()
            hashes.append(hashlib.sha256(raw).hexdigest())
            with Image.open(io.BytesIO(raw)) as im:
                im=im.convert("L").resize((160,120),Image.Resampling.BILINEAR)
                images.append(np.asarray(im,dtype=np.float32)/255.)
        rows=[]
        for i in range(0,len(frames)-GROUP+1,GROUP):
            end=i+GROUP-1
            ts=np.array([v[1]-start for v in frames[i:end+1]])
            dt=np.diff(ts)
            x=np.stack(images[i:end+1])
            motion=float(np.mean(np.abs(np.diff(x,axis=0)).mean(axis=(1,2))/dt))
            # Static control: first-frame spatial edge density, not temporal movement.
            static=float((np.abs(np.diff(x[0],axis=0)).mean()+np.abs(np.diff(x[0],axis=1)).mean())/2)
            rows.append(dict(first=i,last=end,start_s=float(ts[0]),end_s=float(ts[-1]),motion=motion,static_edge=static))
    save(out/"predictions.json",dict(source_sha256=SHA,frame_count=len(frames),frame_sha256=hashes,group=GROUP,discarded_frames=len(frames)%GROUP,records=rows,predictions_sha256=digest(rows)))
    print("predictions",len(rows),digest(rows))
def corr(a,b):
    if len(a)<3 or len(set(a))<2 or len(set(b))<2: return None
    return float(np.corrcoef(rankdata(a),rankdata(b))[0,1])
def score(archive,out,header=False):
    p=json.loads((out/"predictions.json").read_text())
    assert p["source_sha256"]==SHA and digest(p["records"])==p["predictions_sha256"]
    with tarfile.open(archive) as t:
        fr=rgb_members(t); origin=fr[0][1]
        # ROS CSV export %time is bag record time (nanoseconds); filename time is
        # publisher RGB export time in seconds. No lag fit to motion.
        raw=t.extractfile("laptop07_o/laptop_joint_states.csv").read().decode("utf-8-sig")
        rr=list(csv.DictReader(io.StringIO(raw)))
        ci=list(csv.DictReader(io.StringIO(t.extractfile("laptop07_o/camera_rgb_camera_info.csv").read().decode("utf-8-sig"))))
    frame_times=np.array([v[1] for v in fr])
    camera_header=np.array([int(r["field.header.stamp"])/1e9 for r in ci])
    camera_bag=np.array([int(r["%time"])/1e9 for r in ci])
    assert len(frame_times)==len(camera_header)
    camera_match=float(np.max(np.abs(frame_times-camera_header)))
    camera_lag=float(np.median(camera_bag-camera_header))
    if header: assert camera_match<=.00051
    joint_bag=np.array([int(r["%time"])/1e9 for r in rr])
    joint_header=np.array([int(r["field.header.stamp"])/1e9 for r in rr])
    joint_lag=float(np.median(joint_bag-joint_header))
    assert len(rr)>2
    names=set(r["field.name0"] for r in rr)
    assert len(names)==1
    time=(joint_header if header else joint_bag)-origin
    angle=np.array([float(r["field.position0"]) for r in rr])
    assert np.all(np.isfinite(time)) and np.all(np.isfinite(angle)) and np.all(np.diff(time)>0)
    # No interpolation across an unsupported interval. Unwrap angle once.
    angle=np.unwrap(angle); result=[]
    for r in p["records"]:
        a,b=r["start_s"],r["end_s"]
        lo=np.searchsorted(time,a,side="right")-1; hi=np.searchsorted(time,b,side="left")
        if lo<0 or hi>=len(time) or np.any(np.diff(time[lo:hi+1])>MAX_GAP):
            result.append(dict(**r,truth_speed=None,reason="unbracketed_or_gap")); continue
        interior=(time>a)&(time<b)
        xx=np.r_[a,time[interior],b]
        yy=np.interp(xx,time,angle)
        result.append(dict(**r,truth_speed=float(np.abs(np.diff(yy)).sum()/(b-a))))
    valid=[r for r in result if r["truth_speed"] is not None]
    m=[r["motion"] for r in valid]; s=[r["static_edge"] for r in valid]; y=[r["truth_speed"] for r in valid]
    rng=random.Random(1701); random_r=[]
    for _ in range(1000):
        v=m.copy(); rng.shuffle(v); z=corr(v,y)
        if z is not None: random_r.append(z)
    obj=dict(scope="one public development recording, not independent blinding or confirmation",source_sha256=SHA,predictions_sha256=p["predictions_sha256"],joint_samples=len(time),joint_names=sorted(names),joint_support_s=[float(time[0]),float(time[-1])],joint_max_gap_s=float(np.diff(time).max()),valid=len(valid),total=len(result),motion_spearman=corr(m,y),static_spearman=corr(s,y),shuffled_median=float(np.median(random_r)) if random_r else None,shuffled_5_95=[float(x) for x in np.quantile(random_r,[.05,.95])] if random_r else None,records=result)
    if header:
        obj.update(clock="publisher header stamps, no motion-based lag fitting",camera_info_samples=len(ci),camera_filename_header_max_error_ms=1000*camera_match,camera_bag_header_median_delay_ms=1000*camera_lag,joint_bag_header_median_delay_ms=1000*joint_lag)
    save(out/("score_header.json" if header else "score.json"),obj)
    print(json.dumps({k:v for k,v in obj.items() if k!="records"},indent=2))
if __name__=="__main__":
    a=argparse.ArgumentParser()
    a.add_argument("mode",choices=["predict","score","score_header"])
    a.add_argument("archive",type=Path); a.add_argument("out",type=Path); x=a.parse_args()
    verified(x.archive); x.out.mkdir(parents=True,exist_ok=True)
    if x.mode=="score_header": score(x.archive,x.out,header=True)
    else: {"predict":predict,"score":score}[x.mode](x.archive,x.out)
