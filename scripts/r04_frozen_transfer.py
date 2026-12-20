"""R04 cross-apparatus transfer of frozen R03 detector; no reference read here."""
import hashlib,json,subprocess,zipfile,sys
from pathlib import Path
import numpy as np
from morpheus_pixel_r03 import detect,CONFIG,digest
ROOT=Path(__file__).resolve().parents[1]
src=ROOT/'data/r04/source.trz'
expected='625fc0f3fc863b9ec0aa02dc8dfc629c3d5a72b0ed638bb99ab41427c40ae9c2'
assert hashlib.sha256(src.read_bytes()).hexdigest()==expected
with zipfile.ZipFile(src) as z:
    names=[n for n in z.namelist() if n.lower().endswith('.mp4')]
    assert len(names)==1
    video=z.read(names[0])
p=src.parent/'source.mp4'
if p.exists(): assert p.read_bytes()==video
else: p.write_bytes(video)
probe=json.loads(subprocess.check_output(['ffprobe','-v','error','-select_streams','v:0','-show_streams','-show_frames','-show_entries','stream=width,height:frame=best_effort_timestamp_time','-of','json',str(p)]))
pts=np.array([float(f['best_effort_timestamp_time']) for f in probe['frames']])
assert len(pts)>0 and len(pts)<2000 and np.isfinite(pts).all() and (np.diff(pts)>0).all()
w,h=CONFIG['width'],CONFIG['height']
raw=subprocess.check_output(['ffmpeg','-v','error','-i',str(p),'-map','0:v:0','-an','-vf',f'scale={w}:{h}','-fps_mode','passthrough','-f','rawvideo','-pix_fmt','rgb24','pipe:1'])
assert len(raw)==len(pts)*w*h*3
records=[{'frame':i,'t':float(t),**detect(f)} for i,(t,f) in enumerate(zip(pts,np.frombuffer(raw,np.uint8).reshape(-1,h,w,3)))]
result={'source':'https://www.compadre.org/osp/items/detail.cfm?ID=15023','source_archive_sha256':expected,'video_sha256':hashlib.sha256(video).hexdigest(),'original_dimensions':probe['streams'][0],'detector_code_sha256':hashlib.sha256((Path(__file__).parent/'morpheus_pixel_r03.py').read_bytes()).hexdigest(),'config':CONFIG,'records':records,'records_sha256':digest(records),'scope':'Frozen R03 cross-apparatus stress only; no reference positions accessed, not LV-P01.'}
with (ROOT/'results/r04_frozen_transfer.json').open('x',encoding='utf-8') as f: json.dump(result,f,indent=2,allow_nan=False)
from collections import Counter
print(json.dumps({'frames':len(records),'reasons':Counter(r['reason'] for r in records),'records_sha256':result['records_sha256'],'original_dimensions':result['original_dimensions']}))
