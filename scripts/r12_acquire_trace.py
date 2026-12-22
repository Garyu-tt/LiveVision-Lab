"""Acquire fixed R12 subset of Zenodo 15569631 (CC BY 4.0).
Only public .txt trace files; no raw video or external executable code.
Names expose nominal labels; this is exploratory, not independently blind.
"""
import argparse
import hashlib
import secrets
import urllib.parse
import urllib.request
import uuid
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from livevision.dataset import write_exclusive_json
# All room/sphere TXT traces except 37.3 cm development file; include both 63.3 variants.
FILES = [
 ("23.5", .235, "59259ac3b0287383ff3e3ae21b1906fb"),
 ("28.8", .288, "0733fed7acbd6088e8759dfe3152a660"),
 ("34.2", .342, "d1b32ddcdea46fcade02292f334278f2"),
 ("40.2", .402, "34648d16a3a169d0d1015eb8d53ddbbb"),
 ("46.6", .466, "359dfa3a91154f6473636a382dd353aa"),
 ("51.7", .517, "272e238bd43ff5accf54c10faa0d0849"),
 ("57.3", .573, "7d1d5794cd6d38afd55b2880c2e2cc4d"),
 ("61.5", .615, "adaeb390ab9acf8c837484ec326f6045"),
 ("63.3_v1", .633, "b2d62ba211ba82a12a35a901798a2899"),
 ("63.3_v2", .633, "da82207db36a521239a5f0f7e30ca7d0"),
 ("69", .69, "58a9e6d48b038b3c4a76eb8f176060e3"),
]
def acquire(root):
    root.mkdir(parents=True,exist_ok=False)
    def one(spec):
        key,length,md5=spec
        name="dados-quarto-esfera-"+key+"cm.txt"
        url="https://zenodo.org/records/15569631/files/"+urllib.parse.quote(name)+"?download=1"
        with urllib.request.urlopen(url,timeout=25) as f:
            data=f.read(200001)
        if len(data)>200000 or hashlib.md5(data).hexdigest()!=md5:
            raise ValueError("size/hash mismatch: "+name)
        tid=uuid.uuid4().hex
        with (root/(tid+".txt")).open("xb") as f: f.write(data)
        return dict(trial_id=tid,sha256=hashlib.sha256(data).hexdigest(),md5=md5,source_name=name,length_m=length,bytes=len(data))
    with ThreadPoolExecutor(max_workers=3) as pool:
        truth=list(pool.map(one,FILES))
    secrets.SystemRandom().shuffle(truth)
    write_exclusive_json(root/"truth.json",truth)
    write_exclusive_json(root/"observations.json",[{k:r[k] for k in ("trial_id","sha256")} for r in truth])
    print("verified",len(truth),"bytes",sum(r["bytes"] for r in truth))
if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("root",type=Path)
    acquire(p.parse_args().root)
