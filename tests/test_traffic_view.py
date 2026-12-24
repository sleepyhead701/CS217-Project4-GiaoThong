"""Offline checks for the Streamlit presentation and version-specific graph."""
from pathlib import Path
from unittest import TestCase
from unittest.mock import patch
from xml.etree import ElementTree
import os

from streamlit.testing.v1 import AppTest
from engine import Engine, Answer
from traffic_view import graph_svg, result_version, timeline, versions


class PresentationTests(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.engine = Engine()

    def test_projection_of_every_rule(self):
        g = self.engine.graph
        seen = set()
        for code in self.engine.cases:
            self.assertTrue(versions(g,code))
            for rule in versions(g,code):
                seen.add(rule)
                svg, height = graph_svg(g,code,rule)
                doc = ElementTree.fromstring(svg)
                self.assertEqual(int(doc.attrib["height"]),height)
                nodes = {n.attrib["data-node"] for n in doc.iter() if "data-node" in n.attrib}
                for edge in doc.iter():
                    if "data-from" in edge.attrib:
                        self.assertIn(edge.attrib["data-from"],nodes)
                        self.assertIn(edge.attrib["data-to"],nodes)
                self.assertEqual(len([n for n in nodes if n.startswith("s") and "p" not in n]),
                                 sum(g[rule][t]["relation"]=="KẾT_LUẬN" for t in g.successors(rule)))
        self.assertEqual(seen,{k for k,d in g.nodes(data=True) if d["kind"]=="Quy tắc"})

    def test_history_and_trace(self):
        a=self.engine.answer("Tôi lái ô tô vượt đèn đỏ ngày 10/11/2020, không gây tai nạn.")
        rule=result_version(self.engine,a)
        self.assertIn("2020",rule)
        svg,_=graph_svg(self.engine.graph,"OT06",rule)
        self.assertIn("3.000.000",svg)
        self.assertNotIn("18.000.000",svg)
        self.assertNotIn("Trừ 4 điểm",svg)
        self.assertIn("không? Không",timeline(self.engine,a,{}))
        b=Answer("no_data","<script>test</script>")
        self.assertNotIn("<script>",timeline(self.engine,b,{}))
        self.assertIsNone(result_version(self.engine,b))

    def test_follow_selection_and_clear_offline(self):
        with patch.dict(os.environ,{"OPENAI_API_KEY":"not-for-use"}), patch("llm.urlopen") as api:
            app=AppTest.from_file(str(Path(__file__).resolve().parents[1] / "app.py"),default_timeout=50).run()
            self.assertFalse(app.exception)
            self.assertTrue(app.selectbox(key="analysis_mode").value.startswith("Mẫu câu"))
            app.text_area[0].set_value("Tôi lái ô tô vượt đèn đỏ ngày 10/11/2020, không gây tai nạn.")
            next(b for b in app.button if b.label=="Tra cứu").click().run()
            self.assertFalse(app.exception)
            self.assertIn("2020",app.selectbox(key="graph_version").value)
            app.selectbox(key="graph_picker").select("OT01").run()
            self.assertFalse(app.exception)
            self.assertEqual(app.selectbox(key="rule_picker").value,"OT01")
            app.selectbox(key="rule_picker").select("OT06").run()
            self.assertEqual(app.selectbox(key="graph_picker").value,"OT06")
            next(b for b in app.button if b.label=="Câu hỏi mới").click().run()
            self.assertFalse(app.exception)
            self.assertEqual(app.text_area[0].value,"")
            self.assertFalse(any("Vết suy diễn ·" in el.value for el in app.markdown))
            api.assert_not_called()

class LookupTests(TestCase):
    def app(self):
        return AppTest.from_file(str(Path(__file__).resolve().parents[1] / "app.py"),default_timeout=50).run()

    def submit(self, app, text):
        app.text_area[0].set_value(text)
        next(b for b in app.button if b.label=="Tra cứu").click().run()
        self.assertFalse(app.exception)

    def test_scope_before_hybrid_dispatch(self):
        app = self.app()
        app.selectbox(key="analysis_mode").select("LLM + cơ sở tri thức").run()
        with patch("llm.OpenAIAnalyzer.analyze") as analyze:
            self.submit(app, "Học phí thi bằng lái xe ô tô bao nhiêu tiền?")
            self.assertTrue(any("Không có dữ liệu" in msg.value for msg in app.info))
            self.submit(app, "Cả tài xế và hành khách đều không cài dây, phạt ai?")
            self.assertTrue(any("nhiều chủ thể" in msg.value for msg in app.info))
            analyze.assert_not_called()

    def test_scope_does_not_block_single_role(self):
        from traffic_view import query_guidance
        self.assertFalse(query_guidance("Tài xế chở hành khách quá số lượng quy định có bị phạt?"))
        self.assertFalse(query_guidance("Dạy lái xe vi phạm quy định thu học phí bị phạt thế nào?"))

    def test_undated_and_explicit_date(self):
        from datetime import date
        from knowledge import SNAPSHOT
        app = self.app()
        q = "Tôi lái ô tô vượt đèn đỏ, không gây tai nạn"
        self.submit(app,q)
        self.assertIn("Kết quả tham khảo",str([m.value for m in app.markdown]))
        self.assertEqual(app.date_input[0].value,SNAPSHOT)
        self.assertNotIn("event_date",app.session_state.supplied)
        app.date_input[0].set_value(date(2020,1,12)).run()
        self.assertIn("2020",app.selectbox(key="graph_version").value)
        self.submit(app,q+" ngày 15/12/2026.")
        self.assertIn("15/12/2026",app.warning[0].value)
        self.assertFalse(any("result-card" in m.value for m in app.tabs[0].get("markdown")))
        app.toggle[0].set_value(True).run()
        self.assertFalse(app.exception)
        self.assertTrue(any("Kết quả tham khảo" in m.value for m in app.markdown))
        self.assertIn("15/12/2026",app.session_state.query)
        self.assertNotIn("event_date",app.session_state.supplied)
        self.submit(app,q)
        self.assertEqual(app.date_input[0].value,SNAPSHOT)
        self.assertFalse(app.toggle)

    def test_temporal_hints(self):
        from traffic_view import lookup_context
        for question in ("Hôm qua tôi vượt đèn đỏ", "Ngày 04/11", "Từ 2022", "31/02/2026",
                         "Tôi nhận thông báo ngày 10/11/2026", "Ngày 03/04/2024 hoặc 05/04/2024"):
            self.assertFalse(lookup_context(question,{})[1],question)
        for question in ("Tôi quá tốc độ", "Nồng độ cồn 0.3 mg/l", "Xe đạp không có thắng", "Quy định vượt đèn đỏ"):
            self.assertTrue(lookup_context(question,{})[1],question)

    def test_kaggle_settings(self):
        from kaggle_it_adapter import MODELS
        from llm import Analysis
        q = "Tôi lái ô tô vượt đèn đỏ, không gây tai nạn"
        analysis=Analysis(q,MODELS[0],"single",("OT06",),{},{"OT06":q},())
        with patch("kaggle_demo.analyze_kaggle",return_value=analysis) as analyze:
            app=self.app()
            app.selectbox(key="analysis_mode").select("LLM + cơ sở tri thức").run()
            next(s for s in app.selectbox if s.label=="Nhà cung cấp").select("Kaggle").run()
            self.assertFalse(app.exception)
            self.assertEqual(app.selectbox(key="kaggle_model").options,MODELS)
            app.text_input(key="kaggle_api_key").set_value("only-test").run()
            analyze.assert_not_called()
            self.submit(app,q)
            self.assertEqual(analyze.call_args.args[2:],("only-test",MODELS[0]))
            next(b for b in app.button if b.label=="Xóa key Kaggle").click().run()
            self.assertEqual(app.text_input(key="kaggle_api_key").value,"")
            analyze.assert_called_once()
            self.assertNotIn("only-test",str([m.value for m in app.markdown]))

    def test_kaggle_quota_and_credentials(self):
        from types import SimpleNamespace
        from kaggle_demo import analyze_kaggle
        from kaggle_it_adapter import MODELS
        from llm import LLMError
        try:
            from kagglesdk.kaggle_client import KaggleClient
        except ImportError:
            self.skipTest("Optional requirements-kaggle.txt")
        def period(name,amount):
            return SimpleNamespace(to_dict=lambda: {"refillPeriod":name}, total_quota_allowed=10,
                                   quota_used=amount,refill_time="test")
        with patch("kagglesdk.kaggle_client.KaggleClient") as client, patch("kaggle_it_adapter.Adapter") as adapter:
            service=client.return_value.__enter__.return_value.models.model_proxy_api_client
            with self.assertRaises(LLMError):
                analyze_kaggle("test",None,"",MODELS[0])
            client.assert_not_called()
            budget=service.get_model_proxy_quotas.return_value
            budget.quota_balances=[period("DAILY",9),period("MONTHLY",0)]
            with self.assertRaisesRegex(LLMError,"dự phòng"):
                analyze_kaggle("test",None,"private-test",MODELS[0])
            service.create_default_model_proxy_token.assert_not_called()
            adapter.assert_not_called()
            budget.quota_balances=[period("DAILY",1),period("MONTHLY",0)]
            service.create_default_model_proxy_token.return_value=SimpleNamespace(
                base_uri="https://mp.kaggle.net/models",token="temp-test")
            analyze_kaggle("test",None,"private-test",MODELS[0])
            self.assertEqual(client.call_args.kwargs["api_token"],"private-test")
            self.assertEqual(adapter.call_args.args[1][1],{"Authorization":"Bearer temp-test"})
            adapter.return_value.analyze.assert_called_once_with("test",None)
            service.get_model_proxy_quotas.side_effect=ValueError("private-test")
            with self.assertRaises(LLMError) as caught:
                analyze_kaggle("test",None,"private-test",MODELS[0])
            self.assertNotIn("private-test",str(caught.exception))
