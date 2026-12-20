"""R04 seeded fixed-template baseline, exploratory cross-apparatus tracking.
Only frame-zero reference centers are used for prediction; later references
are accessed in a distinct scoring invocation. No reseeding or template updates.
"""
import argparse, hashlib, json, subprocess, zipfile, re
from pathlib import Path
import xml.etree.ElementTree as ET
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
DATA=ROOT/'data/r04'
RESULT=ROOT/'results/r04_seeded_template.json'
SCORE=ROOT/'results/r04_reference_score.json'
ARCHIVE_HASH='625fc0f3fc863b9ec0aa02dc8dfc629c3d5a72b0ed638bb99ab41427c40ae9c2'
CFG={'width':640,'height':360,'patch_radius':9,'search_radius':40,'min_ncc':0.65,'min_margin':0.03,'peak_exclusion':5,'min_std':5.0,'tolerance_native_px':10.0}
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def digest(v): return hashlib.sha256(json.dumps(v,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()
def prop(o,n): return next(p for p in o if p.get('name')==n)
def refs(seed_only):
    assert sha(DATA/'source.trz')==ARCHIVE_HASH
    with zipfile.ZipFile(DATA/'source.trz') as z:
        xml=z.read(next(n for n in z.namelist() if n.endswith('.trk')))
    root=ET.fromstring(xml)
    clip=next(o for o in root.iter('object') if str(o.get('class')).endswith('.VideoClip'))
    assert [int(prop(clip,n).text) for n in ('video_framecount','startframe','stepsize','stepcount')]==[1402,0,1,1402]
    result={}
    for o in root.iter('object'):
        if not str(o.get('class')).endswith('.PointMass'): continue
        name=prop(o,'name').text
        rows={}
        for p in prop(o,'framedata'):
            m=re.fullmatch(r'\[(\d+)\]',p.get('name',''))
            if not m: continue
            idx=int(m.group(1))
            if seed_only and idx!=0: continue
            v=p.find('object')
            if v is None: continue
            assert idx not in rows and 0<=idx<1402
            x,y=[float(prop(v,k).text) for k in ('x','y')]
            assert np.isfinite([x,y]).all() and 0<=x<1280 and 0<=y<720
            rows[idx]=[x,y]
        assert 0 in rows
        result[name]=rows
    assert len(result)==2
    return result
def win_sum(a,h,w):
    i=np.pad(a,((1,0),(1,0))).cumsum(0).cumsum(1)
    return i[h:,w:]-i[:-h,w:]-i[h:,:-w]+i[:-h,:-w]
def locate(frame,last,tpl):
    h,w=frame.shape; r=CFG['patch_radius']; s=CFG['search_radius']
    cx,cy=last
    l=max(0,cx-s-r); u=min(w,cx+s+r+1)
    t=max(0,cy-s-r); b=min(h,cy+s+r+1)
    a=frame[t:b,l:u].astype(np.float64); k=2*r+1
    if min(a.shape)<k or tpl is None: return None,None,None,'no_template_or_search_area'
    shape=(a.shape[0]+k-1,a.shape[1]+k-1)
    cross=np.fft.irfft2(np.fft.rfft2(a,s=shape,axes=(0,1))*np.fft.rfft2(tpl[::-1,::-1],s=shape,axes=(0,1)),s=shape,axes=(0,1))[k-1:a.shape[0],k-1:a.shape[1]]
    n=k*k
    sums=win_sum(a,k,k); energy=np.maximum(0,win_sum(a*a,k,k)-sums*sums/n)
    denom=np.sqrt(energy*(tpl*tpl).sum())
    ncc=np.full(cross.shape,-2.0)
    np.divide(cross,denom,out=ncc,where=energy>=n*CFG['min_std']**2)
    iy,ix=np.unravel_index(np.argmax(ncc),ncc.shape)
    best=float(ncc[iy,ix])
    q=ncc.copy(); e=CFG['peak_exclusion']
    q[max(0,iy-e):iy+e+1,max(0,ix-e):ix+e+1]=-2
    margin=best-float(q.max())
    if best<CFG['min_ncc']: return None,best,margin,'low_ncc'
    if margin<CFG['min_margin']: return None,best,margin,'ambiguous'
    return (int(ix+l+r),int(iy+t+r)),best,margin,'accepted'
def predict():
    seeds=refs(True)
    p=DATA/'source.mp4'
    frozen=json.loads((ROOT/'results/r04_frozen_transfer.json').read_text(encoding='utf-8'))
    assert sha(p)==frozen['video_sha256']
    w,h=CFG['width'],CFG['height']; r=CFG['patch_radius']
    # stream frames: memory bounded
    cmd=['ffmpeg','-v','error','-i',str(p),'-map','0:v:0','-an','-vf',f'scale={w}:{h}','-fps_mode','passthrough','-f','rawvideo','-pix_fmt','gray','pipe:1']
    proc=subprocess.Popen(cmd,stdout=subprocess.PIPE)
    tracks={name:[] for name in seeds}; state={}
    try:
        for i,rec in enumerate(frozen['records']):
            raw=proc.stdout.read(w*h)
            assert len(raw)==w*h
            f=np.frombuffer(raw,np.uint8).reshape(h,w)
            for name in seeds:
                if i==0:
                    x,y=seeds[name][0]
                    cx,cy=round((x+0.5)/2-0.5),round((y+0.5)/2-0.5)
                    assert r<=cx<w-r and r<=cy<h-r
                    tpl=f[cy-r:cy+r+1,cx-r:cx+r+1].astype(float)
                    tpl-=tpl.mean()
                    if tpl.std()<CFG['min_std']: tpl=None
                    state[name]=[(cx,cy),tpl]
                    xy=(cx,cy); best=margin=None; reason='reference_seed_excluded'
                else:
                    last,tpl=state[name]
                    xy,best,margin,reason=locate(f,last,tpl)
                    if xy is not None: state[name][0]=xy
                tracks[name].append({'frame':i,'t':rec['t'],'x':None if xy is None else 2*xy[0]+0.5,'y':None if xy is None else 2*xy[1]+0.5,'ncc':best,'margin':margin,'reason':reason})
        assert not proc.stdout.read(1) and proc.wait()==0
    finally:
        if proc.poll() is None: proc.kill();proc.wait()
    result={'scope':'exploratory fixed-template tracking; reference seeds only at frame zero; not physical hidden-state inference','source_archive_sha256':ARCHIVE_HASH,'video_sha256':sha(p),'config':CFG,'code_sha256':sha(Path(__file__)),'predictions_sha256':digest(tracks),'tracks':tracks}
    with RESULT.open('x',encoding='utf-8') as f: json.dump(result,f,allow_nan=False,indent=2)
    print(json.dumps({'predictions_sha256':result['predictions_sha256'],'accepted':{n:sum(r['reason']=='accepted' for r in rows) for n,rows in tracks.items()}}))
def score():
    data=json.loads(RESULT.read_text(encoding='utf-8'))
    assert data['predictions_sha256']==digest(data['tracks']) and data['code_sha256']==sha(Path(__file__))
    truth=refs(False)
    out={}
    for name,rows in data['tracks'].items():
        ref=truth[name]; annotated=set(ref)-{0}; errors=[]
        missing=[]; accepted_without_ref=0
        for r in rows[1:]:
            i=r['frame']
            if i not in annotated:
                accepted_without_ref+=r['x'] is not None
            elif r['x'] is None: missing.append(i)
            else: errors.append(float(np.linalg.norm(np.array([r['x'],r['y']])-ref[i])))
        n=len(annotated); ok=sum(e<=CFG['tolerance_native_px'] for e in errors)
        out[name]={'reference_frames_excluding_seed':n,'accepted_with_reference':len(errors),'abstained_with_reference':len(missing),'accepted_without_reference':accepted_without_ref,'within_10_native_px':ok,'within_10_native_px_all_annotated_fraction':ok/n,'median_error_accepted_native_px':None if not errors else float(np.median(errors)),'p95_error_accepted_native_px':None if not errors else float(np.percentile(errors,95))}
    result={'prediction_digest':data['predictions_sha256'],'source_archive_sha256':ARCHIVE_HASH,'reference_type':'external Tracker PointMass image-coordinate annotations; not instrumented independent truth','seed_excluded':True,'tracks':out,'limitations':['One video and two correlated points, not independent samples.','Reference may include tracking errors; alignment uses the archive frame indices.','No hidden lengths or human comparison.']}
    with SCORE.open('x',encoding='utf-8') as f: json.dump(result,f,allow_nan=False,indent=2)
    print(json.dumps(result))
if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('phase',choices=['predict','score']); a=p.parse_args()
    {'predict':predict,'score':score}[a.phase]()
