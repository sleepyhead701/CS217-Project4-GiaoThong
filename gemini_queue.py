"""Hàng đợi Gemini Free Tier. Mỗi lượt giữ quota trước khi mở kết nối."""
from contextlib import contextmanager
from datetime import datetime, timedelta, time as midnight
from getpass import getpass
import json
import os
import sys
from time import time, sleep, perf_counter
from zoneinfo import ZoneInfo

from benchmark import DATASET, load_dataset, predict, run, run_config, save_result, summarize, score
from engine import Engine
from llm import GeminiAnalyzer, GeminiRequestError, LLMError

MODELS = ["gemini-3.1-flash-lite", "gemini-3.5-flash-lite"]
PACIFIC = ZoneInfo("America/Los_Angeles")


def next_day(now):
    tomorrow = datetime.fromtimestamp(now, PACIFIC).date() + timedelta(days=1)
    return datetime.combine(tomorrow, midnight(), PACIFIC).timestamp() + 10


@contextmanager
def exclusive(path):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.with_suffix(".lock").open("a+b") as stream:
        try:
            if os.name == "nt":
                import msvcrt
                stream.seek(0)
                msvcrt.locking(stream.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(stream, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            raise RuntimeError("Checkpoint đang được một tiến trình khác sử dụng.") from None
        yield


class Deferred(Exception):
    pass


def ready_at(state, args, now, budget=0):
    if now >= state.get("reset", 0):
        state.update(reset=next_day(now), used=0)
    state["minute"] = [[t, n] for t, n in state.get("minute", []) if t + 61 > now]
    due = state.get("until", 0)
    if state["used"] >= args.rpd:
        due = max(due, state["reset"])
    if budget > args.tpm:
        raise RuntimeError(f"Ước lượng {budget} vượt TPM cấu hình. Kiểm tra hạn mức trong AI Studio.")
    events = state["minute"]
    if events:
        due = max(due, events[-1][0] + 61 / args.rpm)
    total = sum(n for _, n in events)
    for i, (t, n) in enumerate(events):
        if total + budget <= args.tpm and len(events) - i < args.rpm:
            break
        total -= n
        due = max(due, t + 61)
    return due


def prepare(path, dataset_path=DATASET):
    dataset = load_dataset(dataset_path)
    cases = dataset["cases"]

    if path.exists():
        doc = json.loads(path.read_text(encoding="utf8"))
        if doc.get("configuration") != run_config(dataset_path, cases, MODELS):
            raise ValueError("Checkpoint khác phiên bản. Giữ bản cũ và chọn --out khác.")
    else:
        doc = run(dataset_path, path, ["rules"], MODELS)
    expected = {(s, m, c["id"]) for c in cases for s, m in
                [("rules", "")] + [(s, m) for m in MODELS for s in ("direct", "hybrid")]}
    rows = doc["records"]
    if len(rows) != len(expected) or {(r["system"], r["model"], r["case_id"]) for r in rows} != expected:
        raise ValueError(f"Checkpoint cần {len(expected)} dòng với đúng mã. Kiểm tra tệp.")
    for r in rows:
        if r["model"] and r["state"] == "not_run":
            r["reason"] = "Chờ Gemini Free Tier"
    for r in rows:
        if r.get("reason") == "Đang gửi":
            r["reason"] = "Lượt bị gián đoạn, chờ gửi lại"
    doc.setdefault("quota", {m: {} for m in MODELS})
    save_result(path, doc)
    return doc, dataset


def process(path, doc, dataset, args, key):
    engine = Engine()
    cases = {c["id"]: c for c in dataset["cases"]}
    rows = doc["records"]
    total = len(cases) * len(MODELS) * 2
    todo = [r for r in rows if r["model"] and r["state"] != "completed"]
    doc["limits_per_model"] = {"rpm": args.rpm, "tpm": args.tpm, "rpd": args.rpd}
    if args.retry_errors:
        for r in todo:
            if r["state"] == "error":
                r.update(state="not_run", failures=0, reason="Chờ thử lại")
                r.pop("error", None)
    def checkpoint():
        doc["summary"] = summarize(dataset["cases"], rows)
        save_result(path, doc)

    while todo:
        now = time()
        candidates = []
        for model in MODELS:
            row = next((r for r in todo if r["model"] == model and r["state"] != "error"), None)
            if row:
                state = doc["quota"][model]
                candidates.append((ready_at(state, args, now), model, row))
        if not candidates:
            raise RuntimeError("Còn lượt lỗi. Kiểm tra checkpoint và chạy lại với --retry-errors.")
        due, model, row = min(candidates)
        if due > now:
            if due - now > 60:
                print("Chờ quota đến", datetime.fromtimestamp(due).astimezone().isoformat(timespec="seconds"), flush=True)
            sleep(min(due - now, 900))
            continue
        state = doc["quota"][model]
        def reserve(size):
            # Dùng số byte JSON như ước lượng thận trọng, không tốn lượt countTokens.
            now = time()
            due = ready_at(state, args, now, size)
            if due > now:
                state["until"] = due
                checkpoint()
                raise Deferred
            state["minute"].append([now, size])
            state["used"] += 1
            row.update(attempts=row.get("attempts", 0) + 1, reason="Đang gửi")
            checkpoint()

        analyzer = GeminiAnalyzer(key, model, before_request=reserve)
        item = cases[row["case_id"]]
        start = perf_counter()
        try:
            prediction = predict(row["system"], analyzer, item, engine, dataset)
            scores = score(item, prediction, dataset["sources"])
        except Deferred:
            continue
        except (LLMError, ValueError) as error:
            http = isinstance(error, GeminiRequestError)
            row.update(state="not_run", reason=str(error) if http else "Kết quả chưa đúng schema")
            if not http:
                tb = error.__traceback__
                while tb.tb_next:
                    tb = tb.tb_next
                # Lưu vị trí kiểm tra thay vì phản hồi thô hoặc thông tin xác thực.
                location = f"{os.path.basename(tb.tb_frame.f_code.co_filename)}:{tb.tb_lineno}"
                row["reason"] += f" ({location})"
                history = row.setdefault("validation_failures", {})
                history[location] = history.get(location, 0) + 1
            if http and (error.unavailable or error.status in (400, 401, 403, 404)):
                checkpoint()
                raise RuntimeError(f"{model} HTTP {error.status}. Kiểm tra key, quyền, quota và schema. Đã dừng.") from None
            if http and error.status == 0:
                state["offline"] = state.get("offline", 0) + 1
                state["until"] = time() + min(900, 30 * 2 ** min(5, state["offline"] - 1))
            elif http and error.status == 429:
                state["throttled"] = state.get("throttled", 0) + 1
                delay = min(3600, 65 * 2 ** min(6, state["throttled"] - 1))
                state["until"] = max(next_day(time()) if error.daily else time() + delay,
                                     time() + error.retry_after + 1)
                row["reason"] = "HTTP 429. Chờ cấp lại quota"
            else:
                row["failures"] = row.get("failures", 0) + 1
                state["until"] = time() + max(10 * 2 ** row["failures"], error.retry_after if http else 0)
                if row["failures"] >= 3:
                    row.update(state="error", error=row["reason"])
        else:
            row.update(state="completed", prediction=prediction, seconds=round(perf_counter() - start, 6),
                       scores=scores)
            row.pop("reason", None)
            row.pop("error", None)
            state["offline"] = 0
            state["throttled"] = 0
            todo.remove(row)
        checkpoint()
        print(f"{total-len(todo)}/{total} {model} {row['system']} {row['case_id']} {row['state']}", flush=True)


def launch(path, args, dataset_path=DATASET):
    with exclusive(path):
        doc, dataset = prepare(path, dataset_path)
        total = len(dataset["cases"]) * len(MODELS) * 2
        count = sum(r["state"] == "completed" for r in doc["records"] if r["model"])
        print(f"{count}/{total} lượt Gemini đã hoàn thành. Checkpoint: {path}", flush=True)
        if args.prepare or count == total:
            return
        print("Kiểm tra https://aistudio.google.com/api-keys và rate-limit. Chỉ dùng project Free Tier, "
              "không liên kết thanh toán. Không nâng cấp trong suốt lượt chạy.")
        if not args.confirmed_free_tier and input("Gõ FREE để xác nhận đúng project Free Tier, hoặc Enter để dừng: ").strip() != "FREE":
            raise RuntimeError("Chưa xác nhận Free Tier. Không gửi yêu cầu.")
        if not sys.stdin.isatty() and not os.getenv("GEMINI_API_KEY"):
            raise RuntimeError("Cần chạy trong terminal để nhập key ẩn.")
        key = os.getenv("GEMINI_API_KEY", "").strip() or getpass("Gemini API key mới (ẩn): ").strip()
        if not key or not key.isascii() or not key.isprintable() or " " in key:
            raise RuntimeError("Cần API key hợp lệ.")
        doc.pop("last_failure", None)
        try:
            process(path, doc, dataset, args, key)
        except Exception as exc:
            # Không ghi nội dung ngoại lệ từ thư viện HTTP vào log.
            frames = []
            tb = exc.__traceback__
            while tb:
                frames.append([tb.tb_frame.f_code.co_name, tb.tb_lineno])
                tb = tb.tb_next
            doc["last_failure"] = {"type": type(exc).__name__, "frames": frames}
            save_result(path, doc)
            raise
        print(f"Hoàn tất {total}/{total}. Xem summary trong", path)
