"""Export numeric research summaries without videos, NPZs or private host paths."""
import argparse
import json
from pathlib import Path


def load(path):
    return json.loads(path.read_text())


def save(path,data):
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(data,indent=2,allow_nan=False)+'\n')


def metrics(data):
    fields=('n_trials','n_sessions','n_correct','accuracy','balanced_accuracy',
            'brier_score','log_loss','ece','confusion_matrix','label_counts',
            'selective','latency_ms','warnings')
    return {k:v for k,v in data.items() if k in fields}


def export(run,source,destination):
    result=load(run/'results.json')
    ablation=load(run/'ablation/results.json')
    protocol=load(run/'protocol_frozen.json')
    truth=load(run/'private/ground_truth.json')
    source_to_id={row['source']:row['trial_id'] for row in truth}
    clean_trials={name:[{k:v for k,v in row.items() if k in
        ('trial_id','y_true','session_id','p','abstain','latency_ms','predictor_only_latency_ms')}
        for row in rows] for name,rows in result['trials'].items()}
    clean={'experiment_id':result['experiment_id'],
        'observation_kind':'Silhouettes derived from measured radii in real external IRIS videos; not raw-video VLM inputs and not a physical simulation',
        'development_clips':4,'heldout_source_clips':8,'capture_setups':2,
        'human_observer_count':0,'new_physical_apparatus_built':False,
        'superhuman_claim_supported':False,'causal_hidden_height_claim_supported':False,
        'independent_session_generalization_supported':False,
        'inferential_uncertainty':'Not established: two capture setups confounded with class. IID p-values suppressed; a degenerate success-only bootstrap interval is not evidence of certainty.',
        'headline_limit':'Descriptive pilot scores only. Public dataset contamination is not excluded for the native assistant.',
        'metrics':{name:metrics(value) for name,value in result['metrics'].items()},
        'trials':clean_trials,
        'external_prediction_sha256':{name:value['sha256'] for name,value in result['external_predictions'].items()},
        'algorithm_prediction_sha256':result['algorithm_prediction_sha256'],
        'protocol_sha256':result['protocol_sha256'],
        'v1_local_adapter_issue':'Bare A/B token score omitted whitespace-prefixed variants and can disagree with generated answer. Original retained as failed scoring-adapter experiment; v2 separately frozen.',
        'native_probability_semantics':'Subjective predeclared .15/.85 forecasts; not demonstrated calibration',
        'classical_probability_semantics':'Fixed uncalibrated .25/.75 outputs',
        'local_model_probability_semantics':'Conditional A/B token-family likelihood, not calibrated posterior'}
    save(destination/'summary.json',clean)
    save(destination/'protocol_frozen.json',protocol)
    save(destination/'ablation_protocol.json',load(run/'ablation/protocol.json'))
    save(destination/'ablation_summary.json',{
        'experiment_id':ablation['experiment_id'],'same_source_units_per_condition':8,
        'condition_trial_evaluations':56,'new_independent_trials_created':0,
        'full_source_baseline_predictions_repeated_identically':ablation['full_source_baseline_predictions_repeated_identically'],
        'fitting_repeated_on_heldout_data':False,'caveat':ablation['caveat'],
        'predictions_sha256':ablation['predictions_sha256'],
        'metrics':{name:{**metrics(value),'preprocessing_or_sampling_failures':value['preprocessing_or_sampling_failures']}
                   for name,value in ablation['metrics'].items()},'trials':ablation['trials']})
    download=load(source/'download_manifest.json')
    files=[]
    for item in download['files']:
        rel=item['path'];take=Path(rel).stem
        files.append({'source_relative_path':rel,'trial_id':source_to_id.get(rel),
            'role':'development' if take in ('01','02') else 'heldout',
            'sha256':item['lfs']['oid'],'bytes':item['size'],
            'source_url':f"https://huggingface.co/datasets/{download['dataset']}/resolve/{download['revision']}/{rel}"})
    save(destination/'dataset_manifest.json',{
        'dataset':download['dataset'],'revision':download['revision'],'license':download['license'],
        'attribution':download['attribution'],'total_source_bytes':sum(x['bytes'] for x in files),
        'source_files':files,'publication_contains_source_videos':False,
        'future_use':'This published heldout set is spent; use new sessions for confirmation'})
    save(destination/'reproducibility.json',{
        'normalized_first_frames':load(run/'blind_static/audit.json'),
        'frozen_source_hashes':load(run/'frozen_sources/SHA256.json'),
        'post_experiment_hardening':{k:v for k,v in load(run/'post_experiment_hardening.json').items() if k!='original_frozen_sources'},
        'artifact_recovery':[{'trial_id':row['trial_id'],'failure':'missing_static_output_directory',
            'canonical_frames_bit_identical':row['canonical_frames_bit_identical']} for row in load(run/'recovery_log.json')]})
    for directory in ('local_vlm_run01','local_vlm_run02_whitespace','local_vlm_repeat_first'):
        path=run/directory/'COMMITTED.json'
        if path.exists():save(destination/(directory+'_commitment.json'),load(path))
    print('published_numeric_summaries',destination)


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--run',type=Path,required=True)
    p.add_argument('--source',type=Path,required=True)
    p.add_argument('--destination',type=Path,required=True)
    a=p.parse_args();export(a.run.resolve(),a.source.resolve(),a.destination.resolve())
