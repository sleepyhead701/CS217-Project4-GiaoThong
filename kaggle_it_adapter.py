"""Kaggle-only transport for CS217 IT100 v1.1. No API credentials on disk."""
from copy import deepcopy
from datetime import datetime, timezone
import json
import math
import re
from urllib.parse import urlsplit

import requests
from benchmark import predict
from knowledge import VEHICLE_NAMES
from llm import OpenAIAnalyzer, LLMError, FIELD_KEYS, EXTRA_FIELDS, FACTS

MODELS = ["google/gemini-3-flash-preview", "openai/gpt-5.4-nano-2026-03-17"]
LIMIT = 6000
HOSTS = {"mp-staging.kaggle.net", "mp.kaggle.net"}
HINT = """
Xuất một đối tượng JSON duy nhất đúng schema. Không dùng Markdown.
Trường quote phải là chuỗi con nguyên văn, không thêm dấu ba chấm.
Hãy sao chép nguyên vẹn toàn bộ câu hỏi làm quote nếu không chắc. 
Giữ chính tả, dấu câu, viết tắt, ngày tháng và viết hoa như bản gốc, không diễn đạt lại.
Nếu khó trích đúng, có thể dùng toàn bộ câu hỏi làm quote.
Không lặp key hay mã. Mỗi fact dùng đúng kiểu. vehicle chỉ nhận mã trong vehicle_codes.
"""
DIRECT_HINT = """
Xuất một đối tượng JSON đúng schema, không dùng Markdown. Luôn có đủ các khóa.
BẮT BUỘC: answer phải là một câu tiếng Việt có nghĩa trả lời người dùng, không bao giờ để trống.
Kể cả khi hỏi lại, phải viết câu hỏi cụ thể vào answer. Khi không biết, ghi rõ lý do trong answer.
Không chép cấu trúc JSON hay tên trường vào answer.
Nếu penalty khác null, luôn điền cả kind, minimum, maximum, points, license_months, confiscated.
license_months là null hoặc mảng 2 số nguyên. confiscated là mảng chuỗi.
"""
PRICES = {MODELS[0]: (0.5,3.0), MODELS[1]: (0.2,1.25)}


class TransportFailure(Exception):
    pass


def proxy_url(uri):
    p = urlsplit(uri)
    if (p.scheme != "https" or p.hostname not in HOSTS or p.netloc!=p.hostname
            or p.query or p.fragment or p.path.rstrip("/") not in ("/models","/models/openapi")):
        raise TransportFailure("Unexpected Kaggle host")
    return uri.rstrip("/")


def auth(api):
    env = api._fetch_model_proxy_env("auth")
    url = proxy_url(env["MODEL_PROXY_URL"])
    token = env["MODEL_PROXY_API_KEY"]
    headers={"Authorization":"Bearer "+token}
    response=requests.get(url.split("/openapi")[0],headers=headers,timeout=25,allow_redirects=False)
    if response.status_code!=200:
        raise TransportFailure("Model list HTTP "+str(response.status_code))
    available={m["id"] for m in response.json()["data"]}
    if set(MODELS)-available:
        raise TransportFailure("Models not both available")
    expiry = datetime.fromisoformat(env["MODEL_PROXY_EXPIRY_TIME"].replace("Z","+00:00")).timestamp()
    return url,headers,expiry


def quota(api):
    balances={}
    for row in api.benchmarks_quota().quota_balances:
        d=row.to_dict()
        period=str(d.get("refillPeriod",d.get("refill_period",""))).upper()
        if period not in ("DAILY","MONTHLY"):
            period=str(row.refill_period).split(".")[-1].upper()
        total,used=float(row.total_quota_allowed),float(row.quota_used or 0)
        if not (math.isfinite(total) and math.isfinite(used) and total>0 and used>=0):
            raise TransportFailure("Invalid quota")
        balances[period]=dict(total=total,used=used,remaining=total-used,refill=str(row.refill_time))
    if not {"DAILY","MONTHLY"}<=balances.keys():
        raise TransportFailure("Unknown quota periods")
    return balances


def normalize(raw, hybrid):
    """Only lossless type conversions. Never invent a missing fact or legal label."""
    obj=deepcopy(raw)
    if not isinstance(obj,dict):
        raise LLMError("JSON không phải object")
    if hybrid:
        for field in ("facts","matches","uncertain_facts"):
            if isinstance(obj.get(field),list):
                unique=[]
                for x in obj[field]:
                    if x not in unique:
                        unique.append(x)
                obj[field]=unique
        for fact in obj["facts"] if isinstance(obj.get("facts"),list) else []:
            if not isinstance(fact,dict) or not isinstance(fact.get("key"),str):
                continue
            key,val=fact["key"],fact.get("value")
            if key not in FIELD_KEYS:
                continue
            if key=="vehicle" and isinstance(val,str):
                names={v.casefold():k for k,v in VEHICLE_NAMES.items()}
                fact["value"]=names.get(val.strip().casefold(),val.strip())
            elif key!="vehicle":
                unit=EXTRA_FIELDS[key][1] if key in EXTRA_FIELDS else FACTS[key].unit
                if not unit and isinstance(val,str) and val.lower() in ("true","false"):
                    fact["value"]=val.lower()=="true"
                elif unit and unit!="date" and type(val) in (int,float):
                    fact["value"]=str(val)
    elif isinstance(obj.get("penalty"),dict):
        p=obj["penalty"]
        for k in ("points","minimum","maximum"):
            if isinstance(p.get(k),str) and p[k].isdigit():
                p[k]=int(p[k])
    return obj


class Adapter(OpenAIAnalyzer):
    def __init__(self, model, access, feedback="", style="schema"):
        if model not in MODELS:
            raise ValueError("Unsupported model")
        # Override complete_json. Never call the OpenAI endpoint.
        super().__init__(api_key="via-kaggle-only", model=model)
        self.url,self.headers,_=access
        self.style=style
        self.feedback=feedback
        self.meta={"style":style}

    def complete_json(self,instructions,messages,output_schema,schema_name):
        hybrid=schema_name=="traffic_question"
        context=instructions+(HINT if hybrid else DIRECT_HINT)
        if self.feedback:
            context+="\nLỗi cấu trúc ở lần trước cần sửa: "+self.feedback
        if hybrid and self.feedback:
            output_schema=deepcopy(output_schema)
            fields=output_schema["properties"]["facts"]
            boolean=[k for k in FIELD_KEYS if k not in EXTRA_FIELDS and not FACTS[k].unit]
            unit=[k for k in FIELD_KEYS if k not in boolean and k not in ("vehicle","event_date")]
            branches=[]
            for keys,typ in [(boolean,{"type":"boolean"}),(unit,{"type":"string"}),
                             (["event_date"],{"type":"string","pattern":"^[0-9]{4}-[0-9]{2}-[0-9]{2}$"}),
                             (["vehicle"],{"type":"string","enum":[k for k in VEHICLE_NAMES if k!="general"]})]:
                obj=deepcopy(fields["items"])
                obj["properties"]["key"]["enum"]=keys
                obj["properties"]["value"]=typ
                branches.append(obj)
            fields["items"]={"anyOf":branches}
            context+="\nChỉ dùng mã vehicle hợp lệ, nếu không có loại phương tiện tương ứng thì bỏ hẳn fact vehicle. Không dùng general. " \
                     "Ngày theo YYYY-MM-DD, quote nguyên văn gồm cả ngày gốc. Boolean phải là true hoặc false, không dùng số hay chữ. " \
                     "single bắt buộc có matches. Nếu không có mã khớp thì out_of_scope và matches=[]. Không tự tạo mã."
        if not hybrid:
            output_schema=deepcopy(output_schema)
            output_schema["properties"]={"answer":{"type":"string","minLength":1},
                **{k:v for k,v in output_schema["properties"].items() if k!="answer"}}
            output_schema["required"]=list(output_schema["properties"])
        fmt={"type":"json_schema","json_schema":{"name":schema_name,"strict":True,"schema":output_schema}}
        if self.style=="json":
            fmt={"type":"json_object"}
            context+="\nJSON Schema: "+json.dumps(output_schema,ensure_ascii=False,separators=(",",":"))
        prompt=[{"role":"system","content":context+"\n"+messages[0]["content"]},messages[-1]]
        body={"model":self.model,"messages":prompt,"response_format":fmt,
              "max_completion_tokens":LIMIT}
        if self.feedback and not hybrid and self.model==MODELS[0]:
            body["max_completion_tokens"]=12000
            body["reasoning_effort"]="low"
        response=requests.post(proxy_url(self.url).removesuffix("/openapi")+"/openapi/v1/chat/completions",headers=self.headers,
                               json=body,timeout=(15,110),allow_redirects=False)
        self.meta["http"]=response.status_code
        if response.status_code!=200:
            if response.status_code in (400,422):
                # Only save fixed categories; the provider may echo inputs.
                msg=response.text.lower()
                self.meta["invalid"]=[k for k in ("schema","max_completion_tokens","max_tokens","response_format","unsupported","role","model") if k in msg]
            raise TransportFailure("HTTP "+str(response.status_code))
        packet=response.json()
        usage=packet.get("usage") or {}
        self.meta["usage"]={k:int(usage.get(k,0)) for k in ("prompt_tokens","completion_tokens","total_tokens")}
        choice=packet["choices"][0]
        self.meta["finish"]=choice.get("finish_reason")
        raw=choice["message"]["content"]
        if not isinstance(raw,str) or not raw.strip():
            raise LLMError("Phản hồi rỗng")
        raw=re.sub(r"^\s*```(?:json)?\s*|\s*```\s*$","",raw,flags=re.I)
        obj=json.loads(raw)
        out=normalize(obj,hybrid)
        self.meta["normalized"]=obj!=out
        if hybrid and isinstance(out.get("matches"),list):
            self.meta["proposed_ids"]=[m["case_id"] for m in out["matches"] if isinstance(m,dict) and isinstance(m.get("case_id"),str) and re.fullmatch(r"[\w-]{2,32}",m["case_id"])]
        return out


def attempt(engine, data, item, system, model, access, feedback="",style="schema"):
    import time
    start=time.monotonic()
    adapter=Adapter(model,access,feedback,style)
    meta=adapter.meta
    result=None
    try:
        result=predict(system,adapter,{"question":item["question"]},engine,{"sources":data["sources"]})
        if not isinstance(result.get("answer"),str) or not result["answer"].strip():
            raise LLMError("Thiếu nội dung trả lời")
    except Exception as e:
        result=None
        meta["error"]=type(e).__name__
        if isinstance(e,(LLMError,TransportFailure)) or type(e) is ValueError:
            meta["reason"]=str(e)[:170] if "://" not in str(e) else "Invalid output"
    meta["seconds"]=round(time.monotonic()-start,3)
    return meta,result
