"""Giao diện tra cứu giao thông và giải thích cơ sở tri thức."""

from html import escape
from textwrap import fill
import os
import re

import graphviz
import networkx as nx
from openpyxl import load_workbook
import streamlit as st

from traffic_engine_v3 import EvidenceEngine, reviewed_analysis
from knowledge import SNAPSHOT, VEHICLE_NAMES, WORKBOOK, clause_label, describe
from llm import GEMINI_MODEL, GeminiAnalyzer, DEFAULT_MODEL, EXTRA_FIELDS, LLMError, OpenAIAnalyzer

st.set_page_config(page_title="Tra cứu vi phạm giao thông · CS217 V3", page_icon="🚦",
                   layout="wide", initial_sidebar_state="collapsed")

import streamlit.components.v1 as components
from traffic_view import (HERE, LOGO, STATUS, SPEED_FIELDS, fact_label, graph_html, graph_svg, hero,
                          query_guidance, lookup_context, result_version, timeline, version_title, versions)


def html(markup):
    st.markdown(markup, unsafe_allow_html=True)


html("<style>"+(HERE/"ui_assets"/"styles.css").read_text(encoding="utf8")+"</style>")


@st.cache_data(show_spinner=False)
def graphml(_engine):
    return "\n".join(nx.generate_graphml(_engine.graph))


@st.cache_resource
def load_engine():
    # Keep evaluation-only defaults out of the user-facing app.
    return EvidenceEngine(benchmark_defaults=False)


@st.cache_data
def load_examples():
    workbook = load_workbook(WORKBOOK, read_only=True, data_only=True)
    try:
        return {row[0]: (row[1], row[2])
                for row in workbook["Câu hỏi mẫu"].iter_rows(min_row=6, values_only=True)
                if row[0] and row[2]}
    finally:
        workbook.close()


def draw_case(engine: EvidenceEngine, case_id: str) -> graphviz.Digraph:
    graph = engine.graph
    act = "act:" + case_id
    nodes = nx.descendants(graph, act) | set(graph.predecessors(act)) | {act}
    dot = graphviz.Digraph(graph_attr={"rankdir": "LR", "bgcolor": "transparent",
                                       "nodesep": "0.28", "ranksep": "0.65"})
    colors = {"Cách diễn đạt": "#EFF6FF", "Hành vi": "#DBEAFE", "Quy tắc": "#CCFBF1",
              "Điều kiện IF": "#F1F5F9", "Điều khoản": "#FEF3C7", "Văn bản": "#FFEDD5"}
    identifiers = {node: f"n{index}" for index, node in enumerate(graph.nodes) if node in nodes}
    for node in graph.nodes:
        if node in nodes:
            data = graph.nodes[node]
            dot.node(identifiers[node], fill(data["label"], width=35, break_long_words=False),
                     shape="box", style="rounded,filled", margin="0.16,0.12",
                     fillcolor=colors.get(data["kind"], "#DCFCE7"), color="#CBD5E1",
                     fontcolor="#0F172A", fontname="Arial", fontsize="11")
    for start, end, data in graph.subgraph(nodes).edges(data=True):
        dot.edge(identifiers[start], identifiers[end], label=data["relation"].replace("_", " ").lower(),
                 fontsize="9", fontname="Arial", color="#94A3B8", fontcolor="#64748B", arrowsize="0.7")
    return dot


def set_question(question: str):
    st.session_state.pop("active_query", None)
    st.session_state.query = question
    st.session_state.example = None


def lookup_inputs(question, supplied, analysis):
    """Use a separate copy for a preview. Never store a default date as an incident fact."""
    day, undated = lookup_context(question, supplied, analysis)
    request_id = st.session_state.get("lookup_id", st.session_state.attempt)
    note = ""
    fields = dict(supplied)
    if undated:
        caption, change = st.columns([4,1], vertical_alignment="center")
        with change, st.popover("Đổi ngày", icon=":material/calendar_today:", use_container_width=True):
            day = st.date_input("Ngày tham chiếu", value=SNAPSHOT, format="DD/MM/YYYY",
                                key=f"lookup_date_{request_id}") or SNAPSHOT
            st.caption("Chỉ dùng cho câu hỏi này. Câu hỏi mới sẽ dùng mốc dữ liệu gần nhất.")
        if day <= SNAPSHOT:
            note = f"Bạn chưa nêu ngày vi phạm. Đang tham khảo quy định tại {day:%d/%m/%Y}."
            fields["event_date"] = day
            with caption:
                st.caption(note)
    if day and day > SNAPSHOT:
        notice = (f"Cơ sở tri thức cập nhật đến {SNAPSHOT:%d/%m/%Y}. "
                  f"Chưa thể xác nhận quy định áp dụng ngày {day:%d/%m/%Y}.")
        st.warning(notice)
        if not st.toggle(f"Xem bản tham khảo ngày {SNAPSHOT:%d/%m/%Y}",
                         key=f"preview_{request_id}_{day.isoformat()}"):
            return None, notice
        fields["event_date"] = SNAPSHOT
        note = f"Chỉ tham khảo theo dữ liệu ngày {SNAPSHOT:%d/%m/%Y}. " + notice
    return fields, note


def show_answer(result, reference=False):
    """Display the actual engine answer, including historical amounts, without recomputing it."""
    lines = [line.strip() for line in result.text.splitlines() if line.strip()]
    sanctions = [line for line in lines[1:] if not line.startswith("Căn cứ ")]
    primary = sanctions[0] if sanctions else result.text
    amount = re.fullmatch(r"Phạt tiền từ ([\d.]+) đến ([\d.]+) đồng\.", primary)
    if amount:
        value = f'{escape(amount[1])} – {escape(amount[2])}<span class="result-unit">đồng</span>'
        label = "Mức phạt tiền"
    else:
        value = escape(primary)
        label = "Hình thức xử phạt chính"
    tiles = [f'<div class="main-penalty"><div class="result-label">{label}</div>'
             f'<div class="result-amount">{value}</div></div>']
    if amount:
        tiles.append(f'<span class="result-original">{escape(primary)}</span>')
    # Preserve every sanction in the returned answer; do not infer missing penalties.
    for sanction in sanctions[1:]:
        label = ("Điểm giấy phép lái xe" if sanction.startswith("Trừ ") else
                 "Xử phạt bổ sung" if sanction.startswith(("Tước ", "Tịch thu", "Quy định về GPLX"))
                 else "Biện pháp kèm theo")
        tiles.append(f'<div><div class="detail-label">{label}</div>'
                     f'<div class="detail-value">{escape(sanction)}</div></div>')
    status = "Kết quả tham khảo" if reference else "Kết quả tra cứu"
    html(f'<section class="result-card"><div class="result-topline">'
         f'<span class="result-status">{status}</span>'
         f'<span class="result-code">{escape(" · ".join(result.case_ids))}</span></div>'
         f'<p class="result-context">{escape(lines[0] if lines else "")}</p>'
         f'<div class="penalties">{"".join(tiles)}</div></section>')


engine = load_engine()
examples = load_examples()
st.session_state.setdefault("query", "")
st.session_state.setdefault("attempt", 0)

with st.container(key="topbar"):
    brand, settings = st.columns([5, 1], vertical_alignment="center")
    with brand:
        html(LOGO)
    with settings, st.popover("Cài đặt", icon=":material/tune:", use_container_width=True):
        st.markdown("#### Chế độ tra cứu")
        mode = st.selectbox("Cách phân tích câu hỏi", ("LLM + cơ sở tri thức", "Mẫu câu + cơ sở tri thức"),
                            index=1, key="analysis_mode")
        if mode.startswith("LLM"):
            provider = st.selectbox("Nhà cung cấp", ("OpenAI", "Gemini", "Kaggle"),
                                    index=int(bool(os.getenv("GEMINI_API_KEY") and not os.getenv("OPENAI_API_KEY"))))
            gemini = provider == "Gemini"
            if provider == "Kaggle":
                from kaggle_it_adapter import MODELS
                api_key = st.text_input("Kaggle API key",type="password",key="kaggle_api_key",
                                        placeholder="Dán Kaggle API Token",autocomplete="off")
                model = st.selectbox("Model",MODELS,key="kaggle_model")
                st.caption("Kaggle Model Proxy · Chỉ kiểm tra quota khi bấm Tra cứu. Giữ dự phòng 2 USD và giới hạn 8 USD/ngày. Câu hỏi và danh mục hành vi được gửi qua Kaggle.")
                st.markdown("[Tạo API Token trong Kaggle Settings](https://www.kaggle.com/settings)")
                st.button("Xóa key Kaggle", on_click=lambda: st.session_state.update(kaggle_api_key=""))
            else:
                prefix = "gemini" if gemini else "llm"
                api_key = st.text_input(f"{provider} API key", type="password", key=prefix + "_api_key")
                model = st.text_input("Model", value=os.getenv(provider.upper() + "_MODEL") or
                                      (GEMINI_MODEL if gemini else DEFAULT_MODEL), key=prefix + "_model")
                st.caption(f"Khi bấm Tra cứu, câu hỏi và danh mục hành vi được gửi đến {provider}. "
                           "Để trống key để dùng biến môi trường. Tránh nhập dữ liệu cá nhân.")
            if gemini:
                st.markdown("[Tạo Gemini API key](https://aistudio.google.com/api-keys) · "
                            "[Kiểm tra Free Tier](https://ai.google.dev/gemini-api/docs/pricing)")
        else:
            st.caption("Tra cứu trên máy bằng mẫu câu và quy tắc có sẵn. Không cần khóa API.")
active_config = (mode, provider, model) if mode.startswith("LLM") else (mode,)
mode_label = "Kết hợp · "+provider if mode.startswith("LLM") else "Ngoại tuyến"
ask, graph_tab, rules_tab = st.tabs(["Hỏi đáp", "Đồ thị tri thức", "Luật IF–THEN"])

with ask:
    current = (st.session_state.get("active_query") == st.session_state.query and
               st.session_state.get("active_mode") == active_config)
    banner = st.empty()
    if not current:
        banner.markdown(hero(len(engine.cases)),unsafe_allow_html=True)
    with st.container(key="question_card"):
        html(f'<div class="rowtitle"><strong>Câu hỏi của bạn</strong><span class="stage">{mode_label}</span></div>')
        question = st.text_area(
            "Mô tả tình huống của bạn", key="query", height=90, max_chars=2000,
            placeholder="Ví dụ: Tôi lái ô tô vượt đèn đỏ, không gây tai nạn. Mức phạt thế nào?",
            label_visibility="collapsed",
        )
        tip, action = st.columns([4,1], vertical_alignment="center")
        with tip:
            actions = st.empty()
            if not current:
                actions.markdown(f'<div class="hint">Nếu bạn chưa nêu ngày vi phạm, hệ thống dùng mốc {SNAPSHOT:%d/%m/%Y}.</div>', unsafe_allow_html=True)
        with action:
            submitted = st.button("Tra cứu", icon=":material/search:", type="primary", use_container_width=True)
        if submitted and not question.strip():
            st.warning("Nhập câu hỏi hoặc chọn một tình huống mẫu bên dưới.")
            submitted = False

    if current or submitted:
        actions.button("Câu hỏi mới",icon=":material/refresh:",on_click=set_question,args=("",))
    guidance = query_guidance(question)
    if submitted:
        banner.empty()
        st.session_state.active_query = question
        st.session_state.active_mode = active_config
        st.session_state.supplied = {}
        st.session_state.analysis = None
        st.session_state.analysis_error = None
        st.session_state.attempt += 1
        st.session_state.lookup_id = st.session_state.attempt
        if not guidance and mode.startswith("LLM"):
            try:
                with st.spinner("Đang phân tích tình huống…"):
                    if provider == "Kaggle":
                        from kaggle_demo import analyze_kaggle
                        st.session_state.analysis = analyze_kaggle(question, engine, api_key, model)
                    else:
                        client = (GeminiAnalyzer if gemini else OpenAIAnalyzer)(api_key or None, model)
                        st.session_state.analysis = client.analyze(question, engine)
            except LLMError as error:
                st.session_state.analysis_error = str(error)

    if st.session_state.get("active_query") == question and current and st.session_state.get("supplied"):
        with st.expander("Thông tin đã bổ sung · Xem và chỉnh sửa"):
            for key, val in st.session_state.supplied.items():
                display = (VEHICLE_NAMES.get(val, val) if key == "vehicle" else
                           ("Có" if val else "Không") if isinstance(val, bool) else
                           val.strftime("%d/%m/%Y") if key == "event_date" else val)
                st.write(f"{fact_label(engine,key)} · {display}")
            if st.button("Nhập lại thông tin bổ sung"):
                st.session_state.supplied = {}
                st.session_state.attempt += 1
                st.rerun()

    result = None
    reference_note = ""
    if st.session_state.get("active_query") == question and st.session_state.get("active_mode") == active_config:
        analysis = st.session_state.analysis
        if guidance:
            st.info(guidance)
        elif st.session_state.analysis_error:
            st.error(st.session_state.analysis_error)
        else:
            fields, reference_note = lookup_inputs(question, st.session_state.supplied, analysis)
            if fields is not None:
                result = (reviewed_analysis(engine, analysis, fields) if analysis is not None
                          else engine.answer(question, fields))
        if analysis is not None:
            with st.expander(f"Dữ kiện từ câu hỏi · {analysis.model}"):
                for code in analysis.case_ids:
                    st.write(engine.cases[code].label)
                    st.write(analysis.quotes[code])
                for key, value in analysis.facts.items():
                    label = EXTRA_FIELDS[key][0] if key in EXTRA_FIELDS else engine.facts[key].label
                    st.write(label, "Cần xác nhận" if value is None else value)
                    if key in analysis.quotes:
                        st.write(analysis.quotes[key])
    elif st.session_state.get("active_query") and question.strip():
        st.caption("Tình huống hoặc cách phân tích đã thay đổi. Bấm Tra cứu để xem kết quả mới.")

    if result is not None:
        if result.status == "answer":
            show_answer(result, bool(reference_note))
        else:
            html(f'<div class="notice {escape(result.status)}"><strong>{STATUS[result.status]}</strong>'
                 f'{escape(result.text)}</div>')
        if result.status == "no_data" and not result.case_ids:
            st.caption("Thử nêu một hành vi bằng cụm từ ngắn, kèm phương tiện và hậu quả nếu biết. "
                       "Ví dụ, nếu đúng tình huống của bạn, có thể dùng cụm “vượt đèn đỏ”.")
        if result.missing:
            with st.form(f"followup_{st.session_state.attempt}"):
                st.markdown("#### Bổ sung thông tin")
                st.caption("Điền những gì bạn biết. Bạn có thể để trống mục chưa rõ.")
                if {"con_khi", "con_mau"}.issubset(result.missing):
                    st.caption("Với nồng độ cồn, chỉ cần điền một kết quả đo theo đúng đơn vị.")
                if "vehicle" in result.missing and set(result.vehicle_options) == {"moto", "ganmay"}:
                    st.info("Hãy phân biệt xe mô tô và xe gắn máy vì phần áp dụng về giấy phép lái xe có thể khác nhau.")
                filled = {}
                columns = st.columns(2)
                for index, key in enumerate(result.missing):
                    with columns[index % 2]:
                        if key == "vehicle":
                            filled[key] = st.selectbox("Loại phương tiện", result.vehicle_options, index=None, placeholder="Chọn phương tiện",
                                                       format_func=VEHICLE_NAMES.get)
                        elif key in SPEED_FIELDS:
                            filled[key] = st.number_input(SPEED_FIELDS[key], min_value=0.0, value=None,
                                                          placeholder="Để trống nếu chưa rõ", step=1.0)
                        elif key == "event_date":
                            filled[key] = st.date_input("Ngày xảy ra hành vi", value=None, format="DD/MM/YYYY")
                        elif engine.facts[key].unit:
                            if engine.facts[key].unit in {"xe", "người"}:
                                filled[key] = st.number_input(engine.facts[key].label, min_value=0, value=None, step=1)
                            else:
                                precision = "%.3f" if key == "con_khi" else "%.2f"
                                filled[key] = st.number_input(engine.facts[key].label, min_value=0.0, value=None,
                                                               step=0.001 if key == "con_khi" else 0.01, format=precision)
                        else:
                            filled[key] = st.selectbox(engine.facts[key].label, (True, False), index=None, placeholder="Chọn có hoặc không",
                                                       format_func=lambda choice: "Có" if choice else "Không")
                if st.form_submit_button("Xem kết quả", type="primary", use_container_width=True):
                    updates = {key: value for key, value in filled.items() if value is not None}
                    if ("speed_min" in updates and "speed_max" in updates
                            and updates["speed_min"] > updates["speed_max"]):
                        st.warning("Tốc độ tối thiểu không thể lớn hơn tốc độ tối đa.")
                    elif updates:
                        st.session_state.supplied.update(updates)
                        st.session_state.attempt += 1
                        st.rerun()
                    else:
                        st.warning("Bạn chưa bổ sung thông tin. Hãy điền ít nhất một trường để tiếp tục.")
        if result.evidence:
            with st.container(key="sources_card"):
                html('<div class="rowtitle"><strong>Căn cứ áp dụng</strong></div>')
                for i,item in enumerate(result.evidence,1):
                    url = item.url if item.url.startswith(("https://","http://")) else ""
                    link = (f'<a href="{escape(url,quote=True)}" target="_blank" rel="noopener noreferrer">'
                            f'{escape(item.text)} ↗</a>' if url else escape(item.text))
                    html(f'<div class="source"><span class="codebadge">{i:02d}</span>{link}</div>')
        with st.expander("Vì sao hệ thống đưa ra kết quả này?", icon=":material/account_tree:"):
            html('<div class="rowtitle"><strong>Các bước suy diễn</strong>'
                 f'<span class="codebadge">{escape(mode_label)}</span></div>')
            html(timeline(engine,result,st.session_state.supplied,reference_note))
            if result.case_ids:
                st.caption("Mã liên quan · " + " · ".join(result.case_ids) + "  —  Chọn Đồ thị tri thức hoặc Luật IF–THEN để xem chi tiết.")
            if result.trace:
                if st.checkbox("Xem nhật ký suy diễn gốc", key=f"log_{st.session_state.attempt}"):
                    st.code("\n".join(result.trace),language=None,wrap_lines=True)
            st.download_button("Tải kết quả và vết suy diễn", question+"\n\n"+(reference_note+"\n\n" if reference_note else "")+result.text+"\n\n"+
                               "\n".join(e.text+" · "+e.url for e in result.evidence)+"\n\n"+
                               "\n".join(result.trace), "tra_cuu.txt", "text/plain",icon=":material/download:")

    def pick_example():
        key = st.session_state.example
        if key:
            st.session_state.pop("active_query", None)
            st.session_state.query = examples[key][1]

    if not (current or submitted):
        with st.container(key="sample_head"):
            heading, more = st.columns([4,1], vertical_alignment="center")
            with heading:
                html('<div class="rowtitle"><strong>Thử một tình huống</strong></div>')
            with more, st.container(key="query_list"):
                with st.popover("Tất cả mẫu", icon=":material/list_alt:", use_container_width=True):
                    st.selectbox("Tình huống mẫu", (None, *examples), key="example",
                                 format_func=lambda key: "Chọn một tình huống" if key is None else f"{key} · {examples[key][0]}",
                                 on_change=pick_example)
        with st.container(key="examples"):
            quick_examples = (
                ("Vượt đèn đỏ", "signal", examples["QA01"][1]),
                ("Quá tốc độ", "speed", f"Tôi lái ô tô chạy 75 km/h ở đoạn đường giới hạn 60 km/h "
                 f"ngày {SNAPSHOT:%d/%m/%Y} và không gây tai nạn. Khung phạt thế nào?"),
                ("Nồng độ cồn", "alcohol", f"Tôi lái mô tô trên đường ngày {SNAPSHOT:%d/%m/%Y}, "
                 "nồng độ cồn đo được là 0,3 mg/l khí thở. Khung phạt thế nào?"),
            )
            for column, (label, key, query) in zip(st.columns(3), quick_examples):
                with column:
                    icon = {"signal":"traffic", "speed":"speed", "alcohol":"science"}[key]
                    st.button(label, icon=f":material/{icon}:", key=f"quick_{key}", use_container_width=True, on_click=set_question, args=(query,))

ids = tuple(engine.cases)
related = tuple(k for k in result.case_ids if k in engine.cases) if result else ()
preferred = related[0] if related else "OT06" if "OT06" in ids else ids[0]
applied = result_version(engine,result)
context = (st.session_state.attempt, bool(result), preferred, applied)
if st.session_state.get("selection_context") != context:
    st.session_state.graph_picker = preferred
    st.session_state.rule_picker = preferred
    st.session_state.selection_context = context
    st.session_state.pop("graph_version", None)


def sync_case(source, dest):
    st.session_state[dest] = st.session_state[source]
    st.session_state.pop("graph_version", None)


def case_name(code):
    return f"{code} · {engine.cases[code].label}"


with graph_tab:
    with st.container(key="graph_card"):
        html('<div class="rowtitle"><strong>Đồ thị tri thức</strong></div>')
        if related:
            st.caption("Mã từ tình huống hiện tại · "+" · ".join(related))
        else:
            st.caption("Sơ đồ minh họa, chưa có kết luận cho câu hỏi hiện tại." if result or reference_note else
                       "Khám phá cơ sở tri thức theo từng hành vi. Tìm bằng mã hoặc tên hành vi.")
        left, right = st.columns([2,1])
        with left:
            chosen = st.selectbox("Hành vi cần xem",ids,key="graph_picker",format_func=case_name,
                                  on_change=sync_case,args=("graph_picker","rule_picker"))
        options = versions(engine.graph,chosen)
        if st.session_state.get("graph_version") not in options:
            st.session_state.graph_version = applied if applied in options else options[0]
        with right:
            selected = st.selectbox("Thời gian áp dụng",options,key="graph_version",
                              format_func=lambda node: version_title(engine.graph.nodes[node]))
        if selected == applied:
            if reference_note:
                st.info(reference_note)
            else:
                html('<div class="stage">Đúng phiên bản được dùng trong câu trả lời</div>')
        else:
            st.caption("Đang xem quy tắc tham khảo. Các chế tài trong sơ đồ chỉ áp dụng khi đủ điều kiện.")
        html('<div class="legend"><span>Hành vi</span><span>Quy tắc</span><span>Điều kiện</span>'
             '<span>Chế tài</span><span>Căn cứ</span></div>')
        svg, height = graph_svg(engine.graph,chosen,selected)
        components.html(graph_html(svg),height=min(height+59,610),scrolling=False)
        terms = [engine.graph.nodes[n]["label"] for n in engine.graph.predecessors("act:"+chosen)
                 if engine.graph.nodes[n]["kind"]=="Cách diễn đạt"]
        if terms:
            st.caption("Cách diễn đạt trong Knowledge Graph · "+" · ".join(terms))
        st.download_button("Tải sơ đồ SVG",svg,chosen+"_"+engine.graph.nodes[selected]["effective_from"]+".svg",
                           "image/svg+xml", icon=":material/download:")
    with st.expander("Đồ thị chi tiết · Tất cả phiên bản và quan hệ"):
        st.graphviz_chart(draw_case(engine, chosen), use_container_width=True)
        st.caption(f"Toàn bộ Knowledge Graph có {engine.graph.number_of_nodes():,} nút và {engine.graph.number_of_edges():,} cạnh.")
        st.download_button("Tải toàn bộ GraphML", graphml(engine), "do_thi.graphml","application/graphml+xml")

with rules_tab:
    html('<div class="rowtitle"><strong>Luật IF–THEN</strong></div>')
    st.caption(f"{len(engine.rules)} quy tắc · Xem điều kiện và kết luận của từng trường hợp.")
    case_id = st.selectbox("Quy tắc", ids, key="rule_picker",
                           format_func=case_name, on_change=sync_case, args=("rule_picker","graph_picker"))
    case = engine.cases[case_id]
    if selected != versions(engine.graph,case_id)[0]:
        st.info("Thẻ này trình bày phiên bản chính trong bảng dữ liệu. Xem phiên bản lịch sử ở thẻ Đồ thị tri thức.")
    st.caption(f"{case.subject} · {case.vehicle} · Phiên bản từ {case.starts:%d/%m/%Y}")
    left, right = st.columns(2)
    with left, st.container(key="rule_if"):
        st.markdown('<div class="section-kicker">NẾU · IF</div><h3 class="section-title">Điều kiện áp dụng</h3>',
                    unsafe_allow_html=True)
        st.write(case.condition)
        if case.scope:
            st.caption(case.scope)
        for number, item in enumerate(engine.rules[case_id].checks, 1):
            alternatives = item if isinstance(item, tuple) else (item,)
            condition = " HOẶC ".join(describe(check, engine.facts) for check in alternatives)
            label = " / ".join(engine.facts[c.key].label for c in alternatives)
            state = ""
            if (result and result.case_ids == (case_id,) and
                    selected == versions(engine.graph, case_id)[0] and
                    (applied == selected or (result.status == "clarify" and fields.get("event_date")
                     and engine.rule_at(case_id, fields["event_date"]) == selected))):
                for tag in ("Đạt", "Không khớp", "Thiếu dữ kiện"):
                    if f"{tag} — {label}" in result.trace:
                        state = f'<strong class="codebadge">{tag}</strong>'
                        break
            html(f'<div class="source"><span class="codebadge">{number:02d}</span>'
                 f'<span>{escape(condition)}</span>{state}</div>')
    with right, st.container(key="rule_then"):
        st.markdown('<div class="section-kicker">THÌ · THEN</div><h3 class="section-title">Hình thức xử phạt</h3>',
                    unsafe_allow_html=True)
        if case.minimum is None:
            st.write(case.primary)
        else:
            st.write(f"{case.primary} từ {case.minimum:,} đến {case.maximum:,} đồng".replace(",", "."))
        if case.points:
            st.write(f"Trừ {case.points} điểm GPLX theo điều khoản")
        if case.additional:
            st.write(case.additional)
        if case.remedy:
            st.write(case.remedy)
        st.divider()
        for reference in (case.reference, case.secondary_reference, case.remedy_reference, case.amendment):
            if reference:
                st.caption(clause_label(reference))
    st.caption(f"Mã {case_id} · Dòng {case.row} trong bảng dữ liệu")

st.markdown('<div class="page-note">CS217 · Project 04 &nbsp; / &nbsp; '
            'Dữ liệu phục vụ học tập. Hãy kiểm tra văn bản gốc trước khi áp dụng.</div>', unsafe_allow_html=True)
