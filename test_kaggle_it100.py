"""Offline tests. All Kaggle requests are mocked."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch, Mock
from types import SimpleNamespace
import sys

import kaggle_it_adapter as a
from frozen_fixture import frozen_dataset
import run_kaggle_it100 as k


class ProxyTest(TestCase):
    def test_proxy_only(self):
        base = "https://mp-staging.kaggle.net/models"
        self.assertEqual(a.proxy_url(base),base)
        for bad in (base.replace("https:","http:"),base+"?key=x","https://api.openai.com/models",
                    "https://mp-staging.kaggle.net.other.tld/models","https://evil@mp-staging.kaggle.net/models"):
            with self.assertRaises(a.TransportFailure):
                a.proxy_url(bad)

    def test_no_false_fact(self):
        x={"facts":[{"key":"tai_nan","value":"false"},{"key":"vehicle","value":"Ô tô"},
                    {"key":"tai_nan","value":"unknown"},{"key":"vuot_toc_do","value":10}]}
        y=a.normalize(x,True)
        self.assertEqual([v["value"] for v in y["facts"]],[False,"oto","unknown","10"])
        self.assertNotIn("event_date",str(y))
        self.assertEqual(x["facts"][0]["value"],"false")

    def test_bad_payload(self):
        with self.assertRaises(a.LLMError):
            a.normalize(None,True)
        with patch.object(a,"predict",return_value={"answer":""}):
            log,pred=a.attempt(None,{"sources":{}},{"question":"Q"},"direct",a.MODELS[0],("",{},0))
        self.assertIsNone(pred)
        self.assertEqual(log["error"],"LLMError")

    def test_quota(self):
        balance={"DAILY":{"used":7.9,"remaining":2.1},"MONTHLY":{"remaining":55}}
        k.check_room(balance,1,0)
        with self.assertRaises(RuntimeError):
            k.check_room(balance,5,0)
        with self.assertRaises(RuntimeError):
            k.check_room(balance,1,600)
        balance["MONTHLY"]["remaining"]=1
        with self.assertRaises(RuntimeError):
            k.check_room(balance,1,0)

    def test_keep_completed_and_resume(self):
        data=frozen_dataset()
        with TemporaryDirectory() as folder, patch.object(k,"OUT",Path(folder)/"t.json"):
            d=k.setup(data)
            self.assertEqual(len(d["records"]),400)
            d['records'][0].update(state="completed",scores={"passed":False})
            d['records'][1].update(state="pending",attempts=[{}])
            k.save(d)
            loaded=k.setup(data)
            self.assertEqual(loaded['records'][0]['state'],'completed')
            self.assertEqual(loaded['records'][1]['state'],'not_run')
            self.assertEqual(loaded['records'][1]['attempts'][0]['error'],'Interrupted')
            d["configuration"]["dataset_sha256"]="other"
            k.save(d)
            with self.assertRaises(RuntimeError):
                k.setup(data)

    def test_count_success_without_reroll(self):
        data=frozen_dataset()
        answer=dict(status="no_data",penalty=None,missing=[],citations=[],answer="Không có dữ liệu")
        balance={"DAILY":{"used":0,"remaining":10},"MONTHLY":{"remaining":100,"used":0}}
        with TemporaryDirectory() as folder, patch.object(k,"OUT",Path(folder)/"t.json"), \
             patch.object(k,"auth",return_value=("fake",{},10**12)), \
             patch.object(k,"safe_quota",return_value=balance), \
             patch.dict(sys.modules,{"kaggle":SimpleNamespace(api=None)}), \
             patch.object(k,"attempt",return_value=({"http":200,"seconds":1},answer)) as send:
            d=k.setup(data)
            k.run(data,d,2,2)
            k.run(data,k.setup(data),2,2)
            d=k.setup(data)
            self.assertTrue(all(x["state"]=="completed" for x in d["records"][:4]))
            self.assertEqual(send.call_count,4)
            self.assertFalse(d["records"][0]["scores"]["passed"])
