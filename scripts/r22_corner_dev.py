"""R22 spent June RGB-only corner tracker. Development, not physical ground truth.
Requires numpy and system libpng16; only numbered PNGs/index used by predictor.
No label file read until separate score command. Frozen manual seed is not scored.
"""
import argparse, ctypes as C, hashlib, json, math, sys
from pathlib import Path
import numpy as np

class Image(C.Structure):
    _fields_=[('opaque',C.c_void_p),('version',C.c_uint32),('width',C.c_uint32),('height',C.c_uint32),('format',C.c_uint32),('flags',C.c_uint32),('colormap_entries',C.c_uint32),('warning_or_error',C.c_uint32),('message',C.c_char*64)]
lib=C.CDLL('libpng16.so.16')
lib.png_image_begin_read_from_file.argtypes=[C.POINTER(Image),C.c_char_p]
lib.png_image_finish_read.argtypes=[C.POINTER(Image),C.c_void_p,C.c_void_p,C.c_int32,C.c_void_p]
lib.png_image_free.argtypes=[C.POINTER(Image)]

def read(p):
    i=Image();i.version=1
    if not lib.png_image_begin_read_from_file(C.byref(i),str(p).encode()):raise ValueError(i.message)
    try:
        if (i.width,i.height)!=(640,480):raise ValueError("dimensions")
        i.format=2
        a=np.empty((i.height,i.width,3),np.uint8)
        if not lib.png_image_finish_read(C.byref(i),None,a.ctypes.data,0,None):raise ValueError(i.message)
    finally:lib.png_image_free(C.byref(i))
    return a.astype(np.float32).mean(axis=2)

def patch(a,p,r):
    x,y=p
    return a[y-r:y+r+1,x-r:x+r+1]

def locate(a,t,p,r,s):
    x,y=p
    if x-r-s<0 or y-r-s<0 or x+r+s>=a.shape[1] or y+r+s>=a.shape[0]:return None,0.,0.
    w=np.lib.stride_tricks.sliding_window_view(a[y-r-s:y+r+s+1,x-r-s:x+r+s+1],t.shape)
    w=w-w.mean(axis=(-2,-1),keepdims=True)
    t=t-t.mean()
    norms=np.sqrt((w*w).sum(axis=(-2,-1))*(t*t).sum())
    scores=(w*t).sum(axis=(-2,-1))/np.maximum(norms,1e-8)
    iy,ix=np.unravel_index(np.argmax(scores),scores.shape)
    best=float(scores[iy,ix])
    other=scores.copy()
    other[max(0,iy-2):iy+3,max(0,ix-2):ix+3]=-2
    margin=best-float(other.max())
    return (int(x+ix-s),int(y+iy-s)),best,margin

def tracker(a,prior,t,p,r=8,s=14,adaptive=False):
    if p is None:return None,None,{"reason":"lost_no_reacquisition"}
    q,score,margin=locate(a,t,p,r,s)
    info={"ncc":round(score,6),"margin":round(margin,6)}
    if q is None or score<.70 or margin<.025:
        return None,None,{**info,"reason":"weak_or_ambiguous"}
    if adaptive:
        candidate=patch(a,q,r).copy()
        back,bs,bm=locate(prior,candidate,q,r,s)
        err=math.dist(back,p) if back is not None else float("inf")
        info.update(back_error=round(err,6) if math.isfinite(err) else None)
        if err>2 or bs<.70:
            return None,None,{**info,"reason":"forward_backward"}
        t=candidate
    return q,t,{**info,"reason":"accepted"}

def dump(p,v):
    with p.open("x") as f:json.dump(v,f,indent=2,allow_nan=False);f.write("\n")

def predict(root):
    idx=json.loads((root/"index.json").read_text())
    if set(idx)!={"schema","frames"} or idx["schema"]!=1:raise ValueError("index schema")
    seed=(438,159); anchors=[(132,30),(570,30)]
    names=["fixed","adaptive"]
    positions={k:seed for k in names}; templates={}
    rows=[]; previous=None; anchor_templates=None
    for i,item in enumerate(idx["frames"]):
        name=f"frame_{i:06}.png"
        if set(item)!={"file","elapsed_ms"} or item["file"]!=name:raise ValueError("frame schema")
        a=read(root/name)
        if i==0:
            templates={k:patch(a,seed,8).copy() for k in names}
            anchor_templates=[patch(a,p,10).copy() for p in anchors]
        out={"frame":i,"elapsed_ms":item["elapsed_ms"],"methods":{}}
        shifts=[]
        for p,t in zip(anchors,anchor_templates):
            q,ncc,margin=locate(a,t,p,10,5)
            shifts.append({"offset":[q[0]-p[0],q[1]-p[1]] if q is not None else None,"ncc":round(ncc,6),"margin":round(margin,6),"accepted":q is not None and ncc>=.80 and margin>=.025})
        out["anchors"]=shifts
        for k in names:
            if i:
                positions[k],templates[k],info=tracker(a,previous,templates[k],positions[k],adaptive=k=="adaptive")
            else:info={"reason":"seed"}
            out["methods"][k]={"xy":positions[k],**info}
        out["methods"]["static_seed"]={"xy":seed,"reason":"constant"}
        if previous is not None:
            out["full_mad"]=round(float(np.abs(a-previous).mean()),6)
            out["roi_mad"]=round(float(np.abs(a[140:365,235:455]-previous[140:365,235:455]).mean()),6)
        rows.append(out)
        previous=a
    return {"scope":"spent June RGB-only development, no independent blinding","rows":rows}

def score(pred,ref):
    rows={r["frame"]:r for r in pred["rows"]}
    result={}
    for method in ["static_seed","fixed","adaptive"]:
        counts={"correct":0,"wrong":0,"abstain":0}
        detail=[]
        for r in ref["rows"][1:]:
            p=rows[r["frame"]]["methods"][method]["xy"]
            err=None if p is None else math.dist(p,(r["x"],r["y"]))
            k="abstain" if err is None else "correct" if err<=ref["tolerance_px"] else "wrong"
            counts[k]+=1
            detail.append({"frame":r["frame"],"hand":r["hand"],"error_px":None if err is None else round(err,3),"status":k})
        result[method]={**counts,"detail":detail,"accepted_all_frames":sum(r["methods"][method]["xy"] is not None for r in pred["rows"])}
    anchor=[]
    for i in range(2):
        a=[r["anchors"][i] for r in pred["rows"]]
        anchor.append({"accepted":sum(v["accepted"] for v in a),"max_accepted_displacement_px":max((math.hypot(*v["offset"]) for v in a if v["accepted"]),default=None)})
    return {"scope":"approximate single-observer visual reference, not instrumented truth","n_scored":len(ref["rows"])-1,"tolerance_px":ref["tolerance_px"],"methods":result,"anchors":anchor}

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("mode",choices=["predict","score"]);p.add_argument("input",type=Path);p.add_argument("output",type=Path);p.add_argument("--reference",type=Path)
    a=p.parse_args()
    dump(a.output,predict(a.input) if a.mode=="predict" else score(json.loads(a.input.read_text()),json.loads(a.reference.read_text())))
