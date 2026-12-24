"""Separate execution lock; does not replace the approved dataset snapshot."""
import hashlib
import json
import platform
import sys
from importlib.metadata import version
from pathlib import Path

ROOT=Path(__file__).resolve().parent
LOCK=ROOT/'execution.lock.json'

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def snapshot():
    old=json.loads((ROOT/'dataset/manifest.json').read_text('utf8'))
    for name,expected in old['sha256'].items():
        if digest(ROOT.parent/name)!=expected:
            raise ValueError('Dataset or base version changed: '+name)
    files=['dataset/manifest.json','contract.py','journal.py','release_lock.py','pipeline.py',
           'policy.json','replay_summary.json','test_pipeline.py','replay.py','requirements-rc2.txt','EXECUTION.md',
           '../kaggle_it_adapter.py','../benchmark.py','../requirements-kaggle.txt']
    packages=['jsonschema','requests','kaggle','openpyxl','networkx','scikit-learn','numpy','scipy','truststore']
    return dict(release='traffic300-offline-rc2',python=platform.python_version(),
                packages={k:version(k) for k in packages},
                sha256={name:digest(ROOT/name) for name in files})

def verify():
    if not __debug__ or snapshot()!=json.loads(LOCK.read_text('utf8')):
        raise RuntimeError('Execution lock mismatch. Do not resume under a new version.')
    return digest(LOCK)

if __name__=='__main__':
    if sys.argv[1:]==['--create']:
        data=snapshot()
        with LOCK.open('x',encoding='utf8',newline='\n') as fp:
            json.dump(data,fp,ensure_ascii=False,indent=2)
            fp.write('\n')
    print(verify())
