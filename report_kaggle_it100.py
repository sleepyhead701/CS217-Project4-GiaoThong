"""Re-score the saved IT100 v1.1 responses without contacting Kaggle."""
from collections import Counter
from statistics import median
import csv
import json
import re

import benchmark as b
from run_it100_v11 import verify, ROOT, OUT as OFFLINE, NEW, digest
from run_kaggle_it100 import MODELS,OUT

COLUMNS=("status_ok","penalty_ok","citation_ok","source_urls_ok","missing_ok","missing_exact","unsafe_answer","passed")
NAMES={MODELS[0]:"Gemini 3 Flash Preview",MODELS[1]:"GPT-5.4 Nano"}


def require(ok,message):
    if not ok:
        raise ValueError(message)


def collect():
    data=verify()
    byid={x["id"]:x for x in data["cases"]}
    doc=json.loads(OUT.read_text("utf8"))
    old=json.loads(OFFLINE.read_text("utf8"))
    for snapshot in (doc,old):
        require(snapshot["configuration"]["dataset_sha256"]==digest(NEW),"Sai phiên bản câu hỏi")
    require(old["configuration"]["implementation_sha256"]==doc["configuration"]["implementation_sha256"],"Mã nguồn không khớp")
    expected={(i,s,m) for i in byid for s in ("hybrid","direct") for m in MODELS}
    records=doc["records"]
    require({(r['case_id'],r['system'],r['model']) for r in records}==expected and len(records)==400,"Sai ID hoặc trùng")
    rules=[r for r in old["records"] if r["system"]=="rules"]
    require(len(rules)==100 and set(byid)=={r["case_id"] for r in rules},"Thiếu Rule-based")
    for r in rules+records:
        require(r["state"]=="completed","Chưa hoàn tất "+r["case_id"])
        p=b.validate_prediction(r["prediction"])
        require(p["answer"].strip() and b.score(byid[r["case_id"]],p,data["sources"])==r["scores"],"Sai điểm "+r["case_id"])
        if r["system"]!="rules":
            require(r['attempts'][-1].get('http')==200 and not r["attempts"][-1].get("error"),"Sai dấu vết")
    return doc,byid,rules


def safe(x):
    if isinstance(x,(list,dict)):
        return json.dumps(x,ensure_ascii=False)
    if isinstance(x,str) and x.lstrip().startswith(("=","+","-","@")):
        return "'"+x
    return x


def main():
    doc,byid,rules=collect()
    allrows=doc["records"]
    groups=[("Rule-based",rules)]+[(NAMES[m]+" · "+("LLM-only" if s=="direct" else "Hybrid"),
           [r for r in allrows if r["model"]==m and r["system"]==s]) for m in MODELS for s in ("direct","hybrid")]
    attempts=[a for r in allrows for a in r["attempts"]]
    initial,final=doc["initial_balance"],doc["balance"]
    daily=final["DAILY"]["used"]-initial["DAILY"]["used"]
    monthly=final["MONTHLY"]["used"]-initial["MONTHLY"]["used"]
    errors=Counter(a.get("reason",a.get("error")) for a in attempts if a.get("error"))
    lines=["# IT100 v1.1 · So sánh Rule-based, LLM-only và Hybrid","",
           "[Checkpoint Kaggle](../results/kaggle_it100_v11.json) · [Chi tiết 500 dòng](../results/kaggle_it100_v11.csv) · [Bộ câu hỏi](../data/independent_100_v1_1.json) · [Rule-based](Independent_100_v1_1.md)","",
           "400 tổ hợp câu hỏi, model và phương pháp đã hoàn tất qua Kaggle Model Proxy. 100 kết quả Rule-based lấy từ checkpoint offline cùng bộ dữ liệu và mã nguồn. Từng dự đoán được chấm lại bằng benchmark.score trước khi xuất bảng.","",
           "| Cấu hình | Đạt /100 | Khớp trạng thái /100 | Khớp chế tài /78 | Khớp tập căn cứ /83 | Unsafe Answers /22 |",
           "|---|---:|---:|---:|---:|---:|"]
    with (ROOT/"results/kaggle_it100_v11.csv").open("w",encoding="utf-8-sig",newline="") as f:
        w=csv.writer(f)
        w.writerow(["id","system","model","category","question","expected_status","status","gold_penalty","penalty",
                    "gold_citations","citations","required","missing",*COLUMNS,"answer","attempts","seconds"])
        for label,rows in groups:
            def count(k,only=None):
                return sum(r["scores"][k] for r in rows if not only or byid[r["case_id"]]["expected"][only])
            line=[label,count("passed"),count("status_ok"),count("penalty_ok","penalty"),count("citation_ok","citations"),count("unsafe_answer")]
            print(line)
            lines.append("| "+" | ".join(map(str,line))+" |")
            for r in rows:
                i=r["case_id"]
                e,p=byid[i]["expected"],r["prediction"]
                values=[i,r["system"],r["model"],r["category"],byid[i]["question"],e["status"],p["status"],
                        e["penalty"],p["penalty"],e["citations"],p["citations"],e["missing"],p["missing"],
                        *(r["scores"][k] for k in COLUMNS),p["answer"],len(r.get("attempts",[])),r["seconds"]]
                w.writerow([safe(x) for x in values])
    lines+=["","Pass Rate yêu cầu đồng thời đúng trạng thái, chế tài, tập mã căn cứ, URL thuộc danh sách chấp nhận và đủ trường cần hỏi. Hỏi thừa vẫn có thể đạt. Khớp căn cứ trong bảng chỉ xét tập mã. Unsafe Answers đếm lần đưa chế tài khi nhãn yêu cầu chưa kết luận. Đây là so khớp Ground Truth, không phải thẩm định pháp lý độc lập.","",
            "## Phân bố phản hồi","",
            "| Cấu hình | answer | clarify | excluded | no_data | version_gap |", "|---|---:|---:|---:|---:|---:|"]
    for label,rows in groups:
        c=Counter(r["prediction"]["status"] for r in rows)
        lines.append("| "+label+" | "+" | ".join(str(c[k]) for k in ("answer","clarify","excluded","no_data","version_gap"))+" |")
    lines+=["","## Số câu đạt theo nhóm","",
            "| Nhóm | Số câu | "+" | ".join(label for label,_ in groups)+" |","|---|---:|"+"---:|"*5]
    for cat,n in Counter(x["category"] for x in byid.values()).items():
        counts=[sum(r["scores"]["passed"] for r in rows if r["category"]==cat) for _,rows in groups]
        lines.append(f"| {cat} | {n} | "+" | ".join(map(str,counts))+" |")
    lines+=["","## Quota và độ tin cậy","",
            f"- Mốc thời gian UTC từ {doc['created_at_utc']} đến {doc['updated_at_utc']}.",
            f"- Quota ngày tăng mức sử dụng từ {initial['DAILY']['used']:.4f} lên {final['DAILY']['used']:.4f} USD, chênh lệch {daily:.4f} USD. Quota tháng tăng {monthly:.4f} USD. Đây là cùng một khoản sử dụng trên hai hạn mức.",
            f"- Còn {final['DAILY']['remaining']:.4f} USD trong ngày và {final['MONTHLY']['remaining']:.4f} USD trong tháng tại thời điểm chốt. Số dư theo tài khoản có thể gồm hoạt động khác.",
            f"- Nhật ký có {len(attempts)} lần bắt đầu gửi, gồm cả lỗi đường truyền và retry. Có {sum(a.get('http')==200 for a in attempts)} phản hồi HTTP 200. Không thể suy ra số lượt bị tính quota chỉ từ số lần gửi.",
            f"- Có {sum(len(r['attempts'])>1 for r in allrows)} tổ hợp cần hơn một lần gửi. Không thử lại vì điểm thấp. Các lượt thử cũ ở kaggle_smoke.json không được dùng để tính điểm.","",
            "| Cấu hình | Lần gửi | Token vào ghi nhận | Token ra ghi nhận | Trung vị giây/câu |",
            "|---|---:|---:|---:|---:|"]
    for label,rows in groups[1:]:
        att=[a for r in rows for a in r["attempts"]]
        inp,out=(sum(a.get("usage",{}).get(k,0) for a in att) for k in ("prompt_tokens","completion_tokens"))
        lines.append(f"| {label} | {len(att)} | {inp} | {out} | {median(r['seconds'] for r in rows):.2f} |")
    lines+=["","Token chỉ tính khi có usage. Thời gian cộng các lần gọi trên cùng câu, không gồm chờ hàng đợi. Lỗi trước lần thành công được giữ trong checkpoint.",""]
    for error,n in errors.most_common():
        lines.append(f"- {error} ({n})")
    lines+=["","## Cách diễn giải và giới hạn","",
            "LLM-only nhận câu hỏi, chỉ dẫn và danh sách nguồn chính thức. Hybrid nhận thêm danh mục hành vi và định nghĩa dữ kiện. Engine kiểm tra trích đoạn, chọn luật và lấy kết luận. Không đưa nhãn vào prompt. So sánh đo cả pipeline của từng phương pháp.",
            "","Đã thay đổi hướng dẫn JSON trong lúc chạy để bắt buộc answer có nội dung và tăng tính chính xác của trích đoạn. Giữ nguyên câu trả lời hợp lệ đã thu, kể cả khi không đạt. Do đó đây là lần đo có nhiều phiên bản hướng dẫn định dạng. Các lần gửi lại có thể nhận thông báo lỗi cấu trúc trước đó. Phân bố phiên bản của phản hồi cuối cùng như sau.","",
            "| SHA-256 adapter, 12 ký tự đầu | Số kết quả |","|---|---:|"]
    for version,n in Counter(r["attempts"][-1]["adapter"] for r in allrows).items():
        lines.append(f"| {version[:12]} | {n} |")
    lines+=["","Bộ câu hỏi được biên tập sau khi xem IT100 v1. Kết quả không nên được diễn giải như đánh giá mù trên người dùng thật. Không so Pass Rate này trực tiếp với Retrieval Hit Rate của RealWorld-50.","",
            "Để kiểm tra lại điểm offline, chạy `python -B report_kaggle_it100.py`. Xem [hướng dẫn](../KAGGLE_IT100.md).",""]
    (ROOT/"report/Kaggle_IT100_v1_1.md").write_text("\n".join(lines),encoding="utf8")
    print("Attempts",len(attempts),"daily",daily,"monthly",monthly)


if __name__=="__main__":
    main()
