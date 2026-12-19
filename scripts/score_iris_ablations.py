"""Score committed stress-test predictions without refitting any estimator."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from livevision.statistics import evaluate_trials


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def score(out):
    if not (out/'results.json').exists():
        raise ValueError('Primary independent predictions must be committed first')
    predictions=out/'ablation/predictions.json'
    commitment=json.loads((out/'ablation/prediction_commitment.json').read_text())
    if sha(predictions)!=commitment['sha256']:
        raise ValueError('Ablation predictions changed after commitment')
    truth=json.loads((out/'private/ground_truth.json').read_text())
    frozen=json.loads((out/'protocol_frozen.json').read_text())
    if sha(out/'private/ground_truth.json')!=frozen['truth_commitment_sha256']:
        raise ValueError('Committed truth changed')
    labels={x['trial_id']:x for x in truth}
    rows=json.loads(predictions.read_text())
    groups={}
    for row in rows:
        groups.setdefault(row['condition'],[]).append({**row,
            'y_true':labels[row['trial_id']]['y_true'],
            'session_id':labels[row['trial_id']]['session_id']})
    baseline=json.loads((out/'predictions_cv_frozen.json').read_text())['cv_motion']
    b0={x['trial_id']:x['p'] for x in baseline}
    b1={x['trial_id']:x['p'] for x in groups['width320_fps60']}
    if b0!=b1:
        raise ValueError('Repeated source baseline is not reproducible')
    metrics={}
    for name,trials in groups.items():
        if len(trials)!=len(labels) or {x['trial_id'] for x in trials}!=set(labels):
            raise ValueError('Conditions must retain exactly the same eight source clips')
        metrics[name]=evaluate_trials(trials,iid=False,bootstrap_samples=2000,seed=1901226)
        metrics[name]['preprocessing_or_sampling_failures']=sum(bool(x.get('error')) for x in trials)
    result={'experiment_id':'IRIS-P01-ablation','metrics':metrics,'trials':groups,
        'conditions_are_paired_repeated_measurements':True,
        'n_independent_source_units':8,'full_source_baseline_predictions_repeated_identically':True,
        'no_model_retuning':True,'iid_inference_suppressed':True,
        'caveat':'Only two class-confounded capture setups. At 15 fps the fixed 50 ms estimator abstains when fewer than two observations exist; this is not a universal impossibility result.',
        'predictions_sha256':commitment['sha256']}
    (out/'ablation/results.json').write_text(json.dumps(result,indent=2,allow_nan=False)+'\n')
    print(json.dumps({k:{'correct':v['n_correct'],'n':v['n_trials'],'brier':v['brier_score'],
        'failures':v['preprocessing_or_sampling_failures'],'coverage':v['selective']['coverage']} for k,v in metrics.items()},indent=2))


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True)
    score(p.parse_args().output.resolve())
