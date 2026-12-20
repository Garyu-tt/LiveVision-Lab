"""Post-reveal R05 identity-confusion diagnostic; no threshold tuning."""
import argparse,json
from pathlib import Path
import numpy as np
import r04_seeded_template as old
ROOT=Path(__file__).resolve().parents[1]
def main(data):
    old.DATA=data
    p=json.loads((ROOT/'results/r05_rotation_predictions.json').read_text(encoding='utf-8'))
    assert p['predictions_sha256']==old.digest(p['tracks'])
    truth=old.refs(False); result={}
    for name,rows in p['tracks'].items():
        other=next(k for k in truth if k!=name)
        wrong=wrong_near_other=wrong_other_available=catastrophic=0
        first_catastrophic=None; run=longest=0
        for r in rows[1:]:
            i=r['frame']
            if i not in truth[name] or r['x'] is None:
                run=0; continue
            xy=np.array([r['x'],r['y']])
            e=float(np.linalg.norm(xy-truth[name][i]))
            if e>10:
                wrong+=1
                if i in truth[other]:
                    wrong_other_available+=1
                    wrong_near_other+=float(np.linalg.norm(xy-truth[other][i]))<=10
            if e>100:
                catastrophic+=1; run+=1; longest=max(longest,run)
                if first_catastrophic is None: first_catastrophic=i
            else: run=0
        result[name]=dict(wrong=wrong,wrong_other_reference_available=wrong_other_available,
             wrong_within_10_px_of_other=wrong_near_other,errors_over_100_px=catastrophic,
             first_error_over_100_px_frame=first_catastrophic,
             longest_consecutive_error_over_100_px=longest)
    out=dict(scope='post-reveal descriptive diagnostic, not independent evidence',prediction_digest=p['predictions_sha256'],tracks=result)
    with (ROOT/'results/r05_identity_diagnostic.json').open('x',encoding='utf-8') as f: json.dump(out,f,indent=2,allow_nan=False)
    print(json.dumps(out))
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--data',type=Path,required=True);main(a.parse_args().data)
