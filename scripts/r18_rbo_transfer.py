"""R18 frozen R17 proxy transfer: two smallest unused laptop archives.
Public RBO CC BY 4.0, DOI 10.5281/zenodo.1036660. No claim of independent sessions.
"""
import argparse, csv, hashlib, io, json, re, tarfile, urllib.request, shutil
from pathlib import Path
import numpy as np
from PIL import Image
from scipy.stats import rankdata
import r17_rbo_motion as base

CATALOG = {
    "laptop13_o": (77465147, "99f456d313136a28867ae1463ad89093"),
    "laptop04_o": (98896357, "bb16cc3c9d3643fca37085a049d6662b"),
}
def verify(p, key):
    size, md5 = CATALOG[key]
    assert p.stat().st_size == size
    with p.open("rb") as f: assert hashlib.file_digest(f, "md5").hexdigest() == md5
    with p.open("rb") as f: return hashlib.file_digest(f, "sha256").hexdigest()
def acquire(root,key):
    root.mkdir(parents=True,exist_ok=True)
    p=root/(key+".tar.gz")
    if not p.exists():
        temp=p.with_suffix(".partial")
        if temp.exists(): raise ValueError("partial download exists; inspect before retry")
        with urllib.request.urlopen("https://zenodo.org/api/records/1036660/files/"+p.name+"/content",timeout=30) as r, temp.open("xb") as f:
            shutil.copyfileobj(r,f)
        verify(temp,key)
        temp.rename(p)
    print(key,verify(p,key),flush=True)
def bind(key,p):
    base.MD5=CATALOG[key][1]
    base.SIZE=CATALOG[key][0]
    base.SHA=verify(p,key)
    def members(t):
        rows=[]
        for m in t.getmembers():
            match=re.fullmatch(re.escape(key)+r"/camera_rgb/(\d+)-(\d+\.\d+)\.png",m.name)
            if match and m.isfile(): rows.append((int(match[1]),float(match[2]),m))
        rows.sort()
        assert len(rows)>base.GROUP and [r[0] for r in rows]==list(range(len(rows)))
        assert all(0<b[1]-a[1]<=base.MAX_GAP for a,b in zip(rows,rows[1:]))
        return rows
    base.rgb_members=members
def predict(root,out,key):
    p=root/(key+".tar.gz"); bind(key,p)
    out.mkdir(parents=True,exist_ok=True)
    base.predict(p,out)
def score(root,out,key):
    p=root/(key+".tar.gz"); bind(key,p)
    # Adapt archive prefix only; original header-time scorer and thresholds unchanged.
    real_open=tarfile.open
    class Prefix:
        def __init__(self,*args,**kw): self.t=real_open(*args,**kw)
        def __enter__(self): return self
        def __exit__(self,*args): self.t.close()
        def getmembers(self): return self.t.getmembers()
        def extractfile(self,m):
            if isinstance(m,str): m=m.replace("laptop07_o/",key+"/",1)
            return self.t.extractfile(m)
    tarfile.open=Prefix
    try: base.score(p,out,header=True)
    finally: tarfile.open=real_open
    s=json.loads((out/"score_header.json").read_text())
    rows=[r for r in s["records"] if r["truth_speed"] is not None]
    m=[r["motion"] for r in rows]; y=[r["truth_speed"] for r in rows]
    shifts=[base.corr(m[i:]+m[:i],y) for i in range(1,len(m))]
    shifts=[r for r in shifts if r is not None]
    base.save(out/"controls.json",dict(time_only_spearman=base.corr([r["start_s"] for r in rows],y),circular_shift_correlations=shifts,scope="descriptive nonzero circular shifts, not exchangeable or a p-value"))
if __name__=="__main__":
    a=argparse.ArgumentParser()
    a.add_argument("mode",choices=["acquire","predict","score"])
    a.add_argument("root",type=Path);a.add_argument("out",type=Path);a.add_argument("key",choices=CATALOG)
    x=a.parse_args()
    if x.mode=="acquire": acquire(x.root,x.key)
    else: {"predict":predict,"score":score}[x.mode](x.root,x.out/x.key,x.key)
