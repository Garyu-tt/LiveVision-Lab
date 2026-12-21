"""R09: counterfactual occlusion histories rendered as PNG, development only.
Predictor receives pixels and opaque case IDs; truth is a separate scoring input.
No video/casino input. No external API. No claims of physical validation.
"""
import argparse, hashlib, io, json, random
from pathlib import Path
from PIL import Image, ImageDraw

SEED=90261221
PAIRS=32
SCENARIOS=("identical","stable_marker","marker_collision","marker_impostor")
BG=(20,28,40)
BODY=(50,180,180)
RED=(235,65,75)
BLUE=(75,105,235)
W,H=128,80

def sha(b): return hashlib.sha256(b).hexdigest()
def dump(path,obj):
    with path.open("x",encoding="utf-8",newline="\n") as f:
        json.dump(obj,f,sort_keys=True,separators=(",",":"),allow_nan=False)
        f.write("\n")
def read(path): return json.loads(path.read_text(encoding="utf-8"))
def png(centers,marks,block=True):
    im=Image.new("RGB",(W,H),BG); d=ImageDraw.Draw(im)
    for (x,y),mark in zip(centers,marks):
        d.ellipse((x-6,y-6,x+6,y+6),fill=BODY)
        if mark: d.ellipse((x-2,y-2,x+2,y+2),fill=mark)
    if block: d.rectangle((43,0,85,H-1),fill=(95,100,110))
    f=io.BytesIO(); im.save(f,format="PNG"); return f.getvalue()

def generate(root):
    root.mkdir(parents=True,exist_ok=False)
    images=root/"images"; images.mkdir()
    rng=random.Random(SEED); obs=[]; truth=[]
    def save(b):
        h=sha(b); p=images/(h+".png")
        if not p.exists(): p.write_bytes(b)
        return h
    for scenario in SCENARIOS:
      for k in range(PAIRS):
        y=rng.randint(19,60); x=rng.randint(20,30)
        initial=rng.randrange(2)
        initial_marks=[BLUE,BLUE]; initial_marks[initial]=RED
        if scenario=="identical": initial_marks=[None,None]
        start=save(png([(x,y),(W-x,y)],initial_marks))
        middle=save(png([(57,y),(71,y)],initial_marks))
        # Equal image geometry for both possible identities. Hidden paths are
        # counterfactual labels, not a simulator of collision dynamics.
        for final in (0,1):
            marks=[None,None]
            if scenario=="stable_marker":
                marks=[BLUE,BLUE]; marks[final]=RED
            elif scenario=="marker_collision": marks=[RED,RED]
            elif scenario=="marker_impostor":
                # Decoy holds the originally unique cue, true target changes.
                marks=[BLUE,BLUE]; marks[1-final]=RED
            last=save(png([(x,y),(W-x,y)],marks))
            cid=f"{rng.getrandbits(128):032x}"
            obs.append({"id":cid,"frames":[start,middle,last],"seed_side":initial})
            truth.append({"id":cid,"pair":f"{scenario}-{k:02d}","scenario":scenario,"target_side":final})
    rng.shuffle(obs); rng.shuffle(truth)
    dump(root/"observations.json",obs); dump(root/"truth.json",truth)
    print(json.dumps({"cases":len(obs),"unique_png":len(list(images.glob("*.png"))),"obs_sha256":sha((root/"observations.json").read_bytes()),"truth_sha256":sha((root/"truth.json").read_bytes())}))

def detect(root,h):
    if len(h)!=64 or any(c not in "0123456789abcdef" for c in h): raise ValueError("invalid digest")
    b=(root/"images"/(h+".png")).read_bytes()
    if sha(b)!=h: raise ValueError("image commitment mismatch")
    with Image.open(io.BytesIO(b)) as im:
        if im.size!=(W,H) or im.mode!="RGB" or im.info: raise ValueError("unexpected image format/metadata")
        p=im.load(); out=[]
        for lo,hi in ((0,43),(86,W)):
            body=red=0
            for y in range(H):
                for x in range(lo,hi):
                    body+=p[x,y]==BODY; red+=p[x,y]==RED
            out.append({"present":body>=50,"red":red>=10})
        return out

def predict(root):
    obs=read(root/"observations.json"); rows=[]
    cache={}
    def get(h):
        if h not in cache: cache[h]=detect(root,h)
        return cache[h]
    for o in obs:
        first,hidden,last=map(get,o["frames"])
        seed=o["seed_side"]
        if not first[seed]["present"]: raise ValueError("seed missing")
        if any(z["present"] for z in hidden): raise ValueError("occlusion fixture invalid")
        candidates=[j for j,z in enumerate(last) if z["present"]]
        nearest=seed if seed in candidates else None
        unique=[j for j in candidates if last[j]["red"]]
        seed_unique=first[seed]["red"] and not first[1-seed]["red"]
        cue=unique[0] if seed_unique and len(unique)==1 else None
        # A visual cue is evidence, not proof of persistent physical identity.
        # Without a trusted immutable identity channel we expose the proposed
        # assignment separately and do not assert identity as observed.
        state="unobserved" if not candidates else ("reacquired_candidate" if cue is not None else "ambiguous")
        rows.append({"id":o["id"],"nearest":nearest,"unique_cue":cue,"identity_assertion":None,
                     "state_history":["seeded","unobserved",state],"visible_sides":candidates})
    dump(root/"predictions.json",{"observations_sha256":sha((root/"observations.json").read_bytes()),"rows":rows})
    print(json.dumps({"cases":len(rows),"prediction_sha256":sha((root/"predictions.json").read_bytes())}))

def score(root):
    obs=read(root/"observations.json"); truth=read(root/"truth.json"); pred=read(root/"predictions.json")
    if pred["observations_sha256"]!=sha((root/"observations.json").read_bytes()): raise ValueError("observation mismatch")
    def index(rows):
        result={o["id"]:o for o in rows}
        if len(result)!=len(rows): raise ValueError("duplicate IDs")
        return result
    oi,ti,pi=index(obs),index(truth),index(pred["rows"])
    if not oi.keys()==ti.keys()==pi.keys(): raise ValueError("case mismatch")
    result={}; groups={}
    for cid,g in ti.items():
        p=pi[cid]; groups.setdefault(g["pair"],[]).append(cid)
        a=result.setdefault(g["scenario"],{"n":0,"identical_histories":0,"pairs":0,"same_policy_on_identical":0,"both_visible":0,"middle_unobserved":0,"policies":{m:{"correct":0,"wrong":0,"abstain":0} for m in ("nearest","unique_cue","identity_assertion")}})
        a["n"]+=1; a["both_visible"]+=p["visible_sides"]==[0,1]; a["middle_unobserved"]+=p["state_history"][1]=="unobserved"
        for m,v in a["policies"].items():
            v["abstain" if p[m] is None else "correct" if p[m]==g["target_side"] else "wrong"]+=1
    for pair,ids in groups.items():
        if len(ids)!=2 or {ti[i]["target_side"] for i in ids}!={0,1}: raise ValueError("unbalanced counterfactual")
        a=result[ti[ids[0]]["scenario"]]; a["pairs"]+=1
        x,y=(oi[i] for i in ids)
        same=x["frames"]==y["frames"] and x["seed_side"]==y["seed_side"]
        a["identical_histories"]+=same
        if same:
            # Hashes refer to actual verified PNG bytes; compare outputs ignoring ID.
            a["same_policy_on_identical"]+=all(pi[ids[0]][m]==pi[ids[1]][m] for m in ("nearest","unique_cue","identity_assertion","state_history"))
    out={"scope":"synthetic pixel counterfactual; no physical or human result","seed":SEED,"pairs_per_scenario":PAIRS,"prediction_sha256":sha((root/"predictions.json").read_bytes()),"truth_sha256":sha((root/"truth.json").read_bytes()),"summary":result}
    dump(root/"score.json",out); print(json.dumps(out))

def main():
    p=argparse.ArgumentParser(); p.add_argument("mode",choices=("generate","predict","score")); p.add_argument("root",type=Path); a=p.parse_args()
    globals()[a.mode](a.root)
if __name__=="__main__": main()
