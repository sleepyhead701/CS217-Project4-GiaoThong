"""Build the CS217 evaluation dashboard from local, immutable benchmark outputs."""
import base64, csv, hashlib, html, json, statistics, zipfile
from pathlib import Path
from collections import Counter
import matplotlib as mpl
mpl.use("Agg")
from matplotlib import pyplot as plt, font_manager
from matplotlib.patches import Rectangle

ROOT=Path(__file__).resolve().parent
R=ROOT/"results"
O=R/"official_v1"
OUT=O/"evaluation"
OUT.mkdir(exist_ok=True)
read=lambda f:json.loads(f.read_text(encoding="utf-8-sig"))
sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
lock=ROOT/"release/official_v1.json"
sources={}

def source(f):
    sources[f.relative_to(ROOT).as_posix()]=sha(f)
    return read(f)

def check(ok,msg):
    if not ok: raise ValueError(msg)

release=source(lock)
for name,h in release["files"].items():
    check(sha(ROOT/name)==h,name)
names=["Rule-based","LLM-only Gemini","LLM-only GPT","Hybrid Gemini","Hybrid GPT"]
old=["Rule-based","LLM-only 3.1","LLM-only 3.5","Hybrid 3.1","Hybrid 3.5"]
models=release["models"]
labels=["Rule-based","LLM-only","LLM-only","Hybrid","Hybrid"]
spec=[("rules",""),("direct",models[0]),("direct",models[1]),("hybrid",models[0]),("hybrid",models[1])]
def export(name,data):
    with (OUT/name).open("w",encoding="utf-8-sig",newline="") as f:
        w=csv.DictWriter(f,fieldnames=data[0])
        w.writeheader()
        w.writerows(data)
def ratio(a,b):
    return a/b if b else None
def pct(x):
    return "NA" if x is None else (f"{x*100:.1f}".rstrip("0").rstrip(".").replace(".",",")+"%")
def rowkey(r):return (r["system"],r["model"],r["case_id"])

strict=[]
for ds,src,lab,n in [("Regression-61",R/"gemini_full.json","evaluation.json",61),
                    ("IT100 v1.1",O/"combined/it100_scores.json","independent_100_v1_1.json",100),
                    ("Holdout-30",O/"combined/h30_scores.json","holdout30/gold.json",30)]:
    d=source(src)
    gold={x["id"]:x["expected"] for x in source(ROOT/"data"/lab)["cases"]}
    legacy=n==61
    pairs=[(s,m.replace(models[0],"gemini-3.1-flash-lite").replace(models[1],"gemini-3.5-flash-lite")) for s,m in spec] if legacy else spec
    check(len(gold)==n and len(d["records"])==5*n and set(map(rowkey,d["records"]))=={(s,m,i) for s,m in pairs for i in gold},ds)
    primary={}
    if not legacy:
        check(d["release"]==sha(lock),ds)
        primary={rowkey(r):r for r in source(O/("it100.json" if n==100 else "h30.json"))["records"]}
    for j,(s,m) in enumerate(pairs):
        group=[r for r in d["records"] if (r["system"],r["model"])==(s,m)]
        saved=next(x for x in d["summary"] if (x["system"],x["model"])==(s,m))
        for stage in (["archive"] if legacy else ["primary","combined"]):
            rows=[primary.get(rowkey(r),r) if stage=="primary" and r.get("supplemental") else r for r in group]
            done=[r for r in rows if r["state"]=="completed"]
            check(all(r["state"] in ("completed","error") for r in rows),ds)
            count=lambda key,subset=done:sum(r["scores"][key] for r in subset)
            answer=lambda r:gold[r["case_id"]]["status"]=="answer"
            cited=lambda r:bool(gold[r["case_id"]]["citations"])
            a=sum(map(answer,rows));c=sum(map(cited,rows))
            valid=[r for r in done if answer(r)]
            pred=Counter(r["prediction"]["status"] for r in valid)
            tp,fp,fn=[count("citation_"+k) for k in ("tp","fp","fn")]
            times=[r.get("seconds") for r in done]
            met=dict(pass_rate=count("passed")/n,status_accuracy=count("status_ok")/n,
                 sanction_accuracy=count("penalty_ok",valid)/a,
                 citation_exact_accuracy=count("citation_ok",filter(cited,done))/c,
                 missing_exact_accuracy=count("missing_exact")/n,
                 citation_precision=ratio(tp,tp+fp),citation_recall=ratio(tp,tp+fn),
                 unsafe_answers=count("unsafe_answer"),
                 latency_median_seconds=statistics.median(times) if times and None not in times else None)
            if stage!="primary":
                check(all(v==saved["metrics"][k] for k,v in met.items()) and saved["completed"]==len(done),ds+" "+s+m)
            strict.append(dict(dataset=ds,stage=stage,method=labels[j],model=m,config=(old if legacy else names)[j],
               total=n,completed=len(done),technical_errors=n-len(done),passed=count("passed"),**met,
               citation_f1=ratio(2*tp,2*tp+fp+fn),citation_tp=tp,citation_fp=fp,citation_fn=fn,
               answer_n=a,citation_n=c,answer_strict_pass=count("passed",valid),answer_to_answer=pred["answer"],
               over_clarification=pred["clarify"],over_clarification_rate=pred["clarify"]/a,answer_to_no_data=pred["no_data"]))
export("strict_metrics.csv",strict)
def select(ds,stage):return [x for x in strict if x["dataset"]==ds and x["stage"]==stage]
reg=select("Regression-61","archive")
it=select("IT100 v1.1","primary")
hold=select("Holdout-30","primary")
rw=source(O/"analysis/rw50_summary.json")
rub=[]
for j,k in enumerate(names):
    record=rw[k]
    detail=source(O/"analysis"/record["folder"]/"scores.json")
    check(detail["summary"]==record["combined"],k)
    for stage in ["primary","combined"]:
        sub=record[stage]
        grouped={"all":sub}
        if stage=="combined":grouped.update(detail["groups"])
        for section,obj in grouped.items():
            vals=dict(dataset="RealWorld-50",stage=stage,config=k,model=spec[j][1],group=section,
                n=obj["total"],completed=obj["states"]["completed"],technical_errors=obj["states"].get("error",0))
            for criterion,v in obj["review"].items():
                check(v["judged"]+v["na"]==vals["completed"] and v["pending"]==0,k)
                vals.update({criterion+"_"+z:x for z,x in v.items()})
            for status in ["answer","clarify","no_data"]:vals[status]=obj["statuses"].get(status,0)
            ret=obj["retrieval"]
            for z in ["logged","hit_rate","macro_recall","mean_candidates"]: vals[z]=ret[z]
            rub.append(vals)
export("rw50_rubric.csv",rub)
ab=source(R/"validation/comparison.json")
hist=source(R/"kaggle_it100_v11.json")
baseline=[ab["IT100"]["baseline"]["passed"]]+[sum(r["scores"]["passed"] for r in hist["records"] if (r["system"],r["model"])==pair) for pair in spec[1:]]
export("it100_comparison.csv",[dict(config=k,baseline=baseline[i],official=it[i]["passed"],delta_pp=it[i]["passed"]-baseline[i],reused=i in (1,2)) for i,k in enumerate(names)])
export("rules_ablation.csv",[dict(dataset=k,variant=variant,**v) for k in ("Development","Challenge","Holdout","IT100") for variant,v in ab[k].items()])
print("verified",len(strict),len(rub),baseline,[r["over_clarification"] for r in it])

font="Arial" if any(f.name=="Arial" for f in font_manager.fontManager.ttflist) else "DejaVu Sans"
mpl.rcParams.update({"font.family":font,"svg.fonttype":"path","svg.hashsalt":"CS217"})
ink="#142f49"; muted="#45627b"; faint="#e9eff4"; teal="#06776d"; blue="#315bb3"; gold="#ebaa40"
colors=["#536883",blue,blue,teal,teal]
plots=[]
def txt(x,y,label,size=17,color=ink,b=False,align="left"):
    ax.text(x,y,label,fontsize=size,va="center",ha=align,weight="bold" if b else "normal",color=color)
def box(x,y,w,h,col):
    ax.add_patch(Rectangle((x,y),w,h,facecolor=col,edgecolor="none"))
def start(title,subtitle):
    global fig,ax
    fig=plt.figure(figsize=(16,9),facecolor="white")
    ax=fig.add_axes((0,0,1,1),xlim=(0,1600),ylim=(900,0));ax.axis("off")
    box(68,49,43,7,teal)
    txt(128,52,"CS217    /    PROJECT 4     •     ĐÁNH GIÁ THỰC NGHIỆM",13,teal,True)
    txt(1530,52,f"{len(plots)+1:02d}   /   07",14,muted,True,"right")
    txt(68,115,title,30,ink,True)
    txt(69,175,subtitle,17,muted)
def finish(slug,caption,foot):
    box(68,791,1462,2,faint)
    txt(69,838,foot,14,muted)
    for ext in ("png","svg"):
        fig.savefig(OUT/(slug+"."+ext),dpi=150,metadata={"Date":None} if ext=="svg" else None)
    plt.close(fig); plots.append((slug,caption))
def label(i,y,legacy=False):
    box(70,y-15,7,30,colors[i])
    txt(91,y,(old if legacy else names)[i],17,colors[i],True)
def bar(x,y,w,v,col):
    box(x,y-15,w,30,faint)
    box(x,y-15,w*v,30,col)
def head(x,t):txt(x,262,t,16,ink,True)
def cell(x,y,w,v,t):
    bg="#f2f4f6" if v is None else ["#eaf1f8","#cce6ea","#8dcfc6","#32887e","#075e59"][min(4,int(v*5))]
    box(x+4,y-34,w-8,68,bg)
    txt(x+w/2,y,t,17,"white" if v is not None and v>=.6 else ink,True,"center")
def matrix(headers,items,startx=400):
    width=(1530-startx)/len(headers)
    for j,t in enumerate(headers):txt(startx+(j+.5)*width,261,t,15,ink,True,"center")
    for i,values in enumerate(items):
        y=347+i*90
        label(i,y)
        for j,(v,t) in enumerate(values):cell(startx+j*width,y,width,v,t)
start("Strict Pass Rate trên IT100 và Holdout-30","Hybrid Gemini đạt cao nhất ở cả hai tập. Holdout-30 được giữ riêng trong giai đoạn hiệu chỉnh.")
head(70,"Cấu hình");head(400,"IT100 v1.1   /   100 câu");head(991,"Holdout-30   /   30 câu")
for i,k in enumerate(names):
    y=348+90*i;label(i,y)
    for x,data in [(400,it),(991,hold)]:
        r=data[i];v=r["pass_rate"]
        bar(x,y,361,v,colors[i]);txt(x+382,y,pct(v),18,ink,True)
        txt(x+532,y,str(r["passed"])+"/"+str(r["total"]),13,muted,False,"right")
finish("01_strict_pass","Strict Pass Rate","Cùng thang 0–100%. Gemini 3 Flash Preview và GPT-5.4 nano. IT100 dùng để kiểm tra hồi quy sau hiệu chỉnh.")
start("Hệ thống xử lý 22 câu đủ dữ kiện như thế nào?","Hybrid Gemini trả lời đúng 13 câu và hỏi lại 9 câu. LLM-only GPT hỏi lại cả 22 câu.")
segments=[("Đạt Strict Pass",teal),("Trả lời nhưng trượt","#c34b41"),("Hỏi lại",gold),("Không có dữ liệu","#677993")]
for (t,col),x in zip(segments,[70,417,858,1135]):
    box(x,251,23,23,col);txt(x+36,262,t,16,ink,True)
for i,r in enumerate(hold):
    y=348+i*90;label(i,y);x=405
    vals=[r["answer_strict_pass"],r["answer_to_answer"]-r["answer_strict_pass"],r["over_clarification"],r["answer_to_no_data"]]
    check(sum(vals)==22,"H30 bars")
    for n,(_,col) in zip(vals,segments):
        if n:
            w=n*51
            box(x,y-26,w,52,col);txt(x+w/2,y,str(n),18,ink if col==gold else "white",True,"center");x+=w
finish("02_holdout_behavior","Holdout-30 · hành vi trả lời","Đơn vị là số câu. Loại khỏi biểu đồ 4 câu cần hỏi lại và 4 câu ngoài phạm vi theo Ground Truth.")
for i,(title,ds) in enumerate([("Holdout-30",hold),("IT100 v1.1",it)],3):
    a=ds[0]["answer_n"];c=ds[0]["citation_n"];n=ds[0]["total"]
    start(title+"   /   Độ chính xác theo thành phần",f"Status và Missing Exact tính trên {n} câu. Sanction tính trên {a} câu cần trả lời. Citation Exact tính trên {c} câu cần căn cứ.")
    matrix(["Status","Sanction","Citation Exact","Missing Exact","Strict Pass"],
           [[(r[k],pct(r[k])) for k in ["status_accuracy","sanction_accuracy","citation_exact_accuracy","missing_exact_accuracy","pass_rate"]] for r in ds])
    finish(f"0{i}_metrics_{n}",title+" · chỉ số thành phần","Màu đậm biểu thị tỷ lệ cao. Strict Pass yêu cầu đủ các trường bắt buộc, cho phép hỏi thêm trường ngoài nhãn.")
start("RealWorld-50   /   Đánh giá theo rubric","Hai cấu hình Hybrid chưa xử lý đủ điều kiện ở cả 10 câu Boundary. Grounding có ít phản hồi đủ bằng chứng.")
items=[]
for k in names:
    series=[]
    for group,metric in [("all","intent"),("all","handling"),("boundary","handling"),("all","grounding")]:
        row=next(x for x in rub if x["config"]==k and x["stage"]=="combined" and x["group"]==group)
        t=row[metric+"_judged"];val=row[metric+"_passed"]
        series.append((ratio(val,t),f"{val}/{t}" if t else "NA"))
    items.append(series)
matrix(["Intent","Handling","Handling · biên","Grounding"],items)
finish("05_rw50_rubric","RealWorld-50 · rubric","AI chấm theo từng tiêu chí sau chạy bù. NA loại khỏi mẫu số. RW09 Hybrid GPT lỗi kỹ thuật. Cột biên là một phần của Handling.")
start("Regression-61   /   Kết quả lưu trữ","Hai model Gemini Flash Lite thuộc đợt chạy trước. Rule-based đạt 61/61 trên tập phát triển.")
head(69,"Cấu hình");head(400,"Strict Pass Rate");head(1138,"Số đạt");head(1336,"Lỗi kỹ thuật")
for i,r in enumerate(reg):
    y=348+i*90;label(i,y,True);bar(400,y,520,r["pass_rate"],colors[i])
    txt(948,y,pct(r["pass_rate"]),17,ink,True)
    txt(1180,y,str(r["passed"])+"/61",17,ink,True,"center")
    txt(1410,y,str(r["technical_errors"]),17,"#ab3c2b" if r["technical_errors"] else muted,True,"center")
finish("06_regression61","Regression-61 · lịch sử","3.1 và 3.5 là hai phiên bản Gemini Flash Lite. Lỗi kỹ thuật được tính vào mẫu số. Không dùng tập này để suy ra khả năng tổng quát.")
start("IT100 v1.1   /   So sánh trước và sau cải tiến","Hybrid Gemini tăng 16 điểm phần trăm. Kết quả LLM-only được dùng lại trong cả hai lần tổng hợp.")
head(69,"Cấu hình");head(409,"Strict Pass Rate");head(1126,"Trước → sau");head(1380,"Thay đổi")
for i,r in enumerate(it):
    y=344+i*90;label(i,y)
    lo=baseline[i];hi=r["passed"];x=415
    box(x,y-2,630,4,faint);box(x+lo*6.3,y-4,(hi-lo)*6.3,8,colors[i])
    if hi!=lo:ax.scatter(x+lo*6.3,y,s=155,facecolor="white",edgecolor=colors[i],linewidth=2,zorder=2)
    ax.scatter(x+hi*6.3,y,s=160,color=colors[i],zorder=3)
    txt(1202,y,f"{lo}% → {hi}%",17,ink,True,"center")
    txt(1444,y,f"+{hi-lo}" if hi!=lo else "Dùng lại",16,teal if hi!=lo else muted,True,"center")
for v in range(0,101,25):txt(415+6.3*v,760,str(v)+"%",12,muted,False,"center")
finish("07_it100_change","IT100 · trước và sau","Tròn rỗng là Baseline, tròn đặc là bản chốt. Chênh lệch tính bằng điểm phần trăm. Không quy toàn bộ mức tăng cho một thuật toán.")

notes=[
"Holdout-30 là phép đo độc lập của bản đã khóa. Hybrid Gemini đạt 20/30, trong đó 13/22 câu đủ dữ kiện, 3/4 câu cần hỏi lại và 4/4 câu ngoài phạm vi. Có 0 Unsafe Answers theo trạng thái ở cả năm cấu hình. Cỡ mẫu nhỏ, chưa đủ để suy ra chênh lệch có ý nghĩa thống kê.",
"Trên 22 câu cần kết luận, Hybrid Gemini trả lời đúng 13 và hỏi lại 9. LLM-only Gemini trả lời 21 nhưng không lượt nào khớp đủ căn cứ. Trong 21 lượt này có 7 lượt khớp chế tài. LLM-only GPT hỏi lại 22/22.",
"IT100 v1.1 đã dùng trong hiệu chỉnh. Rule-based tăng từ 24 lên 35, Hybrid Gemini từ 65 lên 81, Hybrid GPT từ 36 lên 41 câu. LLM-only tái sử dụng kết quả cũ, từng có điều chỉnh định dạng prompt. Đây là so sánh mô tả. Phép loại bỏ Embedding trên Rule-based cho 33/100, bản đầy đủ đạt 35/100.",
"IT100 và Holdout dùng kết quả đợt chính, tối đa 4 lần thử mỗi khóa. IT083 Hybrid GPT lỗi kỹ thuật, sau chạy bù vẫn trượt. CSV tách primary và combined. Không cộng hai phiên. Hai model là google/gemini-3-flash-preview và openai/gpt-5.4-nano-2026-03-17.",
"Regression-61 là kết quả lịch sử từ gemini_full.json, dùng Gemini 3.1 và 3.5 Flash Lite. 19 lượt lỗi kỹ thuật vẫn nằm trong mẫu số. Kết quả 61/61 của Rule-based phản ánh tập phát triển. Không gộp các tập để tính điểm chung.",
"RealWorld-50 là AI technical review, gồm 50 phiếu Rule-based V3 và 199 phản hồi hợp lệ sau bổ sung. Chưa có đánh giá độc lập. Hybrid GPT có 46 phản hồi đợt chính, thêm RW03, RW28, RW41. RW09 vẫn lỗi. Chỉ Rule-based có nhật ký ứng viên cho 33 câu Retrieval, Hit Rate 24/33, Macro Recall 71,21%.",
"Intent xét ý và vai trò, Handling xét dữ kiện và ngoại lệ, Grounding xét căn cứ cho kết luận. NA bị loại khỏi mẫu số. Số phản hồi có thể chấm Grounding khác nhau. Không coi điểm rubric là Accuracy pháp lý. GPT LLM-only có Intent 50/50 nhưng hỏi lại cả 50 câu.",
"Strict Pass đòi status, penalty, tập ID trích dẫn, URL và đủ slot cần thiết. Missing Exact đòi đúng tập slot. Status, Missing Exact và Strict Pass dùng toàn tập. Sanction chỉ xét câu cần trả lời. Citation Exact chỉ xét câu cần trích dẫn. Over-clarification là tỷ lệ hỏi lại trên câu cần trả lời.",
"Citation Precision, Recall và F1 tính micro từ TP, FP, FN trên lượt hoàn tất. Unsafe Answers đếm lượt kết luận khi nhãn không yêu cầu kết luận. Latency là trung vị giây trên lượt có kết quả, để trống nếu thiếu nhật ký. Các lần chạy khác môi trường. CSV dùng tỷ lệ từ 0 đến 1."
]
def table(title,headers,rows):
    return '<section><h2>'+title+'</h2><div class="scroll"><table><thead><tr>'+''.join('<th>'+x+'</th>' for x in headers)+'</tr></thead><tbody>'+''.join('<tr>'+''.join('<td>'+str(x)+'</td>' for x in r)+'</tr>' for r in rows)+'</tbody></table></div></section>'
doc="""<!doctype html><html lang="vi"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>CS217 · Evaluation Metrics</title>
<style>
*{box-sizing:border-box}body{background:#f1f5f8;color:#142f49;font:16px/1.55 Arial,sans-serif;margin:0}main{max-width:1200px;margin:auto;padding:24px 3%}h1{line-height:1.2;margin:8px 0 22px;font-size:clamp(24px,4vw,38px)}b{color:#06776d}button{background:white;color:#29435c;font:inherit;padding:7px 12px;cursor:pointer;border:1px solid #cfdae4;border-radius:7px;margin:0 4px 7px 0}button[aria-pressed=true]{background:#075e59;color:white}img,section{display:block;width:100%;border-radius:12px;margin:12px 0 22px;background:white}section{padding:22px}.scroll{overflow:auto}table{width:100%;border-collapse:collapse;font-size:14px;white-space:nowrap}th,td{text-align:right;padding:10px 8px;border-bottom:1px solid #dde7ee}th:first-child,td:first-child{text-align:left;font-weight:bold}th{background:#e3eff1}h2{margin:0 0 14px;font-size:21px}td:first-child{color:#075e59}li{margin-bottom:12px}[hidden]{display:none!important}
@media print{nav{display:none}img[hidden]{display:block!important}img,section{break-inside:avoid}main{padding:0}td,th{font-size:10px;padding:4px}}
</style><main><b>CS217　/　PROJECT 4　 ·　 EVALUATION METRICS</b><h1>Hỏi đáp Luật Giao thông theo ngữ nghĩa</h1><nav>"""
for i,(_,name) in enumerate(plots):
    doc+=f'<button aria-pressed="{str(i==0).lower()}" onclick="show({i})">{name}</button>'
doc+='</nav>'
for i,(slug,name) in enumerate(plots):
    pic=base64.b64encode((OUT/(slug+".png")).read_bytes()).decode()
    doc+=f'<img alt="{name}" {"hidden" if i else ""} src="data:image/png;base64,{pic}">'
doc+="""<script>function show(n){document.querySelectorAll("img").forEach((el,i)=>el.hidden=i!==n);document.querySelectorAll("button").forEach((el,i)=>el.setAttribute("aria-pressed",String(i===n)))}</script>"""
for title,group in [("Holdout-30",hold),("IT100 v1.1",it),("Regression-61 · lịch sử",reg)]:
    doc+=table(title,["Cấu hình","Đạt","Strict Pass","Status","Sanction","Citation Exact","F1 trích dẫn","Hỏi lại¹","Unsafe","Lỗi"],[
        [r["config"],f'{r["passed"]}/{r["total"]}',*[pct(r[t]) for t in ("pass_rate","status_accuracy","sanction_accuracy","citation_exact_accuracy","citation_f1")],
         f'{r["over_clarification"]}/{r["answer_n"]}',r["unsafe_answers"],r["technical_errors"]] for r in group])
doc+=table("RealWorld-50 · sau bổ sung",["Cấu hình","Intent","Handling","Handling · biên","Grounding","Phản hồi"],[
    [k,*[t for _,t in items[i]],str(rw[k]["combined"]["states"]["completed"])+"/50"] for i,k in enumerate(names)])
doc+='<section><h2>Cách đọc kết quả</h2><p>¹ Hỏi lại trên những câu đã đủ dữ kiện theo Ground Truth.</p><ul>'+''.join('<li>'+html.escape(t)+'</li>' for t in notes)+'</ul></section></main></html>'
(OUT/"Evaluation.html").write_text(doc,encoding="utf8")
md=["# CS217 · Evaluation Metrics","", "[Mở bảng tổng hợp offline](Evaluation.html) · [Strict metrics](strict_metrics.csv) · [Rubric](rw50_rubric.csv) · [IT100](it100_comparison.csv) · [Ablation Study](rules_ablation.csv)",""]
for i,(slug,name) in enumerate(plots):
    md += ["## "+name,"",f"![{name}]({slug}.png)","",f"[SVG]({slug}.svg)",""]
md+=["## Phạm vi và cách tính","",*["- "+t for t in notes],"","Development là Regression-61. Holdout trong rules_ablation.csv là bộ 12 câu cũ, tách biệt Holdout-30. Challenge và Holdout cũ chỉ có số liệu Rule-based trong phép đối chiếu này.","","Chạy lại bằng `python -B build_evaluation_charts.py` ở thư mục dự án với Matplotlib. Các nguồn và SHA-256 có trong sources.json."]
(OUT/"README.md").write_text("\n".join(md)+"\n",encoding="utf8")
for f,h in sources.items():check(sha(ROOT/f)==h,f)
(OUT/"sources.json").write_text(json.dumps(sources,indent=2),encoding="utf8")
files=["README.md","Evaluation.html","strict_metrics.csv","rw50_rubric.csv","it100_comparison.csv","rules_ablation.csv","sources.json"]+[slug+"."+ext for slug,_ in plots for ext in ("png","svg")]
pack=OUT/"CS217_Evaluation.zip"
with zipfile.ZipFile(pack,"w",zipfile.ZIP_DEFLATED) as z:
    for file in files:z.write(OUT/file,file)
    z.write(Path(__file__),Path(__file__).name)
with zipfile.ZipFile(pack) as z:
    check(z.testzip() is None and len(z.namelist())==22,"zip")
print("OK",len(plots),"charts",pack.stat().st_size,"bytes")

