"""IT100 v1.1. Default operation runs Rule-based only and leaves model jobs pending."""
import argparse
from collections import Counter
from copy import deepcopy
from hashlib import sha256
import json
from time import sleep

from benchmark import load_dataset, run
from knowledge import ROOT
import gemini_queue as queue

OLD = ROOT / "data/independent_100.json"
NEW = ROOT / "data/independent_100_v1_1.json"
BLIND = ROOT / "data/independent_100_v1_1_blind.jsonl"
FREEZE = ROOT / "data/independent_freeze_v1_1.json"
OUT = ROOT / "results/independent_100_v1_1.json"
CHANGES = ROOT / "review_v1/IT100_proposals.json"
EXPECTED = {"IT010", "IT012", "IT014", "IT015", "IT018", "IT043", "IT060", "IT065"}


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def write_new(path, text):
    with path.open("x", encoding="utf-8", newline="\n") as f:
        f.write(text)


def encode(obj):
    return json.dumps(obj, ensure_ascii=False, indent=2) + "\n"


def revised(source, proposals):
    data = deepcopy(source)
    data["version"] = "IT100-v1.1"
    data["parent_version"] = source["version"]
    data["revised_ids"] = sorted(EXPECTED)
    data["provenance"] += " V1.1 làm rõ hậu quả ở 7 câu và ngày xảy ra ở IT065, giữ nguyên toàn bộ nhãn của v1."
    indexed = {x["id"]: x for x in data["cases"]}
    if len(indexed) != 100 or len(proposals) != 8 or {p["id"] for p in proposals} != EXPECTED:
        raise ValueError("Cần đủ 100 câu và đúng 8 đề xuất")
    for p in proposals:
        x = indexed[p["id"]]
        if x["question"] != p["original"] or not p["preserve_existing_label_if_approved"]:
            raise ValueError("Đề xuất khác phiên bản gốc " + x["id"])
        q = p["proposed_question"]
        if p["id"] == "IT065":
            ok = "Ngày 17/05/2026" in q and "20,01 km/h" in q and "biên bản" not in q
        else:
            ok = any(s in q.casefold() for s in ("không gây tai nạn", "ko gây tai nạn"))
        if not ok or q == x["question"]:
            raise ValueError("Chưa làm rõ câu " + x["id"])
        x["question"] = q
    return data


def blind(data):
    return "".join(json.dumps({"id": x["id"], "question": x["question"]}, ensure_ascii=False) + "\n"
                   for x in data["cases"])


def verify_manifest(path):
    for name, value in read(path).items():
        if digest(ROOT/name) != value:
            raise ValueError("File khác bản đóng băng " + name)


def initialize():
    previous = ROOT/"data/independent_freeze.json"
    verify_manifest(previous)
    if any(p.exists() for p in [NEW, BLIND, FREEZE, OUT]):
        raise FileExistsError("Đã có file v1.1, dùng lệnh mặc định để kiểm tra")
    data = revised(load_dataset(OLD), read(CHANGES))
    write_new(NEW, encode(data))
    write_new(BLIND, blind(data))
    names = set(read(previous)) | {"requirements.txt", "gemini_queue.py", "run_it100_v11.py",
                                  *(p.relative_to(ROOT).as_posix() for p in [NEW,BLIND,CHANGES])}
    write_new(FREEZE, encode({name: digest(ROOT/name) for name in sorted(names)}))


def verify():
    verify_manifest(FREEZE)
    data = load_dataset(NEW)
    if data != revised(load_dataset(OLD), read(CHANGES)) or BLIND.read_text("utf8") != blind(data):
        raise ValueError("Dữ liệu v1.1 không khớp 8 sửa đổi hoặc có nhãn trong bộ ẩn")
    return data


def report(doc):
    def records(d):
        return {r["case_id"]:r for r in d["records"] if r["system"]=="rules"}
    old = read(ROOT/"results/independent_100.json")
    if old["configuration"]["dataset_sha256"] != digest(OLD) or (
            old["configuration"]["implementation_sha256"] != doc["configuration"]["implementation_sha256"]):
        raise ValueError("Không thể so sánh vì Baseline khác phiên bản")
    before, after = records(old), records(doc)
    if len(after)!=100 or after.keys()!=before.keys() or any(
            x["state"]!="completed" for x in [*after.values(),*before.values()]):
        raise ValueError("Thiếu dự đoán Rule-based")
    def count(rows):
        return sum(x["scores"]["passed"] for x in rows.values())
    def display(r):
        return r["prediction"]["status"] + (" (đạt)" if r["scores"]["passed"] else " (chưa đạt)")
    lines = ["# IT100 v1.1 · Rule-based", "",
             "[Bộ nhãn](../data/independent_100_v1_1.json) · [Chỉ câu hỏi](../data/independent_100_v1_1_blind.jsonl) · [SHA-256](../data/independent_freeze_v1_1.json) · [Checkpoint](../results/independent_100_v1_1.json)", "",
             f"Pass Rate của v1 là {count(before)}/100 và của v1.1 là {count(after)}/100. "
             "Giữ nguyên thuật toán và nhãn. Tám câu được làm rõ sau khi đã xem kết quả v1. Đây là lần đo lại trên dữ liệu đã hiệu đính, không phải một tập mù mới.", "",
             f"Unsafe Answers theo bộ chấm IT100 v1.1 gồm {sum(x['scores']['unsafe_answer'] for x in after.values())} câu. "
             "Kết quả chỉ phản ánh độ khớp với Ground Truth của nhóm.", "",
             "| ID | Câu v1.1 | v1 | v1.1 |", "|---|---|---|---|"]
    for x in read(CHANGES):
        k = x["id"]
        lines.append(f"| {k} | {x['proposed_question']} | {display(before[k])} | {display(after[k])} |")
    states = Counter(r["state"] for r in doc["records"] if r["system"]!="rules")
    lines += ["",f"Lượt LLM đang chờ {states['not_run']}, hoàn tất {states['completed']}, lỗi {states['error']}. "
              "Không tính lượt chờ là thất bại.", ""]
    (ROOT/"report/Independent_100_v1_1.md").write_text("\n".join(lines),encoding="utf8")


def prepare_offline():
    # An interruption while the pending rows are first written can leave a
    # valid but partial file. Resume the rules-only run before queue validation.
    size = 100 * (1 + 2 * len(queue.MODELS))
    for attempt in range(6):
        try:
            if not OUT.exists() or len(read(OUT)["records"]) < size:
                run(NEW, OUT, ["rules"], queue.MODELS)
            return queue.prepare(OUT, NEW)[0]
        except PermissionError:
            if attempt == 5:
                raise
            sleep(0.2 * (attempt+1))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--init", action="store_true", help="Tạo mới một lần, không ghi đè dữ liệu")
    args = parser.parse_args()
    if args.init:
        initialize()
    verify()
    with queue.exclusive(OUT):
        doc = prepare_offline()
        report(doc)
    print(OUT)


if __name__ == "__main__":
    main()
