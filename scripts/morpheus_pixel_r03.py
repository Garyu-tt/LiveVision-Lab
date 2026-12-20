"""Development-only tracking qualification on licensed public physical footage.

No hidden-length labels; no classifier, human-superiority or independent-session claim.
Decode actual video PTS; report every frame including abstentions. No runtime network.
"""
import argparse, hashlib, json, subprocess, platform
from pathlib import Path
import numpy as np
from PIL import Image

REV = "3100bb28926231bd7127d0df8d569329675d44c8"
SOURCE = "https://huggingface.co/datasets/physics-from-video/morpheus-real-world"
HASHES = {
    "1": "73f15fc6145b20ef645d917a77cb63d5a7135dd88acf231df8660b8e672a7670",
    "2": "da835dfcb927c0f0671a69bb4b5ca99426bec9147c3a10e9d6bb4d140fae5215",
    "3": "ca3f1cba55437affb1806211dcb3528cc83595e8b1c40a2216ea8acff3c88b6e",
}
CONFIG = {"width":320,"height":256,"roi":[32,100,288,244],
          "min_rg":38,"min_gb":22,"min_red":125,"area":[15,150],
          "aspect":[0.55,1.8],"min_fill":0.55}
SAMPLES = [30, 75, 120, 165, 210, 255]

def digest(x):
    return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(",",":"),allow_nan=False).encode()).hexdigest()

def detect(frame):
    x0,y0,x1,y1=CONFIG["roi"]
    a=frame[y0:y1,x0:x1].astype(np.int16)
    r,g,b=a[:,:,0],a[:,:,1],a[:,:,2]
    mask=(r-g>=CONFIG["min_rg"])&(g-b>=CONFIG["min_gb"])&(r>=CONFIG["min_red"])
    unseen=set(zip(*np.nonzero(mask)))
    candidates=[]
    while unseen:
        start=unseen.pop(); stack=[start]; pts=[start]
        while stack:
            y,x=stack.pop()
            for dy,dx in ((1,0),(-1,0),(0,1),(0,-1)):
                p=(y+dy,x+dx)
                if p in unseen:
                    unseen.remove(p);stack.append(p);pts.append(p)
        n=len(pts)
        if not CONFIG["area"][0]<=n<=CONFIG["area"][1]:
            continue
        p=np.array(pts); h,w=np.ptp(p,axis=0)+1
        if not CONFIG["aspect"][0]<=w/h<=CONFIG["aspect"][1] or n/(h*w)<CONFIG["min_fill"]:
            continue
        cy,cx=p.mean(axis=0)
        candidates.append({"x":round(float(cx+x0),4),"y":round(float(cy+y0),4),"area":n})
    if len(candidates)!=1:
        return {"x":None,"y":None,"reason":"no_candidate" if not candidates else "ambiguous","candidates":len(candidates)}
    return {**candidates[0],"reason":"accepted","candidates":1}

def run(path,clip,output,sheet):
    if hashlib.sha256(path.read_bytes()).hexdigest()!=HASHES[clip]:
        raise ValueError("source hash mismatch")
    probe=json.loads(subprocess.check_output(["ffprobe","-v","error","-select_streams","v:0","-show_frames","-show_entries","frame=best_effort_timestamp_time","-of","json",str(path)]))
    pts=[float(f["best_effort_timestamp_time"]) for f in probe["frames"]]
    if not np.isfinite(pts).all() or np.any(np.diff(pts)<=0):
        raise ValueError("bad PTS")
    w,h=CONFIG["width"],CONFIG["height"]
    cmd=["ffmpeg","-v","error","-i",str(path),"-map","0:v:0","-an","-vf",f"scale={w}:{h}","-fps_mode","passthrough","-f","rawvideo","-pix_fmt","rgb24","pipe:1"]
    # Bound decoded bytes by source frame count; only pinned short clips are accepted.
    raw=subprocess.check_output(cmd)
    if len(raw)!=len(pts)*w*h*3:
        raise ValueError("PTS/frame count mismatch")
    frames=np.frombuffer(raw,dtype=np.uint8).reshape(-1,h,w,3)
    records=[{"frame":i,"t":t,**detect(frame)} for i,(t,frame) in enumerate(zip(pts,frames))]
    accepted=[r for r in records if r["x"] is not None]
    result={"evidence_kind":"public_physical_pixel_tracking_development_only",
            "source":SOURCE,"revision":REV,"clip":clip,"source_sha256":HASHES[clip],
            "config":CONFIG,"config_sha256":digest(CONFIG),"code_sha256":hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
            "environment":{"python":platform.python_version(),"numpy":np.__version__,"ffmpeg":subprocess.check_output(["ffmpeg","-version"],text=True).splitlines()[0]},
            "frame_count":len(records),"accepted":len(accepted),"coverage":len(accepted)/len(records),
            "records_sha256":digest(records),"records":records,
            "limitations":["Visible rod and pivot; not the hidden-length protocol.","Public footage, capture independence unverified.","Coverage is not detection accuracy. No hidden-state labels or human comparison."]}
    with output.open("x",encoding="utf-8") as f: json.dump(result,f,indent=2,allow_nan=False)
    # Unmarked source samples for independent visual reference; never overlay predictions.
    im=Image.new("RGB",(w*3,h*2))
    for j,i in enumerate(SAMPLES):
        im.paste(Image.fromarray(frames[i]),((j%3)*w,(j//3)*h))
    im.save(sheet,quality=90)
    print(json.dumps({k:v for k,v in result.items() if k!="records"}))

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--video",type=Path,required=True)
    p.add_argument("--clip",choices=HASHES,required=True)
    p.add_argument("--output",type=Path,required=True)
    p.add_argument("--sheet",type=Path,required=True)
    a=p.parse_args()
    run(a.video,a.clip,a.output,a.sheet)
