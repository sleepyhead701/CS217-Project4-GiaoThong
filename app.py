"""Giao diện chạy thử hỏi đáp và xem đồ thị."""

from textwrap import fill
import os

import graphviz
import networkx as nx
from openpyxl import load_workbook
import streamlit as st

from engine import Engine
from knowledge import SNAPSHOT, VEHICLE_NAMES, WORKBOOK, clause_label, describe
from llm import DEFAULT_MODEL, EXTRA_FIELDS, LLMError, OpenAIAnalyzer, answer_from_analysis

st.set_page_config(page_title="CS217 · Hỏi đáp giao thông", layout="wide")


@st.cache_resource
def load_engine():
    return Engine()


@st.cache_data
def load_examples():
    workbook = load_workbook(WORKBOOK, read_only=True, data_only=True)
    try:
        return {
            row[0]: (row[1], row[2])
            for row in workbook["Câu hỏi mẫu"].iter_rows(min_row=6, values_only=True)
            if row[0] and row[2]
        }
    finally:
        workbook.close()


def draw_case(engine: Engine, case_id: str) -> graphviz.Digraph:
    graph = engine.graph
    act = "act:" + case_id
    nodes = nx.descendants(graph, act) | set(graph.predecessors(act)) | {act}
    dot = graphviz.Digraph(graph_attr={"rankdir": "LR", "bgcolor": "transparent", "nodesep": "0.16"})
    colors = {
        "Cách diễn đạt": "#E5F0FB", "Hành vi": "#CAE4F7", "Quy tắc": "#CBEBE4",
        "Điều kiện IF": "#F1F4F8", "Điều khoản": "#F7EACD", "Văn bản": "#F8DFBD",
    }
    identifiers = {node: f"n{index}" for index, node in enumerate(graph.nodes) if node in nodes}
    for node in graph.nodes:
        if node in nodes:
            data = graph.nodes[node]
            dot.node(
                identifiers[node], fill(data["label"], width=35, break_long_words=False),
                shape="box", style="rounded,filled",
                fillcolor=colors.get(data["kind"], "#E6F0DC"), color="#7A91A4", fontname="Arial",
            )
    for start, end, data in graph.subgraph(nodes).edges(data=True):
        dot.edge(identifiers[start], identifiers[end], label=data["relation"].replace("_", " ").lower(),
                 fontsize="9", fontname="Arial")
    return dot


engine = load_engine()
examples = load_examples()
st.title("Hỏi đáp vi phạm giao thông")
st.caption(f"CS217 Project 4 · {len(engine.cases)} hành vi mẫu · Mốc đối chiếu {SNAPSHOT:%d/%m/%Y}")
st.session_state.setdefault("query", examples["QA01"][1])
st.session_state.setdefault("attempt", 0)

with st.sidebar:
    mode = st.selectbox("Cách phân tích câu hỏi", ("LLM + cơ sở tri thức", "Mẫu câu + cơ sở tri thức"),
                        index=0 if os.environ.get("OPENAI_API_KEY") else 1, key="analysis_mode")
    if mode.startswith("LLM"):
        api_key = st.text_input("OpenAI API key", value=os.environ.get("OPENAI_API_KEY", ""),
                                type="password", key="llm_api_key")
        model = st.text_input("Model", value=os.environ.get("OPENAI_MODEL", DEFAULT_MODEL), key="llm_model")
        st.caption("Câu hỏi được gửi đến OpenAI khi bấm Tra cứu.")

ask, graph_tab, rules_tab = st.tabs(["Hỏi đáp", "Đồ thị tri thức", "Bộ luật IF–THEN"])

with ask:
    st.write("Nhập một tình huống, kèm loại xe và ngày xảy ra nếu biết.")

    def pick_example():
        key = st.session_state.example
        if key:
            st.session_state.query = examples[key][1]

    st.selectbox("Câu hỏi mẫu từ Excel", (None, *examples), key="example",
                 format_func=lambda key: "Chọn một câu mẫu" if key is None else f"{key} · {examples[key][0]}",
                 on_change=pick_example)
    question = st.text_area("Câu hỏi tiếng Việt", key="query", height=90, max_chars=2000)
    if st.button("Tra cứu", type="primary"):
        st.session_state.active_query = question
        st.session_state.active_mode = mode
        st.session_state.supplied = {}
        st.session_state.analysis = None
        st.session_state.analysis_error = None
        st.session_state.attempt += 1
        if mode.startswith("LLM"):
            try:
                with st.spinner("Đang phân tích câu hỏi tiếng Việt…"):
                    st.session_state.analysis = OpenAIAnalyzer(api_key, model).analyze(question, engine)
            except LLMError as error:
                st.session_state.analysis_error = str(error)

    result = None
    if st.session_state.get("active_query") == question and st.session_state.get("active_mode") == mode:
        analysis = st.session_state.analysis
        if st.session_state.analysis_error:
            st.error(st.session_state.analysis_error)
        elif analysis is not None:
            result = answer_from_analysis(engine, analysis, st.session_state.supplied)
            with st.expander(f"Dữ kiện từ câu hỏi · {analysis.model}"):
                for code in analysis.case_ids:
                    st.write(engine.cases[code].label)
                    st.write(analysis.quotes[code])
                for key, value in analysis.facts.items():
                    label = EXTRA_FIELDS[key][0] if key in EXTRA_FIELDS else engine.facts[key].label
                    display = "Cần xác nhận" if value is None else value
                    st.write(label, display)
                    if key in analysis.quotes:
                        st.write(analysis.quotes[key])
        else:
            result = engine.answer(question, st.session_state.supplied)

    if result is not None:
        if result.status == "answer":
            for line in result.text.splitlines():
                st.write(line.strip())
        else:
            st.info(result.text)
        if result.evidence:
            st.markdown("\n".join(f"- [{item.text}]({item.url})" for item in result.evidence))
        if result.trace:
            with st.expander("Vết suy diễn"):
                for line in result.trace:
                    st.write(line)

        if result.missing:
            with st.form(f"followup_{st.session_state.attempt}"):
                filled = {}
                for key in result.missing:
                    if key == "vehicle":
                        filled[key] = st.selectbox("Loại phương tiện", result.vehicle_options, index=None,
                                                   format_func=VEHICLE_NAMES.get)
                    elif key == "event_date":
                        filled[key] = st.date_input("Ngày xảy ra hành vi", value=None, format="DD/MM/YYYY")
                    elif engine.facts[key].unit:
                        if engine.facts[key].unit in {"xe", "người"}:
                            filled[key] = st.number_input(engine.facts[key].label, min_value=0, value=None, step=1)
                        else:
                            precision = "%.3f" if key == "con_khi" else "%.2f"
                            filled[key] = st.number_input(engine.facts[key].label, min_value=0.0, value=None,
                                                           step=0.001 if key == "con_khi" else 0.01,
                                                           format=precision)
                    else:
                        filled[key] = st.selectbox(engine.facts[key].label, (True, False), index=None,
                                                   format_func=lambda choice: "Có" if choice else "Không")
                if st.form_submit_button("Tiếp tục suy diễn"):
                    updates = {key: value for key, value in filled.items() if value is not None}
                    if updates:
                        st.session_state.supplied.update(updates)
                        st.session_state.attempt += 1
                        st.rerun()

with graph_tab:
    st.subheader("Đường đi từ cách diễn đạt đến văn bản")
    st.caption(f"Toàn bộ đồ thị có {engine.graph.number_of_nodes()} nút và {engine.graph.number_of_edges()} cạnh.")
    ids = tuple(engine.cases)
    preferred = result.case_ids[0] if result and result.case_ids else ids[0]
    chosen = st.selectbox("Hành vi cần xem", ids, index=ids.index(preferred),
                          format_func=lambda code: f"{code} · {engine.cases[code].label}", key=f"graph_{preferred}")
    st.graphviz_chart(draw_case(engine, chosen), use_container_width=True)
    st.download_button(
        "Tải toàn bộ đồ thị GraphML", "\n".join(nx.generate_graphml(engine.graph)),
        "do_thi.graphml", "application/graphml+xml",
    )

with rules_tab:
    st.subheader(f"{len(engine.rules)} quy tắc IF–THEN")
    case_id = st.selectbox("Quy tắc", tuple(engine.cases), key="rule_picker",
                           format_func=lambda code: f"{code} · {engine.cases[code].label}")
    case = engine.cases[case_id]
    st.caption(f"Dòng Excel {case.row} · {case.subject} · {case.vehicle} · Phiên bản từ {case.starts:%d/%m/%Y}")
    st.markdown("**IF**")
    st.write(case.condition)
    if case.scope:
        st.write(case.scope)
    for item in engine.rules[case_id].checks:
        alternatives = item if isinstance(item, tuple) else (item,)
        st.write(" HOẶC ".join(describe(check, engine.facts) for check in alternatives))
    st.markdown("**THEN**")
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
    for reference in (case.reference, case.secondary_reference, case.remedy_reference, case.amendment):
        if reference:
            st.write(clause_label(reference))

