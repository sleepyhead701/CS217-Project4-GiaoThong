"""Transport boundary for Traffic 300. RC2 has no permission to start a live run."""
from pathlib import Path
import time
import json
from release_lock import verify
from journal import Journal,POLICY,Stop
from contract import CONFIG, HERE
from kaggle_it_adapter import auth,quota,proxy_url,MODELS

def permitted():
    if POLICY['live_authorized'] is not True or CONFIG['api_enabled'] is not True:
        raise Stop('Offline release. No API calls authorized.')

class KaggleTransport:
    def __init__(self):
        permitted()
        from kaggle import api
        self.api=api
        self.access=auth(self.api)

    def remaining(self):
        permitted()
        q=quota(self.api)
        return q['DAILY']['remaining'],q['MONTHLY']['remaining']

    def send(self,body):
        permitted()
        import requests
        if body['model'] not in MODELS or body['response_format']['type']!='json_schema':
            raise Stop('Unexpected model or format')
        if time.time()>=self.access[2]-120:
            self.access=auth(self.api)
        url,headers,_=self.access
        endpoint=proxy_url(url).removesuffix('/openapi')+'/openapi/v1/chat/completions'
        response=requests.post(endpoint,headers=headers,json=body,timeout=(15,110),allow_redirects=False)
        if response.status_code!=200:
            return {'http':response.status_code}
        packet=response.json()
        usage=packet['usage']
        return dict(http=200,raw=packet['choices'][0]['message']['content'],
                    input=usage['prompt_tokens'],output=usage['completion_tokens'])

def scripts():
    # Only ID and follow-up text leave this loader. No reference label in request construction.
    follow={r['id']:r['follow_up'] for r in json.loads((HERE/'dataset/gold.json').read_text('utf8'))}
    questions=[json.loads(s) for s in (HERE/'dataset/questions.jsonl').read_text('utf8').splitlines()]
    if (len(questions)!=300 or len(follow)!=300 or set(follow)!={x['id'] for x in questions}
            or sum(bool(v) for v in follow.values())!=30):
        raise Stop('Dataset integrity')
    return [dict(id=q['id'],question=q['question'],follow_up=follow[q['id']]) for q in questions]

def execute(engine,workdir):
    permitted()
    release=verify()
    jobs=scripts()
    directory=Path(workdir)/release
    directory.mkdir(parents=True,exist_ok=True)
    journal=Journal(directory/'calls.sqlite',release)
    try:
        transport=KaggleTransport()
        for key in CONFIG['configs']:
            dest=directory/(key+'.jsonl')
            temp=dest.with_suffix('.partial')
            with temp.open('w',encoding='utf8',newline='\n') as fp:
                for item in jobs:
                    record=journal.scenario(engine,key,item,transport)
                    fp.write(json.dumps(record,ensure_ascii=False)+'\n')
                    fp.flush()
            temp.replace(dest)
    finally:
        journal.close()

if __name__=='__main__':
    print('Offline release',verify())
    print('No requests sent.')
