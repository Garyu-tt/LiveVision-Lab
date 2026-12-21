"""R06 geometry-only ablation of frozen R04/R05 tracks; spent apparatus."""
import argparse, hashlib, json, math
from pathlib import Path
import numpy as np
import r04_seeded_template as old
ROOT=Path(__file__).resolve().parents[1]
P=ROOT/'results/r06_geometry_predictions.json'
S=ROOT/'results/r06_geometry_score.json'
FILES=['r04_seeded_template.json','r05_rotation_predictions.json']
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def load(p): return json.loads(p.read_text(encoding='utf-8'))
def save(p,obj):
    with p.open('x',encoding='utf-8') as f: json.dump(obj,f,indent=2,allow_nan=False)
def point(r):
    if r['x'] is None:
        assert r['y'] is None
        return None
    xy=(r['x'],r['y'])
    assert all(math.isfinite(x) for x in xy)
    return xy
def gate(a,b,length,tol):
    return a is None or b is None or abs(math.dist(a,b)-length)<=tol
def select(a,b,length,tol,mode):
    out=list(b if mode=='r05_gate' else a)
    src=['r05' if mode=='r05_gate' else 'r04']*2
    src=[s if p is not None else 'missing' for s,p in zip(src,out)]
    if not gate(*out,length,tol):
        return [None,None],['geometry_reject']*2
    if mode=='r04_fallback' and sum(p is None for p in out)==1:
        j=out.index(None)
        if b[j] is not None and gate(out[1-j],b[j],length,tol):
            out[j]=b[j]; src[j]='r05_fallback'
    return out,src
def fixtures():
    assert select([(0,0),(0,100)],[None,None],100,20,'r04_gate')[0]==[(0,0),(0,100)]
    assert select([(0,0),(0,0)],[None,None],100,20,'r04_gate')[0]==[None,None]
    assert select([(0,0),None],[None,(0,100)],100,20,'r04_fallback')[0]==[(0,0),(0,100)]
    assert select([(0,0),None],[None,(0,50)],100,20,'r04_fallback')[0]==[(0,0),None]
    assert select([None,None],[(0,0),(0,100)],100,20,'r04_fallback')[0]==[None,None]
    assert gate((0,0),(0,120),100,20) and not gate((0,0),(0,120.01),100,20)
def inputs():
    a,b=[load(ROOT/'results'/p) for p in FILES]
    for obj in (a,b): assert old.digest(obj['tracks'])==obj['predictions_sha256']
    assert a['video_sha256']==b['video_sha256']
    names=list(a['tracks']); assert names==list(b['tracks']) and len(names)==2
    for obj in (a,b):
        for n in names: assert [r['frame'] for r in obj['tracks'][n]]==list(range(1402))
    return a,b,names
def predict():
    fixtures()
    a,b,names=inputs()
    seed=[point(a['tracks'][n][0]) for n in names]
    assert seed==[point(b['tracks'][n][0]) for n in names]
    length=math.dist(*seed)
    tracks={}
    for mode in ('r04_gate','r05_gate','r04_fallback'):
        for tol in (20.,40.):
            key=f'{mode}_{int(tol)}'; tracks[key]={n:[] for n in names}
            for i in range(1402):
                ap=[point(a['tracks'][n][i]) for n in names]
                bp=[point(b['tracks'][n][i]) for n in names]
                xy,src=select(ap,bp,length,tol,mode)
                for j,n in enumerate(names):
                    p=xy[j]
                    tracks[key][n].append(dict(frame=i,x=None if p is None else p[0],
                        y=None if p is None else p[1],source=src[j]))
    out=dict(scope='spent R04 apparatus; geometry postprocessing only',
        code_sha256=sha(Path(__file__)),input_sha256={f:sha(ROOT/'results'/f) for f in FILES},
        input_prediction_digests=[a['predictions_sha256'],b['predictions_sha256']],
        seed_link_native_px=length,guard_assertions='6 passed',tracks=tracks,
        predictions_sha256=old.digest(tracks))
    save(P,out)
    print(json.dumps({k:out[k] for k in ('predictions_sha256','seed_link_native_px','guard_assertions')}))
def score(data):
    pred=load(P)
    assert pred['code_sha256']==sha(Path(__file__))
    assert pred['predictions_sha256']==old.digest(pred['tracks'])
    old.DATA=data
    truth=old.refs(False); names=list(truth)
    length=pred['seed_link_native_px']
    errors_link=[abs(math.dist(truth[names[0]][i],truth[names[1]][i])-length)
                 for i in sorted(set(truth[names[0]])&set(truth[names[1]])) if i]
    sets=dict(pred['tracks'])
    for k,f in zip(('r04_baseline','r05_baseline'),FILES):
        p=ROOT/'results'/f
        assert sha(p)==pred['input_sha256'][f]
        obj=load(p); assert old.digest(obj['tracks'])==obj['predictions_sha256']
        sets[k]=obj['tracks']
    result={}
    for key,tracks in sets.items():
        stats={}
        for n,rows in tracks.items():
            other=next(j for j in names if j!=n)
            good=bad=missing=large=swap=extra=fb=fb_good=0
            errors=[]
            for row in rows[1:]:
                i=row['frame']; p=point(row)
                if i not in truth[n]:
                    extra+=p is not None; continue
                if p is None: missing+=1; continue
                e=math.dist(p,truth[n][i]); errors.append(e)
                ok=e<=10; good+=ok; bad+=not ok; large+=e>100
                swap+=not ok and i in truth[other] and math.dist(p,truth[other][i])<=10
                if row.get('source')=='r05_fallback': fb+=1; fb_good+=ok
            assert good+bad+missing==len(truth[n])-1
            stats[n]=dict(n=good+bad+missing,good=good,bad=bad,abstain=missing,
                error_gt_100=large,wrong_near_other=swap,accepted_without_reference=extra,
                fallback_accepted=fb,fallback_good=fb_good,
                median_accepted_error=None if not errors else float(np.median(errors)))
        total={k:sum(v[k] for v in stats.values()) for k in
            ('n','good','bad','abstain','error_gt_100','wrong_near_other','fallback_accepted','fallback_good')}
        total['success_all']=total['good']/total['n']
        total['coverage']=(total['good']+total['bad'])/total['n']
        total['accepted_accuracy']=total['good']/max(1,total['good']+total['bad'])
        result[key]=dict(total=total,tracks=stats)
    out=dict(scope='development-only replay; not independent or new physical evidence',
        prediction_digest=pred['predictions_sha256'],seed_link_native_px=length,
        reference_link_diagnostic=dict(n=len(errors_link),median=float(np.median(errors_link)),
            p95=float(np.percentile(errors_link,95)),within_20=sum(e<=20 for e in errors_link),
            within_40=sum(e<=40 for e in errors_link)),variants=result)
    save(S,out)
    print(json.dumps({'reference_link_diagnostic':out['reference_link_diagnostic'],
        'totals':{k:v['total'] for k,v in result.items()}}))
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('phase',choices=['predict','score'])
    p.add_argument('--data',type=Path)
    a=p.parse_args()
    if a.phase=='predict': predict()
    else:
        if a.data is None: p.error('--data required for score')
        score(a.data)
