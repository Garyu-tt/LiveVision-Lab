"""Resume R12 acquisition after timeout; reuse previously verified bytes.
No change to the frozen file selection or prediction algorithm.
"""
import argparse, hashlib, secrets, subprocess, uuid, urllib.parse
from pathlib import Path
from scripts.r12_acquire_trace import FILES
from livevision.dataset import write_exclusive_json
def resume(root):
    by_md5={}
    for path in root.glob("*.txt"):
        data=path.read_bytes()
        key=hashlib.md5(data).hexdigest()
        if key in by_md5: raise ValueError("duplicate partial input")
        by_md5[key]=path
    rows=[]
    for key,length,md5 in FILES:
        name="dados-quarto-esfera-"+key+"cm.txt"
        path=by_md5.get(md5)
        if path is None:
            path=root/(uuid.uuid4().hex+".txt")
            url="https://zenodo.org/api/records/15569631/files/"+urllib.parse.quote(name)+"/content"
            tmp=path.with_suffix(".partial")
            if tmp.exists(): raise ValueError("partial path exists")
            cmd=["powershell","-NoProfile","-Command","Invoke-WebRequest -UseBasicParsing -Uri '"+url+"' -OutFile '"+str(tmp.resolve())+"' -TimeoutSec 20 -ErrorAction Stop"]
            subprocess.run(cmd,check=True,timeout=25)
            data=tmp.read_bytes()
            if len(data)>200000 or hashlib.md5(data).hexdigest()!=md5: raise ValueError("size/hash mismatch: "+name)
            tmp.rename(path)
        data=path.read_bytes()
        if len(data)>200000 or hashlib.md5(data).hexdigest()!=md5: raise ValueError("size/hash mismatch: "+name)
        rows.append(dict(trial_id=path.stem,sha256=hashlib.sha256(data).hexdigest(),md5=md5,source_name=name,length_m=length,bytes=len(data)))
        print("verified",name,flush=True)
    secrets.SystemRandom().shuffle(rows)
    write_exclusive_json(root/"truth.json",rows)
    write_exclusive_json(root/"observations.json",[{k:r[k] for k in ("trial_id","sha256")} for r in rows])
    print("verified",len(rows),"bytes",sum(r["bytes"] for r in rows))
if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("root",type=Path)
    resume(p.parse_args().root)
