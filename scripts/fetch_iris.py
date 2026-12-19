"""Download only the fixed 263.7 MB licensed IRIS pilot, with SHA verification."""
import argparse
import concurrent.futures
import hashlib
import json
from pathlib import Path
import urllib.request

REPO = "rasulkhanbayov/IRIS"
REVISION = "d880e23bdd462f9f64e09fada43d250ac309cfa2"
TAKES = {"01", "02", "03", "06", "08", "10"}


def sha(path):
    h=hashlib.sha256()
    with path.open('rb') as f:
        for data in iter(lambda:f.read(1024*1024),b''):
            h.update(data)
    return h.hexdigest()


def metadata(url):
    with urllib.request.urlopen(url,timeout=60) as response:
        data=response.read(1_000_001)
    if len(data)>1_000_000:
        raise ValueError('Metadata exceeded size bound')
    return data


def run(destination):
    destination.mkdir(parents=True,exist_ok=True)
    pinned=Path(__file__).resolve().parents[1]/'experiments/iris_pilot_manifest.json'
    specification=json.loads(pinned.read_text())
    if specification['dataset']!=REPO or specification['revision']!=REVISION:
        raise ValueError('Unexpected public dataset manifest')
    base=f'https://huggingface.co/datasets/{REPO}/resolve/{REVISION}/'
    for item in specification['metadata_files']:
        local=destination/item['path']
        existing=local.read_bytes() if local.exists() else None
        data=existing if existing is not None and hashlib.sha256(existing).hexdigest()==item['sha256'] else metadata(base+item['source_path'])
        if len(data)!=item['size'] or hashlib.sha256(data).hexdigest()!=item['sha256']:
            raise ValueError('Dataset metadata does not match pinned bytes')
        if item['source_path']=='README.md' and 'license: cc-by-nc-4.0' not in data.decode():
            raise ValueError('Expected noncommercial research license was not confirmed')
        partial=local.with_suffix(local.suffix+'.part')
        partial.write_bytes(data)
        partial.replace(local)
    items=specification['files']
    allowed={f'Dropping_ball/{setting}/{take}.mp4' for setting in ('drop_50','drop_150') for take in TAKES}
    if len(items)!=12 or {x['path'] for x in items}!=allowed or sum(x['size'] for x in items)>264_000_000:
        raise ValueError('Expected twelve files within the 264 MB cap')
    if len({x['lfs']['oid'] for x in items})!=len(items):
        raise ValueError('Selected source hashes are not unique')

    def fetch(item):
        path=destination/'media'/item['path']
        path.parent.mkdir(parents=True,exist_ok=True)
        expected=item['lfs']['oid']
        if path.exists() and path.stat().st_size==item['size'] and sha(path)==expected:
            return {**item,'status':'verified_existing','local_path':str(path)}
        url=base+item['path']
        partial=path.with_suffix('.part')
        try:
            with urllib.request.urlopen(url,timeout=90) as response,partial.open('wb') as f:
                total=0
                for block in iter(lambda:response.read(1024*1024),b''):
                    total+=len(block)
                    if total>item['size']:
                        raise ValueError('Source exceeds advertised byte count')
                    f.write(block)
            if total!=item['size'] or sha(partial)!=expected:
                raise ValueError('Downloaded content differs from published SHA-256/size')
            partial.replace(path)
            print('verified',item['path'],total,flush=True)
            return {**item,'status':'downloaded_verified','local_path':str(path),'url':url}
        except Exception as exc:
            return {**item,'status':'failed','error':str(exc),'url':url}
    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
        rows=list(pool.map(fetch,items))
    manifest={'dataset':REPO,'revision':REVISION,'license':'CC-BY-NC-4.0',
        'attribution':'Rasul Khanbayov, Mohamed Rayan Barhdadi, Erchin Serpedin, Hasan Kurban (2026), IRIS, ECCV, doi:10.1007/978-3-032-37324-3_20',
        'source_kind':'real_physical_video_external_retrospective',
        'acquisition_selection':'01,02 development;03,06,08,10 heldout; both settings.',
        'files':rows}
    (destination/'download_manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
    failed=[x['path'] for x in rows if x['status']=='failed']
    if failed:
        raise RuntimeError(f'Download incomplete; failed entries recorded: {failed}')
    print('verified_files',len(rows),'total_bytes',sum(x['size'] for x in rows))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--destination',type=Path,required=True)
    run(p.parse_args().destination.resolve())
