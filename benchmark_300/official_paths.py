"""Local official-run archive. Offline reporting only."""
import json
from pathlib import Path
from release_lock import verify,digest
RELEASE='7e7edac15c0cd05fc48da894b86ef0c863ee237204409768d7688d689cbdd8b0'
ROOT=Path(__file__).resolve().parent
OUT=ROOT.parent.parent/'traffic300_official_rc2'

def save(path,data):
    path.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n','utf8',newline='\n')
