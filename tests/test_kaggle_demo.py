"""Offline coverage of the demo proxy and quota guard."""
from unittest import TestCase
from unittest.mock import patch

import kaggle_it_adapter as a
from kaggle_demo import check_room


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
        check_room(balance,1,0)
        with self.assertRaises(RuntimeError):
            check_room(balance,5,0)
        with self.assertRaises(RuntimeError):
            check_room(balance,1,600)
        balance["MONTHLY"]["remaining"]=1
        with self.assertRaises(RuntimeError):
            check_room(balance,1,0)
