"""R10: fixed R04 NCC kernel transfer to separate GPLv3 pulley image sequence.
Local source archive; only first annotation used for prediction.
No physical hidden-state or human benchmark. Original R04 kernel unchanged.
"""
import argparse, hashlib, io, json, re, zipfile
from pathlib import Path
import xml.etree.ElementTree as ET
import numpy as np
from PIL import Image

ARCHIVE_HASH='3186e37020addd11e67a866d8221bdd2d0fbc2d0e78b83c83620c1c3ba011ecc'
CFG={'width':360,'height':640,'patch_radius':9,'search_radius':40,'min_ncc':0.65,'min_margin':0.03,'peak_exclusion':5,'min_std':5.0,'tolerance_native_px':10.0}
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def digest(v): return hashlib.sha256(json.dumps(v,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()
def prop(o,n): return next(p for p in o if p.get('name')==n)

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

def write(path, data):
    with path.open('x',encoding='utf-8') as f:
        json.dump(data,f,sort_keys=True,separators=(',',':'),allow_nan=False)
        f.write('\n')

def refs(z, seed_only):
    root=ET.fromstring(z.read('FallingYo-yo.trk'))
    clip=next(o for o in root.iter('object') if str(o.get('class')).endswith('.VideoClip'))
    assert [int(prop(clip,n).text) for n in ('video_framecount','startframe','stepsize','stepcount')]==[91,0,1,91]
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
            x,y=[float(prop(v,k).text) for k in ('x','y')]
            assert idx not in rows and 0<=idx<91 and np.isfinite([x,y]).all() and 0<=x<720 and 0<=y<1280
            rows[idx]=[x,y]
        assert 0 in rows
        result[name]=rows
    assert len(result)==3
    return result

def predict(root):
    p=root/'pulley.trz'; assert sha(p)==ARCHIVE_HASH
    w,h=CFG['width'],CFG['height']; r=CFG['patch_radius']
    with zipfile.ZipFile(p) as z:
        seeds=refs(z,True); tracks={n:[] for n in seeds}; state={}
        for i in range(91):
            raw=z.read(f'videos/FallingYo-yo{i:02d}.jpg')
            with Image.open(io.BytesIO(raw)) as im:
                assert im.size==(720,1280)
                f=np.asarray(im.convert('L').resize((w,h),Image.Resampling.BILINEAR))
            for n in seeds:
                if i==0:
                    x,y=seeds[n][0]; cx,cy=round((x+0.5)/2-0.5),round((y+0.5)/2-0.5)
                    assert r<=cx<w-r and r<=cy<h-r
                    tpl=f[cy-r:cy+r+1,cx-r:cx+r+1].astype(float); tpl-=tpl.mean()
                    if tpl.std()<CFG['min_std']: tpl=None
                    state[n]=[(cx,cy),tpl]; xy=(cx,cy); best=margin=None; reason='reference_seed_excluded'
                else:
                    last,tpl=state[n]; xy,best,margin,reason=locate(f,last,tpl)
                    if xy is not None: state[n][0]=xy
                tracks[n].append({'frame':i,'x':None if xy is None else 2*xy[0]+0.5,'y':None if xy is None else 2*xy[1]+0.5,'ncc':best,'margin':margin,'reason':reason})
    out={'scope':'separate apparatus seeded NCC engineering transfer; no H1/H2','source_sha256':ARCHIVE_HASH,'config':CFG,'code_sha256':sha(Path(__file__)),'predictions_sha256':digest(tracks),'tracks':tracks}
    write(root/'predictions.json',out)
    print(json.dumps({'predictions_sha256':out['predictions_sha256'],'file_sha256':sha(root/'predictions.json'),'accepted':{n:sum(r['reason']=='accepted' for r in rows) for n,rows in tracks.items()}}))

def score(root):
    p=root/'pulley.trz'; assert sha(p)==ARCHIVE_HASH
    data=json.loads((root/'predictions.json').read_text(encoding='utf-8'))
    assert data['predictions_sha256']==digest(data['tracks']) and data['code_sha256']==sha(Path(__file__))
    with zipfile.ZipFile(p) as z: truth=refs(z,False)
    out={}
    for n,rows in data['tracks'].items():
        ref=truth[n]; annotated=set(ref)-{0}; errors=[]; static=[]; missing=0; extra=0
        for r in rows[1:]:
            i=r['frame']
            if i not in annotated:
                extra+=r['x'] is not None
                continue
            static.append(float(np.linalg.norm(np.array(ref[0])-ref[i])))
            if r['x'] is None: missing+=1
            else: errors.append(float(np.linalg.norm(np.array([r['x'],r['y']])-ref[i])))
        out[n]={'reference_frames':len(annotated),'accepted':len(errors),'abstained':missing,'accepted_without_ref':extra,'correct_within_10px':sum(e<=10 for e in errors),'wrong':sum(e>10 for e in errors),'gross_over_100px':sum(e>100 for e in errors),'static_seed_correct_within_10px':sum(e<=10 for e in static),'median_accepted_error_px':float(np.median(errors)) if errors else None}
    result={'scope':'external image annotations, one physical recording, no independent sensor or human comparison','predictions_file_sha256':sha(root/'predictions.json'),'prediction_digest':data['predictions_sha256'],'source_sha256':ARCHIVE_HASH,'tracks':out}
    write(root/'score.json',result); print(json.dumps(result))

if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('phase',choices=['predict','score']); p.add_argument('root',type=Path); a=p.parse_args()
    globals()[a.phase](a.root)
