"""Create leak-resistant temporal-control manifests without touching source media."""
from __future__ import annotations
import argparse, hashlib, json, random
from pathlib import Path

def sha256_text(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()

def validate_record(record: dict) -> None:
    frames=record.get("frames")
    if not isinstance(record.get("trial_id"),str) or not record["trial_id"]: raise ValueError("trial_id required")
    if not isinstance(record.get("session_id"),str) or not record["session_id"]: raise ValueError("session_id required")
    if not isinstance(frames,list) or len(frames)<2: raise ValueError("at least two frames required")
    ids,indices,times=set(),set(),set()
    for f in frames:
        if not isinstance(f.get("frame_id"),str) or not f["frame_id"]: raise ValueError("opaque frame_id required")
        d=f.get("sha256","")
        if len(d)!=64 or any(c not in "0123456789abcdef" for c in d.lower()): raise ValueError("invalid SHA-256")
        i,t=f.get("source_index"),f.get("timestamp_ms")
        if not isinstance(i,int) or i<0 or i in indices: raise ValueError("source_index must be unique non-negative integer")
        if not isinstance(t,(int,float)) or t<0 or t in times: raise ValueError("timestamp_ms must be unique and non-negative")
        if f["frame_id"] in ids: raise ValueError("duplicate frame_id")
        ids.add(f["frame_id"]); indices.add(i); times.add(t)

def build_manifests(record: dict, seed: int) -> tuple[dict,dict]:
    validate_record(record); frames=sorted(record["frames"],key=lambda x:x["source_index"])
    order=list(range(len(frames))); random.Random(seed).shuffle(order)
    if order==list(range(len(frames))): order=order[1:]+order[:1]
    def visible(ix): return [{"asset":frames[i]["frame_id"],"sha256":frames[i]["sha256"]} for i in ix]
    public={"schema":"lv-temporal-input-v1","trial_id":record["trial_id"],"conditions":{
      "ordered":visible(range(len(frames))),"final_frame_only":visible([len(frames)-1]),"shuffled":visible(order)},
      "disclosure":"Temporal-order diagnostic input."}
    sealed={"schema":"lv-temporal-sealed-map-v1","trial_id":record["trial_id"],"session_id":record["session_id"],"seed":seed,
      "source":[{"frame_id":f["frame_id"],"source_index":f["source_index"],"timestamp_ms":f["timestamp_ms"],"sha256":f["sha256"]} for f in frames],
      "shuffled_source_indices":[frames[i]["source_index"] for i in order],
      "public_manifest_sha256":sha256_text(json.dumps(public,sort_keys=True,separators=(",",":")))}
    return public,sealed

def main():
    ap=argparse.ArgumentParser(); ap.add_argument("input",type=Path); ap.add_argument("output",type=Path); ap.add_argument("--seed",type=int,required=True)
    a=ap.parse_args(); public,sealed=build_manifests(json.loads(a.input.read_text(encoding="utf-8")),a.seed)
    a.output.mkdir(parents=True,exist_ok=False)
    (a.output/"model_visible.json").write_text(json.dumps(public,indent=2)+"\n",encoding="utf-8")
    (a.output/"sealed_mapping.json").write_text(json.dumps(sealed,indent=2)+"\n",encoding="utf-8")
if __name__=="__main__": main()
