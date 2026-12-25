"""R23 exploratory RGB-only radial lid-edge detector on spent June RBO laptop07.
Known approximate hinge location, not a calibrated or general detector.
No reference file is read by predict. Uses R22's system libpng binding.
"""
import argparse, ctypes as C, json
from pathlib import Path
import numpy as np
from r22_corner_dev import Image,lib,dump

HINGE=(412,258)
ANGLES=np.deg2rad(np.arange(-180,-59,1))
LENGTHS=np.arange(45,151,1)
RADII=np.arange(12,164)
DX,DY=np.cos(ANGLES)[:,None],np.sin(ANGLES)[:,None]
def read_rgb(path):
    i=Image();i.version=1
    if not lib.png_image_begin_read_from_file(C.byref(i),str(path).encode()):raise ValueError(i.message)
    try:
        if (i.width,i.height)!=(640,480):raise ValueError("dimensions")
        i.format=2
        a=np.empty((i.height,i.width,3),np.uint8)
        if not lib.png_image_finish_read(C.byref(i),None,a.ctypes.data,0,None):raise ValueError(i.message)
    finally:lib.png_image_free(C.byref(i))
    return a.astype(np.float32)
def edge(a):
    x=HINGE[0]+DX*RADII
    y=HINGE[1]+DY*RADII
    def side(offset):
        return a[np.rint(y+DX*offset).astype(int),np.rint(x-DY*offset).astype(int)]
    # Robust cross-edge colour contrast, allowing a small location error.
    # Require sustained contrast, then a drop beyond the candidate endpoint.
    contrast=np.mean(np.abs((side(3)+side(5))/2-(side(-3)+side(-5))/2),axis=-1)
    scores=[]; supports=[]
    for length in LENGTHS:
        pre=contrast[:,8:length-12-3]
        tail=contrast[:,length-12+3:length-12+12]
        end=contrast[:,length-12-10:length-12-2]
        support=(pre>=15).mean(axis=1)
        scores.append(pre.mean(axis=1)*support + .7*(end.mean(axis=1)-tail.mean(axis=1)))
        supports.append(support)
    s=np.stack(scores,axis=1); sup=np.stack(supports,axis=1)
    s=np.where(sup>=.65,s,-1)
    ai,li=np.unravel_index(np.argmax(s),s.shape)
    best=float(s[ai,li]); l=int(LENGTHS[li])
    q=np.array(HINGE)+np.array([DX[ai,0],DY[ai,0]])*l
    allx=HINGE[0]+DX*LENGTHS; ally=HINGE[1]+DY*LENGTHS
    other=np.where((allx-q[0])**2+(ally-q[1])**2>12**2,s,-1)
    margin=best-float(other.max())
    accept=best>=15 and margin>=2
    return {"xy":q.round().astype(int).tolist() if accept else None,
            "candidate":q.round().astype(int).tolist(),"score":round(best,5),
            "margin":round(margin,5),"support":round(float(sup[ai,li]),5),
            "reason":"accepted" if accept else "weak_or_ambiguous"}
def predict(root):
    idx=json.loads((root/"index.json").read_text())
    if set(idx)!={"schema","frames"} or idx["schema"]!=1:raise ValueError("schema")
    rows=[]; previous=None
    for i,item in enumerate(idx["frames"]):
        name=f"frame_{i:06}.png"
        if set(item)!={"file","elapsed_ms"} or item["file"]!=name:raise ValueError("frame schema")
        r=edge(read_rgb(root/name))
        q=r["xy"]
        # Two consecutive independent detections within 15px required.
        confirmed=q if q is not None and previous is not None and np.linalg.norm(np.subtract(q,previous))<=15 else None
        rows.append({"frame":i,"edge":r,"confirmed_xy":confirmed})
        previous=q
    return {"scope":"spent development, known approximate hinge, no sensor data","rows":rows}
def score(pred,ref):
    rows={r["frame"]:r for r in pred["rows"]}
    out={}
    for method in ["candidate","edge","confirmed"]:
        counts={"correct":0,"wrong":0,"abstain":0}; detail=[]
        for r in ref["rows"][1:]:
            p=rows[r["frame"]]
            q=p["confirmed_xy"] if method=="confirmed" else p["edge"]["xy" if method=="edge" else p["edge"]["candidate"]]
            err=None if q is None else float(np.linalg.norm(np.subtract(q,[r["x"],r["y"]])))
            k="abstain" if err is None else "correct" if err<=ref["tolerance_px"] else "wrong"
            counts[k]+=1; detail.append({"frame":r["frame"],"xy":q,"error_px":None if err is None else round(err,3),"status":k})
        out[method]={**counts,"detail":detail}
    return {"scope":"retrospective approximate single-observer references, not independent truth","n":len(ref["rows"])-1,"methods":out}
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("mode",choices=["predict","score"]);p.add_argument("input",type=Path);p.add_argument("output",type=Path);p.add_argument("--reference",type=Path)
    a=p.parse_args()
    dump(a.output,predict(a.input) if a.mode=="predict" else score(json.loads(a.input.read_text()),json.loads(a.reference.read_text())))
