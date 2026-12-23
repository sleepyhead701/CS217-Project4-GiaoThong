"""Trình bày dữ liệu đã có của Engine. Không thực hiện suy diễn hay gọi model."""
from base64 import b64encode
from datetime import date, datetime
from html import escape
from pathlib import Path
import re
import json
from textwrap import wrap

from knowledge import SNAPSHOT, VEHICLE_NAMES, fold
from engine import extract

HERE = Path(__file__).parent
STATUS = {"answer": "Đã xác định chế tài", "no_data": "Không có dữ liệu phù hợp",
          "excluded": "Trường hợp loại trừ", "version_gap": "Thiếu phiên bản áp dụng",
          "clarify": "Cần làm rõ tình huống"}

LOGO = """<div class="logo"><svg viewBox="0 0 44 44" width="43" height="43" aria-hidden="true">
<rect width="44" height="44" rx="13" fill="#0d3649"/><path d="M10 33 17 11h10l7 22" fill="#377af2"/>
<path d="M22 12v4m0 4v5m0 5v4" stroke="white" stroke-width="2.5" stroke-linecap="round"/>
</svg><div>Luật Giao thông<small>CS217 · PROJECT 04</small></div></div>"""


def hero(count):
    art = b64encode((HERE/"ui_assets"/"traffic.svg").read_bytes()).decode()
    return (f'<div class="hero"><img src="data:image/svg+xml;base64,{art}" alt="">'
            '<h1>Tra cứu vi phạm giao thông</h1>'
            '<div class="intro">Nêu loại xe, hành vi và ngày xảy ra để xem mức phạt và căn cứ pháp lý.</div>'
            '<div class="meta"><span><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8">'
            '<ellipse cx="12" cy="5" rx="8" ry="3"/><path d="M4 5v14c0 4 16 4 16 0V5M4 12c0 4 16 4 16 0"/></svg>'
            f'{count} hành vi</span><span><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8">'
            '<rect x="3" y="5" width="18" height="16" rx="3"/><path d="M3 10h18M8 2v6M16 2v6"/></svg>'
            f'Dữ liệu đến {SNAPSHOT:%d/%m/%Y}</span></div></div>')


def version_title(data):
    start = date.fromisoformat(data["effective_from"])
    end = date.fromisoformat(data.get("effective_to", SNAPSHOT.isoformat()))
    return f"{start:%d/%m/%Y} – {end:%d/%m/%Y}"


# A missing date in a general lookup is different from an unresolved date.
# Never turn a partial/invalid date or a notice date into a date of violation.
TIME_HINT = re.compile(
    r"\b(?:19|20|21)\d{2}\b|\b\d{1,2}[/-]\d{1,2}(?:[/-]\d+)?\b|\b\d{1,2}\.\d{1,2}\.\d{2,4}\b|"
    r"\b(?:ngay|hom|thang \d+|(?:tuan|thang|quy) (?:nay|truoc|sau)|nam ngoai|nam truoc|nam nay|nam sau|"
    r"sang nay|toi nay|chieu nay|toi qua(?! toc)|dem qua|mai|vua qua|luc do|"
    r"truoc day|cach day|dot truoc|gan day|tet|thoi diem|khi do|nam \d+)\b"
)


def lookup_context(question, supplied, analysis=None):
    """Return the original incident date and whether an undated lookup is safe."""
    if supplied.get("event_date") is not None:
        return supplied["event_date"], False
    if analysis is not None and (analysis.status != "single" or "event_date" in analysis.conflicts):
        return None, False
    facts = extract(question)
    day = facts["event_date"]
    if day is not None or facts["report_date"] is not None:
        return day, False
    return None, not TIME_HINT.search(" ".join(fold(question).split()))


def result_version(engine, result):
    # Only the date in the final answer identifies the applied version.
    if not result or result.status != "answer" or len(result.case_ids) != 1:
        return None
    m = re.search(r"ngày áp dụng (\d{2}/\d{2}/\d{4})", result.text.splitlines()[0])
    if m:
        return engine.rule_at(result.case_ids[0], datetime.strptime(m[1], "%d/%m/%Y").date())
    return None


def versions(graph, code):
    return sorted((k for k in graph.successors("act:"+code) if graph.nodes[k]["kind"] == "Quy tắc"),
                  key=lambda k: graph.nodes[k]["effective_from"], reverse=True)


SPEED_FIELDS = {"speed_min": "Tốc độ tối thiểu (km/h)", "speed_max": "Tốc độ tối đa (km/h)"}


def fact_label(engine, key):
    if key in SPEED_FIELDS:
        return SPEED_FIELDS[key]
    if key == "event_date":
        return "Ngày xảy ra hành vi"
    if key == "vehicle":
        return "Loại phương tiện"
    return engine.facts[key].label if key in engine.facts else key


def timeline(engine, result, supplied, reference_note=''):
    steps = []
    if reference_note:
        steps.append(("info", "Mốc tham khảo", reference_note))
    # Engine logs question labels. Show the required value for a matched IF
    # only when the selected version has one unambiguous matching condition.
    conditions = {}
    version = result_version(engine, result)
    if version:
        for target in engine.graph.successors(version):
            data = engine.graph.nodes[target]
            if data["kind"] == "Điều kiện IF":
                checks = json.loads(data["alternatives_json"])
                label = " / ".join(fact_label(engine, c["fact"]) for c in checks)
                conditions.setdefault(label, set()).add(data["label"])
    for key, val in supplied.items():
        if isinstance(val, bool):
            val = "Có" if val else "Không"
        elif isinstance(val, date):
            val = val.strftime("%d/%m/%Y")
        elif key == "vehicle":
            val = VEHICLE_NAMES.get(val, val)
        steps.append(("info", "Bạn đã bổ sung", f"{fact_label(engine,key)} · {val}"))
    kinds = {"Đạt": ("pass","Điều kiện đạt"), "Không khớp": ("fail","Điều kiện không khớp"),
             "Thiếu dữ kiện": ("wait","Thiếu dữ kiện")}
    for line in result.trace:
        prefix, _, detail = line.partition(" — ")
        if prefix in kinds and detail:
            expected = conditions.get(detail, set())
            if prefix == "Đạt" and len(expected) == 1:
                detail = next(iter(expected))
            steps.append((*kinds[prefix], detail))
        elif line.startswith("Đối sánh "):
            steps.append(("info","Đối sánh hành vi",line[len("Đối sánh "):]))
        elif prefix == "Phạm vi phủ định / bất định" and detail:
            key, _, val = detail.partition(" = ")
            steps.append(("info",prefix, fact_label(engine,key)+" · "+{"True":"Có","False":"Không","None":"Chưa rõ"}.get(val,val)))
        else:
            steps.append(("info", "Phân tích câu hỏi" if line.startswith("Phân tích") else "Đối chiếu dữ kiện", line))
    if not result.trace and result.case_ids:
        steps.append(("info", "Quy tắc đang xem xét", " · ".join(result.case_ids)))
    if result.missing:
        steps.append(("wait","Thông tin cần làm rõ", " · ".join(fact_label(engine,k) for k in result.missing)))
    detail = result.text.splitlines()[0]
    if result.status == "answer":
        detail = " · ".join(result.case_ids) + " · " + detail
    conclusion = "Kết quả tham khảo" if reference_note and result.status == "answer" else STATUS[result.status]
    steps.append(("pass" if result.status=="answer" else "wait" if result.status=="clarify" else "info",
                  conclusion,detail))
    return '<div class="trace">' + "".join(
        f'<div class="step {kind}"><span class="index">{i}</span><div><strong>{escape(label)}</strong>'
        f'<div class="sub">{escape(detail)}</div></div></div>' for i,(kind,label,detail) in enumerate(steps,1))+"</div>"


def label_of(data):
    label = data["label"]
    if "minimum" in data and "maximum" in data:
        label += f" · {data['minimum']:,} – {data['maximum']:,} đồng".replace(",",".")
    return label


def graph_svg(graph, code, rule):
    """Project one version into three lanes. Group IF nodes and show documents inside citations."""
    action = "act:"+code
    if rule not in versions(graph,code):
        raise ValueError("Sai phiên bản quy tắc")
    info = graph.nodes
    parts = []
    links = []
    palette = {"act":("#e8f0ff","#2455a0"),"rule":("#123c50","#ffffff"),
               "if":("#eef2f6","#405a74"),"out":("#dff6ed","#046454"),"ref":("#fff1d7","#8b510a")}
    def node(k, kind, x, top, title, lines):
        texts = [s for line in lines for s in wrap(line, width=34)]
        h = 52 + 20*len(texts)
        bg, ink = palette[kind]
        body = "".join(f'<text x="16" y="{49+20*i}">{escape(s)}</text>' for i,s in enumerate(texts))
        label = escape(title+" · "+" ".join(lines), quote=True)
        parts.append(f'<g data-node="{k}" tabindex="0" role="button" aria-label="{label}" transform="translate({x} {top})">'
                     f'<rect width="310" height="{h}" rx="13" fill="{bg}" stroke="{ink}" stroke-opacity=".3"/>'
                     f'<g fill="{ink}"><text x="16" y="24" font-weight="700">{escape(title)}</text>{body}</g></g>')
        return top+h
    def edge(a,b,path,relation):
        links.append(f'<path data-from="{a}" data-to="{b}" d="{path}" marker-end="url(#arrow)"><title>{escape(relation)}</title></path>')
    def curve(a,b,x,y,yy,relation):
        edge(a,b,f"M{x} {y} C{x+33} {y} {x+27} {yy} {x+58} {yy}",relation)
    targets=list(graph.successors(rule))
    attrs = [info[t]["label"] for t in targets if info[t]["kind"] in {"Chủ thể","Phương tiện"}]
    cond = [info[t]["label"] for t in targets if info[t]["kind"]=="Điều kiện IF"]
    y=node("a","act",16,16,"HÀNH VI  ·  "+code,[info[action]["label"]])
    edge("a","r",f"M171 {y}v32","Có trường hợp")
    ry=y+35
    y=node("r","rule",16,ry,"QUY TẮC  ·  "+code,[version_title(info[rule])," · ".join(attrs)])
    center=(ry+y)/2
    if cond:
        edge("r","c",f"M171 {y}v32","Yêu cầu")
        y=node("c","if",16,y+35,"ĐIỀU KIỆN IF", [f"{i}. {v}" for i,v in enumerate(cond,1)])
    bottom=16
    branches=[t for t in targets if graph[rule][t]["relation"]=="KẾT_LUẬN"]
    extras=[t for t in targets if info[t]["kind"]=="Điều khoản"]
    for i,b in enumerate(branches):
        tag="s"+str(i)
        refs=[v for v in graph.successors(b) if info[v]["kind"]=="Điều khoản"]
        ref_y=bottom
        mids=[]
        for j,r in enumerate(refs):
            rtag=tag+"p"+str(j)
            end=node(rtag,"ref",756,ref_y,"CĂN CỨ", [info[r]["label"]])
            mids.append((rtag,(ref_y+end)/2))
            ref_y=end+20
        end=node(tag,"out",386,bottom,info[b]["kind"].upper(),[label_of(info[b])])
        mid=(bottom+end)/2
        curve("r",tag,326,center,mid,"Kết luận")
        for dest,yy in mids:
            curve(tag,dest,696,mid,yy,"Căn cứ")
        bottom=max(end+20,ref_y)
    for j,r in enumerate(extras):
        end=node("e"+str(j),"ref",386,bottom,"CĂN CỨ CỦA QUY TẮC",[info[r]["label"]])
        curve("r","e"+str(j),326,center,(bottom+end)/2,"Căn cứ")
        bottom=end+20
    height=max(y+16,bottom)
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="1082" height="{height}" viewBox="0 0 1082 {height}" '
            'font-family="Segoe UI, Arial, sans-serif" font-size="14" role="group" aria-label="Knowledge Graph">'
            '<defs><marker id="arrow" markerWidth="7" markerHeight="7" refX="6" refY="3" orient="auto">'
            '<path d="M0 0L6 3 0 6Z" fill="#668699"/></marker></defs>'
            '<g stroke="#87a1b2" stroke-width="1.8" fill="none">'+"".join(links)+'</g>'+"".join(parts)+'</svg>'),height

def graph_html(svg):
    return """<!DOCTYPE html><html lang="vi"><meta charset="utf-8"><style>
    *{box-sizing:border-box}body{margin:0;color:#35526a;font:14px 'Segoe UI',Arial,sans-serif}
    nav{display:flex;align-items:center;gap:6px;margin-bottom:8px}
    button{border:1px solid #cddce4;border-radius:8px;padding:6px 11px;background:white;font:inherit;color:#15595c;cursor:pointer}
    button:hover{background:#ecfaf8}output{min-width:50px;text-align:center}small{margin-left:auto;font-size:13px}
    main{border:1px solid #dae5ed;overflow:auto;max-height:calc(100vh - 46px);border-radius:13px;background:radial-gradient(#dce5ec .9px,transparent 1px) 0 0/17px 17px}
    svg{height:auto;display:block}g[data-node]{cursor:pointer;outline:none}
    [data-node]:is(:focus,:hover,.picked) rect{stroke:#078578;stroke-width:3;stroke-opacity:1}
    .dim{opacity:.24}path.active{stroke:#08786c;stroke-width:3}
    @media(max-width:620px){small{display:none}}</style>
    <style>@media(max-width:650px){nav{gap:3px;flex-wrap:wrap}nav button{padding:5px}nav small{display:none}}</style>
    <nav><button aria-label="Thu nhỏ" id="minus">−</button><output></output><button aria-label="Phóng to" id="plus">+</button>
    <button id="fit">Vừa khung</button><button id="reset">Đặt lại</button><small>Chọn nút để xem liên kết trực tiếp</small></nav>
    <main>""" + svg + """</main><script>
    const root=document.querySelector('main'),svg=root.querySelector('svg'), nodes=[...document.querySelectorAll('[data-node]')], edges=[...document.querySelectorAll('[data-from]')];
    let scale=1, picked='';
    function zoom(n){scale=Math.max(.2,Math.min(n,2.6));svg.style.width=1082*scale+'px';document.querySelector('output').textContent=Math.round(scale*100)+'%'}
    function select(id){picked=id===picked?'':id;const lit=new Set([picked]);
      edges.forEach(e=>{const a=e.dataset.from,b=e.dataset.to,active=a===picked||b===picked;
        if(active){lit.add(a);lit.add(b)} e.classList.toggle('active',active);e.classList.toggle('dim',!!picked&&!active)});
      nodes.forEach(n=>{n.classList.toggle('picked',n.dataset.node===picked);n.classList.toggle('dim',!!picked&&!lit.has(n.dataset.node));n.setAttribute('aria-pressed',String(n.dataset.node===picked))})}
    nodes.forEach(n=>{n.onclick=()=>select(n.dataset.node);n.onkeydown=e=>{if(['Enter',' '].includes(e.key)){e.preventDefault();n.onclick()}}});
    const start=()=>{zoom(Math.min(1,Math.max(.88,root.clientWidth/1082)));select('');root.scrollTo(0,0)};
    document.getElementById('plus').onclick=()=>zoom(scale+.15);document.getElementById('minus').onclick=()=>zoom(scale-.15);
    document.getElementById('fit').onclick=()=>zoom(root.clientWidth/1082);
    document.getElementById('reset').onclick=start;document.addEventListener('keydown',e=>{if(e.key==='Escape')select('')});
    let width=-1;new ResizeObserver(()=>{if(root.clientWidth!==width){width=root.clientWidth;start()}}).observe(root);start()
    </script></html>"""


def query_guidance(question: str) -> str:
    """UI-only scope checks before dispatch. Never infer a sanction from these cues."""
    text = " ".join(re.findall(r"[a-z0-9]+", fold(question)))
    if (re.search(r"\b(hoc phi|le phi thi|chi phi hoc|gia khoa hoc)\b", text)
            and re.search(r"\b(lai xe|bang lai|sat hach|gplx)\b", text)
            and not re.search(r"\b(phat|vi pham|xu ly)\b", text)):
        return "Không có dữ liệu về chi phí đào tạo hoặc thi. Hệ thống chỉ tra cứu hành vi vi phạm giao thông."
    driver = re.search(r"\b(tai xe|nguoi lai|lai xe|nguoi dieu khien|toi lai)\b", text)
    passenger = re.search(r"\b(hanh khach|nguoi (?:di|ngoi) (?:cung|sau|tren xe)|nguoi duoc cho)\b", text)
    shared = re.search(r"\b(deu|ca hai|cung bi|lan luot|moi nguoi|tung nguoi)\b", text)
    if driver and passenger and (shared or question.count("?") >= 2):
        return ("Câu hỏi có nhiều chủ thể. Hãy tra riêng người lái và người đi cùng, "
                "nêu rõ hành vi của từng người để tránh bỏ sót một phần câu hỏi.")
    return ""
